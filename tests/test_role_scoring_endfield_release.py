"""Offline parser-to-engine checks, with local approval only in these tests."""

import unittest

from game_assistant.adapters.endfield.skland_parse import parse_operator
from game_assistant.role_scoring.endfield import adapt_operator, evaluate, picture, present
from game_assistant.role_scoring.endfield.release import DEFINITIONS, legacy_rules_for, options_for, rules_for

PERLICA = "chr_0004_pelica"
INSTANCE = "synthetic-instance"
SCOPE = ("account", "server", "role", INSTANCE, PERLICA)
SKILLS = ("chr_0004_pelica_attack", "chr_0004_pelica_normal_skill",
          "chr_0004_pelica_combo_skill", "chr_0004_pelica_ultimate_skill")


def payload():
    return {
        "id": INSTANCE, "level": "80", "evolvePhase": 3,
        "charData": {"id": PERLICA, "name": "佩丽卡",
                     "skills": [{"id": key} for key in reversed(SKILLS)]},
        "userSkills": {key: {"level": n} for key, n in zip(SKILLS, (1, 8, 6, 6))},
        "weapon": {"weaponData": {"name": "武器"}, "level": 60, "breakthroughLevel": 3,
                   "gem": {"terms": [{"name": "意志", "cost": "3"}]}},
        "bodyEquip": {"equipId": "eq1", "equipData": {"name": "护甲"}},
    }


def report(raw, *, expected=SCOPE, approved=True):
    rules = rules_for(PERLICA)
    rules["training"]["status"] = "approved" if approved else "review"
    data = parse_operator(raw)
    scope = (*SCOPE[:3], data["id"], data["char_id"])
    obs = adapt_operator(data, scope=scope, expected=expected, snapshot_id="sample",
                         observed_at="2026-12-27T10:00:00+08:00", version=rules["version"],
                         form=rules["form"], route=rules["play"])
    return evaluate(obs, training_template=rules["training"], equipment_template=rules["equipment"])


