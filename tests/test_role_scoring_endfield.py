from collections import Counter
from itertools import permutations, product

import json
import unittest

from game_assistant.adapters.endfield.skland_parse import parse_operator
from game_assistant.role_scoring.endfield import adapt_operator, evaluate, picture, present
from game_assistant.role_scoring.endfield.candidates import PLAN_DRAFTS, ROUTES, WEAPONS
from game_assistant.role_scoring.endfield.equipment import KINDS, NAMES, gem_result, match


def fixture(name="佩丽卡", levels=(80, 60, 1, 8, 6, 6), phase=3, stage=3):
    r = ROUTES[name]
    scope = ("private-account", "server", "role", "instance", "def")
    context = dict(scope=scope, expected=scope, observed_at="2026-12-25T09:32:00+08:00",
                   snapshot_id="snapshot", version="test", route=r["route"], form="常规")
    binding = dict(status="approved", source="skland", version="test", route=r["route"],
                   name=name, char_id="def", revision="synthetic", form="常规")
    phases = {str(i): i for i in range(5)}
    template = dict(binding, targets=[r["level"], 90, *r["skills"]], weights=r["weights"][:],
                    phases=dict(operator=phases, weapon=phases), mode="total",
                    skill_ids=list("abcd"), nodes=[], nodes_reviewed=True,
                    priority=r["priority"], skill_caps={"1": 3, "2": 6, "3": 9, "4": 12})
    data = dict(id="instance", char_id="def", level=levels[0], evolve_phase=phase,
                adaptation={"3": True}, skills=[dict(id=k, level=v)
                                               for k, v in zip("abcd", levels[2:])],
                weapon=dict(id="w", level=levels[1], breakthrough_level=stage))
    if name == "小刻":
        template["nodes"] = [dict(id="talent", label="无底武器库精一档", rank=2, phase=1)]
        data["talents"] = dict(talent=2)
    return data, context, template, binding


def run(f):
    data, context, t, e = f
    result = evaluate(adapt_operator(data, **context), training_template=t, equipment_template=e)
    json.dumps(result, allow_nan=False)
    return result


