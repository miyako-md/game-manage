"""The released catalog, never raw guide candidates, drives both surfaces."""
from dataclasses import replace

import pytest

from game_assistant.assessment_store import AssessmentStore
from game_assistant.role_scoring.catalog import build_lookup, batch_keys, _options
from game_assistant.role_scoring.projection import Reading, progress_for
from game_assistant.role_scoring.web import with_progress
from tests.test_role_scoring_catalog import SCOPE, STAMP, reading, ENABLED, LEVELS, ECHO, BOARD, OPERATOR


def observation(game, definition, name):
    args = reading(game)
    data = args["data"]
    args["character"] = definition
    if game == "nte":
        data.update(id=definition, name=name)
    else:
        data.update(character_id=definition)
        data["data"]["role"].update(role_id=int(definition), role_name=name)
    return args


def web(lookup, **args):
    data = args.pop("data")
    payload = dict(entries=[data]) if args["game"] == "nte" else data
    result = with_progress(dict(fetched_at=args.pop("observed_at"), payload=payload), lookup, **args)
    report = result.get("role_progress", {})
    return report.get(args["character"]) if args["game"] == "nte" else report


def test_frozen_batch_accepts_only_exact_revisions_and_keeps_first_four(monkeypatch):
    from game_assistant.role_scoring.wuwa import release
    batches = batch_keys()
    assert set(batches) == {"all", "nte", "wuthering_waves", "endfield"}
    rows = list(_options())
    assert len(rows) == len({r[0] for r in rows}) == 176 + 71 + 37
    assert {LEVELS, ECHO, BOARD} <= {r[0] for r in rows}
    assert OPERATOR not in {r[0] for r in rows}
    key = Reading(SCOPE, "endfield", "ACCOUNT", "SERVER", "instance", "chr_0004_pelica", STAMP)
    assert "alternate_ids" not in build_lookup(OPERATOR)(key).training
    assert len(build_lookup(batches["all"])(key).training["alternate_ids"]) == 4
    assert build_lookup(batches["all"] + "," + ENABLED)(key) == build_lookup(batches["all"])(key)
    assert len({r[1] for r in rows}) == 66 + 28 + 37
    for game, batch in batches.items():
        lookup = build_lookup(batch)
        for target in ("nte", "wuthering_waves", "endfield"):
            assert bool(progress_for(lookup, **reading(target))) == (game in (target, "all"))
        assert build_lookup(batch + ",*") is None
        assert build_lookup(batch + "a") is None
    assert build_lookup(batches["all"] + "," + ENABLED)
    monkeypatch.setattr(release, "DEFINITIONS", release.DEFINITIONS[1:])
    assert build_lookup(batches["all"]) is None
    assert build_lookup(batches["wuthering_waves"]) is None
    assert build_lookup(batches["nte"])


def test_no_cross_play_splicing_or_high_score_selection():
    choices = [r for r in _options() if r[1] == ("nte", "1020")]
    assert len(choices) == 4
    key = Reading(SCOPE, "nte", "ACCOUNT", "SERVER", "1020", "1020", STAMP)
    lookup = build_lookup(",".join([choices[3][0], choices[0][0]]))
    assert lookup.plays("nte", "1020") == ("倾陷辅助", "环合辅助")
    assert lookup(key).training and lookup(key).equipment is None
    assert lookup(key, "环合辅助").training is None and lookup(key, "环合辅助").equipment
    assert lookup(key, "未入选") is None
    assert not lookup.plays("nte", "1052")
    assert lookup(replace(key, game="endfield")) is None


@pytest.mark.parametrize("game,definition,alias", [
    ("nte", "1020", "哈妮娅"), ("nte", "1039", "法蒂娅"), ("nte", "1057", "明音凛"), ("nte", "1074", "EXE"),
    *[("wuthering_waves", k, "漂泊者") for k in ("1309", "1310", "1406", "1408", "1501", "1502", "1604", "1605")],
])
def test_approved_alias_requires_exact_definition(game, definition, alias):
    lookup = build_lookup(batch_keys()["all"])
    report = web(lookup, **observation(game, definition, alias))
    assert report and report["lines"]
    assert not web(lookup, **observation(game, definition, "其他角色"))
    assert not web(lookup, **observation(game, "1052" if game == "nte" else "1205", alias))


