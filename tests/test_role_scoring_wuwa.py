"""Synthetic records only. No account store, old assessment model or network."""
from collections import Counter
from copy import deepcopy
from itertools import combinations, product
import json
from math import prod

import pytest

from game_assistant.role_scoring.wuwa import adapt_detail, candidates, evaluate, marks, picture, present
from game_assistant.role_scoring.wuwa.echo import ROLLS, denominator
from game_assistant.role_scoring.wuwa._effects import LEADS, SONATAS
from game_assistant.role_scoring.wuwa.rules import SKILLS, SLOTS

TRAINING, EQUIPMENT = candidates()
STAMP = "2026-12-26T01:00:00+08:00"
MODE = "速切输出"


def approved(table, form="1205", mode=MODE):
    row = next(t for t in table if t["form"] == form and
               (t["mode"] == mode or table is TRAINING and form == "1109"))
    return dict(deepcopy(row), status="approved", version="synthetic", game_version="demo", nodes=[])


def props(text):
    return [dict(attribute_name=k, attribute_value=v)
            for k, v in (pair.split("=") for pair in text.split())]


def payload(form="1205", levels=(1, 9, 10, 10, 1), weapon=80):
    subs = [
        "暴击=8.1% 暴击伤害=16.2% 攻击=10.1% 共鸣技能伤害加成=9.4% 攻击=40",
        "暴击=9.3% 暴击伤害=17.4% 攻击=8.6% 共鸣效率=10.8% 共鸣解放伤害加成=8.6%",
        "暴击=6.9% 暴击伤害=13.8% 生命=470 防御=10.9% 攻击=50",
        "暴击=10.5% 暴击伤害=21% 攻击=11.6% 共鸣技能伤害加成=11.6% 攻击=60",
        "暴击伤害=12.6% 共鸣效率=6.8% 普攻伤害加成=6.4% 重击伤害加成=7.1% 防御=50",
    ]
    mains = ["暴击=22% 攻击=150", "热熔伤害加成=30% 攻击=100", "攻击=30% 攻击=100",
             "攻击=18% 生命=2280", "生命=22.8% 生命=2280"]
    echoes = [dict(level=25, quality=5, instance_id=i, cost=cost,
                   phantom_prop=dict(phantom_id=100+i, name="梦魇·燎照之骑" if i == 1 else "合成", cost=cost),
                   fetter_detail=dict(name="熔山裂谷", num=5), main_props=props(main), sub_props=props(sub))
              for i, (cost, main, sub) in enumerate(zip([4, 3, 3, 1, 1], mains, subs), 1)]
    data = dict(role=dict(role_id=int(form), level=90, chain_unlock_num=2), level=90,
                weapon_data=dict(weapon=dict(weapon_id=21), level=weapon, breach=6),
                skill_list=[dict(skill=dict(type=k), level=v) for k, v in reversed(list(zip(SKILLS, levels)))],
                phantom_data=dict(equip_phantom_list=echoes))
    return dict(schema_version=1, role_id="private_uid", server_id="private_server",
                character_id=form, data=data, provenance={})


def observe(raw=None, mode=MODE, **facts):
    raw = raw or payload()
    return adapt_detail(raw, account_id="private_uid", server_id="private_server",
                        character_id=raw["character_id"], observed_at=STAMP, mode=mode,
                        game_version="demo", evidence={"base_levels": True, "positions": True, **facts})


def run(obs, **changes):
    args = (obs["form"], obs["mode"])
    tr = approved(TRAINING, *args)
    tr.update(changes)
    return evaluate(obs, training_template=tr, equipment_template=approved(EQUIPMENT, *args))


def card(r, compact=True):
    return "\n".join(present(r, compact=compact)["lines"])


def test_catalog_combinations_and_mode_mapping():
    assert len(TRAINING) == len({(x["form"], x["mode"]) for x in TRAINING}) == 86
    assert len(EQUIPMENT) == len({(x["form"], x["mode"]) for x in EQUIPMENT}) == 87
    assert len({x["form"] for x in EQUIPMENT}) == 65
    assert Counter(x["evidence"] for x in TRAINING) == {"攻略明示": 11, "交叉建议": 53, "有分歧": 18, "低投入": 4}
    assert all(len(x["weights"]) == 5 and sum(x["weights"]) == 60 for x in TRAINING)
    assert all(x["status"] == "candidate" and x["sources"] for x in TRAINING + EQUIPMENT)
    assert sum(map(len, ROLLS.values())) == 96
    assert sum(prod(map(len, t["mains"])) for t in EQUIPMENT) == 295
    pairs = [p for t in EQUIPMENT for p in t["pairs"]]
    assert Counter(len(s) for _, s in pairs) == {1: 117, 2: 14, 3: 3}
    assert len({lead for lead, _ in pairs}) == 46
    assert len(SONATAS) == 39 and len(LEADS) == 46
    assert sum(LEADS[lead][0] == 3 for lead, _ in pairs) == 13
    assert all(n in SONATAS[k][1] for _, s in pairs for k, n in s.items())
    assert all(sum(s.values()) == 5 for _, s in pairs)
    zeros = 0
    for t in EQUIPMENT:
        assert len(t["weights"]) == 13
        sums = [sum(c) for c in combinations(t["weights"].values(), 5)]
        assert len(sums) == 1287 and max(sums) == denominator(t) == t["denominator"]
        zeros += min(sums) == 0
        r = run(observe(payload(t["form"]), t["mode"]))
        assert r["training"]["status"] == r["equipment"]["status"] == "complete"
    assert zeros == 68
    for form in ("1311", "1603"):
        a, b = [t for t in EQUIPMENT if t["form"] == form]
        assert a["weights"] == b["weights"] and a["conditions"] != b["conditions"]
        assert len({tuple(t["weights"]) for t in TRAINING if t["form"] == form}) == 2
    a, b = [run(observe(payload("1109"), t["mode"])) for t in EQUIPMENT if t["form"] == "1109"]
    assert a["training"] == b["training"] and a["equipment"]["score"] != b["equipment"]["score"]


