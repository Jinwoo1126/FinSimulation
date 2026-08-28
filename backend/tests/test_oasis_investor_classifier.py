import csv
import json

from app.services.oasis_investor_classifier import classify_oasis_simulation


def test_profiles_are_merged_and_foreign_means_foreign_institution(tmp_path):
    simulation = tmp_path / "sim_profiles"
    simulation.mkdir()
    (simulation / "reddit_profiles.json").write_text(json.dumps([
        {"user_id": 1, "username": "retail_one", "profession": "직장인 개인투자자", "country": "South Korea"},
        {"user_id": 2, "username": "global_fund", "profession": "Asset Manager", "country": "United States"},
        {"user_id": 3, "username": "foreign_person", "profession": "Engineer", "country": "United States"},
        {"user_id": 4, "username": "nps", "bio": "국민연금 연기금 운용역", "country": "South Korea"},
    ], ensure_ascii=False), encoding="utf-8")
    with (simulation / "twitter_profiles.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["user_id", "name", "username", "user_char", "description"])
        writer.writeheader()
        writer.writerow({"user_id": 2, "name": "Global Fund", "username": "global_fund",
                         "user_char": "institutional fund manager", "description": "macro"})

    result = classify_oasis_simulation(str(tmp_path), "sim_profiles")
    assert result["agent_groups"]["1"] == "retail"
    assert result["agent_groups"]["2"] == "foreign"
    assert result["agent_groups"]["4"] == "pension"
    assert "3" not in result["agent_groups"]
    assert result["counts"]["unclassified"] == 1
    global_fund = next(row for row in result["classifications"] if row["identity"] == "global_fund")
    assert global_fund["platforms"] == ["reddit", "x"]


def test_manual_override_is_explainable(tmp_path):
    simulation = tmp_path / "sim_override"
    simulation.mkdir()
    (simulation / "reddit_profiles.json").write_text(
        json.dumps([{"user_id": 9, "username": "unknown"}]), encoding="utf-8")
    result = classify_oasis_simulation(str(tmp_path), "sim_override", {"9": "institution"})
    row = result["classifications"][0]
    assert row["investor_group"] == "institution"
    assert row["method"] == "manual_override"
