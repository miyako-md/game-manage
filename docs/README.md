# 游戏管家开发导航

## 明日方舟与崩坏：星穹铁道

[云端网页授权、插件设计与验证](arknights-star-rail.md) · [方舟国服寻访](arknights-import.md) · [星铁跃迁](star-rail-import.md) · [本机 UID 与云端用户映射](draw-archive-migration.md)

## 当前状态（2026-12-27）

**角色评分已于 12 月 27 日 17:23 上线，前后端均为 `2439f65`。** [PR #98](https://github.com/miyako-md/game-manage/pull/98) 的[上线清单](role-scoring-release.md)覆盖[鸣潮 66 个形态](role-scoring-wuwa-screening.md)、[异环 28 个编号](role-scoring-nte-screening.md)及[终末地 37 个干员定义](role-scoring-endfield-screening.md)。共 162 套玩法，网页可选，QQ 沿用已保存的选择。可用内容取决于[服务选定的版本](role-scoring-release.md#版本与启用)与当次资料。[开发与验收](role-scoring-development.md)记录每一批的范围。

**账号库仍为 v5。** 12 月 26 日已完成 [QQ 登录提示图 #94](https://github.com/miyako-md/game-manage/pull/94) 和 [云端签到 #95](https://github.com/miyako-md/game-manage/pull/95)。[AstrBot 游戏管家插件 v0.4.0](https://github.com/miyako-md/qqbot-myk/pull/2) 已安装，签到私聊通道已连接。最近的正式标签仍是 `v0.2.0`。

**CI 分组已通过三轮实测。** [PR #96](https://github.com/miyako-md/game-manage/pull/96) 的整轮中位数为 7 分 06 秒，比此前 10 次完整运行的中位数缩短 36.3%。[各轮结果和验收记录](ci-timing.md)

**[角色评分总方案](role-scoring.md)已补齐三款游戏的评审稿。** 先看[终末地三张合成卡](role-scoring-endfield.md#第-107-轮--网页和-qq-的三张合成卡)、[异环浔与早雾](role-scoring-nte.md#第-91-轮--玩家会看到什么)和[鸣潮长离与穗穗](role-scoring-wuwa-training.md#两张合成卡)。终末地另列[技能、装备、基质和待核证据](role-scoring-endfield.md#方案速览)，提升建议只讨论培养。鸣潮的[综合练度](role-scoring.md#鸣潮方案速览)与[声骸评分](role-scoring-wuwa-echo-spec.md)分开。另见[声骸讨论记录](role-scoring-wuwa-echo.md)、[开源调研](role-scoring-research-2026-12-26.md)、[角色玩法候选](role-scoring-wuwa-templates.md)和[新角色更新方式](role-scoring-wuwa-updates.md)。可单独切回[原有装备评分](personal-assessment.md)，不会修改个人权重。

**签到仍待跨日验收。** 检查首次 v5 夜间备份，用本人已开启自动签到和每日汇总的测试账号核对平台日期、奖励和真实 QQ 私聊送达，检查同一项目没有重复提交、日报没有重复发送。没有开通的账号不代开。[验收清单](cloud-operations.md#签到发布与回退)

[签到指令和隐私范围](cloud-qq-interaction.md#签到和私聊回执) · [签到实施与验收记录](superpowers/plans/2026-12-26-auto-checkin.md) · [生产版本与回退](cloud-operations.md#签到发布与回退)

[0.2.0 版本说明和验证情况](release-0.2.0.md) · [QQ 出图的设计决定和指令表](qq-image-redesign.md) · [在 QQ 里登录](superpowers/plans/2026-12-25-qq-login.md) · [更新记录](../CHANGELOG.md)

## 2026-12-20 应用基线

[应用提交 a8c7299](https://github.com/miyako-md/game-manage/commit/a8c7299961422f43975671ccdc92e82d2db6ac39) · [主分支 CI](https://github.com/miyako-md/game-manage/actions/runs/50601442516) · [发布检查](https://github.com/miyako-md/game-manage/actions/runs/50602190782) · [线上线下核对方法](cloud-operations.md#版本核对)

以下是 12-20 的记录，当前状态以上一节为准。当时本机 main、GitHub main、codex/cloud-qq-public、生产前后端均指向此提交，生产受控文件无差异。Windows 本机版已重建为 local。文档提交可以领先生产，交接时用 `git diff --name-only origin/codex/cloud-qq-public..origin/main` 确认差异范围。上次攻略验收覆盖 128 条网页、128 条账号 QQ 回放和 128 条生产公开回图，详见[验收边界](guide-ocr-batch.md#网页和-qq-验收)。

新环境从[安装和启动](../README.md#第一次运行)开始。继续已有开发，先看上方当前状态，再按任务选择代码和测试。排查线上故障直接看[云端运维](cloud-operations.md)。

## P4-B 抽卡决策

在三款游戏的抽卡页选择池别，按游戏内信息手动校准保底，保存后 QQ 同步使用。计算概率和模拟可使用未保存的草稿，不会改变真实记录或余额。多目标按优先级和截止时间分配资源。[规则、来源和模型限制](p4-b-rules.md) · [QQ 命令](cloud-qq-interaction.md)

## P4-A 三款游戏的角色攻略

[公开一图流的 OCR 审核、真实样例与来源](guide-image-review.md) · 示例命令「异环 攻略 妮夏」「鸣潮 攻略 穗穗」「终末地 攻略 伊冯」。

| 游戏 | 网页入口 | QQ 示例 | 覆盖范围 |
| --- | --- | --- | --- |
| [鸣潮](https://game.rekibot.cloud/#/game/wuthering_waves?tab=roles) | 角色 → 公开角色攻略 | 鸣潮 攻略 散华 | 65 个形态，按 ID 区分。未核查的提炼稿单独提示 |
| [异环](https://game.rekibot.cloud/#/game/nte?tab=guides) | 角色 → 浏览全部攻略 | 异环 攻略 明音 | 27 条，含 V1.5 合集 26 条和妮夏 V1.6。补充来源分别标注版本 |
| [终末地](https://game.rekibot.cloud/#/game/endfield?tab=operators) | 全员练度 → 查看攻略 | 终末地 攻略 伊冯 | 36 名干员的培养要点、武器和配队。个人匹配使用森空岛档案 |

网页优先展示角色快照中队员较齐的阵容。勾号只表示已记录角色或佩戴装备，未记录不能推断未拥有。QQ 群内查询可见优先推荐的成队组合或装备，其他人可能据此推断部分持有情况，回复不列账号、完整库存或缺少的成员。无绑定仍可查公开攻略。

云端每日按北京时间检查公开来源，管理员也可在攻略更新面板启动检查。新帖、自动提炼、核对日期及适用版本分别展示。核查满 90 天提示复核。新发现的 [鸣潮](https://gachage.win/zh/wuwa/characters/) 和 [终末地](https://gachage.win/zh/endfield/characters/) 图鉴条目作为候选，保留上次成功检查结果。原帖和新攻略需核对后才能用于推荐。攻略索引和配队样例见 [匹配数据](../src/game_assistant/guide-fit.json) 和 [终末地来源目录](../src/game_assistant/endfield_guides.json)。

## P3-C5 / C6 首页、QQ 和卡池截止提醒

[QQ 私聊提醒](p3-c4-b-draw-plan.md#qq-私聊提醒p3-c6)默认关闭，按角色设置提前量、静默时段和去重。

[今日总览](https://game.rekibot.cloud/#/)的「抽卡规划」按游戏展示当前可抽、首要目标、预算缺口及倒计时。进入「查看规划」可设置个人站内提醒。详见[首页和提醒用法](p3-c4-b-draw-plan.md#首页和截止提醒)及[QQ 查询与群内可见范围](cloud-qq-interaction.md)。

## P3-C4-B 抽卡规划

三款游戏的抽卡页可手动校准资源，按角色、武器目标优先级和卡池截止时间分配余额及预计收入。详见[使用说明、换算口径和保存范围](p3-c4-b-draw-plan.md)。

## P3-C3 分池统计与 P3-C4-A 余额调研

从各游戏抽卡页查看「分池统计」，异环展开「本人逐抽账本」，终末地旧快照需下次刷新。卡池和月份只筛选统计区域，垫抽始终按最新记录。仅使用可信连续区间，未核实版本边界、当期 UP 和继承规则时不显示推算结果。

字段和合成验收样例见 [鸣潮](p3-c3-wuwa.md)、[异环](p3-c3-nte.md)、[终末地](p3-c3-endfield.md)。换算限制见[余额可行性与换算依据](p3-c4-a-balances.md)。[原始交接](p3-c3-handoff.md)保留 P3-C2 基线和后续路线。

## 历史验证 · 2cb929e

2026-12-19，北京时间。应用版本 [2cb929e](https://github.com/miyako-md/game-manage/commit/2cb929e567716b4aad693fc469f0787598108e98) 已部署。验证当时，本地 `main`、远端 `main`、部署分支 `codex/cloud-qq-public`、云端前后端提交一致。[应用 CI](https://github.com/miyako-md/game-manage/actions/runs/50458441799) 的 Python 3.11、3.12 和 Linux 渲染检查通过。下次接手请重新核对版本和健康状态。

| 范围 | 最近结果 | 仍需留意 |
| --- | --- | --- |
| 公共日历 | 规则 9 回补成功。异环 1.6 共 12 项、鸣潮 3.8 共 14 项、终末地共 19 项 | 数量随公告变化。检查活动名、起止日期和来源，避免只看成功状态 |
| 私人采集 | 鸣潮、异环各有一个账号因授权过期暂停同步 | 相应账号持有人重新授权后，核对新授权版本的首次采集 |
| QQ 群 | 已安装插件通过隧道查询三款日历均返回图片，检查过异环回图 | 未在本次验证中向真实群发消息。成员重新绑定、其他插件共存及收图仍需区分模拟测试与群内实测 |
| 数据保护 | 修复旧备份程序与通知表不兼容。隔离恢复通过，发布后正式集合的 18 个数据库文件通过完整性检查 | 核对下一次定时执行记录。异机副本和独立密钥恢复未在本轮验证 |

## 从哪一层开始改

| 任务 | 代码入口 | 说明 |
| --- | --- | --- |
| 本机启动、看板 | [main.py](../src/game_assistant/main.py) · [api.py](../src/game_assistant/api.py) · [LocalApp.vue](../frontend/src/LocalApp.vue) | [Windows 运行管理](local-runtime.md) |
| 云端网页（网站首页） | [src/web](../frontend/src/web/) · [next.html](../frontend/next.html) · [第二次构建](../frontend/vite.web.config.js) | [实施方案](superpowers/plans/2026-12-23-cloud-web-redesign.md) · [前端目录说明](../frontend/README.md) |
| 多用户网站 | [cloud_runtime.py](../src/game_assistant/cloud_runtime.py) · [cloud_app.py](../src/game_assistant/cloud_app.py) · [网页入口](../frontend/src/web/App.vue) | [云端运维](cloud-operations.md) · [更新助手安装](../deploy/cloud/updater-setup.md) |
| 登录、授权、角色隔离 | [auth](../src/game_assistant/auth/) · [accounts](../src/game_assistant/accounts/) · [身份服务](../src/game_assistant/identity/) | [社区登录](community-login.md) · [云端 B 站授权](cloud-bilibili-authorization.md) |
| 定时采集、缓存 | [scheduler.py](../src/game_assistant/scheduler.py) · [游戏适配器](../src/game_assistant/adapters/) · [snapshots.py](../src/game_assistant/snapshots.py) | 区分公共快照与私人快照。私人读取检查用户、账号、角色和授权版本 |
| 公告、日历 | [分类](../src/game_assistant/sources/bilibili.py) → [解析](../src/game_assistant/sources/public_content.py) → [合并](../src/game_assistant/sources/public_snapshot.py) → [时间轴](../frontend/src/calendar.js) | [筛选和排查](bilibili-source.md) · [资讯正文](article-news.md) · [版本边界](../src/game_assistant/version_calendar.py) |
| QQ 查询、渲染、推送 | [消息路由](../src/game_assistant/qq/message_routes.py) · [Vue 图片](../frontend/src/qq-sheet/) · [通知生成](../src/game_assistant/bot_notices.py) | [重做的设计决定](qq-image-redesign.md) · [OneBot 与指令](cloud-qq-interaction.md) · [图片运行环境](qq-browser-rendering.md) · [公开素材](qq-public-assets.md) |
| 更新与备份 | [检查和排队](../src/game_assistant/system_update.py) · [更新助手](../src/game_assistant/system_update_worker.py) · [备份和恢复](../scripts/cloud/) | [发布和回退](cloud-operations.md#发布和回退) · [异机备份](cloud-local-backup.md) |

## 按游戏查资料

- **鸣潮**（`wuthering_waves`）　[数据来源](wuwa-data.md) · [抽卡归档](wuwa-gacha-archive.md) · [攻略](wuwa-guides.md) · [扩展能力](wuwa-expansion.md)
- **异环**（`nte`，适配器目录 `neverness`）　[数据来源](nte-data.md) · [社区抽卡](nte-community-gacha-ui.md) · [逐抽账本](nte-gacha.md) · [攻略](nte-guides.md)
- **终末地**（`endfield`）　[数据来源](endfield-data.md) · [B 服关联](endfield-bilibili-server.md) · [森空岛与工具箱](endfield-toolbox.md)
- **明日方舟**（`arknights`）　[鹰角授权、官网导出助手和寻访格式](arknights-import.md)
- **崩坏：星穹铁道**（`star_rail`）　[官方统计与逐抽档案](star-rail-import.md)
- **共用展示**　[个人评估](personal-assessment.md) · [练度评分讨论记录](role-scoring.md) · [鸣潮声骸评审稿](role-scoring-wuwa-echo-spec.md) · [鸣潮培养建议](role-scoring-wuwa-training.md) · [抽卡素材](gacha-artwork.md) · [前端动效](frontend-motion.md)

## 开发与验证

在仓库根目录用 PowerShell 执行。首次安装参考 [README](../README.md#第一次运行)，锁定依赖需安装 `uv`。按改动范围选用命令。已有开发环境可跳过依赖安装。云端入口需要独立配置和数据目录，测试用临时目录和合成账号。

```powershell
# 对照当前环境与远端分支，不改变工作区
git status -sb
git log -1 --oneline
git ls-remote origin refs/heads/main refs/heads/codex/cloud-qq-public

# 后端和 QQ 开发依赖，与 CI 的锁文件和可选组一致
uv sync --locked --extra dev --extra qq --extra qq-render

# 日历、来源和版本合并
.\.venv\Scripts\python.exe -m pytest -q tests/test_bilibili_source.py tests/test_bilibili_version_notices.py tests/test_cloud_public_sources.py tests/test_public_content.py tests/test_version_calendar.py

# QQ 云端接口、绑定和通知。掌机插件在独立项目中另测
.\.venv\Scripts\python.exe -m pytest -q tests/test_qq_commands.py tests/test_qq_bindings.py tests/test_qq_onebot_message.py tests/test_bot_notices.py

# 修改表结构、备份或更新逻辑时
.\.venv\Scripts\python.exe -m pytest -q tests/test_cloud_auxiliary_backup.py tests/test_cloud_scheduled_backup.py tests/test_system_update_worker.py tests/test_system_update_branch_policy.py

# 前端测试与本机构建
npm --prefix frontend ci
npm --prefix frontend test
npm --prefix frontend run build
```

完整后端测试用 `.\.venv\Scripts\python.exe -m pytest -q`。云端构建和真实浏览器检查按 [CI](../.github/workflows/ci.yml) 执行。变更数据库时另做隔离恢复演练。发布后在上方记录应用提交、验证日期和未覆盖范围。

## 历史资料

[原始需求和现行范围](需求文档.md) · [早期设计](superpowers/specs/) · [实施计划](superpowers/plans/) · [24 小时观察](cloud-24h-acceptance-2026-10-14.md) · [云端与 QQ 验收](cloud-qq-v3-acceptance.md) · [旧发布包](cloud-unified-release-package.md)。这些资料用于追溯当时的设计和验收。旧机器的绝对路径、分支、试运行参数及当次操作授权不能直接沿用。