class Training(unittest.TestCase):
    def test_cards(self):
        for name, levels, phase, stage, before, after in [
                ("佩丽卡", [80,60,1,8,6,6], 3,3,60.28,69.39),
                ("小刻", [80,90,6,9,9,9], 3,4,79.21,90.12),
                ("伊冯", [80,80,7,10,9,9], 4,3,78.87,94)]:
            f = fixture(name, levels, phase, stage)
            result = run(f)
            t = result["training"]
            self.assertEqual(round(t["score"], 2), before)
            self.assertEqual(round(t["projected"], 2), after)
            self.assertAlmostEqual(t["score"] + t["required_points"] + t["optional_points"], 100)
            for compact in (True, False):
                card = present(result, compact=compact)
                lines = " ".join(card["lines"])
                self.assertIn(str(before), lines)
                self.assertIn(f"{after:.2f}", lines)
                self.assertNotIn("private-account", lines)
                if name == "小刻":
                    self.assertEqual(lines.count("完成精四"), 1)
                    self.assertIn("连携技 9 级 → 专三、终结技 9 级 → 专三", lines)
                if name == "伊冯":
                    self.assertIn("优先 · 战技 专一 → 专三、终结技 9 级 → 专三", lines)
                    self.assertNotIn("不分先后", lines)
                    self.assertNotIn("同优先级", lines)
                    self.assertIn("武器 80 级突破", lines)
            finished = run(fixture(name, f[2]["targets"], 4, 4))["training"]
            self.assertEqual(finished["recommendation"], "met")
            self.assertEqual(round(finished["score"], 2), after)

    def test_partial(self):
        f = fixture()
        parsed = parse_operator(dict(
            id="instance", charData=dict(id="def", name="佩丽卡", skills=[dict(id="b", name="战技")]),
            level=80, userSkills={"b": dict(level=8)},
            bodyEquip=dict(equipId="armor", equipData=dict(name="护甲")),
            weapon=dict(weaponData=dict(name="武器"), level=60, breakthroughLevel=3,
                        gem=dict(terms=[dict(name="意志", cost="3")]))))
        f = (parsed, *f[1:])
        f[2]["phases"] = {}
        f[3]["aliases"] = {"意志": ["基础","意志提升"]}
        result = run(f)
        for key in ("score", "remaining", "projected", "required_points"):
            self.assertIsNone(result["training"][key])
        for compact in (True, False):
            lines = " ".join(present(result, compact=compact)["lines"])
            for text in ("战技 8 级 → 9 级", "确认武器 60 级", "意志", "普攻", "连携技", "终结技"):
                self.assertIn(text, lines)
            self.assertNotIn("+3", lines)

    def test_revisions_are_independent(self):
        f = fixture()
        first = run(f)
        f[2]["targets"][3] = 8
        f[2]["revision"] = "new"
        second = run(f)
        self.assertEqual(first["training"]["score"], second["training"]["score"])
        self.assertNotEqual(first["training"]["projected"], second["training"]["projected"])
        self.assertEqual(first["training_revision"], "synthetic")
        f[2]["weights"] = [8,24,14,14]
        self.assertNotEqual(first["training"]["score"], run(f)["training"]["score"])
        f[2]["targets"][3] = None
        self.assertIsNone(run(f)["training"]["projected"])

    def test_nodes(self):
        f = fixture("小刻", [90,90,12,12,12,12], 4,4)
        for rank, expected in [(1,"unmet"), (None,"pending"), (2,"met")]:
            f[0]["talents"]["talent"] = rank
            t = run(f)["training"]
            self.assertEqual((t["score"], t["recommendation"]), (100, expected))
        f[2]["nodes"][0].update(requires="pre", requires_label="前置")
        f[0]["talents"]["pre"] = 0
        self.assertEqual(run(f)["training"]["recommendation"], "pending")
        f[0]["talents"]["talent"] = 0
        self.assertEqual(run(f)["training"]["required"][0]["prerequisite"], "开启前置")
        f[2]["nodes_reviewed"] = False
        self.assertIsNone(run(f)["training"]["projected"])

    def test_mastery(self):
        f = fixture("佩丽卡", [90,90,12,8,12,12], 4,4)
        row = f[0]["skills"][0]
        for mode, level, mastery, expected in [
                ("total",12,3,12), ("total",12,1,None), ("split",9,3,12),
                ("split",8,1,None), ("split",9,None,None), (None,9,None,None),
                (None,8,None,8), (None,12,None,None), ("total",13,None,None)]:
            for other in f[0]["skills"][2:]:
                other.update(level=9 if mode == "split" else 12, mastery=3)
            row.update(level=level, mastery=mastery)
            f[2]["mode"] = mode
            t = run(f)["training"]
            self.assertEqual(t["parts"][2]["current"], expected)
            if expected == 12:
                self.assertEqual(round(t["score"], 2), 90.55)
                self.assertEqual(t["recommendation"], "unmet")
        f[0]["skills"].append(row)
        self.assertIn("普攻重复技能", run(f)["training"]["pending"])

    def test_gates(self):
        f = fixture("小刻", [80,90,6,9,9,9], 3,4)
        for value, hint in [(None,"确认装备适配·三"), (False,"开启装备适配·三"), (True,"完成精四")]:
            f[0]["adaptation"]["3"] = value
            self.assertEqual(run(f)["training"]["required"][0]["prerequisite"], hint)
        f[0]["evolve_phase"] = 4
        self.assertEqual(round(run(f)["training"]["score"], 2), 79.21)
        f[0]["skills"][2]["level"] = 10
        self.assertEqual(round(run(f)["training"]["score"], 2), 81.03)
        f[0]["evolve_phase"] = 3
        self.assertIsNone(run(f)["training"]["score"])
        f = fixture(levels=[1]*6, phase=0, stage=0)
        self.assertEqual(run(f)["training"]["score"], 0)
        f = fixture()
        for stage, hint in [(2,"武器60级突破"), (3,"武器先升至80再突破"), (None,"确认武器60级上限与突破")]:
            f[0]["weapon"]["breakthrough_level"] = stage
            t = run(f)["training"]
            self.assertEqual(t["required"][0]["prerequisite"], hint)
            self.assertEqual(round(t["score"],2),60.28)

    def test_identity_and_review(self):
        f = fixture()
        obs = adapt_operator(f[0], **f[1])
        obs["training_template"] = f[2]
        self.assertIsNone(evaluate(obs)["training"]["score"])
        for key, value in [("status","candidate"), ("source","other"), ("version","old"),
                           ("char_id","another"), ("route","another"), ("form","other")]:
            self.assertIsNone(evaluate(obs,training_template={**f[2],key:value})["training"]["score"])
        for key in ("snapshot_id", "observed_at"):
            f[0]["weapon"][key] = "other"
            self.assertEqual(run(f)["training"]["status"], "unavailable")
            del f[0]["weapon"][key]
        f[1]["expected"] = ("private-account","other","role","instance","def")
        self.assertEqual(run(f)["training"]["status"], "unavailable")
        f = fixture("诀")
        f[1]["form"] = None
        f[2].update(form="意", panel_verified=True)
        f[0]["panel"] = dict(intellect=5,will=5)
        self.assertIsNone(run(f)["training"]["score"])
        f[0]["panel"]["will"] = 6
        self.assertIsNotNone(run(f)["training"]["score"])
        f = fixture("管理员")
        f[1]["form"] = "男"
        f[2]["form"] = "女"
        self.assertIsNone(run(f)["training"]["score"])

    def test_candidates(self):
        self.assertEqual((len(ROUTES), len(WEAPONS)), (36,62))
        self.assertEqual(len({tuple(w["terms"]) for w in WEAPONS.values()}),55)
        self.assertEqual(sum(len(r["plans"]) for r in ROUTES.values()),68)
        self.assertEqual(sum(r["mastery"] for r in ROUTES.values()),112)
        self.assertEqual(sum(len(s) for r in ROUTES.values() for s in r["talents"].values()),144)
        pairs = set()
        for name,r in ROUTES.items():
            self.assertEqual((len(r["names"]),len(r["talents"]),sum(r["weights"])),(4,2,60))
            self.assertEqual(sum(max(0,x-9) for x in r["skills"]),r["mastery"])
            f = fixture(name,[r["level"],90,*r["skills"]],4,4)
            f[1]["form"] = f[2]["form"] = {"管理员":"女","诀":"意"}.get(name,"常规")
            self.assertEqual(round(run(f)["training"]["score"],2), r["target"])
            for w in WEAPONS:
                if w in r["base_weapons"] or w in r["image_weapons"]:
                    self.assertEqual(WEAPONS[w]["type"],r["type"])
                    pairs.add((name,w))
        self.assertEqual(len(pairs),84)