def test_rover_form_rejects_an_explicit_element_conflict_on_both_channels():
    from pathlib import Path
    import json

    path = Path(__file__).resolve().parents[1] / "src/game_assistant/qq/role_guides.json"
    guides = json.loads(path.read_text(encoding="utf8"))["guides"]["wuthering_waves"]
    rovers = {r["id"]: r["attribute"] for r in guides if r["name"] == "漂泊者"}
    assert len(rovers) == 8
    lookup = build_lookup(batch_keys()["all"])
    for key, element in rovers.items():
        args = observation("wuthering_waves", key, "漂泊者")
        role = args["data"]["data"]["role"]
        role.update(attribute_name=element, attribute=element)
        assert web(lookup, **args)["form_attribute"] == element and progress_for(lookup, **args).qq
        for field in ("attribute_name", "attribute"):
            role[field] = "热熔"
            assert not web(lookup, **args)
            assert progress_for(lookup, **args) is None
            role[field] = element


def test_qq_roster_cannot_label_a_different_rover_element():
    from tests.test_role_scoring_routes import qq_case, samples

    game = "wuthering_waves"
    part, accounts, service, _ = qq_case(game, batch_keys()["all"])
    data = observation(game, "1309", "漂泊者")["data"]
    accounts.history = lambda scope, subject: {"items": [
        {"subject": subject, "observed_at": STAMP, "payload": data}]}
    for element, expected in (("导电", True), ("热熔", False)):
        part["roles"][0].update(name="漂泊者", role_id="1309", attribute=element)
        context = {}
        answer = service.query(samples.GROUP, "roles", game, role_name="漂泊者", image_context=context)
        assert ("role_progress" in context["render_snapshot"]["display_data"]) is expected
        assert ("导电接力" in answer["text"]) is expected


def test_web_shows_valid_alternatives_and_qq_follows_only_the_saved_choice(tmp_path):
    store = AssessmentStore(tmp_path / "local.db")
    try:
        lookup = build_lookup(batch_keys()["all"], preferences=store)
        args = observation("nte", "1003", "早雾")
        initial = web(lookup, **args)
        assert initial["play"] == "兼顾输出" and initial["marks"]
        assert [item["play"] for item in initial["plays"]] == ["兼顾输出", "纯辅助"]
        assert "report" not in initial["plays"][0]
        alt = initial["plays"][1]["report"]
        assert "plays" not in alt and alt["marks"] == [] and "空幕" not in str(alt)
        store.save_play(SCOPE, "nte", "1003", "纯辅助")
        active = web(lookup, **args)
        assert active["play"] == "纯辅助" and active["marks"] == []
        qq = progress_for(lookup, **args).qq
        assert qq["picture"]["play"] == "纯辅助" and not qq.get("marks")
        assert "兼顾输出" not in str(qq)
        assert web(lookup, **dict(args, scope=replace(SCOPE, role_id="other"))) == initial
        assert store.read(SCOPE, "nte", "1003", "model") == []
        assert store.read(SCOPE, "nte", "1003", "configuration") == []
        store.save_play(SCOPE, "nte", "1003", "已撤回")
        withdrawn = web(lookup, **args)
        assert withdrawn["needs_choice"] and withdrawn["play"] == ""
        assert [row["play"] for row in withdrawn["plays"]] == ["兼顾输出", "纯辅助"]
        assert not withdrawn.get("marks") and not any(c.isdigit() for c in str(withdrawn["lines"]))
        qq = progress_for(lookup, **args).qq
        assert "已停用" in str(qq) and "兼顾输出" not in str(qq)
        single = build_lookup(",".join(k for k, ident, common, *_ in _options()
                                      if ident == ("nte", "1003") and common["play"] == "兼顾输出"),
                              preferences=store)
        assert web(single, **args)["needs_choice"]
        store.save_play(SCOPE, "nte", "1003", "纯辅助")
        args["data"].update(level=None, weapon=None)
        bare = web(lookup, **args)
        assert bare["play"] == "纯辅助" and "marks" in bare and not bare["marks"]
        assert bare["plays"][0]["report"]["marks"]
        assert "兼顾输出" not in str(progress_for(lookup, **args).qq)
    finally:
        store.close()


