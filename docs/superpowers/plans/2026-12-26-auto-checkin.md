# 自动签到实施与验收记录

> 主控会话负责计划、审核、本地集成和验收。五个可见的 Orca 子工作区分别负责平台、云端、网页、QQ 和插件，均使用 Codex medium。

**目标** 让本人用现有游戏授权，在账号页和 QQ 选择签到范围，手动或定时领取签到奖励，保留最近 30 天结果。

**架构** 在现有云端进程内共享一套签到服务。平台模块只负责单个目标的一次查询或提交。服务负责所有权、续期、去重、日界线和结果。网页与 QQ 均调用它。详见[已讨论的功能范围](../specs/2026-12-26-auto-checkin-design.md)，本计划采纳其中的建议边界。

**本地验证** Python、FastAPI、SQLite、Vue 3、AstrBot。先写失败测试再实现，用模拟上游和临时数据库。禁止访问真实账号、运行目录和生产环境。分批交给主控审核，子工作区本地提交，主控在集成分支逐项接入。

## A　平台接口

`src/game_assistant/checkin/platforms.py` 定义如下公共接口，按需在 `adapters/{endfield,neverness,wuthering_waves}/checkin.py` 实现。B 不依赖实现细节，可注入替身。为避免循环引用由 platforms 延迟导入适配器。类型为不可变 dataclass，凭据仅在调用期间传递。

```python
Target(game: str, kind: str, channel: str, server: str, game_uid: str, day: str)
Result(status: str, rewards: tuple[str, ...] = (), rewards_pending: bool = False)
async def probe(target: Target, credentials: dict) -> Result: ...
async def submit(target: Target, credentials: dict) -> Result: ...
```

沿用 wuthering_waves、nte、endfield，kind 用 game 或 community。day 为平台日期 YYYY-MM-DD。社区目标不依赖角色，game_uid 可为空。状态只用 unsigned、already、signed、verify、expired、unavailable、retryable、unknown。retryable 必须确认没写，提交后不确定一律 unknown。rewards 只放确认过的安全展示文本。绝不回传上游原文。每次只做一次主操作，额外免费领取须另有明确可领状态、身份和独立去重键，证据不足的只展示已确认回执。

- [x] 在 tests/test_checkin_platforms.py 先写 test_strict_states，断言 `bad_shape.status == "unknown"`、`timeout_after_post.status == "unknown"`、`writes == 1`。运行 `python -m pytest -q tests/test_checkin_platforms.py` 确认红灯。
- [x] 接入终末地既有日历和签到客户端，检票仅 gameId 3。test_endfield_scope 验证其他版区 checked 不计入，凭据不足不写。
- [x] 接入异环游戏 1289 和塔吉多社区 2。优先核对角色记录。test_nte_scope 断言账号级 todaySign 不能让两个角色都变成 already。无明确角色证据时不假设未签。
- [x] 鸣潮用已授权区服与核实的社区身份，test_kuro_identity 断言身份回退、需验证和库洛币限制下 `writes == 0`。提供社区查询和官方手动入口提示，禁止自动领受限奖励。
- [x] 重跑上述命令并回归现有客户端测试，全部绿灯后报告实际支持项、数据依据与限制。

## B　云端服务和账号页接口

`src/game_assistant/checkin/{store,service,routes}.py`、`migrations/{cloud_v5,current}.py`、`cloud_app.py`、`scheduler.py`，按需调整授权与撤销钩子。只在云端启动。先注入假平台，后接 A。供 C 直接调用的 CheckinService 存在 app.state.checkin，路由以已有本人 API 前缀加 /checkin 实现。方法均返回可安全展示的 dict。

```python
def settings(self, principal) -> dict: ...
def configure(self, principal, changes: dict, *, link_id: str | None = None, web: bool = False) -> dict: ...
async def run(self, principal, *, games: tuple[str, ...] | None = None, kind: str | None = None, link_id: str | None = None, if_revision: str | None = None) -> dict: ...
def history(self, principal, *, days: int = 30) -> dict: ...
async def tick(self) -> None: ...
```

