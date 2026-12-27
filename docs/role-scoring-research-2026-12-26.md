# 游戏管家｜角色练度评分开源调研与样例复算

2026-12-26　·　鸣潮 / 异环 / 明日方舟：终末地　·　需求讨论稿

**建议把装备质量和养成进度分开显示。** 保留现有装备分，另列养成目标与差额。只有确认面板和规则足够时，才回答这套配置在指定条件下的战斗收益。三款游戏可以共用展示顺序，不必共用满分、评级或总公式。

最能说明问题的是异环。主线测试中的早雾，只有一张卡带和 5 格驱动，也能拿到 **148.74 / 200 · SSS**。保持词条和权重不变，假设套装 ID 有效，按两套工坊系评分规则重算，分别是 **148.7 / 350 · C** 和 **148.7 / 350 · B**。NTEUID 自带方案又是 **13 分 · B**。前三个成绩的差别主要在分母和评级，第四个连认可的词条都不同。输入补充假设、计算过程和限制见第 4 节。

## 1　先看哪些结论会改变设计

| 发现 | 对游戏管家的影响 | 证据 |
|---|---|---|
| 鸣潮有声骸 250 与面板 150 两种口径 | 不能用一个乘数换算。150 的完整优化核心未核实，不能当成已验证的综合养成公式 | [报告与分档](https://github.com/Loping151/XutheringWavesUID/blob/9bac5874b6f0d875842f0d8b7b22da4639f98c5c/XutheringWavesUID/utils/score.py#L109-L168)、[调用边界](https://github.com/Loping151/XutheringWavesUID/blob/9bac5874b6f0d875842f0d8b7b22da4639f98c5c/XutheringWavesUID/utils/calculate.py#L7-L49) |
| 异环可见的副词条可能尚未生效 | 单件筛选可看全部潜力。评价当前配置需要等级、解锁顺序与套装条件 | [等级过滤](https://github.com/tyql688/NTEUID/blob/1ef613a5876ac1885ed6ca35cc61abc300cf0f3c/NTEUID/scoring/providers/roll_value.py#L188-L209)、[异环信息站](https://www.ntestation.com/%E7%A9%BA%E5%B9%95) |
| 终末地展示层能读专精，当前解析链没有独立填入 | 不能把专精未知算作零，也不能把可能已含专精的技能等级再加一次 | [解析器](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/src/game_assistant/adapters/endfield/skland_parse.py#L165-L195)、[展示层](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/frontend/src/web/game/endfield/Loadout.vue#L12-L19) |
| 三个游戏均有可用的数学方法，未找到符合完整证据要求的通用训练评分模型 | 用可复算的公式与数据表出分。语言模型最多解释已经算出的事实 | 见第 6 节及附录 |
| 上游覆盖与旧权重质量是两件事 | 鸣潮、异环各有 3 个新增权重 ID。既有角色的映射权重对照未见差异 | 见第 2 节，未改动本地数据 |

**调研范围。** 本报告合并用户提供的 2026-12-25 报告（game_scoring_oss_research_2026_12_25.md）、上轮独立检索与本次复核。以 [游戏管家 81603dc](https://github.com/miyako-md/game-manage/tree/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c) 为准。附录收录 49 个外部仓库，含同源与排除项，逐项标注核验深度。另查配置、测试、社区攻略。只读核对，未运行第三方程序或项目测试，未访问游戏账号、个人模型或生产数据，未发送 QQ 消息。复算使用主线合成测试与明示假设。文中“能算”指已有足够公开规则或代码路径，不保证每个真实账号都有完整输入。

**证据怎么读。** 源码说明程序怎样计算，测试说明维护者预期什么，文档和攻略补充游戏规则。三者都不能替代实机验证。源码链接尽量绑定提交，工坊实时接口可能在检索后变化。项目日期与核验深度见附录。

## 2　主线现状和公开权重差异

### 2.1 已有评分能力

| 项目 | 鸣潮 | 异环 | 终末地 |
|---|---|---|---|
| 接口范围 | 声骸 | 卡带与驱动 | 暂未接入个人装备评分 |
| 默认分母 | 单件按 COST 归一为 50，整套参考 250 | 按已提供的卡带和驱动累加可达分 | 无 |
| 个人权重 | 可使用声骸模型，另有自定词条加权求和，后者无固定 250 | 可自定主副词条与参考规格 | 无 |
| 当前装备评分输入 | COST、主副身份、数值、单位、完整性 | 品质、面积、主项数值、四条副项及其 ID、单位 | 当前仅有养成与配装展示字段 |
| 评分时没有直接得到的上下文 | 完整战斗面板、队伍、触发条件、强化决策所需状态 | 装备等级、激活数、弧盘、队伍与战斗条件 | 专精独立值、词条语义映射、可靠的精锻与技能上限 |

这里区分**角色详情已有字段**和**送进评分器的字段**。例如异环解析器保存装备等级、套装属性和激活数，当前评分转换却不传等级与激活数。鸣潮详情有武器、技能、共鸣链、声骸等级和套装信息，装备配置不能自动代表完整的战斗环境。

依据为 [接口](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/src/game_assistant/assessment_routes.py)、[已装备转换](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/src/game_assistant/assessment_equipped.py#L37-L94)、[异环解析](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/src/game_assistant/adapters/neverness/parse.py#L187-L225)、[鸣潮详情](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/frontend/src/web/game/wuwa/RoleDetail.vue#L26-L62)、[核心计算](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/src/game_assistant/assessment.py#L168-L271) 和 [主线说明](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/docs/personal-assessment.md)。

### 2.2 本轮新增的公开数据核对

| 来源 | 主线快照 | 本轮公开目录 | 新增或额外 ID |
|---|---|---|---|
| 权重来自 XWUID（XutheringWavesUID） | 64，2026-10-31 | 67 份可读 calc.json | [1213 安娜](https://cnb.cool/loping151/XutheringWavesUID-Resources/-/git/raw/eb3949440ed6d16b6426c03da28f373f7e3db864/XutheringWavesUID/resource/map/character/1213/calc.json)、[1512 莉莉](https://cnb.cool/loping151/XutheringWavesUID-Resources/-/git/raw/eb3949440ed6d16b6426c03da28f373f7e3db864/XutheringWavesUID/resource/map/character/1512/calc.json)、[1513 露希尔](https://cnb.cool/loping151/XutheringWavesUID-Resources/-/git/raw/eb3949440ed6d16b6426c03da28f373f7e3db864/XutheringWavesUID/resource/map/character/1513/calc.json) |
| 权重配置来自：异环工坊 | 25，数据版 2026-10-28.1 | 公开接口返回 28 条 | 1074 Exe、1078 妮夏、1090 曳尔沐 |
| NteMeta 内置词条折算方案 | 主线不使用这套方案 | 29 个角色文件名 | 比本地 25 个多 1055、1074、1078、1090。文件数不保证都是有效方案 |

- **鸣潮。** 对照 [XWUID 当前目录](https://cnb.cool/loping151/XutheringWavesUID-Resources/-/git/raw/eb3949440ed6d16b6426c03da28f373f7e3db864/XutheringWavesUID/resource/map/CharId2Data.json)（提交 eb3949440ed6d16b6426c03da28f373f7e3db864）和 [本地转换规则](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/scripts/build_wuwa_default_weights.py#L57-L106)。原有 64 个 ID 的 COST 主词条及常用副词条，按游戏管家属性名、元素映射与技能权重展开后，未见值变化。另对 1205、1410、1413、1505 四份本地原始样例检查主副表、技能、最大组合与 score_max 六组字段，一致。未对全部 64 个逐一复算最大组合、分支条件或编译包。旧文档里 1512 缺权重的描述适用于旧快照。
- **异环。** 匿名读取[工坊公开接口](https://yh.zzzmap.com/api/open/game-character/weight-configs)，依照 [现有映射](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/scripts/build_nte_default_weights.py#L53-L94)，只对照当前目录能计入的主副项，含单 p / 双 p 的魂属性键转换。既有 25 个 ID 均一致。没有进行游戏账号查询。单独数了 [NteMeta 发布清单](https://cnb.cool/tyql688/NteMeta/-/releases/download/res-b772449bdcdc8ee4f1f3cba85e7ceb44b5a64bd9/manifest.json) 的角色文件，抽查早雾方案及通用档位，没有把两套资源合并。
- **范围。** 上述数字是权重目录覆盖量，不是游戏角色总数。新增 ID 仍需核实角色映射、元素、名称、模型上限和使用许可。未导入新权重，未覆盖个人配置。

## 3　鸣潮｜声骸品质、面板适配和强化决策

### 3.1 四种分数的含义

| 代表实现 | 算法与输入 | 适合回答 | 边界 |
|---|---|---|---|
| 游戏管家、旧 WWUID | 主副词条显示值乘各自权重，除以相应 COST 的理论最大值，再乘 50 | 对这个角色，这件声骸值多少分 | 角色模板、主词条和副词条共同影响结果。使用同一套模板才可直接比较 |
| WuWa Echo Lab | 副项分为 100 × Σ(数值 / 该项最高档 × 权重) / 最高五权重之和。主项另加，按 COST 可达总值定级 | 词条各自掷得好不好，优质词条是否适配角色 | 副项满分为 100，主副合计可以超过 100。纯档位均值也会把无用高档词条算进去 |
| XWUID 的 150 面板分 | 有推荐充能、备选 COST 布局、条件增益、乘区达成、边际收益和最优配置字段 | 面板离该模型的理想配置差在哪里 | 源码能确认参数和输出。无法由这些字段推导完整优化公式或保证与线上同分 |
| HMSDido / EVC | 前者从整套副词条中扣除超出暴击阈值的部分。后者把当前充能与目标差额带入实际值和潜力的估算 | 同一件在不同配装下还有多少价值 | 阈值与玩法有关。EVC 的分母也随情况调整，不能简化成统一超额扣分 |

**50/250 的证据。** [旧 WWUID 算法](https://github.com/Celec7/WutheringWavesUID/blob/1d693a2df0f940824cb34e102cec1cf3b381e70f/WutheringWavesUID/utils/calculate.py#L52-L144) 和 [满分生成器](https://github.com/Celec7/WutheringWavesUID/blob/1d693a2df0f940824cb34e102cec1cf3b381e70f/WutheringWavesUID/utils/map/calc_score_script.py#L198-L254) 都区分主副项。当前 [XWUID 接口](https://github.com/Loping151/XutheringWavesUID/blob/9bac5874b6f0d875842f0d8b7b22da4639f98c5c/XutheringWavesUID/utils/calculate.py#L7-L49) 将实际评分交给 waves_build。附件中只写副词条的公式不能代表游戏管家。游戏管家按件四舍五入至两位再相加，旧 WWUID 向下截断。理论上限取模板组合，不能向用户承诺所有非标准手填数据都被强制卡在 50。

**150 的证据。** 附件引用 ea9dba3，本次版本 9bac587。两份 utils/score.py 文本一致。[旧提交](https://github.com/Loping151/XutheringWavesUID/blob/ea9dba36a486e9dd07e622d534a9cb1263870a3c/XutheringWavesUID/utils/score.py)与[本次参数定义](https://github.com/Loping151/XutheringWavesUID/blob/9bac5874b6f0d875842f0d8b7b22da4639f98c5c/XutheringWavesUID/utils/score.py#L27-L93)都提供 43311、44111 两种构造器。只有提供备选布局时才比较，默认推荐充能 120，默认锚点是目标减 10、目标加 5。角色可覆盖参数，技能权重还能随共鸣链变化。[输出与等级](https://github.com/Loping151/XutheringWavesUID/blob/9bac5874b6f0d875842f0d8b7b22da4639f98c5c/XutheringWavesUID/utils/score.py#L109-L168)按 125 / 115 / 105 / 90 / 72 划为 SSS / SS / S / A / B，以下 C。它没有证明等级、武器、技能、链按固定比例相加。**不能把 250 分乘 0.6 当成该分。**

### 3.2 用主线的长离样例复算

[长离 1205 合成测试](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/tests/test_assessment_defaults.py#L125-L139)给出 43311 五件声骸。第一件主项为 22 × 0.5 + 150 × 0.025 = 14.75。副项为 8.1 × 2 + 16.2 + 10.1 × 1.1 + 9.4 × 1.1 × 0.6 + 40 × 0.1 = 53.714。

| 项目 | 数值 | 可以说什么 |
|---|---:|---|
| 第一件 COST 4 | (14.75 + 53.714) / 83.166 × 50 = 41.16 | 主项折到 50 分刻度贡献约 8.87，副项约 32.29 |
| 其余四件 | 39.94、27.38、50.00、9.68 | 同为 COST 1 的最后两件可以相差 40.32 分 |
| 整套 | 168.16 / 250，A | 主线等级线从 B 到 SSS 分别为 120、150、175、195、210 |
| 距下档 | 175 − 168.16 = 6.84 | 只换最后一件，其余不变且同模型可比时，新件至少要 16.52。不能据此声称提高了 6.84% 伤害 |

把第一件主项移出分子但保留旧分母，会得到 32.29。它只是**副项对旧分的贡献**。若要做纯副项质量，应同时更换分母。上轮对话举例和附件里的假设权重均不作为长离的真实配置。

### 3.3 属性溢出为什么可能翻转排序

复算附件的虚构输出角色。比较前已有暴击 71.3%，副项最多再有效 28.7 个百分点。假定充能补 20 个百分点后收益为零，五件副项参考总值 364。这里刻意沿用同一分母，仅作灵敏度分析。

| 方案 | 静态原始值 | 扣除示意 | 静态折算 | 考虑阈值后 |
|---|---:|---|---:|---:|
| A 高暴击、高充能 | 196 | 暴击 11.8 × 2，充能 30 × 0.8 | 134.62 | 101.92 |
| B 接近阈值 | 175 | 无 | 120.19 | 120.19 |

算术成立，排序由 A 领先变为 B 领先。但这是假定的副项模型。若提高目标充能、改变武器或队友，结论可能变化。静态权重若已计充能价值，不能再叠加另一套重复惩罚。要输出“该件换上后”的收益，应先移除旧件贡献，重算整套可触发的增益，再作差。角色详情若已经包含现有声骸，不能把整套词条再加一次。

来源为 [Echo Lab 评分](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/engine/score.ts)、[测试](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/engine/score.test.ts)、[暴击超额处理](https://github.com/HMSDido/mingchao_echo_scorer/blob/ba183c533ac382824f646e09ee0835eb381b51bc/lib/domain/score_calculator.dart#L174-L199)、[EVC 实际值与潜力](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L223-L298) 和 [净充能处理](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L314-L344)。EVC 针对部分角色还设容差，本次没有独立复现附件引用的珂莱塔三个结果。

### 3.4 “值得继续强化吗”和“战斗中提高多少”需要不同数据

- **达标概率。** [Flutter 实现](https://github.com/HMSDido/mingchao_echo_scorer/blob/ba183c533ac382824f646e09ee0835eb381b51bc/lib/domain/probability_calculator.dart#L21-L55)假定从剩余类型中等概率不放回选择，再按各自档位分布计算。假设 13 种副项已开 3 种，仍缺某 1 种，余下 2 次必开且只看类型，命中概率为 2/10 = 20%。若两种指定词条都缺且都要命中，概率变成 1/45 ≈ 2.22%。这是模型假设下的条件概率，不能宣称官方概率。已揭示数量、剩余机会或分布未知时不报数。
- **继续还是放弃。** [策略计算器依赖](https://github.com/2-07665/ww-echo-policy-calculator/blob/9d4f6016229c8f626f3eef0c81bda62970d731a9/crates/echo_app/Cargo.toml#L7)指向独立的 [echo-policy 求解库](https://github.com/2-07665/echo-policy/blob/72ec29f7346640ba3d660eb9fb48dc82bfa0d9b9/docs/guide.md#L17-L37)。它把重开、继续、锁条和重抽的成本放在同一个目标下，求每获得一件达标成品的最低期望消耗。相同的 20% 成功率，资源预算和替代胚子成本不同，决策也可能不同。[随机模拟脚本](https://github.com/eight04/wuwa_echo_score/blob/4ed8b24748723dae36ba9d4e9d4f53a687bb701d/wuwa_echo_score_pr.py#L61-L122)得到的百分位来自模拟分布，不能写成击败了多少玩家。
- **伤害、治疗与护盾。** Wuthering Tools 的 [公式包说明](https://github.com/ryanbenson/wuthering-waves-optimizer/blob/3f0ba84fa68385f545011fa40c25f399db400dae/packages/formulas/README.md#L38-L52)明确排除了角色、武器、声骸、增益数据和最终面板聚合。[底层计算](https://github.com/ryanbenson/wuthering-waves-optimizer/blob/3f0ba84fa68385f545011fa40c25f399db400dae/packages/formulas/src/index.ts#L33-L130)与 [上层角色上下文](https://github.com/ryanbenson/wuthering-waves-optimizer/blob/3f0ba84fa68385f545011fa40c25f399db400dae/src/calculator/buildCharacterContext.ts#L1-L48)分工不同。接入前还需技能倍率、敌人条件、套装触发、武器被动、队友和循环。包对缺失数值有默认处理，游戏管家应先检查必要输入，避免把未知显示成零。

## 4　异环｜同一套装备为什么能从 SSS 变成 C

### 4.1 五种口径逐项核对

设 D 为角色可计入的四个最高正副权重之和，W 为这件装备认可的副权重和，q 为品质系数，a 为驱动面积，m 为当前卡带主项权重，M 为该角色最高主项权重。工坊系橙、紫、蓝的 q 依次为 1、0.8、0.6。

| 评分口径 | 卡带 | 驱动 | 整套 / 评级 |
|---|---|---|---|
| 游戏管家当前权重分 | 50m × 主项当前值 / 满级参考值 + 100qW/D | 10aqW/D | 每张卡带计 100 + 50M，每块计 10a，再按总分/总上限评级 |
| jiabaili | q × (50m + 100W/D) | 10aqW/D | 单件封顶，整套上限 350，舍入到一位后用固定线 |
| yuye | 正常单卡带下主、副项与上行同形 | 同上，驱动合计封顶 200 | 最高 350，**评级除以 280** 后查表，评级在显示舍入前 |
| NTEUID 自带 roll_value | 符合推荐名单的百分比主项及已解锁推荐副项，逐个换成标准单位 | 同样先筛选；平值主项不计 | 总分向上取整到整数。评级另用角色配置的上限 |
| Apen NTE Optimizer | 分主副项，先算有效增量再除参考值乘权重 | 结合面积、当前属性及软硬上限 | 衡量对策略的适配度。分值不适合直接跨角色排行 |

当前游戏管家的 25 个默认配置的 M 全是 1，且每个至少有四个正副权重。**恰好一张卡带加 20 格驱动**时，参考分母才与常见 350 一致。主项权重不同的个人模型、缺件及未装满状态都可能例外。紫卡主项若其当前数值已体现品质，不应再给该项乘一次 q。

[游戏管家上限和分档](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/src/game_assistant/assessment.py#L103-L122)、[词条计算](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/src/game_assistant/assessment_nte_math.py#L154-L225)、[jiabaili](https://github.com/jiabaili-qwq/NTE-score-jiabaili/blob/b6bf6d965753b7d420a11e5e63f9c023f6cfd812/__init__.py#L443-L509)、[yuye](https://github.com/lingweiliang2510579032/NTE-score-yuye/blob/d81583c65d323daebe3df3d21730695eec4b30d0/__init__.py#L348-L434)、[NTEUID](https://github.com/tyql688/NTEUID/blob/1ef613a5876ac1885ed6ca35cc61abc300cf0f3c/NTEUID/scoring/providers/roll_value.py#L159-L237)、[Apen](https://github.com/Apen/nte-optimizer/blob/8ffffd3a7aad13ae70c9e6652a6b9850449c3420/internal/scoring/scorer.go#L92-L173)。

### 4.2 早雾 1003 实例，可手算

**先说明输入。** [主线合成样例](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/tests/test_assessment_nte_equipped.py#L20-L41)给一张橙色卡带，主项暴伤 60%，一块橙色 3 格驱动和一块紫色 2 格驱动。三件均为 20 级，副项都写成暴击 5.4%、暴伤 10.8%、攻击 4.5%、固定防御 20。这些重复数值用于测试，未按真实装备规格生成。原样例没有 suit.id，三个 NTEUID 评分器都要求它存在，缺少该字段时不能得到下面的外部成绩。为隔离算法差别，以下假定有效套装 ID、字段名与形状已转换，两个外置包固定使用相同的游戏管家工坊快照，不声称实际执行过外部程序。

**第一步，固定权重。** 工坊权重 D = 1 + 1 + 1 + 0.8 = 3.8，W = 1 + 1 + 0.7 + 0 = 2.7，暴伤主项 m = 0.9。卡带 45 + 100 × 2.7/3.8 ≈ 116.05，橙驱动约 21.32，紫驱动约 11.37。精确合计约 148.73684。

| 口径 | 结果 | 复算理由 |
|---|---|---|
| 游戏管家 | **148.74 / 200 · SSS** | 150 + 30 + 20 = 200，约 74.37%，达到 70% 线。与[测试断言](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/tests/test_assessment_nte_equipped.py#L92-L100)一致 |
| jiabaili | **148.7 / 350 · C** | 140 至不足 160 为 C，见[总分分档](https://github.com/jiabaili-qwq/NTE-score-jiabaili/blob/b6bf6d965753b7d420a11e5e63f9c023f6cfd812/__init__.py#L69-L82) |
| yuye | **148.7 / 350 · B** | 148.73684 / 280 ≈ 53.12%，落在 38% 至不足 55%，见[分档](https://github.com/lingweiliang2510579032/NTE-score-yuye/blob/d81583c65d323daebe3df3d21730695eec4b30d0/__init__.py#L34-L56)与[比较函数](https://github.com/lingweiliang2510579032/NTE-score-yuye/blob/d81583c65d323daebe3df3d21730695eec4b30d0/__init__.py#L283-L288) |
| NTEUID 内置 | **13 分 · B** | 按本次 NteMeta 规则，评级参考上限 126。13/126 ≈ 10.32%。不是 13/350 |

**第二步，换成词条折算。** 读取 [早雾角色方案](https://cnb.cool/tyql688/NteMeta/-/git/raw/b772449bdcdc8ee4f1f3cba85e7ceb44b5a64bd9/scoring/chars/1003.json)、[标准词条数值](https://cnb.cool/tyql688/NteMeta/-/git/raw/b772449bdcdc8ee4f1f3cba85e7ceb44b5a64bd9/scoring/attributes.json)、[评级表](https://cnb.cool/tyql688/NteMeta/-/git/raw/b772449bdcdc8ee4f1f3cba85e7ceb44b5a64bd9/scoring/grades.json)。这份方案推荐的卡带主项不含暴伤，副项名单只命中样例中的攻击百分比。每件贡献 0.045 / 0.0125 = 3.6 个标准单位。三件原始合计 10.8，参考分 84，向上取整得到 ceil(10.8 × 100 / 84) = 13。S、A、B 的起线为上限的 80%、60%、0%。同一项目的单件等级用单件原始值除以该类单件上限，不能靠相加单件显示值还原整套等级。

**结论。** 早雾的装备在工坊模型里吃到双暴权重，在这份 NteMeta 方案里双暴都没计入。这是角色培养方向分歧。换算到百分制消除不了它。最有用的展示是把“对谁有效、按哪个模板、覆盖多少装备”写在分数旁边。

### 4.3 副词条可见、解锁、匹配是三件事

附件用同面积、同品质的驱动随机出现不同档位来解释排序翻转。它的算术可以展示数学现象，但有多份相反机制证据。[异环信息站的空幕说明](https://www.ntestation.com/%E7%A9%BA%E5%B9%95)、[Prydwen 机制说明](https://www.prydwen.gg/neverness-to-everness/guides/modules-generic)及 [优化器文档](https://github.com/Apen/nte-optimizer/blob/8ffffd3a7aad13ae70c9e6652a6b9850449c3420/docs/optimization.md#L87-L108)、[每格等值测试](https://github.com/Apen/nte-optimizer/blob/8ffffd3a7aad13ae70c9e6652a6b9850449c3420/internal/scoring/scorer_test.go#L36-L54)都支持同规格副项固定、驱动数值受面积影响。不要把面积导致的差异再评一次“运气档位”。攻略属于社区资料，尚未用真实账号独立验证版本和字段排序。

| 同一 4 格橙驱动，假设四条等权、全部可见 | 0 级 | 5 级 | 10 级 | 15 级 | 20 级 |
|---|---:|---:|---:|---:|---:|
| 现有游戏管家副项潜力分，四条均完整 | 40 | 40 | 40 | 40 | 40 |
| 已生效条数，按 NTEUID 顺序规则 | 0 | 1 | 2 | 3 | 4 |
| 把已生效项代入相同权重公式的示意分 | 0 | 10 | 20 | 30 | 40 |

最后一行是**设计示意**，没有复刻 NTEUID 的分值。[NTEUID](https://github.com/tyql688/NTEUID/blob/1ef613a5876ac1885ed6ca35cc61abc300cf0f3c/NTEUID/scoring/providers/roll_value.py#L194-L201)只算序号小于等级整除 5 的副项，[jiabaili](https://github.com/jiabaili-qwq/NTE-score-jiabaili/blob/b6bf6d965753b7d420a11e5e63f9c023f6cfd812/__init__.py#L466-L501)与 [yuye](https://github.com/lingweiliang2510579032/NTE-score-yuye/blob/d81583c65d323daebe3df3d21730695eec4b30d0/__init__.py#L378-L424)虽计算了解锁数，求和时都在看非空副项。[Apen](https://github.com/Apen/nte-optimizer/blob/8ffffd3a7aad13ae70c9e6652a6b9850449c3420/internal/nte/module.go#L42-L54)只明确排除 0 级驱动，其[测试](https://github.com/Apen/nte-optimizer/blob/8ffffd3a7aad13ae70c9e6652a6b9850449c3420/internal/nte/module_activation_test.go#L8-L14)把 1 级标为激活，文档明确没有推断中间等级，也没有同样处理卡带。不能把 Apen 当成逐级解锁的独立证据。

**建议。** 如果只知道等级而不能证明返回顺序，先显示“已解锁 2/4”，不要武断标出哪两条生效。如果连等级也没有，只给权重潜力，不补 0 级。驱动上限与满盘覆盖分开呈现。若快照只返回了 5 格，可以说“已读取 5 格”，不能断言玩家漏装 15 格。

### 4.4 套装和动态权重

- [Drive Calculator](https://github.com/NTE-tools/NTE-Drive-Calculator/blob/19a32a5aebef956deeb993bf16db2a93d60a47ca/src/domain/equipment/properties/loadout_suit_activation.py#L12-L42)使用卡带与匹配的不同形状判断 2/4 件门槛。[常驻与条件表](https://github.com/NTE-tools/NTE-Drive-Calculator/blob/19a32a5aebef956deeb993bf16db2a93d60a47ca/docs/reference/equipment-suit-permanent.md#L1-L14)还区分激活后常驻和战斗中额外触发。游戏管家有 activation_count 和描述，优先据来源显示档位，在触发证据缺失时不报额外伤害。
- [Apen 软硬上限测试](https://github.com/Apen/nte-optimizer/blob/8ffffd3a7aad13ae70c9e6652a6b9850449c3420/internal/scoring/scorer_test.go#L56-L72)以当前 85%、软线 90%、硬线 100%、增加 20 个百分点、超软线按 25% 为例，得到有效增量 5 + 10 × 0.25 = 7.5 个百分点。按 10 个百分点为一单位，得 0.75。这是测试参数，不能沿用为角色推荐值。源码还把折减系数 0 解释为默认 0.25。
- [Rust 基础分接口](https://github.com/NTE-tools/NTE-Drive-Calculator/blob/19a32a5aebef956deeb993bf16db2a93d60a47ca/docs/integrations.md#L257-L269)与[独立 C++20 反事实组件](https://github.com/NTE-tools/NTE-Drive-Calculator/blob/19a32a5aebef956deeb993bf16db2a93d60a47ca/native/counterfactual-core/README.md#L1-L15)不能混称同一个引擎。后者自述尚未由生产 Python 入口调用；仅凭目录无法证明所有复盘能力已启用。[四种完整性状态](https://github.com/NTE-tools/NTE-Drive-Calculator/blob/19a32a5aebef956deeb993bf16db2a93d60a47ca/docs/architecture.md#L893-L898)描述的是逐击反事实量化。可借用区分未知和不适用的思路，不应推断所有装备接口都已有同样保障。

## 5　终末地｜先确认目标、技能和基质分别能算什么

### 5.1 从数据源到角色卡

| 项目 | 已核实的输入 | 能展示的判断 | 证据缺口 |
|---|---|---|---|
| 干员 | 等级、精英阶段、潜能、职业等 | 当前阶段、离用户目标的差距 | 满级和当前阶段上限要分开；未核全角色上限与版本差异 |
| 武器 | ID、等级、突破、精炼、稀有度 | 等级与突破进度，重复投入单列 | 要另证武器技能和上限，干员潜能不能代替武器潜能 |
| 技能 | 按技能 ID 取 userSkills.level | 已知技能等级、目标差额 | 主线 parse_operator 没有单独写 mastery。不能根据模拟样例认定来源会给，也不能将 12 级再加 3 |
| 基质 | 名称及各项 name、cost | 显示读到的词条。若有可信武器映射可判语义匹配 | 解析没有保存每条的稳定类型 ID；cost 是原始数值，尚不能确认等于有效技能等级 |
| 装备 | 部位、名称、等级、稀有度等 | 已知装备、缺失或未知部位 | 不能据名称和等级还原全部精锻、词条增益与特定技能效果 |

[本地解析路径](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/src/game_assistant/adapters/endfield/skland_parse.py#L165-L195)、[QQ 展示](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/frontend/src/qq-sheet/role-sheet.js#L103-L119)、[网页模拟数据](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/frontend/src/web/test-utils/fake-endfield.js#L94)。作为独立交叉参考，[EndUID 技能结构](https://github.com/Loping151/EndUID/blob/79134b3b657572adf78a0ac96b11b06f2e419576/EndUID/utils/api/model.py#L152-L154)使用 level 与 unlockTs，[武器和基质结构](https://github.com/Loping151/EndUID/blob/79134b3b657572adf78a0ac96b11b06f2e419576/EndUID/utils/api/model.py#L219-L240)也不能证明本地 cost 的含义。[国际服 SKPORT 文档](https://github.com/AixLnyt/skport-api-docs/blob/54fd90ccca6b2e1de4fc9827b4bc3aaf35872cd6/README.md#L242)列出 level 和 maxLevel，不能把国际服字段视作国内接口保证。

### 5.2 佩丽卡的可复算例子

[本地合成测试](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/tests/test_endfield_skland.py#L410-L428)中佩丽卡 80 级、武器 60 级、战技 8 级，基质有一项意志，原始 cost 为 3。假定用户选择的**阶段目标**是干员 80、武器 80、战技 9，且该阶段允许达到。以下目标只是演示。

| 目标 | 可说明的结果 | 不应推导的结果 |
|---|---|---|
| 干员 80 / 80 | 此项目标已达成 | 角色整体已经满练 |
| 武器 60 / 80 | 距目标 20 级 | 一定还缺 25% 的材料 |
| 战技 8 / 9 | 距目标 1 级 | 一定未专精，或必定优先于武器 |
| 基质仅读到一项 | 已读到意志，无法核定与武器的契合度 | 1/3 匹配、+3 有效等级、剩余项必然是空 |

这组数据只能得出“3 项已确认目标中，1 项达成”。若要把它变成资源投入完成度，必须有各阶段经验、材料与突破成本。如果目标改为精英阶段的极限，80 也可能不再达标。[Endfield Toolbox 阶段表](https://github.com/eclairtle/EndfieldToolbox/blob/dfb4a1561053f6bba5fc912891467a5ed878252c/src/lib/build/progression.ts#L4-L27)中第 3 阶段上限 80，第 4 阶段为 90。这里引用其模型来说明差异，不把它定为所有干员的产品常量。

### 5.3 基质匹配与装备收益

[基质识别器](https://github.com/Logical-Byte/endfield-essence-recognizer/blob/368c5f1384ee0518aed2249b62a34b92d6648ef1/src/endfield_essence_recognizer/core/scanner/classifier.py#L548-L564)将词条按属性、附加项、技能组装成三元组，再通过[三元组索引](https://github.com/Logical-Byte/endfield-essence-recognizer/blob/368c5f1384ee0518aed2249b62a34b92d6648ef1/src/endfield_essence_recognizer/game_data/static_game_data.py#L141-L155)匹配武器。[另一工具的保留规则](https://github.com/Evoltsuki/Endfield_essence/blob/afb1a93f33847932310b7145174e5bb8bc106d10/core/potential.py#L28-L37)检查总等级和特殊项阈值。这两种算法分别用于武器匹配和背包筛选。能匹配仓库里某把武器，不代表适合目前这把。根据 [GameWith 基质说明](https://gamewith.net/akendfield/72809)和[养成机制说明](https://www.gamersky.com/handbook/202601/2079685_5.shtml)，还要逐项核对武器需求与可填槽位。

复核附件的 4/4/3 与 3/3/3 例子。按假设过滤掉不匹配的第三条，前者命中 2 项，原始匹配数值和 8；后者命中 3 项，原始和 9。这个比较没有考虑各项重要性、武器已有等级及可用槽位，不能直接推断战斗收益顺序。干员 70/80 与技能 6/9 等权平均约 77.08%，只看技能则是 66.67%。附件给出的“约 78%”未定义权重、武器和其他分母，不能当标准结果。

建议先回答“哪些项匹配、哪些确定不匹配、哪些不知道”。若能可靠证实每项增量与技能上限，再按有效增量 = 匹配时取增量与剩余槽位的较小值，逐项展示。[工具的武器技能范围](https://github.com/eclairtle/EndfieldToolbox/blob/dfb4a1561053f6bba5fc912891467a5ed878252c/src/lib/build/progression.ts#L47-L75)按不同条件处理前两项和第三项，支持将两个潜能来源分离的设计。至于“3/3”，只代表已知语义全匹配，不代表数值、武器或整名干员毕业。

### 5.4 有战斗引擎，但不能直接替代练度标准

| 项目 | 能从源码确认的能力 | 接入前还需什么 |
|---|---|---|
| [Calc Framework](https://github.com/wxhwwla/calc-framework/blob/21c790b460d53f61b67ea2ba3a62aedc3930a229/games/endfield/calc/damage/engine/calculate.py#L1-L38) | 15 乘区单段计算、异常项与警告，另有[治疗模块](https://github.com/wxhwwla/calc-framework/blob/21c790b460d53f61b67ea2ba3a62aedc3930a229/games/endfield/calc/damage/healing.py)及[技能类型测试](https://github.com/wxhwwla/calc-framework/blob/21c790b460d53f61b67ea2ba3a62aedc3930a229/games/endfield/tests/calculation/equipment/test_equipment_affix.py) | 条件效果、技能段、敌人、版本与独立校准。数据许可另列 |
| [Endfield Toolbox](https://github.com/eclairtle/EndfieldToolbox/blob/dfb4a1561053f6bba5fc912891467a5ed878252c/src/lib/combat/simulateRotation.ts#L732-L768) | 队伍时间轴、伤害事件和状态模拟，另有培养成本差异 | [作者标注为 alpha](https://github.com/eclairtle/EndfieldToolbox/blob/dfb4a1561053f6bba5fc912891467a5ed878252c/README.md#L3-L14)，各角色和机制实现深度不同 |
| [Maygi](https://github.com/Maygi/endfield-calc/blob/ab6f1862882294693de90bc79297c764ed4e6c2a/src/events/calculation.js) / [Taksumii](https://github.com/Taksumii/Arknights-Endfield-DPS-Calc/blob/9095bc6eb4068e8c17d7570f5d22bddd1708e1b4/AKEndfieldDmgCalc/Calculators/DamageCalculator.cs) | 前者处理增减益、暴击期望与防御，后者有攻击、异常等分区计算，另有 DPS 模块 | 公开代码存在不等于版本已核准。未用实战记录逐段校验 |

本轮没有找到可直接作为终末地全体干员统一练度标准、且有完整校准证据的开源方案。插件的展柜人数和付费访问限制只能约束那个插件的入口，不能直接套到游戏管家自己的数据源。

## 6　跨游戏模型和可借鉴的评价尺度

### 6.1 Fribbels 的两个层次

**第一层比较装备。** [Stat Score](https://github.com/fribbels/hsr-optimizer/blob/d777202f0eaf414736e0886db18d78117f374c77/docs/guides/en/stat-score.md#L31-L87)把不同属性换算为统一档位。以五星高档暴伤 6.48 为刻度，比值取 6.48 除以各项单次高档数值。再按部位与主项约束，计算该件理论还能出现的最佳副项组合。主项选错可以单独提示、不给字母评级。其刷取体力估计表达替换难度，不能说明实战价值。

**第二层比较表现。** [基准规则](https://github.com/fribbels/hsr-optimizer/blob/d777202f0eaf414736e0886db18d78117f374c77/docs/guides/en/benchmarks.md#L3-L19)将输出、治疗、护盾、增益分成四类。模板尽量保持同队伍、星魂、光锥与叠影等条件。[100% 基准](https://github.com/fribbels/hsr-optimizer/blob/d777202f0eaf414736e0886db18d78117f374c77/docs/guides/en/benchmarks.md#L65-L124)还设置角色等级和行迹、词条预算及速度，和玩家现状存在差异。镜像只能控制已固定的变量，不能证明完全消除了付费投入或养成差异。不同配队之间也不能直接比较。

| 锚点 | 星铁参考模型 | 自拟例子中的输出 |
|---|---|---:|
| 0% | 合理主项、无副项的基础配置 | 100 |
| 100% | 现实中较强的配置，48 个低档词条单位，过度集中有折减 | 160 |
| 200% | 理想配置，54 个满档词条单位 | 200 |

按[分段函数](https://github.com/fribbels/hsr-optimizer/blob/d777202f0eaf414736e0886db18d78117f374c77/src/lib/scoring/scoringConfig.ts#L51-L64)，表现 130 落在 100 和 160 中间，为 50%；表现 170 则为 100% + (170 − 160)/(200 − 160) × 100% = 125%。它不等于 170/160，也不代表比其他玩家强 125%。源码对上段区间为零返回 100%，下段区间非正返回 0%，函数本身没有将所有输入硬裁到 0%–200%。这是他们的实现；若本项目无法构造有效基准，应提示基准无效。

**可借鉴的部分。** 先声明比较目标、角色定位和不变条件，再模拟“只换一件”或“只升一项”。可用同队增益、治疗或护盾作为目标。暂时不借用 48、54、200% 和固定速度惩罚等星铁特有参数。一个只提升队友伤害的辅助，不应因个人输出低得到低练度。

### 6.2 其他参考与局限

| 项目 | 有价值的方法 | 误用风险 |
|---|---|---|
| [miao-plugin](https://github.com/yoimiya-kokomi/miao-plugin/blob/ae6c013030e1505799f3196d574b993ccd3f3291/models/artis/ArtisMark.js#L108-L163) | 按位置与主项重新计算副项可达上限，修正不合适主项 | 原神主副项互斥规则不可直接套用鸣潮或异环 |
| [StarRailScore](https://github.com/Mar-7th/StarRailScore/blob/522a0f9ef7073cf77ce9f2fbad3c6b17515e2e26/README.md#L15-L40)与[权重表](https://github.com/Mar-7th/StarRailScore/blob/522a0f9ef7073cf77ce9f2fbad3c6b17515e2e26/score.json) | 主副各半，另提供平方根映射 | 单调变换不改变排序。文档示例 (12+1)/16 × 0.9 实际为 0.73125，与文档 0.61 不符，不能照抄算例 |
| [Genshin Optimizer](https://github.com/frzyc/genshin-optimizer/blob/07f25c1f180a9ee9abcb307bcaca3bae25ae82f0/libs/pando/engine/src/optimization/prune.ts#L27-L92) | 用线性上界剪枝，降低多件组合搜索成本 | 优化器依赖正确的目标函数，算法自身不能定义“毕业” |
| [gcsim](https://github.com/genshinsim/gcsim/blob/f9fe5f2da083fcf4f6af957a79c309483349f3ca/CONTRIBUTING.md#L1-L8)、[莫娜占卜铺](https://github.com/wormtql/genshin_artifact/blob/ca32cf53cc4dc0484f0c2fea56bfb49d0946dce0/README.md#L14-L28) | 参考战斗循环、优化和词条收益曲线 | 当前账号快照缺少队伍循环与战斗事件。版本与授权分开核实 |
| [Akasha 前端](https://github.com/Peacerekam/Akasha-FE-react/blob/525b1a4caf8bbcd304a252a8f06cd35f32e3b982/README.md)、[Inter-Knot](https://github.com/Night-Sky-Studio/interknot/blob/976a0d56fd8851d82845afdf267d696793a0b555/README.md) | 明确比较组，展示与同角色样本的相对位置 | 前端公开不能证明后端规则。无样本量、版本、去重与选择偏差说明时，不能宣称全服前几名 |

### 6.3 养成模型可以先从“差多少”开始

| 游戏 | 公开实现 | 从哪里开始算 |
|---|---|---|
| 鸣潮 | [Tethys](https://github.com/joaojsrbr/Tethys/blob/44e40284738fba7200a4395e7dd28f4b8c622fcd/crates/tethys-app/src/views/farm.rs#L51-L170)、[Cassowary](https://github.com/boxofzero/cassowary/blob/57aff645ea532ee587d62883db306e34881f4393/app/services/planner/utilities.js#L4-L21) | 角色与武器分开处理，按当前到目标区间统计突破和经验。缺表时允许未知 |
| 异环 | [NTE Cassette Tuner](https://github.com/Tsukimisaka/NTE-Cassette-Tuner/blob/eeedfc0a17d2785753fbd8176138a8b085240583/char_cultivation.py#L466-L544)、[养成体力规划](https://github.com/NTE-tools/NTE-Drive-Calculator/blob/19a32a5aebef956deeb993bf16db2a93d60a47ca/docs/reference/progression-stamina-calculator.md#L1-L28) | 分开算角色、弧盘、战技的材料需求；有库存和掉落参数才估体力 |
| 终末地 | [计划成本](https://github.com/eclairtle/EndfieldToolbox/blob/dfb4a1561053f6bba5fc912891467a5ed878252c/src/lib/progression/plannerCosts.ts#L193-L287)与[差额计算](https://github.com/eclairtle/EndfieldToolbox/blob/dfb4a1561053f6bba5fc912891467a5ed878252c/src/lib/progression/buildCostDiff.ts#L32-L89) | 各技能按等级差逐级累加，保留缺表项目与警告。比较两套方案时按材料 ID 合并和相减 |

建议提供“阶段目标”和“长期目标”，每项目标包含当前值、目标值、来源和缺口。材料表足够时按材料种类给出剩余需求。有明确换算标准时才汇总资源投入率。缺背包信息时可以说“升级需要 10 个”，不能直接说“还得刷 10 个”。经验、突破、技能与专精成本不线性，等级比值不等于资源投入率或伤害完成率。

### 6.4 是否存在训练好的评分模型

本轮以中文、英文交叉检索 GitHub、公开项目文档、Hugging Face 和相关工具。**没有找到针对这三款游戏、公开提供训练目标、可复核数据、独立评估、可下载评分权重和授权的通用模型。** 这是有范围的检索结果，不是不存在此类研究的证明。

- [聊天机器人](https://github.com/timetetng/astrbot_plugin_echoscore/blob/91d89a41bc5ef7c040a435518c37aad87058f37a/README.md#L1-L12)能通过自然语言调用识别评分接口，不代表大模型训练出了评分函数。[Barbeloth](https://github.com/Shill172/Barbeloth/blob/ea81e63074511493ad14b58bc3a33f32f0d6a780/README.md#L1-L12)确有机器学习，但预测的是角色复刻。
- 权重表表达作者或玩家偏好，动态规划在指定目标下求策略，蒙特卡洛估算抽样分布。三种方法都可以不依赖训练模型。蒙特卡洛本身有随机性。
- 将来若要训练，先定义预测的是“同角色同条件换装收益”还是“玩家主观偏好”。应用不同角色、版本与玩家分组的独立样本评估，和简单权重法比较排序正确率、误差与置信区间。当前没有足够数据，暂不推荐训练。若使用语言模型解释，只能引用已算出的差额和限制。

## 7　给游戏管家的讨论方案

### 7.1 保留旧分的含义，另外展示目标与建议

**优先建议采用 B。** A 成本较低，但很难回答武器和技能养得怎么样。C 在队伍、战斗规则和敌人设置齐全后才值得做，不能由现有快照直接推算。

| 候选 | 用户看到的内容 | 当前可行程度 | 代价与取舍 |
|---|---|---|---|
| A　只提高装备分可解释性 | 保留原分、分母、词条贡献、覆盖范围、缺失原因 | 鸣潮与异环高 | 终末地仍没有合适的统一装备分，无法回答整体培养进度 |
| B　装备评价 + 养成目标 + 短板 | 三游都列当前等级、目标差距，装备按游戏给出对应证据 | 目标明确的部分可做；按角色维护目标表不可省 | 多显示一行，但能区分“装备挑得好”与“培养没完成”，无需先定跨游戏权重 |
| C　B 加个人战斗基准 | 同角色、同场景模拟，换装或升级收益按定位说明 | 需要另行验证角色、技能、增益和敌人 | 可比较边际收益，版本维护与校准成本最高。首批可只选少数有可靠数据的角色 |

**不建议现在把四项加成一个总分。** 提升建议是由前面事实推导的行动，不应反过来作为得分项。装备属性、养成程度和战斗表现有因果关系，直接相加可能把同一次武器升级奖励两次。若以后需要单一主数字，可以先明确它代表“达成了多少已设目标”还是“在指定配置下发挥了多少”，并把口径写进标题。

### 7.2 三张角色卡的文案示意

以下只展示已知事实，目标均为假设。卡片空间有限时优先保留分母、身份和一个行动建议，网页再展开全部计算明细。

| 角色 | 第一行 | 第二行 | 最值得说明的一件事 |
|---|---|---|---|
| 长离 | 声骸 168.16 / 250 · A | 5 件已算 · 距 S 还差 6.84 | 保持其余不变，最后一件从 9.68 换到 16.52 可达 S。权重来自 XWUID（XutheringWavesUID） |
| 早雾 | 已读装备 148.74 / 200 · SSS | 卡带 1 张 · 已读驱动 5 格 | 本次仅评已读部分，不能断言整盘毕业。权重配置来自：异环工坊 |
| 佩丽卡 | 阶段目标已达成 1 / 3 | 战技还差 1 级 · 武器还差 20 级 | 专精和基质匹配证据不足，暂不评这两项 |

**优先提示能确定的事实。** 如果等级差和套装未激活都能证实，可以并列列出。没有实战收益依据时用“可以先检查”或“离目标还差”，不要写“提升最大”。即便算得出换装收益，也要把候选装备来源、改动项和哪些条件保持不变说清楚。

### 7.3 个人权重、旧配置与 A/B

1. 当前主线的个人模型会整体替代默认模型。保留优先顺序、公式标识和旧权重含义。自定义求和模型不得自动补上 250 的分母。切换到新方法时应能回到原方法。
2. A/B 继续用同一个模型、同一组参数重算双方。保留原始精度、公式版本、权重指纹与数据时间。旧配置若缺等级和队伍，可继续比较原装备分，不能用当前角色的面板静默补到两套旧配置。
3. 同一角色在不同日期的分数变化可能来自模型更新。将“按今天的口径重算”和“当时记录的成绩”区分开。当前保存的是模型与配置，没有证据支持完整的历史评分档案。[存储](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/src/game_assistant/assessment_store.py#L31-L48)、[比较](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/src/game_assistant/assessment.py#L274-L286)。
4. 网页和 QQ 继续使用同一份后端结果。保留非官方标记、来源与个人权重标识。模型未配置、输入不足、部分已知、不适用和真实零值分别说明。[共享显示](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/frontend/src/assessment-display.js#L6-L21)、[QQ 映射](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/frontend/src/qq-sheet/role-score.js)。

### 7.4 建议拿来验收讨论结论的边界例子

| 情景 | 预期行为 |
|---|---|
| 同一套声骸，角色技能从低级变满级 | 原装备分不变，技能目标变化。若有模拟，再单独分析输出变化 |
| 暴击已满，换上更高暴击的声骸 | 单件品质仍可高。明确当前可生效增量，并检查面板中有无重复计入旧件 |
| 辅助角色充能刚达标，切换队伍 | 没有新循环依据时沿用声明的目标或提示未知，不硬套 120% |
| 异环 0/5/10/15/20 级，词条完全可见 | 必须区分潜力与生效。顺序不明只报数量，不能猜具体项 |
| 异环缺格、快照不完整、确认空位 | 分别说明已读范围、无法判断或确认未装；不把已读高分写成满盘毕业 |
| 异环两件效果已开，四件效果需要额外触发 | 不把触发收益当恒定加成，不按驱动件数随意判断 |
| 终末地基质缺一条、同义名称、属性顺序改变 | 先判槽位语义和可核对性。未知不扣分，顺序变化不改变匹配 |
| 角色潜能或武器重复投入不同 | 分开列示，养成目标口径不强制奖励抽取数量。实际表现允许随投入变化 |
| 4 项目标读到 2 项且均达标 | “已知 2 项达标，另 2 项未知”，不能直接标 100% 或 50% |
| A 为 0，或一方缺关键字段 | 真实零可以计算绝对差，百分比不定义；缺数据不显示虚假差值 |
| 新角色暂缺默认权重，旧配置有个人权重 | 仍按个人模型可用范围评价。无模型时明确缺模型，不回退通用模板 |
| 切换默认权重、刷新、网页与 QQ 分值比对 | 旧配置仍可读取，同一输入、同一版本、同一舍入规则应得到相同结果 |

### 7.5 最先要定的一个问题

**如果两个角色的装备完全一样，一个武器和核心技能已满，另一个刚开始培养，你希望角色卡最醒目的数字相同，还是拉开差距？**

若希望相同，主数字保留装备分，旁边显示养成缺口。若希望拉开差距，主数字优先考虑目标达成度，原装备分仍保留。战斗影响需要单独定义场景。当前没有默认选择综合分权重。

## 8　授权、维护与证据边界

- **代码许可。** [游戏管家声明](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/pyproject.toml#L6-L7)为 GPL-3.0-only。附件将 AGPL 简化成“自动把全部代码改为 AGPL”不准确。[GPLv3 第 13 条](https://opensource.org/license/gpl-3.0)允许与 AGPLv3 作品在相应条件下组合，原 GPL 部分仍适用 GPL，组合还涉及网络交互条款。[AGPLv3 第 13 条](https://opensource.org/license/agpl-3-0)规定修改版本与远程交互用户获取对应源码的要求。当前只研究方法，不引入第三方实现。将来若考虑组合、部署或分发，需按具体文件和使用方式复核。
- **代码与资源分开。** [jiabaili 许可](https://github.com/jiabaili-qwq/NTE-score-jiabaili/blob/b6bf6d965753b7d420a11e5e63f9c023f6cfd812/LICENSE#L25-L39)将权重排除在 MIT 之外，要求“角色权重数据来源小程序：异环工坊”。游戏管家使用的工坊接口本次返回“请在页面注明 - 权重配置来自：异环工坊”，与[主线记录](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/THIRD_PARTY_NOTICES.md#L20-L40)一致。[yuye](https://github.com/lingweiliang2510579032/NTE-score-yuye/blob/d81583c65d323daebe3df3d21730695eec4b30d0/README.md#L12-L17)另有限制，不移用其兜底快照。保留直接来源文字，不能用一个包的说明取代另一个来源的条款。
- **其他特殊情况。** XWUID 插件仓的许可不能自动覆盖独立 CNB 数据。[Wuthering Tools 公式包](https://github.com/ryanbenson/wuthering-waves-optimizer/blob/3f0ba84fa68385f545011fa40c25f399db400dae/packages/formulas/package.json#L1-L8)标 GPL-3.0-or-later。[Calc Framework 软件](https://github.com/wxhwwla/calc-framework/blob/21c790b460d53f61b67ea2ba3a62aedc3930a229/LICENSE#L1-L69)和[数据许可](https://github.com/wxhwwla/calc-framework/blob/21c790b460d53f61b67ea2ba3a62aedc3930a229/DATA_LICENSE#L1-L24)分别处理。[EVC 许可](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/LICENSE)限制用途与分发。[waves-plugin](https://github.com/erzaozi/waves-plugin/blob/022d9cd84425c4879311e1079137195682e8b593/README.md#L194)、[NTEUID](https://github.com/tyql688/NTEUID/blob/1ef613a5876ac1885ed6ca35cc61abc300cf0f3c/README.md#L47-L52)对模板和 UI 资源另有要求。未确认授权的文件只作研究，参考 [GitHub 对无许可仓库的说明](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository)。
- **不把数量当共识。** XWUID、ScoreEcho 及其下游共享部分资源或服务；jiabaili、yuye、Oddward 和游戏管家部分共享异环工坊权重；两个 echo-policy 仓是界面与求解库。多个入口或多个相同输出不能算多个独立验证。
- **保留的不确定性。** 没有逐角色校准战斗倍率、核验所有游戏版本、执行外部评分器或测量真实账号字段覆盖。没有采用附件中的网站样本量、第三方安全公告推论、满分即毕业或毫秒级性能承诺。评分源公开程度、完整性与可用性须分别判断。

## 9　证据索引｜49 个外部仓库

含同源项目、历史入口、辅助工具和排除项，不代表 49 套独立评分模型。项目名指向所查文件的固定版本，提交号指向仓库快照。推送日取 GitHub pushed_at 的 UTC 日期，可能来自其他分支，不能用来保证维护质量。许可栏是公开元数据和特定文件说明的摘要，未识别表示本次没有确认可复用许可。源码、测试均为静态阅读。

### 鸣潮

| 项目与证据文件 | 提交 / 推送日 | 核验深度 | 许可线索 | 主要价值或限制 |
|---|---|---|---|---|
| [Loping151/XutheringWavesUID](https://github.com/Loping151/XutheringWavesUID/blob/9bac5874b6f0d875842f0d8b7b22da4639f98c5c/XutheringWavesUID/utils/score.py) | [9bac587](https://github.com/Loping151/XutheringWavesUID/tree/9bac5874b6f0d875842f0d8b7b22da4639f98c5c) · 2026-12-26 | 源码 | GPLv3，资源另计 | 150 分报告、充能与备选布局，核心计算另有编译包 |
| [Celec7/WutheringWavesUID](https://github.com/Celec7/WutheringWavesUID/blob/1d693a2df0f940824cb34e102cec1cf3b381e70f/WutheringWavesUID/utils/calculate.py) | [1d693a2](https://github.com/Celec7/WutheringWavesUID/tree/1d693a2df0f940824cb34e102cec1cf3b381e70f) · 2025-11-23 · 已归档 | 源码 | GPL-3.0 | 旧 WWUID 主副项、分母及截断逻辑，原 Cccc-owo 链接已重定向 |
| [Loping151/ScoreEcho](https://github.com/Loping151/ScoreEcho/blob/be72db07f79218fecd1b9df3b980b0bed6d1fd76/README.md) | [be72db0](https://github.com/Loping151/ScoreEcho/tree/be72db07f79218fecd1b9df3b980b0bed6d1fd76) · 2026-12-22 | 文档 | GPL-3.0 | ScoreEcho 识别、评分与权重 ID，和 XWUID 有关联 |
| [timetetng/astrbot_plugin_echoscore](https://github.com/timetetng/astrbot_plugin_echoscore/blob/91d89a41bc5ef7c040a435518c37aad87058f37a/README.md) | [91d89a4](https://github.com/timetetng/astrbot_plugin_echoscore/tree/91d89a41bc5ef7c040a435518c37aad87058f37a) · 2025-12-02 | 文档 | GPL-3.0 | AstrBot 插件调用 ScoreEcho API，不算独立算法 |
| [erzaozi/waves-plugin](https://github.com/erzaozi/waves-plugin/blob/022d9cd84425c4879311e1079137195682e8b593/README.md) | [022d9cd](https://github.com/erzaozi/waves-plugin/tree/022d9cd84425c4879311e1079137195682e8b593) · 2025-06-21 | 文档 | AGPLv3，UI 另计 | Yunzai 插件，模板与 UI 有额外限制 |
| [KokoaChino/EchoScoringSystem](https://github.com/KokoaChino/EchoScoringSystem/blob/f5b0d5d2555c360852bb58ff4c5358c978e4494c/README.md) | [f5b0d5d](https://github.com/KokoaChino/EchoScoringSystem/tree/f5b0d5d2555c360852bb58ff4c5358c978e4494c) · 2026-10-04 | 文档 | MIT | 只评副项的对照方法，权重部分来自攻略 |
| [lamtehe7-hash/wuwa-echo-lab](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/engine/score.ts) | [6ff8ebb](https://github.com/lamtehe7-hash/wuwa-echo-lab/tree/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00) · 2026-09-25 | 源码+测试 | 未识别 | 档位、主项适配、理论最大与升级预期 |
| [HMSDido/mingchao_echo_scorer](https://github.com/HMSDido/mingchao_echo_scorer/blob/ba183c533ac382824f646e09ee0835eb381b51bc/lib/domain/probability_calculator.dart) | [ba183c5](https://github.com/HMSDido/mingchao_echo_scorer/tree/ba183c533ac382824f646e09ee0835eb381b51bc) · 2026-10-02 | 源码+测试 | 未识别 | 目标达标概率、整套暴击溢出扣减 |
| [2-07665/ww-echo-policy-calculator](https://github.com/2-07665/ww-echo-policy-calculator/blob/9d4f6016229c8f626f3eef0c81bda62970d731a9/crates/echo_app/Cargo.toml) | [9d4f601](https://github.com/2-07665/ww-echo-policy-calculator/tree/9d4f6016229c8f626f3eef0c81bda62970d731a9) · 2026-11-15 | 源码+文档 | MIT | 策略工具前端，依赖锁定 echo-policy |
| [2-07665/echo-policy](https://github.com/2-07665/echo-policy/blob/72ec29f7346640ba3d660eb9fb48dc82bfa0d9b9/src/upgrade_policy.rs) | [72ec29f](https://github.com/2-07665/echo-policy/tree/72ec29f7346640ba3d660eb9fb48dc82bfa0d9b9) · 2026-10-21 | 源码+文档 | MIT | 最低期望成本的强化与重抽策略 |
| [IceHe/wuwa-score](https://github.com/IceHe/wuwa-score/blob/ee020d09de3d7293e7b59b92023eb916d9d6fbd5/wuwa_score/scoring.py) | [ee020d0](https://github.com/IceHe/wuwa-score/tree/ee020d09de3d7293e7b59b92023eb916d9d6fbd5) · 2026-12-25 | 源码+测试 | AGPLv3，权重另计 | 声骸模板和潜力概率，NOTICE 说明 XWUID 权重来源 |
| [AstyuteChick/-OLD-Echo-Value-Calculator](https://github.com/AstyuteChick/-OLD-Echo-Value-Calculator/blob/03ea0c7eccf9a469d715566e8b4bfa06ae021030/README.md) | [03ea0c7](https://github.com/AstyuteChick/-OLD-Echo-Value-Calculator/tree/03ea0c7eccf9a469d715566e8b4bfa06ae021030) · 2026-04-09 | 源码+文档 | EVC 特定条款 | EVC 迁移前的旧入口，不能用旧版许可推断新版 |
| [AstyuteChick/Echo-Value-Calculator](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py) | [e4ed611](https://github.com/AstyuteChick/Echo-Value-Calculator/tree/e4ed6116d6554e6d59a6845266758c9bb5eba581) · 2026-12-24 | 源码 | EVC v1.0 | 新版 EVC 充能差额和实际值 / 潜力比 |
| [eight04/wuwa_echo_score](https://github.com/eight04/wuwa_echo_score/blob/4ed8b24748723dae36ba9d4e9d4f53a687bb701d/wuwa_echo_score_pr.py) | [4ed8b24](https://github.com/eight04/wuwa_echo_score/tree/4ed8b24748723dae36ba9d4e9d4f53a687bb701d) · 2026-09-03 | 源码 | Unlicense | 模拟随机声骸分布，非真人排名 |
| [ryanbenson/wuthering-waves-optimizer](https://github.com/ryanbenson/wuthering-waves-optimizer/blob/3f0ba84fa68385f545011fa40c25f399db400dae/packages/formulas/src/index.ts) | [3f0ba84](https://github.com/ryanbenson/wuthering-waves-optimizer/tree/3f0ba84fa68385f545011fa40c25f399db400dae) · 2026-12-25 | 源码+文档 | GPLv3，公式包 v3 或后续版 | 底层公式、上层增益与优化器分离 |
| [joaojsrbr/Tethys](https://github.com/joaojsrbr/Tethys/blob/44e40284738fba7200a4395e7dd28f4b8c622fcd/crates/tethys-app/src/views/farm.rs) | [44e4028](https://github.com/joaojsrbr/Tethys/tree/44e40284738fba7200a4395e7dd28f4b8c622fcd) · 2026-12-26 | 源码 | MIT | 突破阶段、材料与经验区间 |
| [boxofzero/cassowary](https://github.com/boxofzero/cassowary/blob/57aff645ea532ee587d62883db306e34881f4393/app/services/planner/utilities.js) | [57aff64](https://github.com/boxofzero/cassowary/tree/57aff645ea532ee587d62883db306e34881f4393) · 2025-12-23 | 源码 | 未识别 | 按起止等级取材料区间 |

### 异环

| 项目与证据文件 | 提交 / 推送日 | 核验深度 | 许可线索 | 主要价值或限制 |
|---|---|---|---|---|
| [tyql688/NTEUID](https://github.com/tyql688/NTEUID/blob/1ef613a5876ac1885ed6ca35cc61abc300cf0f3c/NTEUID/scoring/providers/roll_value.py) | [1ef613a](https://github.com/tyql688/NTEUID/tree/1ef613a5876ac1885ed6ca35cc61abc300cf0f3c) · 2026-12-21 | 源码+配置 | GPLv3，UI 另计 | 装备词条折算与独立的逐击估算，榜单按 scorer_id 区分 |
| [jiabaili-qwq/NTE-score-jiabaili](https://github.com/jiabaili-qwq/NTE-score-jiabaili/blob/b6bf6d965753b7d420a11e5e63f9c023f6cfd812/__init__.py) | [b6bf6d9](https://github.com/jiabaili-qwq/NTE-score-jiabaili/tree/b6bf6d965753b7d420a11e5e63f9c023f6cfd812) · 2026-10-08 | 源码+许可 | MIT，数据除外 | 350 制、按总分划档，权重未随代码授权 |
| [lingweiliang2510579032/NTE-score-yuye](https://github.com/lingweiliang2510579032/NTE-score-yuye/blob/d81583c65d323daebe3df3d21730695eec4b30d0/__init__.py) | [d81583c](https://github.com/lingweiliang2510579032/NTE-score-yuye/tree/d81583c65d323daebe3df3d21730695eec4b30d0) · 2026-12-17 | 源码+文档 | 未识别 | 同源工坊权重，另一套评级阈值与分项封顶 |
| [Apen/nte-optimizer](https://github.com/Apen/nte-optimizer/blob/8ffffd3a7aad13ae70c9e6652a6b9850449c3420/internal/scoring/scorer.go) | [8ffffd3](https://github.com/Apen/nte-optimizer/tree/8ffffd3a7aad13ae70c9e6652a6b9850449c3420) · 2026-12-23 | 源码+测试 | 未识别 | 属性增量、软硬上限、零级驱动处理 |
| [NTE-tools/NTE-Drive-Calculator](https://github.com/NTE-tools/NTE-Drive-Calculator/blob/19a32a5aebef956deeb993bf16db2a93d60a47ca/src/domain/equipment/properties/loadout_suit_activation.py) | [19a32a5](https://github.com/NTE-tools/NTE-Drive-Calculator/tree/19a32a5aebef956deeb993bf16db2a93d60a47ca) · 2026-12-20 | 源码+文档 | AGPL-3.0 | 套装形状、体力规划、战斗复盘，原生核未完整复现 |
| [Tsukimisaka/NTE-Cassette-Tuner](https://github.com/Tsukimisaka/NTE-Cassette-Tuner/blob/eeedfc0a17d2785753fbd8176138a8b085240583/char_cultivation.py) | [eeedfc0](https://github.com/Tsukimisaka/NTE-Cassette-Tuner/tree/eeedfc0a17d2785753fbd8176138a8b085240583) · 2026-07-23 | 源码 | MIT | 角色、武器材料与规划天数，配装另有启发式预筛 |
| [nerv-base/Oddward](https://github.com/nerv-base/Oddward/blob/a8c684a6b59367130bf837cb64a13b981ac87f18/README.md) | [a8c684a](https://github.com/nerv-base/Oddward/tree/a8c684a6b59367130bf837cb64a13b981ac87f18) · 2026-12-25 | 文档 | GPL-3.0 | 启动器空幕面板，工坊权重展示与缓存 |
| [NTE-tools/nte-dps-toolkit](https://github.com/NTE-tools/nte-dps-toolkit/blob/c048dc9d3d4f2e2375f586994421bd5acf59d0df/README.md) | [c048dc9](https://github.com/NTE-tools/nte-dps-toolkit/tree/c048dc9d3d4f2e2375f586994421bd5acf59d0df) · 2026-12-19 | 文档 | AGPLv3+ / 商业 | DPS 复盘与时间轴，未接触实战数据 |

### 终末地

| 项目与证据文件 | 提交 / 推送日 | 核验深度 | 许可线索 | 主要价值或限制 |
|---|---|---|---|---|
| [Loping151/EndUID](https://github.com/Loping151/EndUID/blob/79134b3b657572adf78a0ac96b11b06f2e419576/EndUID/utils/api/model.py) | [79134b3](https://github.com/Loping151/EndUID/tree/79134b3b657572adf78a0ac96b11b06f2e419576) · 2026-12-25 | 源码 | GPL-3.0 | 干员技能模型、武器与基质，补充数据来源证据 |
| [Entropy-Increase-Team/endfield-plugin](https://github.com/Entropy-Increase-Team/endfield-plugin/blob/32167dfd5dbefa0a5ccaeae20ed7f153d59a75f5/README.md) | [32167df](https://github.com/Entropy-Increase-Team/endfield-plugin/tree/32167dfd5dbefa0a5ccaeae20ed7f153d59a75f5) · 2026-07-15 | 文档 | AGPL-3.0 | 展柜干员和 Pro Key 限制仅适用于该插件 |
| [Entropy-Increase-Team/astrbot_plugin_endfield](https://github.com/Entropy-Increase-Team/astrbot_plugin_endfield/blob/41482b7468dad6fa185e770d8d19cc56a4007a24/README.md) | [41482b7](https://github.com/Entropy-Increase-Team/astrbot_plugin_endfield/tree/41482b7468dad6fa185e770d8d19cc56a4007a24) · 2026-08-24 | 文档 | AGPL-3.0 | 干员面板和活动分数，不能混同干员练度 |
| [AixLnyt/skport-api-docs](https://github.com/AixLnyt/skport-api-docs/blob/54fd90ccca6b2e1de4fc9827b4bc3aaf35872cd6/README.md) | [54fd90c](https://github.com/AixLnyt/skport-api-docs/tree/54fd90ccca6b2e1de4fc9827b4bc3aaf35872cd6) · 2026-06-18 | 文档 | 未识别 | 国际服字段旁证，不能推及国服 |
| [Logical-Byte/endfield-essence-recognizer](https://github.com/Logical-Byte/endfield-essence-recognizer/blob/368c5f1384ee0518aed2249b62a34b92d6648ef1/src/endfield_essence_recognizer/core/scanner/classifier.py) | [368c5f1](https://github.com/Logical-Byte/endfield-essence-recognizer/tree/368c5f1384ee0518aed2249b62a34b92d6648ef1) · 2026-12-24 | 源码+测试 | AGPL-3.0 | 语义匹配、保留策略与自定义规则 |
| [Evoltsuki/Endfield_essence](https://github.com/Evoltsuki/Endfield_essence/blob/afb1a93f33847932310b7145174e5bb8bc106d10/core/potential.py) | [afb1a93](https://github.com/Evoltsuki/Endfield_essence/tree/afb1a93f33847932310b7145174e5bb8bc106d10) · 2026-10-20 | 源码 | 未识别 | 基质总等级与特殊词条保留阈值 |
| [akaizery/endfield-essence-checker](https://github.com/akaizery/endfield-essence-checker/blob/e991ab75e3014490118081544219d8adf40b6f83/essence_checker.py) | [e991ab7](https://github.com/akaizery/endfield-essence-checker/tree/e991ab75e3014490118081544219d8adf40b6f83) · 2026-03-31 · 已归档 | 源码 | MIT | 三个标签匹配武器的对照实现 |
| [HIDDENSNOWER/endfield-essence-exhaustive](https://github.com/HIDDENSNOWER/endfield-essence-exhaustive/blob/546d7c3001c5b1866cb2105b1546f276b098110b/README.md) | [546d7c3](https://github.com/HIDDENSNOWER/endfield-essence-exhaustive/tree/546d7c3001c5b1866cb2105b1546f276b098110b) · 2026-09-17 | 文档 | MIT | 已收集基质记录与统计，不能当作战斗收益 |
| [wxhwwla/calc-framework](https://github.com/wxhwwla/calc-framework/blob/21c790b460d53f61b67ea2ba3a62aedc3930a229/games/endfield/calc/damage/engine/calculate.py) | [21c790b](https://github.com/wxhwwla/calc-framework/tree/21c790b460d53f61b67ea2ba3a62aedc3930a229) · 2026-12-17 | 源码+测试 | AGPLv3 / 商业，数据另计 | 单段、治疗、装备词条，游戏数据另有许可 |
| [eclairtle/EndfieldToolbox](https://github.com/eclairtle/EndfieldToolbox/blob/dfb4a1561053f6bba5fc912891467a5ed878252c/src/lib/progression/plannerCosts.ts) | [dfb4a15](https://github.com/eclairtle/EndfieldToolbox/tree/dfb4a1561053f6bba5fc912891467a5ed878252c) · 2026-10-12 | 源码+文档 | 未识别 | 阶段目标、材料差异与队伍时间轴，alpha |
| [Maygi/endfield-calc](https://github.com/Maygi/endfield-calc/blob/ab6f1862882294693de90bc79297c764ed4e6c2a/src/events/calculation.js) | [ab6f186](https://github.com/Maygi/endfield-calc/tree/ab6f1862882294693de90bc79297c764ed4e6c2a) · 2026-03-04 | 源码 | 未识别 | 增减益、暴击期望与事件级计算 |
| [Taksumii/Arknights-Endfield-DPS-Calc](https://github.com/Taksumii/Arknights-Endfield-DPS-Calc/blob/9095bc6eb4068e8c17d7570f5d22bddd1708e1b4/AKEndfieldDmgCalc/Calculators/DamageCalculator.cs) | [9095bc6](https://github.com/Taksumii/Arknights-Endfield-DPS-Calc/tree/9095bc6eb4068e8c17d7570f5d22bddd1708e1b4) · 2026-01-29 | 源码 | MIT | C# 攻击、异常与伤害分区，版本准确性待核 |

### 跨游戏及排除项

| 项目与证据文件 | 提交 / 推送日 | 核验深度 | 许可线索 | 主要价值或限制 |
|---|---|---|---|---|
| [fribbels/hsr-optimizer](https://github.com/fribbels/hsr-optimizer/blob/d777202f0eaf414736e0886db18d78117f374c77/src/lib/scoring/scoringConfig.ts) | [d777202](https://github.com/fribbels/hsr-optimizer/tree/d777202f0eaf414736e0886db18d78117f374c77) · 2026-12-26 | 源码+测试 | MIT | 星铁多定位、三锚点与分段归一化 |
| [yoimiya-kokomi/miao-plugin](https://github.com/yoimiya-kokomi/miao-plugin/blob/ae6c013030e1505799f3196d574b993ccd3f3291/models/artis/ArtisMark.js) | [ae6c013](https://github.com/yoimiya-kokomi/miao-plugin/tree/ae6c013030e1505799f3196d574b993ccd3f3291) · 2026-12-26 | 源码 | MIT | 主项限制和分位置上限 |
| [Mar-7th/StarRailScore](https://github.com/Mar-7th/StarRailScore/blob/522a0f9ef7073cf77ce9f2fbad3c6b17515e2e26/score.json) | [522a0f9](https://github.com/Mar-7th/StarRailScore/tree/522a0f9ef7073cf77ce9f2fbad3c6b17515e2e26) · 2026-11-11 | 配置+文档 | 未识别 | SRS 权重表和平方根变换，文档算例有误 |
| [frzyc/genshin-optimizer](https://github.com/frzyc/genshin-optimizer/blob/07f25c1f180a9ee9abcb307bcaca3bae25ae82f0/libs/pando/engine/src/optimization/prune.ts) | [07f25c1](https://github.com/frzyc/genshin-optimizer/tree/07f25c1f180a9ee9abcb307bcaca3bae25ae82f0) · 2026-12-25 | 源码 | MIT | 组合搜索上界剪枝，另查副项条件概率 |
| [genshinsim/gcsim](https://github.com/genshinsim/gcsim/blob/f9fe5f2da083fcf4f6af957a79c309483349f3ca/CONTRIBUTING.md) | [f9fe5f2](https://github.com/genshinsim/gcsim/tree/f9fe5f2da083fcf4f6af957a79c309483349f3ca) · 2026-12-24 | 文档+许可 | AGPLv3，旧版另查 | 循环模拟参考，核对许可变更时间 |
| [wormtql/genshin_artifact](https://github.com/wormtql/genshin_artifact/blob/ca32cf53cc4dc0484f0c2fea56bfb49d0946dce0/README.md) | [ca32cf5](https://github.com/wormtql/genshin_artifact/tree/ca32cf53cc4dc0484f0c2fea56bfb49d0946dce0) · 2025-05-05 | 文档 | MIT | 潜力评估、收益曲线与优化工具 |
| [Night-Sky-Studio/interknot](https://github.com/Night-Sky-Studio/interknot/blob/976a0d56fd8851d82845afdf267d696793a0b555/README.md) | [976a0d5](https://github.com/Night-Sky-Studio/interknot/tree/976a0d56fd8851d82845afdf267d696793a0b555) · 2026-12-23 | 文档 | AGPL-3.0 | 绝区零配装分享和排行榜入口，未核后端 |
| [Peacerekam/Akasha-FE-react](https://github.com/Peacerekam/Akasha-FE-react/blob/525b1a4caf8bbcd304a252a8f06cd35f32e3b982/README.md) | [525b1a4](https://github.com/Peacerekam/Akasha-FE-react/tree/525b1a4caf8bbcd304a252a8f06cd35f32e3b982) · 2026-12-26 | 文档 | 未识别 | Akasha 前端，未核榜单后端和样本池 |
| [yunxi001/GenshinCultivationPlanner](https://github.com/yunxi001/GenshinCultivationPlanner/blob/82ba91902e4361d9a3004b145ce88a2337427b25/core/planner.js) | [82ba919](https://github.com/yunxi001/GenshinCultivationPlanner/tree/82ba91902e4361d9a3004b145ce88a2337427b25) · 2026-11-08 | 源码+测试 | GPLv3 文本，需复核 | 目标与材料缺口，未执行任何自动操作 |
| [Shill172/Barbeloth](https://github.com/Shill172/Barbeloth/blob/ea81e63074511493ad14b58bc3a33f32f0d6a780/README.md) | [ea81e63](https://github.com/Shill172/Barbeloth/tree/ea81e63074511493ad14b58bc3a33f32f0d6a780) · 2026-12-08 | 源码+文档 | 未识别 | 训练任务为复刻预测，排除为练度模型 |
| [nhathuy29102002/endfield-builder](https://github.com/nhathuy29102002/endfield-builder/blob/39e1b3c7816bb8a86f3cd070fc02d476d6ecbc51/README.md) | [39e1b3c](https://github.com/nhathuy29102002/endfield-builder/tree/39e1b3c7816bb8a86f3cd070fc02d476d6ecbc51) · 2026-10-26 | 文档 | MIT | AIC 工厂布局规划，排除为角色养成模型 |
| [JamboChen/endfield-calc](https://github.com/JamboChen/endfield-calc/blob/49930bd354f58a7dbc1a892227dd563ee47e2b5e/README.md) | [49930bd](https://github.com/JamboChen/endfield-calc/tree/49930bd354f58a7dbc1a892227dd563ee47e2b5e) · 2026-12-06 | 文档 | MIT | 工业产线与功耗，排除为干员计算器 |

### 补充复核入口

- 评分到底如何转成用户看到的值，可看 [主线快照评分](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/src/game_assistant/assessment_projection.py)、[默认模型解析](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/src/game_assistant/assessment_defaults.py)、[网页组件](https://github.com/miyako-md/game-manage/blob/81603dcb4ac230a421a6a07fbb68eb8ef3dde59c/frontend/src/web/tools/RoleAssessment.vue)。
- 异环第三方模型查 [NteMeta 来源](https://github.com/tyql688/NTEUID/blob/1ef613a5876ac1885ed6ca35cc61abc300cf0f3c/NTEUID/utils/resource/release_update.py#L22-L56)、[榜单隔离](https://github.com/tyql688/NTEUID/blob/1ef613a5876ac1885ed6ca35cc61abc300cf0f3c/NTEUID/nte_role/rank_service.py#L42-L59)、[逐击公式](https://github.com/tyql688/NTEUID/blob/1ef613a5876ac1885ed6ca35cc61abc300cf0f3c/NTEUID/utils/damage/formula.py)。NteMeta 版本为 b772449bdcdc8ee4f1f3cba85e7ceb44b5a64bd9。
- 终末地查 [语义类别与次序测试](https://github.com/Logical-Byte/endfield-essence-recognizer/blob/368c5f1384ee0518aed2249b62a34b92d6648ef1/tests/unit/core/scanner/test_classifier.py#L229-L280)、[时间轴伤害累加](https://github.com/eclairtle/EndfieldToolbox/blob/dfb4a1561053f6bba5fc912891467a5ed878252c/src/lib/combat/simulateRotation.ts#L9338-L9350)、[DPS 模块](https://github.com/Taksumii/Arknights-Endfield-DPS-Calc/blob/9095bc6eb4068e8c17d7570f5d22bddd1708e1b4/AKEndfieldDmgCalc/Calculators/DPSCalculator.cs)。
- 鸣潮查 [权重来源声明](https://github.com/IceHe/wuwa-score/blob/ee020d09de3d7293e7b59b92023eb916d9d6fbd5/NOTICE.md#L17)、[档位](https://github.com/HMSDido/mingchao_echo_scorer/blob/ba183c533ac382824f646e09ee0835eb381b51bc/lib/data/models/rating.dart#L1-L9)、[组合优化器](https://github.com/ryanbenson/wuthering-waves-optimizer/blob/3f0ba84fa68385f545011fa40c25f399db400dae/src/calculator/optimizer.ts)。
