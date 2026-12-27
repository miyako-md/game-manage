"""4.0 independent review. See docs/role-scoring-wuwa-anna.md."""


def profile():
    play = "普攻接力"
    shared = dict(game="wuthering_waves", form="1213", name="安娜", mode=play,
                  game_version="4.0", version="anna-20261227-v1", status="review")
    training = dict(
        **shared, formula="wuwa-linear-v1", levels_only=True, role_target=90, weapon_target=90,
        weights=[], targets=[None] * 5, nodes=None,
        priority=[["共鸣回路"], ["共鸣解放"], ["常态攻击"], ["共鸣技能"], ["变奏技能"]],
        sources="role-scoring-wuwa-anna.md · 第17轮等级小计 · TapTap 884402731790371836 · Prydwen Anna",
    )
    equipment = dict(
        **shared, formula="wuwa-substat-v1", tiers="gold-96-v1", denominator=340,
        weights=dict(暴击=100, 暴伤=100, 攻击=65, 固定攻击=35, 生命=0, 固定生命=0,
                     防御=0, 固定防御=0, 效率=30, 普攻=40, 重击=0, 技能=3, 解放=15),
        main_version="anna-43311-v1", cost="43311",
        mains=[[["暴击"], ["暴伤"]], [["热熔", "攻击"], ["热熔", "热熔"], ["攻击", "攻击"]],
               [["攻击", "攻击"]]],
        basis="[安娜预设](role-scoring-wuwa-anna.md)",
        sources="role-scoring-wuwa-weights.md 1213 上游参数与 EVC · TapTap 884402731790371836 接力主项",
    )
    return dict(version="4.0", form="1213", play=play, training=training, equipment=equipment,
                evidence={"raw_detail_positions": True})
