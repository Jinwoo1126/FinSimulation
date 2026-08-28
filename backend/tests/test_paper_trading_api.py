from app import create_app
from app.config import Config
import time


class TestConfig(Config):
    TESTING = True
    DEBUG = False
    REGISTER_LEGACY_BLUEPRINTS = False


DAY = {"trade_date": "2026-08-20", "open": 70000, "high": 72000, "low": 69500,
       "close": 71500, "volume": 10_000_000, "trading_value": 710_000_000_000,
       "investor_flow": {"foreign": 10_000_000_000}}


def test_game_order_advance_flow(tmp_path):
    TestConfig.PAPER_TRADING_DATA_DIR = str(tmp_path)
    app = create_app(TestConfig)
    client = app.test_client()

    created = client.post("/api/paper-trading/games", json={
        "ticker": "005930", "name": "삼성전자", "previous_close": 69000, "market_days": [DAY],
        "persona_counts": {"retail": 1, "foreign": 1, "institution": 1, "pension": 1},
    })
    assert created.status_code == 201
    game_id = created.get_json()["data"]["game_id"]

    assert client.post(f"/api/paper-trading/games/{game_id}/orders",
                       json={"side": "BUY", "quantity": 10,
                             "rationale": "전일 대비 저평가", "confidence": 70}).status_code == 201
    advanced = client.post(f"/api/paper-trading/games/{game_id}/advance")
    assert advanced.status_code == 200
    assert advanced.get_json()["game"]["status"] == "completed"

    portfolio = client.get(f"/api/paper-trading/games/{game_id}/portfolio").get_json()["data"]
    assert portfolio["quantity"] == 10
    report = client.get(f"/api/paper-trading/games/{game_id}/assessment").get_json()["data"]
    assert report["metrics"]["rationale_coverage"] == 1


def test_invalid_order_is_400(tmp_path):
    TestConfig.PAPER_TRADING_DATA_DIR = str(tmp_path)
    client = create_app(TestConfig).test_client()
    created = client.post("/api/paper-trading/games", json={
        "ticker": "005930", "name": "삼성전자", "previous_close": 69000, "market_days": [DAY],
    }).get_json()["data"]
    response = client.post(f"/api/paper-trading/games/{created['game_id']}/orders",
                           json={"side": "SELL", "quantity": 1})
    assert response.status_code == 400


def test_finverse_connection_is_required_for_security_search(tmp_path):
    TestConfig.PAPER_TRADING_DATA_DIR = str(tmp_path)
    TestConfig.FINVERSE_DATABASE_URL = ""
    response = create_app(TestConfig).test_client().get(
        "/api/paper-trading/securities?q=삼성")
    assert response.status_code == 503
    assert "FINVERSE_DATABASE_URL" in response.get_json()["error"]
    health = create_app(TestConfig).test_client().get("/api/paper-trading/data-source/status")
    assert health.status_code == 503


def test_create_game_from_finverse_adapter(monkeypatch, tmp_path):
    TestConfig.PAPER_TRADING_DATA_DIR = str(tmp_path)
    app = create_app(TestConfig)
    from app.api import paper_trading

    class FakeMarketData:
        def load_game_data(self, ticker, start, end):
            assert (ticker, start, end) == ("005930", "2026-08-20", "2026-08-20")
            return {"ticker": ticker, "name": "삼성전자", "previous_close": 69000, "market_days": [DAY]}

    monkeypatch.setattr(paper_trading, "_market_data", lambda: FakeMarketData())
    response = app.test_client().post("/api/paper-trading/games/from-finverse", json={
        "ticker": "005930", "start_date": "2026-08-20", "end_date": "2026-08-20",
        "persona_counts": {"retail": 1, "foreign": 1, "institution": 1, "pension": 1},
    })
    assert response.status_code == 201
    body = response.get_json()
    assert body["data"]["data_source"] == "finverse_postgresql"
    assert body["preparation"]["status"] == "completed"
    assert [stage["status"] for stage in body["preparation"]["stages"]] == [
        "completed", "completed", "skipped"]


def test_social_signal_and_assessment_endpoints(tmp_path):
    TestConfig.PAPER_TRADING_DATA_DIR = str(tmp_path)
    client = create_app(TestConfig).test_client()
    game = client.post("/api/paper-trading/games", json={
        "ticker": "005930", "name": "삼성전자", "previous_close": 69000, "market_days": [DAY],
        "persona_counts": {"retail": 2, "foreign": 2, "institution": 2, "pension": 2},
    }).get_json()["data"]
    signal = client.post(f"/api/paper-trading/games/{game['game_id']}/social-signals", json={
        "trade_date": "2026-08-20", "observations": [
            {"investor_group": "foreign", "platform": "x", "sentiment": .7, "engagement": 50}
        ]
    })
    assert signal.status_code == 200
    assert signal.get_json()["data"]["foreign"]["mentions"] == 1
    assessment = client.get(f"/api/paper-trading/games/{game['game_id']}/assessment")
    assert assessment.status_code == 200
    assert assessment.get_json()["data"]["lessons"]


def test_scenario_event_endpoint(tmp_path):
    TestConfig.PAPER_TRADING_DATA_DIR = str(tmp_path)
    client = create_app(TestConfig).test_client()
    game = client.post("/api/paper-trading/games", json={
        "ticker": "005930", "name": "삼성전자", "previous_close": 69000,
        "market_days": [DAY],
    }).get_json()["data"]
    response = client.post(f"/api/paper-trading/games/{game['game_id']}/events", json={
        "trade_date": "2026-08-20", "title": "장전 시나리오", "impact": .5,
        "reveal_phase": "pre_open",
    })
    assert response.status_code == 201
    loaded = client.get(f"/api/paper-trading/games/{game['game_id']}").get_json()["data"]
    assert loaded["current_day"]["events"][0]["title"] == "장전 시나리오"


