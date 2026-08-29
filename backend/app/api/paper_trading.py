"""KOSPI paper-trading HTTP API."""

from flask import current_app, jsonify, request
import json
from pathlib import Path

from . import paper_trading_bp
from ..services.kospi_paper_trading import (
    TradingError, advance_one_day, inject_scenario_event, new_game, public_game,
    set_social_signals, submit_order,
)
from ..services.paper_game_store import PaperGameStore
from ..services.finverse_market_data import FinverseMarketData, FinverseUnavailable
from ..services.investor_behavior_analyzer import analyze_investor
from ..services.oasis_social_bridge import oasis_observations
from ..services.oasis_investor_classifier import classify_oasis_simulation
from ..services.poc_game_preparer import prepare_poc_game
from ..services.llm_market_simulator import LLMMarketUnavailable, run_llm_market_round
from ..services.llm_scenario_simulator import generate_scenario_events, run_scenario_agent_round
from ..services.scenario_trading import (
    advance_inter_event_market, finish_event, new_scenario_game, public_scenario_game, reveal_and_react,
    scenario_portfolio, submit_scenario_order,
)
from ..services.scenario_investor_analyzer import analyze_scenario_investor
from ..services.scenario_job_manager import ScenarioJobManager
from ..services.llm_scenario_report import generate_llm_scenario_report
from ..services.ontology_scenario_events import build_ontology_scenario


def _store() -> PaperGameStore:
    return PaperGameStore(current_app.config.get("PAPER_TRADING_DATA_DIR"))


def _market_data() -> FinverseMarketData:
    return FinverseMarketData(current_app.config.get("FINVERSE_DATABASE_URL"))


def _scenario_jobs() -> ScenarioJobManager:
    return ScenarioJobManager(current_app.config.get("PAPER_TRADING_DATA_DIR"))


def _cached_samsung_history() -> dict:
    """POC-only fallback when the remote FINVERSE history query times out."""
    path = (Path(__file__).resolve().parents[3] / "docs" / "results" /
            "persistent-psychology-live-run-20260826.json")
    with path.open(encoding="utf-8") as handle:
        source = json.load(handle)["game"]
    days = []
    for index, row in enumerate(source.get("price_history", [])):
        trade_date = row.get("market_date")
        price = int(row.get("price") or 0)
        if trade_date and price > 0:
            days.append({"trade_date": trade_date, "open": price, "high": price,
                         "low": price, "close": price, "volume": 1,
                         "trading_value": price, "events": [],
                         "investor_flow": {}, "investor_flow_scope": "missing"})
    if len(days) < 10:
        raise FinverseUnavailable("FINVERSE 조회 실패 후 사용할 캐시 이력이 부족합니다.")
    return {"ticker": "005930", "name": "삼성전자", "market_days": days,
            "quality": {"source": "cached_replay_fallback", "trading_days": len(days),
                        "warnings": ["FINVERSE 원격 조회 timeout으로 2026-08-26 검증 실행 이력을 사용했습니다."]},
            "ontology_snapshot": {}, "ontology_coverage": {"ready_for_simulation": True,
                                                              "warnings": ["cached replay context"]}}


def _not_found(game_id: str):
    return jsonify({"success": False, "error": f"게임이 존재하지 않습니다: {game_id}"}), 404


def _public(game):
    return public_scenario_game(game) if game.get("mode") == "scenario" else public_game(game)


@paper_trading_bp.errorhandler(TradingError)
@paper_trading_bp.errorhandler(ValueError)
def handle_trading_error(error):
    return jsonify({"success": False, "error": str(error)}), 400


@paper_trading_bp.errorhandler(FinverseUnavailable)
def handle_finverse_unavailable(error):
    return jsonify({"success": False, "error": str(error)}), 503


@paper_trading_bp.errorhandler(LLMMarketUnavailable)
def handle_llm_market_unavailable(error):
    return jsonify({"success": False, "error": str(error)}), 503


@paper_trading_bp.route("/securities", methods=["GET"])
def list_securities():
    items = _market_data().list_kospi_securities(
        request.args.get("q", ""), request.args.get("limit", 30, type=int))
    return jsonify({"success": True, "data": items})