- [x] tests/test_checkin_service.py 从 v4 及空库验证迁移两次均成功，失败可回滚。test_defaults 断言 `enabled is False`、`slot == "morning"`、`notify == "errors"`。运行 `python -m pytest -q tests/test_checkin_service.py` 确认失败。
- [x] 设置字段 enabled、slot（night/morning/noon/evening）、notify（daily/errors/silent）、games（游戏键到 game/community 布尔值）、excluded_accounts、excluded_roles。返回 capabilities。首次开启要求本人 confirm 和清晰范围，后续未确认的新项目不能自动加入。提供按项目写开关及已确认刷新时间，部署默认全关。
- [x] 测试本人作用域、角色过滤、派生授权、续期锁和多账号。test_scope 验证两个角色同一主体时 `game_calls == 2`、`community_calls == 1`。执行前再次校验授权和启用状态。处理撤权、解绑与账号删除。
- [x] test_race 和 test_lost_reply 断言并发及重启后的 `writes == 1`。用数据库原子占位，跨用户互斥但结果隔离，未确认先复核，不重放。手动独立于自动开关，遵守排除。未知不写。
- [x] test_due 使用上海时间覆盖四档、当天补跑、最多三次安全重试、跨日停止和最近 30 天清理。保留通知所需的最小数据，C 完成投递。GET settings/history、本人保护的设置更新与 POST run 通过 tests/test_checkin_routes.py 覆盖越权和 CSRF，原禁用路由不变。
- [x] 运行 `python -m pytest -q -k "checkin or migration or account_scheduler"`，报告 API 实例、撤权钩子、测试结果。主控检查 A/B 集成。

## C　QQ 和插件

- [x] 根据 B 的实际返回值，在 tests/test_qq_checkin.py 验证设计里的全部指令、限时确认与群策略。test_restricted_group 验证未获准游戏不可见且不可执行。运行 `python -m pytest -q tests/test_qq_checkin.py` 先红后绿。
- [x] 在 qq/commands.py、消息路由和新 qq/checkin.py 接上 B。本人确认绑定发令人和范围，群聊仅按游戏汇总。图片失败退文字，超时提示已受理且能查进度，记录和「我的」脱敏。
- [x] 在 qq/checkin_private.py 和独立插件 astrbot_plugin_game_manage 的 gm_core.py、main.py 与 tests 中测私聊回执。test_private_unknown 断言 `resends == 0`、`group_sends == 0`。独立投递，发送前复核绑定，异常合并，兼容旧端。运行 `python -m pytest -q -k "qq_checkin or draw_private"` 和插件目录 `python -m pytest -q tests`，两边通过。

## D　网页和整体验收

- [x] 在 frontend/src/web/accounts/checkin.test.js 验证暂停恢复不改变选择、排除账号或角色、默认关闭与最近 30 天边界。先运行 `node --test src/web/accounts/checkin.test.js` 确认失败。
- [x] 在 AccountsPage.vue 和 CheckinSettings.vue 接入 B，复用既有请求封装和样式。展示实际授权范围、风险确认、时间、通知、排除、手动执行和简单日历。待确认和未开通不显示成漏签。运行 `npm.cmd test`、`npm.cmd run build:web`，验证窄屏和桌面。
- [x] 主控审核分支差异、脱敏与迁移兼容性。运行云端全套 `python -m pytest -q --tb=short`，检查登录、采集、抽卡提醒和插件回归，记录环境限制。真实试签与正式开放单列，合并发布另议。

## 集成与上线结果

