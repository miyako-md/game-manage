# 鸣潮 4.0 · 安娜 1213 独立复核

2026-12-27 · [原目录筛选](role-scoring-wuwa-screening.md) · [独立规则](../src/game_assistant/role_scoring/wuwa/anna.py) · [合成测试](../tests/test_role_scoring_wuwa_anna.py)

**范围**　只收录安娜 1213 的普攻接力。版本为攻略 4.0、规则 `anna-20261227-v1`，培养和声骸两个项目均已列入[本站启用批次](role-scoring-release.md)。这一项不改原有 65 个形态的培养候选表或旧版图鉴。未确认开放的 1513 露希尔不收录。

## 身份与适用窗口

[4.0 版本说明](https://www.taptap.cn/moment/884388036517824123)列出安娜、热熔、音感仪及对应活动唤取。[呜哇维基](https://wuwa.wiki/zh-hans/codex/resonators/1213)、[TH.GL](https://wuthering.th.gl/db/resonators/char_1213)和[中文图鉴](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1213)的角色标识对应安娜。图鉴可能共用游戏基础数据，不能据此视为三次独立实测。使用完整形态 ID 和同一账号区服的详情，拒绝异名冲突。不因名称或武器推断身份。

## 培养只给等级小计与攻略次序

[TapTap 接力攻略的技能加点段](https://www.taptap.cn/moment/884402731790371836)与 [Prydwen 的 Skill Priority](https://www.prydwen.gg/wuthering-waves/characters/anna)一致，先练共鸣回路，再练共鸣解放，随后依次为常态攻击、共鸣技能和变奏技能。后面三项可以按资源安排，未据此设定具体目标、差值或必满要求。普通攻击伤害加成的价值与技能树升级顺序分别判断。

按[第 17 轮的等级进度规则](role-scoring-wuwa-updates.md#计分模板待核对时的展示)，不采用原讨论的技能试排权重。只计算角色、当前武器各 20 分。五项技能即使都有读数也不构成百分制总分，不给剩余练度、达标结论或星链加级。角色 90、武器 80 的合成小计为 37.75 / 40。基础等级未获证实时，按[详情字段约束](role-scoring-wuwa-fields.md)单独提供有可用读数的技能次序。

## 声骸品质

沿用[项目已记录的 1213 预设](role-scoring-wuwa-weights.md#目录外的两个候选)，取值来自[已存上游文件和 EVC 核对](role-scoring-wuwa-updates.md#声骸权重的三个检查样例)。本次没有重新测量伤害。此预设使用上游参数和 [EVC 固定修订](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L55)，与原 65 个形态中的项目旧系数来源有别。

| 暴击 / 暴伤 | 攻击百分比 / 固定攻击 | 生命及防御 | 效率 | 普攻 / 重击 / 技能 / 解放 | 分母 |
|---|---|---|---|---|---|
| 100 / 100 | 65 / 35 | 均为 0 | 30 | 40 / 0 / 3 / 15 | 340 |

[接力攻略的两种模态配装](https://www.taptap.cn/moment/884402731790371836)都把普攻加成列在固定攻击之前。预设中满档普攻伤害权重 40，满档固定攻击权重 35，代入单件 50 分公式分别约 5.88 和 5.15。相差约 0.74 分，按未舍入贡献求差。攻略支持这个顺序，没有给出 5 点权重差。分母按 100 + 100 + 65 + 40 + 35 复算。效率权重 30 只属于静态评价，不代表已满足循环。

两种模态的通用主项为 43311。4 费暴击或暴伤，3 费可各一热熔与攻击、双热熔或双攻击，1 费双攻击。两边对 3 费优先级、合鸣、首位与共鸣效率的要求不同，保留共同可用组合，不判断条件是否满足。没有把六链单核站场建议混入接力。
