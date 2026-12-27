"""Standalone Wuthering Waves scoring. No registration, settings or network access."""
from copy import deepcopy

from .adapter import adapt_detail
from .brush import main_only_hints, marks
from .echo import denominator, piece, quality_grade
from .fit import fit_hints, panel_hints
from .picture import picture, skill_notes
from .presentation import present
from .rules import ECHO, GAME, TRAIN, candidates, compatible, integer, obj, provenance, rows
from .training import training

__all__ = ["adapt_detail", "candidates", "evaluate", "marks", "picture", "present", "skill_notes"]


def _equipment(obs, t):
    pending, hints = [], []
    out = dict(status="unavailable", score=None, items=[], pending=pending, hints=hints,
               scored_count=0, known_score=None)
    d = None
    if t:
        out["rules"] = provenance(t)
        d = denominator(t)
        if not d:
            pending.append("声骸档位、权重或分母待核")
        if t.get("fit_version"):
            hints.extend(panel_hints(obs, t))
    else:
        pending.append("声骸模板未审核或不匹配")
    echoes = rows(obs.get("echoes"))
    if not echoes:
        pending.append("未提供声骸列表")
        return out
    items = [piece(x, n, obs, t, d) for n, x in enumerate(echoes, 1)]
    out["items"] = items
    scores = [i["score"] for i in items if i["score"] is not None]
    out["scored_count"] = len(scores)
    if scores:
        out.update(status="partial", known_score=sum(round(s * 100) for s in scores) / 100)
    instances = [i["instance"] for i in items if i["instance"]]
    if len(instances) != len(set(instances)):
        pending.append("声骸实例重复，整套归属待核")
    elif len(items) != 5 or obs.get("positions") is not True or any(
            not integer(obj(x).get("position", n), 5) or obj(x).get("position", n) != n
            for n, x in enumerate(echoes, 1)):
        pending.append("五个原始位置待核")
    elif any(i["reason"] == "空槽与实装冲突" for i in items):
        pending.append("空槽与实装冲突")
    else:
        out["positions_verified"] = True
        if d:
            out["weights"] = dict(t["weights"])
            if t.get("fit_version") or t.get("main_version"):
                out["layout"] = t.get("cost")
                out["main_options"] = deepcopy(t.get("mains"))
                # These alternatives depend on energy or active sonata evidence.
                # Exclude the affected cost group from unconditional picture advice.
                out["conditional_cost"] = {
                    ("1209", "速切补伤"): 3,
                    ("1303", "今汐队挂协同"): 4,
                }.get((t["form"], t["mode"]))
        if len(scores) == 5:
            out.update(status="complete", score=out["known_score"], grade=quality_grade(out["known_score"], 250))
            out["energy_substats"] = sum(round(c["value"] * 10) for i in items
                                         for c in i["contributions"] if c["stat"] == "效率") / 10
        if d and t.get("main_version") and not t.get("fit_version"):
            hints.extend(main_only_hints(out, echoes))
        elif t:
            hints.extend(fit_hints(obs, t, items))
    return out


def evaluate(observation, *, training_template=None, equipment_template=None):
    obs = obj(observation)
    if not obs.get("observed_at") or obs.get("game") != GAME:
        obs = {}
    tr = training_template if compatible(obs, training_template, TRAIN) else None
    eq = equipment_template if compatible(obs, equipment_template, ECHO) else None
    label = tr or eq or {}
    progress, equipment = training(obs, tr), _equipment(obs, eq)
    for section, supplied, accepted in ((progress, training_template, tr), (equipment, equipment_template, eq)):
        section["template_status"] = ("approved" if accepted else "missing" if supplied is None else
                                      "candidate" if obj(supplied).get("status") == "candidate" else "incompatible")
    return dict(game=GAME, schema="wuwa-progress-v1", name=label.get("name"),
                form=obs.get("form"), mode=obs.get("mode") if label else None,
                observed_at=obs.get("observed_at"), game_version=obs.get("game_version"),
                chain=obs.get("chain"), training=progress, equipment=equipment)
