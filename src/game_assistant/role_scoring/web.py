"""Attach an optional view to the response, never to the stored payload."""
from collections import Counter

from ..accounts.models import AccountScope
from ..wuwa_role_detail import ROVER_ATTRIBUTES
from .projection import _id, progress_for


def unique_roles(payload):
    entries = payload.get("entries") if isinstance(payload, dict) else None
    if not isinstance(entries, list):
        return {}
    rows = [(_id(item.get("id")), item) for item in entries if isinstance(item, dict)]
    counts = Counter(key for key, _ in rows)
    return {key: item for key, item in rows if key and counts[key] == 1}


def with_progress(response, lookup, *, game, scope, info, character=None):
    """Only a vetted, server-owned lookup can add progress to this observation."""
    if "role_progress" in response:
        response = {k: v for k, v in response.items() if k != "role_progress"}
    if (not callable(lookup) or response.get("stale") or response.get("error")
            or response.get("state", "ok") not in ("ok", "success")
            or not isinstance(scope, AccountScope) or response.get("game_id", game) != game
            or response.get("account_id", scope.account_id) != scope.account_id
            or response.get("role_id", scope.role_id) != scope.role_id
            or (game == "nte" and response.get("capability", "roles") != "roles")):
        return response

    def project(key, data):
        return progress_for(lookup, game=game, scope=scope, info=info, character=key,
                            observed_at=response.get("fetched_at"), data=data, include_plays=True)

    if game == "nte":
        reports = {key: report.web for key, data in unique_roles(response.get("payload")).items()
                   if (report := project(key, data))}
        return {**response, "role_progress": reports} if reports else response
    report = project(character, response.get("operator" if game == "endfield" else "payload"))
    if report and game == "wuthering_waves" and str(character) in ROVER_ATTRIBUTES:
        report.web["form_attribute"] = ROVER_ATTRIBUTES[str(character)]
    return {**response, "role_progress": report.web} if report else response


def local_progress(response, lookup, game, uid, server, character=None):
    uid, server = _id(uid), _id(server)
    if not uid or not server:
        return response
    scope = AccountScope("local", game + ":" + server, uid)
    return with_progress(response, lookup, game=game, scope=scope, character=character,
                         info={"game": game, "game_uid": uid, "server": server})