def test_changli_full_and_compact():
    obs = observe(lead=1)
    r = run(obs)
    json.dumps(r, allow_nan=False)
    t, e = r["training"], r["equipment"]
    assert (t["score"], t["required_gain"], t["remaining"], t["optional_gain"]) == (85.53, 4.47, 14.47, 10)
    assert [i["score"] for i in e["items"]] == [39.21, 37.34, 24.07, 50, 11.10]
    assert (e["score"], e["energy_substats"]) == (161.72, 17.6)
    for compact in (True, False):
        view = card(r, compact)
        for term in ("85.53", "161.72 / 250", "突破待核", "第 5 件生命", "热熔＋攻击", "合鸣件数已凑齐"):
            assert term in view
        assert "private_" not in view and "168.16" not in view
    obs["caps"]["武器"] = dict(limit=80, breach=True)
    assert "先突破" in card(run(obs))
    obs["caps"]["武器"] = dict(limit=90)
    assert "可继续升级" in card(run(obs)) and run(obs)["training"]["score"] == 85.53
    obs["levels"]["武器"] = 90
    assert run(obs)["training"]["score"] == 87.78
    obs["levels"]["共鸣技能"] = 10
    r = run(obs)
    assert r["training"]["score"] == 90 and r["training"]["recommendation"] == "met"
    assert r["equipment"] == e


def test_suisui_and_above_range():
    obs = observe(payload("1110", (1, 8, 6, 9, 7), 90), "治疗与增益")
    t = run(obs)["training"]
    assert (t["score"], t["required_gain"], t["optional_gain"]) == (81.67, 8.89, 9.44)
    assert [a["slot"] for a in t["required"]] == ["共鸣解放", "变奏技能"]
    obs["levels"]["共鸣解放"] = 10
    assert run(obs)["training"]["score"] == 83.89
    obs["levels"]["变奏技能"] = 10
    t = run(obs)["training"]
    assert t["score"] == 90.56 and t["recommendation"] == "met"
    assert [(a["slot"], a["target"]) for a in t["optional"]] == [("共鸣技能", 10), ("共鸣回路", 8), ("常态攻击", 6)]
    obs["levels"]["常态攻击"] = 9
    t = run(obs)["training"]
    assert t["score"] == 95 and t["recommendation"] == "met"
    assert t["optional"][-1]["target"] == 10


def test_nodes_order_and_missing():
    obs = observe()
    grouped = run(obs, priority=[["武器", "共鸣技能"]])
    for compact in (True, False):
        lines = present(grouped, compact=compact)["lines"]
        assert any("武器 80 → 90" in s and "共鸣技能 9 → 10" in s for s in lines)
        assert not any("同优先级" in s or "分先后" in s for s in lines)
    assert "顺序冲突" in card(run(obs, priority=[["武器"], ["武器"]]))
    obs["nodes"]["甲"] = False
    r = run(obs, nodes=["甲"], prerequisites={"共鸣技能": ["甲"], "武器": ["甲"]})
    assert card(r).count("先解锁甲") == 1
    obs["levels"] = {s: 90 if s in SLOTS[:2] else 10 for s in SLOTS}
    t = run(obs, nodes=["甲"])["training"]
    assert t["score"] == 100 and t["recommendation"] == "unmet"
    obs["nodes"].clear()
    assert run(obs, nodes=["甲"])["training"]["recommendation"] == "pending"
    obs["nodes"]["甲"] = True
    assert run(obs, nodes=["甲"])["training"]["recommendation"] == "met"
    obs["levels"]["角色"] = 78
    obs["caps"]["角色"] = dict(limit=80)
    assert "先升到 80" in card(run(obs))
    obs = observe(payload(levels=(1, None, 10, 10, 1)))
    t = run(obs)["training"]
    assert t["score"] is t["remaining"] is None and t["known_score"] == 67.75
    assert t["recommendation"] == "pending" and t["required"][0]["slot"] == "武器"


@pytest.mark.parametrize("value", [None, True, 0, 11, "9", 9.5])
def test_invalid_even_if_on_demand(value):
    t = run(observe(payload(levels=(value, 9, 10, 10, 1))))["training"]
    assert t["status"] == "partial" and t["score"] is None


def test_conflicting_and_absent():
    raw = payload()
    raw["data"]["skill_list"].append(raw["data"]["skill_list"][0])
    raw["data"]["level"] = 89
    raw["data"]["weapon_data"] = {"level": 80}
    t = run(observe(raw))["training"]
    assert t["missing_weight"] == 45
    raw["data"]["weapon_data"] = None
    t = run(observe(raw, unarmed=True))["training"]
    assert t["parts"][1]["score"] == 0 and t["required"][0]["current"] == "未装备"
    raw["data"]["role"]["role_id"] = 1109
    assert not observe(raw)
    raw = payload()
    raw["role_id"] = "wrong"
    assert not observe(raw)


