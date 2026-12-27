"""Pinned review package, independent of the generated candidate tables."""
from copy import deepcopy

from ._screened import PROFILES
from .rules import STATS

DEFINITIONS: tuple[str, ...] = tuple(sorted((*PROFILES, "1205", "1213")))
_ROVERS = {"1309", "1310", "1406", "1408", "1501", "1502", "1604", "1605"}


def options_for(definition: str) -> tuple[dict, ...]:
    if definition == "1213":
        from .anna import profile

        return (profile(),)
    if definition == "1205":
        return (_changli(definition),)
    if not isinstance(definition, str):
        return ()
    return tuple(_profile(definition, row) for row in PROFILES.get(definition, ()))


def rules_for(definition: str) -> dict | None:
    options = options_for(definition)
    return options[0] if options else None


def _profile(form, row):
    name, play, post, skills, goals, priority, rolls, divisor, cost, mains, basis, source = deepcopy(row)
    # Dated evidence snapshot even for undated guides. Never infer a client version.
    version = "guides-20261227"
    shared = dict(game="wuthering_waves", form=form, name=name, mode=play, game_version=version,
                  version="wuwa-20261227-v1", status="review")
    training = dict(
        **shared, formula="wuwa-linear-v1", role_target=90, weapon_target=90,
        weights=skills, targets=goals, priority=priority, nodes=None, guide_post=post,
        sources=f"库街区 {post} · role-scoring-wuwa-templates.md {form} {play} 及该行交叉来源",
    )
    group = {"1": "11-12", "2": "11-12", "3": "13-14", "4": "13-14",
             "5": "15-16", "6": "15-16"}[form[1]]
    equipment = dict(
        **shared, formula="wuwa-substat-v1", tiers="gold-96-v1", denominator=divisor,
        weights=dict(zip(STATS, rolls, strict=True)), main_version="wuwa-main-20261227-v1",
        cost=cost, mains=mains, basis=basis,
        sources=f"{source} · role-scoring-wuwa-weights.md 及 role-scoring-wuwa-fit-{group}.md {form} {play}",
    )
    evidence = {"raw_detail_positions": True}
    if form in _ROVERS:
        evidence["display_aliases"] = ["漂泊者"]
    return dict(version=version, form=form, play=play, training=training,
                equipment=equipment, evidence=evidence)


def _changli(definition: str) -> dict:
    # Guide baseline, never a reading of the player's installed version.
    version, play = "3.6", "速切输出"
    shared = dict(game="wuthering_waves", form=definition, name="长离", mode=play,
                  game_version=version, version="changli-20261227-v1", status="review")
    training = dict(
        **shared, formula="wuwa-linear-v1", role_target=90, weapon_target=90,
        weights=[5, 20, 15, 15, 5], targets=["按需", 10, 10, 10, "按需"],
        priority=[["共鸣技能", "共鸣回路", "共鸣解放"]], nodes=None,
        guide_post="1531013660918558720",
        sources="库街区 1531013660918558720（3.5）技能优先级 · role-scoring-wuwa-templates.md 1205 分配",
    )
    equipment = dict(
        **shared, formula="wuwa-substat-v1", tiers="gold-96-v1", denominator=325,
        weights=dict(暴击=100, 暴伤=100, 攻击=60, 固定攻击=30, 生命=0, 固定生命=0,
                     防御=0, 固定防御=0, 效率=18, 普攻=3, 重击=1, 技能=35, 解放=15),
        main_version="changli-43311-v1", cost="43311",
        mains=[[["暴击"], ["暴伤"]], [["热熔", "热熔"], ["热熔", "攻击"]], [["攻击", "攻击"]]],
        basis="[双样本](role-scoring-wuwa-changli.md)",
        sources="库街区 1547532047974662144（3.6）输出 · role-scoring-wuwa-echo-spec.md 长离 · role-scoring-wuwa-weights.md 档位 · role-scoring-wuwa-fit-11-12.md 1205 主项",
    )
    return dict(version=version, form=definition, play=play, training=training,
                equipment=equipment, evidence={"raw_detail_positions": True})
