"""Bind one already authorized reading to separately reviewed scoring rules.

No database, request body, defaults or personal assessment model is read here.
The owner supplies a server-side lookup. With no lookup the old response stands.
"""
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime
from importlib import import_module

from ..accounts.models import AccountScope
from ..wuwa_role_detail import role_detail_data
from .display import picture_report, web_report

_PROVIDERS = {"nte": "tajiduo", "wuthering_waves": "kuro", "endfield": "skland"}
_ENGINES = {"nte": "nte", "wuthering_waves": "wuwa", "endfield": "endfield"}


@dataclass(frozen=True, slots=True)
class Reading:
    scope: AccountScope
    game: str
    uid: str
    server: str
    character: str
    definition: str
    observed_at: str


@dataclass(frozen=True, slots=True)
class Review:
    reading: Reading
    version: str
    form: str
    play: str
    training: dict | None = None
    equipment: dict | None = None
    evidence: dict = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Progress:
    web: dict
    qq: dict | None


def _id(value):
    if type(value) in (str, int):
        text = str(value)
        if text and len(text) <= 256 and text.isprintable() and text == text.strip():
            return text
    return None


def _single(value, stamp, game):
    if isinstance(value, list):
        return all(_single(item, stamp, game) for item in value)
    if not isinstance(value, dict):
        return True
    return (all(value.get(k, stamp) == stamp for k in ("observed_at", "fetched_at"))
            and all(value.get(k, game) == game for k in ("game", "game_id"))
            and not value.get("error") and not value.get("stale") and "scope" not in value
            and value.get("status") not in ("auth_expired", "error", "never")
            and all(_single(item, stamp, game) for item in value.values()))


def _reading(game, scope, info, character, observed_at, data):
    if (game not in _PROVIDERS or not isinstance(scope, AccountScope)
            or not all(_id(k) for k in (scope.user_id, scope.account_id, scope.role_id))
            or not isinstance(info, dict) or info.get("game") != game or info.get("state", "active") != "active"
            or info.get("provider", _PROVIDERS[game]) != _PROVIDERS[game]
            or not isinstance(data, dict) or not isinstance(observed_at, str)
            or datetime.fromisoformat(observed_at).utcoffset() is None):
        return None
    uid, server, character = map(_id, (info.get("game_uid"), info.get("server"), character))
    if not (uid and server and character):
        return None
    definition = character
    if game == "wuthering_waves":
        if _id(data.get("role_id")) != uid or _id(data.get("server_id")) != server:
            return None
        # The envelope's provenance clock can predate local retention.
        if not role_detail_data(data, character):
            return None
        data = {k: v for k, v in data.items() if k != "provenance"}
    elif game in ("nte", "endfield") and _id(data.get("id")) == character:
        if game == "endfield":
            definition = _id(data.get("char_id"))
            # The legacy parser substitutes one identifier for the other.
            if not definition or definition == character or data.get("identity_conflict"):
                return None
    else:
        return None
    if _single(data, observed_at, game):
        return Reading(scope, game, uid, server, character, definition, observed_at)
    return None


def _adapt(engine, key, review, data):
    facts = review.evidence
    if key.game == "nte":
        allowed = ("skill_ids", "aliases", "level_kinds", "bonuses", "role_stage", "passives",
                   "weapon_empty", "locked", "board_complete", "empty_cells")
        return engine.adapt_role(data, form=review.form, version=review.version, play=review.play,
                                 observed_at=key.observed_at, **{k: facts[k] for k in allowed if k in facts})
    if key.game == "wuthering_waves":
        if review.form != key.character:
            return {}
        return engine.adapt_detail(data, account_id=key.uid, server_id=key.server,
                                   character_id=key.character, observed_at=key.observed_at,
                                   game_version=review.version, mode=review.play, evidence=facts)

    # Authorization and the review both bind the instance AND definition.
    def identity(reading):
        return (reading.scope.account_id, reading.server, reading.scope.role_id, reading.character, reading.definition)

    return engine.adapt_operator(
        data, scope=identity(key), expected=identity(review.reading), observed_at=key.observed_at,
        snapshot_id=key.observed_at, version=review.version, route=review.play, form=review.form)


def _approved(template, game):
    if isinstance(template, dict) and template.get("status") == "approved" and template.get("game", game) == game:
        return template
    return None


