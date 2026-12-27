"""The only part of a progress evaluation sent to a display client."""
import re
import unicodedata

# Skip an unsafe report in full. Dropping one line could turn a subtotal into
# a final score or remove a prerequisite from training advice.
_PRIVATE = re.compile(
    r"\d{7,}|[<>@\\]|://|www\.|(?:^|[\s（，])/(?:[\w.-]+/)+"
    r"|(?:cookie|secret|password|token|authorization|credential|openid|uid|account_id)\s*[:=：]"
    r"|\bbearer\s+|\[CQ:", re.I,
)


def _text(value, limit):
    return (isinstance(value, str) and 0 < len(value) <= limit and value == value.strip()
            and not _PRIVATE.search(value)
            and not any(unicodedata.category(c).startswith("C") or c in "\u2028\u2029" for c in value))


PICTURE_LISTS = ("required", "optional", "pending", "equipment")
PICTURE_FIELDS = frozenset(("play", "score", "state", "summary", "gear", *PICTURE_LISTS))
MARK_FIELDS = frozenset(("position", "score", "limit", "main", "tip", "tones"))
_GRADED_FIELDS = MARK_FIELDS | {"grade"}
_ECHO_GRADES = ("C", "B", "A", "S", "SS", "SSS", "ACE")
_NTE_GRADES = ("D", *_ECHO_GRADES)
_REVIEW_COPY = re.compile(r"待核|待确认|另核|未审核|未提供|未知|不分先后|并列|核对|待审|待查")


def _player_text(value, limit):
    return _text(value, limit) and not _REVIEW_COPY.search(value)


def _points(value, limit):
    return (isinstance(value, str) and re.fullmatch(r"(?:0|[1-9][0-9]{0,2})\.[0-9]{2}", value)
            and int(value.replace(".", "")) <= limit * 100)


def _marks(values):
    """One-based source positions, with a tone for each original substat row."""
    if not isinstance(values, list) or len(values) > 21:
        return None
    seen, marks = set(), []
    for item in values:
        if not isinstance(item, dict) or set(item) not in (MARK_FIELDS, _GRADED_FIELDS):
            return None
        pos, limit, tones = item["position"], item["limit"], item["tones"]
        if (type(pos) is not int or not 1 <= pos <= 21 or pos in seen
                or type(limit) is not int or limit not in (20, 30, 40, 50, 100)
                or (item["score"] is not None and not _points(item["score"], limit))
                or item["main"] not in ("", "ok", "change")
                or (item["tip"] != "" and not _player_text(item["tip"], 180))
                or not isinstance(tones, list) or len(tones) > 5
                or any(t not in ("high", "low", "none", "") for t in tones)):
            return None
        if "grade" in item:
            if item["score"] is None or not all(tones):
                return None
            if limit == 50:
                if item["grade"] not in _ECHO_GRADES or pos > 5 or len(tones) != 5:
                    return None
            elif item["grade"] not in _NTE_GRADES or len(tones) != 4:
                return None
        seen.add(pos)
        marks.append({**item, "tones": list(tones)})
    return marks


def clean_picture(value):
    if not isinstance(value, dict) or set(value) != PICTURE_FIELDS:
        return None
    score = value["score"]
    if score is not None and not _points(score, 100):
        return None
    if value["pending"] != [] or value["state"] not in ("已达推荐", "还能提升", "已练满", ""):
        return None
    for key, limit in (("play", 40), ("summary", 160), ("gear", 100)):
        if value[key] != "" and not _player_text(value[key], limit):
            return None
    result = dict(value)
    for key in PICTURE_LISTS:
        lines = value[key]
        if not isinstance(lines, list) or len(lines) > 40 or not all(_player_text(line, 180) for line in lines):
            return None
        result[key] = list(lines)
    if sum(len(line) for key in PICTURE_LISTS for line in value[key]) > 3800:
        return None
    return result