@paper_trading_bp.route("/data-source/status", methods=["GET"])
def data_source_status():
    return jsonify({"success": True, "data": _market_data().healthcheck()})


@paper_trading_bp.route("/oasis/<simulation_id>/classifications", methods=["GET"])
def classify_oasis_profiles(simulation_id: str):
    result = classify_oasis_simulation(
        current_app.config["OASIS_SIMULATION_DATA_DIR"], simulation_id)
    return jsonify({"success": True, "data": result})


@paper_trading_bp.route("/oasis/<simulation_id>/classifications", methods=["PUT"])
def override_oasis_classifications(simulation_id: str):
    data = request.get_json(silent=True) or {}
    result = classify_oasis_simulation(
        current_app.config["OASIS_SIMULATION_DATA_DIR"], simulation_id,
        data.get("overrides") or {})
    return jsonify({"success": True, "data": result})


@paper_trading_bp.route("/games/<game_id>/oasis-classifications", methods=["PUT"])
def override_game_oasis_classifications(game_id: str):
    store = _store()
    data = request.get_json(silent=True) or {}

    def apply(game):
        existing = game.get("oasis_classification") or {}
        simulation_id = existing.get("simulation_id")
        if not simulation_id:
            raise TradingError("이 게임에는 연결된 OASIS 시뮬레이션이 없습니다.")
        overrides = {**game.get("oasis_overrides", {}),
                     **{str(key): value for key, value in (data.get("overrides") or {}).items()}}
        game["oasis_overrides"] = overrides
        classification = classify_oasis_simulation(
            current_app.config["OASIS_SIMULATION_DATA_DIR"], simulation_id,
            overrides)
        game["oasis_classification"] = classification
        if game["status"] != "completed":
            observations = oasis_observations(
                current_app.config["OASIS_SIMULATION_DATA_DIR"], simulation_id,
                classification["agent_groups"])
            if observations:
                set_social_signals(game, game["market_days"][game["current_day_index"]]["trade_date"], observations)
        return classification

    updated = store.update(game_id, apply)
    if not updated:
        return _not_found(game_id)
    _, classification = updated
    return jsonify({"success": True, "data": classification})


@paper_trading_bp.route("/market-data/<ticker>", methods=["GET"])
def get_market_data(ticker: str):
    data = _market_data().load_game_data(
        ticker, request.args.get("start", ""), request.args.get("end", ""))
    return jsonify({"success": True, "data": data})


@paper_trading_bp.route("/games", methods=["POST"])
def create_game():
    data = request.get_json(silent=True) or {}
    if str(data.get("market", "KOSPI")).upper() != "KOSPI":
        raise TradingError("현재 버전은 KOSPI 시장만 지원합니다.")
    game = new_game(
        ticker=data.get("ticker", ""), name=data.get("name", ""),
        market_days=data.get("market_days") or [],
        previous_close=data.get("previous_close"),
        initial_cash=int(data.get("initial_cash", 100_000_000)),
        persona_counts=data.get("persona_counts"),
        fee_rate=float(data.get("fee_rate", 0.00015)),
        sell_tax_rate=float(data.get("sell_tax_rate", 0.0018)),
        slippage_bps=float(data.get("slippage_bps", 5.0)),
        llm_enabled=bool(data.get("llm_enabled", False)),
    )
    _store().save(game)
    return jsonify({"success": True, "data": public_game(game)}), 201


@paper_trading_bp.route("/games/from-finverse", methods=["POST"])
def create_game_from_finverse():
    data = request.get_json(silent=True) or {}
    game, preparation = prepare_poc_game(
        data, _market_data(), current_app.config["OASIS_SIMULATION_DATA_DIR"])
    _store().save(game)
    return jsonify({"success": True, "data": public_game(game),
                    "preparation": preparation}), 201


def _summary(game):
    """Light row for the resume list.

    The full payload carries every agent round with 40 persona orders each, which
    is megabytes once a few games exist. The picker only needs identity and
    progress, so it never pays for the rest.
    """
    portfolio = scenario_portfolio(game) if game.get("mode") == "scenario" else None
    return {
        "game_id": game["game_id"], "mode": game.get("mode"),
        "ticker": game.get("ticker"), "name": game.get("name"),
        "status": game.get("status"), "phase": game.get("phase"),
        "created_at": game.get("created_at"), "updated_at": game.get("updated_at"),
        "scenario_premise": game.get("scenario_premise", ""),
        "current_event_index": game.get("current_event_index", 0),
        "total_events": len(game.get("events", [])),
        "market_days": len(game.get("agent_rounds", [])),
        "current_price": game.get("current_price"),
        "total_return_pct": portfolio["total_return_pct"] if portfolio else None,
    }