def test_approval_and_legacy_isolation():
    raw = payload()
    raw.update(training_template=approved(TRAINING), equipment_template=approved(EQUIPMENT),
               assessment={"value": 168.16, "grade": "a"}, weights={"暴击": 999})
    original = deepcopy(raw)
    obs = observe(raw)
    obs.update(raw)
    assert evaluate(obs)["training"]["status"] == "unavailable"
    assert evaluate(obs)["training"]["template_status"] == "missing"
    draft = next(t for t in TRAINING if t["form"] == "1205")
    assert evaluate(obs, training_template=draft)["training"]["template_status"] == "candidate"
    assert present(raw["assessment"])["lines"] == []
    for changes in ({"status": "candidate"}, {"game_version": "new"}, {"form": "1109"},
                    {"mode": "站场"}, {"formula": "wuwa-echo-default-v1"}):
        r = evaluate(obs, training_template={**approved(TRAINING), **changes},
                     equipment_template={**approved(EQUIPMENT), **changes})
        assert r["equipment"]["score"] is r["training"]["score"] is None
    assert evaluate(obs, equipment_template=approved(EQUIPMENT))["equipment"]["score"] == 161.72
    assert run(obs, targets=[1]*5)["training"]["score"] == 85.53
    assert raw == original


def test_isolated_evidence_and_no_self_certification():
    raw = payload()
    raw["data"].update(base_levels=True, positions=True, lead=1, nodes={"甲": True})
    obs = observe(raw, positions=False, base_levels=False)
    r = run(obs, nodes=["甲"])
    assert r["training"]["missing_weight"] == 60 and r["equipment"]["score"] is None
    assert "甲解锁状态待核" in card(r)
    obs = observe(raw, base_levels=list(SKILLS[1:]))
    assert run(obs)["training"]["missing_weight"] == 5
    raw["data"]["role"]["chain_unlock_num"] = 0
    raw["data"]["chain_list"] = [dict(order=n, unlocked=n == 1) for n in range(1, 7)]
    assert observe(raw)["chain"] is None
    assert run(observe(raw))["training"]["score"] == 85.53
    raw["data"]["role_attribute_list"] = []
    raw["data"]["phantom_data"]["equip_phantom_list"][0]["quality"] = "private_uid"
    assert "private_uid" not in card(run(observe(raw)), False)


def test_dual_modes_keep_each_difference():
    differences = Counter()
    for form in {x["form"] for x in EQUIPMENT}:
        eq = [x for x in EQUIPMENT if x["form"] == form]
        if len(eq) == 2:
            tr = [approved(TRAINING, form, x["mode"]) for x in eq]
            differences[tr[0]["weights"] != tr[1]["weights"], eq[0]["weights"] != eq[1]["weights"]] += 1
    assert differences == {(True, True): 16, (False, True): 4, (True, False): 2}


def test_picture_contract_and_changli():
    r = run(observe(lead=1))
    original = deepcopy(r)
    p = picture(r)
    assert set(p) == {"play", "score", "state", "summary", "required", "optional", "pending", "gear", "equipment"}
    assert (p["play"], p["score"], p["state"]) == ("速切输出", "85.53", "还能提升")
    assert p["summary"] == "升到推荐等级后 90.00 分"
    assert p["gear"] == "声骸品质 161.72 / 250（A）"
    assert p["required"] == ["武器 80 → 90", "共鸣技能 9 → 10"]
    assert p["optional"] == ["常态攻击、变奏技能 1 → 10"]
    assert p["equipment"] == [
        "主属性匹配 4/5",
        "第 5 件（1 费）换攻击百分比，副词条优先双暴",
        "第 3 件保留双暴，再追攻击百分比",
    ]
    assert marks(r)[0]["tip"] == "保留双暴和攻击百分比，暴击要高于 8.1%"
    assert marks(r)[4]["tip"] == "主属性选攻击百分比，保留暴伤，再追暴击和攻击百分比"
    assert "攻击百分比" in marks(r)[4]["tip"] and "暴伤" in marks(r)[4]["tip"]
    assert r == original and present(r) == present(original)


@pytest.mark.parametrize("limit,edges", [(50, (24, 30, 35, 39, 42, 45)), (250, (120, 150, 175, 195, 210, 225))])
def test_echo_grades_use_displayed_points_and_inclusive_cutoffs(limit, edges):
    from game_assistant.role_scoring.wuwa.echo import quality_grade
    labels = ("C", "B", "A", "S", "SS", "SSS", "ACE")
    assert quality_grade(0, limit) == "C"
    assert quality_grade(limit, limit) == "ACE"
    for edge, lower, higher in zip(edges, labels, labels[1:]):
        assert quality_grade(edge - 0.01, limit) == lower
        assert quality_grade(edge, limit) == higher
        assert quality_grade(edge + 0.01, limit) == higher


