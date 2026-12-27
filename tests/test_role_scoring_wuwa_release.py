"""Synthetic getRoleDetail input. Only the test copy of each template is approved."""
import pytest

from game_assistant.adapters.wuthering_waves.detail_parse import normalize
from game_assistant.role_scoring.wuwa import adapt_detail, evaluate, picture, present
from game_assistant.role_scoring.wuwa.release import DEFINITIONS, rules_for


def snapshot():
    def prop(name, value):
        return {"attributeName": name, "attributeValue": value}

    def echo(i, cost):
        return dict(cost=cost, quality=5, level=25, phantomProp=dict(phantomId=390080005 + i),
                    mainProps=[prop("暴击伤害" if cost == 4 else "攻击", "22%")],
                    subProps=[prop("暴击", "10.5%"), prop("暴击伤害", "21%"),
                              prop("攻击", "11.6%"), prop("攻击", "60"),
                              prop("共鸣技能伤害加成", "11.6%")])

    data = normalize(dict(role=dict(roleId=1205, level=90), level=90,
                          weaponData=dict(weapon=dict(weaponId=1), level=80, breach=6),
                          skillList=[dict(skill=dict(type="共鸣技能"), level=10)],
                          phantomData=dict(equipPhantomList=[echo(i, cost)
                                           for i, cost in enumerate([4, 3, 3, 1, 1])])))
    return dict(schema_version=1, character_id="1205", role_id="ACCOUNT", server_id="SERVER",
                provenance=dict(source="https://api.kurobbs.com", endpoint="getRoleDetail"), data=data)


def run(payload, *, status="approved", **override):
    rules = rules_for("1205")
    for part in ("training", "equipment"):
        rules[part]["status"] = status
    args = dict(account_id="ACCOUNT", server_id="SERVER", character_id="1205",
                observed_at="2026-09-16T04:00:00Z", game_version=rules["version"],
                mode=rules["play"], evidence=rules["evidence"])
    obs = adapt_detail(payload, **(args | override))
    return evaluate(obs, training_template=rules["training"], equipment_template=rules["equipment"])


def test_review_is_independent_and_scoped():
    assert len(set(DEFINITIONS)) == len(DEFINITIONS) == 66
    assert all(rules_for(k) is None for k in ("1214", "1513", "长离", "1205 ", 1205))
    r = rules_for("1205")
    assert r["form"] == "1205" and r["play"] == "速切输出"
    r["equipment"]["weights"]["暴击"] = 0
    r["training"]["weights"].clear()
    r["evidence"]["positions"] = True
    assert rules_for("1205")["equipment"]["weights"]["暴击"] == 100
    assert rules_for("1205")["training"]["weights"] == [5, 20, 15, 15, 5]
    assert "positions" not in rules_for("1205")["evidence"]
    result = run(snapshot(), status="review")
    assert all(result[k]["template_status"] == "incompatible" for k in ("training", "equipment"))


def test_approved_copy_role_weapon_only_and_full_raw_list():
    result = run(snapshot())
    t, e = result["training"], result["equipment"]
    assert t["levels"] == {"角色": 90, "武器": 80}
    assert t["known_score"] == 37.75 and t["score"] is None and t["missing_weight"] == 60
    assert t["recommendation"] == "pending" and t["required"][0]["step"] == "突破待核"
    web = "\n".join(present(result)["lines"])
    assert "已知小计 37.75" in web and "武器 80 → 90" in web and "共鸣技能等级待核" in web
    assert "已达推荐" not in web
    assert e["score"] == 250 and e["grade"] == "ACE"
    assert all(i["grade"] == "ACE" for i in e["items"])
    assert "ACE" in picture(result)["gear"]


@pytest.mark.parametrize("args", [dict(mode="辅助"), dict(game_version="unknown"),
                                  dict(character_id="1206"), dict(account_id="OTHER")])
def test_no_cross_match(args):
    result = run(snapshot(), **args)
    assert all(result[k]["known_score"] is None for k in ("training", "equipment"))


@pytest.mark.parametrize("fault", ["null", "source", "endpoint", "duplicate", "unit", "position", "short"])
def test_no_set_on_conflict_or_incomplete(fault):
    p = snapshot()
    slots = p["data"]["phantom_data"]["equip_phantom_list"]
    if fault == "null":
        slots[1] = None
    elif fault in ("source", "endpoint"):
        del p["provenance"][fault]
    elif fault == "duplicate":
        slots[0]["instance_id"] = slots[1]["instance_id"] = "same"
    elif fault == "unit":
        slots[1]["sub_props"][0]["attribute_value"] = "10.5"
    elif fault == "position":
        slots[1]["position"] = 1
    else:
        slots.pop()
    e = run(p)["equipment"]
    assert e["score"] is None and "grade" not in e
    assert e["items"][2]["position"] == 3 and e["items"][2]["score"] == 50
    if fault in ("null", "unit"):
        assert e["items"][1]["score"] is None


