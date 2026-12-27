"""Investment and recommendation have independent evidence gates."""

from .adapter import SKILLS, SLOTS, approved, integer, mapping, rows


def _allocation(weight, maximum, level, goal):
    """Return earned, required and optional points without rounding."""
    span = maximum - 1
    earned = weight * (level - 1) / span
    if goal is None:
        return earned, None, None
    return (earned, weight * max(0, goal - level) / span,
            weight * (maximum - max(level, goal)) / span)


def _valid(t, obs):
    if not approved(t, obs):
        return False
    weights = mapping(t.get("weights"))
    priority = rows(t.get("priority"))
    return (set(weights) == set(SKILLS)
            and all(integer(w, 1, 60) for w in weights.values()) and sum(weights.values()) == 60
            and all(rows(group) for group in priority)
            and sorted(str(k) for group in priority for k in group) == sorted(SKILLS))


def _limits(caps, name):
    limits = rows(caps.get(name))
    maximum = 10 if name == "skills" else 80
    if (len(limits) == 7 and all(integer(n, 1, maximum) for n in limits)
            and limits == sorted(limits) and limits[-1] == maximum):
        return limits
    return None


def _stage_hint(key, current, target, obs, t, levels, shared=False):
    """A skill cap and the character's eligibility for the next stage are separate."""
    owner = "weapon" if key == "弧盘" else "role"
    label = "弧盘" if owner == "weapon" else "角色"
    stage = integer(obs.get(owner + "_stage"), 0, 6)
    if stage is None:
        return f"先核对{label}突破阶段"
    caps = mapping(t.get("caps"))
    owner_caps = _limits(caps, owner)
    skill_caps = _limits(caps, "skills") if owner == "role" else None
    level = levels[label]
    if not owner_caps or level is None:
        return f"先核对{label}等级和阶段上限"
    ceiling = owner_caps[stage]
    if (level > ceiling or (stage and level < owner_caps[stage - 1])
            or (skill_caps and any((levels[k] or 0) > skill_caps[stage] for k in SKILLS))):
        return f"{label}突破与等级冲突，先核对资料"
    skill = key in SKILLS
    limits = skill_caps if skill else owner_caps
    if not limits:
        return "先核对战技阶段上限"
    limit = limits[stage]
    if target <= limit:
        return ""

    # A repeated cap never authorizes skipping an intervening stage.
    next_stage = stage + 1
    prefix = f"先练到{limit}，" if current < limit else ""
    if limits[next_stage] == limit:
        if skill and shared:
            return f"{prefix}第{next_stage}阶仍限{limit}级"
        gate = f"{label}到{ceiling}级后" if level < ceiling and skill else ""
        return f"{prefix}{gate}需逐阶突破，第{next_stage}阶上限仍为{limit}"

    end = min(target, limits[next_stage])
    if not skill and current < limit:
        return f"{prefix}再将{label}突破到第{next_stage}阶"
    if skill and shared:
        hint = f"角色第{next_stage}阶可练到{end}"
    elif skill and level < ceiling:
        hint = f"角色到{ceiling}级并突破至第{next_stage}阶后可练到{end}"
    elif prefix:
        hint = f"再将角色突破到第{next_stage}阶"
    elif key == "角色":
        hint = f"突破至第{next_stage}阶后可练到{end}"
    else:
        hint = f"{label}先突破到第{next_stage}阶，再练到{end}"
    if end < target and not prefix:
        final = next(i for i, cap in enumerate(limits) if cap >= target)
        hint += f"，升到{target}需第{final}阶"
    return prefix + hint


def _display_skills(obs, guide):
    """Read the supplied levels verbatim. No slot inference from order or names."""
    items = rows(obs.get("skill_rows"))
    levels = {}
    for ident, (slot, name) in mapping(guide.get("ids")).items():
        matches = [row for row in items if row.get("id") == ident]
        if len(matches) != 1 or slot not in SKILLS:
            continue
        item = matches[0]
        if item.get("name") not in (None, "", name) or item.get("type") not in (None, "", "Proactive"):
            continue
        if level := integer(item.get("level"), 1, 11):
            levels[slot] = level
    return [[(slot, levels[slot]) for slot in tier if slot in levels]
            for tier in rows(guide.get("priority")) if any(slot in levels for slot in tier)]