def test_echo_grades_follow_their_own_points_on_web_and_qq():
    obs = observe()
    r = run(obs)
    grade_list = ["SS", "S", "B", "ACE", "C"]
    assert r["equipment"]["grade"] == "A"
    assert [m["grade"] for m in marks(r)] == grade_list
    assert [i["grade"] for i in r["equipment"]["items"]] == grade_list
    view = present(r)["sections"][1]
    assert "161.72 / 250（A）" in view["summary"][0]
    for mark in marks(r):
        assert any(line.startswith(f"第 {mark['position']} 件 ·") and
                   f"{mark['score']} / 50（{mark['grade']}）" in line for line in view["details"])
    obs["echoes"][0]["sub_props"].pop()
    obs["echoes"][1] = None
    r = run(obs)
    assert not r["equipment"].get("grade")
    assert "小计" in picture(r)["gear"] and "（" not in picture(r)["gear"]
    assert [(m["position"], m.get("grade")) for m in marks(r)] == [(1, None), (3, "B"), (4, "ACE"), (5, "C")]
    assert not any(" / 250" in s for s in present(r)["lines"])


def test_picture_only_shortens_repeated_secondary_goal():
    obs = observe()
    last = obs["echoes"][4]
    last["main_props"] = props("攻击=18% 生命=2280")
    assert "副词条优先双暴，再看攻击百分比" in "".join(picture(run(obs))["equipment"])
    last["main_props"] = props("生命=22.8% 生命=2280")
    eq = approved(EQUIPMENT)
    eq["weights"]["攻击"] = 100
    eq["denominator"] = sum(sorted(eq["weights"].values())[-5:])
    result = evaluate(obs, equipment_template=eq)
    assert "再看攻击百分比" in "".join(picture(result)["equipment"])
    assert "暴击和攻击百分比" in marks(result)[4]["tip"]
    last["sub_props"] = deepcopy(obs["echoes"][2]["sub_props"])
    assert "保留双暴，再追攻击百分比" in "".join(picture(run(obs))["equipment"])


def test_picture_suisui_priority_and_pending():
    obs = observe(payload("1110", (1, 8, 6, 9, 7), 90), "治疗与增益")
    p = picture(run(obs))
    assert p["score"] == "81.67" and p["summary"] == "升到推荐等级后 90.56 分"
    assert p["required"] == ["共鸣解放 9 → 10", "变奏技能 7 → 10"]
    assert p["optional"] == ["共鸣技能 8 → 10", "共鸣回路 6 → 8", "常态攻击 1 → 6"]
    obs["caps"]["共鸣回路"] = dict(limit=6, breach=True)
    assert "先突破" in "".join(picture(run(obs))["optional"])
    obs["levels"].update(共鸣解放=10, 变奏技能=10)
    p = picture(run(obs))
    assert p["state"] == "已达推荐" and not p["required"]
    p = picture(run(obs, nodes=["甲"]))
    assert p["state"] == "" and p["score"] == "90.56" and not p["pending"]
    obs["levels"]["变奏技能"] = None
    p = picture(run(obs))
    assert p["score"] is None and p["summary"] == "已知小计 70.56 分" and not p["state"]
    p = picture(evaluate(obs))
    assert not any(p.values())
    assert not any(picture({"grade": "a", "score": 168.16}).values())


def test_picture_overview_tracks_actual_slots_without_guessing():
    obs = observe()
    items = obs["echoes"]
    items.reverse()
    lines = picture(run(obs))["equipment"]
    assert lines[0] == "主属性匹配 4/5"
    assert lines[1].startswith("第 1 件（1 费）换攻击百分比")
    items[0]["main_props"] = []
    lines = picture(run(obs))["equipment"]
    assert "主属性匹配" not in "".join(lines) and "第 1 件" not in "".join(lines)
    items[0]["main_props"] = props("攻击=18% 生命=2280")
    items[3]["main_props"] = deepcopy(items[2]["main_props"])
    lines = picture(run(obs))["equipment"]
    assert "主属性匹配" not in "".join(lines) and "热熔" in "".join(lines)
    assert not any("第 3 件" in line or "第 4 件" in line for line in lines)


def test_layout_mismatch_does_not_single_out_a_slot():
    p = picture(run(observe(payload("1409"), "双形态站场")))
    assert p["equipment"] == ["声骸费用可按 4＋4＋1＋1＋1 搭配", "副词条优先双暴"]


def test_picture_prerequisites_and_equipment_limits():
    obs = observe(nodes={"甲": False}, caps={"武器": dict(limit=80, breach=True)})
    obs["echoes"][4]["sub_props"] = None
    p = picture(run(obs, priority=[["武器", "共鸣技能"]], prerequisites={"共鸣技能": ["甲"]}))
    assert "先解锁甲" in p["required"][0] and "先突破" in p["required"][1]
    assert "小计 150.62" in p["gear"] and "/ 250" not in p["gear"]
    assert "第 5 件" in "".join(p["equipment"])
    obs["levels"] = {s: 90 if s in SLOTS[:2] else 10 for s in SLOTS}
    p = picture(run(obs, nodes=["甲"]))
    assert "甲" in p["summary"] and p["state"] == "还能提升"
    assert not p["required"]
    obs["nodes"]["甲"] = True
    assert picture(run(obs, nodes=["甲"]))["state"] == "已练满"


