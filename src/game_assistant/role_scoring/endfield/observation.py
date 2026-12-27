"""Boundary for a single parse_operator result, before UI merging."""

from datetime import datetime


def obj(value):
    return value if isinstance(value, dict) else {}


def rows(value):
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def integer(value, minimum, maximum):
    return value if type(value) is int and minimum <= value <= maximum else None


def adapt_operator(operator, *, scope, expected, observed_at, snapshot_id, version,
                   route, form, source="skland"):
    """Scope and expected are independent source and authorized identity tuples.

    A source scope is (account, server, role, operator instance, definition).
    Reject foreign components even if their timestamps happen to coincide.
    """
    data = obj(operator)
    if (not isinstance(scope, (tuple, list)) or len(scope) != 5
            or not all(scope) or scope != expected or scope[3] == scope[4]
            or tuple(scope[3:]) != (data.get("id"), data.get("char_id"))
            or not all((snapshot_id, version, route, source))):
        return {}
    try:
        when = datetime.fromisoformat(observed_at)
    except (TypeError, ValueError):
        return {}

    def consistent(part):
        if isinstance(part, list):
            return all(map(consistent, part))
        if not isinstance(part, dict):
            return True
        return (part.get("snapshot_id", snapshot_id) == snapshot_id
                and part.get("observed_at", observed_at) == observed_at
                and part.get("fetched_at", observed_at) == observed_at
                and part.get("scope", scope) == scope
                and all(map(consistent, part.values())))

    if not consistent(data) or data.get("error"):
        return {}
    return dict(operator=data, char_id=scope[4], observed_at=when.isoformat(),
                version=version, route=route, form=form, source=source)


def applicable(observation, template):
    """Only explicit, separately supplied reviewed bindings authorize a result."""
    operator = obj(observation.get("operator"))
    if (not template or not operator or not observation.get("observed_at")
            or operator.get("char_id") != observation.get("char_id")):
        return False
    keys = ("char_id", "version", "route", "source")
    if (template.get("status") != "approved" or not template.get("revision")
            or not template.get("name")
            or (template.get("require_name") and operator.get("name") != template["name"])
            or any(not template.get(k) or template[k] != observation.get(k) for k in keys)):
        return False
    form = observation.get("form")
    if template["name"] == "诀":
        # Bind only the shared skill groups and level goals, never a stance.
        if template.get("form_independent") is True:
            return (form == template.get("form") == "通用培养"
                    and not template.get("nodes_reviewed")
                    and not template.get("plans"))
        panel = obj(observation["operator"].get("panel"))
        stats = [integer(panel.get(key), 0, 999999) for key in ("intellect", "will")]
        if None not in stats and template.get("panel_verified") is True:
            actual = "智" if stats[0] >= stats[1] else "意"
            if form and actual != form:
                return False
            form = actual
        if form not in ("智", "意"):
            return False
    if template["name"] == "管理员" and form not in ("男", "女"):
        return False
    return bool(form) and form == template.get("form")
