"""Synthetic active skills. Source IDs and limits are documented in role-scoring-nte-fields.md."""
import json
import unittest
from pathlib import Path

from game_assistant.adapters.neverness.parse import parse_roles
from game_assistant.role_scoring import nte
from game_assistant.role_scoring.nte.candidates import GUIDES
from game_assistant.role_scoring.nte.release import DEFINITIONS, options_for, rules_for


def evaluate(rules, skills, approved=True, level=80):
    row = dict(id=rules["form"], skills=skills, citySkills=skills, awakenLev=6)
    if level is not None:
        row["alev"] = level
    role = parse_roles({"data": [row]}).entries[0]
    obs = nte.adapt_role(role, form=rules["form"], play=rules["play"], version=rules["version"])
    template = dict(rules["training"], status="approved" if approved else "review")
    return nte.evaluate(obs, training_template=template)


class DisplaySkills(unittest.TestCase):
    def test_all_static_slot_ids_and_guide_orders(self):
        source = Path(__file__).parents[1] / "frontend/src/nte-icon-catalog.js"
        icons = json.loads(source.read_text("utf8").split("export default ", 1)[1].strip().rstrip(";"))["skills"]
        extra = {"1057": "akane", "1074": "exe", "1078": "nitsa", "1090": "elyms"}
        guides = {key: g for g in GUIDES for key in g["ids"]}
        active = set()
        skipped = set()
        for key in DEFINITIONS:
            for rules in options_for(key):
                if rules["equipment"]:
                    self.assertNotIn("skill_guide", rules["equipment"])
                g = rules["training"].get("skill_guide")
                if not g:
                    skipped.add((key, rules["play"]))
                    continue
                expected = guides[key]
                self.assertIn(f"第 {expected['page']} 页", rules["training"]["source"])
                names = ("普通攻击", "变轨技能", "极轨终结", "援护技")
                if key in extra:
                    ids = [f"ga_{extra[key]}_{s}" for s in ("melee", "skill", "ultraskill", "qte")]
                else:
                    ids = [Path(icons[key][n]["icon"]).stem for n in names]
                self.assertEqual(list(g["ids"]), ids)
                self.assertEqual([name for slot, name in g["ids"].values()], expected["skills_and_passives"][:4])
                active.update(ids)
                labels = dict(zip(("普攻", "变轨", "终结", "援护"), "普变极援", strict=True))
                order = "＞".join("＝".join(labels[s] for s in group) for group in g["priority"])
                self.assertEqual(order, expected["order"])
                rows = [dict(id=k, name=n, type="Proactive", level=i)
                        for i, (k, (slot, n)) in enumerate(g["ids"].items(), 8)]
                result = evaluate(rules, rows[::-1])
                text, = nte.skill_notes(result)
                self.assertEqual("按攻略排序" in text, "＞" in order)
                self.assertEqual(text.count("＞"), order.count("＞"))
                for idx, slot in enumerate(labels, 8):
                    self.assertIn(f"{slot} {idx} 级", text)
                self.assertNotRegex(text, "已达|升到|先练|基础|核对|待核|模板")
                self.assertIsNone(result["training"]["score"])
                self.assertIsNone(result["training"]["upgrades"])
                self.assertEqual(result["training"]["known"], 20)
                self.assertEqual(nte.picture(result)["required"], [])
                self.assertNotIn("战技", nte.picture(result)["summary"])
        self.assertEqual(len(active), 112)
        self.assertEqual(skipped, {("1003", "纯辅助"), ("1042", "纯辅助"), ("1075", "兼顾输出")})

    def test_conflicts_and_missing_ids(self):
        rules = rules_for("1052")
        entry = dict(id="ga_jin_ultraskill", name="浮世来潮", type="Proactive", level=11)
        for invalid in ([entry, entry], [entry, dict(entry, level=10)], [dict(entry, id="ga_sagiri_ultraskill")],
                        [dict(entry, type="Passive")], [dict(entry, type="City")], [dict(entry, name="今景复映")],
                        [dict(name="浮世来潮", level=8)], [dict(entry, level=12)], [dict(entry, level=0)]):
            card = nte.skill_notes(evaluate(rules, invalid))
            self.assertEqual(card, [])
            partial = nte.skill_notes(evaluate(rules, [*invalid, dict(id="ga_jin_skill", level=8)]))
            self.assertIn("面板等级　变轨 8 级", partial)
            self.assertNotIn("终结", str(partial))
        self.assertEqual(nte.skill_notes(evaluate(rules, [entry], level=None)), ["面板等级　终结 11 级"])
        self.assertEqual(nte.skill_notes(evaluate(rules, [entry], approved=False)), [])

    def test_form_and_play_isolation(self):
        row = [dict(id="ga_female046_melee", level=10)]
        self.assertEqual(nte.skill_notes(evaluate(rules_for("1051"), row)), [])
        self.assertIn("面板等级　普攻 10 级", nte.skill_notes(evaluate(rules_for("1046"), row)))
        pure = options_for("1003")[1]
        self.assertEqual(nte.skill_notes(evaluate(pure, [dict(id="ga_sagiri_melee", level=7)])), [])
        self.assertEqual(rules_for("1039")["evidence"]["display_aliases"], ["法蒂娅"])
