# 终末地角色详情公开字段复核

2026-12-27。仅核对公开实现与本项目源码。未读取真实账号、私人缓存和凭证。本文不改变运行规则。

## 来源和可证范围

- [Koishi 森空岛插件 Chars 类型](https://github.com/wahaha216/koishi-plugin-skland/blob/aef9133d3099426bdc3f3bfe0c917690e48e04ce/src/types/endfieldDetail.ts#L41-L144)列出四槽、技能、武器、基质、天赋字段。类型声明可用来定位原始路径，不能证明所有区服和版本都遵守这些约束。例如这里的 gender 只写了女性字面值，不能据此推断所有干员性别。
- [Rear Card 对照笔记](https://github.com/misakayuuki/rear-card-endfield/blob/8f308cd2a5a13abba3733fe1c0f5d99e44c28f8a/research/api-notes.md#L52-L60)记录技能经 ID 连接，装备按槽读取名称与等级。笔记引用了[云崽插件](https://github.com/Entropy-Increase-Team/endfield-plugin/blob/32167dfd5dbefa0a5ccaeae20ed7f153d59a75f5/apps/operator.js#L932-L980)，两份材料不能当作完全独立的证明。该插件区分面板和好友数据，[好友数据转换](https://github.com/Entropy-Increase-Team/endfield-plugin/blob/32167dfd5dbefa0a5ccaeae20ed7f153d59a75f5/apps/operator.js#L140-L164)读取的词条无法直接推定为森空岛角色接口的完整返回。
- [SKPORT 社区接口笔记](https://github.com/AixLnyt/skport-api-docs/blob/54fd90ccca6b2e1de4fc9827b4bc3aaf35872cd6/README.md#L229-L255)提到技能 type.key、干员和武器突破 0–4。它描述国际服，不作为国服森空岛阶段映射的依据。

## 逐字段判定

对照本项目[四槽解析](../src/game_assistant/adapters/endfield/skland_parse.py#L101-L112)、[角色解析](../src/game_assistant/adapters/endfield/skland_parse.py#L165-L202)及[装备引擎](../src/game_assistant/role_scoring/endfield/equipment.py)。

|范围|可以确认|仍需保留的边界|
|---|---|---|
|装备|Koishi 同时声明外层 equipId 和内层 equipData.id，内层还含 name、type、isAccessory、suit.id/name。后续可独立保留这两种 ID 和套组事实|当前解析优先外层，再回退内层。已有 id 不能还原来源。公开类型未说明外层在同款多件时是否唯一，不能直接改名为 instance_id，也不能拿外层查定义。缺槽不等同空槽|
|装备方案|确切的槽位、定义和套组分别可用于型号、部位、系列核对。可先保留观测到的名称和等级|68 套方案尚缺与实际定义的逐型号对照。仅有系列名不能证明特定型号。两个相同名称或编号不能证明重复实例，也不能证明一定为两个独立实例|
|武器|武器等级和 weaponData.id/name 分层。后者与图标、类型等描述信息并列，可作为定义核对入口|该类型未列单独武器实例号。wikiItemId 也未说明为实例。62 条武器需求没有与森空岛 weaponData.id 逐一绑定的公开对照。不能只看名称或基质反推编号|
|基质|上述实现从同一个 weapon 下取 gem。Koishi 列出 gem.id 及 gemData.termId/templateId。项目从 gem.terms 读 name、cost|嵌套能证明本次响应中的归属关系。未证明 gem.id 为实例号，未证明单个 termId 就是三项词条 ID，也未证明 terms 齐全或 cost 的加级语义。不能给匹配率或推算蚀刻、精炼|
|技能|charData.skills[].id 与 userSkills 的键连接。Koishi 还声明 skillId、level 为 1–12、maxLevel 为 12。可保留内部 skillId 用作冲突检测|声明没有载明 9 级是否会隐藏另计的专精，也没有展示每个升级组的实际回包。保留 1–8 计分、9 级下限、10–12 暂不换算|
|天赋和阶段|Koishi 列出 talent.latestBreakNode、latestPassiveSkillNodes。可作为另行复核入口|未证明节点档次、已解锁范围和前置关系，不能据此判定达标|

## 佩丽卡版本兼容

[成长表](https://github.com/rmxlinux/EndfieldData/blob/54b0ea00fc2f4b005b2017b95047385deb9a9755/TableCfg/CharGrowthTable.json)中佩丽卡四个 skillGroupId 均在 skillLevelUp 中。[ArkLines](https://github.com/Lynn-DevG/ArkLines/blob/86163c4014931ad11799f7cb61aec583194ebd6b/src/data/characters/character_info.json)另列四个角色技能 ID。具体值均已在[冻结表](../src/game_assistant/role_scoring/endfield/references.py)保存。两套均可按精确值支持，不能认为森空岛必定采用其一。

旧版本 b26d1f1a06399b3f 只匹配 ArkLines。子区已另列同玩法新版本 94f328070fc47767，使用前述升级组加 ArkLines 别名，编号双命中时舍弃该项。新版本必须有新键。不可在旧键背后增加匹配范围。

复核时[公共目录](../src/game_assistant/role_scoring/catalog.py)按游戏、定义和玩法合并，重复培养段导致整次选择关闭。若旧版和新版都进入批量清单，即使版本键不同也会冲突。建议批量清单只包含新版，旧版作为单独可选兼容项。显式同时选择两个版本仍需报冲突，不能把编号差异包装为玩家的第二种玩法。实施时分别验旧键、新键、批量、冲突、两套编号和重复命中。