def test_llm_enabled_advance_runs_market_round(monkeypatch, tmp_path):
    TestConfig.PAPER_TRADING_DATA_DIR = str(tmp_path)
    app = create_app(TestConfig)
    from app.api import paper_trading

    def fake_round(game):
        trade_date = game["market_days"][game["current_day_index"]]["trade_date"]
        return {"trade_date": trade_date, "market_summary": "테스트 장전 분석",
                "risk_flags": [], "observations": [], "information_phase": "pre_open"}

    monkeypatch.setattr(paper_trading, "run_llm_market_round", fake_round)
    client = app.test_client()
    game = client.post("/api/paper-trading/games", json={
        "ticker": "005930", "name": "삼성전자", "previous_close": 69000,
        "market_days": [DAY], "llm_enabled": True,
    }).get_json()["data"]
    response = client.post(f"/api/paper-trading/games/{game['game_id']}/advance")
    assert response.status_code == 200
    result = response.get_json()["data"]
    assert result["llm_market_round"]["market_summary"] == "테스트 장전 분석"


def test_event_scenario_api_flow(monkeypatch, tmp_path):
    TestConfig.PAPER_TRADING_DATA_DIR = str(tmp_path)
    app = create_app(TestConfig)
    from app.api import paper_trading

    history_days = [
        {**DAY, "trade_date": "2026-08-18", "close": 69000},
        {**DAY, "trade_date": "2026-08-19", "close": 70000},
        {**DAY, "trade_date": "2026-08-20", "close": 71000},
    ]

    class FakeMarket:
        def load_game_data(self, ticker, start, end):
            return {"ticker": ticker, "name": "삼성전자", "market_days": history_days,
                    "quality": {"trading_days": 3}}

    def fake_agent_round(game, event, phase, round_number=1, **kwargs):
        return {"market_summary": phase, "observations": [], "risk_flags": [],
                "persona_decisions": [
                    {"persona_id": persona["persona_id"], "side": "HOLD",
                     "allocation_pct": 0, "confidence": 50, "rationale": "관망"}
                    for persona in game["personas"]]}

    monkeypatch.setattr(paper_trading, "_market_data", lambda: FakeMarket())
    monkeypatch.setattr(paper_trading, "run_scenario_agent_round", fake_agent_round)
    client = app.test_client()
    created = client.post("/api/paper-trading/scenarios", json={
        "ticker": "005930", "history_start": "2026-08-18", "history_end": "2026-08-20",
        "events": [{"pre_brief": "발표 예정", "title": "실적 발표",
                    "description": "컨센서스 상회", "autonomous_rounds": 0}],
        "persona_counts": {"retail": 1, "foreign": 1, "institution": 1, "pension": 1},
    })
    assert created.status_code == 201
    game = created.get_json()["data"]
    assert game["mode"] == "scenario" and "title" not in game["current_event"]
    advanced = client.post(f"/api/paper-trading/scenarios/{game['game_id']}/advance-days")
    assert advanced.status_code == 200
    revealed = client.post(f"/api/paper-trading/scenarios/{game['game_id']}/reveal")
    assert revealed.status_code == 200
    assert revealed.get_json()["game"]["phase"] == "post_event_decision"
    continued = client.post(f"/api/paper-trading/scenarios/{game['game_id']}/continue")
    assert continued.status_code == 200
    assert continued.get_json()["game"]["status"] == "completed"


def test_event_scenario_background_job(monkeypatch, tmp_path):
    TestConfig.PAPER_TRADING_DATA_DIR = str(tmp_path)
    app = create_app(TestConfig)
    from app.api import paper_trading

    history = [{**DAY, "trade_date": f"2026-08-{day:02d}", "close": close}
               for day, close in ((18, 69000), (19, 70000), (20, 71000))]

    class FakeMarket:
        def load_game_data(self, ticker, start, end):
            return {"ticker": ticker, "name": "삼성전자", "market_days": history}

    def fake_round(game, event, phase, round_number=1, **kwargs):
        return {"market_summary": phase, "observations": [], "risk_flags": [],
                "persona_decisions": [{"persona_id": persona["persona_id"],
                    "side": "HOLD", "allocation_pct": 0, "confidence": 50,
                    "rationale": "관망"} for persona in game["personas"]]}

    monkeypatch.setattr(paper_trading, "_market_data", lambda: FakeMarket())
    monkeypatch.setattr(paper_trading, "run_scenario_agent_round", fake_round)
    client = app.test_client()
    game = client.post("/api/paper-trading/scenarios", json={
        "ticker": "005930", "history_start": "2026-08-18", "history_end": "2026-08-20",
        "events": [{"pre_brief": "발표 예정", "title": "발표",
                    "description": "내용", "autonomous_rounds": 0}],
        "persona_counts": {"retail": 1, "foreign": 1, "institution": 1, "pension": 1},
    }).get_json()["data"]
    started = client.post(f"/api/paper-trading/scenarios/{game['game_id']}/actions",
                          json={"action": "advance_days"})
    assert started.status_code == 202
    job_id = started.get_json()["data"]["job_id"]
    for _ in range(100):
        job = client.get(f"/api/paper-trading/scenario-jobs/{job_id}").get_json()["data"]
        if job["status"] not in ("queued", "running"):
            break
        time.sleep(.01)
    assert job["status"] == "completed"
    loaded = client.get(f"/api/paper-trading/games/{game['game_id']}").get_json()["data"]
    assert loaded["phase"] == "pre_event_decision"
