from copy import deepcopy
from hashlib import sha256
import json

import pytest

from game_assistant.role_scoring.wuwa import adapt_detail, evaluate, marks, picture, present
from game_assistant.role_scoring.wuwa.echo import ROLLS
from game_assistant.role_scoring.wuwa.release import DEFINITIONS, options_for, rules_for
from tests.test_role_scoring_wuwa_release import snapshot


def test_screened_scope_and_independence():
    assert len(DEFINITIONS) == 66
    assert sum(len(options_for(f)) for f in DEFINITIONS) == 88
    assert options_for("1513") == ()
    assert rules_for("1501")["play"] == "个人输出"
    assert rules_for("1506")["play"] == "光噪辅助"
    for form in DEFINITIONS:
        options = options_for(form)
        assert rules_for(form) == options[0]
        assert len({r["play"] for r in options}) == len(options)
        for r in options:
            for part in ("training", "equipment"):
                assert r[part]["status"] == "review"
                assert r[part]["mode"] == r["play"]
                assert r[part]["form"] == form
            assert r["training"]["nodes"] is None
            assert set(r["evidence"]) <= {"raw_detail_positions", "display_aliases"}
        old = deepcopy(options)
        options[0]["training"]["weights"].clear()
        options[0]["equipment"]["mains"][-1][0].clear()
        options[0]["evidence"].clear()
        assert options[1:] == old[1:]
        assert options_for(form) == old


def test_changli_keys():
    r = rules_for("1205")
    common = {k: r[k] for k in ("version", "form", "play", "evidence")}
    for part, key in (("training", "4b36d82b716aeec1"), ("equipment", "a0d93d39d2f94f13")):
        raw = json.dumps({**common, part: r[part]}, sort_keys=True)
        assert sha256(raw.encode()).hexdigest()[:16] == key


def sample_for(r):
    p = snapshot()
    p["character_id"] = r["form"]
    role = p["data"]["role"]
    role["role_id"] = int(r["form"])
    role["role_name"] = r["evidence"].get("display_aliases", [r["training"]["name"]])[0]
    e = r["equipment"]
    keys = sorted(e["weights"], key=e["weights"].get, reverse=True)[:5]
    mains = [s for fee, opts in zip(dict.fromkeys(e["cost"]), e["mains"], strict=True)
             for s in (opts[0] if opts else ["防御"] * e["cost"].count(fee))]
    slots = p["data"]["phantom_data"]["equip_phantom_list"]
    for slot, cost, main in zip(slots, e["cost"], mains, strict=True):
        slot["cost"] = int(cost)
        slot["main_props"][0]["attribute_name"] = main
        for key, prop in zip(keys, slot["sub_props"], strict=True):
            value = f"{ROLLS[key][-1] / 10:g}" + ("" if key.startswith("固定") else "%")
            prop.update(attribute_name=key.removeprefix("固定"), attribute_value=value)
    return p


def observe(p, r):
    return adapt_detail(p, account_id="ACCOUNT", server_id="SERVER", character_id=r["form"],
                        observed_at="2026-12-27T00:00:00Z", game_version=r["version"],
                        mode=r["play"], evidence=r["evidence"])


@pytest.mark.parametrize("r", [r for form in DEFINITIONS for r in options_for(form)],
                         ids=lambda r: r["form"] + r["play"])
def test_each_play(r):
    obs = observe(sample_for(r), r)
    tr, eq = (dict(r[k], status="approved") for k in ("training", "equipment"))
    result = evaluate(obs, training_template=tr, equipment_template=eq)
    assert result["training"]["known_score"] == 37.75
    assert result["training"]["score"] is None
    assert result["training"]["missing_weight"] == 60
    assert result["equipment"]["score"] == 250
    assert result["equipment"]["grade"] == "ACE"
    assert picture(result)["play"] == r["play"]
    assert "250.00" in picture(result)["gear"]
    web = "\n".join(present(result)["lines"])
    assert "37.75" in web and "250.00" in web and "已达推荐" not in web
    assert len(marks(result)) == 5
    for item, mark in zip(obs["echoes"], marks(result), strict=True):
        assert mark["grade"] == "ACE" and mark["tones"][0] == "high"
        assert len(mark["tones"]) == 5
        assert mark["main"] == ("" if item["cost"] == result["equipment"]["conditional_cost"] else "ok")
    assert evaluate(obs, training_template=tr)["training"] == result["training"]
    assert evaluate(obs, equipment_template=eq)["equipment"] == result["equipment"]
    if len(options_for(r["form"])) == 2:
        foreign = next(o for o in options_for(r["form"]) if o["play"] != r["play"])
        mismatch = evaluate(obs, training_template=dict(foreign["training"], status="approved"),
                            equipment_template=dict(foreign["equipment"], status="approved"))
        assert marks(mismatch) == [] and mismatch["training"]["known_score"] is None


def test_unknown_cost_three_does_not_unblock_conditional_cost_four():
    r = rules_for("1303")
    obs = observe(sample_for(r), r)
    obs["echoes"][1]["main_props"] = []
    result = evaluate(obs, equipment_template=dict(r["equipment"], status="approved"))
    assert [m["main"] for m in marks(result)] == ["", "", "", "ok", "ok"]
    assert result["equipment"]["grade"] == "ACE"
