"""LLM narrative report for a completed event-driven simulation."""

from __future__ import annotations

import json
from typing import Any, Callable

from .llm_market_simulator import LLMMarketUnavailable, _parse_json
from .scenario_investor_analyzer import analyze_scenario_investor


def enforce_verified_report_metrics(report: dict[str, Any],
                                    metrics: dict[str, Any]) -> dict[str, Any]:
    """Correct the common 100x total-return narration error without hiding it."""
    total = float(metrics["total_return_pct"])
    scaled = total * 100
    summary = str(report.get("executive_summary") or "")
    patterns = {f"{scaled:.2f}%", f"{scaled:.3f}%", f"{scaled:.4f}%"}
    corrected = summary
    for value in patterns:
        corrected = corrected.replace(value, f"{total:.4f}%")
    if corrected != summary:
        report["raw_executive_summary"] = summary
        report["executive_summary"] = corrected
        report.setdefault("metric_corrections", []).append({
            "field": "executive_summary", "reason": "100x_percentage_scale_error",
            "verified_value_pct": total,
        })
    # A verified deterministic line always takes precedence over narrative text.
    report["quantitative_summary"] = (
        f"검증된 총 수익률 {total:.4f}%, "
        f"최대 가격 낙폭 {float(metrics['max_price_drawdown_pct']):.4f}%, "
        f"사용자 거래 {int(metrics['trade_count'])}회"
    )
    return report


def generate_llm_scenario_report(game: dict[str, Any],
                                 chat: Callable[..., str] | None = None) -> dict[str, Any]:
    base = analyze_scenario_investor(game)
    context = {
        "ticker": game["ticker"], "name": game["name"],
        "scenario_premise": game.get("scenario_premise", ""),
        "events": [{"sequence": event["sequence"], "title": event["title"],
                    "description": event["description"], "event_date": event.get("event_date")}
                   for event in game.get("revealed_events", [])],
        "released_signal_timeline": game.get("released_signals", []),
        "psychology_history": game.get("psychology_history", []),
        "price_history": game.get("price_history", []),
        "user_fills": [{key: fill.get(key) for key in
                        ("event_id", "phase", "side", "quantity", "price",
                         "rationale", "confidence", "realized_pnl")}
                       for fill in game.get("fills", [])],
        "agent_rounds": [{"label": row["label"], "market_date": row.get("market_date"),
                          "phase": row.get("phase"), "return_pct": row["return_pct"],
                          "order_imbalance": row["order_imbalance"],
                          "market_pressure": row.get("market_pressure"),
                          "return_components_pct": row.get("return_components_pct", {}),
                          "psychology": row.get("psychology", {}),
                          "market_summary": row.get("market_summary", "")}
                         for row in game.get("agent_rounds", [])],
        "quantitative_assessment": base,
    }
    messages = [
        {"role": "system", "content": "한국 주식 교육용 시뮬레이션 분석가다. 결과론적 비난과 투자 권유를 피하고, 이벤트 전후 의사결정 과정을 근거 중심으로 평가한다. 입력의 백분율은 이미 % 단위이므로 100을 곱하거나 나누지 말고 그대로 인용한다. 수치를 재계산하지 않는다. 반드시 JSON 객체만 반환한다."},
        {"role": "user", "content": f"""다음 완료된 가상 시나리오를 분석하라.
{json.dumps(context, ensure_ascii=False)}
반환 형식:
{{"executive_summary":"전체 결과 3~5문장","investor_profile":"투자 성향 설명",
"event_reviews":[{{"event":"이벤트명","market_reaction":"시장 반응",
"user_decision":"사용자 전후 판단","lesson":"교육 포인트"}}],
"strengths":["잘한 판단"],"risk_patterns":["주의할 행동"],
"action_plan":["다음 훈련에서 적용할 구체적 원칙"]}}"""},
    ]
    if chat is None:
        from ..utils.llm_client import LLMClient
        chat = LLMClient().chat

    try:
        raw = chat(messages, temperature=.35, max_tokens=5000,
                   response_format={"type": "json_object"})
    except Exception as exc:
        raise LLMMarketUnavailable("LLM 종합 투자 보고서 생성에 실패했습니다.") from exc
    report = _parse_json(raw)
    required = ("executive_summary", "investor_profile", "event_reviews",
                "strengths", "risk_patterns", "action_plan")
    if any(key not in report for key in required):
        raise LLMMarketUnavailable("LLM 종합 보고서에 필수 항목이 누락됐습니다.")
    metrics = base["metrics"]
    report["verified_metrics"] = metrics
    return enforce_verified_report_metrics(report, metrics)
