# 终末地新版评分首轮实现

**主区接收结果（2026-12-27）**　已从初始代表样例扩展至[逐项筛选](role-scoring-endfield-screening.md)与[字段复核](role-scoring-endfield-fields.md)列出的范围。当前版本与回退见[上线清单](role-scoring-release.md)。下方保留历轮合成验算。

## 资料阶段

依据父区第 111 轮共同接口和终末地第 96–110 轮。candidates.py 转写第 100、102、103、105 轮，保留技能页、装备/武器页、图与基础两栏、技能名、天赋阶段与来源。36 行中 68 条图示组合按「或」分开，仍为待人工审核的条件原文。62 把武器保留类别全名。攻略名均非账号 ID，暂标 1.7 和伊冯单图版本均未核。生产计算不导入这张表。

## 培养阶段

adapt_operator 接 parse_operator 的单次结果。scope 与 expected 分别为来源和授权的 (账号, 区服, 角色, 实例 id, char_id)，另传 observed_at（ISO）、snapshot_id、version、route、form、source。上游须验证解析器回退前的真实身份、来源、时点和当前武器绑定，禁止传展示层合并结果。已标明混用的快照整体拒收。form 由可信观察提供，普通形态也用明确键。诀可用已核 panel.intellect 与 will 判定，管理员分男女。

evaluate 的两个模板各自要求 status=approved、revision、name、char_id、source、version、route、form，调用方从受控审表提供，禁止转发账号模板。培养另传 weights 四项、targets 六项、skill_ids 四项、mode 为 total 或 split、phases.operator 和 weapon 的原始阶段字符串到阶段整数映射、skill_caps 已核阶段上限。priority 为从零起算的优先技能下标。nodes_reviewed=true 且 nodes 明示列表才确认要求，逐项用 id、label、rank、phase 及可选 requires、requires_label。talents 是已核累计档，0 明确未开。adaptation 按阶段字符串给布尔值。上述附加读数需来源证明，旧解析器没有时不补。

## 配装与两端阶段

装备模板 catalog 仅以来源确认的定义 id 查 slot（护甲、护手或配件）、series、model。来源 equipId 尚未核实，不能直接当定义或实例。instance_id 单独去重。plans 各含 name 和四个 items 条件字典，series 或 model 按精确值匹配，空字典表示任一已穿件。three_piece 只列已核三件规则。weapons 按当前定义 id 查 name、revision、terms 三项。aliases 从已审原名映到 [类别, 规范名]。仅来源明确时用 empty、gem_empty、gem.complete。没有可靠的精锻或有效加级事实，统一待核。

网页传 present(result) 至 TrainingReport 的 report 属性。QQ 图片、文字传 present(result, compact=True)。组件无报告时不生成可见内容。共享清洗、路由、旧界面及历史存储交主会话。

## 接线示例

```python
from game_assistant.role_scoring.endfield import adapt_operator, evaluate, present

obs = adapt_operator(parsed_operator, scope=source_scope, expected=authorized_scope,
                     observed_at=fetched_at, snapshot_id=request_id, version=game_version,
                     route=selected_route, form=verified_form)
if obs:
    result = evaluate(obs, training_template=reviewed_training,
                      equipment_template=reviewed_equipment)
    web = present(result)
    qq = present(result, compact=True)
```

空观察时跳过挂载。由服务端负责筛选单次资料和模板，不能直接把请求体解包成 evaluate 参数。审核状态覆盖模板内明列的映射，嵌套候选也不能生效。已审模板结构见 tests/test_role_scoring_endfield.py 的 fixture 与 Equipment.setUp。每次变更保留旧结果和 revision，历史差分与重算原因由公共层处理。武器同名只按定义核对，若另有实例标记，基质 weapon_instance_id 必须对应当前 weapon.instance_id。

## 本地核验

