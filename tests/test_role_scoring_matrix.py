"""Exercise every released play through the same two entry points as the client."""

from collections import Counter
from copy import deepcopy
import json
from types import SimpleNamespace

import pytest

from game_assistant.adapters.endfield.skland_parse import parse_operator
from game_assistant.adapters.neverness.parse import parse_roles
from game_assistant.qq import role_sheet
from game_assistant.role_scoring.catalog import _options, batch_keys, build_lookup
from game_assistant.role_scoring.nte.equipment import FLAT
from game_assistant.role_scoring.projection import progress_for
from game_assistant.role_scoring.web import with_progress
from game_assistant.role_scoring.wuwa.rules import SKILLS
from tests.test_role_scoring_catalog import STAMP, reading
from tests.test_role_scoring_endfield_release import payload
from tests.test_role_scoring_nte_release import role_row
from tests.test_role_scoring_wuwa_screening import sample_for

BATCH = "batch:all:88f43c627fad31b8"


def inventory():
    plays = {}
    for _, (game, key), common, section, template in _options():
        pair = plays.setdefault((game, key, common["play"]), dict(common))
        pair[section] = template
    return plays


PLAYS = inventory()


def test_approved_inventory():
    assert batch_keys()["all"] == BATCH
    assert Counter(game for game, _, _ in PLAYS) == dict(wuthering_waves=88, nte=37, endfield=37)
    assert all("training" in item for item in PLAYS.values())
    assert sum("equipment" in item for item in PLAYS.values()) == 122


@pytest.fixture(scope="module")
def profiles():
    choices = {}
    preferences = SimpleNamespace(preferred_play=lambda scope, game, key: choices.get((game, key)))
    return build_lookup(BATCH, preferences=preferences), choices


def observe(game, key, rules):
    args = reading(game)
    train, gear = rules["training"], rules.get("equipment")
    if game == "endfield":
        raw = payload()
        ids = train["skill_ids"]
        raw["charData"].update(id=key, name=train["name"], skills=[{"id": i} for i in ids])
        raw["userSkills"] = {i: {"level": n} for i, n in zip(ids, (1, 8, 6, 6), strict=True)}
        args["data"] = parse_operator(raw)
        return args
    args["character"] = key
    if game == "nte":
        row = dict(role_row(), id=key, name=train["name"])
        if gear and gear.get("main_fit"):
            main = next(iter(gear["main_fit"]))
            row["suit"]["core"][0]["mainProperties"] = [dict(id=main, value="60" if main in FLAT else "20%")]
        data = parse_roles({"data": [row]}).entries[0].model_dump()
        guide = train.get("skill_guide") or {}
        data["skills"] = [dict(id=i, name=name, type="Proactive", level=8)
                          for i, (_, name) in guide.get("ids", {}).items()]
    else:
        data = sample_for(rules)
        data["data"]["skill_list"] = [{"skill": {"type": k}, "level": 8} for k in SKILLS]
    args["data"] = data
    return args


@pytest.mark.parametrize("game,key,play", PLAYS)
def test_every_play_reaches_web_qq_picture_and_fallback(profiles, game, key, play):
    lookup, choices = profiles
    choices[game, key] = play
    rules = PLAYS[game, key, play]
    args = observe(game, key, rules)
    original = deepcopy(args)
    result = progress_for(lookup, **args)
    assert result and result.qq["picture"]["play"] == play
    qq = result.qq
    data = args.pop("data")
    response = {"fetched_at": args.pop("observed_at")}
    response["operator" if game == "endfield" else "payload"] = dict(entries=[data]) if game == "nte" else data
    web = with_progress(response, lookup, **args)["role_progress"]
    if game == "nte":
        web = web[key]
    if len(lookup.plays(game, key)) > 1:
        assert web["play"] == play
        assert tuple(item["play"] for item in web["plays"]) == lookup.plays(game, key)
        assert [item["play"] for item in web["plays"] if "report" not in item] == [play]
    assert all(web[k] == value for k, value in result.web.items())
    assert web.get("marks", []) == qq.get("marks", [])
    entry = dict(id=key, name=rules["training"]["name"]) if game == "wuthering_waves" else data
    detail = data["data"] if game == "wuthering_waves" else None
    source = dict(state="ok", fetched_at=STAMP, stale=False)
    content = role_sheet.role_content(game, entry, source, detail=detail, progress=qq)
    assert role_sheet.clean(content)["role_progress"] == qq
    fallback = role_sheet.with_progress(dict(game=game, kind="detail", sections=[]), qq, detail=detail)
    text = json.dumps(fallback["sections"], ensure_ascii=False)
    assert play in text
    for note in qq.get("skill_notes", []):
        assert any(note in line for line in web["lines"])
        assert note in text
    for word in ("待核", "不分先后", "ACCOUNT", "SERVER", "synthetic-instance"):
        assert word not in str((web, qq, fallback))
    assert original["data"] == data
    if game == "wuthering_waves":
        assert len(qq["marks"]) == 5 and all(mark["grade"] for mark in qq["marks"])
        assert "250" in qq["picture"]["gear"]
    elif game == "nte":
        gear = rules.get("equipment") or {}
        if "weights" in gear:
            assert len(qq["marks"]) == 2 and all(mark["grade"] for mark in qq["marks"])
            assert "小计" in qq["picture"]["gear"]
        else:
            assert not any(mark["score"] for mark in qq.get("marks", []))
        if "skill_guide" in rules["training"]:
            assert qq.get("skill_notes")
    else:
        assert not qq.get("marks") and not qq["picture"]["gear"]
        assert qq["picture"]["score"] is not None
