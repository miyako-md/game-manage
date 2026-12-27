"""Opt-in training snapshots. No runtime dependency on the candidate index."""

from .references import PROFILES

DEFINITIONS: tuple[str, ...] = tuple(PROFILES)


def _rules(definition: str, *, original: bool) -> dict | None:
    if not isinstance(definition, str) or definition not in PROFILES:
        return None
    name, form, play, page, targets, weights, priority, english, groups, ark = PROFILES[definition]
    version = "培养规则 2026-12-27"
    training = {
        "status": "review", "game": "endfield", "source": "skland",
        "revision": "perlica-training-1" if original else f"{definition}-training-1",
        "version": version, "name": name, "char_id": definition, "require_name": True,
        "route": play, "form": form, "targets": list(targets), "weights": list(weights),
        "skill_ids": list(ark if original else groups),
        "mode": "unknown", "nodes_reviewed": False,
    }
    evidence = {}
    # Preserve the original selection and its exact matching scope.
    if not original:
        training["priority"] = list(priority)
        if ark:
            training["alternate_ids"] = list(ark)
        evidence = {
            "operator": english, "page": page,
            "guide": "775333288578384886" if name == "伊冯" else "874381685548909036",
            "endfield_data": "54b0ea00fc2f4b005b2017b95047385deb9a9755",
        }
        if ark:
            evidence["arklines"] = "86163c4014931ad11799f7cb61aec583194ebd6b"
        if name == "诀":
            training["form_independent"] = True
    return dict(version=version, form=form, play=play, training=training,
                equipment=None, evidence=evidence)


def rules_for(definition: str) -> dict | None:
    return _rules(definition, original=False)


def legacy_rules_for(definition: str) -> dict | None:
    """The original single-ID-set revision is selectable only by its old key."""
    if definition != "chr_0004_pelica":
        return None
    return _rules(definition, original=True)


def options_for(definition: str) -> tuple[dict, ...]:
    rule = rules_for(definition)
    return (rule,) if rule else ()