def test_picture_marks_and_safety_across_catalog():
    for t in EQUIPMENT:
        r = run(observe(payload(t["form"]), t["mode"], lead=1))
        p, m = picture(r), marks(r)
        encoded = json.dumps([p, m], ensure_ascii=False)
        assert not any(x in encoded for x in ("先练", "再练", "最后练", "找带", "争取", "以上", "先刷", "新件多带"))
        assert all("同优先级" not in s and "分先后" not in s for s in present(r)["lines"])
        for pos in range(1, 6):
            assert "".join(p["equipment"]).count(f"第 {pos} 件") <= 1
        assert p["pending"] == [] and p["state"] in ("", "还能提升", "已练满", "已达推荐")
        assert not any(x in encoded for x in ("·", "；", ";", "private_", "2026-12-26", "待核", "待确认",
                                              "核对", "未审核", "另核", "并列", "不分先后", "未知", "未提供", "洗掉"))
        assert 2 <= len(p["equipment"]) <= 4
        if all(a["main"] for a in m):
            assert p["equipment"][0] == f"主属性匹配 {sum(a['main']=='ok' for a in m)}/5"
        else:
            assert "主属性匹配" not in "".join(p["equipment"])
        assert [x["position"] for x in m] == [1, 2, 3, 4, 5]
        for item, mark in zip(r["equipment"]["items"], m):
            assert set(mark) == {"position", "score", "limit", "main", "tip", "tones", "grade"}
            assert mark["grade"] == item["grade"]
            assert mark["limit"] == 50 and mark["score"] == f"{item['score']:.2f}"
            assert mark["main"] in ("ok", "change", "")
            assert mark["tones"] == [("none" if not c["weight"] else
                                      "high" if 2*c["weight"] >= max(t["weights"].values()) else "low")
                                     for c in item["contributions"]]


def test_marks_mixed_cost_and_uncertainty():
    obs = observe()
    items = obs["echoes"]
    m = marks(run(obs))
    assert [i["main"] for i in m] == ["ok"]*4 + ["change"]
    assert m[3]["tip"] == "" and "双暴" in m[2]["tip"] and "攻击百分比" in m[2]["tip"]
    assert m[4]["tones"] == ["high", "low", "low", "low", "none"]
    items[1], items[2] = items[2], items[1]
    assert [i["main"] for i in marks(run(obs))][1:3] == ["ok", "ok"]
    items[2]["main_props"] = deepcopy(items[1]["main_props"])
    r = run(obs)
    assert [i["main"] for i in marks(r)][1:3] == ["", ""]
    assert "热熔" in "".join(picture(r)["equipment"])
    items[2]["main_props"] = []
    assert not marks(run(obs))[2]["main"]
    items[1]["sub_props"][0]["attribute_value"] = "8.0%"
    m = marks(run(obs))
    assert m[1]["score"] is None and m[1]["tones"] == ["", "high", "none", "none", "low"]
    items[1]["instance_id"] = items[0]["instance_id"]
    assert not marks(run(obs)) and not picture(run(obs))["equipment"]
    for r in (evaluate(observe()), run(observe(positions=False)), run(observe(payload(), empty=[1]))):
        assert marks(r) == [] and not picture(r)["gear"] and not picture(r)["equipment"]


def test_all_main_combinations_in_reverse_slot_order():
    checked = 0
    for t in EQUIPMENT:
        for choices in product(*t["mains"]):
            obs = observe(payload(t["form"]), t["mode"])
            keys = [k for group in choices for k in group]
            for item, cost, main in zip(obs["echoes"], map(int, t["cost"]), keys, strict=True):
                item["cost"] = item["phantom_prop"]["cost"] = cost
                item["main_props"] = props(f"{main}=18%")
            obs["echoes"].reverse()
            r = run(obs)
            conditional = r["equipment"]["conditional_cost"]
            assert [m["main"] for m in marks(r)] == [
                "" if i["cost"] == conditional else "ok" for i in obs["echoes"]]
            assert "换" not in "".join(picture(r)["equipment"])
            checked += 1
    assert checked == 295


def test_marks_weight_threshold_zero_and_lower_roll():
    obs = observe()
    eq = approved(EQUIPMENT)
    eq["weights"]["攻击"] = 50
    eq["weights"]["固定攻击"] = 49
    eq["denominator"] = sum(sorted(eq["weights"].values())[-5:])
    r = evaluate(obs, equipment_template=eq)
    assert marks(r)[0]["tones"] == ["high", "high", "high", "low", "low"]
    assert "要高于 8.1%" in marks(r)[0]["tip"]
    item = obs["echoes"][0]
    item["sub_props"] = props("攻击=40 共鸣效率=10.8% 防御=50 暴击=8.1% 暴击率=9.3%")
    mark = marks(run(obs))[0]
    assert mark["tones"] == ["low", "low", "none", "", ""] and mark["score"] is None
    item["sub_props"] = props("攻击=40 共鸣效率=10.8% 防御=50")
    assert marks(run(obs))[0]["tones"] == ["low", "low", "none"]
    item["sub_props"] = props("攻击=11.6% 共鸣技能伤害加成=10.1% 防御=50 暴击=10.5% 暴伤=21%")
    assert "固定攻击" in marks(run(obs))[0]["tip"]
    eq["denominator"] = 0
    assert not marks(evaluate(obs, equipment_template=eq))


