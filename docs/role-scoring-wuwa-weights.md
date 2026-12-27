# 鸣潮声骸 · 分玩法推荐权重

2026-12-26 · 讨论版 1 · [评分方案](role-scoring-wuwa-echo.md#当前方案速览) · [同玩法整套适配](role-scoring-wuwa-fit.md) · [旧表及外部项目对照](role-scoring-wuwa-weight-audit.md) · [原有玩法目录](role-scoring-wuwa-templates.md)

**用户已选**　声骸分单独显示，不计入综合练度的 100 分。整套保留副词条品质分。优先提示充能缺口与溢出，不倒扣品质，满分不代表毕业。新版不做个人权重、A/B 或换装对比。

**本轮推荐**　下表给出每种玩法的具体取值，供讨论与复算。用户委托按推荐推进，未逐项批准这些数值。未写入默认配置。各行用同一套算法，不能据此跨角色或跨玩法排名。

**按形态查表**　[11xx](#11xx) · [12xx](#12xx) · [13xx](#13xx) · [14xx](#14xx) · [15xx](#15xx) · [16xx](#16xx) · [安娜与露希尔](#目录外的两个候选)

**按依据复算**　[六种取值方法](#六种取值方法) · [分段试算](#分段试算) · [治疗和护盾](#治疗和护盾) · [单招与转化](#单招与转化) · [共鸣效率](#共鸣效率) · [校验与待核证据](#校验与待核证据) · [公开循环换算记录](#公开循环换算记录)

**覆盖**　65 个本地形态，87 行声骸玩法，每行给全 13 项和分母。莉莉已补入。没有直接循环数据的行也给出明确推荐值，并保留证据类型。表中角色名链接到图鉴，末列链接到本行的主要依据。

## 查一件声骸

- 先按形态 ID 和玩法找行。声骸评伤害类型，角色技能表评天赋升级，两者各用自己的数值。技能表的 86 行中，洛瑟菈需按霜渐、声骸两种模态拆读。不得按当前套装自动切行。选定玩法后，玩家面板、武器、队伍和链数只改变旁边的适配说明。
- **暴 / 伤**为暴击率、暴击伤害。**攻、生、防**每格先列百分比，再列固定值。**效**为共鸣效率。**普 / 重 / 技 / 解**依次为普攻、重击、共鸣技能、共鸣解放伤害加成。斜线分隔数值。100 表示一条满档的相对权重，允许超过 100。0 表示本版对这个目标不计分。缺资料、未揭示、合法但本玩法不计分三种情况分开展示。
- **满档**按上述列序取 `10.5% / 21%`、`11.6% / 60`、`11.6% / 580`、`14.7% / 70`、`12.4%` 和四种 `11.6%`。[档位与合法组合](#词条档位与输入核对)沿用此讨论的金色声骸口径。
- **分母 D** 为同一件上五种不同且可共存副项的最高权重和。每条贡献为 `实际值 ÷ 满档值 × 权重`。把贡献相加，乘 50 再除以 D，单件四舍五入至两位。五件完整时相加，满分 250。正权重不足五种时，其余格可为任意合法零权重项。显示本玩法计分项，例如「治疗看生命、固定生命、效率」。未开满只报进度和已揭示贡献。
- **展示**　先报本套可证实的效率缺口和溢出，再列主词条、COST、首位、套装与触发条件。主词条和固定第二主项进入面板检查。只看声骸不能确定循环时标「循环待核」。不套用旧字母评级。

**读表示例**　长离的技能 35，表示一条满档共鸣技能伤害加成值 `50 × 35 ÷ 325 = 5.38` 分。词条为 9.4% 时，其单独贡献约 4.36 分。单件合计前不逐条舍入。技能权重 35 不代表技能占伤 35%，效率权重 18 也不代表应堆到 118%。

## 词条档位与输入核对

**第 62 轮公开资料核对**　按 [WikiDock 数值表](https://wikidock.com/wuwa/en/tools/echo-stat-table)和[鸣潮助手副属性表](https://mc.appfeng.com/monster/330000060)逐项比对，13 类共 96 个属性与数值组合一致。上下限另核[Prydwen 的声骸规则](https://www.prydwen.gg/wuthering-waves/guides/echo-stats)和[本地满档常量](../src/game_assistant/assessment.py#L25-L32)。以下数字用于确认副项及取满档值，不表示出现概率。共同档位的六类各是一个独立属性。固定值不带百分号。

| 副属性 | 可接受的游戏显示档位 |
|---|---|
| 暴击 | 6.3%、6.9%、7.5%、8.1%、8.7%、9.3%、9.9%、10.5% |
| 暴伤 | 12.6%、13.8%、15%、16.2%、17.4%、18.6%、19.8%、21% |
| 攻击百分比、生命百分比、普攻伤害加成、重击伤害加成、共鸣技能伤害加成、共鸣解放伤害加成 | 6.4%、7.1%、7.9%、8.6%、9.4%、10.1%、10.9%、11.6% |
| 防御百分比 | 8.1%、9%、10%、10.9%、11.8%、12.8%、13.8%、14.7% |
| 固定攻击 | 30、40、50、60 |
| 固定生命 | 320、360、390、430、470、510、540、580 |
| 固定防御 | 40、50、60、70 |
| 共鸣效率 | 6.8%、7.6%、8.4%、9.2%、10%、10.8%、11.6%、12.4% |

**本版建议**　先确认主副项归属，再按属性、单位和档位核对。游戏显示的 `8.1%` 与明确标注为比例的 `0.081` 均按 8.1 个百分点计算。明确标注百分点的 `8.10` 也一样。仅有裸数、不知单位时，不能看它像某一档就补上单位。全角百分号和无意义的末尾零可以统一，不能把 8.0% 靠近似匹配改成 8.1%。源数据使用未显示的内部精度时，先确认来源的显示换算，未核实先标待核。

- 同属性别名先合并再查重复。例如同一件副项同时出现「暴击」和「暴击率」算冲突。攻击 40 与攻击 8.6% 是不同副项，可以同时存在。主项和副项同为暴击也合法，只有副项进分。
- 属性未知、单位冲突、空值、负数、非数值、越界或档内不存在的值，均保留原读数与原因。暴击 0%、暴击 8.0%、固定攻击 5 都不能当作合法零贡献。遇到疑似新档位先核来源与版本，不能把输入改到最近一档，也不把异常当成玩家操作失误。
- **零贡献成立的前提**是该副项有效且当前玩法的权重为 0。五条全合法且都不计分才显示 0.00 / 50。守岸人治疗续航的一件金色声骸，五条为暴击 8.1%、暴伤 16.2%、攻击 10.1%、技能伤害 9.4%、固定攻击 40 时，就属于这种情况。写「本玩法只计生命百分比、固定生命与效率」，不要说该件对所有玩法无用。
- 计入贡献看该项权重是否为正，不能沿用[旧版只标前五项](../src/game_assistant/assessment.py#L103-L107)的做法。分母只取五条，分子计入所有实际命中的正权重项。长离的效率权重是 18，未入最高五项，6.8% 效率仍约有 1.52 分。

### 分数复核样例

**取整次序**　保留分数或十进制精度。单件内部先精确加总，不把每条显示分先取两位。单件统一四舍五入到两位，恰在半分位时向上。整套相加五个单件的显示值。单条显示值写明约数，保留尾差，不调整某一条凑整。

| 验算对象 | 输入和精算 | 应显示 |
|---|---|---|
| 鉴心 · 大世界输出 | 生命 7.9%、固定生命 390、普攻伤害 7.9%、技能伤害 7.9%、解放伤害 7.9%。后面三项计分，`50 × (6 + 8 + 15) × 7.9 / 11.6 / 316 = 3.125` | 单件 3.13。五个不同位置的合法声骸都开出这组时，`3.13 × 5 = 15.65`。先合计原数再取整会错误地显示 15.63 |
| 长离 · 速切输出 | 主线第 1 件仅确认开出暴击 8.1%、暴伤 16.2%、攻击 10.1% 的合成变例，仍用完整分母 325 | 已开 3/5，当前贡献 31.77。未开满时不报正式单件分，不以三条重新归一化 |
| 守岸人 · 治疗续航 | 生命 11.6%、固定生命 580、共鸣效率 12.4% 已达分母 240，另两项权重均为零 | 若仅开这三条，写「已开 3/5，当前贡献 50.00」。五条合法完整才报 50.00 / 50。两种情况都不代表星域已到上限 |
| 炽霞 · 持续射击 | 第五名并列的共鸣效率和技能伤害都按本玩法满档权重 30 计算 | 最高组合可有两套。不能按表格顺序排除另一套，不能把同时含这两条的一件当成重复属性 |

**本轮复算**　每行枚举 1,287 个五种不同属性的组合，分别核对最小档和最大档。所有分量为非负数，固定属性组合时提高任一条合法数值不会降低分数，故端点检查也覆盖中间档的上下界。本地 87 行合计 111,969 组，D 从 170 至 471。9 行有大于 100 的权重，最高 122。68 行存在五条合法却总贡献为零的组合，另外 19 行没有这种组合。13 类属性总计 96 个档位，主线样本的 25 条副项均在对应档内。详见[完整核算结果](#校验与待核证据)。本轮未运行项目代码或 CI。

### 为什么首版不设字母评级

**第 126 轮更新**　下方是早期分布试算，保留用于说明玩法差异。用户已选整套和单件都显示字母评级，[当前分档](role-scoring-development.md)只按本玩法副词条得分划分。

**当时建议**　保留数值，让玩家看出哪些副项贡献大、哪些条件还没满足。不同玩法和角色之间不排榜。旧公式曾以 [84% 作为 SSS 起点](../src/game_assistant/assessment.py#L21-L24)。为了检验能否直接沿用，以下把同一比例套到新公式，比较单件精确分达到 42 的组合数。42 只用于这次试算。

| 形态与玩法 | 五条各自满档时，中位分 | 其中达到 42 的属性组合 | 其中得到 50 的属性组合 | 放开所有合法档位，达到 42 的组合 |
|---|---:|---:|---:|---:|
| 1205 长离 · 速切输出 | 20.92 | 32 | 1 | 22,697 |
| 1202 炽霞 · 持续射击 | 22.74 | 36 | 2 | 32,096 |
| 1209 莫宁 · 速切补伤 | 20.49 | 12 | 1 | 8,259 |
| 1505 守岸人 · 治疗续航 | 20.83 | 165 | 45 | 433,696 |
| 1505 守岸人 · 强化变奏输出 | 18.14 | 9 | 1 | 26,784 |

**怎样复算**　前三列数字每行只取 13 选 5 的 1,287 组，每种属性取最高一档。按精确分排序后取第 644 项为中位分。最后一列让每个属性分别遍历全部合法档位，忽略词条顺序。11 类各 8 档、2 类各 4 档，每行共 `462 × 8⁵ + 660 × 4 × 8⁴ + 165 × 4² × 8³ = 27,303,936` 组。先排除全部满档仍不足 42 的属性组合，再逐档比较未舍入分数。另按属性逐个累计「已选数量、贡献和」对应的组合数，独立核对了本地 87 行达到 42 与满分的计数。

**结论与限制**　只看五条满档，每行达到 42 的组合数在 9 至 165 之间。69 行恰有一种满分组合，6 行有两种，12 行有 45 种。放开档位后，同为守岸人，两种玩法达到 42 的组合数也差了十多倍。这个差异来自计分项和权重。枚举没有引入游戏实际掉率、调谐分布或玩家保留偏好，不能换算成出货概率或账号百分位。首版不给这些组合套一条统一稀有度线，也不因治疗玩法较容易凑齐计分项而临时压分。

## 11xx

[招式与条件](role-scoring-wuwa-evidence-11-12.md#11xx) · [参考武器](role-scoring-wuwa-evidence-11-12.md#定权所用的参考武器) · [逐形态对照](role-scoring-wuwa-weight-audit.md#11xx)

| ID 形态 · 玩法 | 暴 / 伤 | 攻% / 固攻 | 生% / 固生 | 防% / 固防 | 效 | 普 / 重 / 技 / 解 | D | 取值依据 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1102 [散华](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1102?section=skills) · 协奏速切 | 100/100 | 60/36 | 0/0 | 0/0 | 10 | 6/10/20/25 | 321 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1198903052#gid=1198903052&range=K18:M29) · 按冰绽、爆裂和解放分开，少炸造物会降低技能收益 |
| 1103 [白芷](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1103?section=skills) · 治疗续航 | 0/0 | 0/0 | 100/39 | 0/0 | 80 | 0/0/0/0 | 219 | [辅助](#治疗和护盾) · 看念意和解放治疗，延奏加深另列 |
| 1104 [凌阳](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1104) · 舞狮站场 | 100/100 | 65/33 | 0/0 | 0/0 | 30 | 15/2/25/9 | 328 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=840975478#gid=840975478&range=K18:M29) · 行狮追加段按技能，解放直击改用预设 |
| 1105 [折枝](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1105?section=skills) · 后台协同 | 100/100 | 50/30 | 0/0 | 0/0 | 12 | 45/4/5/0 | 325 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=632409544#gid=632409544&range=K18:M29) · 墨鹤协同按普攻，另查解放能否衔接 |
| 1106 [釉瑚](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1106?section=skills) · 治疗与协同辅助 | 0/0 | 100/61 | 0/0 | 0/0 | 80 | 0/0/0/0 | 241 | [辅助](#治疗和护盾) · 攻击提高治疗，协同加深取决于延奏 |
| 1107 [珂莱塔](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1107?section=skills) · 远程爆发 | 100/100 | 65/35 | 0/0 | 0/0 | 12 | 1/0/45/0 | 345 | [双样本](role-scoring-wuwa-weight-audit.md#直接输出与治疗的分项试算) · 死兆、致死以终和末路见行均看技能 |
| 1108 [绯雪](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1108?section=skills) · 霜渐输出 | 100/100 | 55/27 | 0/0 | 0/0 | 15 | 0/0/5/50 | 332 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L73) · 预求身的主要连段按解放，状态外另核 |
| 1109 [洛瑟菈](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1109?section=skills) · 霜渐副输出 | 100/100 | 60/32 | 0/0 | 0/0 | 0 | 45/0/4/0 | 337 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L86) · 遗忘、历历在目和断舍离按普攻 |
| 1109 [洛瑟菈](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1109?section=skills) · 声骸副输出 | 100/100 | 60/32 | 0/0 | 0/0 | 0 | 9/0/7/0 | 301 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L87) · 上述动作改属声骸技能，保留溯念留形和追光 |
| 1110 [穗穗](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1110) · 治疗与增益 | 0/0 | 0/0 | 100/30 | 0/0 | 110 | 0/0/0/0 | 240 | [辅助](#治疗和护盾) · 效率转增益还需芳菲信及后续触发 |

## 12xx

[招式与条件](role-scoring-wuwa-evidence-11-12.md#12xx) · [参考武器](role-scoring-wuwa-evidence-11-12.md#定权所用的参考武器) · [逐形态对照](role-scoring-wuwa-weight-audit.md#12xx)

| ID 形态 · 玩法 | 暴 / 伤 | 攻% / 固攻 | 生% / 固生 | 防% / 固防 | 效 | 普 / 重 / 技 / 解 | D | 取值依据 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1202 [炽霞](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1202) · 持续射击 | 100/100 | 55/36 | 0/0 | 0/0 | 30 | 5/0/30/20 | 321 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L67) · 持续射击接轰轰，提前收手另看普攻 |
| 1203 [安可](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1203) · 站场输出 | 100/100 | 50/28 | 0/0 | 0/0 | 18 | 30/0/8/5 | 308 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1369561109#gid=1369561109&range=K18:M29) · 参考完整胡闹连段，失序收尾按解放 |
| 1203 [安可](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1203) · 速切输出 | 100/100 | 50/28 | 0/0 | 0/0 | 18 | 14/0/28/18 | 306 | [分段](#分段试算) · 只打胡闹前三段，失序值满后暴走之炎收尾 |
| 1204 [莫特斐](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1204) · 协同副输出 | 100/100 | 60/37 | 0/0 | 0/0 | 30 | 9/2/8/35 | 332 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=608861782#gid=608861782&range=K18:M29) · 加强音按解放，实际发数看队友命中 |
| 1205 [长离](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1205) · 速切输出 | 100/100 | 60/30 | 0/0 | 0/0 | 18 | 3/1/35/15 | 325 | [双样本](role-scoring-wuwa-changli.md#2-从单条收益到品质权重) · 心眼和焚身以火按技能，二链触发另报暴击 |
| 1206 [布兰特](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1206?section=skills) · 副输出与续航 | 100/100 | 25/16 | 0/0 | 0/0 | 110 | 45/0/0/7 | 380 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L58) · 火焰归亡曲按普攻，效率同时影响续航 |
| 1206 [布兰特](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1206?section=skills) · 站场输出 | 100/100 | 35/23 | 0/0 | 0/0 | 76 | 65/0/1/4 | 376 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=960794840#gid=960794840&range=K18:M29) · 燃焰覆盖影响效率转攻击，起锚保留技能小项 |
| 1207 [露帕](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1207) · 热熔队接力 | 100/100 | 65/35 | 0/0 | 0/0 | 12 | 3/4/15/40 | 340 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1350583798#gid=1350583798&range=K18:M29) · 狼舞的决意和强化变奏按解放，协助攻击按技能 |
| 1208 [嘉贝莉娜](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1208?section=skills) · 声骸输出 | 100/100 | 55/27 | 0/0 | 0/0 | 12 | 0/20/0/0 | 302 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L72) · 炽天猎杀前三段按重击，后两段不转计技能 |
| 1209 [莫宁](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1209?section=skills) · 治疗与增益 | 0/0 | 0/0 | 0/0 | 100/35 | 110 | 0/0/0/0 | 245 | [辅助](#治疗和护盾) · 谐振场以防御治疗，干涉条件单查 |
| 1209 [莫宁](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1209?section=skills) · 速切补伤 | 60/100 | 0/0 | 0/0 | 94/33 | 122 | 0/0/0/95 | 471 | [单招](#单招与转化) · 只取临界协议一击，效率会改变本招双暴 |
| 1210 [爱弥斯](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1210) · 震谐或聚爆输出 | 100/100 | 55/28 | 0/0 | 0/0 | 12 | 3/0/0/45 | 328 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L53) · 计降临和登台直伤，震谐或引爆另列 |
| 1211 [达妮娅](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1211?section=skills) · 聚爆或集谐辅助输出 | 100/100 | 60/34 | 0/0 | 0/0 | 12 | 0/0/0/45 | 339 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L70) · 蚀域和消耗虚质粒子的强化段看解放 |
| 1212 [景燃](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1212?section=skills) · 双形态输出 | 100/100 | 30/21 | 55/18 | 0/0 | 18 | 0/45/0/0 | 330 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L78) · 千般渡参考，生命转化与命火覆盖另查 |

## 13xx

[招式与条件](role-scoring-wuwa-evidence-13-14.md#13xx) · [参考武器](role-scoring-wuwa-evidence-13-14.md#定权所用的参考武器) · [逐形态对照](role-scoring-wuwa-weight-audit.md#13xx)

| ID 形态 · 玩法 | 暴 / 伤 | 攻% / 固攻 | 生% / 固生 | 防% / 固防 | 效 | 普 / 重 / 技 / 解 | D | 取值依据 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1301 [卡卡罗](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1301?section=skills) · 解放站场 | 100/100 | 65/33 | 0/0 | 0/0 | 18 | 9/1/10/35 | 333 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=58441370#gid=58441370&range=K18:M29) · 死告按解放，仁慈保留重击小项 |
| 1302 [吟霖](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1302?section=skills) · 后台协同 | 100/100 | 50/29 | 0/0 | 0/0 | 24 | 5/9/35/15 | 314 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=509468229#gid=509468229&range=K18:M29) · 审判之雷按技能，千面魅影保留重击 |
| 1303 [渊武](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1303?section=skills) · 今汐队挂协同 | 100/100 | 0/0 | 0/0 | 76/22 | 0 | 0/0/60/0 | 358 | [分段](#分段试算) · 只评雷之楔本人的伤害，挂协同另查雷池 |
| 1303 [渊武](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1303?section=skills) · 个人补伤 | 100/100 | 0/0 | 0/0 | 76/22 | 18 | 0/0/16/44 | 342 | [分段](#分段试算) · 含一次解放，引爆仍按技能 |
| 1304 [今汐](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1304?section=skills) · 共鸣技能爆发 | 100/100 | 70/35 | 0/0 | 0/0 | 15 | 1/0/45/10 | 350 | [双样本](role-scoring-wuwa-weight-audit.md#直接输出与治疗的分项试算) · 凌霄四段普攻按技能，韶光叠层另查 |
| 1305 [相里要](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1305?section=skills) · 解放爆发 | 100/100 | 60/31 | 0/0 | 0/0 | 18 | 8/0/10/35 | 326 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1935614673#gid=1935614673&range=K18:M29) · 万方法则和解裂重构按解放 |
| 1306 [奥古斯塔](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1306?section=skills) · 站场爆发 | 100/100 | 60/27 | 0/0 | 0/0 | 12 | 2/60/7/0 | 347 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1552567799#gid=1552567799&range=K18:M29) · 主要爆发按重击，二链和六链另查暴击转化 |
| 1307 [卜灵](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1307?section=skills) · 治疗辅助 | 0/0 | 100/92 | 0/0 | 0/0 | 110 | 0/0/0/0 | 302 | [辅助](#治疗和护盾) · 两种重击治疗均读攻击，不读重击加成 |
| 1308 [丽贝卡](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1308?section=skills) · 重击接力 | 100/100 | 60/34 | 0/0 | 0/0 | 15 | 45/0/0/0 | 339 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L99) · 强化重击和机枪按普攻，收尾单独复核 |
| 1309 [导电漂泊者·男](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1309?section=skills) · 导电接力 | 100/100 | 60/30 | 0/0 | 0/0 | 12 | 3/0/33/24 | 323 | [分段](#分段试算) · 短按超负荷，全队固定加攻另列 |
| 1309 [导电漂泊者·男](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1309?section=skills) · 导电站场 | 100/100 | 60/30 | 0/0 | 0/0 | 12 | 2/0/42/16 | 332 | [分段](#分段试算) · 长按后计地面七段与雷陨，协奏消耗另列 |
| 1310 [导电漂泊者·女](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1310?section=skills) · 导电接力 | 100/100 | 60/30 | 0/0 | 0/0 | 12 | 3/0/33/24 | 323 | [分段](#分段试算) · 短按超负荷，沿用男形态的直伤窗口 |
| 1310 [导电漂泊者·女](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1310?section=skills) · 导电站场 | 100/100 | 60/30 | 0/0 | 0/0 | 12 | 2/0/42/16 | 332 | [分段](#分段试算) · 长按后按各段属性核实增益，不全算导电 |
| 1311 [心](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1311?section=skills) · 同奏 | 100/100 | 55/27 | 0/0 | 0/0 | 12 | 3/0/45/0 | 327 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L74) · 诸相同奏变奏和解放按技能 |
| 1311 [心](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1311?section=skills) · 电磁 | 100/100 | 55/27 | 0/0 | 0/0 | 12 | 3/0/45/0 | 327 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L74) · 只算本人直伤，六链电磁固定双暴另列 |
| 1312 [锁暝](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1312?section=skills) · 同奏副输出 | 100/100 | 60/30 | 0/0 | 0/0 | 9 | 45/0/0/9 | 335 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L108) · 主要派生按普攻，技能加深给接棒者 |
| 1312 [锁暝](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1312?section=skills) · 站场输出 | 100/100 | 60/30 | 0/0 | 0/0 | 9 | 45/0/0/6 | 335 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L107) · 延长普攻窗口，解放按站场预设取值 |

## 14xx

[招式与条件](role-scoring-wuwa-evidence-13-14.md#14xx) · [参考武器](role-scoring-wuwa-evidence-13-14.md#定权所用的参考武器) · [逐形态对照](role-scoring-wuwa-weight-audit.md#14xx)

| ID 形态 · 玩法 | 暴 / 伤 | 攻% / 固攻 | 生% / 固生 | 防% / 固防 | 效 | 普 / 重 / 技 / 解 | D | 取值依据 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1402 [秧秧](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1402?section=skills) · 聚怪回能 | 100/100 | 65/40 | 0/0 | 0/0 | 40 | 25/0/10/10 | 345 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=984411873#gid=984411873&range=K18:M29) · 看本人聚怪和输出，接棒者回能数值固定 |
| 1403 [秋水](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1403?section=skills) · 低投入输出 | 100/100 | 55/34 | 0/0 | 0/0 | 6 | 40/0/7/6 | 329 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L51) · 穿雾以普攻为主，偶尔开门 |
| 1403 [秋水](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1403?section=skills) · 气动接力 | 100/100 | 55/34 | 0/0 | 0/0 | 24 | 35/0/9/7 | 324 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L52) · 仍以普攻为主，提高每轮开门的效率权重 |
| 1404 [忌炎](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1404?section=skills) · 站场输出 | 100/100 | 65/35 | 0/0 | 0/0 | 18 | 0/50/9/0 | 350 | [双样本](role-scoring-wuwa-weight-audit.md#直接输出与治疗的分项试算) · 破阵之枪和解放后动按重击 |
| 1405 [鉴心](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1405?section=skills) · 聚怪与护盾 | 0/0 | 100/65 | 0/0 | 0/0 | 110 | 0/0/0/0 | 275 | [辅助](#治疗和护盾) · 看攻击带来的盾量与回复，效率用于解放聚怪 |
| 1405 [鉴心](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1405?section=skills) · 大世界输出 | 100/100 | 55/36 | 0/0 | 0/0 | 18 | 6/25/8/15 | 316 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L77) · 按蓄力和解放直伤，延奏加深另列 |
| 1406 [气动漂泊者·男](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1406?section=skills) · 风蚀治疗 | 0/0 | 100/51 | 0/0 | 0/0 | 80 | 0/0/0/0 | 231 | [辅助](#治疗和护盾) · 空中攻击·抃风儛润和解放的治疗读攻击 |
| 1406 [气动漂泊者·男](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1406?section=skills) · 气动副输出 | 100/100 | 70/35 | 0/0 | 0/0 | 12 | 7/1/55/5 | 360 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=2025077039#gid=2025077039&range=K18:M29) · 按强化技能直伤，不给治疗量重复计分 |
| 1407 [夏空](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1407?section=skills) · 风蚀接力 | 100/100 | 80/47 | 0/0 | 0/0 | 18 | 20/10/3/20 | 347 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=618349993#gid=618349993&range=K18:M29) · 普攻与解放约相当，风蚀层数另看演绎 |
| 1408 [气动漂泊者·女](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1408?section=skills) · 风蚀治疗 | 0/0 | 100/51 | 0/0 | 0/0 | 80 | 0/0/0/0 | 231 | [辅助](#治疗和护盾) · 两种治疗与男形态同口径 |
| 1408 [气动漂泊者·女](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1408?section=skills) · 气动副输出 | 100/100 | 70/35 | 0/0 | 0/0 | 12 | 7/1/55/5 | 360 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=2025077039#gid=2025077039&range=K18:M29) · 与男形态同一套技能直伤权重 |
| 1409 [卡提希娅](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1409?section=skills) · 双形态站场 | 100/100 | 0/0 | 45/15 | 0/0 | 6 | 35/0/4/15 | 295 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1480821149#gid=1480821149&range=K18:M29) · 取生命倍率，强化重击按普攻，主项另查 44111 |
| 1410 [尤诺](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1410?section=skills) · 重击辅助 | 100/100 | 60/33 | 0/0 | 0/0 | 24 | 0/0/2/60 | 353 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=985573906#gid=985573906&range=K18:M29) · 月弓按解放，重击加深给接棒者 |
| 1410 [尤诺](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1410?section=skills) · 站场输出 | 100/100 | 60/33 | 0/0 | 0/0 | 12 | 0/0/2/60 | 353 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=985573906#gid=985573906&range=K18:M29) · 沿用月弓直伤比例，按站场下调效率 |
| 1411 [仇远](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1411?section=skills) · 声骸队接力 | 100/100 | 55/30 | 0/0 | 0/0 | 12 | 0/30/0/0 | 315 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L98) · 答剑按重击，队友暴伤另查本人暴击 50% 至 65% |
| 1412 [西格莉卡](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1412?section=skills) · 符文输出 | 100/100 | 55/28 | 0/0 | 0/0 | 94 | 0/0/0/0 | 377 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L105) · 语义共鸣转声骸增伤，核心段不套共鸣技能 |
| 1413 [清宵](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1413?section=skills) · 站场输出 | 100/100 | 55/30 | 0/0 | 0/0 | 12 | 10/15/0/15 | 300 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L97) · 天钧荡煞与解放接近，查强化是否中断 |

## 15xx

[招式与条件](role-scoring-wuwa-evidence-15-16.md#15xx) · [参考武器](role-scoring-wuwa-evidence-15-16.md#定权所用的参考武器) · [逐形态对照](role-scoring-wuwa-weight-audit.md#15xx)

| ID 形态 · 玩法 | 暴 / 伤 | 攻% / 固攻 | 生% / 固生 | 防% / 固防 | 效 | 普 / 重 / 技 / 解 | D | 取值依据 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1501 [衍射漂泊者·男](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1501?section=skills) · 光噪辅助 | 100/100 | 55/30 | 0/0 | 0/0 | 30 | 0/0/22/38 | 323 | [分段](#分段试算) · 一组旋音与回声，解放施加光噪另列 |
| 1501 [衍射漂泊者·男](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1501?section=skills) · 个人输出 | 100/100 | 55/30 | 0/0 | 0/0 | 15 | 9/4/25/10 | 310 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=438425572#gid=438425572&range=K18:M29) · 多组旋音接回声，回声按技能 |
| 1502 [衍射漂泊者·女](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1502?section=skills) · 光噪辅助 | 100/100 | 55/30 | 0/0 | 0/0 | 30 | 0/0/22/38 | 323 | [分段](#分段试算) · 一组旋音与回声，微光维持单查 |
| 1502 [衍射漂泊者·女](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1502?section=skills) · 个人输出 | 100/100 | 55/30 | 0/0 | 0/0 | 15 | 9/4/25/10 | 310 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=438425572#gid=438425572&range=K18:M29) · 个人输出与男形态同条件 |
| 1503 [维里奈](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1503?section=skills) · 治疗增益 | 0/0 | 100/77 | 0/0 | 0/0 | 110 | 0/0/0/0 | 287 | [辅助](#治疗和护盾) · 看攻击和解放循环，团队加深另列 |
| 1504 [灯灯](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1504?section=skills) · 切换形态副输出 | 100/100 | 50/28 | 0/0 | 0/0 | 18 | 55/0/0/25 | 333 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=112732556#gid=112732556&range=K18:M29) · 强化前扑、后撤及强光穿射均按普攻 |
| 1505 [守岸人](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1505?section=skills) · 治疗续航 | 0/0 | 0/0 | 100/30 | 0/0 | 110 | 0/0/0/0 | 240 | [辅助](#治疗和护盾) · 治疗读生命，星域内增益上限另查 |
| 1505 [守岸人](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1505?section=skills) · 强化变奏输出 | 0/100 | 0/0 | 58/17 | 0/0 | 65 | 0/0/0/99 | 339 | [单招](#单招与转化) · 只取必暴的洞悉，按解放计 |
| 1506 [菲比](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1506?section=skills) · 赦罪输出 | 100/100 | 55/31 | 0/0 | 0/0 | 6 | 10/25/1/10 | 311 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1423687555#gid=1423687555&range=K18:M29) · 赦罪星辉按重击，须有光噪才吃对应加深 |
| 1506 [菲比](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1506?section=skills) · 光噪辅助 | 100/100 | 55/31 | 0/0 | 0/0 | 30 | 20/16/10/13 | 316 | [分段](#分段试算) · 零链两次星辉，光噪施加层数另看 |
| 1507 [赞妮](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1507?section=skills) · 光噪站场 | 100/100 | 60/30 | 0/0 | 0/0 | 18 | 1/50/4/8 | 340 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1048661202#gid=1048661202&range=K18:M29) · 重击兼光噪的攻击只计一次 |
| 1508 [千咲](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1508?section=skills) · 负面效应接力 | 100/100 | 55/30 | 0/0 | 0/0 | 15 | 0/0/0/35 | 320 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L66) · 锯环直伤按解放，攻击另有治疗与护盾作用 |
| 1509 [琳奈](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1509?section=skills) · 接力增益 | 100/100 | 55/30 | 0/0 | 0/0 | 12 | 40/0/0/10 | 325 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L91) · 绮彩巡游重击和跃动集束按普攻 |
| 1510 [陆·赫斯](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1510?section=skills) · 空中输出 | 100/100 | 55/27 | 0/0 | 0/0 | 18 | 45/0/0/0 | 327 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L90) · 斩杀日冕和解放按普攻，排除固定段 |
| 1511 [露西](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1511?section=skills) · 站场输出 | 100/100 | 60/31 | 0/0 | 0/0 | 12 | 0/45/0/0 | 336 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L85) · 死锁和覆写篡改按重击 |
| 1512 [莉莉](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1512?section=skills) · 治疗与接力 | 0/0 | 0/0 | 100/30 | 0/0 | 110 | 0/0/0/0 | 240 | [辅助](#治疗和护盾) · 按生命治疗，另查斑白眠梦与同奏触发 |

## 16xx

[招式与条件](role-scoring-wuwa-evidence-15-16.md#16xx) · [参考武器](role-scoring-wuwa-evidence-15-16.md#定权所用的参考武器) · [逐形态对照](role-scoring-wuwa-weight-audit.md#16xx)

| ID 形态 · 玩法 | 暴 / 伤 | 攻% / 固攻 | 生% / 固生 | 防% / 固防 | 效 | 普 / 重 / 技 / 解 | D | 取值依据 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1601 [桃祈](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1601?section=skills) · 低投入护盾 | 0/0 | 0/0 | 0/0 | 100/30 | 40 | 0/0/0/0 | 170 | [辅助](#治疗和护盾) · 御反之隙拿盾看防御，解放只作补充 |
| 1601 [桃祈](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1601?section=skills) · 护盾兼副输出 | 70/70 | 0/0 | 0/0 | 100/30 | 18 | 16/0/6/20 | 290 | [分段](#分段试算) · 三点刚柔化势，三段御反全中，另计技能和解放 |
| 1602 [丹瑾](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1602?section=skills) · 重击输出 | 100/100 | 60/37 | 0/0 | 0/0 | 18 | 4/23/20/13 | 320 | [分段](#分段试算) · 普攻二、三段各两次，满彤华缭乱接纷落 |
| 1603 [椿](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1603?section=skills) · 红发站场 | 100/100 | 60/30 | 0/0 | 0/0 | 9 | 40/0/0/7 | 330 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1586634285#gid=1586634285&range=K18:M29) · 盛绽与蔓舞均看普攻 |
| 1603 [椿](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1603?section=skills) · 白发追击 | 100/100 | 60/30 | 0/0 | 0/0 | 9 | 40/0/0/7 | 330 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1586634285#gid=1586634285&range=K18:M29) · 沿用普攻方向，白发追击次数待复核 |
| 1604 [湮灭漂泊者·男](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1604) · 湮灭站场 | 100/100 | 55/28 | 0/0 | 0/0 | 30 | 25/2/7/15 | 313 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=700274419#gid=700274419&range=K18:M29) · 两轮强化普攻，另查暗涌回能 |
| 1604 [湮灭漂泊者·男](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1604) · 湮灭速切 | 100/100 | 55/28 | 0/0 | 0/0 | 30 | 0/5/24/31 | 316 | [分段](#分段试算) · 二链重置或冷却已好，灭音按重击 |
| 1605 [湮灭漂泊者·女](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1605?section=skills) · 湮灭站场 | 100/100 | 55/28 | 0/0 | 0/0 | 30 | 25/2/7/15 | 313 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=700274419#gid=700274419&range=K18:M29) · 与男形态同窗口，六链暗涌暴击另列 |
| 1605 [湮灭漂泊者·女](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1605?section=skills) · 湮灭速切 | 100/100 | 55/28 | 0/0 | 0/0 | 30 | 0/5/24/31 | 316 | [分段](#分段试算) · 同一双技能窗口，不把鸣刃算普攻 |
| 1606 [洛可可](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1606?section=skills) · 聚怪接力 | 100/100 | 55/30 | 0/0 | 0/0 | 18 | 0/50/15/0 | 335 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1075985493#gid=1075985493&range=K18:M29) · 主要落地攻击按重击，团队加攻查暴击 50% 至 70% |
| 1607 [坎特蕾拉](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1607?section=skills) · 协同与声骸伤害 | 100/100 | 65/37 | 0/0 | 0/0 | 30 | 60/2/5/0 | 362 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1857893672#gid=1857893672&range=K18:M29) · 水母和解放直击按普攻，声骸触发另列 |
| 1608 [弗洛洛](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1608?section=skills) · 后台输出 | 100/100 | 60/30 | 0/0 | 0/0 | 0 | 4/0/35/0 | 325 | [循环](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1701265306#gid=1701265306&range=K18:M29) · 无共鸣能量需求，赫卡忒攻击不按共鸣技能 |
| 1610 [秧秧·玄翎](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1610?section=skills) · 湮灭效应输出 | 100/100 | 50/26 | 0/0 | 0/0 | 12 | 2/50/0/0 | 326 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L116) · 主要派生按重击，固定幻身补招排除 |

## 目录外的两个候选

[上游文件与版本记录](role-scoring-wuwa-updates.md#声骸权重的三个检查样例) · [安娜参考武器](role-scoring-wuwa-evidence-11-12.md#定权所用的参考武器) · [露希尔参考武器](role-scoring-wuwa-evidence-15-16.md#定权所用的参考武器)。两行仅用于后续收录核对，不计入本地 65 个形态。

| ID 形态 · 玩法 | 暴 / 伤 | 攻% / 固攻 | 生% / 固生 | 防% / 固防 | 效 | 普 / 重 / 技 / 解 | D | 取值依据 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| 1213 [安娜](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1213) · 普攻接力 | 100/100 | 65/35 | 0/0 | 0/0 | 30 | 40/0/3/15 | 340 | [预设](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L55) · 满资源派生偏普攻，保留接力条件 |
| 1513 [露希尔](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1513) · 治疗与接力 | 0/0 | 0/0 | 100/30 | 0/0 | 110 | 0/0/0/0 | 240 | [辅助](#治疗和护盾) · 按抛竿治疗，收杆准备与塑心组合另查 |

## 六种取值方法

**证据和选择分开记录。** 首列链接可核技能归类。末列说明主要的定值方法。共鸣效率和固定属性按下面各自的规则处理。表中有数值，表示给这个玩法选了可复算的参照。它能否代表不同配队，仍取决于触发条件和动作次数。

| 表中标记 | 本地行数 | 定值办法 | 适用边界 |
|---|---:|---|---|
| 双样本 | 4 | 长离、珂莱塔、今汐、忌炎分别用[两组试算](role-scoring-wuwa-weight-audit.md#直接输出与治疗的分项试算)，各自以满档双暴平均收益为 100，再平均两组结果 | 沿用已有精算与取整。两组引用的资料有交集 |
| 循环 | 30 | 用 25 页 Maygi 公开个人输出估计，将单项折算到统一参照。由同一页推及同形态的不同打法时保留条件 | 只采纳适用的输出属性。主力生命倍率的卡提希娅排除少量攻击变化，气动漂泊者副输出不计生命 |
| 分段 | 14 | 明确动作和命中次数，按[下表](#分段试算)重算四类增伤，使用同形态的主属性参照 | 只衡量所列直伤。没有给固定层数、队友效果或操作成功率打分 |
| 单招 | 2 | 莫宁的临界协议、守岸人的洞悉分别计算暴击上限与必暴条件 | 用该招代表速切补伤或强化变奏，只向对应招式解释 |
| 辅助 | 12 | 用治疗或护盾所读取的百分比属性作 100，固定值按面板增量换算。效率单列优先级 | 只说明该目标下的三项副词条。增益触发与溢出仍要看整套 |
| 预设 | 25 | 用项目旧系数和对应 EVC 预设各占一半，统一为满档相对值。目录外另有安娜一行用上游参数与 EVC，露希尔按辅助算 | 两个项目不能视为两份独立实测。保留明确取值以供核对，优先复核会改变排序的情形 |

### 输出项怎样换算

**双样本**　按[长离](role-scoring-wuwa-changli.md#2-从单条收益到品质权重)、[珂莱塔](role-scoring-wuwa-evidence-11-12.md#珂莱塔远程爆发的独立试算)、[今汐和忌炎](role-scoring-wuwa-evidence-13-14.md#忌炎与今汐的满档单条收益试算)已有两组样本，以每组双暴平均收益为分母。用原始数据先算后取整。补齐小项时，珂莱塔普攻约 0.74 取 1，今汐普攻约 1.24 取 1，忌炎普攻约 0.07 取 0。此处的 0 也可能来自取整。

**循环**　统一假设暴击率 70%、面板暴伤 240%，只给定标用，不要求玩家达到。暴击期望乘数为 `1 + 0.70 × (2.40 − 1) = 1.98`。多 10.5 个百分点暴击或 21 个百分点暴伤都增加 0.147，故基准收益 `G = 0.147 / 1.98 ≈ 7.42424%`。普通输出的双暴各取 100。单页其他属性取 `100 × M 列变化 × 满档值 / L 列档值 / G`。同类数值用相同单位。只统一分母，没有模拟把整队换到新面板后的结果。

例如[吟霖](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=509468229#gid=509468229&range=K18:M29)样本里暴击、暴伤两条分别折到自身均值的约 7.7 和 192.3，用这个均值会让其他项也受极端面板影响。技能增伤 8.6% 对应的变化为 1.857557%，满档换算为 `100 × 1.857557 / 7.42424 × 11.6 / 8.6 ≈ 33.75`，取 35。攻击百分比同理约 52.31，取 50。该页不能证明玩家自己的暴击副项只值 7.7。

**预设**　来源一用[项目内置快照](../src/game_assistant/assessment-defaults-wuwa.json)，每单位系数乘对应满档，再除以标准满档暴伤的旧贡献 21、乘 100。来源二用 [EVC 满档模式的相对值](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L8-L49)乘 100，角色行见表格末列。仅对输出的攻击、生命、防御百分比和四类增伤求平均。双暴按统一参照，固定值重新计算。效率不对 EVC 的循环目标或重要度做平均。

- [洛瑟菈的两套基础参数](role-scoring-wuwa-echo.md#第-46-轮-哪些玩法需要分开核对)分别取霜渐和声骸模态，不加羽落变体。霜渐的普攻为 `(0.90 × 11.6 / 21 × 100 + 37.5) / 2 ≈ 43.61`，取 45。声骸模态为 `(0.20 × 11.6 / 21 × 100 + 7.5) / 2 ≈ 9.27`，取 9。共鸣技能 4 或 7 对应一般技能段的估值，声骸技能段不算在内。
- 景燃取千般渡对应的专武预设。攻击为 `(19.33 + 39) / 2 ≈ 29.17`，生命为 `(55.24 + 55) / 2 ≈ 55.12`，分别取 30 和 55。生命接近 50000 或三链窗口内，转化和命火收益要另查。不要用另一套预设的生命 92 偷换已选参照。
- 锁暝的同奏与站场、秋水的输出与接力分别对准 EVC 对应行。爱弥斯的两个模态在四类直伤取值相同。心只给本人直伤计分。安娜的来源一取[上游独立文件](https://cnb.cool/loping151/XutheringWavesUID-Resources/-/git/raw/eb3949440ed6d16b6426c03da28f373f7e3db864/XutheringWavesUID/resource/map/character/1213/calc.json)，并保留目录外标记。

**取整**　双样本、循环、预设的普通输出项，原值在 10 及以上取最接近的 5 的倍数，其余取最近整数。恰好居中时向上取。小于 0.5 可归零。分段、单招、固定值和效率使用最近整数。权重定值时取整一次，此后所有分数都使用表中整数。

**凌阳的例外**　[公开循环 M26](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=840975478#gid=840975478&range=K23:M26)为 0，但[解放 10 级与伤害标签](https://wuthering.wiki/cn/character_1104.html)单次直击有 397.62% 攻击倍率。该循环不足以认定解放增伤对所有打法无效。单独对这一格用旧表 12.15 和 [EVC 的 5](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L84)平均取 9，最高五项不变。解放持续时间内的行狮攻击仍按实际类别算。


### 固定值看基础属性

同一属性下，固定项的权重取 `百分比项权重 × 满档固定值 / (基础值 × 满档百分比)`，百分比先转小数。攻击基础值为角色和参考武器的 90 级基础攻击之和。生命、防御只取角色基础值。没有该属性的收益时两格都填 0，不做除法。四个双样本沿用各自的固定攻击双样本结果，其中今汐和忌炎按上面的 5 点刻度取 35。不能把不同武器的攻击加到生命或防御里。

| 例子 | 计算 | 结果与用途 |
|---|---|---|
| 1102 散华 | `60 × 60 / ((275 + 587) × 0.116)` | 36，按千古洑流折算 |
| 1307 卜灵 | `100 × 60 / ((225 + 337) × 0.116)` | 92，奇幻变奏的基础攻击较低，固定攻击接近攻击百分比 |
| 1505 守岸人治疗 | `100 × 580 / (16712 × 0.116)` | 30，只看最大生命增量 |
| 1303 渊武 | `76 × 70 / (1637 × 0.147)` | 22，防御型不借用攻击比例 |
| 1212 景燃 | `30 × 60 / ((312 + 412) × 0.116)` 和 `55 × 580 / (15375 × 0.116)` | 21 和 18。生命转来的额外攻击不进基础值，分段取整仍待核 |

## 分段试算

在同一角色的短窗口里，取 10 级显示倍率、单目标和表中次数。冻结其他乘数，先把各段的同区加成乘数都设为 2.60，方便隔离动作归类与次数的影响。主属性若只有一个线性来源，在没有其他参考时也以总值为基础的 2.60 倍举例。这两个 2.60 都是讨论用输入，不代表实战面板。增伤覆盖全部直伤时，一条满档的参照权重为 `100 × 0.116 / 2.60 / G ≈ 60.0942`。某类权重等于此值乘该类倍率和占本窗口倍率总和的比例，逐项取最近整数。桃祈兼顾护盾另乘 0.70。这里只给增伤定相对大小，没有将整个玩法解释成一次攻击。

同一人的百分比属性尽量沿用其输出参照。安可取 50，衍射与湮灭漂泊者、菲比均取 55，丹瑾取 60，沿用各自公开循环的攻击项。导电漂泊者用满档 11.6% 攻击，取 60。渊武用满档 14.7% 防御，按 `100 × 0.147 / 2.60 / G ≈ 76.15` 取 76。桃祈把防御定在 100，保留护盾优先。不同性别同一属性的漂泊者沿用同一窗口，各保留 ID。

| 参照窗口 | 普 / 重 / 技 / 解倍率和，单位为 % | 四类权重 | 次数与限制 |
|---|---|---|---|
| [安可速切](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1203) | 613.52 / 0 / 1205.32 / 773.73 | 14 / 0 / 28 / 18 | 胡闹前三段。热力羊咩加欢迎式 952.04，狂热一次 253.28。暴走之炎为 46.42 × 6 + 495.21。黑咩重击前已有 100 点失序值，未假设从零攒满 |
| [渊武挂协同](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1303?section=skills) | 0 / 0 / 71.62 / 0 | 0 / 0 / 60 / 0 | 一次雷之楔 23.86，假设协同六次各 7.96。只评这些命中的个人直伤，不要求这一轮开解放 |
| 渊武个人补伤 | 0 / 0 / 131.27 / 349.92 | 0 / 0 / 16 / 44 | 前项再加引爆 59.65 和解放两击各 174.96。加入万壑雷或多次布楔时另核 |
| [导电漂泊者接力](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1309?section=skills) | 140.29 / 0 / 1612.98 / 1192.86 | 3 / 0 / 33 / 24 | 克敌一次，雷引 200.40，短按超负荷 1412.58，解放一次。雷引和克敌后电涌达到 120，队伍加攻不加分 |
| 导电漂泊者站场 | 140.29 / 0 / 3217.20 / 1192.86 | 2 / 0 / 42 / 16 | 超负荷改长按，另需 60 点协奏。增加地面七段 1484.91 和假设三次雷陨各 39.77。未模拟归枢、各属性加成和协奏周转 |
| [衍射漂泊者辅助](role-scoring-wuwa-evidence-15-16.md#衍射漂泊者--光噪升级与回声命中要分开) | 0 / 0 / 496.74 / 874.77 | 0 / 0 / 22 / 38 | 取一次旋音和一次回声，不计飞轮。多接一组时技能可反超。光噪施加与微光锁层不随直伤增加 |
| [菲比告解](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1506?section=skills) | 624.94 / 496.14 / 313.14 / 401.60 | 20 / 16 / 10 / 13 | 零链，告解后 60 点福音。环内两套夏弥尔之星各 312.47，两次星辉各 248.07。召环和传送两击 62.63 × 2 加显明告解 187.88，解放一次。不计后续光噪跳伤 |
| [桃祈兼补伤](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1601?section=skills) | 342.54 / 0 / 134.92 / 449.71 | 16 / 0 / 6 / 20 | 已有三点刚柔化势，御反之隙三段全中，另计共鸣技能和解放各一次，按防御倍率计。普攻增伤只影响伤害 |
| [丹瑾重击输出](role-scoring-wuwa-evidence-15-16.md#丹瑾--把解放和重击追击都计入) | 276.76 / 1431.48 / 1269.36 / 785.37 | 4 / 23 / 20 / 13 | [主输出手法](https://www.prydwen.gg/wuthering-waves/characters/danjin)中[普攻二、三段](https://wuthering.wiki/cn/character_1602.html)各两次。满彤华缭乱接纷落，两次赤华、一组朱蚀、两组烬灭和一次解放。未计烬灭后额外加成 |
| [湮灭漂泊者速切](role-scoring-wuwa-evidence-15-16.md#湮灭漂泊者--速切和站场有可查的不同动作) | 0 / 228.14 / 1165.08 / 1520.90 | 0 / 5 / 24 / 31 | [灭音一击](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1604)按重击。行刃、灭音、破命、解放。灭音前暗流已满，靠二链重置或等冷却恢复，另看准备普攻 |

**敏感度**　同一单招伤害占比下，把公共乘数从 2.60 改为 2.00 或 3.20，整条满档参照会从 60.09 变成 78.12 或 48.83，四类内部次序不变，却可能越过固定攻击。改变连段、命中和分类型增益时，次序也可能改变。用这张表能检验所选假设，不能替代完整配队循环。

**链数改变动作或倍率时**　[湮灭漂泊者二链](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1604)进入暗涌重置技能冷却。若本轮只计灭音、破命 592.50 和解放，四类参照改为 0 / 6 / 15 / 39，解放仍居首。[菲比告解一链和三链](https://www.prydwen.gg/wuthering-waves/characters/phoebe)的倍率变化会改次序。只将解放乘 1.90 时为 17 / 14 / 9 / 21，再把星辉乘 3.49 则为 11 / 30 / 5 / 13。两组均是敏感度检查。面板说明用「本行按零链告解，当前共鸣链会改变个人伤害侧重」，不静默重排品质权重。


## 治疗和护盾

**推荐取舍**　治疗、护盾玩法把直接影响治疗量或盾量的百分比属性记 100，固定值按相同面板增量计。满档效率在这里衡量玩法优先级，没有把一条效率换算成若干点治疗。三档由[现有攻略的主项与优先顺序](../src/game_assistant/qq/role_guides.json)、技能触发条件和所选职责决定。高档 110 也参考旧白芷、卜灵、维里奈的满档效率与主属性比值约 107%，没有把这个比例套给所有治疗。

| 效率权重 | 对应本地玩法 | 选择原因 |
|---:|---|---|
| 110 | 1110 穗穗、1209 莫宁治疗、1307 卜灵、1405 鉴心聚怪护盾、1503 维里奈、1505 守岸人治疗、1512 莉莉 | 先保证增益转化或主要解放循环。选择略高于主属性的一档。鉴心的效率用于聚怪，不提高一次盾量 |
| 80 | 1103 白芷、1106 釉瑚、1406 和 1408 气动漂泊者治疗 | 本次以治疗面板为先，同时保留每轮解放的价值。白芷看生命，另三行看攻击 |
| 40 | 1601 桃祈低投入护盾 | 主要任务是御反之隙起盾，盾量看防御。解放只补充循环，无需靠它起盾 |

**为什么同分仍要分角色。** 穗穗、守岸人、莉莉同为 16712 基础生命，治疗参照恰好都是效率 110、生命 100、固定生命 30。只看这三项时，满档贡献分别约 22.92、20.83、6.25 分。三项满档加任意两种其他合法副项就是 50。仍须分开检查增益。

- [穗穗](role-scoring-wuwa-evidence-11-12.md#哪些上限只对部分效果成立)要看芳菲信至少 400 或 600 点以及后续传递。两条分支均按相应条件检查 260% 效率。
- [守岸人](role-scoring-wuwa-evidence-15-16.md#守岸人-1505-的两种玩法)看星域阶段、生效时 250% 上限和解锁节点。例中常态 230% 加条件 10 个百分点是 240%，离该增益上限还差 10 个百分点。
- [莉莉](role-scoring-wuwa-evidence-15-16.md#三个会改变提示的例子)查斑白眠梦、同奏层数和声骸技能的受益对象。260% 对应转化上限。个人终结重击的双暴不进入这行治疗分。
- 目录外的[露希尔](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1513)也按效率 110、生命 100、固定生命 30 预估。图鉴 90 级生命 16712，抛竿的群体回复按生命计算。收杆准备与对应塑心同时满足时才检查队友加攻，解放自身的效率转化单列。形态和正式开放后的机制仍待确认。

**混合目标**　桃祈兼副输出仍让防御记 100，借旧表双暴相对普通输出的 70% 作为兼顾伤害的比例，只给双暴和四类增伤乘 0.70。治疗或护盾分与个人输出分不相加。布兰特的治疗和护盾按效率结算，另见下节。

## 单招与转化

### 莫宁与守岸人

[莫宁的临界协议](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1209?section=skills)按防御造成解放伤害。取零链、防御 3500、效率 240%、未计本招加成前暴击 25% 与暴伤 200%，同区加成乘数 2.00。按连续值估计，与实际整点结算可能有差异。临界协议获得 70 个百分点暴击、140 个百分点暴伤，所以本招暴击率 95%，暴伤 340%，期望乘数 `1 + 0.95 × 2.40 = 3.28`。满档暴伤增加期望乘数 `0.95 × 0.21 = 0.1995`，以此为 100。此处共通倍率和敌方乘区约去。

| 单独加一条 | 与 0.1995 比较的增量 | 权重 |
|---|---:|---:|
| 暴击率 | 到 100% 仅余 5 个百分点，`0.05 × 2.40 = 0.120` | 60 |
| 暴击伤害 | `0.95 × 0.21 = 0.1995` | 100 |
| 防御百分比 | `3.28 × 1356 × 0.147 / 3500 ≈ 0.18680` | 94 |
| 固定防御 | `3.28 × 70 / 3500 = 0.0656` | 33 |
| 效率 | 增至 252.4%，本招暴击封顶，暴伤 352.4%。`3.524 − 3.28 = 0.244` | 122 |
| 解放加成 | `3.28 × 0.116 / 2 = 0.19024` | 95 |

**为何效率能超过 100。** 在这个参考点，它同时提高本招暴击和暴伤。若从 260% 效率起算，该项转化已满，追加一条不会再提升这两个值。只对本招报告多出的暴击，不能外推到治疗或其他攻击。假设干涉标记的条件增伤未触发，团队收益也不重复计入。静态分只用上表，临界协议以外的动作仍待核。

[守岸人的洞悉](role-scoring-wuwa-evidence-15-16.md#守岸人-1505-的两种玩法)本身必暴。取生命 40000、暴伤 250%、同区加成乘数 1.40。以满档暴伤的 8.40% 相对收益记 100，解放约 98.6、生命百分比约 57.7、固定生命约 17.3，取 99、58、17。暴击率为 0。效率 65 是单独保留的循环参考，不由洞悉伤害推出。

### 布兰特与西格莉卡

- **布兰特站场**　取[效率 250% 的试算](role-scoring-wuwa-echo.md#布兰特与西格莉卡)，通常状态和燃焰状态各占一半作为参考，满档效率转 `12.4 × (12 + 20) / 2 = 198.4` 攻击。满档攻击百分比给 91.292 攻击，对应权重 35。效率为 `35 × 198.4 / 91.292 ≈ 76.06`，取 76。若全程只取通常或燃焰状态，按相同方法约为 57 或 95。起点进入 267.6% 以上时还要截掉超出 280% 的转化。
- **布兰特副输出与续航**　效率先取辅助优先档 110，保留个人输出取值。治疗、护盾和转攻击不重复加三笔。转攻击在 280% 封顶，超过后[治疗和盾量](role-scoring-wuwa-evidence-11-12.md#哪些上限只对部分效果成立)仍可能提高。
- **西格莉卡符文输出**　只取[语义共鸣已解锁的声骸技能直伤](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1412?section=skills)。假设已有 60 个百分点其他气动加成，语义的祝福叠六层后气动和声骸技能各加 `6 × 3 + 30 = 48` 个百分点。效率从 140% 到 152.4%，转化加成从 30 到 50 个百分点。原同区乘数 `1 + 0.60 + 0.48 + 0.48 + 0.30 = 2.86`，故 `100 × 0.20 / 2.86 / G ≈ 94.19`，取 94。没有把武器加深、忽防混入加成。若声骸技能只占该窗口八成，其他段不受益，同一假设会降至约 75。高于 150% 仅说明这项转化不再增长。

## 共鸣效率

**取值顺序**　先读所选玩法。特殊转化看上节，治疗或护盾看辅助表，其余明确调整见下。只落到一档，不叠加。未另列的输出玩法，暂以项目快照 `12.4 × 原效率单位系数 / 21 × 100` 取最近整数。例如长离取 18，珂莱塔取 12，今汐取 15，忌炎取 18，守岸人洞悉取 65。安娜用上游 0.5 得 30。保留这些相对次序是当前建议，尚未测出能量不足时一次漏放的统一损失。

| 形态与玩法 | 效率权重 | 取舍 |
|---|---:|---|
| 1109 两种模态、1303 今汐队挂协同、1608 弗洛洛 | 0 | 照片、只放雷之楔、不消耗共鸣能量的解放分别处理。洛瑟菈另查[羽落五件套](role-scoring-wuwa-echo.md#第-44-轮-超过上限时先查转化)能否触发，实际穿戴不切换品质表 |
| 1403 秋水低投入输出、气动接力 | 6、24 | 从旧表 0 改为偶尔开门和重视每轮开门两档。共鸣效率不直接增加协奏 |
| 1402 秧秧聚怪回能 | 40 | 该玩法重视本人解放聚怪，置于双暴和攻击之后。给接棒者的固定回能不因这项变多 |
| 1410 尤诺重击辅助、站场 | 24、12 | 参考[两种 EVC 条件](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L75-L76)，接力比站场多留一档。两行直伤暂共用月弓样本 |
| 1501、1502、1506 光噪辅助 | 30 | 给每轮解放施加光噪留较高循环优先级，个人输出另用 15、15、6。效率和解放增伤均不提高单次附加层数 |

**实际提示**　若有同队同手法的循环参照，先报还差多少。若只有技能转化上限，就写「距该效果上限还差多少」。只有兼容参考时才能判断能否循环。暴击亦按受益招式、链数和触发时间分列。奥古斯塔的超额转化、仇远和洛可可的团队增益上限不能当成本人通用暴击上限。

## 校验与待核证据

**已核对**　按 ID 和玩法逐行对齐[原技能表](role-scoring-wuwa-templates.md)的 86 行。仅 1109 一行拆两行。按本次金色副项上限，从本文重新读出整数，逐行枚举 13 选 5。未取玩家面板，未运行产品或 CI。

| 检查 | 结果 |
|---|---|
| 覆盖 | 本地 65 个形态、87 行、1131 个权重。另列 2 个形态后是 89 行、1157 个权重。男女漂泊者按相同属性对应玩法校对 |
| 分母与上下界 | 本地 111969 组，含目录外共 114543 组，最高和均等于对应 D，单件满档组合得分均在 0 至 50 内。检查的是属性类别组合，不是实际抽取概率 |
| 五项并列 | 炽霞、夏空、卡提希娅、清宵及两个衍射漂泊者的辅助行各有两种最高组合。每一组都可得 50。例如炽霞的效率和技能同为 30，不能只认可先列出的一个 |
| 只有三项计分 | 本地 12 行。每行另两格可在 10 个零权重项里任选两种，故有 45 种最高组合。标签可写「本玩法计 3 种副项」 |
| 效率是否必入最高组合 | 本地 63 行可以不带效率副项拿到满分，其中炽霞和两行衍射漂泊者辅助也可带效率并列满分。其余 24 行所有满分组合都包含效率。该统计不涉及主词条和武器 |
| [长离主线合成例](../tests/test_assessment_defaults.py#L105-L139) | 旧分 168.16，评级 A。旧权重只计副项 162.14。使用本表得到 39.21、37.34、24.07、50.00、11.10，合计 161.72。主项与面板见[展示样例](role-scoring-wuwa-echo.md#第-37-轮-整套品质与配装提示) |
| 纠错后复核 | 渊武两行已按 14.7% 防御换算为 76 / 22，分母 358 和 342。凌阳保留解放直击 9。丹瑾补计普攻二、三段各两次后，四类取 4 / 23 / 20 / 13，分母 320 |

**证据仍有限的地方**

1. **参考手法会改次序。** 先复核菲比的链数、湮灭漂泊者的冷却、洛瑟菈两种模态的实际出手数、安可第四段和景燃的命火覆盖。尤诺站场借用了接力队参照，椿白发借用了同角色输出样本，两者都没有第二套独立循环。
2. **次要攻击不一定是零收益。** 例如[丽贝卡的机枪](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1308?section=skills)明写按普攻，收尾大烟花另有 636.20% 倍率。单凭它在解放技能页不足以认定其伤害加成类别。当前解放 0 只表示这版预设没计，不能据此把带解放的声骸判废。类似情况要查逐段伤害标签。
3. **效率和增益存在条件。** 普通效率的权重是静态取舍。配队、武器、动作和敌人不同，实际缺口可能不同。直接转化的算例也只在给定的起点成立。不要用共鸣效率估计协奏回转速度。只有攻略线时标参考，缺少资料时标待核。
4. **新角色状态。** 1213 和 1513 等待本地目录与正式技能核对。尤其是露希尔，公开图鉴数值不应直接变成正式默认。后续更新按[角色资料维护流程](role-scoring-wuwa-updates.md)逐项核对。

## 公开循环换算记录

以下保留本轮计算中用到的 25 页循环参照及另一个只借攻击的丹瑾样本。链接指向当时的角色页，队伍来自 D2，姓名后的数字是共鸣链数。右列为本轮用统一 G 算出的相对值，展示至两位，取整时用原始精度。只列对应的主属性百分比和四类增伤。**查最终推荐数字用上方形态表。** 凌阳的解放已按技能证据单独处理。丹瑾手法从副输出换到满彤华主输出后，增伤改用分段计算。

| 形态及来源 | 参考队伍与链数 | 主属性 / 普 / 重 / 技 / 解 |
|---|---|---|
| [1102 散华](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1198903052#gid=1198903052&range=K18:M29) | 安可0、散华6、守岸人0 | 攻 60.25 / 6.08 / 10.93 / 18.25 / 22.69 |
| [1104 凌阳](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=840975478#gid=840975478&range=K18:M29) | 凌阳0、折枝0、守岸人0 | 攻 65.44 / 17.43 / 1.81 / 23.84 / 0.00 |
| [1105 折枝](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=632409544#gid=632409544&range=K18:M29) | 珂莱塔0、折枝0、守岸人0 | 攻 52.32 / 44.47 / 4.30 / 5.10 / 0.00 |
| [1203 安可](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1369561109#gid=1369561109&range=K18:M29) | 安可0、散华6、守岸人0 | 攻 49.21 / 31.48 / 0.00 / 7.94 / 5.48 |
| [1204 莫特斐](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=608861782#gid=608861782&range=K18:M29) | 忌炎0、莫特斐0、维里奈0 | 攻 61.86 / 9.22 / 2.01 / 7.65 / 33.37 |
| [1206 布兰特](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=960794840#gid=960794840&range=K18:M29) | 布兰特0、散华6、守岸人0 | 攻 33.08 / 62.74 / 0.00 / 1.05 / 4.24 |
| [1207 露帕](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1350583798#gid=1350583798&range=K18:M29) | 长离0、露帕0、布兰特0 | 攻 65.59 / 3.27 / 4.18 / 13.81 / 39.24 |
| [1301 卡卡罗](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=58441370#gid=58441370&range=K18:M29) | 卡卡罗0、吟霖0、守岸人0 | 攻 66.27 / 9.13 / 1.21 / 11.97 / 34.68 |
| [1302 吟霖](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=509468229#gid=509468229&range=K18:M29) | 相里要0、吟霖0、守岸人0 | 攻 52.31 / 4.93 / 8.94 / 33.75 / 16.21 |
| [1305 相里要](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1935614673#gid=1935614673&range=K18:M29) | 相里要0、吟霖0、守岸人0 | 攻 59.07 / 8.18 / 0.00 / 10.12 / 33.81 |
| [1306 奥古斯塔](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1552567799#gid=1552567799&range=K18:M29) | 奥古斯塔0、莫特斐6、守岸人0 | 攻 60.56 / 1.71 / 58.32 / 7.36 / 0.00 |
| [1402 秧秧](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=984411873#gid=984411873&range=K18:M29) | 长离0、秧秧6、守岸人0 | 攻 63.17 / 26.80 / 0.00 / 9.78 / 11.92 |
| [1406/1408 气动漂泊者](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=2025077039#gid=2025077039&range=K18:M29) | 忌炎0、夏空0、气动漂泊者1 | 攻 69.68 / 7.13 / 0.65 / 52.93 / 5.40 |
| [1407 夏空](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=618349993#gid=618349993&range=K18:M29) | 卡提希娅0、夏空0、气动漂泊者2 | 攻 78.12 / 20.17 / 10.54 / 2.73 / 18.53 |
| [1409 卡提希娅](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1480821149#gid=1480821149&range=K18:M29) | 卡提希娅0、夏空0、气动漂泊者2 | 生 44.87 / 35.79 / 0.00 / 4.36 / 13.99 |
| [1410 尤诺](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=985573906#gid=985573906&range=K18:M29) | 奥古斯塔0、尤诺0、守岸人0 | 攻 59.52 / 0.28 / 0.00 / 2.19 / 60.49 |
| [1501/1502 衍射漂泊者](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=438425572#gid=438425572&range=K18:M29) | 菲比0、衍射漂泊者6、守岸人0 | 攻 54.48 / 9.26 / 4.06 / 24.49 / 10.61 |
| [1504 灯灯](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=112732556#gid=112732556&range=K18:M29) | 珂莱塔0、灯灯0、守岸人0 | 攻 52.28 / 55.83 / 0.00 / 0.00 / 22.58 |
| [1506 菲比](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1423687555#gid=1423687555&range=K18:M29) | 菲比0、衍射漂泊者6、守岸人0 | 攻 55.59 / 9.81 / 27.25 / 0.91 / 10.17 |
| [1507 赞妮](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1048661202#gid=1048661202&range=K18:M29) | 赞妮0、菲比0、守岸人0 | 攻 61.86 / 0.59 / 48.55 / 4.48 / 8.24 |
| [1602 丹瑾](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1227843623#gid=1227843623&range=K18:M29) | 湮灭漂泊者6、丹瑾6、守岸人0 | 攻 59.90 / 5.91 / 20.97 / 23.58 / 16.44 |
| [1603 椿](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1586634285#gid=1586634285&range=K18:M29) | 椿0、洛可可0、守岸人0 | 攻 57.77 / 37.79 / 0.00 / 0.00 / 6.72 |
| [1604/1605 湮灭漂泊者](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=700274419#gid=700274419&range=K18:M29) | 湮灭漂泊者6、洛可可0、守岸人0 | 攻 57.41 / 25.25 / 1.64 / 7.45 / 13.81 |
| [1606 洛可可](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1075985493#gid=1075985493&range=K18:M29) | 椿0、洛可可0、守岸人0 | 攻 53.59 / 0.00 / 51.78 / 14.15 / 0.00 |
| [1607 坎特蕾拉](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1857893672#gid=1857893672&range=K18:M29) | 珂莱塔0、坎特蕾拉0、守岸人0 | 攻 64.67 / 58.35 / 1.53 / 5.01 / 0.00 |
| [1608 弗洛洛](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1701265306#gid=1701265306&range=K18:M29) | 弗洛洛0、坎特蕾拉0、洛可可0 | 攻 58.59 / 3.57 / 0.00 / 32.66 / 0.00 |
