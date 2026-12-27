# 异环战绩字段复核

2026-12-27 · [逐角色筛选](role-scoring-nte-screening.md) · [讨论稿](role-scoring-nte.md) · [本仓解析](../src/game_assistant/adapters/neverness/parse.py#L180)

**结论**　28 个角色编号有 112 个互异的战技静态编号，可用于同角色精确匹配。未找到足以区分基础与共鸣后等级的公开接口约定。空幕可以保留已读单件潜力与小计，不能证明穿戴完整、空位、整盘总分或评级。此次只读取公开页面、静态资源、匿名配队目录、开源模型和仓内公开资料，用合成数据检查解析，未调用需要账号的战绩接口。

## 空幕的两种公开展示

- [塔吉多官方战绩页](https://webstatic.tajiduo.com/bbs/yh-game-record/index.html)本次引用[公开脚本 index-Bsg-PN5p.js](https://webstatic.tajiduo.com/bbs/yh-game-record/assets/index-Bsg-PN5p.js)。脚本 SHA-256 为 `14fa7103221aaf7cb7dd931b56689fcb76f3afa5183ff38b23c6568705693e0c`。定位 `suitActivateNum:j`。没有套装 ID 时不渲染该区。有 ID 时列表由全部 core 和 pie 的前 suitActivateNum 行组成，缺失的列表缺省为空，suitCondition 用于显示套装条件。
- [NTEUID 角色卡第 552 行](https://github.com/tyql688/NTEUID/blob/1ef613a5876ac1885ed6ca35cc61abc300cf0f3c/NTEUID/nte_role/character_card.py#L552)有套装 ID 时拼接全部 core 与 pie。[开源模型](https://github.com/tyql688/NTEUID/blob/1ef613a5876ac1885ed6ca35cc61abc300cf0f3c/NTEUID/utils/sdk/tajiduo_model.py#L267-L318)给两张列表设置空数组缺省值，保留套装条件与激活数。条目未声明盘面坐标、唯一实例键、完整性或空格数。模型会忽略额外字段，不能据此断言服务端永远没有这些字段。
- 例如两块驱动、激活数 1，官方页面只列第一块，开源卡片把两块都纳入展示列表。两种展示不能证明第二块未穿戴或已生效，也不能证明数据从第一块起按生效顺序排列。列表只用于逐件潜力。切勿将激活数解释成格数、不同形状数或完整性标志。即使面积合计 20，也无法用型号排除重复实例或重叠。小于 20 也可能是缺行。需要能够确认同次观察涵盖所有穿戴与空格的来源约定，或足以验证盘面位置和实例的等效证据。

## 技能身份与等级分开

官方脚本可搜索 `g5=["普通攻击"`。它按列表下标显示普攻、变轨、极轨、援护及两个被动的标签。技能条目判别 Passive，都市技能单列。静态早雾示例 p5 中，前四条类型同为 Proactive，其具体 ID 与下表一致。该示例用于调试输出，不能当成实际返回样本。官方渲染比较 level 和 total，相等显示 MAX，total 缺省 10。未见在这个组件中扣除共鸣。即使知道展示上限，也不能区分上游是否已加级。[开源技能模型](https://github.com/tyql688/NTEUID/blob/1ef613a5876ac1885ed6ca35cc61abc300cf0f3c/NTEUID/utils/sdk/tajiduo_model.py#L240-L245)只有一个等级，[卡片实现](https://github.com/tyql688/NTEUID/blob/1ef613a5876ac1885ed6ca35cc61abc300cf0f3c/NTEUID/nte_role/character_card.py#L188-L214)展示原值并筛选前四个非被动。均未提供技能基础等级口径。保留原值展示，不截到 10，不统一减 1，不按第几项推断缺位。静态映射也不能证明特定账号已解锁技能。

下表是 112 个已逐项比对的 ID 的压缩写法。每个前缀分别接 `melee`、`skill`、`ultraskill`、`qte`，依次对应普攻、变轨、极轨、援护。仅限下表列明组合，未知后缀、同名异角色、跨形态或冲突记录不套用。1046 编号字符串含 female，不能据此换角色。

| 编号 | 角色 | 四项共同前缀 |
|---|---|---|
| 1003 | 早雾 | `ga_sagiri_` |
| 1004 | 安魂曲 | `ga_lacrimosa_` |
| 1008 | 翳 | `ga_skia_` |
| 1010 | 娜娜莉 | `ga_nanally_` |
| 1019 | 薄荷 | `ga_mint019_` |
| 1020 | 哈尼娅 | `ga_haniel_` |
| 1021 | 埃德嘉 | `ga_edgar_` |
| 1023 | 白藏 | `ga_cang_` |
| 1025 | 哈索尔 | `ga_hathor_` |
| 1033 | 阿德勒 | `ga_adler_` |
| 1036 | 残虹 | `ga_zankou_` |
| 1039 | 法帝娅 | `ga_fadia_` |
| 1042 | 黑羽 | `ga_blackbird_` |
| 1046 | 主角·零 | `ga_female046_` |
| 1051 | 主角·零 | `ga_female051_` |
| 1052 | 浔 | `ga_jin_` |
| 1054 | 达芙蒂尔 | `ga_daffodill_` |
| 1055 | 九原 | `ga_kuhara_` |
| 1057 | [明音](https://cnb.cool/tyql688/NteMeta/-/blob/main/data/char/1057.json) | `ga_akane_` |
| 1070 | 海月 | `ga_mitsuki_` |
| 1071 | 卡厄斯 | `ga_chaos071_` |
| 1072 | 灵可 | `ga_radio072_` |
| 1073 | 小吱 | `ga_chiichan073_` |
| 1074 | [Exe](https://cnb.cool/tyql688/NteMeta/-/blob/main/data/char/1074.json) | `ga_exe_` |
| 1075 | 伊洛伊 | `ga_oneiroi_` |
| 1076 | 真红 | `ga_shinku_` |
| 1078 | [妮夏](https://cnb.cool/tyql688/NteMeta/-/blob/main/data/char/1078.json) | `ga_nitsa_` |
| 1090 | [曳尔沐](https://cnb.cool/tyql688/NteMeta/-/blob/main/data/char/1090.json) | `ga_elyms_` |

[本仓图标目录](../frontend/src/nte-icon-catalog.js)按角色 ID 和四项类别取图标文件名，得到 24 个角色、96 个互异 ID。[原始资料说明](nte-icons.md)记录元数据类型与 CDN 校验。表中带链接的四行来自 NteMeta 公开 main 页面 data/char 的 abilities.id、name 和 type_name，补足另 16 项。四人的技能名称逐项符合[第 90 轮](role-scoring-nte.md)的材料。查阅时页面显示提交 159b7d1998d17dbc76f2d30ee77f1262238d2b8f，main 链接可能变化。复查旧表时有 18 个角色的 72 项与当前镜像一致，另外 6 个角色的镜像请求受限，仍以仓内目录为据。图标 ID 在不同客户端版本的可用性仍需按实际字段匹配。

[官方匿名配队目录](https://bbs-api.tajiduo.com/apihub/awapi/yh/team)本次返回 28 个编号。与[本仓攻略身份表](../src/game_assistant/guide-fit.json)比，1046、1051 均称异能者·零，1039 为法蒂娅，与法帝娅同编号。只在对应编号接受名称别名。

## 合成核验

对 [parse_roles](../src/game_assistant/adapters/neverness/parse.py#L191) 输入单个合成角色，逐对比较结构化输出，以下三对均完全相同。

1. 同一 suit.id，省略 core 与 pie，或两者均显式传空数组。
2. 同一条主动技，level 为 10，total 分别为 10 和 11。
3. 同型号驱动，人工添加的 position 分别为 1 和 6。该字段仅演示解析器会丢弃额外信息，不主张上游实际提供此键。

这三项说明当前结构无法恢复这些差异。合成授权中的 board_complete、empty_cells 和基础等级标记不能作为真实来源证据。


## 仅供显示的战技顺序

[独立规则包](../src/game_assistant/role_scoring/nte/release.py)将上述 112 个 ID、技能名称及[攻略第 85 轮](role-scoring-nte.md)的优先级固定在培养项。每条来源记技能页码，妮夏取第 3 页。34 套玩法收录顺序。早雾低投入纯辅助、黑羽纯辅助不强推输出加点，伊洛伊的辅助顺序也不外推给兼顾输出。这三套仍只给已有等级信息。法蒂娅作为 1039 单独限定的别名。浔的原装备版本键不变。此版补充[逐角色清单](role-scoring-nte-screening.md)中的展示范围，计分范围不变。

[适配器](../src/game_assistant/role_scoring/nte/adapter.py)只从 skills 保留比对用的 ID、名称、类型与等级。[培养计算](../src/game_assistant/role_scoring/nte/training.py)仅取本角色表内唯一 ID，出现重复即舍弃该项，名称存在时必须与对应技能一致，类型存在时必须为 Proactive。不读名称反推、不按数组顺序填槽、不计被动或都市技能。等级仅接受 1 至 11 的整数，10 和 11 均按原值展示，不扣级、不判满级、不建议再升。

[玩家展示](../src/game_assistant/role_scoring/nte/picture.py)通过独立的 `skill_notes` 同时提供给网页、QQ 图片和回退文字，避免把攻略顺序显示成可选加点。没有可用条目就省略，单项只展示等级，多项按攻略从高到低排列，顿号表示同档。例如「面板等级（按攻略排序）终结 10 级 ＞ 变轨 8 级 ＞ 援护 6 级」。这是已读技能之间的顺序，数字表示来源显示值，未给出目标或必练要求，不影响 40 分的等级小计。训练缺失或只有装备授权时不输出技能行。

[新增合成回归](../tests/test_role_scoring_nte_fields.py)核对 112 个槽位和全部适用玩法，覆盖错人、跨形态、同名无 ID、重复、类型与名称冲突、仅有技能和无授权输入。异环本地 61 项通过。以主区公共投影与玩家展示代码在内存组合 37 个单培养、34 个单装备、34 个双项场景，共 105 个网页与 QQ 输出均通过。实际长图验收见[公共接入记录](role-scoring-development.md)。
