"""Offline NTE release checks using synthetic role endpoint rows."""
import hashlib
import json
import unittest

from game_assistant.adapters.neverness.parse import parse_roles
from game_assistant.role_scoring import nte
from game_assistant.role_scoring.nte.release import DEFINITIONS, options_for, rules_for


def role_row():
    def stats(crit, damage, attack, defense):
        return [
            {"id": "critbase", "name": "暴击率", "value": crit},
            {"id": "critdamagebase", "name": "暴击伤害", "value": damage},
            {"id": "atkup", "name": "攻击力百分比", "value": attack},
            {"id": "defadd", "name": "防御力", "value": defense},
        ]

    return {
        "id": "1052", "name": "浔", "alev": 80, "fork": {"alev": 70, "blev": 5},
        "skills": [{"name": "浮世来潮", "level": 11}], "awakenLev": 6,
        "suit": {
            "suitActivateNum": 4,
            "core": [{
                "id": "cosmos_orange", "lev": 20,
                "mainProperties": [{"id": "critbase", "name": "暴击率", "value": "30%"}],
                "properties": stats("10%", "20%", "12.5%", "80"),
            }],
            "pie": [{
                "id": "cell3_style1_2_orange", "name": "Ⅲ型驱动", "lev": 10,
                "properties": stats("3%", "6%", "3.75%", "24"),
            }],
        },
    }


def score(row, status="approved"):
    role = parse_roles({"data": [row]}).entries[0]
    rules = rules_for("1052")
    template = dict(rules.pop("equipment"), status=status)
    evidence = rules.pop("evidence")
    training = rules.pop("training")
    obs = nte.adapt_role(role, **rules, **evidence)
    return nte.evaluate(obs, training_template=training, equipment_template=template)


