# 鸣潮角色与玩法的技能分值候选表

2026-12-26 · 第 15 轮整理，后续补充推荐区间、切换玩法的分差和等级目标，第 25–26 轮核对攻略顺序。**表内的核心名单、玩法拆分、具体分值和各形态的默认玩法均尚未定案。** [主文档](role-scoring.md)记录已选规则，[新角色更新方案](role-scoring-wuwa-updates.md)说明后续维护。[首版对应建议](role-scoring-wuwa-updates.md#玩法与声骸的首版对应建议)另列洛瑟菈的两个声骸目标，共用一条技能记录。

以工作区 `81603dc` 的[网页攻略目录](../frontend/src/wuwa-guides-catalog.js)合并结果为范围。2026-12-20 的快照共 65 个形态 ID。其中 44 个形态先列一种玩法，21 个形态先列两种，合计 86 条。漂泊者按[形态和性别编号](../src/game_assistant/qq/role_sheet.py)分开。形态数不能当作去重角色人数，表里也没有穷举全部队伍和操作手法。

4.0 的安娜和露希尔另列在[更新方案的待补清单](role-scoring-wuwa-updates.md#用-40-的两名新角色检查流程)，未计入本表。

## 怎么读这张表

- **角色与当前武器**按第 23 轮决定，各自默认推荐 90 级。适用玩法明确认可较低目标且该要求已生效时，仅替换对应项的推荐等级。现有 65 个形态的项目攻略摘要未提供明确例外，本表 86 套候选均按默认值试算。两项的计分上限仍为 90 级。
- **五项分值**从左至右始终为常态攻击、共鸣技能、共鸣回路、共鸣解放、变奏技能，简称常、技、回、解、变。每行五项合计 60 分，1 级计 0，之后每级增加该项满分的 1/9。角色与当前武器各另计 20 分。共鸣链和声骸均不参与本表计算。
- **10 级候选**表示建议讨论的满级项目。攻略明确的其他等级另列。只有在该玩法核准为核心且来源没有指定等级后，才会用管家默认的 10 级。缺少信息、明确按需、建议先到某级，三者分开。同一玩法给出明确区间时取下限判断达标，保留原始范围。所有可升级技能仍按可培养上限计分。
- **分值的来由**是先看实际升级哪一项技能树，再比较该玩法对各项的依赖程度。按第 08 轮例子，试排时把每行最高档设为最低档的 4 倍。中间档可以同样建议练满。这个倍率在所有形态上是否合适仍待核对。所有分值都是为讨论提出的假设，攻略没有给出这组数字，也没有据此模拟伤害。
- **来源**中“项目”链接到本地技能摘要所记录的库街区原帖，版本只取技能段对应来源，未标版本原样保留。以仓库保存的[复核资料](guide-ocr-batch.md)为准，本轮未重新逐图审核这些原帖。另按玩法核对 61 个不同的 Prydwen 角色页，其中四组漂泊者共用各自属性的页面。34 个形态还列有匹配的库街区 WIKI 攻略。页面内的攻略可能由社区作者撰写，来源托管在官方平台不代表官方给出了练度标准。

| 表内标记 | 条数 | 使用方式 |
|---|---:|---|
| 攻略明示 | 11 | 至少一份适用资料明示了某项的练满建议或等级。只把明示部分视为来源意见，其他取舍仍需复核 |
| 交叉建议 | 53 | 综合本地摘要、升级分支和玩法提出建议，同一排列顺序允许有不同解读 |
| 有分歧 | 18 | 玩法侧重、技能归属或满级要求会影响结论，优先复核。即使列出 10 级候选也暂不据此判定未达标 |
| 低投入 | 4 | 只完成协同、挂效应或护盾等任务时，暂不强设满级项。仍需检查明确等级和节点，不能直接判为达标 |

## 推荐区间的达标等级

第 21 轮选 A。下表从[项目技能摘要](../frontend/src/wuwa-guides-catalog.js)中找出给出明确区间的四个形态，按常、技、回、解、变排列。假设角色与武器均为 90 级，技能正好达到各项要求，且必需节点已解锁。仅用下文的候选权重试算，不能把各行分数作为通用达标线。

| 形态与玩法 | 原推荐中给出的区间 | 五项推荐最低等级 | 此时练度 | 还可练 |
|---|---|---|---:|---:|
| 穗穗 1110 · 治疗与增益 | 常 1–6，技 8–10，回 6–8 | 1 / 8 / 6 / 10 / 10 | 90.56 | 9.44 |
| 景燃 1212 · 双形态输出 | 技、解 8–10，变 1–6 | 6 / 8 / 10 / 8 / 1 | 85.00 | 15.00 |
| 心 1311 · 同奏 | 常 6–10 | 6 / 6 / 10 / 10 / 10 | 93.33 | 6.67 |
| 莉莉 1512 · 治疗与接力 | 常、技 1–6 | 1 / 1 / 10 / 10 / 10 | 90.00 | 10.00 |

心的电磁玩法也列了常态 6–10 级，若适用则常态取 6 级。变奏要求仍有争议，暂不推定电磁玩法整套达标。对景燃而言，保持其余四项不变，共鸣技能为 7、8、9 级时，分数依次为 83.67、85.00、86.33。只有 7 级未达到该项推荐，两次升级都按每级 12/9 分计算。

第 24 轮已选先列达标必需项，再列可选提升。沿用景燃的候选分值，共鸣技能 7 级时，整名角色还可练 16.33 分。升至 8 级的 1.33 分用于达标，另有 15.00 分可选，其中包含该技能 8 → 10 的 2.67 分。攻略写出的 8–10 级区间保留显示。

## 攻略顺序与候选分值核对

第 25 轮用户选 A。同为达标必需项时，按当前玩法明确的攻略顺序提示。第 26 轮按委托补充处理方法。攻略写明同优先级时保留并列，只列出一组项目时标注“攻略未分先后”。表中“10 级候选”的书写顺序、每项分值和当前所缺等级均不能代替攻略顺序。

本轮逐项对照 [网页目录](../frontend/src/wuwa-guides-catalog.js)与 [QQ 快照](../src/game_assistant/qq/role_guides.json)。65 个形态的技能建议原文和来源 ID 均一致。同一形态即使在本表拆成两种玩法，也只有一段项目技能摘要。这里先核对文字，再看建议能否适用于具体玩法。

| 2026-12-20 项目摘要的写法 | 形态数 | 关联玩法候选数 | 核对方法 |
|---|---:|---:|---|
| 五项均用明确先后符号排列 | 26 | 35 | 保留先后，另查是否有玩法例外。例如穗穗的解放排在变奏前 |
| 完整列出五项且至少有一处明确并列 | 17 | 21 | 只保留原文写明的并列。露西的技能和回路并列，不影响解放在常态之前 |
| 文字分组、局部排序、只给目标或未列全 | 22 | 30 | 逐句核对。绯雪缺变奏位置，景燃给出具体等级，长离只列出优先培养的三项 |
| **合计** | **65** | **86** | 固有节点与五项计分技能分别处理。第 14 轮只统计没有等级和其他说明的 37 个形态，本轮覆盖全部摘要 |

**复核最可能影响下一步的差异。** 只比较每套模板“10 级候选”列中的技能。86 套中，4 套暂不设满级项，10 套只列一项。剩余 72 套可做以下对照。这里只检查候选之间的相对顺序，其他明确要求如 6 级、8 级及必需节点在实际推荐时仍须逐项检查。

| 从项目摘要读出的关系 | 套数 | 处理 |
|---|---:|---|
| 有先后且较早的项目分值不低于较晚项目 | 51 | 即使分值相同也能有先后。核准玩法后按攻略提示 |
| 10 级候选中至少两项明确并列 | 6 | 相里要、夏空、仇远、西格莉卡、椿的红发站场、洛可可。保留并列组与其他项目的先后 |
| 这些候选之间没有明确先后 | 12 | 散华、安可站场、长离、达妮娅、卜灵、秧秧、秋水气动接力、卡提希娅、维里奈、守岸人治疗、丹瑾、弗洛洛。先查同玩法补充资料，未核实时不指定唯一首选 |
| 摘要中排在前面的候选分值更低 | 3 | 鉴心大世界输出、男女湮灭漂泊者速切。下文按玩法复核，保留原候选分值 |

**湮灭漂泊者 1604、1605。** 本地共用摘要先列回路。[Prydwen 的分玩法顺序](https://www.prydwen.gg/wuthering-waves/characters/rover-havoc)明确区分速切与站场。速切优先解放再补回路，站场则先回路再解放。两行速切候选的解放 20 分、回路 15 分与速切的先后方向一致。两行站场候选均为 20 / 20，仍可提示回路在前。按此分别保留两种顺序供首版复核，不能把两个形态编号或网页与 QQ 当成独立来源。

**鉴心 1405。** 本地摘要先列回路。[Prydwen 的通用顺序](https://www.prydwen.gg/wuthering-waves/characters/jianxin)先列解放。[3.8 版攻略转载](https://shouyou.3dmgame.com/gl/644226.html)先列回路，注明来源为库街区，不额外算作一份独立原帖。[2024 年分主副输出的讨论](https://www.taptap.cn/moment/547936131249865620)也因职责不同给出两种顺序，只作为历史解释。现有证据不足以把“大世界输出”固定为其中一种。建议该玩法标注“回路、解放先后待核”，保留两项的满级候选和试算，不给普通玩家强推某项，也不改动聚怪与护盾玩法。

**为什么需要分开核对。** 假设鉴心大世界输出的回路、解放均为 9 级，其他计分项全满。按候选 15 / 20 分，两项各升 1 级分别加 1.67 和 2.22 分。当前为 96.11 分，先升回路为 97.78 分，先升解放为 98.33 分，两项都升完均为 100 分。这些数字只反映试算权重，无法证明哪项更适合当前输出循环。

本轮直接复核了上述外站文字。库街区两篇原帖在复查时未能直接读取，相关原帖内容以项目已保存的技能摘要为限。逐玩法核准时仍需查看适用版本、职责和具体原文。以上 72 套对照是资料筛查结果，不代表已有 72 套正式模板。

### 本地未分先后的 12 套玩法

2026-12-26 逐页查阅下表链接中的技能升级建议。顺序只摘取与本表“10 级候选”相交的部分。外站在两项之间还列了其他技能时，下表只比较这两项的相对次序。新增参考不指定主攻略、不自动启用模板，也不把原先待核的项目改成必满。

| 玩法与补充来源 | 同组候选的参考先后 | 采用范围或待核原因 |
|---|---|---|
| [散华 · 协奏速切](https://www.prydwen.gg/wuthering-waves/characters/sanhua) | 回 → 解 | 参考其快速完成协奏的玩法。保留其他项目的过渡建议 |
| [安可 · 站场输出](https://www.prydwen.gg/wuthering-waves/characters/encore) | 解 → 技 | 站场资料在二者间还列了回路。此处只取解放早于技能，回路是否列入核心仍待核。速切有另一套顺序 |
| [长离 · 速切输出](https://www.prydwen.gg/wuthering-waves/characters/changli) | 技 → 回 → 解 | 项目只列优先组，具体顺序来自补充来源。常、变仍按需 |
| [达妮娅 · 聚爆或集谐辅助输出](https://www.prydwen.gg/wuthering-waves/characters/denia) | 解 → 回 → 技 → 常 | 只作两种模态的共同参考，变奏过渡等级不变 |
| [卜灵 · 治疗辅助](https://www.prydwen.gg/wuthering-waves/characters/buling) | 常、变未分先后 | 外站解释了节省输出培养资源的取舍，不能用伤害差代替治疗需求 |
| [秧秧 · 聚怪回能](https://www.prydwen.gg/wuthering-waves/characters/yangyang) | 解 → 回 | 只取两项的相对顺序。外站将技能列在回路之前，项目摘要将它放在二者之后，额外项目单独复核 |
| [秋水 · 气动接力](https://www.prydwen.gg/wuthering-waves/characters/aalto) | 常 → 回 | 参考接力玩法，是否要求回路满级仍待核。不能套用低投入输出玩法 |
| [卡提希娅 · 双形态站场](https://www.prydwen.gg/wuthering-waves/characters/cartethyia) | 回 → 解 | 对应双形态循环，不改变本地其余技能的最低要求 |
| [维里奈 · 治疗增益](https://www.prydwen.gg/wuthering-waves/characters/verina) | 回 → 解 | 仅补充升级先后，不据此承诺治疗增量 |
| [守岸人 · 治疗续航](https://www.prydwen.gg/wuthering-waves/characters/the-shorekeeper) | 解、技未分先后 | 通用页将变奏放在第一位，缺少用这一次序判断治疗优先项的依据。保留本地固有技能优先的建议 |
| [丹瑾 · 重击输出](https://www.prydwen.gg/wuthering-waves/characters/danjin) | 回 → 技 → 解 | 玩法审核时核对重击循环。候选中解放分值较技能高，分值不直接决定顺序 |
| [弗洛洛 · 后台输出](https://www.prydwen.gg/wuthering-waves/characters/phrolova) | 解 → 常 → 回，变奏要求有分歧 | 本地列四项 10 级，外站认为变奏可暂缓。保留分歧，首版审核前不删掉原要求 |

以上 12 套中，9 套可为同组候选补上完整的相对顺序，弗洛洛仅先采用无争议部分作参考，卜灵和守岸人的治疗玩法继续保留未分先后。即使有先后也不代表存在已验证的材料投入回报。来源链与生效条件见[更新方案](role-scoring-wuwa-updates.md#自动更新推荐需要几份来源)。

## 切换玩法对分数的影响

第 22 轮选 A。首次按管理员指定的默认玩法评分，玩家手动改选后记住选择。下表的先后次序不代表默认玩法。21 个形态各有两套候选，其中 18 个形态的五项分值不同，另外 3 个形态只有推荐要求和建议不同。

| 相同等级下两套候选的最大分差 | 形态数 | 涉及形态 |
|---:|---:|---|
| 0 | 3 | 衍射漂泊者 1501、1502，桃祈 1601 |
| 5 | 7 | 安可 1203、布兰特 1206、渊武 1303、心 1311、鉴心 1405、尤诺 1410、菲比 1506 |
| 6 | 4 | 导电漂泊者 1309、1310，气动漂泊者 1406、1408 |
| 10 | 4 | 莫宁 1209、锁暝 1312、湮灭漂泊者 1604、1605 |
| 12.5 | 1 | 秋水 1403 |
| 15 | 1 | 椿 1603 |
| 19 | 1 | 守岸人 1505 |

固定角色、武器和五项技能等级，只换玩法。两套权重各合计 60，按技能逐项相减，将正差相加，就是在技能 1–10 级范围内的理论最大分差。因为每项线性计分，可以把正差对应的技能设为 10 级，负差对应的技能设为 1 级。本轮用每个形态的 32 种端点组合逐一复算。上表用于检查权重，不能据此推定普通玩家会差多少分。五项技能等级相同时，两套总分必然相同。

以守岸人为例，治疗续航与强化变奏输出的五项分值之差依次为 −5、+5、−5、+14、−9，最大分差为 19。角色和武器均为 90 级，五项技能为 1 / 10 / 6 / 10 / 1 时，实际差值为 `19 − 5 × 5/9 ≈ 16.22` 分。切换玩法时应显示当前采用的玩法名称，避免把这段分差记为培养变化。

以桃祈为例，两套候选的分值都是 5 / 15 / 20 / 15 / 5。无论当前等级如何，切换都不会改变主分。但低投入护盾方案暂不设必满技能，护盾兼副输出方案则建议练满回路，需分别判断推荐状态。

## 三个需要分玩法的例子

**布兰特 1206。** [库洛平台上的 Aznvasions 攻略](https://wuwaguide.kurogames.com/en/?role_id=1206&strategy_id=14062)建议把回路练满，副输出的常态和解放可以到 8 级，站场输出更重视常态 10 级。[Prydwen](https://www.prydwen.gg/wuthering-waves/characters/brant)也把回路和常态列在前面。两种玩法相同的总分可能对应不同的下一步。

| 角色和武器均 90 级，五项依次 8、1、10、8、1 | 分值 | 综合练度 | 只看已列出的等级建议 |
|---|---|---:|---|
| 副输出与续航 | 15 / 5 / 20 / 15 / 5 | 83.33 | 回路 10，常态、解放 8，已达到这三项建议 |
| 站场输出 | 20 / 5 / 20 / 10 / 5 | 83.33 | 常态 8 → 10 还可增加 4.44 分 |

两者均为 `40 + 20 + 30 × 7/9`。本例没有假设固有技能和属性节点齐全，不能据此给完整达标标记。

**心 1311。** [项目收录的技能段](https://www.kurobbs.com/forum/post/1555005846752059392)将回路、解放和变奏列为 10 级。[Prydwen](https://www.prydwen.gg/wuthering-waves/characters/hsin)与 [Mobalytics](https://mobalytics.gg/wuthering-waves/characters/hsin-build-guide)分模态讨论时，把变奏在同奏中列第三，在电磁中列最后。[技能说明](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1311?section=skills)也区分了同奏下强化变奏的触发。建议先保留同奏的三项，单独核对电磁是否仍要求变奏 10 级。角色、武器均 90，五项为 6、6、10、10、1 时，两个候选分别得 83.33 和 86.11。不能为了高分自动选择玩法。

**守岸人 1505。** [库街区 WIKI 攻略](https://wiki.kurobbs.com/mc/item/1340313641974501376)对治疗和输出给出不同顺序。[Prydwen](https://www.prydwen.gg/wuthering-waves/characters/the-shorekeeper)将变奏排在首位。讨论治疗时先看解放和共鸣技能，追求强化变奏伤害时另列一行。两种玩法都可以把固有技能作为单独的推荐要求。

## 先看哪些争议

| 争议 | 先核对的条目 |
|---|---|
| 提升治疗、挂效应或聚怪能力是否真的依赖对应技能等级 | 白芷、莫宁、鉴心、气动漂泊者两种形态、菲比、守岸人 |
| 常用操作实际属于哪一项技能树，站场或速切会不会改变优先级 | 炽霞、安可、嘉贝莉娜、秋水、陆·赫斯、椿 |
| 不同模态或输出目标能否沿用原建议 | 渊武、心、锁暝、衍射漂泊者两种形态 |

下表按属性分组，组内按 ID 排序。页面版本与原帖可能在之后更新，复核时请以该玩法、该版本的实际内容为准。

## 冷凝 · 9 个形态，9 条候选

| 形态 | 玩法 | 依据 | 10 级候选 | 常 / 技 / 回 / 解 / 变 | 其他建议与待核项 | 理由 | 来源 |
|---|---|---|---|---|---|---|---|
| 1102 散华 | 协奏速切 | 交叉建议 | 回、解 | 5 / 10 / 20 / 20 / 5 | 常、技、变可先到 6 | 解放铺冰，回路引爆。两段都参与短轴输出，过渡等级不作门槛。 | [项目 V3.1](https://www.kurobbs.com/forum/post/1482734021209260032) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/sanhua) |
| 1103 白芷 | 治疗续航 | 有分歧 | 解、技 | 5 / 15 / 15 / 20 / 5 | 另看固有节点 | 解放持续回复，技能主动抬血。库街区把回路排在前面，先核对本队消耗回路的频率。 | [项目 V3.3](https://www.kurobbs.com/forum/post/1501650748209541120) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/baizhi) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1347344108314509312) |
| 1104 凌阳 | 舞狮站场 | 交叉建议 | 回、解 | 5 / 5 / 20 / 20 / 10 | 变奏衔接 | 回路接舞狮状态，解放帮助启动。变奏能启动循环，不据此要求满级。 | [项目 V2.4](https://www.kurobbs.com/forum/post/1387710826924425216) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/lingyang) |
| 1105 折枝 | 后台协同 | 交叉建议 | 解、回 | 6 / 6 / 18 / 24 / 6 | 常、技、变按需，另看固有 | 协同输出依赖解放，回路参与强化技能循环。两份攻略都允许其余三项后补。 | [项目 V3.5](https://www.kurobbs.com/forum/post/1535802975850737664) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/zhezhi) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1269802618305703936) |
| 1106 釉瑚 | 治疗与协同辅助 | 交叉建议 | 技、回 | 5 / 20 / 20 / 10 / 5 | 解放可补 | 技能和完成四次鉴赏后的回路均关系治疗。选取古物的操作价值与解放等级分开看。 | [项目 V2.0](https://www.kurobbs.com/forum/post/1332056830633062400) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/youhu) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1287721354505175040) |
| 1107 珂莱塔 | 远程爆发 | 交叉建议 | 解、技 | 5 / 18 / 12 / 20 / 5 | 常、变可后补 | 围绕解放窗口和共鸣技能输出。先练这两项，回路仍有独立分值。 | [项目 V2.3](https://www.kurobbs.com/forum/post/1374665434224709632) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/carlotta) |
| 1108 绯雪 | 霜渐输出 | 交叉建议 | 解、回、常 | 15 / 5 / 15 / 20 / 5 | 技、变要求待核 | 两份攻略都重视解放，常态与回路顺序不同。本地漏列变奏，参考外部建议保留低分。 | [项目 V3.6](https://www.kurobbs.com/forum/post/1547039061271998464) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/hiyuki) · [游侠](https://m.ali213.net/news/gl2605/1769859.html) |
| 1109 洛瑟菈 | 霜渐或声骸副输出 | 攻略明示 | 解、回 | 5 / 12 / 18 / 20 / 5 | 技可补 | 本地与中文攻略侧重解放和回路，后者建议优先练满两项。外部将共鸣技能列在回路前，保留分歧。 | [项目 V3.4](https://www.kurobbs.com/forum/post/1515309477273919488) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/lucilla) · [17173](https://news.17173.com/content/06142026/051155647.shtml) |
| 1110 穗穗 | 治疗与增益 | 攻略明示 | 解、变 | 5 / 10 / 5 / 20 / 20 | 技 8–10，回 6–8，常 1–6 | 本地直接列出五项范围。外部强调变奏时考察个人输出，不能据此取消治疗方案的解放要求。 | [项目 V3.5](https://www.kurobbs.com/forum/post/1533054619949035520) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/suisui) |

## 热熔 · 11 个形态，14 条候选

| 形态 | 玩法 | 依据 | 10 级候选 | 常 / 技 / 回 / 解 / 变 | 其他建议与待核项 | 理由 | 来源 |
|---|---|---|---|---|---|---|---|
| 1202 炽霞 | 持续射击 | 有分歧 | 回 | 10 / 15 / 20 / 10 / 5 | 技、常与解放次序待核 | 项目先列技、常。长按后的咔咔压制与轰轰列在回路下，故先提回路，解放是否必满待核。 | [项目 未标版本](https://www.kurobbs.com/forum/post/1243690552765030400) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/chixia) · [BWIKI](https://wiki.biligame.com/wutheringwaves/%E5%85%B1%E9%B8%A3%E8%80%85/%E7%82%BD%E9%9C%9E) · [技能说明](https://wutheringwaves.wiki.gg/wiki/Chixia/Combat) |
| 1203 安可 | 站场输出 | 交叉建议 | 解、技 | 5 / 15 / 15 / 20 / 5 | 变奏可先到 6 | 解放改变站场攻击，技能补充爆发。回路与技能接近，先沿用本地优先项。 | [项目 V3.1](https://www.kurobbs.com/forum/post/1481734634795802624) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/encore) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1341478893859991552) |
| 1203 安可 | 速切输出 | 有分歧 | 技、回 | 5 / 20 / 15 / 15 / 5 | 变奏可先到 6 | 速切更常利用共鸣技能和回路重击。是否仍要求解放满级取决于每轮实际开大的次数。 | [项目 V3.1](https://www.kurobbs.com/forum/post/1481734634795802624) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/encore) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1341478893859991552) |
| 1204 莫特斐 | 协同副输出 | 交叉建议 | 解、回 | 10 / 5 / 20 / 20 / 5 | 常态补协奏 | 解放承担后台协同攻击，回路的强化技能补充短轴。常态用于衔接，不作满级要求。 | [项目 V2.6](https://www.kurobbs.com/forum/post/1414939414137597952) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/mortefi) |
| 1205 长离 | 速切输出 | 交叉建议 | 技、回、解 | 5 / 20 / 15 / 15 / 5 | 常、变按需 | 技能进入心眼，回路重击消耗离火，解放补充爆发。保留此前长离对照的五项分值。 | [项目 V3.5](https://www.kurobbs.com/forum/post/1531013660918558720) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/changli) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1262882649069621248) |
| 1206 布兰特 | 副输出与续航 | 攻略明示 | 回 | 15 / 5 / 20 / 15 / 5 | 常、解建议 8，技可先到 6 | 锚击和护盾受回路影响。副输出手法很少单放普通共鸣技能，把回路放在首位。 | [项目 V2.5](https://www.kurobbs.com/forum/post/1409196509824118784) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/brant) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1345395094353739776) · [库洛社区攻略](https://wuwaguide.kurogames.com/en/?role_id=1206&strategy_id=14062) |
| 1206 布兰特 | 站场输出 | 攻略明示 | 回、常 | 20 / 5 / 20 / 10 / 5 | 解放兼顾续航 | 站场增加空中连段的比重，常态与回路并重。普通技能与锚击不能合算。 | [项目 V2.5](https://www.kurobbs.com/forum/post/1409196509824118784) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/brant) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1345395094353739776) · [库洛社区攻略](https://wuwaguide.kurogames.com/en/?role_id=1206&strategy_id=14062) |
| 1207 露帕 | 热熔队接力 | 交叉建议 | 变、解 | 5 / 5 / 10 / 20 / 20 | 回路补爆发 | 入场攻击和解放覆盖接力窗口。两份攻略前两项相同但顺序互换，建议同权。 | [项目 V2.4](https://www.kurobbs.com/forum/post/1392894646062997504) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/lupa) |
| 1208 嘉贝莉娜 | 声骸输出 | 有分歧 | 回 | 15 / 5 / 20 / 15 / 5 | 常态、解放优先级待核 | 强化状态消耗回路资源。库街区侧重常态，本地与外部更重视解放，暂只认回路为共同候选。 | [项目 V2.7](https://www.kurobbs.com/forum/post/1425841489135284224) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/galbrena) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1421534166769135616) |
| 1209 莫宁 | 治疗与增益 | 有分歧 | 回、解 | 5 / 10 / 20 / 20 / 5 | 技可到 8，暂不设门槛 | 谐振场治疗与解放强化要分开看。解放能强化领域，不等于升级会增加等比例治疗。 | [项目 未标版本](https://www.kurobbs.com/forum/post/1556120635056488448) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/mornye) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1450552729264627712) · [游侠](https://m.ali213.net/news/gl2601/1736993.html) · [Mobalytics](https://mobalytics.gg/wuthering-waves/characters/mornye-build-guide) |
| 1209 莫宁 | 速切补伤 | 交叉建议 | 解 | 10 / 5 / 15 / 20 / 10 | 以个人输出为目标 | 短轴补伤主要抓解放窗口。这个建议限补伤玩法，不替代治疗路线。 | [项目 未标版本](https://www.kurobbs.com/forum/post/1556120635056488448) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/mornye) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1450552729264627712) · [游侠](https://m.ali213.net/news/gl2601/1736993.html) · [Mobalytics](https://mobalytics.gg/wuthering-waves/characters/mornye-build-guide) |
| 1210 爱弥斯 | 震谐或聚爆输出 | 交叉建议 | 回、解 | 5 / 10 / 20 / 20 / 5 | 两种队伍暂共用分值 | 两种模态的循环都围绕回路和后段解放。共鸣技能可补，不把队伍的效应类型换成技能权重。 | [项目 V3.5](https://www.kurobbs.com/forum/post/1531919072346259456) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/aemeath) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1463260295867838464) |
| 1211 达妮娅 | 聚爆或集谐辅助输出 | 攻略明示 | 解、回、技、常 | 12 / 12 / 16 / 16 / 4 | 变奏先到 6 | 本地明确列出四项 10 级。两种模态均需积攒资源进入爆发阶段，变奏先到 6 级，暂不作达标门槛。 | [项目 V3.3](https://www.kurobbs.com/forum/post/1507001114122801152) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/denia) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1491817998847401984) |
| 1212 景燃 | 双形态输出 | 攻略明示 | 回 | 10 / 12 / 20 / 13 / 5 | 解、技 8–10，常 6，变 1–6 | 回路重击切换形态。保留原推荐范围，不能把两项 8–10 直接改成必须 10。 | [项目 V3.6](https://www.kurobbs.com/forum/post/1547593691415252992) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/jingran) |

## 导电 · 12 个形态，17 条候选

| 形态 | 玩法 | 依据 | 10 级候选 | 常 / 技 / 回 / 解 / 变 | 其他建议与待核项 | 理由 | 来源 |
|---|---|---|---|---|---|---|---|
| 1301 卡卡罗 | 解放站场 | 交叉建议 | 回、解 | 5 / 10 / 20 / 20 / 5 | 技能补充 | 解放提供站场窗口，回路重击是窗口内的主要目标。优先保证两棵技能树。 | [项目 V2.1](https://www.kurobbs.com/forum/post/1350822799792644096) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/calcharo) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1242295483584421888) |
| 1302 吟霖 | 后台协同 | 交叉建议 | 回、技 | 5 / 15 / 20 / 15 / 5 | 解放补伤 | 先靠技能建立标记，再用回路重击转入后台协同。解放保留分值，暂不设必满。 | [项目 V2.3](https://www.kurobbs.com/forum/post/1365624920739274752) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/yinlin) |
| 1303 渊武 | 今汐队挂协同 | 低投入 | 暂不设 | 5 / 20 / 15 / 15 / 5 | 核实固有节点和协同范围 | 短暂出场放雷楔即可承担协同任务。技能提高个人伤害，不能仅凭出场频率要求满级。 | [项目 V2.0](https://www.kurobbs.com/forum/post/1326375825708470272) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/yuanwu) |
| 1303 渊武 | 个人补伤 | 有分歧 | 技、解 | 5 / 20 / 10 / 20 / 5 | 回路可补 | 技能负责雷楔输出，解放贡献爆发。两份排序前两项互换，只在补伤玩法中并列。 | [项目 V2.0](https://www.kurobbs.com/forum/post/1326375825708470272) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/yuanwu) |
| 1305 相里要 | 解放爆发 | 攻略明示 | 回、解 | 5 / 10 / 20 / 20 / 5 | 其余可后补 | 本地明确要求回路和解放优先 10 级，外部也把这两项放在首位。 | [项目 V3.5](https://www.kurobbs.com/forum/post/1524562860087676928) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/xiangli-yao) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1339686820971888640) |
| 1306 奥古斯塔 | 站场爆发 | 交叉建议 | 解、回 | 10 / 5 / 20 / 20 / 5 | 常态补伤 | 先积攒资源，再接强化连段与后续解放。常态保留第三档分值。 | [项目 V3.0](https://www.kurobbs.com/forum/post/1463145201967538176) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/augusta) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1408932703438090240) |
| 1307 卜灵 | 治疗辅助 | 交叉建议 | 常、变 | 20 / 5 / 10 / 5 / 20 | 技、回、解先到 6 | 以重击持续回复和变奏入场治疗为目标。个人输出排序不能替代治疗路线。 | [项目 V3.2](https://www.kurobbs.com/forum/post/1485683009117618176) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/buling) · [巴哈姆特](https://forum.gamer.com.tw/C.php?bsn=74934&snA=14283) |
| 1308 丽贝卡 | 重击接力 | 交叉建议 | 回、解 | 10 / 5 / 20 / 20 / 5 | 常态补伤 | 两种状态积累资源后接回路重击和解放收尾。两份排序对前两项的先后不同。 | [项目 V3.4](https://www.kurobbs.com/forum/post/1513661661675110400) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/rebecca) |
| 1309 导电漂泊者·男 | 导电接力 | 交叉建议 | 回、解 | 10 / 5 / 20 / 20 / 5 | 另看固有节点 | 围绕蓄满后的强化技能与解放进行接力。常态可以补伤，不按已解锁链数给额外分。 | [项目 未标版本](https://www.kurobbs.com/forum/post/1530289317926682624) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/rover-electro) |
| 1309 导电漂泊者·男 | 导电站场 | 交叉建议 | 回、解 | 6 / 6 / 24 / 18 / 6 | 其余可后补 | 站场主要看强化回路和解放，外部对常态及普通技能升级的评价低于接力玩法。 | [项目 未标版本](https://www.kurobbs.com/forum/post/1530289317926682624) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/rover-electro) |
| 1310 导电漂泊者·女 | 导电接力 | 交叉建议 | 回、解 | 10 / 5 / 20 / 20 / 5 | 另看固有节点 | 围绕蓄满后的强化技能与解放进行接力。常态可以补伤，不按已解锁链数给额外分。 | [项目 未标版本](https://www.kurobbs.com/forum/post/1530289317926682624) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/rover-electro) |
| 1310 导电漂泊者·女 | 导电站场 | 交叉建议 | 回、解 | 6 / 6 / 24 / 18 / 6 | 其余可后补 | 站场主要看强化回路和解放，外部对常态及普通技能升级的评价低于接力玩法。 | [项目 未标版本](https://www.kurobbs.com/forum/post/1530289317926682624) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/rover-electro) |
| 1311 心 | 同奏 | 攻略明示 | 回、解、变 | 10 / 5 / 20 / 15 / 10 | 常 6–10，技 6 | 项目给出三项 10 级，同奏能连续触发特殊变奏。保留明确的常态和技能推荐。 | [项目 V3.7](https://www.kurobbs.com/forum/post/1555005846752059392) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/hsin) · [Mobalytics](https://mobalytics.gg/wuthering-waves/characters/hsin-build-guide) · [技能说明](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1311?section=skills) |
| 1311 心 | 电磁 | 有分歧 | 回、解 | 12 / 8 / 20 / 15 / 5 | 常 6–10，技 6，变奏待核 | 本地把变奏统一列为 10 级，两份分模态攻略将其排在电磁末位。保留争议，不直接改掉原要求。 | [项目 V3.7](https://www.kurobbs.com/forum/post/1555005846752059392) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/hsin) · [Mobalytics](https://mobalytics.gg/wuthering-waves/characters/hsin-build-guide) · [技能说明](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1311?section=skills) |
| 1312 锁暝 | 同奏副输出 | 有分歧 | 回、解 | 10 / 5 / 20 / 15 / 10 | 常、变门槛待核 | 同奏侧重快速完成两轮延奏。分玩法资料提高了解放和变奏的优先级。 | [项目 V3.7](https://www.kurobbs.com/forum/post/1562786072660774912) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/suoming) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1546618204933619712) · [游侠](https://m.ali213.net/news/gl2610/1817555.html) |
| 1312 锁暝 | 站场输出 | 交叉建议 | 常、回 | 20 / 5 / 20 / 10 / 5 | 解放补伤 | 主输出优先常态的例外同时见于本地和外部。回路仍是另一项优先技能。 | [项目 V3.7](https://www.kurobbs.com/forum/post/1562786072660774912) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/suoming) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1546618204933619712) · [游侠](https://m.ali213.net/news/gl2610/1817555.html) |
| 1504 灯灯 | 切换形态副输出 | 交叉建议 | 回、解 | 10 / 10 / 20 / 15 / 5 | 常、技排序依手法 | 形态切换和解放是主要投入。另有常态优先的玩法，暂不把常态定为必满。 | [项目 V1.4](https://www.kurobbs.com/forum/post/1316765770964029440) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/lumi) · [TapTap](https://www.taptap.cn/app/234280/strategy/entity-collection/349221) |

## 气动 · 12 个形态，17 条候选

| 形态 | 玩法 | 依据 | 10 级候选 | 常 / 技 / 回 / 解 / 变 | 其他建议与待核项 | 理由 | 来源 |
|---|---|---|---|---|---|---|---|
| 1402 秧秧 | 聚怪回能 | 交叉建议 | 解、回 | 5 / 10 / 20 / 20 / 5 | 常、变先到 6 | 解放用于聚怪，回路攻击加快协奏。回能来自延奏，不能把技能等级换算成回能增幅。 | [项目 V3.2](https://www.kurobbs.com/forum/post/1484682135186546688) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/yangyang) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1348300375970676736) |
| 1403 秋水 | 低投入输出 | 交叉建议 | 常 | 30 / 7.5 / 7.5 / 7.5 / 7.5 | 其他低投入 | 本地只强调常态输出。四项低投入技能同权，仍保留培养空间。 | [项目 V2.0](https://www.kurobbs.com/forum/post/1331326501964099584) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/aalto) |
| 1403 秋水 | 气动接力 | 有分歧 | 常、回 | 20 / 10 / 15 / 10 / 5 | 回路门槛待核 | 接力会利用穿雾攻击和短轴协奏。与本地低投入玩法不同，回路是否必满待核。 | [项目 V2.0](https://www.kurobbs.com/forum/post/1331326501964099584) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/aalto) |
| 1404 忌炎 | 站场输出 | 交叉建议 | 回、解 | 5 / 10 / 20 / 20 / 5 | 技补伤，常、变后补 | 项目侧重回路，外部侧重解放状态。开场爆发和状态内输出分属两项，不能按普攻按键判断。 | [项目 未标版本](https://www.kurobbs.com/forum/post/1526251189796401152) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/jiyan) |
| 1405 鉴心 | 聚怪与护盾 | 交叉建议 | 回、解 | 5 / 10 / 20 / 20 / 5 | 先看盾量需求 | 回路负责蓄力护盾，解放负责聚怪及伤害。只需聚怪时，解放等级不应按伤害要求套用。 | [项目 未标版本](https://www.kurobbs.com/forum/post/1259309786184110080) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/jianxin) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1343035699837104128) · [TapTap](https://www.taptap.cn/moment/542496000997068676) |
| 1405 鉴心 | 大世界输出 | 有分歧 | 回、解 | 10 / 10 / 15 / 20 / 5 | 常、技顺序待核 | 输出方案更看重解放爆发，项目另有回路优先顺序。两项分差暂作对照。 | [项目 未标版本](https://www.kurobbs.com/forum/post/1259309786184110080) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/jianxin) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1343035699837104128) · [TapTap](https://www.taptap.cn/moment/542496000997068676) |
| 1406 气动漂泊者·男 | 风蚀治疗 | 有分歧 | 回、解 | 5 / 10 / 20 / 20 / 5 | 治疗与效应转化分开 | 回路空中攻击和解放都能治疗，技能参与效应转化。项目两条排序不同，暂不对技能另设满级要求。 | [项目 V2.4](https://www.kurobbs.com/forum/post/1385769593704083456) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/rover-aero) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1353018756396130304) · [游民星空](https://www.gamersky.com/handbook/202503/1904326.shtml) |
| 1406 气动漂泊者·男 | 气动副输出 | 交叉建议 | 回、解 | 6 / 6 / 24 / 18 / 6 | 技能可补 | 蓄满后施放强化技能，优先回路，其次解放。两种性别的相同玩法采用同组候选值。 | [项目 V2.4](https://www.kurobbs.com/forum/post/1385769593704083456) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/rover-aero) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1353018756396130304) · [游民星空](https://www.gamersky.com/handbook/202503/1904326.shtml) |
| 1407 夏空 | 风蚀接力 | 交叉建议 | 解、回、常 | 15 / 5 / 15 / 20 / 5 | 技、变可后补 | 常态末段与变奏积攒资源，回路重击接解放。主要升级项按本地并列关系处理。 | [项目 V2.6](https://www.kurobbs.com/forum/post/1415702358811144192) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/ciaccona) |
| 1408 气动漂泊者·女 | 风蚀治疗 | 有分歧 | 回、解 | 5 / 10 / 20 / 20 / 5 | 治疗与效应转化分开 | 回路空中攻击和解放都能治疗，技能参与效应转化。项目两条排序不同，暂不对技能另设满级要求。 | [项目 V2.2](https://www.kurobbs.com/forum/post/1354967413796749312) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/rover-aero) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1353018756396130304) · [游民星空](https://www.gamersky.com/handbook/202503/1904326.shtml) |
| 1408 气动漂泊者·女 | 气动副输出 | 交叉建议 | 回、解 | 6 / 6 / 24 / 18 / 6 | 技能可补 | 蓄满后施放强化技能，优先回路，其次解放。两种性别的相同玩法采用同组候选值。 | [项目 V2.2](https://www.kurobbs.com/forum/post/1354967413796749312) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/rover-aero) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1353018756396130304) · [游民星空](https://www.gamersky.com/handbook/202503/1904326.shtml) |
| 1409 卡提希娅 | 双形态站场 | 交叉建议 | 回、解 | 10 / 5 / 20 / 20 / 5 | 常态高于普通技能 | 本体积攒剑影后进入强化阶段。项目把回路、解放放在优先组，普通技能和常态不都设满级要求。 | [项目 V3.4](https://www.kurobbs.com/forum/post/1520026067952447488) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/cartethyia) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1380402055999631360) |
| 1410 尤诺 | 重击辅助 | 交叉建议 | 回、解 | 5 / 5 / 20 / 20 / 10 | 变奏衔接 | 短轴接力以回路和解放为主，外部认为其余技能可以节省资源。 | [项目 V3.3](https://www.kurobbs.com/forum/post/1505188550595227648) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/iuno) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1416782136509804544) |
| 1410 尤诺 | 站场输出 | 交叉建议 | 回、解 | 10 / 5 / 20 / 20 / 5 | 常态补伤 | 站场有更多常态输出，调高常态的相对分值，仍保留回路、解放两项核心。 | [项目 V3.3](https://www.kurobbs.com/forum/post/1505188550595227648) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/iuno) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1416782136509804544) |
| 1411 仇远 | 声骸队接力 | 交叉建议 | 回、解 | 5 / 7.5 / 20 / 20 / 7.5 | 技能与变奏并列 | 解放后接回路重击。两份攻略对回路优先程度有差异，暂保留本地两项并列。 | [项目 V3.2](https://www.kurobbs.com/forum/post/1489239374864846848) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/qiuyuan) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1421534061751181312) |
| 1412 西格莉卡 | 符文输出 | 交叉建议 | 回、解、常 | 15 / 5 / 20 / 15 / 5 | 技、变可后补 | 常态参与符文循环，回路强化技能承担主要输出。解放与常态按本地并列处理。 | [项目 V3.2](https://www.kurobbs.com/forum/post/1484106872952324096) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/sigrika) |
| 1413 清宵 | 站场输出 | 交叉建议 | 回、解 | 10 / 5 / 20 / 20 / 5 | 常态补伤 | 常态长按是操作方式，升级顺序仍以回路和解放为先。两份资料都把普通技能、变奏放在后面。 | [项目 V3.6](https://www.kurobbs.com/forum/post/1539940888223977472) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/qingxiao) |

## 衍射 · 11 个形态，15 条候选

| 形态 | 玩法 | 依据 | 10 级候选 | 常 / 技 / 回 / 解 / 变 | 其他建议与待核项 | 理由 | 来源 |
|---|---|---|---|---|---|---|---|
| 1304 今汐 | 共鸣技能爆发 | 交叉建议 | 回、解 | 5 / 10 / 20 / 20 / 5 | 另看固有节点 | 高倍率爆发主要随回路成长。共鸣技能伤害加成并不等于要把普通共鸣技能列为第三项必满。 | [项目 V3.5](https://www.kurobbs.com/forum/post/1530127041751773184) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/jinhsi) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1249040336606580736) · [TapTap](https://www.taptap.cn/moment/556802174001089124) |
| 1501 衍射漂泊者·男 | 光噪辅助 | 低投入 | 暂不设 | 5 / 10 / 20 / 20 / 5 | 暂不设满级要求 | 强化技能与解放用于挂光噪。能完成挂效应的任务，不等于要把个人伤害倍率练满。 | [项目 V2.0](https://www.kurobbs.com/forum/post/1329496629260201984) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/rover-spectro) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1343327639415111680) · [TapTap](https://www.taptap.cn/moment/720704722784224937) · [TapTap 输出](https://www.taptap.cn/moment/632322734075940633) |
| 1501 衍射漂泊者·男 | 个人输出 | 有分歧 | 解、回 | 5 / 10 / 20 / 20 / 5 | 常态门槛待核 | 本地列解放和技能在前，强化技能属于回路派生。输出手法中常态是否也应必满仍有分歧。 | [项目 V2.0](https://www.kurobbs.com/forum/post/1329496629260201984) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/rover-spectro) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1343327639415111680) · [TapTap](https://www.taptap.cn/moment/720704722784224937) · [TapTap 输出](https://www.taptap.cn/moment/632322734075940633) |
| 1502 衍射漂泊者·女 | 光噪辅助 | 低投入 | 暂不设 | 5 / 10 / 20 / 20 / 5 | 暂不设满级要求 | 强化技能与解放用于挂光噪。能完成挂效应的任务，不等于要把个人伤害倍率练满。 | [项目 V2.0](https://www.kurobbs.com/forum/post/1329496629260201984) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/rover-spectro) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1343327639415111680) · [TapTap](https://www.taptap.cn/moment/720704722784224937) · [TapTap 输出](https://www.taptap.cn/moment/632322734075940633) |
| 1502 衍射漂泊者·女 | 个人输出 | 有分歧 | 解、回 | 5 / 10 / 20 / 20 / 5 | 常态门槛待核 | 本地列解放和技能在前，强化技能属于回路派生。输出手法中常态是否也应必满仍有分歧。 | [项目 V2.0](https://www.kurobbs.com/forum/post/1329496629260201984) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/rover-spectro) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1343327639415111680) · [TapTap](https://www.taptap.cn/moment/720704722784224937) · [TapTap 输出](https://www.taptap.cn/moment/632322734075940633) |
| 1503 维里奈 | 治疗增益 | 交叉建议 | 回、解 | 5 / 10 / 20 / 20 / 5 | 先核对治疗需求 | 消耗回路资源提供回复，解放提供持续治疗。这个模板衡量治疗培养，不把延奏增伤折成分数。 | [项目 V3.1](https://www.kurobbs.com/forum/post/1483653240678543360) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/verina) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1340013214405324800) |
| 1505 守岸人 | 治疗续航 | 交叉建议 | 解、技 | 5 / 15 / 5 / 20 / 15 | 固有节点单列，变奏可补 | 解放领域持续治疗，技能主动治疗。外部偏伤害的强化变奏顺序不能替代治疗需求。 | [项目 V3.5](https://www.kurobbs.com/forum/post/1535512133734244352) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/the-shorekeeper) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1340313641974501376) |
| 1505 守岸人 | 强化变奏输出 | 有分歧 | 变 | 10 / 10 / 10 / 6 / 24 | 技能与回路次序待核 | 只在追求强化入场伤害时优先变奏。外部推荐技能，库街区输出路线把回路提前。 | [项目 V3.5](https://www.kurobbs.com/forum/post/1535512133734244352) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/the-shorekeeper) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1340313641974501376) |
| 1506 菲比 | 赦罪输出 | 交叉建议 | 回、解 | 5 / 10 / 20 / 20 / 5 | 普通技能衔接 | 以强化重击与解放伤害为主。不能仅因操作频繁就上调常态攻击的满级要求。 | [项目 V3.2](https://www.kurobbs.com/forum/post/1489191279164276736) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/phoebe) |
| 1506 菲比 | 光噪辅助 | 有分歧 | 回 | 5 / 15 / 20 / 15 / 5 | 解放是否必满待核 | 以给赞妮铺光噪为目标，需要分清挂效应和角色自身的伤害收益。建议先核对回路。 | [项目 V3.2](https://www.kurobbs.com/forum/post/1489191279164276736) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/phoebe) |
| 1507 赞妮 | 光噪站场 | 交叉建议 | 回、解 | 5 / 10 / 20 / 20 / 5 | 技、常、变后补 | 积累资源后进入强化状态持续输出，外部明确区分了另外三项较低的升级收益。 | [项目 V3.2](https://www.kurobbs.com/forum/post/1493224033373999104) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/zani) |
| 1509 琳奈 | 接力增益 | 交叉建议 | 回、常、解 | 15 / 5 / 20 / 15 / 5 | 技、变后补 | 本地把常态排在解放之前，外部反过来。两项同权，回路优先。 | [项目 V3.5](https://www.kurobbs.com/forum/post/1529097394504499200) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/lynae) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1450552985269256192) |
| 1510 陆·赫斯 | 空中输出 | 有分歧 | 技 | 15 / 20 / 5 / 15 / 5 | 常、解门槛待核 | 本地强调常态与技能，外部两份排序都将解放列第二。技能先列核心，另两项保留分值。 | [项目 V3.5](https://www.kurobbs.com/forum/post/1525102733102125056) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/luuk-herssen) · [Mobalytics](https://mobalytics.gg/wuthering-waves/characters/luuk-herssen-build-guide) |
| 1511 露西 | 站场输出 | 交叉建议 | 解、常 | 20 / 7.5 / 7.5 / 20 / 5 | 技、回并列后补 | 回路与技能参与循环，升级贡献低于解放与常态。并列第三不自动变成四项必满。 | [项目 V3.4](https://www.kurobbs.com/forum/post/1514667507295838208) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/lucy) |
| 1512 莉莉 | 治疗与接力 | 攻略明示 | 回、解、变 | 5 / 5 / 20 / 15 / 15 | 常、技 1–6 | 本地明确要求三项 10 级。外部把解放等级与治疗需求联系起来，不把纯伤害取舍用于此玩法。 | [项目 V3.8](https://www.kurobbs.com/forum/post/1570399787381628928) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/lily) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1568035825383555072) |

## 湮灭 · 10 个形态，14 条候选

| 形态 | 玩法 | 依据 | 10 级候选 | 常 / 技 / 回 / 解 / 变 | 其他建议与待核项 | 理由 | 来源 |
|---|---|---|---|---|---|---|---|
| 1508 千咲 | 负面效应接力 | 交叉建议 | 回、解 | 10 / 5 / 20 / 20 / 5 | 固有节点单列 | 围绕强化链锯与解放完成短轴，常态排在其后。技能与变奏按本地并列处理。 | [项目 V3.3](https://www.kurobbs.com/forum/post/1509863200259584000) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/chisa) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1437636572639440896) |
| 1601 桃祈 | 低投入护盾 | 低投入 | 暂不设 | 5 / 15 / 20 / 15 / 5 | 先到 6，不设满级门槛 | 以提供护盾和延奏为目标。本地把 6 级作为先行建议，外部把护盾相关的回路和技能提前。 | [项目 V3.2](https://www.kurobbs.com/forum/post/1489359480185950208) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/taoqi) · [3DM](https://shouyou.3dmgame.com/gl/616785.html) · [17173](https://news.17173.com/z/mingchao/content/11182024/222047794.shtml) |
| 1601 桃祈 | 护盾兼副输出 | 攻略明示 | 回 | 5 / 15 / 20 / 15 / 5 | 技能适当提升 | 副输出攻略明确推荐点满回路。解放与技能都保留分值，不沿用低投入的等级建议。 | [项目 V3.2](https://www.kurobbs.com/forum/post/1489359480185950208) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/taoqi) · [3DM](https://shouyou.3dmgame.com/gl/616785.html) · [17173](https://news.17173.com/z/mingchao/content/11182024/222047794.shtml) |
| 1602 丹瑾 | 重击输出 | 交叉建议 | 回、技、解 | 7 / 13 / 20 / 15 / 5 | 变奏低投入 | 技能和常态穿插积攒资源，回路重击承担主要输出，解放用于爆发。本地也把三项放在优先组。 | [项目 V3.1](https://www.kurobbs.com/forum/post/1482075267372335104) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/danjin) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1233430505140629504) |
| 1603 椿 | 红发站场 | 交叉建议 | 技、回、解 | 5 / 20 / 15 / 15 / 5 | 白发手法另列 | 主要靠强化技能和回路循环。红发常用手法对常态树需求低，避免用普攻伤害占比替代技能等级。 | [项目 V2.2](https://www.kurobbs.com/forum/post/1354908038546968576) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/camellya) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1341065548540280832) |
| 1603 椿 | 白发追击 | 有分歧 | 常、技 | 20 / 20 / 7.5 / 7.5 / 5 | 回路和解放仍可补 | 白发追击会使用常态树。库街区将常态和技能并列，是否要求两项都满仍待确认。 | [项目 V2.2](https://www.kurobbs.com/forum/post/1354908038546968576) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/camellya) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1341065548540280832) |
| 1604 湮灭漂泊者·男 | 湮灭站场 | 交叉建议 | 回、解 | 10 / 5 / 20 / 20 / 5 | 常态补伤 | 强化状态承担持续输出，回路与解放为主。保留常态在站场中的培养空间。 | [项目 未标版本](https://www.kurobbs.com/forum/post/1581768994729197568) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/rover-havoc) |
| 1604 湮灭漂泊者·男 | 湮灭速切 | 交叉建议 | 解、回 | 5 / 10 / 15 / 20 / 10 | 技、变衔接 | 速切缩短强化站场时间，解放的相对分值提高。两个编号均保留此选择。 | [项目 未标版本](https://www.kurobbs.com/forum/post/1581768994729197568) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/rover-havoc) |
| 1605 湮灭漂泊者·女 | 湮灭站场 | 交叉建议 | 回、解 | 10 / 5 / 20 / 20 / 5 | 常态补伤 | 强化状态承担持续输出，回路与解放为主。保留常态在站场中的培养空间。 | [项目 未标版本](https://www.kurobbs.com/forum/post/1581768994729197568) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/rover-havoc) |
| 1605 湮灭漂泊者·女 | 湮灭速切 | 交叉建议 | 解、回 | 5 / 10 / 15 / 20 / 10 | 技、变衔接 | 速切缩短强化站场时间，解放的相对分值提高。两个编号均保留此选择。 | [项目 未标版本](https://www.kurobbs.com/forum/post/1581768994729197568) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/rover-havoc) |
| 1606 洛可可 | 聚怪接力 | 交叉建议 | 回、解 | 5 / 10 / 20 / 20 / 5 | 常、变后补 | 回路落地攻击与解放是共同优先项。第三顺位的技能没有证据要求满级。 | [项目 V2.5](https://www.kurobbs.com/forum/post/1399854338041167872) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/roccia) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1331351166612799488) |
| 1607 坎特蕾拉 | 协同与声骸伤害 | 交叉建议 | 回、解、技 | 5 / 15 / 20 / 15 / 5 | 常、变后补 | 围绕回路和多次声骸技能触发，普通技能与解放在两个来源中互换次序，暂各给 15 分。 | [项目 V2.5](https://www.kurobbs.com/forum/post/1405488970391773184) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/cantarella) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1352323980757827584) |
| 1608 弗洛洛 | 后台输出 | 攻略明示 | 解、回、常、变 | 12 / 4 / 16 / 16 / 12 | 技 6 为过渡 | 本地明确列出四项 10 级。外部认为变奏可节省材料，保留原文等级并提示这项差异。 | [项目 V3.3](https://www.kurobbs.com/forum/post/1506945498058407936) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/phrolova) |
| 1610 秧秧·玄翎 | 湮灭效应输出 | 交叉建议 | 回、解 | 10 / 5 / 20 / 20 / 5 | 常、变后补 | 优先积攒羽翎资源并接解放。普通技能升级收益低，不能套用气动秧秧的加点。 | [项目 V3.5](https://www.kurobbs.com/forum/post/1525073254006886400) · [Prydwen](https://www.prydwen.gg/wuthering-waves/characters/yangyang-xuanling) · [库街区 WIKI](https://wiki.kurobbs.com/mc/item/1520510765616492544) |