def test_empty_slot_and_max_quality():
    obs = observe()
    obs["echoes"][1] = None
    obs["empty"] = [2]
    assert [m["position"] for m in marks(run(obs))] == [1, 3, 4, 5]
    obs = observe()
    for item in obs["echoes"]:
        item["sub_props"] = deepcopy(obs["echoes"][3]["sub_props"])
    obs["echoes"][4]["main_props"] = props("攻击=18% 生命=2280")
    r = run(obs)
    assert picture(r)["gear"] == "声骸品质 250.00 / 250（ACE）"
    assert all(m["grade"] == "ACE" for m in marks(r))
    assert all(not m["tip"] for m in marks(r))
    assert picture(r)["equipment"][0] == "主属性匹配 5/5"
    obs["echoes"][4]["main_props"] = props("生命=22.8% 生命=2280")
    lines = picture(run(obs))["equipment"]
    assert lines[0] == "主属性匹配 4/5"
    assert marks(run(obs))[4]["tip"] == "副词条满分，建议保留。主属性可选攻击百分比"
    assert not any("换" in s or "刷" in s for s in lines)
    obs["echoes"] = None
    assert not picture(run(obs))["equipment"] and not marks(run(obs))


def test_picture_preserves_combined_breakthrough_and_node():
    obs = observe(nodes={"甲": False}, caps={"武器": dict(limit=80, breach=True)})
    result = run(obs, prerequisites={"武器": ["甲"]})
    p = picture(result)
    assert "先解锁甲" in p["required"][0]
    assert "武器 80 → 90" in p["required"][1] and "先突破" in p["required"][1]
    for compact in (True, False):
        text = card(result, compact)
        assert "先解锁甲" in text and "先突破" in text and "关联武器" in text


def test_web_remaining_and_optional_segments_do_not_change_qq():
    r = run(observe(payload("1110", (1, 8, 6, 9, 7), 90), "治疗与增益"))
    view = present(r)
    section = view["sections"][0]
    for lines in (section["summary"], section["details"], view["lines"]):
        text = "\n".join(lines)
        assert "距满分 18.33 分" in text
        assert "升到推荐等级后 90.56 分（+8.89）" in text
        assert "可选项练满可再加 9.44 分" in text
        assert not any(term in text for term in ("还可练", "另余", "余量", "（区间内）"))
    assert any("共鸣回路 6 → 8（+1.11 分）" in s and "超过推荐上限后还可加 1.11 分" in s
               for s in section["details"])
    assert any("常态攻击 1 → 6（+2.78 分）" in s and "超过推荐上限后还可加 2.22 分" in s
               for s in section["details"])
    compact = card(r, True)
    assert "还可练 18.33" in compact and "全练满另余 9.44" in compact and "（区间内）" in compact


def test_web_no_zero_or_incomplete_projection():
    obs = observe(payload(levels=(10, 10, 10, 10, 10), weapon=90), nodes={"甲": False})
    full = present(run(obs, nodes=["甲"]))
    for lines in (full["sections"][0]["summary"], full["lines"]):
        text = "\n".join(lines)
        assert "计分项已满" in text and "先解锁甲" in text
        assert "距满分" not in text and "还可练" not in text
    partial = present(run(observe(payload(levels=(1, None, 10, 10, 1)))))
    for lines in (partial["sections"][0]["summary"], partial["lines"]):
        text = "\n".join(lines)
        assert "已知小计 67.75" in text and "武器 80 → 90" in text and "共鸣技能等级待核" in text
        assert not any(term in text for term in ("距满分", "升到推荐等级后", "练满可再加", "达标后可选"))


def test_web_only_shares_identical_prerequisites_within_one_rank():
    obs = observe(payload(levels=(1, 10, 8, 9, 1), weapon=90))
    for cap in (None, {"limit": 8, "breach": True}):
        obs["caps"]["共鸣回路"] = cap
        result = run(obs, priority=[["共鸣解放", "共鸣回路"]])
        section = present(result)["sections"][0]
        for lines in (section["summary"], section["details"]):
            line = next(s for s in lines if "共鸣回路 8 → 10" in s)
            assert "共鸣解放 9 → 10" in line and line.count("升级条件待核") == 1
            assert ("本组" in line) == (cap is None)
            assert ("先突破" in line) == (cap is not None)


def test_web_rank_groups_and_unranked_targets():
    obs = observe(payload(levels=(1, 7, 8, 9, 1)))
    r = run(obs, priority=[["共鸣解放", "共鸣回路"], ["共鸣技能"]])
    for compact in (True, False):
        lines = present(r, compact=compact)["lines"]
        grouped = next(i for i, s in enumerate(lines) if "共鸣解放 9 → 10" in s)
        assert "共鸣回路 8 → 10" in lines[grouped]
        assert "共鸣技能 7 → 10" in lines[grouped + 1]
        assert "武器 80 → 90" in lines[grouped + 2]
        assert "突破待核" in lines[grouped + 2]
        assert not any(s.startswith(("先 ·", "再 ·")) for s in lines)


