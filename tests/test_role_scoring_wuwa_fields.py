"""Public evidence boundaries, synthetic role detail only."""
import pytest

from game_assistant.role_scoring.wuwa import adapt_detail, evaluate
from game_assistant.role_scoring.wuwa.release import options_for
from game_assistant.role_scoring.wuwa.rules import SKILLS
from tests.test_role_scoring_wuwa_release import snapshot


def run(form="1205", *, choice=0, skill_list=None, weapon=None, evidence=None, **changes):
    r = options_for(form)[choice]
    p = snapshot()
    p["character_id"] = form
    data = p["data"]
    data["role"]["role_id"] = int(form)
    if weapon is not None:
        data["weapon_data"] = weapon
    if skill_list is not None:
        data["skill_list"] = skill_list
    obs = adapt_detail(p, account_id="ACCOUNT", server_id="SERVER", character_id=form,
                       observed_at="2026-12-27T00:00:00Z", game_version=r["version"],
                       mode=r["play"], evidence=evidence)
    tr = r["training"] | {"status": "approved"} | changes
    return evaluate(obs, training_template=tr)["training"]


def equipped(key, level, **item):
    return dict(weapon=dict(weapon_id=key, **item), level=level)


def skill(slot, level, **fields):
    return dict(skill=dict(type=slot, **fields), level=level)


@pytest.mark.parametrize("key", [21010011, "21010012", 21020011, "21020012", 21030011,
                                 "21030012", 21040011, "21040012", 21050011, "21050012"])
def test_low_weapon_recommendation_only(key):
    t = run(weapon=equipped(key, 60))
    assert t["weapon_maximum"] == 70
    assert t["known_score"] == 33.26
    assert [(a["slot"], a["target"]) for a in t["required"]] == [("武器", 70)]
    assert t["required"][0]["step"] == "突破待核"
    assert not t["optional"]
    t = run(weapon=equipped(key, 70))
    assert not t["required"] and not t["optional"]
    assert t["parts"][1]["score"] == 15.51
    assert t["parts"][1]["optional_gain"] == 0


def test_no_unreachable_remaining_with_proven_levels():
    t = run(weapon=equipped(21020011, 70, weapon_star_level=1), nodes=[],
            skill_list=[skill(k, 10) for k in SKILLS], evidence={"base_levels": True})
    assert t["score"] == 95.51
    assert t["remaining"] == t["optional_gain"] == t["required_gain"] == 0
    assert t["detail_skills"] == []
    t = run(weapon=equipped(21020012, 60, weapon_star_level=2), weapon_target=60)
    assert t["optional"][0]["target"] == 70


@pytest.mark.parametrize("weapon", [
    equipped(21020011, 71), equipped(21020011, 60, weapon_star_level=2),
    equipped(21020012, 60, weapon_star_level=True), equipped(21020012, 60) | {"weapon_id": 4},
])
def test_weapon_conflict_is_local(weapon):
    t = run(weapon=weapon)
    assert t["levels"] == {"角色": 90}
    assert t["known_score"] == 20 and not t["required"] and not t["optional"]
    assert t["parts"][1]["target"] is None
    assert len(t["detail_skills"]) == 1


def test_no_id_pattern_or_star_guess():
    t = run(weapon=equipped(91010011, 60, weapon_star_level=1))
    assert "weapon_maximum" not in t
    assert t["parts"][1]["target"] == 90
    t = run(weapon=equipped(21010011, 60), evidence={"caps": {"武器": {"limit": 80}}})
    assert t["known_score"] == 20 and t["parts"][1]["target"] is None


def test_detail_levels_are_informational_only_and_ordered():
    skills = [skill(k, 9) for k in SKILLS] + [skill("延奏技能", 1)]
    t = run("1110", skill_list=skills)
    assert [x["slot"] for x in t["detail_skills"]] == ["共鸣解放", "变奏技能", "共鸣技能", "共鸣回路", "常态攻击"]
    assert t["detail_skills"][2] == dict(slot="共鸣技能", level=9, target=8, upper=10, priority=2)
    assert t["known_score"] == 37.75 and t["missing_weight"] == 60
    assert t["levels"] == {"角色": 90, "武器": 80}
    assert t["score"] is None and t["recommendation"] == "pending"
    assert run("1110", skill_list=skills, status="review")["detail_skills"] == []
    assert run("1102", skill_list=skills)["detail_skills"] == []
    assert len(run(skill_list=skills)["detail_skills"]) == 3  # no on-demand targets
    assert len(run("1311", skill_list=skills)["detail_skills"]) == 5
    assert len(run("1311", choice=1, skill_list=skills)["detail_skills"]) == 4


@pytest.mark.parametrize("level", [0, 11, -1, "8", 8.0, True, None])
def test_reject_untrusted_values(level):
    assert run(skill_list=[skill("共鸣技能", level)])["detail_skills"] == []


def test_ambiguous_locked_or_scored_skills_stay_out():
    skills = [skill("常态攻击", 7), skill("普通攻击", 3), skill("共鸣技能", 6, id=12),
              skill("共鸣回路", 9, id="12"), skill("共鸣解放", 8), skill("共鸣解放", 7),
              skill("变奏技能", 5)]
    t = run("1110", skill_list=skills)
    assert [x["slot"] for x in t["detail_skills"]] == ["变奏技能"]
    for evidence in ({"locked": ["变奏技能"]}, {"base_levels": ["变奏技能"]}):
        assert run("1110", skill_list=skills, evidence=evidence)["detail_skills"] == []


def test_order_respects_play_and_preserves_groups():
    skills = [skill(k, 8) for k in reversed(SKILLS)]
    for form in ("1604", "1605"):
        assert run(form, skill_list=skills)["skill_order"] == [[("共鸣回路", 8)], [("共鸣解放", 8)]]
        assert run(form, choice=1, skill_list=skills)["skill_order"] == [[("共鸣解放", 8)], [("共鸣回路", 8)]]
    assert run("1405", choice=1, skill_list=skills)["skill_order"] == []
    assert run("1505", choice=1, skill_list=skills)["skill_order"] == []
    assert run("1603", choice=1, skill_list=skills)["skill_order"] == [[("常态攻击", 8), ("共鸣技能", 8)]]
    assert run("1305", skill_list=skills)["skill_order"] == [
        [("共鸣技能", 8)], [("变奏技能", 8), ("常态攻击", 8)]]


def test_order_never_substitutes_or_duplicates_other_levels():
    skills = [skill(k, n) for k, n in zip(SKILLS, (8, 9, 10, 3, 2))]
    t = run("1104", skill_list=skills, evidence={"base_levels": ["共鸣技能"]})
    assert t["skill_order"] == [[("共鸣解放", 3)], [("变奏技能", 2)], [("常态攻击", 8)]]
    assert run("1104", skill_list=skills, status="review")["skill_order"] == []
    assert run("1205", skill_list=skills)["skill_order"] == []
    assert run("1104", skill_list=skills, priority=[])["skill_order"] == []
    assert run("1104", skill_list=skills, priority=[["共鸣技能"], ["共鸣技能"]])["skill_order"] == []
    assert run("1104", skill_list=[skill("共鸣技能", 10), skill("变奏技能", 0)])["skill_order"] == []
