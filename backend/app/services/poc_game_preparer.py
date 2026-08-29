"""Single-stock POC preparation orchestration."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from .kospi_paper_trading import new_game, set_social_signals
from .oasis_investor_classifier import classify_oasis_simulation
from .oasis_social_bridge import oasis_observations


def prepare_poc_game(payload: dict[str, Any], market_data, simulation_root: str) -> tuple[dict[str, Any], dict[str, Any]]:
    stages = []
    market = market_data.load_game_data(
        payload.get("ticker", ""), payload.get("start_date", ""), payload.get("end_date", ""))
    impact_history = list(market.pop("impact_history", []) or [])
    trading_day_limit = int(payload.get("trading_day_limit", 0) or 0)
    if trading_day_limit:
        if not 1 <= trading_day_limit <= 250:
            raise ValueError("거래일 수는 1~250일 범위여야 합니다.")
        days = market["market_days"]
        if len(days) > trading_day_limit:
            first_kept = len(days) - trading_day_limit
            impact_history.extend(days[:first_kept])
            market["previous_close"] = int(days[first_kept - 1]["close"])
            market["market_days"] = days[first_kept:]
            quality = dict(market.get("quality") or {})
            quality["trading_days"] = len(market["market_days"])
            quality["missing_flow_days"] = sum(
                not day.get("investor_flow") for day in market["market_days"])
            quality["market_flow_fallback_days"] = sum(
                day.get("investor_flow_scope") == "kospi_market_fallback"
                for day in market["market_days"])
            quality["trading_day_limit"] = trading_day_limit
            market["quality"] = quality
    stages.append({"stage": "market_data", "status": "completed",
                   "detail": market.get("quality", {})})

    game = new_game(
        ticker=market["ticker"], name=market["name"], market_days=market["market_days"],
        previous_close=market["previous_close"],
        impact_history=impact_history,
        initial_cash=int(payload.get("initial_cash", 100_000_000)),
        persona_counts=payload.get("persona_counts"),
        fee_rate=float(payload.get("fee_rate", 0.00015)),
        sell_tax_rate=float(payload.get("sell_tax_rate", 0.0018)),
        slippage_bps=float(payload.get("slippage_bps", 5.0)),
        llm_enabled=bool(payload.get("llm_enabled", True)),
    )
    game["data_source"] = "finverse_postgresql"
    game["ontology_snapshot"] = market.get("ontology_snapshot", {})
    game["ontology_coverage"] = market.get("ontology_coverage", {})
    game["market_data_quality"] = market.get("quality", {})
    stages.append({"stage": "game_engine", "status": "completed"})

    simulation_id = str(payload.get("simulation_id") or "").strip()
    if simulation_id:
        game["oasis_overrides"] = {str(key): value for key, value in
                                   (payload.get("agent_group_overrides") or {}).items()}
        classification = classify_oasis_simulation(
            simulation_root, simulation_id, game["oasis_overrides"])
        game["oasis_classification"] = classification
        observations = oasis_observations(
            simulation_root, simulation_id, classification["agent_groups"])
        if observations:
            first_day = game["market_days"][0]["trade_date"]
            set_social_signals(game, first_day, observations)
        stages.append({"stage": "oasis_profiles", "status": "completed",
                       "detail": {"counts": classification["counts"],
                                  "observations": len(observations)}})
    else:
        stages.append({"stage": "oasis_profiles", "status": "skipped",
                       "detail": "simulation_id가 없어 규칙 기반 시장 페르소나만 사용"})
    game["preparation"] = {"status": "completed", "prepared_at": datetime.now().isoformat(),
                           "stages": stages}
    return game, game["preparation"]