class Equipment(unittest.TestCase):
    def setUp(self):
        self.f = fixture()
        data, _, _, e = self.f
        e.update(catalog={
            "a": dict(slot="护甲", series="清波", model="清波重甲"),
            "b": dict(slot="护手", series="动火", model="动火用手套"),
            "c": dict(slot="配件", series="清波", model="清波定位仪"),
            "d": dict(slot="配件", series="脉冲式", model="脉冲式校准器")},
            three_piece=["清波","脉冲式"],
            plans=[dict(name=s, items=[dict(series=s)]*3+[dict(model="动火用手套")])
                   for s in ("清波","脉冲式")],
            weapons={"w":dict(name="遗忘", revision="x", terms=["智识提升","法术提升","夜幕"]),
                     "v":dict(name="悼亡诗", revision="x", terms=["智识提升","攻击提升","夜幕"])},
            aliases={"智识提升":["基础","智识提升"], "攻击提升":["附加","攻击提升"],
                     "夜幕":["技能","夜幕"], "意志":["基础","意志提升"]})
        data["equipment"] = [dict(slot=s, id=k, instance_id=s) for s,k in zip(
            ("bodyEquip","armEquip","firstAccessory","secondAccessory"),"abcc")]
        data["weapon"]["gem"] = dict(terms=[dict(name=n,cost=3) for n in ("夜幕","攻击提升","智识提升")])
        self.gear = data["equipment"]
        self.weapon = data["weapon"]
        self.e = e

    def equipment(self):
        return run(self.f)["equipment"]

    def test_plan_lines_have_no_outer_whitespace(self):
        for expected in ("清波 符合", "清波 待核", "清波 不符 配件二"):
            if expected == "清波 待核":
                self.gear.pop()
            elif expected == "清波 不符 配件二":
                self.gear.append(dict(slot="secondAccessory", id="d"))
            result = run(self.f)
            with self.subTest(expected=expected):
                self.assertIn(expected, present(result)["lines"])
                for compact in (False, True):
                    report = present(result, compact=compact)
                    for line in [report["title"], *report["lines"]]:
                        self.assertEqual(line, line.strip())

    def test_plans(self):
        self.assertEqual(self.equipment()["fit"],"符合")
        self.gear[-1]["id"] = "d"
        self.assertEqual(self.equipment()["fit"],"不符")
        self.e["plans"] = [dict(name="散搭", items=[dict(model=m) for m in
                            ("清波重甲","动火用手套","脉冲式校准器","清波定位仪")])]
        self.assertEqual(self.equipment()["fit"],"符合")
        self.assertFalse(any(s["active"] for s in self.equipment()["sets"]))
        self.gear[-1]["id"] = "c"
        self.assertTrue(self.equipment()["sets"][0]["active"])
        self.assertEqual(self.equipment()["fit"],"不符")
        self.gear.pop(1)
        self.assertTrue(self.equipment()["sets"][0]["active"])
        self.e["plans"][0]["items"][2] = dict(model="清波定位仪")
        self.assertEqual(self.equipment()["fit"],"待核")
        self.gear.append(dict(slot="armEquip",empty=True))
        self.assertEqual(self.equipment()["fit"],"不符")

    def test_duplicates(self):
        self.gear.append(self.gear[-1].copy())
        self.assertEqual(self.equipment()["fit"],"待核")
        self.gear.pop()
        self.gear[-1]["instance_id"] = self.gear[-2]["instance_id"]
        self.assertEqual(self.equipment()["fit"],"待核")
        self.assertEqual(self.equipment()["slots"][-2]["status"],"冲突")

    def test_gem(self):
        self.assertEqual(self.equipment()["gem"]["coverage"],2)
        self.weapon.update(id="v",name="同名")
        self.assertEqual(self.equipment()["gem"]["coverage"],3)
        self.weapon.pop("id")
        self.assertIsNone(self.equipment()["gem"]["coverage"])
        self.weapon["id"] = "v"
        terms = self.weapon["gem"]["terms"]
        terms.append(dict(name="意志"))
        self.assertIsNone(self.equipment()["gem"]["coverage"])
        terms.pop()
        terms.pop(0)
        self.assertIsNone(self.equipment()["gem"]["coverage"])
        self.weapon["gem"]["complete"] = True
        self.assertEqual(self.equipment()["gem"]["coverage"],2)
        self.weapon.pop("gem")
        self.weapon["gem_empty"] = True
        self.assertEqual(self.equipment()["gem"]["status"],"未装基质")
        self.assertEqual(round(run(self.f)["training"]["score"],2),60.28)

    def test_unresolved_set_and_bound_gem(self):
        self.gear.pop()
        self.assertIsNone(self.equipment()["sets"][0]["active"])
        self.weapon["instance_id"] = "new"
        self.weapon["gem"]["weapon_instance_id"] = "old"
        self.assertIsNone(self.equipment()["gem"]["coverage"])
        self.e["plans"] = PLAN_DRAFTS["佩丽卡"]
        self.assertFalse(self.equipment()["plans"])

    def test_independent(self):
        self.f[2]["status"] = "candidate"
        self.assertEqual(self.equipment()["status"],"complete")
        self.e["status"] = "candidate"
        self.assertEqual(self.equipment()["fit"],"待核")
        self.assertIsNone(self.equipment()["gem"]["coverage"])



