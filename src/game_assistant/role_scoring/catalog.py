"""Pinned operator selections. A batch names exactly the reviewed revisions in it."""
from copy import deepcopy
from hashlib import sha256
import json
import logging

from .projection import Review

_LOG = logging.getLogger(__name__)


def _revision(value):
    encoded = json.dumps(value, sort_keys=True, allow_nan=False)
    return sha256(encoded.encode()).hexdigest()[:16]


def _sections(game, definition, rules):
    common = {k: rules[k] for k in ("version", "form", "play", "evidence")}
    for section in ("training", "equipment"):
        template = rules.get(section)
        if not template or template.get("status") != "review" or template.get("game") != game:
            continue
        revision = _revision({**common, section: template})
        key = f"{game}:{definition}:{section}:{revision}"
        yield key, (game, definition), common, section, template


def _options():
    # Keep imports lazy. A disabled deployment does not need any game tables.
    from .endfield import release as endfield
    from .nte import release as nte
    from .wuwa import release as wuwa

    for game, source in (("wuthering_waves", wuwa), ("nte", nte), ("endfield", endfield)):
        for definition in source.DEFINITIONS:
            first = source.rules_for(definition)
            for rules in (first, *source.options_for(definition)[1:]):
                if not rules:
                    continue
                yield from _sections(game, definition, rules)


def _legacy():
    # Before character growth groups were verified, Perlica matched only one ID family.
    from .endfield.release import legacy_rules_for
    definition = "chr_0004_pelica"
    yield from _sections("endfield", definition, legacy_rules_for(definition))


def _batches(rows):
    # Include order: changing the first play is itself a new approval.
    groups = {"all": []}
    for key, (game, _), *_ in rows:
        groups["all"].append(key)
        groups.setdefault(game, []).append(key)
    return {name: (f"batch:{name}:{_revision(keys)}", keys) for name, keys in groups.items()}


def batch_keys():
    """Current version strings for the operator's inventory. No mutable wildcard."""
    return {name: key for name, (key, _) in _batches(_options()).items()}


class _Lookup:
    def __init__(self, catalog, preferences):
        self._catalog = catalog
        self._preferences = preferences

    def plays(self, game, definition):
        return tuple(self._catalog.get((game, definition), ()))

    def __call__(self, reading, play=None):
        options = self._catalog.get((reading.game, reading.definition))
        if not options:
            return None
        if play is None:
            if self._preferences is not None and reading.game in ("nte", "wuthering_waves"):
                play = self._preferences.preferred_play(reading.scope, reading.game, reading.definition)
            if play is None:
                play = next(iter(options))
        if play in options:
            return Review(reading, **deepcopy(options[play]))
        return None


def build_lookup(profiles, *, preferences=None):
    """Only server-selected revisions are eligible, even with a saved preference."""
    if not isinstance(profiles, str) or not profiles.strip():
        return None
    selected = {part.strip() for part in profiles.split(",")}
    rows = list(_options())
    for batch, keys in _batches(rows).values():
        if batch in selected:
            selected.remove(batch)
            selected.update(keys)
    catalog = {}
    for key, identity, common, section, template in rows:
        if key in selected:
            selected.remove(key)
            rules = catalog.setdefault(identity, {}).setdefault(common["play"], dict(common))
            if section in rules or any(rules[k] != v for k, v in common.items()):
                _LOG.warning("Role scoring disabled: conflicting play")
                return None
            rules[section] = dict(template, status="approved")
    # An explicit current revision supersedes its historical version. Old keys
    # alone retain exactly their original matching scope, without an extra play.
    for key, identity, common, section, template in _legacy():
        if key in selected:
            selected.remove(key)
            rules = catalog.setdefault(identity, {}).setdefault(common["play"], dict(common))
            rules.setdefault(section, dict(template, status="approved"))
    if selected:
        _LOG.warning("Role scoring disabled: unknown selection or changed rules")
        return None
    return _Lookup(catalog, preferences)
