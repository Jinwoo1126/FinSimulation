"""Deterministic, explainable classification of OASIS profiles."""

from __future__ import annotations

import csv
import json
from pathlib import Path
import re
from typing import Any

from .kospi_paper_trading import INVESTOR_GROUPS, TradingError


KOREA = {"south korea", "korea", "대한민국", "한국", "kr"}
PENSION = {"pension", "연기금", "국민연금", "retirement fund", "sovereign wealth"}
INSTITUTION = {"asset manager", "investment bank", "institutional", "fund manager",
               "securities", "insurance", "bank", "hedge fund", "mutual fund",
               "자산운용", "증권", "보험", "은행", "기관투자", "펀드매니저", "운용사"}
INDIVIDUAL = {"retail investor", "individual investor", "trader", "student", "employee",
              "개인투자", "주식투자자", "직장인", "학생", "전업투자"}


def _profile_text(profile: dict[str, Any]) -> str:
    values = [profile.get(key, "") for key in
              ("name", "username", "bio", "persona", "user_char", "description",
               "profession", "country", "source_entity_type")]
    values.extend(profile.get("interested_topics") or [])
    return " ".join(str(value) for value in values if value).casefold()


def classify_profile(profile: dict[str, Any]) -> dict[str, Any]:
    text = _profile_text(profile)
    country = str(profile.get("country") or "").strip().casefold()
    evidence = []
    pension_hits = sorted(term for term in PENSION if term in text)
    institution_hits = sorted(term for term in INSTITUTION if term in text)
    individual_hits = sorted(term for term in INDIVIDUAL if term in text)
    is_korean = not country or country in KOREA or any(term in country for term in KOREA)

    if pension_hits:
        group, confidence = "pension", min(.98, .78 + .04 * len(pension_hits))
        evidence.extend(pension_hits[:3])
    elif institution_hits and not is_korean:
        group, confidence = "foreign", min(.95, .70 + .04 * len(institution_hits))
        evidence.extend([f"해외 소재: {country or '프로필 문맥'}", *institution_hits[:3]])
    elif institution_hits and is_korean:
        group, confidence = "institution", min(.95, .72 + .04 * len(institution_hits))
        evidence.extend(institution_hits[:3])
    elif individual_hits:
        group, confidence = "retail", min(.90, .65 + .04 * len(individual_hits))
        evidence.extend(individual_hits[:3])
    else:
        group, confidence = "unclassified", .0
        evidence.append("분류에 충분한 기관·직업 근거 없음")
    return {"investor_group": group, "confidence": round(confidence, 3),
            "evidence": evidence, "method": "deterministic_profile_rules"}


def _read_profiles(simulation_dir: Path) -> list[dict[str, Any]]:
    profiles = []
    reddit = simulation_dir / "reddit_profiles.json"
    twitter = simulation_dir / "twitter_profiles.csv"
    if reddit.exists():
        data = json.loads(reddit.read_text(encoding="utf-8"))
        if isinstance(data, list):
            profiles.extend({**row, "platform": "reddit"} for row in data if isinstance(row, dict))
    if twitter.exists():
        with twitter.open("r", encoding="utf-8-sig", newline="") as handle:
            profiles.extend({**row, "platform": "x"} for row in csv.DictReader(handle))
    return profiles


def classify_oasis_simulation(simulation_root: str, simulation_id: str,
                               overrides: dict[str, str] | None = None) -> dict[str, Any]:
    if not re.fullmatch(r"sim_[A-Za-z0-9_-]+", simulation_id or ""):
        raise TradingError("올바르지 않은 OASIS 시뮬레이션 ID입니다.")
    overrides = {str(key): value for key, value in (overrides or {}).items()}
    if any(group not in INVESTOR_GROUPS for group in overrides.values()):
        raise TradingError("수동 분류는 retail, foreign, institution, pension만 허용됩니다.")
    rows = _read_profiles(Path(simulation_root) / simulation_id)
    if not rows:
        raise TradingError(f"OASIS 프로필 파일을 찾을 수 없습니다: {simulation_id}")
    identities: dict[str, dict[str, Any]] = {}
    for row in rows:
        identity = str(row.get("username") or row.get("name") or row.get("user_id", "")).strip().casefold()
        if not identity:
            continue
        merged = identities.setdefault(identity, {"profiles": [], "platforms": set(), "agent_ids": set()})
        merged["profiles"].append(row)
        merged["platforms"].add(row["platform"])
        merged["agent_ids"].add(str(row.get("user_id", "")))
    classifications, agent_groups = [], {}
    for identity, merged in identities.items():
        combined = {"name": identity, "bio": " ".join(_profile_text(row) for row in merged["profiles"]),
                    "country": next((row.get("country") for row in merged["profiles"] if row.get("country")), "")}
        result = classify_profile(combined)
        overridden = next((overrides[agent] for agent in merged["agent_ids"] if agent in overrides), None)
        if overridden:
            result = {"investor_group": overridden, "confidence": 1.0,
                      "evidence": ["사용자 수동 수정"], "method": "manual_override"}
        for agent_id in merged["agent_ids"]:
            if result["investor_group"] != "unclassified" and agent_id:
                agent_groups[agent_id] = result["investor_group"]
        classifications.append({"identity": identity, "agent_ids": sorted(merged["agent_ids"]),
                                "platforms": sorted(merged["platforms"]), **result})
    counts = {group: sum(item["investor_group"] == group for item in classifications)
              for group in (*INVESTOR_GROUPS, "unclassified")}
    return {"simulation_id": simulation_id, "classifications": classifications,
            "agent_groups": agent_groups, "counts": counts}