class CatalogChecks(unittest.TestCase):
    def test_all_equipment_permutations(self):
        counts = Counter()
        positions = ("护甲", "护手", "配件", "配件")
        for name, plans in PLAN_DRAFTS.items():
            self.assertEqual([p["name"] for p in plans], ROUTES[name]["plans"])
            for plan in plans:
                self.assertEqual(plan["status"], "candidate")
                arranged = next(order for order in permutations(plan["items"])
                                if all(rule.get("slot", pos) == pos
                                       for rule, pos in zip(order, positions)))
                for order in (arranged, arranged[:2] + arranged[2:][::-1]):
                    for states in product(range(3), repeat=4):
                        slots = []
                        for slot, state, rule in zip(NAMES, states, order):
                            row = dict(rule, slot=slot, status="已确认")
                            if state == 1:
                                row.update(model="外部型号", series="外部系列")
                            if state == 2:
                                row = dict(slot=slot, status="未读到")
                            slots.append(row)
                        actual = match(slots, plan)["status"]
                        expected = "不符" if 1 in states else "待核" if 2 in states else "符合"
                        self.assertEqual(actual, expected, (name, states))
                        counts[actual] += 1
        self.assertEqual(counts, {"符合":136, "不符":8840, "待核":2040})

    def test_all_gem_permutations(self):
        counts = Counter()
        for name, ref in WEAPONS.items():
            for hits in product((0,1), repeat=3):
                aliases = {key: (key, term if hit else "其他")
                           for key,term,hit in zip(KINDS,ref["terms"],hits)}
                template = dict(weapons={"w":dict(ref,name=name,revision="test")}, aliases=aliases)
                for visible in product((0,1), repeat=3):
                    for order in permutations(range(3)):
                        terms = [dict(name=KINDS[i]) for i in order if visible[i]]
                        result = gem_result(dict(id="w",gem=dict(terms=terms)),template)
                        self.assertEqual(result["coverage"],sum(hits) if all(visible) else None)
                        counts[result["status"]] += 1
        self.assertEqual(counts, {"已核":2976, "待核":20832})