- 在子区执行 `$env:PYTHONPATH="src"; & (uv python find --offline) -m unittest discover -s tests -p 'test_role_scoring_endfield*.py'`，15 项通过。第 96 轮用真实 parse_operator 解析合成数据。第 107 轮佩丽卡 60.28 → 69.39、小刻 79.21 → 90.12、伊冯 78.87 → 94.00。另测满分缺节点、0 分、口径冲突、阶段、错身份、混合时点与改版。
- 第 102 轮原文另拆 PLAN_DRAFTS，68 条均标 candidate。试排用图示简写展开，伊冯按无后缀、埃特拉仅核部位。每条各试配件正反与三态，11,016 次中 136 符合、2,040 待核、8,840 不符。62 把武器 23,808 种命中、可见与排序组合中 2,976 可出覆盖数。36 份目标分、112 次专精、72 个天赋的 144 档及 84 对候选武器类型通过合成核对。试排不能证明来源映射。
- 前端正常有依赖时可用 `node --test frontend/src/web/game/endfield/TrainingReport.test.js`。本子区无 node_modules，实际使用 Node 24 的 registerHooks 把 vue 和 vue/server-renderer 解析至现成主仓 frontend 依赖，导入同一测试文件，2 项通过。另以管道把 Python 的佩丽卡完整报告送入 Vue SSR，21 行且含当前和补齐分数。未启动浏览器或真实 QQ。
- 待核真实阶段编号、专精语义、技能与天赋稳定编号、适配、形态、武器和装备定义及实例、基质别名、完整性和 cost。当前无正式模板。未实现精锻次数、基质有效等级或蚀刻提示。所有接线、审批、真实环境验证和发布均未执行。


## QQ 角色图追加接口

使用 `from game_assistant.role_scoring.endfield import picture` 后将 `picture(result)` 交给主区拼图。输入仅限 evaluate 的输出。固定九键 play、score、state、summary、required、optional、pending、equipment、gear。完整培养分为两位小数字符串，缺失返回 None。以已核基质覆盖数作为 gear，如「基质匹配 2/3」，未核时留空。四槽适配、基质不符项及精锻限制写入 equipment。没有精锻次数推算。原 present 仍服务网页和文字。

本次只追加展示，沿用已有阶段前提文本与优先组，合并同目标技能，保留缺失天赋或待核档次。现有结果未逐个列出已满足天赋名称，因此不另造已开明细。佩丽卡、小刻、伊冯及满分缺天赋、残缺记录与无审核玩法均做了本地检查。沿用上节 unittest 命令，18 项通过。图片布局、清洗与图片预览由主区负责。


## 2026-12-27 多阶段提示修正

主区联验发现最终目标被误用为眼前可达等级。本轮新增 steps.py，培养条目保留 target 及原始计分公式，另以 next_target 表示本阶段可直接到达的等级，卡关时为空。steps 按顺序列前提，prerequisite 保留第一条。deferred 表示要把最终目标与当前动作分开显示。after_required 表示该可选段从推荐目标之后才开始，before_groups 用于先完成共用的干员升级。网页、紧凑文字和九键图片共用这些结果。仅可选的前提不改变达标状态。

- 精三 65 探索上限 70，先到 70，解除限制后重核。下一阶段内另有探索上限时也不直达 90。武器按自身突破阶段独立处理，2 级零突破先到 20，突破后至 40，后续逐阶核对。
- 精二 60 未知适配二时先核适配，再精三，90 仅为最终目标。精三 78 先到 80，随后核适配三、完成精四，再练专精。天赋阶段与依赖分别保留，依赖未知不能当作已开。
- 用本稿前述 uv 离线 Python 和 unittest 定向命令复核，25 项通过，含五阶段首尾的必需及可选等级边界、两端文案、三张原卡及九键回归。未修改配置、旧界面或计分公式。阶段映射与实际探索限制仍依赖已核来源。


## 2026-12-27 装备方案行尾空格修复

先用 Equipment.setUp 的合成卡新增 test_plan_lines_have_no_outer_whitespace。修复前「清波 符合」和缺少配件二的「清波 待核」均因多出尾空格失败。「清波 不符 配件二」已有具体差异，原文正确。presentation.py 现在仅在差异非空时添加分隔空格。三种状态均检查完整和紧凑报告的标题与每行首尾。上文离线 unittest 命令加 `-k test_plan_lines_have_no_outer_whitespace` 单测通过，随后终末地 26 项全部通过。未改九键、公共过滤器或评分规则，主区另验 web_report 和 QQ 接线。


## 2026-12-27 QQ 图简化