class ReleaseTest(unittest.TestCase):
    def test_exact_definition_and_fresh_policy(self):
        self.assertEqual(len(DEFINITIONS), 28)
        for other in ("1052 ", "浔", "9999", 1052, None):
            self.assertIsNone(rules_for(other))
        rule = rules_for("1052")
        self.assertEqual(rule["training"]["status"], "review")
        self.assertEqual(rule["evidence"], {})
        rule["equipment"]["weights"]["critbase"] = 0
        rule["evidence"]["board_complete"] = True
        fresh = rules_for("1052")
        self.assertEqual(fresh["equipment"]["weights"]["critbase"], 1)
        self.assertEqual(fresh["evidence"], {})

    def test_parser_to_web_and_picture(self):
        result = score(role_row())
        self.assertIsNone(result["training"]["score"])
        self.assertIsNone(result["training"]["upgrades"])
        gear = result["equipment"]
        self.assertEqual(gear["preferred_count"], 1)
        self.assertIsNone(gear["set_met"])
        self.assertIsNone(gear["grade"])
        self.assertEqual([p["unlocked"] for p in gear["pieces"]], [4, 2])
        self.assertTrue(all(p["active"] is None for p in gear["pieces"]))
        self.assertIn("卡带主项 暴击率 30% · 优先", nte.present(result)["lines"])
        self.assertEqual(nte.picture(result)["gear"], "空幕词条潜力小计 99.41")
        self.assertIn("卡带主属性是暴击率，可以保留", nte.picture(result)["equipment"])
        self.assertEqual([(m["position"], m["score"], m["grade"]) for m in nte.marks(result)],
                         [(1, "76.47", "SSS"), (2, "22.94", "SSS")])

    def test_unapproved_or_wrong_role(self):
        for status, key in (("review", "1052"), ("candidate", "1052"), ("approved", "1003")):
            row = dict(role_row(), id=key, equipment={"status": "approved"})
            result = score(row, status)
            self.assertIsNone(result["equipment"]["revision"])
            self.assertEqual(nte.marks(result), [])

    def test_bad_or_missing_property_does_not_shift_drive(self):
        for bad in (None, "10", "0%", "NaN"):
            row = role_row()
            props = row["suit"]["core"][0]["properties"]
            if bad is None:
                props.pop()
            else:
                props[0]["value"] = bad
            result = score(row)
            self.assertEqual(nte.picture(result)["gear"], "空幕词条潜力小计 22.94")
            self.assertEqual([(m["position"], m.get("grade")) for m in nte.marks(result)
                              if m["score"]], [(2, "SSS")])

    def test_twenty_cells_or_injected_flags_cannot_prove_coverage(self):
        row = dict(role_row(), board_complete=True, empty_cells=0, bonuses={"终结": 1})
        row["suit"]["pie"] = [{
            "id": "cell4_style1_2_orange", "name": "Ⅳ型驱动",
            "properties": [{"id": k, "value": v} for k, v in
                           (("critbase", "4%"), ("critdamagebase", "8%"),
                            ("atkup", "5%"), ("damageupgeneralbase", "4%"))],
        }] * 5
        result = score(row)
        gear = result["equipment"]
        self.assertEqual(gear["counted_cells"], 20)
        self.assertIsNone(gear["score"])
        self.assertIsNone(gear["empty_cells"])
        self.assertEqual(nte.marks(result)[-1]["grade"], "ACE")
        self.assertNotIn("/ 300", nte.picture(result)["gear"])

    def test_fixed_values_are_checked_independently_by_kind_quality_and_size(self):
        for kind, key, value in (
            ("core", "critbase", "8%"), ("core", "defadd", "999"),
            ("pie", "atkup", "5%"), ("pie", "defadd", "24.000001"),
        ):
            with self.subTest(kind=kind, key=key):
                row = role_row()
                props = row["suit"][kind][0]["properties"]
                next(p for p in props if p["id"] == key)["value"] = value
                result = score(row)
                marks = nte.marks(result)
                self.assertEqual([(m["position"], m["grade"]) for m in marks if "grade" in m],
                                 [(2 if kind == "core" else 1, "SSS")])
                bad = result["equipment"]["pieces"][0 if kind == "core" else 1]
                self.assertIsNone(bad["score"])
                self.assertFalse(any(bad.get("tones", [])))
                self.assertIn("副项规格待核", bad["pending"])

    def test_supported_cartridge_qualities(self):
        for quality, values, grade in (
            ("orange", ["10.00%", "20%", "12.50%", "80"], "SSS"),
            ("purple", ["8%", "16%", "10%", "64"], "SS"),
            ("blue", ["6%", "12%", "7.5%", "48"], "A"),
        ):
            row = role_row()
            card = row["suit"]["core"][0]
            card["id"] = "cosmos_" + quality
            for prop, value in zip(card["properties"], values, strict=True):
                prop["value"] = value
            self.assertEqual(nte.marks(score(row))[0]["grade"], grade)

    def test_missing_specs_and_disputed_defense_leave_original_positions(self):
        row = role_row()
        drives = row["suit"]["pie"]
        for quality in ("purple", "blue"):
            drives.insert(0, dict(drives[-1], id="cell3_style1_2_" + quality))
        for value in ("7%", "7.5%"):
            drives.insert(0, {
                "id": "cell4_style1_2_orange", "name": "Ⅳ型驱动",
                "properties": [{"id": k, "value": v} for k, v in
                               (("critbase", "4%"), ("critdamagebase", "8%"),
                                ("atkup", "5%"), ("defup", value))],
            })
        result = score(row)
        self.assertEqual([m["position"] for m in nte.marks(result) if "grade" in m], [1, 6])
        self.assertEqual(nte.picture(result)["gear"], "空幕词条潜力小计 99.41")
        self.assertEqual(result["equipment"]["counted_cells"], 3)