def _consistent_name(game, data, expected, evidence):
    # A missing display label is not a substitute ID. Reject explicit conflicts
    # instead of labelling an unrelated character with the selected strategy.
    if game == "wuthering_waves":
        record = data["data"]["role"]
        names = (record.get("role_name"), record.get("name"))
    else:
        names = (data.get("name"),)
    aliases = evidence.get("display_aliases", [])
    if not isinstance(aliases, list) or not all(isinstance(x, str) and _id(x) for x in aliases):
        return False
    return not expected or all(name in (None, "", expected, *aliases) for name in names)


def _matched(result):
    # Each engine records the revision only after verifying the role, form,
    # game version and play. A rejected template must not enable the panel.
    if result["game"] == "endfield":
        return result.get("training_revision") or result.get("equipment_revision")
    key = "rules" if result["game"] == "wuthering_waves" else "revision"
    return result["training"].get(key) or result["equipment"].get(key)


_INVALID = (ValueError, TypeError, KeyError, AttributeError, ArithmeticError, RecursionError)


def _evaluate(key, review, data):
    game = key.game
    try:
        if (not isinstance(review, Review) or review.reading != key or not isinstance(review.evidence, dict)
                or not all(isinstance(x, str) and _id(x) for x in (review.version, review.form, review.play))):
            return None
        training, equipment = _approved(review.training, game), _approved(review.equipment, game)
        if not (training or equipment):
            return None
        if any(not _consistent_name(game, data, rule.get("name"), review.evidence) for rule in (training, equipment) if rule):
            return None
        package = f"{__package__}.{_ENGINES[game]}"
        try:
            engine = import_module(package)
        except ModuleNotFoundError as exc:
            if exc.name != package:
                raise
            return None
        observation = _adapt(engine, key, review, data)
        if not observation:
            return None
        result = engine.evaluate(observation, training_template=training, equipment_template=equipment)
        if result.get("game") != game or not _matched(result):
            return None
        marks = engine.marks(result) if equipment and hasattr(engine, "marks") else []
        notes = engine.skill_notes(result) if training and hasattr(engine, "skill_notes") else []
        qq = picture_report(engine.picture(result), marks, skill_notes=notes)
        if not qq:
            return None
        web = web_report(engine.present(result, player=qq))
        if web:
            # The equipment list belongs to this same reading. An empty set
            # of marks still prevents splicing in older, differently weighted scores.
            if game == "nte" or (game == "wuthering_waves" and equipment):
                web["marks"] = deepcopy(qq.get("marks", []))
            return Progress(web, qq)
    except _INVALID:
        # A malformed optional profile must not break the character page or other plays.
        return None
    return None


def _unavailable(game, review):
    # A withdrawn choice must not silently replace a player's saved strategy.
    play = review.play if review else ""
    message = ("本次没读到角色或弧盘等级，可切换玩法查看装备。" if review and game == "nte" and not review.equipment
               else "这套玩法暂时没有可显示的分数。" if review else "之前选的玩法已停用，请在网页重新选择。")
    plan = dict(play=play, score=None, state="", summary=message, required=[], optional=[],
                pending=[], gear="", equipment=[])
    qq = picture_report(plan, [])
    web = dict(title=play or "选择玩法", lines=[message], marks=[])
    if game == "wuthering_waves":
        web.update(schema="wuwa-progress-v1", notes=[],
                   sections=[dict(heading="培养", summary=[message], details=[]),
                             dict(heading="声骸", summary=[], details=[])])
    return Progress(web, qq)


def progress_for(lookup, *, game, scope, info, character, observed_at, data, include_plays=False):
    """Use the same authorized observation for all selected plays. QQ needs only one."""
    if not callable(lookup):
        return None
    try:
        key = _reading(game, scope, info, character, observed_at, data)
        if key is None:
            return None
        review = lookup(key)
        result = _evaluate(key, review, data)
        available = getattr(lookup, "plays", None)
        if not callable(available) or game == "endfield" or (result and not include_plays):
            return result
        plays = available(game, key.definition)
        if not plays or (review and len(plays) < 2):
            return result
        options = []
        for play in plays:
            if review and play == review.play:
                # Reuse the top-level report instead of serializing it twice.
                options.append({"play": play})
            else:
                other = _evaluate(key, lookup(key, play), data)
                if other and other.qq["picture"]["play"] == play:
                    options.append({"play": play, "report": other.web})
        if not any("report" in item for item in options):
            return result
        if result is None:
            # An alternative matched this very reading. Keep it reachable without
            # substituting its score for the missing choice.
            result = _unavailable(game, review)
        if include_plays and result.qq["picture"]["play"] == (review.play if review else ""):
            result.web.update(play=review.play if review else "", plays=options)
            if not review:
                result.web["needs_choice"] = True
        return result
    except _INVALID:
        return None
