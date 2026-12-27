"""Synthetic records only. No approved templates are shipped with the scorer."""

import json
import unittest

from game_assistant.role_scoring.nte import adapt_role, evaluate, marks, picture, present
from game_assistant.role_scoring.nte.adapter import SKILLS, SLOTS
from game_assistant.role_scoring.nte.equipment import SUBS


def role(levels=(1, 8, 9, 5), role_id="1052"):
    return dict(id=role_id, level=80, weapon=dict(level=70, breakthrough_level=5),
                skills=[dict(id=str(i), level=n) for i, n in enumerate(levels)],
                city_skills=[dict(id="1", level=10)], account="PRIVATE")


def observe(raw, **kwargs):
    options = dict(form="默认", version="test", play="副输出", observed_at="2026-12-25",
                   role_stage=6, skill_ids={str(i): k for i, k in enumerate(SKILLS)},
                   level_kinds=dict.fromkeys(SKILLS, "base"))
    return adapt_role(raw, **(options | kwargs))


def policy(role_id="1052", name="浔", play="副输出"):
    return dict(role_id=role_id, name=name, play=play, form="默认", version="test",
                source="synthetic", revision="test-1", status="approved")


def template():
    caps = [20, 30, 40, 50, 60, 70, 80]
    return dict(**policy(), weights=dict(zip(SKILLS, [6, 18, 24, 12])),
                priority=[["终结"], ["变轨"], ["援护"], ["普攻"]],
                caps=dict(role=caps, weapon=caps, skills=[1, 1, 2, 4, 6, 8, 10]),
                goals=dict(**policy(), targets=dict(zip(SLOTS, [80, 80, 1, 9, 10, 6])), passives=[]))


def web(result, compact=False):
    return " ".join(present(result, compact=compact)["lines"])