def test_existing_golden_through_in_memory_history():
    import sqlite3
    from contextlib import closing
    from threading import Lock

    from game_assistant.wuwa_history import WuwaHistory
    from game_assistant.wuwa_role_detail import archived_role_detail
    from tests.test_assessment_routes import detail_snapshot

    p = snapshot()
    p["data"]["phantom_data"] = detail_snapshot().payload["phantom_data"]
    with closing(sqlite3.connect(":memory:")) as conn:
        archive = WuwaHistory(conn, Lock())
        for incomplete in (False, True):
            if incomplete:
                p["data"]["phantom_data"]["equip_phantom_list"][1] = None
            assert archive.capture("role_detail", p, expected=("ACCOUNT", "SERVER")) == 1
            rows = archive.read("ACCOUNT", "SERVER", "role_detail", subject="1205")["items"]
            retained, _ = archived_role_detail(rows, "1205")
            assert retained == p
            result = run(retained)
            e = result["equipment"]
            if incomplete:
                assert e["score"] is None and e["items"][1]["score"] is None
                assert e["items"][2]["position"] == 3 and e["items"][2]["grade"] == "B"
            else:
                assert (e["score"], e["grade"]) == (161.72, "A")
                assert [item["grade"] for item in e["items"]] == ["SS", "S", "B", "ACE", "C"]
                card = picture(result)
                assert card["summary"] == "角色和武器 37.75 / 40" and not card["state"]
                assert card["score"] is None and card["required"] == ["武器 80 → 90"]
                assert card["gear"] == "声骸品质 161.72 / 250（A）"


def golden_echoes():
    from tests.test_assessment_routes import detail_snapshot

    p = snapshot()
    p["data"]["phantom_data"] = detail_snapshot().payload["phantom_data"]
    return p, p["data"]["phantom_data"]["equip_phantom_list"]


def test_changli_main_only_reordered():
    from game_assistant.role_scoring.wuwa import marks

    p, slots = golden_echoes()
    for index in (5, 1):
        if index == 1:
            slots.reverse()
        result = run(p)
        line = f"第 {index} 件（1 费）换攻击百分比"
        assert any(line in s for s in picture(result)["equipment"])
        assert "主属性匹配 4/5" in picture(result)["equipment"]
        assert marks(result)[index - 1]["main"] == "change"
        web = "\n".join(present(result)["lines"])
        assert line in web and all(word not in web for word in ("首位", "合鸣", "溢出"))
        assert result["equipment"]["score"] == 161.72


def test_both_attack_or_missing_three_cost():
    from game_assistant.role_scoring.wuwa import marks

    p, slots = golden_echoes()
    slots[1]["main_props"][0]["attribute_name"] = "攻击"
    result = run(p)
    assert all(not m["main"] for m in marks(result)[1:3])
    assert any("3 费主属性可凑热熔伤害" in s for s in picture(result)["equipment"])
    slots[2]["main_props"] = []
    result = run(p)
    assert all(not m["main"] for m in marks(result)[1:3])
    assert not any("主属性匹配" in s or "3 费主属性可凑" in s for s in picture(result)["equipment"])
    assert result["equipment"]["score"] == 161.72
    assert any("第 5 件（1 费）换攻击百分比" in s for s in picture(result)["equipment"])


@pytest.mark.parametrize("fault", ["missing", "flat", "conflict", "fee", "order", "partial"])
def test_limited_main_evidence(fault):
    p, slots = golden_echoes()
    if fault == "missing":
        slots[3] = None
    elif fault == "flat":
        slots[4]["main_props"].pop(0)
    elif fault == "conflict":
        slots[4]["main_props"][1]["attribute_name"] = "攻击"
    elif fault == "fee":
        slots[4]["cost"] = 3
    elif fault == "order":
        slots[3]["position"] = 5
    else:
        slots[4]["sub_props"] = []
    result = run(p)
    lines = picture(result)["equipment"]
    if fault in ("missing", "order", "partial"):
        assert result["equipment"]["score"] is None
    else:
        assert result["equipment"]["score"] == 161.72
    if fault == "partial":
        assert any("第 5 件（1 费）主属性可选攻击百分比" in s for s in lines)
    else:
        assert not any("主属性匹配" in s or "第 5 件（1 费）换" in s for s in lines)


def test_dual_fusion_and_fixed_value_only_at_max_level():
    p, slots = golden_echoes()
    slots[2]["main_props"][0]["attribute_name"] = "热熔伤害加成"
    slots[4]["main_props"][0]["attribute_name"] = "攻击"
    slots[4]["main_props"][0]["attribute_value"] = "18%"
    slots[4].update(quality=5, level=25)
    assert "主属性匹配 5/5" in picture(run(p))["equipment"]
    slots[4]["main_props"][1]["attribute_value"] = "1800"
    assert not any("主属性匹配" in s for s in picture(run(p))["equipment"])
    slots[4].update(level=20, sub_props=[])
    result = run(p)
    assert "主属性匹配 5/5" in picture(result)["equipment"]
    assert result["equipment"]["score"] is None