def test_cloud_play_choice_is_private_and_cannot_approve_other_rules(tmp_path):
    from fastapi.testclient import TestClient
    from game_assistant.cloud_app import create_cloud_app
    from game_assistant.identity.models import Principal
    from game_assistant.models import FetchResult
    from tests.test_account_queries import cloud_settings
    from tests.test_identity import write
    import json

    app = create_cloud_app(cloud_settings(tmp_path, role_scoring_profiles=batch_keys()["nte"]), start_scheduler=False)
    admin = app.state.identity.bootstrap_admin("admin", "Admin-password-123")
    invite = app.state.identity.create_invite(admin)
    with TestClient(app, base_url="https://cloud.example") as client:
        uid = write(client, "/api/identity/register", dict(username="alice", password="Password-alice-123",
                                                           invite=invite)).json()["user_id"]
        body = dict(schema_version=1, entries=[observation("nte", "1003", "早雾")["data"]])

        def seed():
            owner = Principal(uid, False)
            row = app.state.accounts.save_verified(owner, "tajiduo", dict(center_uid="test", role_id="77",
                                                     access_token="test", device_id="test"))
            scope = app.state.accounts.require_scope(owner, row["account_id"], row["role_id"])
            app.state.store.save_scoped(scope, "roles", json.dumps(body), row["version"])
            app.state.store.record_poll_scoped(scope, "roles", FetchResult(ok=True, payload=body), row["version"])
            return scope

        scope = client.portal.call(seed)
        base = f"/api/accounts/{scope.account_id}/roles/{scope.role_id}"
        path = base + "/assessment/nte/1003/play"
        snapshot = base + "/snapshot/roles"
        assert client.get(snapshot).json()["role_progress"]["1003"]["play"] == "兼顾输出"
        selection = {"play": "纯辅助"}
        assert client.put(path, json=selection).status_code == 403
        for bad in ({}, {"play": None}, {"play": "*"}, {"play": "倾陷辅助"}, dict(selection, weights={}),
                    {"play": ["纯辅助"]}):
            assert write(client, path, bad, "put").status_code == 422
        for wrong in (path.replace(scope.account_id, "other"), path.replace("1003", "8888"),
                      path.replace("nte/", "wuthering_waves/")):
            assert write(client, wrong, selection, "put").status_code in (403, 404, 422)
        assert write(client, path, selection, "put").json() == selection
        after = client.get(snapshot).json()
        assert after["role_progress"]["1003"]["play"] == "纯辅助" and after["payload"] == body
        assert app.state.assessments.preferred_play(scope, "nte", "1003") == "纯辅助"
        assert not app.state.assessments.read(scope, "nte", "1003", "model")
        client.cookies.clear()
        assert write(client, path, selection, "put").status_code in (401, 403)


@pytest.mark.parametrize("enabled", [True, False])
def test_desktop_play_requires_selected_guide_and_survives_reopen(tmp_path, enabled):
    from fastapi.testclient import TestClient
    from game_assistant.api import create_app
    from game_assistant.config import Settings
    import json

    settings = Settings(role_scoring_profiles=batch_keys()["all"] if enabled else ENABLED,
                        db_path=str(tmp_path / "local.db"), nte_role_id="77", nte_access_token="test", nte_device_id="test")
    path = "/api/assessment/nte/1020/play"
    body = dict(schema_version=1, entries=[observation("nte", "1020", "哈尼娅")["data"]])
    choice = {"play": "环合辅助"}
    app = create_app(settings=settings, start_scheduler=False)
    app.state.store.save("nte", "roles", json.dumps(body))
    with TestClient(app, base_url="http://127.0.0.1:8010") as client:
        reply = client.put(path, json=choice, headers={"X-Game-Assistant": "1"})
        assert reply.status_code == (200 if enabled else 404)
    app = create_app(settings=settings, start_scheduler=False)
    with TestClient(app, base_url="http://127.0.0.1:8010") as client:
        result = client.get("/api/games/nte/snapshot/roles").json()
        if enabled:
            assert result["role_progress"]["1020"]["play"] == "环合辅助"
        else:
            assert "role_progress" not in result