2026-12-26 已通过 [#95](https://github.com/miyako-md/game-manage/pull/95) 上线 `81603dc`，账号库升级至 v5。CI 首轮发现 QQ 帮助图新增签到说明后高度从 4461 变成 5305。核对实图后只调整帮助图的精确高度断言，「我的」保持 4490。修复后 PR 和主分支全量检查通过。五个子工作区已交付并清理。下一步见[跨日验收和回退](../../cloud-operations.md#签到发布与回退)。

- 用户在网页「账号 → 自动签到」修改设置。QQ 可发 `自动签到 开启`，核对范围后两分钟内发 `确认自动签到`。只允许部分游戏的群可操作允许的游戏，全局开关在网页调整。手动 `签到` 不会开启定时，`签到状态` 只看今天，`签到记录 2` 可翻页。
- 云端配置 `GA_CLOUD_CHECKIN_PROJECTS` 为空对象时没有可执行项目。键为游戏名和类型，如 `endfield.game` 和 `nte.community`，值为北京时间从零点起的刷新分钟数。本站已开放三款游戏和两个社区，暂定零点换日，待逐项跨日验证。配置同时控制手动和定时。关闭某项时将其移出配置并重启服务。这不会清除用户已有偏好。
- 云端先查再写，使用原有授权，只有明确未签到并且写前复核通过才提交。同一目标的重复手签显示已签，不重复展示历史奖励。响应不明先保留占位，后续仅查状态。手动回执显示平台签到日，可能早于当前北京时间日期。
- 库街区社区只查询，用户到官方手动领取。鸣潮游戏身份无法核实就停止。正常成功回执缺少签到标记时，只读复查状态和奖励。同日记录中尚未发放的奖励暂不展示。服务在约第 1、3、8 分钟补查，合并到原记录，日报等补查结束后再生成。任务只在内存中保留，重启后不恢复。已入库的奖励保留。
- 异环只返回账号级状态时，平台日期必须匹配，授权和官方绑定都必须能确定同一个唯一角色。多角色缺少角色级证据时仍返回待确认。只按上海日期读取当日实领奖励。
- 旧森空岛授权缺少渠道时，仅接受父授权已核实且匹配的官服角色。旧授权或社区缺少设备标识时，在原会话复核本人和官方绑定。终末地版区只接受唯一的布尔值或整数 0、1。正常空回执再查检票状态。
- 账号库由 v4 升到 v5。正式升级前备份并演练恢复，不能把迁移后的库直接交给只认识 v4 的旧服务，也不能复用开发中间版本的 v5 临时库。回退优先停用相关配置。确需回退数据库时应先处理备份后产生的记录，避免恢复旧状态后重复执行。
- 独立插件 [qqbot-myk #2](https://github.com/miyako-md/qqbot-myk/pull/2) 的 v0.4.0 已安装并连接。签到私聊与抽卡私聊分别领取，日报图片无法生成时可退文字，实际投递结果不明时不重复发送，不转发到群。领取后若发送失败，记录仍可从本人账号页查看。
- 单个账号的实测不能确定所有平台刷新时间、全部授权类型或多角色的实际行为。真实 QQ 送达和一个完整定时周期仍待验证。
- 网页读取 `GET /api/checkin/settings` 返回的 `revision`，设置和执行请求携带同一版本的 `if_revision`。确认范围改变时返回 HTTP 400 和 `confirmation_required`，刷新后重新核对。QQ 限时确认同样校验本人、绑定和设置。

## 2026-12-26 本地验收结果

- 网页测试 1423 项、独立 AstrBot 插件测试 122 项通过，云端完整前端构建通过。主控用构建产物连接本地 FastAPI 与临时库，在 360×800 和 1440×900 下检查了确认、暂停、恢复、立即签到和 30 天日历。
- 跨端复现过网页确认框打开后从 QQ 新增项目，旧确认一并同意了新项目。修复后旧确认得到 HTTP 400，新增项目仍未确认。刷新并看到完整范围后才可开启。
- 模拟两个角色、同一社区账号。定时两次游戏签到、一次社区签到，网页和 QQ 再次手签无重复写入。另用实际异环适配器与模拟响应复核刷新前平台日和角色证据不足时的行为。普通续期不解除验证暂停。QQ 发起的自动签到在解绑后停止。
- 插件客户端对接本地领取及回执路由，验证了重复领取、未确认回执、图片与文字回退。未接入真实 OneBot 会话。私聊领取即占位，即便发送失败也不在群里补发。
- 首轮 Python 全量测试 4351 通过、77 跳过、5 失败。两个 B 站调度回归及 QQ 攻略最小初始化问题已修复。备份拉取子进程超时测试首次出现 BrokenPipeError，未改该逻辑，复跑通过。包含这四项和浏览器攻略渲染的 601 项集成复测全部通过。未再跑整套。另一个 Linux 发布目录测试因 Windows 无创建符号链接权限（WinError 1314）未通过，本机无可用 WSL 环境。

## 2026-12-26 实签后的修复验收

- 集成后运行签到、授权、调度、迁移、QQ 和三平台客户端的 15 个测试文件，529 项通过。Windows 拒绝创建测试符号链接，迁移测试跳过 1 项。
- 经本人授权，主控使用原会话复查。原账号库只读，签到结果存入独立内存库，禁用提交和通知。三款游戏各识别一个角色，五个开放测试的项目均识别为已签，鸣潮两笔及异环一笔游戏奖励与当天记录相符。再次执行没有新增平台请求或重复领取记录。库街区社区不在可写项目内。
- 用临时库和模拟响应重现首次手签和定时签到。每轮四个未签项目各提交一次，原已签项目不提交。模拟奖励延迟后，原记录和私聊日报均补齐奖励，群消息不包含明细。重复领取、确认回执和重启后再领取均未产生第二条投递。未向真实 QQ 发送消息。

## 验收重点

1. 过期授权或解绑发生在查询之后、提交之前，必须取消写入。
2. 某区服角色已签不能推断同账号其他角色已签。
3. 超时和服务重启不能把未确认变成新写入。
4. 群策略、不同网站用户和不同 QQ 绑定不能互相泄露或代操作。
5. 定时错过刷新边界不消耗补签资源，清理后只保留今天及前 29 天。