@paper_trading_bp.route("/games", methods=["GET"])
def list_games():
    games = _store().list(request.args.get("limit", 50, type=int))
    if request.args.get("summary") in ("1", "true", "yes"):
        return jsonify({"success": True, "data": [_summary(game) for game in games]})
    return jsonify({"success": True, "data": [_public(game) for game in games]})


@paper_trading_bp.route("/games/<game_id>", methods=["GET"])
def get_game(game_id: str):
    game = _store().get(game_id)
    if not game:
        return _not_found(game_id)
    return jsonify({"success": True, "data": _public(game)})


@paper_trading_bp.route("/games/<game_id>/orders", methods=["POST"])
def create_order(game_id: str):
    store = _store()
    data = request.get_json(silent=True) or {}
    updated = store.update(game_id, lambda game: submit_order(
        game, data.get("side", ""), data.get("quantity"),
        data.get("rationale", ""), data.get("confidence")))
    if not updated:
        return _not_found(game_id)
    _, order = updated
    return jsonify({"success": True, "data": order}), 201


@paper_trading_bp.route("/games/<game_id>/advance", methods=["POST"])
def advance_game(game_id: str):
    store = _store()
    def run_day(game):
        llm_round = None
        if game.get("settings", {}).get("llm_enabled", False):
            llm_round = run_llm_market_round(game)
        result = advance_one_day(game)
        result["llm_market_round"] = llm_round
        return result

    updated = store.update(game_id, run_day)
    if not updated:
        return _not_found(game_id)
    game, result = updated
    return jsonify({"success": True, "data": result, "game": public_game(game)})


@paper_trading_bp.route("/games/<game_id>/portfolio", methods=["GET"])
def get_portfolio(game_id: str):
    game = _store().get(game_id)
    if not game:
        return _not_found(game_id)
    return jsonify({"success": True, "data": public_game(game)["portfolio"]})


@paper_trading_bp.route("/games/<game_id>/social-signals", methods=["POST"])
def update_social_signals(game_id: str):
    store = _store()
    data = request.get_json(silent=True) or {}
    updated = store.update(game_id, lambda game: set_social_signals(
        game, data.get("trade_date", ""), data.get("observations") or []))
    if not updated:
        return _not_found(game_id)
    _, summary = updated
    return jsonify({"success": True, "data": summary})


@paper_trading_bp.route("/games/<game_id>/social-signals/from-oasis", methods=["POST"])
def import_oasis_social_signals(game_id: str):
    store = _store()
    data = request.get_json(silent=True) or {}
    observations = oasis_observations(
        current_app.config["OASIS_SIMULATION_DATA_DIR"], data.get("simulation_id", ""),
        data.get("agent_groups") or {})
    updated = store.update(game_id, lambda game: set_social_signals(
        game, data.get("trade_date", ""), observations))
    if not updated:
        return _not_found(game_id)
    _, summary = updated
    return jsonify({"success": True, "data": summary,
                    "observations_imported": len(observations)})


@paper_trading_bp.route("/games/<game_id>/assessment", methods=["GET"])
def get_assessment(game_id: str):
    game = _store().get(game_id)
    if not game:
        return _not_found(game_id)
    return jsonify({"success": True, "data": analyze_investor(game)})


@paper_trading_bp.route("/games/<game_id>/events", methods=["POST"])
def create_scenario_event(game_id: str):
    store = _store()
    data = request.get_json(silent=True) or {}
    updated = store.update(game_id, lambda game: inject_scenario_event(
        game, data.get("trade_date", ""), data.get("title", ""),
        data.get("impact", 0), data.get("reveal_phase", "pre_open"),
        data.get("description", "")))
    if not updated:
        return _not_found(game_id)
    _, event = updated
    return jsonify({"success": True, "data": event}), 201