def test_only_displayed_skill_levels_are_guidance_and_never_count_as_training():
    from game_assistant.role_scoring.display import clean_report
    from game_assistant.qq.role_sheet import with_progress as card_for

    lookup = build_lookup(batch_keys()["all"])
    args = reading("wuthering_waves")
    args["data"]["data"]["skill_list"] = [
        {"skill": {"type": "共鸣技能"}, "level": 7},
        {"skill": {"type": "共鸣回路"}, "level": 10},
        {"skill": {"type": "共鸣解放"}, "level": 8},
        {"skill": {"type": "变奏技能"}, "level": 1},
    ]
    result = progress_for(lookup, **args)
    assert result.qq["skill_notes"] == ["共鸣技能 7 级，推荐 10 级", "共鸣解放 8 级，推荐 10 级"]
    assert "37.75 / 40" in str(result.web)
    assert all(note in str(result.web) for note in result.qq["skill_notes"])
    assert all("可选" not in s for s in result.web["sections"][0]["summary"])
    assert not result.qq["picture"]["optional"] and result.qq["picture"]["score"] is None
    card = card_for({"game": "wuthering_waves", "kind": "detail", "sections": []}, result.qq)
    assert all(note in str(card["sections"]) for note in result.qq["skill_notes"])
    assert "skill_notes" not in progress_for(build_lookup(ECHO), **args).qq
    for invalid in ("raw", ["待核"], ["token: fake"], ["a"] * 6, [{"name": "a"}]):
        assert clean_report(dict(result.qq, skill_notes=invalid)) is None
    args = reading("nte")
    args["data"]["skills"] = [dict(id="ga_jin_ultraskill", name="浮世来潮", type="Proactive", level=11),
                               dict(id="ga_jin_skill", level=8)]
    result = progress_for(lookup, **args)
    assert not result.qq["picture"]["optional"] and not result.qq["picture"]["score"]
    assert "终结 11 级" in str(result.qq["skill_notes"]) and "变轨 8 级" in str(result.web)
    assert "37.47 / 40" in str(result.web)


def test_anna_skill_order_follows_verified_play_without_inventing_levels():
    args = observation("wuthering_waves", "1213", "安娜")
    args["data"]["data"]["skill_list"] = [
        {"skill": {"type": key}, "level": value} for key, value in (
            ("共鸣技能", 2), ("共鸣解放", 8), ("共鸣回路", 9), ("变奏技能", 10))]
    report = progress_for(build_lookup(batch_keys()["all"]), **args)
    assert "共鸣回路 9 级 ＞ 共鸣解放 8 级 ＞ 共鸣技能 2 级" in str(report.qq["skill_notes"])
    assert "变奏技能" not in str(report.qq["skill_notes"])
    assert report.qq["picture"]["score"] is None and len(report.qq["marks"]) == 5
    assert report.qq["skill_notes"][0] in str(report.web)


def test_conflicting_skill_id_drops_only_affected_level_and_masteries_stay_separate():
    from tests.test_role_scoring_endfield_release import parse_operator, payload, SKILLS
    args = reading("endfield")
    lookup = build_lookup(batch_keys()["all"])
    raw = payload()
    raw["userSkills"][SKILLS[1]]["skillId"] = "wrong"
    args["data"] = parse_operator(raw)
    assert next(s for s in args["data"]["skills"] if s["id"] == SKILLS[1])["level"] is None
    result = progress_for(lookup, **args)
    assert result.qq["picture"]["score"] is None
    assert "战技 8 级" not in str(result.qq) and "武器 60 级" in str(result.qq)
    raw["userSkills"][SKILLS[1]].update(skillId=SKILLS[1], level=9)
    raw["userSkills"][SKILLS[3]].update(level=11)
    args["data"] = parse_operator(raw)
    result = progress_for(lookup, **args)
    assert "战技 9 级" in str(result.web) and "终结技 11 级" in str(result.qq)
    assert "未计入小计" in str(result.web)
    assert not result.qq["picture"]["score"]