本节更新此前 QQ 图片文案约定。picture 仍输出九键，pending 恒为空列表。完整时仅用还能提升、已达推荐、已练满或空串。未能确认角色已达推荐时，即使培养分 100 也不宣称已练满。缺项时 score 为空值、state 为空串，只有存在可计分项才列已知小计。分数满但缺无底武器库精一档时，必需项只写补该档，不重复零差额。可选项跳过必需项已列的项目，最多三行。保留阶段、探索限制、适配、突破、专精和天赋依赖顺序，条件不明确时用目标或条件句。

training 另留已计分项的小计、已核上限、适配与所需天赋依赖，equipment 在匹配时记录各最优分配均同意的改法。图片只列同一已审方案的确定改法，配件有多种替换位置时不指定某一格。佩丽卡例可显示「遗忘基质附加词条，攻击提升 → 法术提升」。没有可用装备信息时 gear 和 equipment 留空。原 present、评分公式、默认配置和权重不变。

先替换旧图片断言并确认旧版失败。按本稿离线 unittest 命令加 -k Picture 通过 7 项，全量终末地定向用例通过 30 项。残缺伊冯卡已知小计 65.05，完整三卡当前和目标分与前稿一致。未接公共过滤或实际拼图，主区接入时需同步 picture.py、training.py、equipment.py。

## 2026-12-27 图片和网页行动文案

本轮仅调整 picture.py、presentation.py 的表述及本区测试。先更新断言，旧版出现 5 项失败。按上文离线 unittest 命令加 -k Picture 验证 7 项，通过后再跑终末地定向 30 项，全部通过。另用合成输入查看两端文字，未生成实际 QQ 图片。

- 推荐目标改用「升到推荐等级后 69.39 分」。保留已达推荐、满练及不完整记录的已知小计。佩丽卡显示「精四后，干员 80 → 90」「普攻 1 → 9，精四后练到专三」。基质保留「基质匹配 2/3」与「『遗忘』基质附加词条 攻击提升 → 法术提升」。当前搭配完成只说明已完成「清波」搭配，不推定四件同系列。
- 小刻缺天赋写「解锁『无底武器库』的精一效果」，已审天赋标签所带精英档仅用于显示。伊冯战技和终结技合并为一行，网页按优先组和其余必需项分行，移除顺序旁白，保留阶段前提、缺数及版本依据。
- 未改评分、推荐顺序、默认、九键及共享接线。图片布局和实际预览由主区负责。

## 2026-12-27 共用专精条件

仅调整 picture.py 及本区定向测试。精三、技能上限 9、当前未到 9 且下一步可到 9 的技能，只有在相邻、优先级一致、专精目标一致、唯一后续门槛均为精四时才合并多组等级。按技能数标明共用条件。佩丽卡的可选栏为「精四后，干员 80 → 90」「普攻 1 → 9，连携技、终结技 6 → 9」「以上三项精四后可升至专三」。可选栏仅剩一行时将条件紧跟等级，两个优先组各自保留条件。已专精、适配尚未开启、不同目标和天赋依赖分别处理。

先加回归复现旧文案、三行截断以及跨优先组去重问题，再改展示。沿用本稿离线 unittest 命令，-k Picture 通过 11 项，终末地定向 34 项全部通过。网页此前已按优先分组并保留详细前提，摘要、已达推荐和部分小计均已符合约定，无需改动。未接触公共图片、默认或计分逻辑。

## 2026-12-27 网页培养文案

仅调整 presentation.py 的 present 展示及对应测试。佩丽卡显示「距满分 39.72 分」「可选项练满可再加 30.61 分」。已达推荐时两项相同只保留可选项，满分不显示零差额。已知缺天赋的小刻首行显示「100.00 / 100 · 未达推荐，还需解锁天赋」，档次缺失时保留推荐状态待确认。资料不全时不承诺升到推荐后的分数。行动改为「先升级」「还需完成」「目标」，等级、阶段、分项分数及件数标明单位，保留优先组、可选前提、缺失原因、版本和原值。

本稿离线 unittest 命令加 -k WebCopy 通过 3 项，终末地定向 37 项全部通过。检查了完整与紧凑 present 的合成输出。未改 picture、计算、接口、默认或公共页面，未运行浏览器与 CI。

## 2026-12-27 首批待审 · 佩丽卡易伤