class Training(unittest.TestCase):
    def setUp(self):
        self.raw = role()
        self.t = template()

    def run_score(self, **options):
        return evaluate(observe(self.raw, **options), training_template=self.t)

    def test_web_training_summary(self):
        result = self.run_score()
        view = present(result)
        self.assertIn("数据日期 2026-12-25", view["title"])
        self.assertIn("距满分 21.86 分", view["lines"][0])
        self.assertIn("升到推荐等级后预计 86.67 分", view["lines"])
        self.assertIn("可选项练满可再加 13.33 分", view["lines"])
        self.assertNotRegex(web(result), "还可练|另余|总余量|达标等级还需|按需另可练")
        self.assertIn("未达推荐", web(result))
        self.t["goals"]["passives"] = ["天下万宝"]
        node = web(self.run_score(passives={"天下万宝": False}))
        self.assertIn("升到推荐等级后预计 86.67 分", node)
        self.assertIn("解锁被动「天下万宝」", node)
        self.assertNotIn("已达推荐", node)
        self.assertNotIn("升到推荐等级后", web(self.run_score()))

    def test_web_partial_and_priority_only(self):
        del self.raw["weapon"]
        result = self.run_score()
        self.assertEqual(present(result)["lines"][0], "已知小计 60.67 分")
        self.assertIn("弧盘等级待核", web(result))
        self.assertNotRegex(web(result), "距满分|升到推荐等级后|练满可再加|培养已知")
        self.raw = role()
        del self.t["goals"]
        text = web(self.run_score())
        self.assertIn("升级建议 · 终结 9 → 10", text)
        self.assertNotRegex(text, "下一步可练|升到推荐等级后|练满可再加")

    def test_xun(self):
        r = self.run_score()
        t = r["training"]
        self.assertAlmostEqual(t["score"], 78.14, places=2)
        self.assertAlmostEqual(t["required_points"], 8.53, places=2)
        self.assertEqual(t["upgrades"], 19)
        self.assertEqual(t["recommendation"], "unmet")
        for compact in (True, False):
            text = web(r, compact)
            self.assertIn("弧盘 70 级，突破到第 6 阶后升到 80 级", text)
            self.assertNotRegex(text, "未分先后|不分先后|并列|同优先级")
            self.assertLess(text.index("终结 9 →"), text.index("变轨 8 →"))
            self.assertNotIn("PRIVATE", json.dumps(present(r, compact=compact)))
        self.raw["weapon"].update(breakthrough_level=6, mix_level=9)
        self.assertEqual(t["score"], self.run_score()["training"]["score"])
        self.raw["weapon"]["level"] = 80
        for i, expected in [(None, 80.67), (2, 83.33), (1, 85.33), (3, 86.67)]:
            if i is not None:
                self.raw["skills"][i]["level"] += 1
            t = self.run_score()["training"]
            self.assertAlmostEqual(t["score"], expected, places=2)
        self.assertEqual(t["recommendation"], "met")
        self.assertAlmostEqual(t["optional_points"], 13.33, places=2)
        card = picture(self.run_score())
        self.assertEqual(card["score"], "86.67")
        self.assertEqual(card["state"], "已达推荐")
        self.assertEqual(card["required"], [])
        self.assertTrue(card["optional"])

    def test_picture_contract(self):
        result = self.run_score()
        before = json.dumps(result)
        card = picture(result)
        self.assertEqual(json.dumps(result), before)
        self.assertEqual(set(card), set("play score state summary required optional pending equipment gear".split()))
        for key in ("required", "optional", "pending", "equipment"):
            self.assertIsInstance(card[key], list)
            self.assertTrue(all(isinstance(x, str) and x for x in card[key]))
        self.assertEqual(card["score"], "78.14")
        self.assertEqual(card["state"], "还能提升")
        self.assertEqual(card["play"], "副输出")
        self.assertEqual(card["gear"], "")
        self.assertEqual(card["summary"], "升到推荐等级后 86.67 分")
        self.assertEqual(card["equipment"], [])
        self.assertEqual(card["pending"], [])
        self.assertNotRegex(json.dumps(card, ensure_ascii=False), r"[·；;]|2026|PRIVATE|1052")
        required = " ".join(card["required"])
        self.assertEqual(card["required"], ["弧盘 70 级，突破到第 6 阶后升到 80 级",
                                            "终结 9 → 10，变轨 8 → 9", "援护 5 → 6"])
        self.assertNotIn("普攻", required)
        self.assertIn("普攻", " ".join(card["optional"]))
        del self.raw["weapon"]
        partial = picture(self.run_score())
        self.assertIsNone(partial["score"])
        self.assertEqual(partial["summary"], "已知小计 60.67 分")
        self.assertEqual(partial["pending"], [])
        self.assertEqual(partial["state"], "")
        missing = picture(evaluate(observe(self.raw)))
        self.assertEqual(missing["play"], "")
        self.assertEqual(missing["state"], "")
        self.assertEqual(missing["summary"], "")
        self.assertIsNone(missing["score"])

    def test_sagiri_node(self):
        self.raw = role([1] * 4, "1003")
        self.raw["weapon"]["level"] = 80
        info = policy("1003", "早雾", "低投入辅助")
        self.t.update(info, weights=dict(zip(SKILLS, [12, 18, 24, 6])),
                      priority=[["终结"], ["变轨"], ["普攻"], ["援护"]])
        self.t["goals"].update(info, targets=dict(zip(SLOTS, [80, 80, 1, 1, 1, 1])), passives=["鬼把戏"])
        for state, expected in [(False, "unmet"), (None, "pending"), (True, "met")]:
            r = self.run_score(passives={"鬼把戏": state}, play="低投入辅助")
            self.assertEqual(r["training"]["score"], 40)
            self.assertEqual(r["training"]["recommendation"], expected)
            card = picture(r)
            self.assertEqual(card["score"], "40.00")
            self.assertEqual(card["summary"], "")
            self.assertEqual(str(card).count("鬼把戏"), int(state is False))
            self.assertEqual(card["required"], ["解锁被动「鬼把戏」"] if state is False else [])
            if state is False:
                self.assertIn("解锁被动「鬼把戏」", web(r))
            self.assertEqual(card["state"], {False: "还能提升", None: "还能提升", True: "已达推荐"}[state])
            self.assertEqual(card["optional"], ["终结 1 → 10，变轨 1 → 10", "普攻 1 → 10，援护 1 → 10"])
            if state is not True:
                self.assertIn("鬼把戏", web(r, True))
            self.assertNotIn("还需 0.00", web(r))
            self.assertNotIn("升到推荐等级后", web(r))
            if state is not None:
                self.assertIn("可选项练满可再加 60.00 分", web(r))
                self.assertEqual(web(r).count("60.00 分"), 1)

    def test_missing_and_explicit_empty(self):
        del self.raw["weapon"]
        t = self.run_score()["training"]
        self.assertAlmostEqual(t["known"], 60.67, places=2)
        self.assertIsNone(t["score"])
        self.assertIsNone(t["remaining"])
        r = self.run_score(weapon_empty=True)
        self.assertAlmostEqual(r["training"]["score"], 60.67, places=2)
        self.assertIn("先装备弧盘", web(r, True))
        self.assertNotIn("0 → 80", web(r))

    def test_resonance(self):
        self.raw["skills"][2]["level"] = 10
        r = self.run_score(level_kinds={"终结": "display"}, bonuses=dict.fromkeys(SKILLS, 0) | {"终结": 1})
        self.assertIn("终结显示 10，基础 9", web(r, True))
        self.assertAlmostEqual(r["training"]["score"], 78.14, places=2)
        self.raw["skills"][2]["level"] = 11
        t = self.run_score(level_kinds={}, bonuses={"普攻": 0, "变轨": 0, "援护": 0})["training"]
        self.assertAlmostEqual(t["known"], 56.80, places=2)
        self.assertIsNone(t["score"])
        self.assertIsNone(t["upgrades"])
        self.assertEqual(t["recommendation"], "pending")
        self.raw["skills"].append(dict(id="0", level=5))
        self.assertIsNone(self.run_score()["training"]["levels"]["普攻"])

    def test_order_only_and_partial_goals(self):
        self.raw = role([6, 7, 9, 8], "1072")
        self.raw["weapon"]["level"] = 80
        self.t.update(policy("1072", "灵可"), weights=dict(zip(SKILLS, (6, 12, 18, 24))),
                      priority=[["援护"], ["终结"], ["变轨"], ["普攻"]])
        r = self.run_score(level_kinds=dict.fromkeys(SKILLS, "display"),
                           bonuses=dict(zip(SKILLS, [0, 1, 1, 1])))
        t = r["training"]
        self.assertEqual(t["score"], 80)
        self.assertEqual(t["recommendation"], "pending")
        self.assertIn("援护 7 → 8", web(r, True))
        self.assertIsNone(t["required_points"])
        self.t = template()
        self.raw = role([9, 8, 10, 1])
        self.raw["weapon"]["level"] = 80
        self.t.update(weights=dict(zip(SKILLS, [18, 18, 18, 6])), priority=[["普攻", "变轨", "终结"], ["援护"]])
        self.t["goals"]["targets"] = {"角色": 80, "弧盘": 80}
        r = self.run_score()
        self.assertEqual(r["training"]["score"], 88)
        for compact in (True, False):
            self.assertNotRegex(web(r, compact), "并列|同优先级|不分先后|未分先后")
            self.assertIn("普攻 9 → 10、变轨 8 → 9", web(r, compact))
        self.assertEqual(picture(r)["pending"], [])
        self.assertIn("普攻 9 → 10、变轨 8 → 9", " ".join(picture(r)["optional"]))
        self.assertEqual(picture(r)["required"], [])
        self.t["goals"]["targets"]["变轨"] = 9
        t = self.run_score()["training"]
        self.assertEqual(t["score"], 88)
        self.assertEqual(t["recommendation"], "unmet")
        self.assertIsNone(t["optional_points"])

    def test_stages(self):
        self.raw = role([1, 6, 6, 1])
        self.raw["level"] = 60
        for stage, hint in [(4, "先突破到第5阶，再练到8"), (5, "先练到8"), (None, "先核对角色突破")]:
            self.assertIn(hint, web(self.run_score(role_stage=stage), True))
        self.assertEqual(web(self.run_score(role_stage=4), True).count("角色先突破到第5阶"), 1)
        self.raw["skills"][2]["level"] = 10
        self.assertIn("冲突", web(self.run_score(role_stage=4), True))

    def test_role_below_cap_blocks_only_the_gated_skills(self):
        self.raw = role([1, 6, 6, 4])
        self.raw["level"] = 55
        result = self.run_score(role_stage=4)
        actions = result["training"]["required"]
        hints = {a["slot"]: a["hint"] for a in actions}
        self.assertIn("先练到60", hints["角色"])
        self.assertIn("60", hints["终结"])
        self.assertIn("第5阶", hints["变轨"])
        self.assertEqual(hints["援护"], "")
        self.assertIn("弧盘先突破", hints["弧盘"])
        for text in (web(result), web(result, True), " ".join(picture(result)["required"])):
            self.assertNotIn("角色先突破", text)
            self.assertLess(text.index("终结 6 → 10"), text.index("变轨 6 → 9"))
            self.assertEqual(text.count("先练到60"), 1)
        self.assertEqual(result["training"]["score"], self.run_score(role_stage=None)["training"]["score"])

    def test_missing_role_evidence_never_orders_a_breakthrough(self):
        self.raw = role([1, 6, 6, 4])
        for level, caps in [(None, template()["caps"]["role"]), (55, []), (55, [20, 30, 40, 50, None, 70, 80])]:
            self.raw["level"] = level
            self.t["caps"]["role"] = caps
            result = self.run_score(role_stage=4)
            for action in result["training"]["required"]:
                if action["slot"] in ("变轨", "终结"):
                    self.assertIn("核对", action["hint"])
                    self.assertNotIn("突破到", action["hint"])
            self.assertIn("弧盘 70 级，突破到第 6 阶后升到 80 级", web(result))

    def test_repeated_skill_cap_and_inconsistent_stage(self):
        self.raw = role([1, 1, 1, 1])
        self.raw["level"] = 20
        result = self.run_score(role_stage=0)
        self.assertNotIn("突破到第2阶", web(result))
        self.assertIn("逐阶", web(result))
        self.raw["level"] = 49
        result = self.run_score(role_stage=4)
        self.assertIn("冲突", web(result))
        self.assertNotIn("突破到第5阶", web(result))

    def test_available_skill_step_precedes_role_gate(self):
        self.raw = role([1, 4, 4, 4])
        self.raw["level"] = 55
        self.t["priority"] = [["变轨", "终结"], ["援护"], ["普攻"]]
        result = self.run_score(role_stage=4)
        hints = {a["slot"]: a["hint"] for a in result["training"]["required"]}
        for key in ("变轨", "终结"):
            self.assertTrue(hints[key].startswith("先练到6，"))
        self.assertNotIn("并列", str(picture(result)))
        self.assertIn("先练到6", str(picture(result)["required"]))

    def test_priority_only_missing_or_full_stage(self):
        self.raw = role([1, 6, 6, 4])
        self.t.pop("goals")
        del self.raw["level"]
        result = self.run_score(role_stage=4)
        self.assertEqual(picture(result)["pending"], [])
        self.assertNotIn("核对", str(picture(result)))
        self.raw["level"] = 80
        result = self.run_score(role_stage=6)
        self.assertTrue(all(not a["hint"] for a in result["training"]["directions"] if a["rank"] is not None))
        card = " ".join(picture(result)["optional"])
        self.assertNotIn("可先练弧盘", card)
        self.assertIn("终结 6 → 7，变轨 6 → 7", card)
        self.assertIn("援护 4 → 5，普攻 1 → 2", card)

    def test_repeated_owner_cap_requires_adjacent_step(self):
        self.raw = role([1, 6, 6, 4])
        self.raw["level"] = 60
        self.t["caps"]["role"] = [20, 30, 40, 50, 60, 60, 80]
        result = self.run_score(role_stage=4)
        hint = result["training"]["required"][0]["hint"]
        self.assertIn("逐阶突破", hint)
        self.assertNotIn("突破到第6阶", hint)

    def test_trust(self):
        obs = observe(self.raw)
        obs.update(training_template=self.t, status="approved", score=100)
        for override in [None, {"status": "candidate"}, {"role_id": "1051"}, {"play": "其他"},
                         {"form": "其他"}, {"version": "其他"}, {"weights": {}}, {"priority": []}]:
            r = evaluate(obs, training_template=self.t | override if override else None)
            self.assertEqual(r["training"]["status"], "unavailable")
            self.assertIn("19 / 36", web(r, True))
            json.dumps(r, allow_nan=False)

    def test_unapproved_goals_and_full_score_node(self):
        self.raw = role([10] * 4)
        self.raw["weapon"].update(level=80, breakthrough_level=6)
        self.t["goals"].update(status="candidate", passives=["天下万宝"])
        r = self.run_score(passives={"天下万宝": False})
        self.assertEqual(r["training"]["score"], 100)
        self.assertEqual(r["training"]["recommendation"], "pending")
        self.assertNotIn("天下万宝", web(r))
        self.t["goals"]["status"] = "approved"
        r = self.run_score(passives={"天下万宝": False})
        self.assertEqual(r["training"]["score"], 100)
        self.assertEqual(r["training"]["recommendation"], "unmet")
        self.assertIn("解锁被动「天下万宝」", web(r, True))
        self.assertNotRegex(web(r), "距满分|升到推荐等级后|可再加|还可练")
        self.assertNotIn("距满分", web(self.run_score(passives={"天下万宝": True})))
        self.assertEqual(picture(r)["summary"], "")
        self.assertEqual(picture(r)["required"], ["解锁被动「天下万宝」"])
        self.assertEqual(picture(r)["state"], "还能提升")
        self.assertEqual(picture(self.run_score(passives={"天下万宝": True}))["state"], "已练满")

    def test_picture_hides_internal_status(self):
        for stage in [None, 2, 6]:
            r = self.run_score(role_stage=stage)
            card = picture(r)
            self.assertEqual(card["pending"], [])
            self.assertNotRegex(str(card), "待核|待确认|核对|未审核|另核|并列|不分先后|未知|未提供|冲突")
            if stage != 6:
                self.assertIn("目标", str(card["required"]))
                self.assertNotIn("再练变轨", str(card["required"]))

    def test_exact_alias_and_locked_skill(self):
        self.raw["skills"].reverse()
        self.raw["skills"][0] = dict(type="援护技", name="合成", level=5)
        self.assertIsNone(self.run_score()["training"]["score"])
        r = self.run_score(aliases={("援护技", "合成"): "援护"})
        self.assertAlmostEqual(r["training"]["score"], 78.14, places=2)
        self.raw["skills"].pop(0)
        r = self.run_score(locked=["援护"])
        self.assertEqual(r["training"]["status"], "complete")
        self.assertIn("先解锁援护", web(r, True))

    def test_conflict_cannot_become_locked_zero(self):
        self.raw["skills"].append(dict(id="3", level=8))
        t = self.run_score(locked=["援护"])["training"]
        self.assertIsNone(t["score"])
        self.assertIsNone(t["levels"]["援护"])
        self.raw["skills"][-1].update(type="变轨技能", name="合成")
        r = self.run_score(aliases={("变轨技能", "合成"): "变轨"})
        for k in ["变轨", "援护"]:
            self.assertIsNone(r["training"]["levels"][k])

    def test_known_zero_and_no_observations(self):
        self.raw = role([1] * 4)
        self.raw["level"] = self.raw["weapon"]["level"] = 1
        self.assertEqual(self.run_score()["training"]["score"], 0)
        self.raw = {"id": "1052"}
        self.assertIsNone(self.run_score()["training"]["known"])


