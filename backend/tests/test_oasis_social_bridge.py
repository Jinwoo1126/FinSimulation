import json

from app.services.oasis_social_bridge import oasis_observations


def test_oasis_reddit_and_twitter_logs_become_investor_observations(tmp_path):
    simulation = tmp_path / "sim_demo"
    (simulation / "reddit").mkdir(parents=True)
    (simulation / "twitter").mkdir()
    (simulation / "reddit" / "actions.jsonl").write_text(json.dumps({
        "agent_id": 1, "action_type": "CREATE_POST", "success": True,
        "action_args": {"content": "성장 기대 호재 매수"}
    }, ensure_ascii=False) + "\n", encoding="utf-8")
    (simulation / "twitter" / "actions.jsonl").write_text(json.dumps({
        "agent_id": 2, "action_type": "CREATE_POST", "success": True,
        "action_args": {"content": "risk and sell, bearish"}
    }) + "\n", encoding="utf-8")

    rows = oasis_observations(str(tmp_path), "sim_demo", {"1": "retail", "2": "foreign"})
    assert len(rows) == 2
    assert next(row for row in rows if row["platform"] == "reddit")["sentiment"] > 0
    assert next(row for row in rows if row["platform"] == "x")["sentiment"] < 0
