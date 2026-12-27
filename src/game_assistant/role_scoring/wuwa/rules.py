"""Public draft records and validation shared by both independent scores."""
from copy import deepcopy
from fractions import Fraction
from math import floor

GAME = "wuthering_waves"
SKILLS = ("常态攻击", "共鸣技能", "共鸣回路", "共鸣解放", "变奏技能")
SLOTS = ("角色", "武器", *SKILLS)
STATS = ("暴击", "暴伤", "攻击", "固定攻击", "生命", "固定生命", "防御", "固定防御",
         "效率", "普攻", "重击", "技能", "解放")
TRAIN = "wuwa-linear-v1"
ECHO = "wuwa-substat-v1"
TIERS = "gold-96-v1"


def rounded(value):
    """Nonnegative exact rational -> half-up hundredths."""
    return floor(Fraction(value) * 100 + Fraction(1, 2)) / 100


def obj(x):
    return x if isinstance(x, dict) else {}


def rows(x):
    return x if isinstance(x, list) else []


def integer(x, high, low=1):
    return type(x) is int and low <= x <= high


def candidates():
    """Fresh review records. No defaults, approved status or game version."""
    from . import _train_data, _echo_data
    from ._priority import GUIDES, ORDER
    from .energy import add_energy

    training, equipment = [], []
    for table, output, formula in ((_train_data, training, TRAIN), (_echo_data, equipment, ECHO)):
        for row in table.ROWS:
            t = dict(zip(table.FIELDS, deepcopy(row), strict=True))
            t.update(game=GAME, status="candidate", formula=formula, version="draft-20261226")
            if formula == TRAIN:
                t["targets"] = [v or None for v in t["targets"]]
                t["nodes"] = None
                t["guide_post"], t["guide_text"] = GUIDES[t["form"]]
                t["priority"] = deepcopy(ORDER.get(t["form"], []))
                if t["mode"] == "白发追击":
                    t["priority"] = []
                if t["form"] == "1311" and t["mode"] == "同奏":
                    t["priority"] = [["共鸣回路"], ["共鸣解放"], ["变奏技能"]]
            else:
                t["weights"] = dict(zip(STATS, t["weights"], strict=True))
                t["tiers"] = TIERS
                t["fit_version"] = "draft-20261226"
                _conditions(t)
                add_energy(t)
            output.append(t)
    return training, equipment


def _conditions(t):
    form, mode = t["form"], t["mode"]
    t["checkpoint"] = {
        ("1203", "速切输出"): "核对热力羊咩命中、欢迎式和二链触发",
        ("1303", "个人补伤"): "核对变奏与解放前万壑雷命中",
        ("1405", "大世界输出"): "核对上轮长按阶段和已存能量",
        ("1603", "白发追击"): "核对白发普攻第四段结束时的存能及命中",
    }.get((form, mode))
    if form in ("1109", "1608"):
        t["no_energy"] = True
    if form in ("1309", "1310") and mode == "导电站场":
        t["energy"] = {"overload7": dict(minimum=125, label="长按超负荷、地面七段后解放配置")}
    if form == "1205":
        t["energy"] = {"fusion": dict(minimum=108, label="纯热熔配置", approx=True),
                       "brant_shorekeeper": dict(minimum=120, label="布兰特与守岸人配置", approx=True)}
        t["crit"] = dict(scope="长离", bonus=dict(chain=2, points=25, label="离火后 8 秒内"))
    if form == "1306":
        t["crit"] = dict(scope="奥古斯塔", conversion={"2": 50, "6": 75})
    notes = [t[k] for k in ("main_note", "set_note", "lead_note")
             if any(word in t[k] for word in ("队", "链", "用", "达标", "优先", "另", "隐世可"))]
    if notes:
        t["conditional"] = " · ".join(notes)


def compatible(obs, template, formula):
    t = obj(template)
    if not obs or obs.get("game") != GAME or t.get("game") != GAME:
        return False
    if t.get("status") != "approved" or t.get("formula") != formula:
        return False
    if not all(isinstance(t.get(k), str) and t[k].strip()
               for k in ("name", "form", "mode", "game_version", "version", "sources")):
        return False
    if any(t[k] != obs.get(k) for k in ("form", "game_version")):
        return False
    if formula == TRAIN and t["form"] == "1109" and t["mode"] == "霜渐或声骸副输出":
        return obs.get("mode") in ("霜渐副输出", "声骸副输出")
    return obs.get("mode") == t["mode"]


def provenance(t):
    return {k: t.get(k) for k in ("formula", "version", "sources", "basis", "tiers", "fit_version", "guide_post")}