def test_public_sources_for_every_mode_keep_internal_evidence():
    methods = Counter()
    for row in EQUIPMENT:
        form = row["form"]
        result = run(observe(payload(form), row["mode"]))
        original = deepcopy(result)
        web = present(result)
        qq = present(result, compact=True)
        output = json.dumps([web, qq, picture(result)], ensure_ascii=False)
        assert result == original and result["equipment"]["rules"]["basis"] == row["basis"]
        assert result["equipment"]["rules"]["sources"] == row["sources"]
        assert not any(fragment in output for fragment in ("://", "www.", "](", ".md", ".py#", "../", "gid="))
        source, = [s for s in web["notes"] if s.startswith("声骸权重依据")]
        methods[source] += 1
        if form == "1102":
            assert "Maygi 公开循环" in source
        if form in ("1108", "1109"):
            assert "EVC 预设" in source and "旧系数" in source
        assert "技能来源 · 库街区 " + result["training"]["rules"]["guide_post"] in web["notes"]
        assert result["training"]["rules"]["guide_post"] not in str(qq)
    assert sorted(methods.values()) == [2, 4, 12, 14, 25, 30]


def test_presentation_does_not_forward_private_provenance_or_unverified_post():
    result = run(observe())
    result["equipment"]["rules"].update(basis="[循环](https://example.invalid/) · debug=hidden",
                                       version="C:/private/test.md", fit_version="draft-20261226")
    result["training"]["rules"].update(basis="debug=traceback", guide_post="99999999999")
    web = present(result)
    output = json.dumps([web, present(result, compact=True), picture(result)], ensure_ascii=False)
    assert not any(marker in output for marker in ("example.invalid", "debug", "private", "99999999999"))
    assert "draft-2026-12-26" in output
    assert "debug=hidden" in result["equipment"]["rules"]["basis"]


def test_rounding_zero_and_tuning():
    obs = observe(payload("1405"), "大世界输出")
    for i in obs["echoes"]:
        i["sub_props"] = props("生命=7.9% 生命=390 普攻=7.9% 技能=7.9% 解放=7.9%")
    e = run(obs)["equipment"]
    assert e["score"] == 15.65 and e["items"][0]["score"] == 3.13
    obs = observe(payload("1505"), "治疗续航")
    assert run(obs)["equipment"]["items"][0]["score"] == 0
    item = obs["echoes"][0]
    item["sub_props"] = props("生命=11.6% 生命=580 共鸣效率=12.4%")
    assert "调谐状态待核" in card(run(obs))
    obs["tuning"]["1"] = 3
    e = run(obs)["equipment"]
    assert e["items"][0]["subtotal"] == 50 and e["score"] is None
    item["sub_props"].extend(props("暴击=8.1% 攻击=40"))
    obs["tuning"]["1"] = 5
    assert run(obs)["equipment"]["items"][0]["score"] == 50


@pytest.mark.parametrize("change,reason", [
    (dict(level=20), "等级与条数冲突"), (dict(quality=4), "品质、等级"),
    (dict(quality=4, level=20, sub_props=props("暴击=8.1% 攻击=40 生命=580 防御=50")), "非金色"),
    (dict(sub_props=None), "副项未提供"), (dict(sub_props=props("暴击=8.1% 暴击率=8.1%")), "重复"),
    (dict(sub_props=props("暴击=8.0%")), "档位待核"), (dict(sub_props=props("暴击=8.1")), "单位"),
    (dict(sub_props=[dict(attribute_name="暴击", attribute_value="8.1%", unit="ratio")]), "单位"),
])
def test_bad_piece_keeps_other_results(change, reason):
    obs = observe()
    obs["echoes"][0].update(change)
    r = run(obs)
    assert r["training"]["score"] == 85.53
    e = r["equipment"]
    assert e["scored_count"] == 4 and e["score"] is None
    assert reason in card(r) and "合鸣件数已凑齐" in card(r)


def test_units_and_damaged_rules():
    obs = observe()
    i = obs["echoes"][0]
    i["sub_props"][0] = dict(attribute_name="暴击率", attribute_value=0.081, unit="ratio")
    i["sub_props"][1]["attribute_value"] = "16.20％"
    i["level"] = i["quality"] = None
    assert run(obs)["equipment"]["score"] == 161.72
    for bad in (dict(weights={}), dict(denominator=300), dict(tiers="obsolete")):
        t = {**approved(EQUIPMENT), **bad}
        assert evaluate(obs, equipment_template=t)["equipment"]["score"] is None


def test_original_positions_and_sonata():
    obs = observe(lead=2)
    items = obs["echoes"]
    assert "第 2 格首位与参考不符" in card(run(obs))
    items[1]["main_props"] = items[2]["main_props"]
    assert "3 费组合偏离" in card(run(obs))
    items[1]["main_props"] = []
    assert "3 费主项待核" in card(run(obs)) and "3 费组合偏离" not in card(run(obs))
    items[1]["cost"] = 4
    assert "费用缺失或冲突" in card(run(obs))
    items[1]["phantom_prop"]["phantom_id"] = 103
    assert "合鸣种类与来源件数冲突" in card(run(obs))
    assert run(obs)["equipment"]["score"] == 161.72
    for item in items:
        item["fetter_detail"].pop("num")
    assert "合鸣未凑齐" in card(run(obs))
    items[1]["instance_id"] = 3
    assert run(obs)["equipment"]["score"] is None and "实例重复" in card(run(obs))
    items[1] = None
    obs["empty"] = [2]
    e = run(obs)["equipment"]
    assert e["items"][1]["reason"] == "该位置未装备" and e["items"][2]["score"] == 24.07
    items.append(items[0])
    assert run(obs)["equipment"]["score"] is None


