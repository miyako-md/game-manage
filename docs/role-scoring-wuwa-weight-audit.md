# 鸣潮声骸权重核对 · 65 个形态

2026-12-26 · [返回评分讨论](role-scoring-wuwa-echo.md) · [11xx](#11xx) · [12xx](#12xx) · [13xx](#13xx) · [14xx](#14xx) · [15xx](#15xx) · [16xx](#16xx)

**查新权重请看[分玩法推荐表](role-scoring-wuwa-weights.md)。** 此处 65 行是旧系数的来源核对，用于定位值得复核的地方。[长离完整候选推导](role-scoring-wuwa-changli.md)另有逐件算例。珂莱塔、忌炎、今汐和守岸人的[分项试算](#直接输出与治疗的分项试算)用于验证方法。这里没有批准 65 份新权重，也没有使用玩家数据。

**查一个角色时**　先在下方按 ID 找到其原有分值和公开来源，点该组「核对技能与玩法依据」查看逐招归类和例外。多种玩法看[第 46 轮](role-scoring-wuwa-echo.md#第-46-轮-哪些玩法需要分开核对)，效率与暴击上限分别看[效率用途](role-scoring-wuwa-echo.md#第-47-轮-同一条共鸣效率的不同作用)和[转化提示](role-scoring-wuwa-echo.md#第-44-轮-超过上限时先查转化)。

| 已做到哪一步 | 可以拿来做什么 | 仍缺什么 |
|---|---|---|
| 65 个形态的基础资料与关键机制 | 区分生效属性、受益对象、四类增伤与特殊伤害。按参考面板检查固定值比例 | 不能据一条技能说明认定全程贡献。莉莉缺本地旧值，另列[外部样本](role-scoring-wuwa-updates.md#声骸权重的三个检查样例) |
| 64 份旧表的数学检查 | 复核单件上限及每种满档副项能给多少分，检查哪些角色对固定值比例敏感 | 这些分值描述旧系数，不能移作新版默认 |
| 4 个直接输出样例及守岸人的两个用途 | 讨论有条件的分项数值，复算同一条副项的收益先后 | 各角色参考队伍、实际增益覆盖、共鸣效率静态价值尚未统一核定。未列数值的形态只有方向或比例建议 |

## 先看结论

- **优先核实会改变词条选择的分歧。** 旧表与 EVC 都能对上 62 个形态。其中 51 个的四类增伤最高项与 EVC 至少一套预设完全相同，包含双方四项全零的 4 个。3 个只在并列中有交集。另有 8 个没有交集，细分见下表。相同不代表全部系数正确，统计单位是形态 ID。
- **固定值可以从基础属性复算。** 守岸人旧表一条满档固定生命拿到满档生命百分比的 83.3%，按两者对生命面板的增量只有约 29.9%。渊武固定防御约为 59.5% 对 29.1%。这类差异应先解释，再用来拟定新权重。
- **效率按用途核实。** 看解放是否按时、有没有直接转化、套装是否触发。每项条件单列。满档效率在旧试算里值几分，不能告诉玩家还缺多少效率。
- **分玩法看机制。** 两种打法都使用同一类增伤时，未必需要两张表。反过来，技能加点表只有一行的洛瑟菈，两种模态也应分开核对。

### 旧表与 EVC 的分歧

| 形态 | 分歧和证据 | 推荐处理，仍待核数值 |
|---|---|---|
| 散华 1102 | 旧表和公开循环偏解放，EVC 与项目摘要偏重击。[爆裂与冰绽](role-scoring-wuwa-evidence-11-12.md#11xx)分属重击和技能 | 记录每次速切的解放频率、冰造物及重击实际命中。无需把所有引爆都算重击 |
| 釉瑚 1106、穗穗 1110 | 旧表在四类中只有技能得分，EVC 四项均为零。治疗量分别依赖攻击和生命，增益另有条件 | 优先核治疗和增益玩法。增伤项需要独立补伤目标，不能靠攻击招式的得分证明治疗更好 |
| 衍射漂泊者 1501、1502 | 旧表和参考循环偏技能，EVC 偏解放。旋音后续的回声次数会改变总倍率 | 拆开个人伤害和光噪辅助的评价目标。辅助先查叠层、维持及延奏 |
| 丹瑾 1602 | 旧表偏重击，EVC 偏解放，参考循环偏技能 | 区分副输出和站场时长，计入技能连段、彤华消耗、纷落命中及解放次数 |
| 湮灭漂泊者 1604、1605 | 旧表偏解放，EVC 与参考循环偏普攻 | 保留短爆发与站场两个候选，分别计算强化普攻轮数及回能。以上三项见[动作试算](role-scoring-wuwa-evidence-15-16.md#三处排序分歧的受控试算) |

三处部分重合为凌阳（旧技能，EVC 普攻与技能并列）、渊武（旧技能与解放并列，EVC 技能）、桃祈（旧普攻，EVC 副输出普攻与解放并列，护盾方向都不计）。[第 39 轮](role-scoring-wuwa-echo.md#第-39-轮-既有权重的复核范围)用的是另一组公开循环，样本和比较对象均不同，不能把两份分歧数相加。

## 怎样读每一行

1. **形态**链接到角色资料，用「全部等级与突破数值」中 90 级、突破 6 的显示值。独立核对 65 个 ID，未拿名称或编号前缀代替属性。页面数据会变动，下表保留本次使用的基础值。
2. **单件满档贡献**按[内置 XWUID 副项快照](../src/game_assistant/assessment-defaults-wuwa.json)的每单位系数，乘[对应满档数值](../src/game_assistant/assessment.py#L26-L28)，再按[第 36 轮](role-scoring-wuwa-echo.md#第-36-轮-单件刻度与分母核验)的合法最高和折到单件 50 分。这里只列最高五项，有分项不足五个就全列。渊武第五格可二选一。各项近似值单独舍入。**这些数不等于现行主副合分，也不等于新候选。**
3. **暴、伤**分别为暴击率和暴击伤害。攻、生、防均为百分比，固攻、固生、固防为固定值。效为共鸣效率。满档效率列展示一条 12.4% 的分值，即使入选五项也只计一次。
4. **四个来源列**只比较普攻、重击、共鸣技能、共鸣解放增伤中哪项最高，简称普、重、技、解。四项满档均为 11.6%，无需换单位便能比较先后。等号表示并列，斜杠按源文件顺序分列多种预设。「无」表示四项都未计分，「—」表示没有对应资料。声骸技能、变奏、协同触发、固定伤害须看实际归类。
5. **最后一列**先列角色基础值，再列同一属性下「固定项 ÷ 百分比项」的旧分比例与面板增量比例。以长离为例，攻 462 指角色基础攻击，攻击计算另加统一的 587 点参考武器攻击。生命和防御用本身的基础值，不加武器攻击。箭头两边的百分数均为相对比例，不能当成伤害提升。

## 数据口径

| 资料 | 覆盖与限制 |
|---|---|
| 本地旧表 | 64 份。只按合法组合复算。莉莉 1512 在本地缺表，另有[调研时的公开样本](https://cnb.cool/loping151/XutheringWavesUID-Resources/-/git/raw/eb3949440ed6d16b6426c03da28f373f7e3db864/XutheringWavesUID/resource/map/character/1512/calc.json)，未作为本地数据填入 |
| [EVC](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L47-L121) | 取 71 个预设中的 70 个，安娜不在本地名单。同属性男女漂泊者可共查对应预设，映射到 63 个形态。导电漂泊者两条缺对应条目。只比前 12 项里最后四类增伤，不拿效率的重要度或目标当作静态权重 |
| [Maygi 公开计算表](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1761046020) | 33 个可用角色页，对应 36 个 ID。按每页 D2 的参考队伍，取 K23:M26 同加 8.6 个百分点时个人输出变化最大的一项。只用原始单元格比较，未运行外部脚本。维里奈等治疗玩法不可照搬个人输出排序 |
| [Echo Lab](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L10-L52) | 39 个有名角色，排除通用预设。先读角色覆盖，再取类别权重。莫宁、西格莉卡有单独覆盖。⁎ 表示该条在项目里明确标为未验证，其他行也不代表已由本项目验证。其中 15 个形态与旧表首项不同 |

多份工具可能共用攻略，不能按票数定系数。例如丽贝卡在 Echo Lab 归重击，但[强化动作实际归普攻](role-scoring-wuwa-evidence-13-14.md#13xx)。按键叫重击不能直接决定增伤词条。

### 固定属性的复算条件

用[面板公式](https://github.com/ryanbenson/wuthering-waves-optimizer/blob/3f0ba84fa68385f545011fa40c25f399db400dae/src/calculator/stats.ts#L399-L403)、[攻击乘区说明](https://wikiwiki.jp/w-w/ダメージ計算式)及[声骸档位](https://www.prydwen.gg/wuthering-waves/guides/echo-stats)。设满档固定数值为 F、同属性百分比的显示值为 P，百分比作用的基础值为 B。

- 旧分比例为 `F × 旧固定项系数 / (P × 旧百分比项系数)`。面板增量比例为 `F / (B × P / 100)`。例如一条固定生命取 F 为 580，百分比取 P 为 11.6。生命、防御均按固定值直接相加、百分比作用于角色基础值的条件试算。未处理不同效果只读取某一来源、额外转化、阈值与取整。
- 攻击分别用[行进序曲的 337](https://nod.wiki/zh-cn/wuthering-waves/wiki/weapons/21020024)和[赫奕流明的 587](https://nod.wiki/zh-cn/wuthering-waves/wiki/weapons/21020016)作为两档数值输入。只借其 90 级基础攻击，不带武器技能，也不假设其他武器类型可佩戴迅刀。表中选 587 便于和长离对照。
- 旧表有 57 个 ID 的攻击百分比与固定攻击都计分，含同时计生命的景燃。其中 40 个共用同一组双暴与大小攻击系数，满档小攻击拿到大攻击的 47.02%。该比例相当于基础总攻击 1100。按这 40 个形态各自的基础攻击，武器取 587 时实际增量比为 49.31% 至 61.80%，取 337 时为 64.74% 至 88.12%。**共用换算方法，不直接共用小攻击的分数。**
- 建议在同一玩法里选有依据的固定参考面板来拟定品质权重。玩家每换一把武器，不重写这套品质权重。若结论随参考条件明显变化，先给条件和范围，必要时再研究分玩法。

### 只调固定值会改变哪些结果

**敏感度试算。** 先固定旧表其他项，假设同一属性的固定值和百分比只通过同一面板值生效。旧权重按每单位计，固定项系数换成 `同属性百分比项的旧系数 × 100 / B`。重新选取同一件可共存的最高五种副项，并重新计算分母。所有对照均使用数学上的最高和，不能拿旧文件写死的组合代替。下表展示单条满档贡献，按单件 50 分计。

| 形态 | 调整前 | 仅按基础属性换算后 | 影响 |
|---|---:|---:|---|
| 守岸人 1505 | 固定生命 11.47 | 4.83 | 同时保留旧版混合用途的五项，仅检查比例。治疗和洞悉需要另定目标 |
| 卡提希娅 1409 | 固定生命 4.22 | 3.21 | 五项种类不变，分值改变 |
| 渊武 1303 | 固定防御 5.26 | 2.62 | 原先技能与解放并列二选一，调整后可同时进入五项，固定防御退出 |
| 桃祈 1601 | 固定防御 7.97 | 4.41 | 按旧混合模型，解放 4.57 超过固定防御。纯护盾不能据此追解放增伤 |
| 长离 1205 | 固定攻击 4.38 | 4.58 | 武器取 587，仅改固定项比例。第 36 轮还调整其他项，故完整候选中为 4.62 |

将原始系数、按 337 和 587 换算的两组系数分别枚举，检查 `3 × 64 × 1287 = 247104` 个组合，保留并列。两档武器输入下，均有 **8 个形态**的理论满分组合发生变化。除渊武和桃祈外，凌阳、炽霞、莫特斐、湮灭漂泊者的两个 ID、坎特蕾拉的固定攻击都会超过效率。不能据此推断这些角色不需要效率。两档得出同一份名单不代表所有实际武器和队伍都一样。

**可复算例。** 守岸人固定生命与生命百分比的旧满档加权值为 `580 × 0.02 = 11.6` 和 `11.6 × 1.2 = 13.92`。基础生命 16712，满档生命百分比增加 1938.592。仅按面板增量折算时，新的固定生命满档加权值是 `13.92 × 580 / 1938.592 ≈ 4.16`。其余四项合计保持不变，分母也要随之变小，单件贡献才得到上表的 4.83。若改成治疗专用评价，还要另外研究效率和生命各占多少，不能把本表当成完整新分。

**额外交叉检查。** [守岸人公开表](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1197700700#gid=1197700700&range=K18:M29)的固定生命 430 和生命 8.6% 对该样本个人输出的影响分别约为 0.85504% 和 2.85799%，前者是后者的 29.92%。因 `430 / 8.6 = 580 / 11.6`，线性条件下与两条满档的比例相同。[卡提希娅样本](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1480821149#gid=1480821149&range=K18:M29)对应约为 `0.84 / 2.47 ≈ 34.01%`，与按显示生命推算的 33.78% 接近。不能把这些输出百分数直接当作治疗增幅。

## 直接输出与治疗的分项试算

**研究草案。** 按[长离的换算方法](role-scoring-wuwa-changli.md#2-从单条收益到品质权重)，在同一窗口内分别增加一条满档副项，以两条双暴的平均收益作 100。外部计算表的估计值先按 `M 列变化 × 满档值 / L 列档值` 折算，再在各自的窗口归一化。只对适用的直接输出项做近似，临近上限、特殊转化或固定伤害段另查。

| 形态与独立试算 | 观察的词条 | 该类在窗口内占比 | 多一条满档后的整段变化 | 换算相对值 | 另一支队伍的相对值 | 旧表相对值 |
|---|---|---:|---:|---:|---:|---:|
| [长离](role-scoring-wuwa-changli.md) | 技能 | 73.26% | 2.593% | 35.19 | [33.11](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=918704697#gid=918704697&range=K18:M29) | 36.46 |
| [珂莱塔](role-scoring-wuwa-evidence-11-12.md#珂莱塔远程爆发的独立试算) | 技能 | 89.55% | 3.3755% | 46.00 | [47.71](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1203412178#gid=1203412178&range=K18:M29) | 50.27 |
| [忌炎](role-scoring-wuwa-evidence-13-14.md#忌炎与今汐的满档单条收益试算) | 重击 | 86.42% | 4.226% | 57.49 | [45.79](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=275141885#gid=275141885&range=K18:M29) | 39.50 |
| [今汐](role-scoring-wuwa-evidence-13-14.md#忌炎与今汐的满档单条收益试算) | 技能 | 86.45% | 3.899% | 53.05 | [37.60](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=115225723#gid=115225723&range=K18:M29) | 39.50 |

**候选值怎样读。** 直接输出项按两个样本等权试算，平均相对值不低于 10 时取最接近的 5 的倍数，低于 10 取最近整数。例如珂莱塔技能相对值约为 `(45.9992 + 47.7061) / 2 ≈ 46.853`，候选取 45。示例多保留两位小数，实际计算用未舍入数据。双暴各 100 仅为这一组输出样本的统一刻度。下表只列交叉核对过的主要项目。未列项不能补零，尤其是简化窗口没有打出的攻击。效率、角色分链以及队友状态另审。

| 玩法 | 攻击百分比 | 固定攻击 | 已有直接依据的增伤候选 | 哪些条件会影响决定 |
|---|---:|---:|---|---|
| 长离速切 | 60 | 30 | 技能 35，解放 15 | 热熔队与安可、守岸人队。技能与固定攻击的先后会随主项改变 |
| 珂莱塔远程爆发 | 65 | 35 | 技能 45 | 另一队为折枝、守岸人。双冷凝下的两份技能估计接近。一冷凝一攻击时本地试算升至 51.33，应保留条件说明 |
| 忌炎站场 | 65 | 35 | 重击 50，技能 9 | 另一队为莫特斐、守岸人。完整破阵之枪次数、队友覆盖与主项均会改变重击的相对收益 |
| 今汐爆发 | 70 | 35 | 技能 45，解放 10 | 另一队为折枝、维里奈。一轮解放频率、韶光和套装差异较大。低层时技能和固定攻击的次序可能改变 |

上表不是四套可直接启用的权重。长离的两份样本共用部分资料，另三人的简化窗口均排除了队友增益，外部样本还会包含不同动作或装备。等权只作研究取值。不能由两个参考条件断言玩家通常各占一半。正式确定前需按相同队伍和动作查差异，尤其是忌炎、今汐。

**守岸人不能直接套用这张表。** [两种玩法的独立试算](role-scoring-wuwa-evidence-15-16.md#守岸人-1505-的两种玩法)给出可复算的反例。只看一次基础治疗，生命百分比记 100，固定生命约 29.9，暴伤和解放增伤均无贡献。只看洞悉，按 40000 生命、250% 暴伤、40% 同区加成设定，暴伤记 100，解放增伤约 98.6，生命百分比 57.7，固定生命 17.3，暴击率为 0。两行的 100 用不同参照，不能相加。团队增益与循环单列。隐藏这些差异会把纯治疗玩家引向堆解放增伤。

## 11xx

[核对技能与玩法依据](role-scoring-wuwa-evidence-11-12.md#11xx)

| 形态及基础属性出处 | 旧系数折为单件满档贡献（约） | 满档效率 | 旧表 | EVC | 循环 | Lab | 固定项相对百分比项，旧分 → 面板（%） |
|---|---|---:|:---:|:---:|:---:|:---:|---|
| 1102 [散华](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1102?section=skills) | 双暴各 15.77 · 攻 9.58 · 固攻 4.51 · 解 4.36 | 1.63 | 解 | [重](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L104) | [解](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1198903052#gid=1198903052&range=K23:M26) | [无](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L84) | 攻 275 · 47.0 → 60.0 |
| 1103 [白芷](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1103?section=skills) | 效 21.50 · 生 20.12 · 固生 8.38 | 21.50 | 无 | [无](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L57) | — | [解](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L89) | 生 12812 · 41.7 → 39.0 |
| 1104 [凌阳](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1104) | 双暴各 15.45 · 攻 9.39 · 技 5.16 · 效 4.56 | 4.56 | 技 | [普＝技](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L84) | [技](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=840975478#gid=840975478&range=K23:M26) | — | 攻 437 · 47.0 → 50.5 |
| 1105 [折枝](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1105?section=skills) | 双暴各 15.64 · 攻 9.50 · 普 4.75 · 固攻 4.47 | 1.85 | 普 | [普](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L121) | [普](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=632409544#gid=632409544&range=K23:M26) | [解](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L80) | 攻 375 · 47.0 → 53.8 |
| 1106 [釉瑚](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1106?section=skills) | 双暴各 15.64 · 攻 9.50 · 技 4.75 · 固攻 4.47 | 2.77 | 技 | [无](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L118) | [技](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1342740690#gid=1342740690&range=K23:M26) | — | 攻 262 · 47.0 → 60.9 |
| 1107 [珂莱塔](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1107?section=skills) | 双暴各 14.72 · 攻 8.95 · 技 7.40 · 固攻 4.21 | 1.74 | 技 | [技](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L63) | [技](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1203412178#gid=1203412178&range=K23:M26) | [技](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L69) | 攻 462 · 47.0 → 49.3 |
| 1108 [绯雪](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1108?section=skills) | 伤 15.04 · 暴 12.78 · 攻 9.14 · 解 8.74 · 固攻 4.30 | 2.22 | 解 | [解](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L73) | — | [解⁎](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L97) | 攻 462 · 47.0 → 49.3 |
| 1109 [洛瑟菈](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1109?section=skills) | 双暴各 14.39 · 攻 9.54 · 普 7.15 · 固攻 4.52 | 0 | 普 | [普／普＝技](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L86-L87) | — | [普](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L105) | 攻 375 · 47.4 → 53.8 |
| 1110 [穗穗](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1110) | 生 17.21 · 效 15.33 · 伤 8.57 · 固生 7.17 · 技 1.72 | 15.33 | 技 | [无](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L106) | — | [解⁎](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L100) | 生 16712 · 41.7 → 29.9 |

## 12xx

[核对技能与玩法依据](role-scoring-wuwa-evidence-11-12.md#12xx)

| 形态及基础属性出处 | 旧系数折为单件满档贡献（约） | 满档效率 | 旧表 | EVC | 循环 | Lab | 固定项相对百分比项，旧分 → 面板（%） |
|---|---|---:|:---:|:---:|:---:|:---:|---|
| 1202 [炽霞](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1202) | 双暴各 15.59 · 攻 9.47 · 技 4.74 · 效 4.60 | 4.60 | 技 | [技](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L67) | — | — | 攻 300 · 47.0 → 58.3 |
| 1203 [安可](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1203) | 双暴各 15.08 · 攻 9.16 · 普 5.50 · 固攻 5.17 | 2.67 | 普 | [普](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L71) | [普](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1369561109#gid=1369561109&range=K23:M26) | [普](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L75) | 攻 425 · 56.4 → 51.1 |
| 1204 [莫特斐](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1204) | 双暴各 15.45 · 攻 9.39 · 解 5.16 · 效 4.56 | 4.56 | 解 | [解](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L94) | [解](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=608861782#gid=608861782&range=K23:M26) | [无](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L85) | 攻 250 · 47.0 → 61.8 |
| 1205 [长离](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1205) | 双暴各 15.35 · 攻 9.33 · 技 5.60 · 固攻 4.38 | 2.72 | 技 | [技](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L65) | [技](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=918704697#gid=918704697&range=K23:M26) | [技](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L71) | 攻 462 · 47.0 → 49.3 |
| 1206 [布兰特](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1206?section=skills) | 双暴各 16.23 · 效 7.67 · 普 5.92 · 攻 3.95 | 7.67 | 普 | [普](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L58) | [普](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=960794840#gid=960794840&range=K23:M26) | [解](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L83) | 攻 375 · 51.7 → 53.8 |
| 1207 [露帕](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1207) | 双暴各 15.15 · 攻 9.21 · 解 6.17 · 固攻 4.33 | 1.79 | 解 | [解](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L89) | [解](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1350583798#gid=1350583798&range=K23:M26) | [技](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L78) | 攻 387 · 47.0 → 53.1 |
| 1208 [嘉贝莉娜](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1208?section=skills) | 双暴各 16.00 · 攻 9.72 · 固攻 4.57 · 重 3.70 | 1.89 | 重 | [重](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L72) | — | [普](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L113) | 攻 462 · 47.0 → 49.3 |
| 1209 [莫宁](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1209?section=skills) | 防 17.37 · 效 15.24 · 固防 6.62 · 伤 5.95 · 解 4.82 | 15.24 | 解 | [解／无](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L92-L93) | — | [无](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L107) | 防 1356 · 38.1 → 35.1 |
| 1210 [爱弥斯](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1210) | 双暴各 14.81 · 攻 9.00 · 解 6.30 · 固攻 5.08 | 1.75 | 解 | [解／解](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L53-L54) | — | [解⁎](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L95) | 攻 425 · 56.4 → 51.1 |
| 1211 [达妮娅](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1211?section=skills) | 双暴各 14.51 · 攻 9.62 · 解 6.81 · 固攻 4.56 | 1.71 | 解 | [解](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L70) | — | [解](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L104) | 攻 425 · 47.4 → 51.1 |
| 1212 [景燃](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1212?section=skills) | 双暴各 15.26 · 生 8.43 · 重 8.09 · 攻 2.95 | 2.70 | 重 | [重／重](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L78-L79) | — | — | 攻 312 · 73.9 → 57.5<br>生 15375 · 32.5 → 32.5 |

## 13xx

[核对技能与玩法依据](role-scoring-wuwa-evidence-13-14.md#13xx)

| 形态及基础属性出处 | 旧系数折为单件满档贡献（约） | 满档效率 | 旧表 | EVC | 循环 | Lab | 固定项相对百分比项，旧分 → 面板（%） |
|---|---|---:|:---:|:---:|:---:|:---:|---|
| 1301 [卡卡罗](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1301?section=skills) | 双暴各 15.21 · 攻 9.24 · 解 6.01 · 固攻 4.34 | 2.69 | 解 | [解](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L60) | [解](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=58441370#gid=58441370&range=K23:M26) | [解](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L73) | 攻 437 · 47.0 → 50.5 |
| 1302 [吟霖](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1302?section=skills) | 双暴各 15.35 · 攻 9.33 · 技 5.60 · 固攻 4.38 | 3.62 | 技 | [技](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L117) | [技](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=509468229#gid=509468229&range=K23:M26) | [解](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L79) | 攻 400 · 47.0 → 52.4 |
| 1303 [渊武](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1303?section=skills) | 双暴各 15.79 · 防 8.84 · 固防 5.26 · 技或解 4.32 | 2.80 | 技＝解 | [技](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L119) | — | — | 防 1637 · 59.5 → 29.1 |
| 1304 [今汐](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1304?section=skills) | 双暴各 15.21 · 攻 9.24 · 技 6.01 · 固攻 4.34 | 2.24 | 技 | [技](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L80) | [技](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=115225723#gid=115225723&range=K23:M26) | [技](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L70) | 攻 412 · 47.0 → 51.8 |
| 1305 [相里要](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1305?section=skills) | 双暴各 15.21 · 攻 9.24 · 解 6.01 · 固攻 4.34 | 2.69 | 解 | [解](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L114) | [解](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1935614673#gid=1935614673&range=K23:M26) | [解](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L72) | 攻 425 · 47.0 → 51.1 |
| 1306 [奥古斯塔](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1306?section=skills) | 双暴各 14.91 · 攻 9.06 · 重 6.85 · 固攻 4.26 | 1.76 | 重 | [重](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L56) | [重](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1552567799#gid=1552567799&range=K23:M26) | [重](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L112) | 攻 462 · 47.0 → 49.3 |
| 1307 [卜灵](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1307?section=skills) | 效 19.68 · 攻 18.41 · 固攻 11.90 | 19.68 | 无 | [无](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L59) | — | [无](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L109) | 攻 225 · 64.7 → 63.7 |
| 1308 [丽贝卡](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1308?section=skills) | 双暴各 14.39 · 攻 9.54 · 普 7.15 · 固攻 4.52 | 2.12 | 普 | [普](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L99) | — | [重⁎](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L99) | 攻 400 · 47.4 → 52.4 |
| 1309 [导电漂泊者·男](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1309?section=skills) | 双暴各 15.35 · 攻 9.33 · 技 5.60 · 固攻 4.38 | 1.81 | 技 | — | — | — | 攻 437 · 47.0 → 50.5 |
| 1310 [导电漂泊者·女](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1310?section=skills) | 双暴各 15.35 · 攻 9.33 · 技 5.60 · 固攻 4.38 | 1.81 | 技 | — | — | — | 攻 437 · 47.0 → 50.5 |
| 1311 [心](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1311?section=skills) | 双暴各 14.71 · 攻 9.34 · 技 6.61 · 固攻 4.62 | 1.74 | 技 | [技](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L74) | — | — | 攻 462 · 49.5 → 49.3 |
| 1312 [锁暝](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1312?section=skills) | 暴 15.34 · 伤 13.94 · 攻 9.09 · 普 7.25 · 固攻 4.38 | 1.24 | 普 | [普／普](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L107-L108) | — | — | 攻 462 · 48.2 → 49.3 |

## 14xx

[核对技能与玩法依据](role-scoring-wuwa-evidence-13-14.md#14xx)

| 形态及基础属性出处 | 旧系数折为单件满档贡献（约） | 满档效率 | 旧表 | EVC | 循环 | Lab | 固定项相对百分比项，旧分 → 面板（%） |
|---|---|---:|:---:|:---:|:---:|:---:|---|
| 1402 [秧秧](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1402?section=skills) | 双暴各 15.79 · 攻 9.59 · 固攻 4.51 · 解 4.32 | 1.86 | 解 | [解](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L115) | [普](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=984411873#gid=984411873&range=K23:M26) | — | 攻 250 · 47.0 → 61.8 |
| 1403 [秋水](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1403?section=skills) | 双暴各 15.07 · 攻 9.15 · 普 6.41 · 固攻 4.30 | 0 | 普 | [普／普](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L51-L52) | — | — | 攻 262 · 47.0 → 60.9 |
| 1404 [忌炎](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1404?section=skills) | 双暴各 15.21 · 攻 9.24 · 重 6.01 · 固攻 4.34 | 2.69 | 重 | [重](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L81) | [重](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=275141885#gid=275141885&range=K23:M26) | [重](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L74) | 攻 437 · 47.0 → 50.5 |
| 1405 [鉴心](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1405?section=skills) | 双暴各 15.64 · 攻 9.50 · 重 4.75 · 固攻 4.47 | 2.77 | 重 | [重](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L77) | — | — | 攻 337 · 47.0 → 56.0 |
| 1406 [气动漂泊者·男](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1406?section=skills) | 双暴各 14.89 · 攻 9.05 · 技 6.91 · 固攻 4.26 | 1.76 | 技 | [技](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L101) | [技](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=2025077039#gid=2025077039&range=K23:M26) | — | 攻 437 · 47.0 → 50.5 |
| 1407 [夏空](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1407?section=skills) | 双暴各 15.43 · 攻 9.38 · 解 5.35 · 固攻 4.41 | 2.73 | 解 | [解](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L68) | [普](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=618349993#gid=618349993&range=K23:M26) | — | 攻 375 · 47.0 → 53.8 |
| 1408 [气动漂泊者·女](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1408?section=skills) | 双暴各 14.89 · 攻 9.05 · 技 6.91 · 固攻 4.26 | 1.76 | 技 | [技](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L101) | [技](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=2025077039#gid=2025077039&range=K23:M26) | — | 攻 437 · 47.0 → 50.5 |
| 1409 [卡提希娅](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1409?section=skills) | 双暴各 15.28 · 生 9.28 · 普 5.94 · 固生 4.22 | 0.90 | 普 | [普](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L64) | [普](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1480821149#gid=1480821149&range=K23:M26) | [技](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L77) | 生 14800 · 45.5 → 33.8 |
| 1410 [尤诺](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1410?section=skills) | 双暴各 15.21 · 攻 9.24 · 解 6.01 · 固攻 4.34 | 1.80 | 解 | [解／解](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L75-L76) | [解](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=985573906#gid=985573906&range=K23:M26) | [解](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L86) | 攻 450 · 47.0 → 49.9 |
| 1411 [仇远](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1411?section=skills) | 双暴各 15.61 · 攻 9.48 · 重 4.84 · 固攻 4.46 | 1.84 | 重 | [重](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L98) | — | [解](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L114) | 攻 375 · 47.0 → 53.8 |
| 1412 [西格莉卡](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1412?section=skills) | 双暴各 14.86 · 攻 9.03 · 效 7.02 · 固攻 4.24 | 7.02 | 无 | [无](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L105) | — | [无](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L108) | 攻 437 · 47.0 → 50.5 |
| 1413 [清宵](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1413?section=skills) | 双暴各 16.21 · 攻 9.76 · 固攻 5.09 · 重 2.74 | 1.91 | 重 | [重](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L97) | — | — | 攻 462 · 52.2 → 49.3 |

## 15xx

[核对技能与玩法依据](role-scoring-wuwa-evidence-15-16.md#15xx)

| 形态及基础属性出处 | 旧系数折为单件满档贡献（约） | 满档效率 | 旧表 | EVC | 循环 | Lab | 固定项相对百分比项，旧分 → 面板（%） |
|---|---|---:|:---:|:---:|:---:|:---:|---|
| 1501 [衍射漂泊者·男](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1501?section=skills) | 双暴各 15.35 · 攻 9.33 · 技 5.60 · 固攻 4.38 | 2.27 | 技 | [解](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L103) | [技](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=438425572#gid=438425572&range=K23:M26) | — | 攻 375 · 47.0 → 53.8 |
| 1502 [衍射漂泊者·女](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1502?section=skills) | 双暴各 15.35 · 攻 9.33 · 技 5.60 · 固攻 4.38 | 2.27 | 技 | [解](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L103) | [技](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=438425572#gid=438425572&range=K23:M26) | — | 攻 375 · 47.0 → 53.8 |
| 1503 [维里奈](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1503?section=skills) | 效 19.68 · 攻 18.41 · 固攻 11.90 | 19.68 | 无 | [无](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L113) | [解](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=2045567900#gid=2045567900&range=K23:M26) | [无](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L88) | 攻 337 · 64.7 → 56.0 |
| 1504 [灯灯](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1504?section=skills) | 双暴各 15.35 · 攻 9.33 · 普 5.60 · 固攻 4.38 | 2.72 | 普 | [普](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L88) | [普](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=112732556#gid=112732556&range=K23:M26) | — | 攻 337 · 47.0 → 56.0 |
| 1505 [守岸人](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1505?section=skills) | 生 13.77 · 效 13.49 · 固生 11.47 · 伤 6.85 · 解 4.42 | 13.49 | 解 | [解／无](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L111-L112) | [解](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1197700700#gid=1197700700&range=K23:M26) | [解](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L87) | 生 16712 · 83.3 → 29.9 |
| 1506 [菲比](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1506?section=skills) | 双暴各 15.35 · 攻 9.33 · 重 5.60 · 固攻 4.38 | 0.91 | 重 | [重](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L95) | [重](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1423687555#gid=1423687555&range=K23:M26) | [重](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L111) | 攻 412 · 47.0 → 51.8 |
| 1507 [赞妮](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1507?section=skills) | 双暴各 15.21 · 攻 9.24 · 重 6.01 · 固攻 4.34 | 2.69 | 重 | [重](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L120) | [重](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1048661202#gid=1048661202&range=K23:M26) | [重](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L76) | 攻 437 · 47.0 → 50.5 |
| 1508 [千咲](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1508?section=skills) | 双暴各 15.49 · 攻 9.41 · 解 5.18 · 固攻 4.43 | 2.29 | 解 | [解](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L66) | — | — | 攻 437 · 47.0 → 50.5 |
| 1509 [琳奈](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1509?section=skills) | 双暴各 15.14 · 攻 8.78 · 普 6.62 · 固攻 4.32 | 1.79 | 普 | [普](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L91) | — | [普⁎](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L94) | 攻 375 · 49.3 → 53.8 |
| 1510 [陆·赫斯](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1510?section=skills) | 双暴各 14.75 · 攻 9.37 · 普 6.90 · 固攻 4.22 | 2.61 | 普 | [普](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L90) | — | [普⁎](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L96) | 攻 462 · 45.0 → 49.3 |
| 1511 [露西](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1511?section=skills) | 双暴各 14.39 · 攻 9.54 · 重 7.15 · 固攻 4.52 | 1.70 | 重 | [重](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L85) | — | [重⁎](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L98) | 攻 425 · 47.4 → 51.1 |
| 1512 [莉莉](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1512?section=skills) | 本地缺表 | — | — | [重／无](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L82-L83) | — | — | 生 16712 · — → 29.9 |

## 16xx

[核对技能与玩法依据](role-scoring-wuwa-evidence-15-16.md#16xx)

| 形态及基础属性出处 | 旧系数折为单件满档贡献（约） | 满档效率 | 旧表 | EVC | 循环 | Lab | 固定项相对百分比项，旧分 → 面板（%） |
|---|---|---:|:---:|:---:|:---:|:---:|---|
| 1601 [桃祈](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1601?section=skills) | 防 13.39 · 双暴各 11.15 · 固防 7.97 · 普 6.34 | 2.82 | 普 | [普＝解／无](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L109-L110) | — | — | 防 1564 · 59.5 → 30.4 |
| 1602 [丹瑾](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1602?section=skills) | 双暴各 15.49 · 攻 9.41 · 重 5.18 · 固攻 4.43 | 2.74 | 重 | [解](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L69) | [技](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1227843623#gid=1227843623&range=K23:M26) | — | 攻 262 · 47.0 → 60.9 |
| 1603 [椿](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1603?section=skills) | 双暴各 15.21 · 攻 9.24 · 普 6.01 · 固攻 4.34 | 1.35 | 普 | [普](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L61) | [普](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1586634285#gid=1586634285&range=K23:M26) | [普](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L68) | 攻 450 · 47.0 → 49.9 |
| 1604 [湮灭漂泊者·男](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1604) | 双暴各 15.45 · 攻 9.39 · 解 5.16 · 效 4.56 | 4.56 | 解 | [普](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L102) | [普](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=700274419#gid=700274419&range=K23:M26) | — | 攻 412 · 47.0 → 51.8 |
| 1605 [湮灭漂泊者·女](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1605?section=skills) | 双暴各 15.45 · 攻 9.39 · 解 5.16 · 效 4.56 | 4.56 | 解 | [普](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L102) | [普](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=700274419#gid=700274419&range=K23:M26) | — | 攻 412 · 47.0 → 51.8 |
| 1606 [洛可可](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1606?section=skills) | 双暴各 14.89 · 攻 9.05 · 重 6.91 · 固攻 4.26 | 2.64 | 重 | [重](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L100) | [重](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1075985493#gid=1075985493&range=K23:M26) | [解](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L81) | 攻 375 · 47.0 → 53.8 |
| 1607 [坎特蕾拉](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1607?section=skills) | 双暴各 15.30 · 攻 9.30 · 普 5.58 · 效 4.52 | 4.52 | 普 | [普](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L62) | [普](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1857893672#gid=1857893672&range=K23:M26) | [解](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L82) | 攻 400 · 47.0 → 52.4 |
| 1608 [弗洛洛](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1608?section=skills) | 双暴各 15.15 · 攻 9.21 · 技 6.17 · 固攻 4.33 | 0 | 技 | [技](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L96) | [技](https://docs.google.com/spreadsheets/d/1vTbG2HfkVxyqvNXF2taikStK-vJJf40QrWa06Fgj17c/edit?gid=1701265306#gid=1701265306&range=K23:M26) | — | 攻 437 · 47.0 → 50.5 |
| 1610 [秧秧·玄翎](https://nod.wiki/zh-cn/wuthering-waves/wiki/characters/1610?section=skills) | 暴 15.56 · 伤 14.82 · 攻 7.86 · 重 7.74 · 固攻 4.02 | 1.75 | 重 | [重](https://github.com/AstyuteChick/Echo-Value-Calculator/blob/e4ed6116d6554e6d59a6845266758c9bb5eba581/evc_engine.py#L116) | — | [重](https://github.com/lamtehe7-hash/wuwa-echo-lab/blob/6ff8ebb4270cb5a0645b0bdbf4ae8f7af070eb00/app/src/data/characters.ts#L106) | 攻 425 · 51.2 → 51.1 |
