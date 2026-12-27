"""Cross-check review data against the checked-in, public guide snapshots."""

import json
import re
import unittest
from collections import Counter
from itertools import combinations
from pathlib import Path

from game_assistant.role_scoring.nte.candidates import GUIDES, PLANS, STATUS
from game_assistant.role_scoring.nte.equipment import SUBS, _denominator
from game_assistant.role_scoring.nte.training import _allocation

ROOT = Path(__file__).parents[1]
SOURCE = ROOT / "src/game_assistant"
SHORT = dict(zip("普通攻击 变轨技能 极轨终结 援护技".split(), "普变极援"))


def read(file):
    return json.loads((SOURCE / file).read_text("utf8"))


class Candidates(unittest.TestCase):
    def test_all_356400_level_pairs(self):
        count = 0
        for guide in GUIDES:
            for weight, limit in zip([20, 20, *guide["points"]], [80, 80, 10, 10, 10, 10]):
                for level in range(1, limit + 1):
                    for target in range(1, limit + 1):
                        parts = _allocation(weight, limit, level, target)
                        self.assertAlmostEqual(sum(parts), weight)
                        self.assertGreaterEqual(min(parts), 0)
                        self.assertEqual(parts[1] > 0, target > level)
                        count += 1
        self.assertEqual(count, 356400)

    def test_guide_evidence(self):
        self.assertEqual(STATUS, "candidate")
        ids = read("guide-fit.json")["nte"]["ids"]
        self.assertEqual(len(ids), 28)
        self.assertEqual(ids, {key: g["name"] for g in GUIDES for key in g["ids"]})
        batch = read("guide_batch.json")["nte"]
        single = [g for g in read("guide_image_reviews.json") if g["game"] == "nte" and g["post"] == "561880"]
        public = {g["name"]: g for g in batch + single}
        qq = {g["name"]: g for g in read("qq/role_guides.json")["guides"]["nte"]}
        self.assertEqual((len(GUIDES), len(public), len(qq)), (27, 27, 27))
        for g in GUIDES:
            name = g["name"]
            with self.subTest(name=name):
                blocks = public[name]["blocks"]
                self.assertEqual(qq[name]["source_id"], g["post"])
                self.assertEqual(len(qq[name]["sections"]), 5)
                for part in qq[name]["sections"]:
                    block = blocks[part["key"]]
                    self.assertEqual(part["text"], block["summary"])
                    self.assertEqual(part["pages"], [block["page"]])
                    self.assertEqual(int(block.get("post", public[name].get("post"))), g["post"])
                self.assertEqual(g["page"], blocks["skills"]["page"])
                self.assertEqual(g["gear_page"], blocks["stats"]["page"])
                order = re.sub("（[AEQ]）|。", "", blocks["skills"]["summary"])
                for full, short in SHORT.items():
                    order = order.replace(full, short)
                self.assertEqual(g["order"], order)
                weights = dict(zip("普变极援", g["points"], strict=True))
                self.assertEqual(sum(weights.values()), 60)
                self.assertGreater(min(weights.values()), 0)
                prev = 61
                for group in order.split("＞"):
                    values = {weights[k] for k in group.split("＝")}
                    self.assertEqual(len(values), 1)
                    self.assertLess(min(values), prev)
                    prev = min(values)
                self.assertEqual(g["model"], 2 if name in ("娜娜莉", "九原", "法帝娅", "妮夏") else 3)
                self.assertEqual(g["resonance"], {"小吱": "", "灵可": "变极援", "埃德嘉": "变极援"}.get(name, "普变极"))
                self.assertEqual(len(g["skills_and_passives"]), 6)
                self.assertTrue(all(g["skills_and_passives"]))
        kinds = Counter("none" if g["historical_only"] == "—" else
                        "some" if "?" in g["historical_only"] else "all" for g in GUIDES)
        self.assertEqual(kinds, dict(none=15, some=2, all=10))

    def test_all_5610_weight_combinations(self):
        self.assertEqual(set(PLANS), set("ABCDEFGHIJKLMNOPQ"))
        self.assertEqual(set(PLANS), set(re.findall("[A-Q]", "".join(g["plans"] for g in GUIDES))))
        symbols = dict(zip("小攻 攻 暴 伤 增 小防 防 小生 生 环 陷".split(), SUBS, strict=True))
        for key, plan in PLANS.items():
            with self.subTest(plan=key):
                weights = dict.fromkeys(SUBS, 0)
                for rank, group in enumerate(plan["groups"]):
                    for symbol in group.split("、"):
                        self.assertEqual(weights[symbols[symbol]], 0)
                        weights[symbols[symbol]] = (5 - rank) / 5
                t = dict(weights=weights, combinations=dict(core="all"))
                total = [sum(weights[k] for k in combo) for combo in combinations(SUBS, 4)]
                self.assertEqual(len(total), 330)
                self.assertAlmostEqual(max(total), plan["maximum"])
                self.assertAlmostEqual(_denominator(t, "core", None, []), max(total))