class Picture(unittest.TestCase):
    def card(self, f):
        result = run(f)
        original = json.dumps(result)
        full = present(result)
        card = picture(result)
        self.assertEqual(json.dumps(result), original)
        self.assertEqual(present(result), full)
        self.assertEqual(set(card), {"play", "score", "state", "summary", "required",
                                     "optional", "pending", "equipment", "gear"})
        for key in ("required", "optional", "pending", "equipment"):
            self.assertIsInstance(card[key], list)
            self.assertTrue(all(isinstance(line, str) and line for line in card[key]))
        text = json.dumps(card, ensure_ascii=False)
        self.assertEqual(card["pending"], [])
        self.assertIn(card["state"], ("还能提升", "已达推荐", "已练满", ""))
        for token in ("private-account", "2026-12", "·", "；", ";", "snapshot", "synthetic",
                      "待核", "待确认", "核对", "未审核", "另核", "并列", "不分先后", "未知",
                      "未提供", "未读到", "还差", "确认", "缺数据"):
            self.assertNotIn(token, text)
        return card

    def test_perlica(self):
        case = Equipment()
        case.setUp()
        card = self.card(case.f)
        self.assertEqual((card["play"], card["score"], card["state"]), ("易伤", "60.28", "还能提升"))
        self.assertEqual(card["summary"], "升到推荐等级后 69.39 分")
        self.assertLessEqual(len(card["optional"]), 3)
        self.assertIn("60 → 80，再突破升至 90", card["required"][0])
        self.assertIn("战技 8 → 9", card["required"])
        self.assertEqual(card["gear"], "基质匹配 2/3")
        self.assertIn("「遗忘」基质附加词条 攻击提升 → 法术提升", card["equipment"])
        self.assertIn("已完成「清波」搭配", card["equipment"])
        for compact in (True, False):
            web = present(run(case.f), compact=compact)["lines"]
            self.assertIn("武器先升至 80 级再突破", web)
            self.assertNotIn("武器前提 · 武器", "".join(web))
            self.assertNotIn("不分先后", "".join(web))
        self.assertEqual(card["optional"], [
            "精四后，干员 80 → 90",
            "普攻 1 → 9，连携技、终结技 6 → 9",
            "以上三项精四后可升至专三",
        ])
        self.assertNotIn("四件已齐", "".join(card["equipment"]))
        case.gear.pop()
        case.weapon["gem"]["terms"].pop()
        partial = self.card(case.f)
        self.assertEqual(partial["gear"], "")
        self.assertNotIn("配件二", "".join(partial["equipment"]))
        case.gear.append(dict(slot="secondAccessory", id="d"))
        self.assertIn("配件二改用清波系列", self.card(case.f)["equipment"])
        case.e["plans"] = [dict(name="指定款", items=[
            dict(model=m) for m in ("清波重甲","动火用手套","清波定位仪","清波定位仪")])]
        self.assertIn("配件二改用「清波定位仪」", self.card(case.f)["equipment"])

    def test_shared_mastery_keeps_independent_goals(self):
        f = fixture("小刻", [80,90,6,8,7,8], 3,4)
        f[0]["talents"].update(talent=1, prior=0)
        f[2]["nodes"][0].update(requires="prior", requires_label="前置天赋")
        card = self.card(f)
        self.assertEqual(card["required"][:3], [
            "战技 8 → 9", "连携技 7 → 9，终结技 8 → 9", "以上两项精四后可升至专三"])
        self.assertIn("开启前置天赋，再解锁「无底武器库」的精一效果", card["required"])
        f[2]["targets"][-1] = 11
        separate = "".join(self.card(f)["required"])
        self.assertNotIn("以上", separate)
        self.assertIn("专二", separate)
        self.assertIn("专三", separate)
        f[2]["targets"][-1] = 12
        f[2]["priority"] = [3]
        separate = "".join(self.card(f)["required"])
        self.assertNotIn("以上", separate)
        self.assertLess(separate.index("终结技"), separate.index("连携技"))

    def test_shared_mastery_respects_stage_and_existing_mastery(self):
        f = fixture("小刻", [80,90,6,9,7,8], 3,4)
        f[0]["adaptation"]["3"] = False
        self.assertNotIn("以上", "".join(self.card(f)["required"]))
        f[0].update(evolve_phase=4)
        f[0]["skills"][3]["level"] = 10
        text = "".join(self.card(f)["required"])
        self.assertIn("连携技 7 → 9", text)
        self.assertIn("终结技 专一 → 专三", text)
        self.assertNotIn("精四后", text)

    def test_shared_mastery_fits_with_two_optional_level_actions(self):
        f = fixture("佩丽卡", [80,80,1,8,6,6], 3,3)
        f[2]["targets"][1] = 80
        lines = self.card(f)["optional"]
        self.assertEqual(len(lines), 3)
        self.assertIn("干员 80 → 90", lines[0])
        self.assertIn("突破后，武器 80 → 90", lines[1])
        self.assertIn("普攻 1 → 9，连携技、终结技 6 → 9", lines[2])
        self.assertIn("精四后可升至专三", lines[2])

    def test_shared_mastery_keeps_both_priority_groups(self):
        f = fixture("伊冯", [80,90,4,5,6,7], 3,4)
        f[2]["targets"] = [80,90,12,12,12,12]
        self.assertEqual(self.card(f)["required"], [
            "先练战技 5 → 9，终结技 7 → 9", "以上两项精四后可升至专三",
            "普攻 4 → 9，连携技 6 → 9", "以上两项精四后可升至专三",
        ])

    def test_kay(self):
        f = fixture("小刻", [80,90,6,9,9,9], 3,4)
        card = self.card(f)
        self.assertEqual(card["score"], "79.21")
        self.assertIn("90.12", card["summary"])
        self.assertEqual("".join(card["required"] + card["optional"]).count("精四"), 1)
        self.assertIn("精四后，连携技、终结技 9 → 专三", card["required"][0])
        self.assertIn("干员 80 → 90", card["optional"])
        f[0]["adaptation"]["3"] = False
        self.assertIn("先开启装备适配三", self.card(f)["required"][0])
        f = fixture("小刻", [90,90,12,12,12,12], 4,4)
        for rank, state in [(None, ""), (1, "还能提升"), (2, "已练满")]:
            f[0]["talents"]["talent"] = rank
            card = self.card(f)
            self.assertEqual((card["score"], card["state"]), ("100.00", state))
            if rank == 1:
                self.assertEqual(card["required"], ["解锁「无底武器库」的精一效果"])
                self.assertIn("解锁「无底武器库」的精一效果", "".join(present(run(f))["lines"]))
                self.assertEqual(card["summary"], "")
            else:
                self.assertFalse(card["required"])
            if rank is None:
                self.assertFalse(card["summary"])

    def test_yvonne_and_missing(self):
        f = fixture("伊冯", [80,80,7,10,9,9], 4,3)
        card = self.card(f)
        self.assertEqual(card["score"], "78.87")
        self.assertIn("94.00", card["summary"])
        self.assertTrue(card["required"][0].startswith("先练战技"))
        self.assertNotIn("优先", "".join(card["required"]))
        self.assertEqual((card["gear"], card["equipment"]), ("", []))
        self.assertIn("战技 专一 → 专三", card["required"][0])
        self.assertIn("终结技 9 → 专三", card["required"][0])
        self.assertIn("突破后，武器 80 → 90", card["required"])
        f[0]["weapon"].pop("breakthrough_level")
        f[0]["skills"].pop()
        card = self.card(f)
        self.assertIsNone(card["score"])
        self.assertEqual(card["state"], "")
        self.assertEqual(card["summary"], "已知小计 65.05 分")
        self.assertIn("武器 80 级，目标 90 级", card["required"])
        self.assertNotIn("终结技", "".join(card["required"]))
        f[2]["status"] = f[3]["status"] = "candidate"
        self.assertEqual(self.card(f)["play"], "")
        self.assertEqual(self.card(f)["summary"], "")

    def test_picture_gates(self):
        f = fixture("伊冯", [65,2,7,9,9,9], 3,0)
        f[0]["exploration_limit"] = 70
        text = "".join(self.card(f)["required"]).replace(" ", "")
        self.assertIn("探索上限70", text)
        self.assertIn("武器2→20", text)
        self.assertIn("突破", text)
        self.assertNotIn("再突破升至40，再", text)
        self.assertNotIn("突破升至90", text)
        f = fixture("小刻", [78,90,6,9,9,9], 3,4)
        f[0]["adaptation"] = {}
        text = "".join(self.card(f)["required"]).replace(" ", "")
        self.assertLess(text.index("78→80"), text.index("装备适配三"))
        self.assertLess(text.index("装备适配三"), text.index("精四"))
        self.assertLess(text.index("精四"), text.index("专三"))
        f = fixture("小刻", [60,90,6,6,6,6], 2,4)
        f[0]["talents"] = {"talent":0, "pre":0}
        f[2]["nodes"][0].update(phase=3, requires="pre", requires_label="前置天赋")
        text = "".join(self.card(f)["required"])
        self.assertLess(text.index("精三"), text.index("前置天赋"))
        self.assertLess(text.index("前置天赋"), text.index("无底武器库"))
        self.assertNotIn("6 → 专三", text)
        self.assertNotIn("6 → 9", text + "".join(self.card(f)["optional"]))

    def test_picture_unambiguous_changes_only(self):
        case = Equipment()
        case.setUp()
        case.e["plans"] = [dict(name="混搭", items=[
            dict(model=m) for m in ("清波重甲","动火用手套","清波定位仪","脉冲式校准器")])]
        # Either accessory could change. Do not claim a specific one is wrong.
        self.assertNotIn("改用", "".join(self.card(case.f)["equipment"]))
        case.weapon["gem"]["terms"].pop()
        case.weapon["gem"]["complete"] = True
        self.assertIn("「遗忘」基质基础词条 补上智识提升", self.card(case.f)["equipment"])
        case.weapon["gem"]["weapon_id"] = "other"
        self.assertEqual(self.card(case.f)["gear"], "")
        self.assertNotIn("遗忘", "".join(self.card(case.f)["equipment"]))

    def test_picture_no_invented_progress(self):
        f = fixture(levels=[1]*6, phase=0, stage=0)
        f[0]["skills"].pop()
        card = self.card(f)
        self.assertEqual((card["score"], card["summary"]), (None, "已知小计 0.00 分"))
        self.assertEqual(card["state"], "")
        f[2].update(route="辅助待确认")
        f[1]["route"] = f[3]["route"] = f[2]["route"]
        self.assertEqual(self.card(f)["play"], "")

    def test_picture_optional_and_empty(self):
        f = fixture(levels=[65,2,1,8,6,6], stage=0)
        f[0]["exploration_limit"] = 70
        f[2]["targets"] = [65,2,1,8,6,6]
        card = self.card(f)
        self.assertEqual(card["state"], "已达推荐")
        self.assertIn("探索上限 70", "".join(card["optional"]))
        self.assertNotIn("2 → 90", "".join(card["optional"]))
        f[0].update(level=None, skills=[], weapon=None)
        card = self.card(f)
        self.assertEqual((card["score"],card["summary"],card["state"]), (None,"",""))
        self.assertEqual((card["required"],card["optional"],card["equipment"]), ([],[],[]))