def piece(area=None, color="orange", style=1):
    props = [dict(id=k, value=v) for k, v in zip(
        ("critbase", "critdamagebase", "atkup", "defadd"), ("3%", "6%", "2%", "10"))]
    return dict(id=f"cell{area}_style{style}_1_{color}" if area else "nature_" + color,
                name={2: "Ⅱ型驱动", 3: "Ⅲ型驱动", 4: "Ⅳ型驱动"}.get(area, "空幕"), level=10,
                main_properties=[dict(id="CritDamageBase", value="60%")], properties=props)


class Equipment(unittest.TestCase):
    def setUp(self):
        self.raw = role(role_id="1003")
        self.suit = self.raw["suit"] = dict(id="suite", activation_count=0,
                                           core=[piece()], pie=[piece(3), piece(2, "purple")])
        self.e = dict(**policy("1003", "早雾", "兼顾输出"),
                      weights=dict.fromkeys(SUBS, 0) | dict(critbase=1, critdamagebase=1, atkup=.8,
                                                           damageupgeneralbase=.8, unbalintensitybase=.8),
                      combinations=dict(core="all", pie="all"), preferred_model=3,
                      main_fit=dict(critdamagebase="可选"), unlock_every_five=["core", "pie"],
                      sets={"suite": dict(distinct_shapes=4)})

    def result(self, **options):
        return evaluate(observe(self.raw, play="兼顾输出", **options), equipment_template=self.e)

    def test_marks_use_global_max_and_original_positions(self):
        self.e["weights"].update(critbase=.4, critdamagebase=.2, atkup=.39)
        self.suit["pie"].insert(0, None)
        self.suit["pie"][1]["properties"].reverse()
        result = self.result()
        before = json.dumps(result)
        marked = marks(result)
        self.assertEqual(before, json.dumps(result))
        self.assertEqual([m["position"] for m in marked], [1, 3, 4])
        self.assertEqual([m["limit"] for m in marked], [100, 30, 20])
        self.assertEqual(marked[0]["main"], "ok")
        self.assertEqual(marked[0]["tones"], ["high", "low", "low", "none"])
        self.assertEqual(marked[1]["tones"], ["none", "low", "low", "high"])
        for m in marked:
            self.assertEqual(set(m), set("position score limit main tip tones grade".split()))
            self.assertRegex(m["score"], r"^\d+\.\d{2}$")
            self.assertIsInstance(m["tip"], str)
        self.assertNotRegex(str(marked), "cell|nature|PRIVATE|待核|已生效")

    def test_marks_partial_and_untrusted(self):
        self.suit["core"][0]["properties"][1]["value"] = "bad"
        self.suit["pie"][0]["properties"][1] = dict(id="critbase", value="2%")
        self.suit["pie"][1]["properties"].pop()
        marked = marks(self.result())
        self.assertEqual(marked[0]["tones"], ["high", "", "high", "none"])
        self.assertIsNone(marked[0]["score"])
        self.assertEqual(marked[1]["tones"], ["", "", "high", "none"])
        self.assertEqual(marked[2]["tones"], ["high", "high", "high"])
        self.assertFalse(any("grade" in m for m in marked))
        self.e["status"] = "candidate"
        self.assertEqual(marks(self.result()), [])
        self.assertEqual(picture(self.result())["equipment"], [])
        self.assertEqual(picture(self.result())["gear"], "")

    def test_picture_specific_verified_gear(self):
        self.e["main_fit"] = dict(critdamagebase="不适用", critbase="优先")
        self.suit["pie"] = [piece(4) for _ in range(5)]
        for item in self.suit["pie"]:
            item["properties"][-1] = dict(id="damageupgeneralbase", value="2%")
        r = self.result(board_complete=True)
        marked = marks(r)
        self.assertEqual(marked[0]["main"], "change")
        self.assertIn("暴击率", marked[0]["tip"])
        self.assertIn("卡带主属性建议从暴击伤害换成暴击率", picture(r)["equipment"])
        self.assertNotIn("不适用", str(picture(r)))
        self.assertEqual(marked[1]["limit"], 40)
        self.assertEqual(marked[1]["score"], "40.00")
        self.assertEqual(marked[1]["tip"], "")
        self.assertIn("还差 3 种", str(picture(r)["equipment"]))
        self.assertNotIn("还差", str(picture(self.result())["equipment"]))

    def test_distinct_drives_keep_their_own_tips(self):
        self.suit["pie"][0]["properties"][0] = dict(id="damageupgeneralbase", value="3%")
        self.suit["pie"][1]["properties"][1] = dict(id="damageupgeneralbase", value="3%")
        result = self.result()
        self.assertEqual([m["tip"] for m in marks(result)], [
            "副词条优先留通用伤害增强或倾陷强度", "副词条优先留暴击率", "副词条优先留暴击伤害"])
        self.assertNotIn("再看", str(picture(result)))

    def test_shared_missing_crit_is_named_even_when_both_crits_are_preferred(self):
        for item in self.suit["core"] + self.suit["pie"]:
            item["properties"][0] = dict(id="damageupgeneralbase", value="3%")
        result = self.result()
        self.assertIn("双暴优先，补暴击率", picture(result)["equipment"])
        self.assertTrue(all(m["tip"] == "" for m in marks(result)))

    def test_single_or_empty_tip_is_not_a_shared_goal(self):
        self.suit["pie"][1]["properties"][-1] = dict(id="damageupgeneralbase", value="2%")
        result = self.result()
        self.assertEqual(marks(result)[2]["tip"], "")
        self.assertTrue(marks(result)[0]["tip"])
        self.assertNotIn("再看", str(picture(result)))
        self.suit["pie"] = []
        self.assertIn("倾陷强度", marks(self.result())[0]["tip"])

    def test_no_invented_cartridge_alternative(self):
        self.e["main_fit"] = dict(critdamagebase="不适用")
        result = self.result()
        self.assertIn("建议换用其他主属性的卡带", picture(result)["equipment"])
        self.assertEqual(marks(result)[0]["main"], "change")
        self.assertEqual(marks(result)[0]["tip"], "")
        self.assertIn("不适用", web(result))

    def test_no_guess_if_location_or_weights_unreliable(self):
        self.suit["core"] = {}
        self.assertEqual(marks(self.result()), [])
        self.suit["core"] = [piece()]
        self.e["weights"].pop("atkup")
        only = marks(self.result())
        self.assertEqual(len(only), 1)
        self.assertEqual(only[0]["main"], "ok")
        self.assertEqual(only[0]["tones"], [""] * 4)
        self.assertIsNone(only[0]["score"])
        self.e["main_fit"] = {}
        self.assertEqual(marks(self.result()), [])
        self.assertEqual(picture(self.result())["equipment"], [])

    def test_priority_uses_reviewed_stats_even_if_not_on_item(self):
        self.e["weights"].update(critbase=.1, critdamagebase=.2, atkup=.3, magbase=1)
        card = picture(self.result())
        self.assertIn("副词条优先留环合强度", card["equipment"])
        self.assertTrue(all(not m["tip"] for m in marks(self.result())))
        self.e["combinations"] = {}
        self.assertNotIn("环合强度", str(picture(self.result())))
        self.assertEqual(marks(self.result())[0]["tip"], "")

    def test_partial(self):
        r = self.result()
        e = r["equipment"]
        self.assertIsNone(e["score"])
        self.assertIsNone(e["maximum"])
        self.assertAlmostEqual(e["subtotal"], 113.56, places=2)
        self.assertEqual(e["preferred_count"], 1)
        card = picture(r)
        self.assertEqual(card["gear"], "空幕词条潜力小计 113.56")
        self.assertIsNone(e.get("grade"))
        self.assertEqual([m["grade"] for m in marks(r)], ["SSS", "SSS", "SS"])
        self.assertIn("77.78 / 100（SSS）", web(r))
        self.assertIn("23.33 / 30（SSS）", web(r))
        self.assertIn("12.44 / 20（SS）", web(r))
        self.assertNotRegex(str(card), "待核|待确认|核对|未审核|另核|并列|不分先后|未知|未提供|已生效")
        self.assertIn("双暴优先，再看通用伤害增强或倾陷强度", card["equipment"])
        self.assertIn("卡带主属性是暴击伤害，可以保留", card["equipment"])
        self.assertTrue(all(not m["tip"] for m in marks(r)))
        self.assertNotRegex(str([card, marks(r)]), "主项|副项")
        self.assertNotIn("300", str(card))
        self.assertEqual(e["pieces"][0]["unlocked"], 2)
        self.assertIsNone(e["pieces"][0]["active"])
        for compact in (True, False):
            text = web(r, compact)
            self.assertIn("小计 113.56", text)
            self.assertNotIn("300", text)
            self.assertIn("来源激活数 0", text)
            self.assertIn("可选", text)
            self.assertIn("副项同档可选", text)
        self.suit["core"][0]["level"] = 20
        self.e["ordered"] = ["core"]
        updated = self.result()["equipment"]
        self.assertEqual(updated["subtotal"], e["subtotal"])
        self.assertEqual(len(updated["pieces"][0]["active"]), 4)
        self.assertIsNone(updated["pieces"][1]["active"])

    def test_missing_duplicate_unit(self):
        for change in [None, dict(id="atkup", value="3%"), dict(id="defadd", value="1%"),
                       dict(id="unknown", value="1"), dict(id="defadd", value="-1")]:
            p = piece(2, "purple")
            p["properties"].pop()
            if change:
                p["properties"].append(change)
            self.suit["pie"][1] = p
            e = self.result(board_complete=True, empty_cells=15)["equipment"]
            self.assertAlmostEqual(e["subtotal"], 101.11, places=2)
            self.assertEqual((e["counted_cells"], e["read_cells"]), (3, 5))
            self.assertIsNone(e["score"])

    def test_potential_grade_boundaries_for_each_size(self):
        from game_assistant.role_scoring.nte.equipment import potential_grade
        for maximum in (20, 30, 40, 100, 300):
            self.assertEqual(potential_grade(0, maximum), "D")
            self.assertEqual(potential_grade(maximum, maximum), "ACE")
            before = "D"
            for k, label in enumerate(("C", "B", "A", "S", "SS", "SSS", "ACE"), 2):
                edge = maximum * k / 10
                self.assertEqual(potential_grade(edge - .01, maximum), before)
                self.assertEqual(potential_grade(edge - .005, maximum), label)
                self.assertEqual(potential_grade(edge, maximum), label)
                self.assertEqual(potential_grade(edge + .01, maximum), label)
                before = label

    def test_empty_cells_are_not_the_same_as_unread_cells(self):
        r = self.result(board_complete=True, empty_cells=15)
        self.assertEqual(picture(r)["gear"], "空幕词条潜力 113.56 / 300（B）")
        self.assertIn("还可补 15 格", str(picture(r)["equipment"]))
        self.assertEqual(r["equipment"]["grade"], "B")
        for evidence in ({}, dict(board_complete=True), dict(board_complete=True, empty_cells=14)):
            result = self.result(**evidence)
            self.assertIsNone(result["equipment"].get("grade"))
            self.assertNotIn("/ 300", picture(result)["gear"])
            self.assertEqual([m["grade"] for m in marks(result)], ["SSS", "SSS", "SS"])

    def test_scored_zero_receives_d_but_unscorable_pieces_do_not(self):
        self.e["weights"] = dict.fromkeys(SUBS, 0) | dict(hpmaxadd=1)
        r = self.result(board_complete=True, empty_cells=15)
        self.assertEqual(picture(r)["gear"], "空幕词条潜力 0.00 / 300（D）")
        self.assertEqual([m["grade"] for m in marks(r)], ["D", "D", "D"])
        self.suit["pie"][0]["properties"].pop()
        r = self.result(board_complete=True, empty_cells=15)
        self.assertEqual(picture(r)["gear"], "空幕词条潜力小计 0.00")
        self.assertEqual([m.get("grade") for m in marks(r)], ["D", None, "D"])

    def test_board_integrity_and_shape(self):
        self.suit["pie"] = [piece(4) for _ in range(5)]
        self.assertIsNone(self.result()["equipment"]["score"])
        e = self.result(board_complete=True)["equipment"]
        self.assertAlmostEqual(e["score"], 233.33, places=2)
        graded = self.result(board_complete=True)
        self.assertEqual(picture(graded)["gear"], "空幕词条潜力 233.33 / 300（SSS）")
        self.assertIn("233.33 / 300（SSS）", web(graded))
        self.assertEqual([m["grade"] for m in marks(graded)], ["SSS"] * 6)
        self.assertFalse(e["set_met"])
        self.assertEqual(e["shapes"], 1)
        self.suit["pie"] = [piece(4, style=s) for s in [1, 2, 5, 6, 1]]
        for item in self.suit["pie"] + self.suit["core"]:
            item["properties"][-1] = dict(id="damageupgeneralbase", value="2%")
        e = self.result(board_complete=True)["equipment"]
        self.assertTrue(e["set_met"])
        self.assertAlmostEqual(e["score"], 300)
        self.assertEqual(e["grade"], "ACE")
        self.assertTrue(all(p["grade"] == "ACE" for p in e["pieces"]))
        self.suit["pie"].append(piece(2))
        self.assertIsNone(self.result(board_complete=True)["equipment"]["subtotal"])
        self.suit["pie"].pop()
        self.suit["core"].append(piece())
        self.assertIsNone(self.result(board_complete=True)["equipment"]["score"])

    def test_bad_geometry_and_empty(self):
        e = self.result(board_complete=True, empty_cells=15)["equipment"]
        self.assertEqual(e["empty_cells"], 15)
        self.assertEqual(e["maximum"], 300)
        for change in [dict(name="Ⅲ型驱动"), dict(area=4), dict(id="cell2_style9_1_blue")]:
            self.suit["pie"][1] = piece(2) | change
            self.assertIsNone(self.result(board_complete=True, empty_cells=15)["equipment"]["score"])

    def test_per_piece_denominator(self):
        self.e["combinations"]["core"] = {"critdamagebase": [["critbase", "critdamagebase", "atkup", "defadd"]]}
        self.suit["pie"][0] = piece(3, "blue")
        e = self.result()["equipment"]
        self.assertEqual(e["pieces"][0]["score"], 100)
        self.assertAlmostEqual(e["pieces"][1]["score"], 14)
        self.e["combinations"] = {}
        self.assertIsNone(self.result()["equipment"]["subtotal"])
        self.e["status"] = "candidate"
        self.assertIsNone(self.result()["equipment"]["subtotal"])

    def test_three_targets(self):
        self.e["weights"].update(damageupgeneralbase=0, unbalintensitybase=0)
        self.assertIn("三项目标已齐", web(self.result(), True))

    def test_invalid_shape_conditions_never_confirm_set(self):
        rule = self.e["sets"]["suite"]
        valid = ["cell2_style1", "cell3_style1"]
        rule.update(distinct_shapes=2, allowed_shapes=valid)
        def board():
            return self.result(board_complete=True, empty_cells=15)["equipment"]
        self.assertTrue(board()["set_met"])
        for bad in [None, "cell2_style1", {}, [], valid[:1], valid + ["unknown"],
                    valid + [None], valid + [[]], valid + [{}], valid + valid]:
            with self.subTest(bad=bad):
                rule["allowed_shapes"] = bad
                self.assertIsNone(board()["set_met"])
                self.assertIn("套装条件待核", board()["pending"])
        rule.update(allowed_shapes=valid, activation_is_shape_count=1)
        self.assertIsNone(board()["set_met"])
        rule.update(activation_is_shape_count=False, extra_condition=True)
        self.assertIsNone(board()["set_met"])

    def test_bad_cartridge_cannot_supply_points(self):
        self.e["sets"]["suite"]["distinct_shapes"] = 2
        for bad in [dict(id="_orange"), dict(id="bad/orange_orange"), dict(id="nature_blue_orange"),
                    dict(id="cell2_style1_1_orange"), dict(id="nature_1"), dict(quality="blue")]:
            with self.subTest(bad=bad):
                self.suit["core"] = [piece() | bad]
                e = self.result(board_complete=True, empty_cells=15)["equipment"]
                self.assertIsNone(e["set_met"])
                self.assertIsNone(e["score"])
                self.assertIsNone(e["pieces"][0]["score"])
                self.assertAlmostEqual(e["subtotal"], 35.78, places=2)

    def test_stat_id_label_and_completeness_conflicts(self):
        core = self.suit["core"][0]
        core["main_properties"][0]["name"] = "攻击力"
        self.assertNotIn("卡带主属性", str(picture(self.result())["equipment"]))
        self.e["combinations"]["core"] = {"critdamagebase": [["critbase", "critdamagebase", "atkup", "defadd"]]}
        self.assertIsNone(self.result()["equipment"]["pieces"][0]["score"])
        self.e["combinations"]["core"] = "all"
        core["properties"][2]["name"] = "防御力百分比"
        self.assertIsNone(self.result()["equipment"]["pieces"][0]["score"])
        self.suit["core"] = [piece() | {"substats_complete": 0}]
        self.assertIsNone(self.result()["equipment"]["pieces"][0]["score"])

    def test_independent_coverage_and_source_semantics(self):
        self.e["sets"]["suite"]["activation_is_shape_count"] = True
        r = self.result(board_complete=True, empty_cells=15)
        self.assertIsNone(r["equipment"]["set_met"])
        self.assertIn("来源激活数与形状待核", web(r, True))
        self.suit["core"][0]["level"] = None
        self.assertIsNone(self.result()["equipment"]["pieces"][0]["unlocked"])
        self.e["weights"] = dict.fromkeys(SUBS, 0)
        self.assertIsNone(self.result()["equipment"]["subtotal"])
        self.e["weights"]["critbase"] = 1
        self.e["weights"].pop("defadd")
        self.assertIsNone(self.result()["equipment"]["subtotal"])