@paper_trading_bp.route("/scenarios", methods=["POST"])
def create_event_scenario():
    data = request.get_json(silent=True) or {}
    ticker = str(data.get("ticker", "")).zfill(6)
    if ticker == "005930" and not bool(data.get("prefer_live_finverse", False)):
        history = _cached_samsung_history()
        history_source = "cached_replay_fallback"
    else:
        try:
            history = _market_data().load_game_data(
                ticker, data.get("history_start", ""), data.get("history_end", ""))
            history_source = "finverse_postgresql_history_only"
        except FinverseUnavailable:
            if ticker != "005930":
                raise
            history = _cached_samsung_history()
            history_source = "cached_replay_fallback"
    event_count = int(data.get("event_count", 5))
    history_days = history["market_days"]
    provenance = {"mode": "llm_premise"}
    if data.get("events"):
        events = data["events"]
        provenance = {"mode": "caller_supplied"}
    elif str(data.get("event_source") or "ontology").lower() == "ontology":
        # 기본 경로. 실제로 일어난 사건과 그날의 실제 시장 반응으로 시나리오를
        # 만든다. 이력이 짧거나 사건이 부족하면 전제 기반 생성으로 물러난다.
        try:
            history_days, events, provenance = build_ontology_scenario(
                history, event_count, int(data.get("scenario_window_days", 60)))
        except (TradingError, LLMMarketUnavailable) as exc:
            if not str(data.get("premise") or "").strip():
                raise
            provenance = {"mode": "llm_premise", "ontology_fallback_reason": str(exc)}
            events = generate_scenario_events(
                history["ticker"], history["name"], data.get("premise", ""), event_count)
    else:
        events = generate_scenario_events(
            history["ticker"], history["name"], data.get("premise", ""), event_count)
    game = new_scenario_game(
        history["ticker"], history["name"], history_days[-1]["close"], history_days,
        events, initial_cash=int(data.get("initial_cash", 100_000_000)),
        persona_counts=data.get("persona_counts"),
        fee_rate=float(data.get("fee_rate", .00015)),
        sell_tax_rate=float(data.get("sell_tax_rate", .0018)),
        slippage_bps=float(data.get("slippage_bps", 5.0)),
        scenario_start_date=data.get("scenario_start_date"),
    )
    game["data_source"] = history_source
    game["event_provenance"] = provenance
    game["ontology_snapshot"] = history.get("ontology_snapshot", {})
    game["ontology_coverage"] = history.get("ontology_coverage", {})
    game["scenario_premise"] = str(data.get("premise") or "")
    game["history_quality"] = history.get("quality", {})
    _store().save(game)
    return jsonify({"success": True, "data": public_scenario_game(game)}), 201


@paper_trading_bp.route("/scenarios/<game_id>/orders", methods=["POST"])
def create_event_scenario_order(game_id: str):
    data, store = request.get_json(silent=True) or {}, _store()
    updated = store.update(game_id, lambda game: submit_scenario_order(
        game, data.get("side", ""), data.get("quantity"),
        data.get("rationale", ""), data.get("confidence")))
    if not updated:
        return _not_found(game_id)
    game, order = updated
    return jsonify({"success": True, "data": order, "game": public_scenario_game(game)}), 201


@paper_trading_bp.route("/scenarios/<game_id>/reveal", methods=["POST"])
def reveal_event_scenario(game_id: str):
    store = _store()

    def operation(game):
        event = game["events"][game["current_event_index"]]
        llm_round = run_scenario_agent_round(game, event, "event_reaction")
        return reveal_and_react(game, llm_round)

    updated = store.update(game_id, operation)
    if not updated:
        return _not_found(game_id)
    game, result = updated
    return jsonify({"success": True, "data": result, "game": public_scenario_game(game)})


@paper_trading_bp.route("/scenarios/<game_id>/advance-days", methods=["POST"])
def advance_event_scenario_days(game_id: str):
    store = _store()

    def operation(game):
        return advance_inter_event_market(
            game, lambda current, event, market_date, index, signals:
            run_scenario_agent_round(current, event, "inter_event", index,
                                     market_date=market_date, visible_signals=signals))

    updated = store.update(game_id, operation)
    if not updated:
        return _not_found(game_id)
    game, result = updated
    return jsonify({"success": True, "data": result, "game": public_scenario_game(game)})