class WebCopy(unittest.TestCase):
    def test_score_distance_and_optional_gain(self):
        lines = present(run(fixture()))["lines"]
        text = " ".join(lines)
        self.assertIn("距满分 39.72 分", text)
        self.assertIn("升到推荐等级后 69.39 分", text)
        self.assertIn("可选项练满可再加 30.61 分", text)
        self.assertIn("干员 80 级", text)
        self.assertIn("原值 8 级", text)
        self.assertIn("skland · test", text)
        for old in ("总余量", "先做", "必需", "最终目标", "另余", "还可练"):
            self.assertNotIn(old, text)
        met = run(fixture(levels=[80,90,1,9,6,6], stage=4))
        text = " ".join(present(met)["lines"])
        self.assertIn("已达推荐", text)
        self.assertEqual(text.count("30.61 分"), 1)

    def test_max_score_with_incomplete_talent(self):
        f = fixture("小刻", [90,90,12,12,12,12], 4,4)
        for rank, status in [(1, "未达推荐，还需解锁天赋"), (None, "推荐状态待确认"), (2, "已达推荐")]:
            f[0]["talents"]["talent"] = rank
            for compact in (True, False):
                lines = present(run(f), compact=compact)["lines"]
                self.assertEqual(lines[0], "100.00 / 100 · " + status)
                self.assertNotIn("距满分", "".join(lines))
                if rank is None:
                    self.assertIn("无底武器库", "".join(lines))
                    self.assertNotIn("还需解锁天赋", "".join(lines))

    def test_incomplete_does_not_project(self):
        f = fixture()
        f[0]["skills"].pop()
        text = " ".join(present(run(f))["lines"])
        self.assertIn("终结技", text)
        self.assertIn("待核", text)
        for claim in ("距满分", "升到推荐等级后", "练满可再加"):
            self.assertNotIn(claim, text)