按主区开发稿第 114、117、128 轮，仅保留培养和独立配装，不做字母评级。[release.py](../src/game_assistant/role_scoring/endfield/release.py) 只选佩丽卡易伤。rules_for 每次返回新字典，不导入候选、不自动批准。版本「培养规则 2026-12-27」标记本地规则快照。客户端版本和森空岛实际返回格式尚未经真实账号验证。交付时 training 为 review，equipment 为 None，evidence 为空，主控另行复审。

### 可复核依据

- [CharacterTable](https://github.com/rmxlinux/EndfieldData/blob/54b0ea00fc2f4b005b2017b95047385deb9a9755/TableCfg/CharacterTable.json) 的 chr_0004_pelica 对应 Perlica。[ArkLines 角色表](https://github.com/Lynn-DevG/ArkLines/blob/86163c4014931ad11799f7cb61aec583194ebd6b/src/data/characters/character_info.json) 同一键列佩丽卡和 Perlica。basic、tactical、chain、ultimate 四个完整 ID 分别为 chr_0004_pelica_attack、chr_0004_pelica_normal_skill、chr_0004_pelica_combo_skill、chr_0004_pelica_ultimate_skill。两表可能共用底层资料。这只证明公开定义可用于精确匹配。森空岛若使用另一套键则保留未知。
- [解析器](../src/game_assistant/adapters/endfield/skland_parse.py#L165) 顶层 id 为实例，charData.id 优先于 charId，缺失时可能回退实例。适配和主区均拒绝两者相等，另须独立授权的账号、区服、角色、实例和定义一致。本条还要求解析后的中文名完全吻合。解析后无法追溯已被丢弃的备用字段。仅按 charData.skills[].id 取 userSkills[id].level，乱序无关，重复或缺项不计。干员和当前武器分别读 level 和 weapon.level。公开测试 test_endfield_skland.py 第 410 行样例缺定义 ID，不能直接作为可启用样本。
- 主区终末地讨论稿第 100 轮和 guide_batch.json 收录的[技能图](https://www.taptap.cn/moment/874381685548909036)第 14 页摘要给出 1/9/6/6，作者暂标 1.7，不推定适用游戏版本。干员 80、武器 90、分值 20/20/6/26/14/14 是本项目建议，待主控复审。无额外优先组。
- [90 级阶段表](https://github.com/rmxlinux/EndfieldData/blob/54b0ea00fc2f4b005b2017b95047385deb9a9755/TableCfg/CharBreakStageTable.json) 的 0–4 阶上限依次为 20/40/60/80/90，技能为 1/3/6/9/12。[另一公开表](https://github.com/UPON-2021/EndFieldData/blob/a1df392f03760e28a1d4c3e80bba9d1b5cef0f9e/TableCfg/CharBreakStageTable.json) 后两阶为 70/80。[武器表](https://github.com/rmxlinux/EndfieldData/blob/54b0ea00fc2f4b005b2017b95047385deb9a9755/TableCfg/WeaponBreakThroughTemplateTable.json) 同时存在 breakthroughLv 和 breakthroughShowLv。无法据此确定森空岛 evolvePhase、breakthroughLevel 的映射。暂不设置 phases 或 skill_caps，不承诺可立即升级。解析器未单独保留 mastery，采用 unknown，1–8 正常计分，9 级只确认下限，10–12 不推算专精。
- 不假定天赋清单为空。缺必要节点证据时不给已达推荐或预计分。装备实例与型号、完整穿戴、武器分歧、基质词条映射及精锻仍待核。单件护甲和 cost 均不用于判定。现有独立配装模块继续保留。

### 离线复验

以 PYTHONPATH=src 执行 .venv\Scripts\python.exe -B -m unittest discover -s tests -p 'test_role_scoring_endfield*.py'。新增测试先因缺 release 模块失败，实现后共 41 项通过。合成数据通过 parse_operator、adapt_operator、evaluate，测试内模拟审批后 80/60/1/8/6/6 为 60.28，武器与战技均须先确认上限，无预计分。另测未批准、规则副本隔离、五项作用域错配、编号回退、错名、重复技能、越界和专精口径。未访问真实账号或私人缓存，未运行 CI、提交或发布。