def picture_report(plan, marks, *, skill_notes=None):
    """Keep QQ copy separate from the web report's diagnostics and citations."""
    plan = clean_picture(plan)
    if not plan:
        return None
    lines = [f"当前练度 {plan['score']} / 100"] if plan["score"] is not None else []
    lines.extend(x for x in (plan["summary"], *plan["required"], *(skill_notes or []), *plan["optional"],
                             plan["gear"], *plan["equipment"]) if x)
    if not lines:
        return None
    view = dict(title=plan["play"] or "培养与配装", lines=lines, picture=plan)
    if skill_notes:
        view["skill_notes"] = skill_notes
    if marks:
        view["marks"] = marks
    return clean_report(view)


def player_lines(report, training):
    """Keep player actions and their prerequisites together, without audit notes."""
    plan = report["picture"]
    levels = []
    if plan["score"] is not None:
        line = f"当前练度 {plan['score']} / 100"
        if plan["state"] in ("已达推荐", "已练满"):
            line += " · " + plan["state"]
        if training.get("remaining"):
            line += f"，距满分 {training['remaining']:.2f} 分"
        levels.append(line)
    if plan["summary"]:
        levels.append(plan["summary"])
    levels.extend("优先 · " + goal for goal in plan["required"])
    levels.extend("技能 · " + note for note in report.get("skill_notes", []))
    levels.extend("可选 · " + goal for goal in plan["optional"])
    gear = ([plan["gear"]] if plan["gear"] else []) + plan["equipment"]
    return levels, gear


def clean_report(report):
    if not isinstance(report, dict) or not _text(report.get("title"), 120):
        return None
    lines = report.get("lines")
    if (not isinstance(lines, list) or not 1 <= len(lines) <= 160
            or not all(_text(line, 600) for line in lines) or sum(map(len, lines)) > 12000):
        return None
    display = {"title": report["title"], "lines": list(lines)}
    if "picture" in report:
        picture = clean_picture(report["picture"])
        if not picture:
            return None
        display["picture"] = picture
    if "skill_notes" in report:
        notes = report["skill_notes"]
        if ("picture" not in display or not isinstance(notes, list) or not 1 <= len(notes) <= 5
                or not all(_player_text(note, 100) for note in notes)):
            return None
        display["skill_notes"] = list(notes)
    if "marks" in report:
        marks = _marks(report["marks"])
        if marks is None or "picture" not in display:
            return None
        display["marks"] = marks
    return display


_PUBLIC_NOTE = re.compile(
    r"技能来源 · 库街区 [0-9]{7,24}"
    r"|wuwa-(?:substat|linear)-v1(?: · [A-Za-z0-9_.-]{1,48}){0,2} · draft-20[0-9]{6}"
)


def web_report(report):
    """WuWa's two expandable sections use the same facts, never arbitrary props."""
    if not isinstance(report, dict) or report.get("schema") != "wuwa-progress-v1":
        return clean_report(report)

    def lines(values, *, notes=False):
        if not isinstance(values, list) or len(values) > 160:
            return None
        result = []
        for value in values:
            if not _text(value, 600):
                # Public post numbers and dated review versions only occur in web notes.
                if not notes or not isinstance(value, str) or not _PUBLIC_NOTE.fullmatch(value):
                    return None
            result.append(value)
        return result if sum(map(len, result)) <= 12000 else None

    parts = report.get("sections")
    notes, all_lines = lines(report.get("notes"), notes=True), lines(report.get("lines"), notes=True)
    if (not _text(report.get("title"), 120) or not isinstance(parts, list) or len(parts) != 2
            or not all_lines or notes is None):
        return None
    sections = []
    for part in parts:
        if not isinstance(part, dict) or not _text(part.get("heading"), 48):
            return None
        summary, details = lines(part.get("summary")), lines(part.get("details"))
        if summary is None or details is None:
            return None
        sections.append(dict(heading=part["heading"], summary=summary, details=details))
    return dict(title=report["title"], schema="wuwa-progress-v1", lines=all_lines, notes=notes, sections=sections)