@paper_trading_bp.route("/scenarios/<game_id>/continue", methods=["POST"])
def continue_event_scenario(game_id: str):
    store = _store()

    def operation(game):
        return finish_event(game)

    updated = store.update(game_id, operation)
    if not updated:
        return _not_found(game_id)
    game, result = updated
    return jsonify({"success": True, "data": result, "game": public_scenario_game(game)})


@paper_trading_bp.route("/scenarios/<game_id>/assessment", methods=["GET"])
def get_event_scenario_assessment(game_id: str):
    game = _store().get(game_id)
    if not game:
        return _not_found(game_id)
    if game.get("mode") != "scenario":
        raise TradingError("이벤트 시나리오 게임이 아닙니다.")
    report = analyze_scenario_investor(game)
    report["llm_report"] = game.get("llm_report")
    return jsonify({"success": True, "data": report})


@paper_trading_bp.route("/scenarios/<game_id>/actions", methods=["POST"])
def start_event_scenario_action(game_id: str):
    data = request.get_json(silent=True) or {}
    action = str(data.get("action") or "").strip().lower()
    if action not in ("advance_days", "reveal", "continue", "report"):
        raise TradingError("시나리오 작업은 advance_days, reveal, continue 또는 report여야 합니다.")
    root = current_app.config.get("PAPER_TRADING_DATA_DIR")
    existing = PaperGameStore(root).get(game_id)
    if not existing:
        return _not_found(game_id)
    expected = ("inter_event_market" if action == "advance_days" else
                "pre_event_decision" if action == "reveal" else
                "post_event_decision" if action == "continue" else "completed")
    if existing.get("phase") != expected:
        raise TradingError("현재 시나리오 단계와 요청 작업이 일치하지 않습니다.")

    # 하루씩 볼 수 있게 한다. 없으면 이벤트 직전까지 한 번에 진행한다.
    raw_days = data.get("days")
    max_days = max(1, int(raw_days)) if raw_days is not None else None

    def operation(report):
        store = PaperGameStore(root)
        if action == "advance_days":
            def advance_days(game):
                event = game["events"][game["current_event_index"]]
                from ..services.scenario_trading import pending_inter_event_dates
                dates = pending_inter_event_dates(game)
                if max_days is not None:
                    dates = dates[:max_days]
                total = max(1, len(dates))
                def provider(current_game, current_event, market_date, index, visible_signals):
                    report(10 + round(75 * (index - 1) / total),
                           f"{market_date} 자율거래 {index}/{total} · LLM 주문 생성 중")
                    return run_scenario_agent_round(
                        current_game, current_event, "inter_event", index,
                        market_date=market_date, visible_signals=visible_signals)
                result = advance_inter_event_market(game, provider, max_days=max_days)
                report(90, f"{event['event_date']} 이벤트 전 판단 단계 준비 중")
                return result
            store.update(game_id, advance_days)
        elif action == "reveal":
            def reveal(game):
                event = game["events"][game["current_event_index"]]
                report(15, "이벤트 공개 및 LLM 시장 반응 생성 중")
                llm_round = run_scenario_agent_round(game, event, "event_reaction")
                report(85, "페르소나 주문과 가격 반영 중")
                return reveal_and_react(game, llm_round)
            store.update(game_id, reveal)
        elif action == "continue":
            def advance(game):
                report(40, "이벤트 사후 사용자 주문 체결 중")
                result = finish_event(game)
                report(90, "다음 이벤트 상태 저장 중")
                return result
            store.update(game_id, advance)
        else:
            def generate_report(game):
                report(15, "이벤트와 투자 판단 기록 분석 중")
                game["llm_report"] = generate_llm_scenario_report(game)
                report(90, "종합 교육 보고서 저장 중")
                return game["llm_report"]
            store.update(game_id, generate_report)

    job = _scenario_jobs().submit(game_id, action, operation)
    return jsonify({"success": True, "data": job}), 202


@paper_trading_bp.route("/scenario-jobs/<job_id>", methods=["GET"])
def get_event_scenario_job(job_id: str):
    job = _scenario_jobs().get(job_id)
    if not job:
        return jsonify({"success": False, "error": "작업이 존재하지 않습니다."}), 404
    return jsonify({"success": True, "data": job})
