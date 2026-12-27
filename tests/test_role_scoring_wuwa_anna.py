from game_assistant.role_scoring.wuwa import evaluate
from game_assistant.role_scoring.wuwa.release import rules_for
from game_assistant.role_scoring.wuwa.rules import SKILLS
from tests.test_role_scoring_wuwa_screening import observe, sample_for


def test_anna_only_level_points_even_with_trusted_skill_levels():
    rules = rules_for("1213")
    assert rules["play"] == "普攻接力" and rules["version"] == "4.0"
    assert not rules["training"]["weights"] and rules["training"]["levels_only"]
    p = sample_for(rules)
    p["data"]["skill_list"] = [dict(level=8, skill=dict(type=k)) for k in SKILLS]
    tr = dict(rules["training"], status="approved")
    obs = observe(p, rules)
    t = evaluate(obs, training_template=tr)["training"]
    assert t["known_score"] == 37.75 and t["missing_weight"] == 60
    assert t["score"] is t["remaining"] is None
    assert t["recommendation"] == "pending"
    assert t["skill_order"] == [[(k, 8)] for k in ("共鸣回路", "共鸣解放", "常态攻击", "共鸣技能", "变奏技能")]
    assert not t["detail_skills"]
    rules["evidence"]["base_levels"] = True
    obs = observe(p, rules)
    t = evaluate(obs, training_template=tr)["training"]
    assert t["known_score"] == 37.75 and t["score"] is t["remaining"] is None
    assert [a["slot"] for a in t["parts"]] == ["角色", "武器"]
    assert not t["skill_order"]
    obs["levels"].update(角色=None, 武器=None)
    assert evaluate(obs, training_template=tr)["training"]["known_score"] is None


def test_anna_static_equipment_is_independent():
    rules = rules_for("1213")
    eq = dict(rules["equipment"], status="approved")
    assert eq["weights"]["普攻"] == 40 and eq["weights"]["固定攻击"] == 35
    assert eq["denominator"] == 340
    assert "energy" not in eq and "fit_version" not in eq
    assert eq["mains"][1] == [["热熔", "攻击"], ["热熔", "热熔"], ["攻击", "攻击"]]
    p = sample_for(rules)
    obs = observe(p, rules)
    result = evaluate(obs, equipment_template=eq)
    assert result["equipment"]["score"] == 250
    assert result["training"]["known_score"] is None
    assert "主属性匹配 5/5" in result["equipment"]["hints"]
    obs["form"] = "1513"
    assert evaluate(obs, equipment_template=eq)["equipment"]["score"] is None
