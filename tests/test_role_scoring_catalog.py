"""Use the application lookup end to end. No approval stubs on the happy path."""
from copy import deepcopy
from dataclasses import replace

import pytest

from game_assistant.accounts.models import AccountScope
from game_assistant.adapters.endfield.skland_parse import parse_operator
from game_assistant.adapters.neverness.parse import parse_roles
from game_assistant.config import Settings
from game_assistant.role_scoring.catalog import build_lookup
from game_assistant.role_scoring.projection import Reading, progress_for
from game_assistant.role_scoring.web import with_progress
from tests.test_role_scoring_endfield_release import INSTANCE, PERLICA, payload
from tests.test_role_scoring_nte_release import role_row
from tests.test_role_scoring_wuwa_release import snapshot

LEVELS = "wuthering_waves:1205:training:4b36d82b716aeec1"
ECHO = "wuthering_waves:1205:equipment:a0d93d39d2f94f13"
BOARD = "nte:1052:equipment:c376cc56549b0198"
OPERATOR = "endfield:chr_0004_pelica:training:b26d1f1a06399b3f"
ENABLED = ",".join((LEVELS, ECHO, BOARD, OPERATOR))
SCOPE = AccountScope("test-user", "test-account", "test-role")
STAMP = "2026-12-27T10:00:00+08:00"
GAMES = ("nte", "wuthering_waves", "endfield")


def reading(game):
    if game == "nte":
        data = parse_roles({"data": [role_row()]}).entries[0].model_dump()
        character = data["id"]
    elif game == "endfield":
        data = parse_operator(payload())
        character = INSTANCE
    else:
        data, character = snapshot(), "1205"
    return dict(game=game, scope=SCOPE, info=dict(game=game, game_uid="ACCOUNT", server="SERVER"),
                character=character, observed_at=STAMP, data=data)


def test_switch_is_server_owned_and_invalid_selection_fails_closed(monkeypatch, tmp_path):
    monkeypatch.delenv("GA_ROLE_SCORING_PROFILES", raising=False)
    assert build_lookup(Settings.load(str(tmp_path / "none.toml")).role_scoring_profiles) is None
    for item in ("", " ", "*", "nte:*", "unknown", ",", "nte:1052,bad", "nte:1052,", "nte:1205", None):
        assert build_lookup(item) is None
    for changed in (BOARD[:-1], BOARD + "0", BOARD + ",", BOARD + ",bad"):
        assert build_lookup(changed) is None
    monkeypatch.setenv("GA_ROLE_SCORING_PROFILES", f" {BOARD} ")
    lookup = build_lookup(Settings().role_scoring_profiles)
    assert progress_for(lookup, **reading("nte"))
    assert progress_for(lookup, **reading("endfield")) is None
    for game in GAMES:
        args = reading(game)
        args["data"].update(role_scoring_profiles=ENABLED, role_progress={"lines": ["fake"]})
        assert progress_for(None, **args) is None


def test_reads_are_fresh_and_scoped():
    lookup = build_lookup(ENABLED)
    key = Reading(SCOPE, "nte", "ACCOUNT", "SERVER", "1052", "1052", STAMP)
    first = lookup(key)
    assert first.training is None and first.equipment["status"] == "approved"
    first.equipment["weights"].clear()
    first.evidence["board_complete"] = True
    second = lookup(replace(key, scope=AccountScope("other", "acc", "role")))
    assert first.reading != second.reading and second.equipment["weights"]["critbase"] == 1
    assert "board_complete" not in second.evidence
    assert lookup(replace(key, definition="1003")) is None
    assert lookup(replace(key, game="wuthering_waves")) is None


def test_independent_training_equipment_and_evidence_revisions(monkeypatch):
    from game_assistant.role_scoring.wuwa import release
    inputs = reading("wuthering_waves")
    levels = progress_for(build_lookup(LEVELS), **inputs)
    gear = progress_for(build_lookup(ECHO), **inputs)
    assert not levels.qq.get("marks") and levels.qq["picture"]["gear"] == ""
    assert "marks" not in levels.web
    assert "37.75 / 40" in str(levels.web)
    assert gear.qq["picture"]["summary"] == "" and len(gear.qq["marks"]) == 5
    assert gear.web["marks"] == gear.qq["marks"]
    assert not gear.web["sections"][0]["summary"] and not gear.web["sections"][0]["details"]
    real = release.rules_for

    def updated(definition):
        package = real(definition)
        package["training"]["weapon_target"] = 80
        return package

    monkeypatch.setattr(release, "rules_for", updated)
    assert build_lookup(LEVELS) is None
    assert progress_for(build_lookup(ECHO), **inputs)
    assert release.rules_for("1205")["equipment"]["status"] == "review"


@pytest.mark.parametrize("game,score", [("nte", "99.41"), ("wuthering_waves", "250.00"), ("endfield", "60.28")])
def test_release_from_parser_to_both_clients(game, score):
    args = reading(game)
    original = deepcopy(args)
    report = progress_for(build_lookup(ENABLED), **args)
    assert args == original
    assert report and report.qq
    if game == "endfield":
        assert "marks" not in report.web
    else:
        assert report.web["marks"] == report.qq["marks"]
        assert report.web["marks"][0]["tones"] is not report.qq["marks"][0]["tones"]
    assert "picture" not in report.web
    for output in (report.web, report.qq):
        assert score in str(output)
        for word in ("待核", "待确认", "核对", "不分先后", "未审", "模板", "未提供", "未知",
                     "ACCOUNT", "SERVER", "test-account", "synthetic-instance"):
            assert word not in str(output)
    if game == "nte":
        assert "小计" in report.qq["picture"]["gear"] and "/ 300" not in str(report)
        assert report.qq["picture"]["summary"] == ""
        assert "76.47" in str(report.web) and "SSS" in str(report.web)
    if game == "wuthering_waves":
        assert report.qq["picture"]["score"] is None and "37.75" in str(report.web)
        assert "武器 80 → 90" in str(report.web) and "ACE" in str(report.web)
        assert len(report.qq["marks"]) == 5
    if game == "endfield":
        assert "grade" not in str(report) and "基质" not in str(report)
        assert "战技" in str(report.web)


@pytest.mark.parametrize("game", GAMES)
def test_names_and_missing_or_stale_facts_cannot_enable_a_result(game):
    lookup = build_lookup(ENABLED)
    args = reading(game)
    data = args["data"]
    if game == "wuthering_waves":
        record = data["data"]["role"]
        record["role_name"] = "其他角色"
    else:
        data["name"] = "其他角色"
    assert progress_for(lookup, **args) is None
    args = reading(game)
    if game == "nte":
        args["data"].pop("suit")
    elif game == "wuthering_waves":
        args["data"]["data"] = {"role": {"role_id": 1205}}
    else:
        args["data"] = dict(id=INSTANCE, char_id=PERLICA, name="佩丽卡")
    assert progress_for(lookup, **args) is None
    args = reading(game)
    record = args.pop("data")
    args.pop("observed_at")
    response = {"fetched_at": STAMP, "stale": True, "payload": {"entries": [record]} if game == "nte" else record,
                "operator": record, "role_progress": {"title": "fake", "lines": ["fake"]}}
    assert "role_progress" not in with_progress(response, lookup, **args)
    response["stale"] = False
    assert "role_progress" in with_progress(response, lookup, **args)
    assert "role_progress" not in with_progress(response, build_lookup(""), **args)
