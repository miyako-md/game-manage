"""Bound immediate actions by this observation. Final targets stay unchanged."""

from .observation import integer, obj

CAPS = (20, 40, 60, 80, 90)
NUM = "零一二三四"


def operator_steps(level, phase, data):
    """Only plan through the next promotion, never assume future nodes are open."""
    limit = integer(data.get("exploration_limit"), 1, 90) or 90
    if phase is None or level is None:
        unknown = ["确认干员等级与精英阶段"]
        if limit < 90:
            unknown.append(f"确认探索上限{limit}级")
        return None, unknown
    ceiling = min(limit, CAPS[phase])
    steps = []
    if level < ceiling:
        steps.append(f"干员先升至{ceiling}")
    if limit <= CAPS[phase] and limit < 90:
        steps.append(f"确认探索上限{limit}级，解除限制后再核对")
    elif phase < 4:
        if phase:
            node = obj(data.get("adaptation")).get(str(phase))
            if node is not True:
                steps.append(("开启" if node is False else "确认") + "装备适配·" + NUM[phase])
        steps.append("完成精" + NUM[phase + 1])
    return ceiling, steps


def plan_level(row, index, phase, stage, ceiling, steps, cap):
    """next_target is reachable now, or None if a prerequisite must be resolved."""
    start, end = row["current"], row["target"]
    row.update(next_target=None, steps=[], deferred=False)
    if index == 0:
        if ceiling is not None and start < ceiling:
            row["next_target"] = min(ceiling, end)
        if ceiling is None or end > ceiling:
            row.update(steps=steps, deferred=steps != ["完成精四"])
    elif index == 1:
        if stage is None:
            row.update(steps=[f"确认武器{start}级上限与突破"], deferred=True)
        else:
            maximum = CAPS[stage]
            if start < maximum:
                row["next_target"] = min(maximum, end)
            if end > maximum:
                action = (f"武器先升至{maximum}再突破" if start < maximum
                          else f"武器{maximum}级突破")
                if end > CAPS[stage + 1]:
                    row.update(steps=[action, f"升至{CAPS[stage + 1]}级上限，后续逐阶核对"],
                               deferred=True)
                else:
                    row.update(steps=[action])
    else:
        if cap is None:
            row.update(steps=["确认技能当前上限"], deferred=True)
            if end > 9 and phase != 4:
                row["steps"] += steps
        else:
            if start < cap:
                row["next_target"] = min(end, cap, 9 if start < 9 else cap)
            if end > cap:
                row["steps"] = steps or ["确认技能当前上限"]
                # At 80 with adaptation confirmed the only remaining gate is E4.
                row["deferred"] = steps != ["完成精四"] or start < cap
    row["prerequisite"] = next(iter(row["steps"]), "")
    return row


def plan_optional(row, index, phase, stage, ceiling, steps, cap, current):
    start = row["current"]
    if start == current:
        return plan_level(row, index, phase, stage, ceiling, steps, cap)

    # The optional segment starts after the required work. Only carry over
    # gates that are still ahead of the required target in the observed stage.
    maximum = (ceiling, CAPS[stage] if stage is not None else None, cap)[min(index, 2)]
    if maximum is not None and start <= maximum:
        plan_level(row, index, phase, stage, ceiling, steps, cap)
        if row["deferred"]:
            row["after_required"] = True
        return row
    row.update(next_target=None, steps=[], deferred=True, after_required=True,
               prerequisite="")
    return row