def training(obs, template):
    skills = mapping(obs.get("skills"))
    levels = {"角色": integer(obs.get("role_level"), 1, 80),
              "弧盘": integer(obs.get("weapon_level"), 1, 80)}
    locked = set(k for k in SKILLS if k in rows(obs.get("locked")))
    if obs.get("weapon_empty") is True and obs.get("weapon_level") is None:
        locked.add("弧盘")
    for key in SKILLS:
        skill = mapping(skills.get(key))
        levels[key] = integer(skill.get("base"), 1, 10)
        if skill.get("conflict") or (key in locked and any(
                skill.get(k) is not None for k in ("read", "base", "display"))):
            locked.discard(key)
            levels[key] = None
    count = sum(levels[k] - 1 for k in SKILLS) if all(levels[k] for k in SKILLS) else None
    out = dict(status="unavailable", score=None, remaining=None, recommendation="pending",
               required=[], optional=[], pending=[], directions=[], known=None,
               required_points=None, projected_score=None, optional_points=None, levels=levels, upgrades=count,
               segments=[], priority=[])
    # This revision authorizes only the two known level curves. Even an
    # observation with extra skill or stage assertions cannot extend its scope.
    if approved(template, obs) and template.get("level_targets") == {"角色": 80, "弧盘": 80}:
        out.update(revision=template["revision"], source=template["source"], upgrades=None,
                   skill_display=_display_skills(obs, mapping(template.get("skill_guide"))),
                   levels_only=True, levels={k: levels[k] for k in ("角色", "弧盘")})
        for key, level in out["levels"].items():
            if level is None:
                continue
            points = 20 * (level - 1) / 79
            out["segments"].append(dict(slot=key, points=points, weight=20, base=level,
                                        display=None, target=80, rank=None, locked=False))
            if level < 80:
                out["required"].append(dict(slot=key, start=level, end=80, gain=20 - points,
                                            rank=None, hint=""))
        if out["segments"]:
            out.update(status="partial", known=sum(s["points"] for s in out["segments"]))
        return out
    pending = out["pending"]
    if not _valid(template, obs):
        pending.append("培养模板待核对")
        return out
    t = template
    out.update(revision=t["revision"], source=t["source"], priority=t["priority"])
    target_template = t.get("goals")
    goals = target_template if approved(target_template, obs) else {}
    if goals:
        out.update(goal_revision=goals["revision"], goal_source=goals["source"])
    targets = mapping(goals.get("targets"))
    ranks = {key: i for i, group in enumerate(t["priority"]) for key in group}
    weights = {"角色": 20, "弧盘": 20, **t["weights"]}

    # Keep the first full prerequisite in each independent action list.
    def stage_hint(bucket, key, current, target):
        shared = any(a["slot"] in SKILLS and a["hint"] and a["hint"] != "达到目标后"
                     and a.get("start") is not None for a in out[bucket])
        return _stage_hint(key, current, target, obs, t, levels, shared)

    required_points = optional_points = 0
    for key in ("角色", "弧盘", *ranks):
        maximum = 10 if key in SKILLS else 80
        level = levels[key]
        value = weights[key]
        target = targets.get(key)
        optional = target == "optional"
        goal = 1 if optional else integer(target, 1, maximum)
        entry = dict(slot=key, base=level, display=integer(mapping(skills.get(key)).get("display"), 1, 11),
                     weight=value, points=None, target=target if goal else None,
                     locked=key in locked, rank=ranks.get(key))
        out["segments"].append(entry)
        if goal is None:
            pending.append(key + "目标待核")
        if level is None and key not in locked:
            pending.append(key + ("基础等级待核" if key in SKILLS else "等级待核"))
            continue
        current = level or 1
        step = value / (maximum - 1)
        entry["points"], gap, extra = _allocation(value, maximum, current, goal)

        def action(bucket, start, end, hint=""):
            out[bucket].append(dict(slot=key, start=start, end=end, rank=ranks.get(key),
                                    gain=(end - start) * step if start else None, hint=hint))

        if key in locked:
            action("optional" if optional else "directions" if goal is None else "required", None, None,
                   "先装备弧盘" if key == "弧盘" else "先解锁" + key)
            continue
        if goal is None:
            if current < maximum:
                action("directions", current, current + 1,
                       stage_hint("directions", key, current, current + 1))
            continue
        if current < goal:
            required_points += gap
            action("required", current, goal, stage_hint("required", key, current, goal))
        start = max(goal, current)
        if start < maximum:
            optional_points += extra
            action("optional", start, maximum,
                   stage_hint("optional", key, start, maximum) if start == current else "达到目标后")

    nodes = goals.get("passives")
    if not isinstance(nodes, list) or not all(isinstance(n, str) and n.strip() for n in nodes):
        pending.append("管家正在核对被动要求")
    else:
        for node in nodes:
            state = mapping(obs.get("passives")).get(node)
            if state is False:
                out["required"].append(dict(slot=node, hint="先解锁" + node, rank=None))
            elif state is not True:
                pending.append(node + "是否解锁待确认")
    earned = [s["points"] for s in out["segments"] if s["points"] is not None]
    if earned:
        out.update(status="partial", known=sum(earned))
    if len(earned) == len(SLOTS):
        score = sum(earned)
        out.update(status="complete", score=score, remaining=100 - score)
        if not pending and not locked:
            out.update(required_points=required_points, optional_points=optional_points,
                       projected_score=score + required_points)
        out["recommendation"] = "unmet" if out["required"] else "pending" if pending else "met"
    return out