class Release(unittest.TestCase):
    def test_catalog_is_independent(self):
        self.assertEqual(len(set(DEFINITIONS)), 37)
        self.assertIn(PERLICA, DEFINITIONS)
        for key in (INSTANCE, "佩丽卡", "char_123_perlica", PERLICA + " ", None):
            self.assertIsNone(rules_for(key))
        r = rules_for(PERLICA)
        self.assertIn(r["training"]["status"], ("review", "approved"))
        r["training"]["targets"].clear()
        r["evidence"]["test"] = True
        other = rules_for(PERLICA)
        self.assertEqual(other["training"]["targets"], [80, 90, 1, 9, 6, 6])
        self.assertNotIn("test", other["evidence"])
        self.assertIsNone(report(payload(), approved=False)["training_revision"])

    def test_parser_preserves_only_known_levels(self):
        result = report(payload())
        self.assertIsNone(result["equipment_revision"])
        t = result["training"]
        self.assertEqual([p["current"] for p in t["parts"]], [80, 60, 1, 8, 6, 6])
        self.assertEqual(round(t["score"], 2), 60.28)
        for key in ("phase", "weapon_stage", "skill_cap", "projected"):
            self.assertIsNone(t[key])
        self.assertTrue(all(row["deferred"] and row["next_target"] is None for row in t["required"]))
        self.assertIn("必需天赋与依赖未审", t["pending"])

    def test_unconfirmed_mastery_and_duplicate_or_foreign_skills(self):
        raw = payload()
        raw["userSkills"][SKILLS[1]] = {"level": 9, "mastery": 3}
        raw["userSkills"][SKILLS[3]]["level"] = 12
        raw["charData"]["skills"].append({"id": SKILLS[2]})
        raw["charData"]["skills"][-2]["id"] = "foreign_attack"
        raw["level"] = 999
        t = report(raw)["training"]
        self.assertEqual([p["current"] for p in t["parts"]], [None, 60, None, None, None, None])
        self.assertIsNone(t["score"])
        self.assertEqual(t["status"], "partial")

    def test_no_identity_fallback(self):
        raw = payload()
        for i in range(5):
            expected = list(SCOPE)
            expected[i] = "other"
            self.assertIsNone(report(raw, expected=tuple(expected))["training_revision"])
        raw["charData"]["name"] = "小刻"
        self.assertIsNone(report(raw)["training_revision"])
        raw = payload()
        del raw["charData"]["id"]
        self.assertIsNone(report(raw, expected=(*SCOPE[:4], INSTANCE))["training_revision"])
        raw = payload()
        del raw["id"]
        self.assertIsNone(report(raw, expected=(*SCOPE[:3], PERLICA, PERLICA))["training_revision"])

    def test_all_training_profiles(self):
        from game_assistant.role_scoring.endfield.candidates import ROUTES

        self.assertEqual(options_for("chr_9000_endmin"), ())
        self.assertEqual({rules_for(k)["training"]["name"] for k in DEFINITIONS}, set(ROUTES))
        for key in DEFINITIONS:
            with self.subTest(definition=key):
                rule, = options_for(key)
                self.assertEqual(rule, rules_for(key))
                t = rule["training"]
                self.assertEqual(t["status"], "review")
                self.assertIsNone(rule["equipment"])
                expected = ROUTES[t["name"]]
                self.assertEqual(t["weights"], expected["weights"])
                self.assertEqual(t["targets"], [expected["level"], 90, *expected["skills"]])
                self.assertEqual(t.get("priority", []), expected["priority"])
                for ids in (t["skill_ids"], t.get("alternate_ids", [])):
                    if not ids:
                        continue
                    self.assertEqual(len(set(ids)), 4)
                    raw = payload()
                    raw["charData"].update(id=key, name=t["name"],
                                           skills=[{"id": i} for i in reversed(ids)])
                    raw["userSkills"] = {k: {"level": i} for i, k in enumerate(ids, 1)}
                    scope = (*SCOPE[:4], key)

                    def check():
                        obs = adapt_operator(parse_operator(raw), scope=scope, expected=scope,
                                             snapshot_id="sample", observed_at="2026-12-27T10:00:00+08:00",
                                             version=rule["version"], form=rule["form"], route=rule["play"])
                        result = evaluate(obs, training_template=dict(t, status="approved"))
                        self.assertIn(t["name"], present(result)["title"])
                        self.assertEqual(picture(result)["play"], rule["play"])
                        return result["training"]

                    complete = check()
                    self.assertEqual([x["current"] for x in complete["parts"]], [80, 60, 1, 2, 3, 4])
                    self.assertIsNotNone(complete["score"])
                    duplicate = t.get("alternate_ids", ids)[0]
                    raw["charData"]["skills"].append({"id": duplicate})
                    raw["userSkills"][ids[1]]["level"] = 9
                    partial = check()
                    self.assertEqual([x["current"] for x in partial["parts"]], [80, 60, None, None, 3, 4])
                    self.assertIsNone(partial["score"])

    def test_perlica_legacy_is_separate_from_default_play(self):
        from hashlib import sha256
        import json

        original = legacy_rules_for(PERLICA)
        current, = options_for(PERLICA)
        self.assertEqual(current, rules_for(PERLICA))
        self.assertEqual(original["play"], current["play"])
        self.assertEqual(original["training"]["skill_ids"], list(SKILLS))
        self.assertNotIn("alternate_ids", original["training"])
        self.assertEqual(current["training"]["alternate_ids"], list(SKILLS))
        self.assertTrue(all(legacy_rules_for(k) is None for k in DEFINITIONS if k != PERLICA))
        encoded = json.dumps({k: v for k, v in original.items() if k != "equipment"}, sort_keys=True)
        self.assertEqual(sha256(encoded.encode()).hexdigest()[:16], "b26d1f1a06399b3f")

        groups = ("chr_0004_pelica_NormalAttack", "chr_0004_pelica_NormalSkill",
                  "chr_0004_pelica_ComboSkill", "chr_0004_pelica_UltimateSkill")
        raw = payload()
        raw["charData"]["skills"] = [{"id": key} for key in reversed(groups)]
        raw["userSkills"] = {key: {"level": n} for key, n in zip(groups, (1, 8, 6, 6))}
        self.assertEqual(round(report(raw)["training"]["score"], 2), 60.28)
        raw["charData"]["skills"].append({"id": SKILLS[1]})
        raw["userSkills"][SKILLS[1]] = {"level": 3}
        partial = report(raw)["training"]
        self.assertIsNone(partial["score"])
        self.assertEqual([p["current"] for p in partial["parts"]], [80, 60, 1, None, 6, 6])