class StageBoundaries(unittest.TestCase):
    @staticmethod
    def displays(result, *, optional=False):
        for compact in ([False] if optional else [False, True]):
            text = "".join(present(result, compact=compact)["lines"])
            yield text.replace(" ", "").replace("·", "").replace("级→", "→")

    def test_exploration_and_weapon_independent(self):
        f = fixture("伊冯", [65,2,7,9,9,9], 3,0)
        score = run(f)["training"]["score"]
        f[0]["exploration_limit"] = 70
        result = run(f)
        self.assertEqual(result["training"]["score"], score)
        rows = {r["label"]: r for r in result["training"]["required"]}
        self.assertEqual((rows["干员"]["next_target"], rows["武器"]["next_target"]), (70,20))
        self.assertEqual((rows["干员"]["target"], rows["武器"]["target"]), (90,90))
        for text in self.displays(result):
            self.assertIn("探索上限70", text)
            self.assertIn("武器先升至20", text)
            self.assertIn("40级上限", text)
            for invalid in ("65→90", "2→90", "突破升至90", "70→90"):
                self.assertNotIn(invalid, text)
        f[0]["level"] = 70
        for text in self.displays(run(f)):
            self.assertIn("解除限制", text)
            self.assertNotIn("先升至70", text)

    def test_two_promotions_and_skill_cap(self):
        f = fixture("伊冯", [60,90,6,6,6,6], 2,4)
        for text in self.displays(run(f)):
            self.assertIn("确认装备适配二", text)
            self.assertIn("完成精三", text)
            self.assertNotIn("60→90", text)
            self.assertNotIn("6→9", text)
            self.assertNotIn("6→专三", text)
        f[0]["skills"][1]["level"] = 4
        for text in self.displays(run(f)):
            self.assertIn("战技4→6", text)
            self.assertNotIn("4→9", text)

    def test_kay_order(self):
        f = fixture("小刻", [78,90,6,9,9,9], 3,4)
        f[0]["adaptation"] = {}
        result = run(f)
        for text in self.displays(result):
            self.assertIn("78→80", text)
            self.assertIn("到80级后确认装备适配三", text)
            self.assertLess(text.index("78→80"), text.index("装备适配三"))
            self.assertLess(text.index("装备适配三"), text.index("完成精四"))
            self.assertLess(text.index("完成精四"), text.index("专三"))
            self.assertEqual(text.count("完成精四"), 1)
            self.assertNotIn("78→90", text)
        self.assertTrue(any("适配" in p for p in result["training"]["pending"]))

    def test_optional_only_does_not_block_recommendation(self):
        f = fixture(levels=[65,2,1,8,6,6], stage=0)
        f[0]["exploration_limit"] = 70
        f[2]["targets"] = [65,2,1,8,6,6]
        result = run(f)
        self.assertEqual(result["training"]["recommendation"], "met")
        self.assertEqual(picture(result)["required"], [])
        for text in self.displays(result, optional=True):
            self.assertIn("探索上限70", text)
            self.assertIn("武器先升至20", text)
            self.assertNotIn("65→90", text)
            self.assertNotIn("2→90", text)
        f[0].update(level=81, evolve_phase=4, exploration_limit=85)
        for text in self.displays(run(f), optional=True):
            self.assertIn("探索上限85", text)
            self.assertNotIn("81→90", text)

    def test_exploration_inside_next_phase(self):
        f = fixture("伊冯", [80,90,9,9,9,9], 3,4)
        f[0]["exploration_limit"] = 85
        for text in self.displays(run(f)):
            self.assertIn("探索上限85", text)
            self.assertNotIn("80→90", text)

    def test_talent_phase_and_dependency(self):
        f = fixture("小刻", [60,90,6,6,6,6], 2,4)
        f[0]["talents"]["talent"] = 0
        f[2]["nodes"][0].update(phase=3, requires="pre", requires_label="前置天赋")
        for prior, action in [(0,"开启前置天赋"), (None,"确认前置天赋")]:
            f[0]["talents"]["pre"] = prior
            result = run(f)
            node = next(r for r in result["training"]["required"] if r["kind"] == "node")
            self.assertEqual(node["steps"], ["确认装备适配·二", "完成精三", action])
            for text in self.displays(result):
                self.assertIn(action, text)
                self.assertIn("完成精三", text)
                self.assertIn("无底武器库", text)
        f[0]["evolve_phase"] = None
        for text in self.displays(run(f)):
            self.assertIn("确认干员等级与精英阶段", text)
            self.assertIn("确认前置天赋", text)


    def test_next_targets_are_bounded_in_all_stages(self):
        for stage, (floor, ceiling) in enumerate([(1,20),(20,40),(40,60),(60,80),(80,90)]):
            for level in {floor, ceiling-1, ceiling}:
                for optional in (True, False):
                    f = fixture("伊冯", [level,level,1,1,1,1], stage,stage)
                    if optional:
                        f[2]["targets"][:2] = [level,level]
                    training = run(f)["training"]
                    key = "optional" if optional else "required"
                    for row in training[key]:
                        if row["label"] in ("干员","武器"):
                            self.assertEqual(row["next_target"], ceiling if level < ceiling else None)
                            self.assertEqual(row["target"], 90)
