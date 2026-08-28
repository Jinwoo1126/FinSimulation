"""Normalize OASIS Reddit/X action logs into paper-market sentiment."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

from .kospi_paper_trading import INVESTOR_GROUPS, TradingError


POSITIVE = {"상승", "호재", "매수", "성장", "개선", "기대", "강세", "bull", "buy", "growth", "beat"}
NEGATIVE = {"하락", "악재", "매도", "위험", "우려", "약세", "손실", "bear", "sell", "risk", "miss"}
CONTENT_ACTIONS = {"CREATE_POST", "CREATE_COMMENT", "QUOTE_POST", "REPOST"}


def _sentiment(text: str) -> float:
    tokens = set(re.findall(r"[가-힣A-Za-z]+", text.lower()))
    positive, negative = len(tokens & POSITIVE), len(tokens & NEGATIVE)
    return round((positive - negative) / max(positive + negative, 1), 4)


def oasis_observations(simulation_root: str, simulation_id: str,
                       agent_groups: dict[str, str], limit: int = 10_000) -> list[dict[str, Any]]:
    if not re.fullmatch(r"sim_[A-Za-z0-9_-]+", simulation_id or ""):
        raise TradingError("올바르지 않은 OASIS 시뮬레이션 ID입니다.")
    mapping = {str(key): value for key, value in agent_groups.items()}
    if any(group not in INVESTOR_GROUPS for group in mapping.values()):
        raise TradingError("에이전트 그룹은 retail, foreign, institution, pension 중 하나여야 합니다.")
    base = Path(simulation_root) / simulation_id
    observations = []
    for platform_dir, platform in (("reddit", "reddit"), ("twitter", "x")):
        path = base / platform_dir / "actions.jsonl"
        if not path.exists():
            continue
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if len(observations) >= limit:
                    break
                try:
                    action = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if action.get("action_type") not in CONTENT_ACTIONS or not action.get("success", True):
                    continue
                group = mapping.get(str(action.get("agent_id")))
                if not group:
                    continue
                args = action.get("action_args") or {}
                content = str(args.get("content") or args.get("post_content") or action.get("result") or "")
                if not content.strip():
                    continue
                observations.append({"investor_group": group, "platform": platform,
                                     "sentiment": _sentiment(content), "engagement": 1,
                                     "agent_id": action.get("agent_id")})
    return observations