def test_conditional_panel_no_stacking():
    raw = payload()
    raw["data"]["role_attribute_list"] = props("共鸣效率=100% 暴击=87.5%")
    raw["data"]["equip_phantom_attribute_list"] = props("暴击=56.8%")
    ctx = dict(current_total=True, rotation="brant_shorekeeper", uncapped=True, included=False)
    obs = observe(raw, panel_context=ctx)
    for i in obs["echoes"]:
        i["sub_props"] = obs["echoes"][3]["sub_props"]
    r = run(obs)
    assert r["equipment"]["score"] == 250
    for compact in (True, False):
        view = card(r, compact)
        assert "低于参考 20 个百分点" in view and "触发时暴击 112.5%，溢出 12.5" in view
    ctx.update(included=True, rotation="unknown")
    assert "112.5" not in card(run(obs)) and "低于参考" not in card(run(obs))
    ctx.update(uncapped=False)
    assert "溢出" not in card(run(obs))
    obs["panels"][1] = props("共鸣效率=120% 暴击=90%")
    ctx.update(uncapped=True, rotation="brant_shorekeeper")
    assert "低于参考" not in card(run(obs)) and "溢出" not in card(run(obs))
    obs = observe(payload("1306"), "站场爆发", panel_context=ctx)
    obs.update(chain=6, panels=[props("暴击=180%")])
    assert "可转化 75 个百分点，溢出 5" in card(run(obs))


@pytest.mark.parametrize("form", ["1309", "1310"])
def test_overload_rotation(form):
    obs = observe(payload(form), "导电站场", panel_context=dict(current_total=True, rotation="overload7"))
    obs["panels"] = [props("共鸣效率=120%")]
    assert "低于参考 5 个百分点" in card(run(obs))
    obs["panel_context"]["rotation"] = "early"
    assert "低于参考" not in card(run(obs))
    obs.update(mode="导电接力")
    assert "125%" not in card(run(obs))


def test_evidence_coverage_and_chain_limits():
    assert [sum(bool(t.get(k)) for t in EQUIPMENT)
            for k in ("energy", "cap", "checkpoint", "no_energy")] == [69, 8, 7, 3]
    for t in EQUIPMENT:
        assert sum(bool(t.get(k)) for k in ("energy", "cap", "checkpoint", "no_energy")) == 1
        for key, rule in t.get("energy", {}).items():
            obs = observe(payload(t["form"]), t["mode"], panel_context=dict(current_total=True, rotation=key))
            obs.update(panels=[props("共鸣效率=100%")], chain=(rule.get("chains") or [0])[0])
            assert rule["label"] in card(run(obs))
    obs = observe(payload("1202"), "持续射击", panel_context=dict(current_total=True, rotation="项目"))
    obs.update(panels=[props("共鸣效率=130%")])
    assert "尚未超过" in card(run(obs))
    obs = observe(payload("1206"), "副输出与续航", panel_context=dict(current_total=True))
    obs.update(panels=[props("共鸣效率=250%")])
    assert "距上限 30 个百分点" in card(run(obs)) and "低于参考" not in card(run(obs))
    obs = observe(payload("1106"), "治疗与协同辅助", panel_context=dict(current_total=True, rotation="六链外部参考"))
    obs.update(panels=[props("共鸣效率=100%")], chain=5)
    assert "达到参考" not in card(run(obs))


def test_specific_priorities_and_overtraining():
    obs = observe(payload("1305", (1, 9, 9, 9, 1), 90), "解放爆发")
    assert any("共鸣回路 9 → 10" in s and "共鸣解放 9 → 10" in s for s in present(run(obs))["lines"])
    obs = observe(payload("1212", (6, 7, 10, 8, 1), 90), "双形态输出")
    assert run(obs)["training"]["score"] == 83.67
    obs["levels"]["共鸣技能"] = 8
    t = run(obs)["training"]
    assert t["score"] == 85 and t["recommendation"] == "met"
    obs = observe(payload(levels=(10, 9, 10, 10, 10)))
    t = run(obs)["training"]
    assert t["score"] == 95.53 and len(t["required"]) == 2
    obs["levels"].update(角色=80, 武器=90, 共鸣技能=10)
    t = run(obs, role_target=80)["training"]
    assert t["score"] == 97.75 and t["recommendation"] == "met"


def test_multi_sonata_and_three_cost_lead():
    obs = observe(payload("1208"), "声骸输出", lead=2)
    for index, item in enumerate(obs["echoes"]):
        item["fetter_detail"] = dict(name="焚羽猎魔之影" if index < 3 else "熔山裂谷")
    obs["echoes"][1]["phantom_prop"]["name"] = "蚀脊龙"
    view = card(run(obs), False)
    assert "第 2 格首位符合参考" in view and "焚羽猎魔之影 3 件已齐" in view and "熔山裂谷 2 件已齐" in view
    obs = observe(payload("1511"), "站场输出", lead=1)
    for item, name in zip(obs["echoes"], ["碎梦亡鬼之魇", "浮星祛暗", "浮星祛暗", "不绝余音", "不绝余音"]):
        item["fetter_detail"] = dict(name=name)
    assert "合鸣件数已凑齐" in card(run(obs))