class AllRoutes(unittest.TestCase):
    def test_locked_selection(self):
        rules = rules_for("1052")
        del rules["training"]
        self.assertEqual(hashlib.sha256(json.dumps(rules, sort_keys=True).encode()).hexdigest()[:16],
                         "c376cc56549b0198")
        self.assertEqual(options_for("9999"), ())
        self.assertEqual(options_for("1046")[0]["evidence"]["display_aliases"][-1], "异能者(男)")
        self.assertEqual(options_for("1051")[0]["evidence"]["display_aliases"][-1], "异能者(女)")
        self.assertEqual(rules_for("1004")["equipment"]["weights"]["atkadd"], 0)
        for rules, high, excluded in zip(options_for("1020"), ("unbalintensitybase", "magbase"),
                                         ("magbase", "unbalintensitybase"), strict=True):
            weights = rules["equipment"]["weights"]
            self.assertEqual((weights[high], weights[excluded]), (1, 0))
        for key in ("1075", "1090"):
            self.assertNotIn("weights", options_for(key)[1]["equipment"])
        for key in ("1036", "1074"):
            self.assertEqual(rules_for(key)["equipment"]["main_fit"], {})

    def test_screened_substat_groups(self):
        from game_assistant.role_scoring.nte.candidates import GUIDES, PLANS
        from game_assistant.role_scoring.nte.equipment import SUBS

        symbols = dict(zip("小攻 攻 暴 伤 增 小防 防 小生 生 环 陷".split(), SUBS, strict=True))
        guides = {key: g for g in GUIDES for key in g["ids"]}
        self.assertEqual(set(guides), set(DEFINITIONS))
        expected = {}
        for plan, detail in PLANS.items():
            weights = dict.fromkeys(SUBS, 0)
            for rank, group in enumerate(detail["groups"]):
                for symbol in group.split("、"):
                    weights[symbols[symbol]] = (5 - rank) / 5
            expected[plan] = weights
        seen = set()
        for key in DEFINITIONS:
            guide = guides[key]
            self.assertEqual(rules_for(key), options_for(key)[0])
            for rules in options_for(key):
                self.assertEqual(rules["training"]["name"], guide["name"])
                gear = rules["equipment"]
                if not gear:
                    continue
                self.assertIn(str(guide["post"]), gear["source"])
                self.assertIn(f"第 {guide['gear_page']} 页", gear["source"])
                self.assertEqual(guide["model"], gear["preferred_model"])
                if "weights" not in gear:
                    continue
                if key == "1004":
                    self.assertEqual(gear["weights"], dict(expected["C"], atkadd=0))
                    continue
                matches = [k for k, w in expected.items() if gear["weights"] == w]
                self.assertEqual(len(matches), 1)
                self.assertIn(matches[0], guide["plans"])
                seen.update(matches)
        self.assertEqual(seen, set(PLANS) - {"Q"})

    def test_all_routes_parser_picture_and_marks(self):
        from game_assistant.role_scoring.nte.equipment import FLAT
        counts = [0, 0, 0, 0]
        for key in DEFINITIONS:
            for rules in options_for(key):
                with self.subTest(key=key, play=rules["play"]):
                    train = rules["training"]
                    gear = rules["equipment"]
                    self.assertEqual(train["status"], "review")
                    counts[0] += 1
                    row = dict(role_row(), id=key, name=train["name"])
                    if gear:
                        counts[1] += 1
                        self.assertEqual(gear["status"], "review")
                        if gear["main_fit"]:
                            counts[2] += 1
                            main = next(iter(gear["main_fit"]))
                            value = "60" if main in FLAT else "20%"
                            row["suit"]["core"][0]["mainProperties"] = [{"id": main, "value": value}]
                    role = parse_roles({"data": [row]}).entries[0]
                    obs = nte.adapt_role(role, form=key, play=rules["play"], version=rules["version"])
                    result = nte.evaluate(obs, training_template=dict(train, status="approved"),
                                          equipment_template=dict(gear, status="approved") if gear else None)
                    card = nte.picture(result)
                    self.assertEqual(card["play"], rules["play"])
                    self.assertIsNone(card["score"])
                    self.assertEqual(card["summary"], "角色和弧盘 37.47 / 40")
                    self.assertEqual(card["required"], ["弧盘 70 级，目标 80 级"])
                    self.assertNotRegex(str(card), "核对|待核|待确认|战技|被动|突破|模板")
                    self.assertIsNone(result["equipment"]["grade"])
                    marks = nte.marks(result)
                    if gear and gear["main_fit"]:
                        self.assertEqual(marks[0]["main"], "ok")
                    if gear and "weights" in gear:
                        counts[3] += 1
                        self.assertEqual([m["position"] for m in marks], [1, 2])
                        self.assertTrue(all(len(m["tones"]) == 4 and m["grade"] for m in marks))
                        self.assertIn("小计", card["gear"])
                    else:
                        self.assertTrue(all(m["score"] is None for m in marks))
                        self.assertFalse(card["gear"])
        self.assertEqual(counts, [37, 34, 31, 32])

    def test_isolated_level_curves(self):
        for key in DEFINITIONS:
            rules = rules_for(key)
            for role, weapon, summary in ((1, None, "角色 0.00 / 20"),
                                          (None, 80, "弧盘 20.00 / 20"),
                                          (81, 0, "")):
                obs = nte.adapt_role({"id": key, "level": role, "weapon": {"level": weapon}},
                                     form=key, version=rules["version"], play=rules["play"])
                obs["skills"] = {k: {"base": 10} for k in ("普攻", "变轨", "终结", "援护")}
                t = dict(rules["training"], status="approved")
                result = nte.evaluate(obs, training_template=t)
                self.assertEqual(nte.picture(result)["summary"], summary)
                self.assertIsNone(result["training"]["upgrades"])
                self.assertIsNone(result["training"]["score"])
                self.assertEqual(nte.marks(result), [])
