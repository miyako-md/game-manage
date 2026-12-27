# 终末地全量筛选记录

2026-12-27。36 名干员对应 37 个定义，各有一份可单独选择的培养规则。规则表保留 review 标记，[服务按版本启用](role-scoring-release.md)。个人权重保持不变，未接入装备评分。未查询玩家资料。

## 定义与技能核验

- [CharacterTable](https://github.com/rmxlinux/EndfieldData/blob/54b0ea00fc2f4b005b2017b95047385deb9a9755/TableCfg/CharacterTable.json) 与 [CharGrowthTable](https://github.com/rmxlinux/EndfieldData/blob/54b0ea00fc2f4b005b2017b95047385deb9a9755/TableCfg/CharGrowthTable.json) 以相同键、charId 和 engName 核对。英文名与[讨论稿](role-scoring-endfield.md)第 105 轮逐人来源的英文路径交叉核对。管理员分开男、女，chr_9000_endmin 同时列两人的动作，不匹配个人资料。
- 逐条取 skillGroupMap 的 skillGroupType 0、1、3、2 对应普攻、战技、连携技、终结技。四个 skillGroupId 均与本人的 skillLevelUp 键集完全一致。使用升级组编号，排除单次动作。例如洛茜的连携有两个动作，弭弗的战技有三个动作。[ArkLines 固定表](https://github.com/Lynn-DevG/ArkLines/blob/86163c4014931ad11799f7cb61aec583194ebd6b/src/data/characters/character_info.json) 另有 23 个中名与定义均一致的条目，按 basic、tactical、chain、ultimate 取值。[冻结表](../src/game_assistant/role_scoring/endfield/references.py)保留逐项原始编号，不推算字符串。两套编号同时命中同一技能算重复，仅舍弃该项。佩丽卡首选版本 94f328070fc47767 同时支持两组，原选择只匹配 ArkLines，保留 b26d1f1a06399b3f 供单独选择。
- [技能图](https://www.taptap.cn/moment/874381685548909036)按项目第 100 轮摘要页码核对，作者暂标 1.7。[伊冯单图](https://www.taptap.cn/moment/775333288578384886)单列，只有她的战技和终结技明确优先。等级目标和分值沿用项目草案，每人四项权重合计 60，干员与武器分别 20，目标分复算到两位小数。诀只展示辅助目标及共享等级，不判断当前智意形态或天赋。
- 定义及名称须同时匹配。公开编号未证明森空岛一定返回同一组键。未命中技能时保留等级，技能 1–8 计分，9 只认下限，10–12 不推定专精。阶段、必需节点、当前上限未确认，不能宣布全部达标。等级不齐不发完整分数。

## 逐人结果

四技能顺序同上。组代表升级组，另表代表 ArkLines。武器目标均为 90。

|干员|定义|玩法|技能页|干员目标|四技能|可匹配|
|---|---|---|---|---|---|---|
|管理员男|chr_0002_endminm|输出|4|90|9/12/9/12|组|
|管理员女|chr_0003_endminf|输出|4|90|9/12/9/12|组、另表|
|佩丽卡|chr_0004_pelica|易伤|14|80|1/9/6/6|组、另表|
|陈千语|chr_0005_chen|主控|5|90|9/6/9/12|组、另表|
|狼卫|chr_0006_wolfgd|副输出|9|90|1/9/6/9|组、另表|
|弧光|chr_0007_ikut|回技|15|80|1/1/10/9|组、另表|
|余烬|chr_0009_azrila|生存|8|80|1/6/12/9|组、另表|
|赛希|chr_0011_seraph|增幅|12|80|1/9/6/12|组、另表|
|艾维文娜|chr_0012_avywen|全能|15|80|6/12/6/10|组、另表|
|洁尔佩塔|chr_0013_aglina|辅助|1|80|1/6/6/10|组、另表|
|昼雪|chr_0014_aurora|治疗|13|80|1/6/9/6|组、另表|
|黎风|chr_0015_lifeng|辅助|5|80|1/12/6/9|组、另表|
|莱万汀|chr_0016_laevat|主控|8|90|9/12/6/12|组、另表|
|伊冯|chr_0017_yvonne|主控|1|90|9/12/9/12|组、另表|
|大潘|chr_0018_dapan|输出|6|90|6/6/12/9|组、另表|
|秋栗|chr_0019_karin|回技|9|80|1/1/1/12|组、另表|
|卡契尔|chr_0020_meurs|格挡|7|80|1/9/6/10|组、另表|
|埃特拉|chr_0021_whiten|辅助|13|80|1/6/10/10|组、另表|
|萤石|chr_0022_bounda|辅助|3|80|1/6/6/9|组、另表|
|安塔尔|chr_0023_antal|增幅|15|80|1/9/6/12|组、另表|
|阿列什|chr_0024_deepfin|回技|12|80|1/6/9/10|组、另表|
|艾尔黛拉|chr_0025_ardelia|治疗|2|80|1/9/6/9|组、另表|
|别礼|chr_0026_lastrite|主控|11|90|9/9/6/12|组、另表|
|汤汤|chr_0027_tangtang|主控|11|90|6/12/6/9|组|
|洛茜|chr_0028_wulfa|输出|4|90|9/9/9/12|组|
|骏卫|chr_0029_pograni|辅助|4|80|6/10/9/10|组、另表|
|庄方宜|chr_0030_zhuangfy|主控|14|90|9/12/9/12|组|
|弭弗|chr_0031_mifu|输出|3|90|9/12/9/9|组|
|诀|chr_0032_lizhiyan|辅助目标|2|80|6/9/9/12|组|
|卡缪|chr_0033_camille|辅助|7|80|6/7/10/12|组|
|提弗洛斯|chr_0034_typhoea|主控|1|90|9/12/12/9|组|
|梨诺|chr_0035_liino|增幅|14|80|1/12/9/12|组|
|祀|chr_0036_jsspsi|主控|10|90|9/9/12/12|组|
|明河|chr_0037_minghe|主控|13|90|9/9/12/12|组|
|噗切娜|chr_0038_purrche|辅助|6|80|6/9/6/12|组|
|米米诺|chr_0039_mimino|辅助|5|80|6/9/9/12|组|
|小刻|chr_0040_sweetpie|辅助|1|80|6/9/12/12|组|

## 四槽方案

68 条方案均与原路线名称逐条相符，各有四项约束。以下每一条都保留为候选。解析器把 equipId 和 equipData.id 回退为一个字段，缺少可区分的定义、实例和版次，无法安全认定型号及重复穿戴。下表不把配装定位转成新培养玩法。页码见[装备图](https://www.taptap.cn/moment/875024549203151532)，伊冯见单图。

|干员|装备页|分别保留的方案|
|---|---|---|
|小刻|1|拓荒3＋涉渊白刃 ／ 动火3＋旧锋手甲|
|米米诺|5|生存·长息4 ／ 应龙3＋旧锋手甲|
|明河|12|脉冲式4 ／ 脉冲式3＋生物辅助护板|
|祀|9|应龙3＋生物辅助护板 ／ 长息3＋生物辅助护板|
|提弗洛斯|1|险关装甲＋手甲＋通信器×2|
|噗切娜|5|长息3＋生物辅助手甲 ／ 生物辅助4|
|诀|2|聚怪·长息4 ／ 主控·动火3＋生物辅助护板|
|梨诺|12|长息3＋生物辅助护板 ／ 长息轻护甲＋生物辅助3|
|卡缪|7|拓荒3＋纾难印章 ／ 纾难护甲＋长息3|
|弭弗|4|旧锋3＋涉渊重甲 ／ 旧锋3＋点剑定位信标|
|庄方宜|12|壤流3＋生物辅助护板 ／ 壤流3＋长息辅助臂|
|洛茜|3|警用3＋纾难护手 ／ 警用3＋生物辅助护板|
|汤汤|9|强控·清波重甲＋手甲＋定位仪×2|
|艾尔黛拉|2|减益·长息4 ／ 涉渊重甲＋动火3|
|别礼|10|点剑轻装甲＋潮涌手甲＋悬河供氧栓×2|
|管理员|4|旧锋装甲＋手甲＋刺刃×2 ／ 点剑3＋旧锋手甲|
|洁尔佩塔|1|聚怪·长息4 ／ 点剑3＋长息裹手|
|骏卫|4|拓荒3＋纾难印章 ／ 涉渊重甲＋动火3|
|莱万汀|7|动火3＋纾难护甲 ／ 动火3＋生物辅助护板|
|黎风|5|应龙重甲＋长息3 ／ 应龙重甲＋点剑3|
|伊冯|1|警用罩衣＋手环＋工具组×2，型号待核|
|余烬|7|涉渊轻甲＋生物辅助3 ／ 生物辅助4|
|阿列什|11|拓荒3＋纾难护甲 ／ 拓荒3＋纾难印章|
|艾维文娜|13|碾骨3＋生物辅助护板 ／ 碾骨3＋警用罩衣|
|陈千语|6|应龙3＋纾难护手 ／ 应龙重甲＋点剑3|
|大潘|6|点剑3＋涉渊重甲 ／ 旧锋3＋点剑定位信标|
|弧光|13|纾难3＋涉渊护手 ／ 拓荒3＋纾难印章|
|狼卫|8|涉渊3＋纾难护甲 ／ 清波3＋涉渊白刃|
|佩丽卡|13|清波3＋动火用手套 ／ 脉冲式3＋动火用手套|
|赛希|10|纾难护甲＋涉渊护手＋拓荒配件×2 ／ 纾难护甲＋长息3|
|昼雪|11|涉渊轻甲＋长息3 ／ 涉渊轻甲＋生物辅助3|
|埃特拉|11|点剑轻装甲＋长息3 ／ 应龙3＋拓荒手套（款待核）|
|安塔尔|14|拓荒3＋纾难印章 ／ 纾难护甲＋长息3|
|卡契尔|6|长息4 ／ 点剑轻装甲＋生物辅助3|
|秋栗|8|纾难3＋涉渊护手 ／ 拓荒3＋纾难印章|
|萤石|3|拓荒3＋涉渊白刃 ／ 警用3＋涉渊重手甲|

## 武器与基质

62 个武器来源均有三项需求，共 55 种组合。以下均保留。候选仅按名称索引，缺少已复核的 weaponData.id 对应表及森空岛完整类别别名。不能由组合反推武器，不能按 cost 推断蚀刻或精炼。武器实际等级独立计入培养。

|武器来源|基础、附加、技能|相同组合把数|
|---|---|---|
|[甜美交易](https://endfield.ooo.run/zh/weapons/sweet-deal)|力量提升、自然伤害提升、流转|1|
|[突击流星](https://endfield.ooo.run/zh/weapons/raid-comet)|力量提升、终结技充能效率提升、迸发|2|
|[曜夜的首演](https://endfield.ooo.run/zh/weapons/bedazzling-night-debut)|意志提升、治疗效率提升、医疗|2|
|[黄金时代](https://endfield.ooo.run/zh/weapons/golden-age)|意志提升、治疗效率提升、追袭|1|
|[镀红祝福](https://endfield.ooo.run/zh/weapons/blessing-of-lustrous-carmine)|敏捷提升、灼热伤害提升、流转|1|
|[灯火使命](https://endfield.ooo.run/zh/weapons/beacon-of-duty)|敏捷提升、终结技充能效率提升、效益|1|
|[负山](https://endfield.ooo.run/zh/weapons/mountain-bearer)|敏捷提升、物理伤害提升、效益|1|
|[嵌合正义](https://endfield.ooo.run/zh/weapons/chimeric-justice)|力量提升、终结技充能效率提升、残暴|1|
|[J.E.T.](https://endfield.ooo.run/zh/weapons/jet)|主能力提升、攻击提升、压制|2|
|[向心之引](https://endfield.ooo.run/zh/weapons/cohesive-traction)|意志提升、电磁伤害提升、压制|1|
|[O.B.J.尖峰](https://endfield.ooo.run/zh/weapons/obj-razorhorn)|意志提升、物理伤害提升、附术|1|
|[明日之星](https://endfield.ooo.run/zh/weapons/star-of-tomorrow)|力量提升、终结技充能效率提升、强攻|1|
|[落草](https://endfield.ooo.run/zh/weapons/brigands-calling)|敏捷提升、攻击提升、迸发|2|
|[望乡](https://endfield.ooo.run/zh/weapons/home-longing)|敏捷提升、寒冷伤害提升、压制|1|
|[艺术暴君](https://endfield.ooo.run/zh/weapons/artzy-tyrannical)|智识提升、暴击率提升、切骨|1|
|[作品：众生](https://endfield.ooo.run/zh/weapons/opus-the-living)|敏捷提升、法术提升、附术|1|
|[领航者](https://endfield.ooo.run/zh/weapons/navigator)|智识提升、寒冷伤害提升、附术|1|
|[楔子](https://endfield.ooo.run/zh/weapons/wedge)|主能力提升、暴击率提升、附术|1|
|[同类相食](https://endfield.ooo.run/zh/weapons/clannibal)|主能力提升、法术提升、附术|1|
|[唤月](https://endfield.ooo.run/zh/weapons/lunar-calling)|意志提升、攻击提升、附术|1|
|[聚合工业](https://endfield.ooo.run/zh/weapons/complexed-industry)|意志提升、电磁伤害提升、迸发|1|
|[点心时刻](https://endfield.ooo.run/zh/weapons/dessert-moment)|力量提升、治疗效率提升、医疗|1|
|[遥望](https://endfield.ooo.run/zh/weapons/farsight)|主能力提升、源石技艺强度提升、强攻|1|
|[狼之绯](https://endfield.ooo.run/zh/weapons/lupine-scarlet)|敏捷提升、暴击率提升、切骨|1|
|[扶摇](https://endfield.ooo.run/zh/weapons/rapid-ascent)|主能力提升、暴击率提升、夜幕|1|
|[光荣记忆](https://endfield.ooo.run/zh/weapons/glorious-memory)|敏捷提升、暴击率提升、夜幕|1|
|[宏愿](https://endfield.ooo.run/zh/weapons/grand-vision)|敏捷提升、攻击提升、附术|1|
|[显赫声名](https://endfield.ooo.run/zh/weapons/eminent-repute)|主能力提升、物理伤害提升、残暴|1|
|[不知归](https://endfield.ooo.run/zh/weapons/never-rest)|意志提升、攻击提升、流转|2|
|[热熔切割器](https://endfield.ooo.run/zh/weapons/thermite-cutter)|意志提升、攻击提升、流转|2|
|[熔铸火焰](https://endfield.ooo.run/zh/weapons/forgeborn-scathe)|智识提升、攻击提升、夜幕|2|
|[黯色火炬](https://endfield.ooo.run/zh/weapons/umbral-torch)|智识提升、灼热伤害提升、附术|1|
|[逐鳞3.0](https://endfield.ooo.run/zh/weapons/finchaser-30)|力量提升、寒冷伤害提升、压制|1|
|[O.B.J.轻芒](https://endfield.ooo.run/zh/weapons/obj-edge-of-lightness)|敏捷提升、攻击提升、流转|1|
|[仰止](https://endfield.ooo.run/zh/weapons/aspirant)|敏捷提升、物理伤害提升、夜幕|1|
|[白夜新星](https://endfield.ooo.run/zh/weapons/white-night-nova)|主能力提升、源石技艺强度提升、附术|1|
|[玉中身](https://endfield.ooo.run/zh/weapons/jade-vessel)|智识提升、寒冷伤害提升、效益|2|
|[悠久传承](https://endfield.ooo.run/zh/weapons/long-heritage)|智识提升、寒冷伤害提升、效益|2|
|[赤缨](https://endfield.ooo.run/zh/weapons/amaranthine-tassel)|力量提升、攻击提升、巧技|1|
|[幻想苦痛](https://endfield.ooo.run/zh/weapons/phantom-pain)|力量提升、源石技艺强度提升、压制|1|
|[赫拉芬格](https://endfield.ooo.run/zh/weapons/khravengger)|力量提升、攻击提升、迸发|1|
|[探骊](https://endfield.ooo.run/zh/weapons/seeker-of-dark-lung)|力量提升、终结技充能效率提升、迸发|2|
|[破碎君王](https://endfield.ooo.run/zh/weapons/sundered-prince)|力量提升、暴击率提升、粉碎|1|
|[大雷斑](https://endfield.ooo.run/zh/weapons/thunderberge)|力量提升、生命提升、医疗|1|
|[昔日精品](https://endfield.ooo.run/zh/weapons/former-finery)|意志提升、生命提升、效益|1|
|[典范](https://endfield.ooo.run/zh/weapons/exemplar)|主能力提升、攻击提升、压制|2|
|[O.B.J.重荷](https://endfield.ooo.run/zh/weapons/obj-heavy-burden)|力量提升、生命提升、效益|1|
|[苦难的尽头](https://endfield.ooo.run/zh/weapons/sufferings-end)|敏捷提升、自然伤害提升、迸发|1|
|[寒夜幽影](https://endfield.ooo.run/zh/weapons/umbra-of-frigid-eventide)|敏捷提升、攻击提升、迸发|2|
|[四二式·肃阵](https://endfield.ooo.run/zh/weapons/type-42-solemn-phalanx)|智识提升、终结技充能效率提升、迸发|1|
|[联结点](https://endfield.ooo.run/zh/weapons/junction-point)|智识提升、终结技充能效率提升、效益|1|
|[孤舟](https://endfield.ooo.run/zh/weapons/lone-barge)|意志提升、攻击提升、压制|1|
|[雾中微光](https://endfield.ooo.run/zh/weapons/flickers-in-the-mist)|意志提升、电磁伤害提升、效益|1|
|[沧溟星梦](https://endfield.ooo.run/zh/weapons/dreams-of-the-starry-beach)|智识提升、治疗效率提升、附术|1|
|[骑士精神](https://endfield.ooo.run/zh/weapons/chivalric-virtues)|意志提升、生命提升、医疗|1|
|[使命必达](https://endfield.ooo.run/zh/weapons/delivery-guaranteed)|意志提升、终结技充能效率提升、追袭|1|
|[作品：蚀迹](https://endfield.ooo.run/zh/weapons/opus-etch-figure)|意志提升、自然伤害提升、压制|1|
|[遗忘](https://endfield.ooo.run/zh/weapons/oblivion)|智识提升、法术提升、夜幕|1|
|[爆破单元](https://endfield.ooo.run/zh/weapons/detonation-unit)|主能力提升、源石技艺强度提升、迸发|1|
|[悼亡诗](https://endfield.ooo.run/zh/weapons/stanza-of-memorials)|智识提升、攻击提升、夜幕|2|
|[布道自由](https://endfield.ooo.run/zh/weapons/freedom-to-proselytize)|意志提升、治疗效率提升、医疗|2|
|[O.B.J.术识](https://endfield.ooo.run/zh/weapons/obj-arts-identifier)|智识提升、源石技艺强度提升、追袭|1|

## 离线验收

子区两个终末地测试文件通过 43 项及 40 个子测试。另在进程内将本次引擎改动与主区的解析器、projection、网页与 QQ 输出层组合。37 个定义及 23 套补充编号分别输入 1/2/3/4、9/10/11/12、缺技能、全 8，共 240 组均生成两端报告。仅核验报告数据，未投递消息、访问真实账号或测量实际覆盖率。
