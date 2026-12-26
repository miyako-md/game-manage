# 自动签到 Implementation Plan

> For agentic workers: Use superpowers:executing-plans for your assigned tasks. Steps use checkbox syntax. 主控负责计划、审核和本地集成，Opus 5.6 medium 负责编码和修复。无须另起子任务。

**Goal** 让本人用现有游戏授权，在账号页和 QQ 选择签到范围，手动或定时领取签到奖励，保留最近 30 天结果。

**Architecture** 在现有云端进程内共享一套签到服务。平台模块只负责单个目标的一次查询或提交。服务负责所有权、续期、去重、日界线和结果。网页与 QQ 均调用它。详见[已讨论的功能范围](../specs/2026-12-26-auto-checkin-design.md)，本计划采纳其中的建议边界。

**Tech Stack** Python、FastAPI、SQLite、Vue 3、AstrBot。先写失败测试再实现，用模拟上游和临时数据库。禁止访问真实账号、运行目录和生产环境。分批交给主控审核，工作者保留本地改动，由主控统一提交。

## A　平台接口

`src/game_assistant/checkin/platforms.py` 定义如下公共接口，按需在 `adapters/{endfield,neverness,wuthering_waves}/checkin.py` 实现。B 不依赖实现细节，可注入替身。为避免循环引用由 platforms 延迟导入适配器。类型为不可变 dataclass，凭据仅在调用期间传递。

```python
Target(game: str, kind: str, channel: str, server: str, game_uid: str, day: str)
Result(status: str, rewards: tuple[str, ...] = ())
async def probe(target: Target, credentials: dict) -> Result: ...
async def submit(target: Target, credentials: dict) -> Result: ...
```

沿用 wuthering_waves、nte、endfield，kind 用 game 或 community。day 为平台日期 YYYY-MM-DD。社区目标不依赖角色，game_uid 可为空。状态只用 unsigned、already、signed、verify、expired、unavailable、retryable、unknown。retryable 必须确认没写，提交后不确定一律 unknown。rewards 只放确认过的安全展示文本。绝不回传上游原文。每次只做一次主操作，额外免费领取须另有明确可领状态、身份和独立去重键，证据不足的只展示已确认回执。

- [ ] 在 tests/test_checkin_platforms.py 先写 test_strict_states，断言 `bad_shape.status == "unknown"`、`timeout_after_post.status == "unknown"`、`writes == 1`。运行 `python -m pytest -q tests/test_checkin_platforms.py` 确认红灯。
- [ ] 接入终末地既有日历和签到客户端，检票仅 gameId 3。test_endfield_scope 验证其他版区 checked 不计入，凭据不足不写。
- [ ] 接入异环游戏 1289 和塔吉多社区 2。优先核对角色记录。test_nte_scope 断言账号级 todaySign 不能让两个角色都变成 already。无明确角色证据时不假设未签。
- [ ] 鸣潮用已授权区服与核实的社区身份，test_kuro_identity 断言身份回退、需验证和库洛币限制下 `writes == 0`。提供社区查询和官方手动入口提示，禁止自动领受限奖励。
- [ ] 重跑上述命令并回归现有客户端测试，全部绿灯后报告实际支持项、数据依据与限制。

## B　云端服务和账号页接口

`src/game_assistant/checkin/{store,service,routes}.py`、`migrations/{cloud_v5,current}.py`、`cloud_app.py`、`scheduler.py`，按需调整授权与撤销钩子。只在云端启动。先注入假平台，后接 A。供 C 直接调用的 CheckinService 存在 app.state.checkin，路由以已有本人 API 前缀加 /checkin 实现。方法均返回可安全展示的 dict。

```python
def settings(self, principal) -> dict: ...
def configure(self, principal, changes: dict, *, link_id: str | None = None) -> dict: ...
async def run(self, principal, *, games: tuple[str, ...] | None = None, kind: str | None = None, link_id: str | None = None) -> dict: ...
def history(self, principal, *, days: int = 30) -> dict: ...
async def tick(self) -> None: ...
```

- [ ] tests/test_checkin_service.py 从 v4 及空库验证迁移两次均成功，失败可回滚。test_defaults 断言 `enabled is False`、`slot == "morning"`、`notify == "errors"`。运行 `python -m pytest -q tests/test_checkin_service.py` 确认失败。
- [ ] 设置字段 enabled、slot（night/morning/noon/evening）、notify（daily/errors/silent）、games（游戏键到 game/community 布尔值）、excluded_accounts、excluded_roles。返回 capabilities。首次开启要求本人 confirm 和清晰范围，后续未确认的新项目不能自动加入。提供按项目写开关及已确认刷新时间，部署默认全关。
- [ ] 测试本人作用域、角色过滤、派生授权、续期锁和多账号。test_scope 验证两个角色同一主体时 `game_calls == 2`、`community_calls == 1`。执行前再次校验授权和启用状态。处理撤权、解绑与账号删除。
- [ ] test_race 和 test_lost_reply 断言并发及重启后的 `writes == 1`。用数据库原子占位，跨用户互斥但结果隔离，未确认先复核，不重放。手动独立于自动开关，遵守排除。未知不写。
- [ ] test_due 使用上海时间覆盖四档、当天补跑、最多三次安全重试、跨日停止和最近 30 天清理。保留通知所需的最小数据，C 完成投递。GET settings/history、本人保护的设置更新与 POST run 通过 tests/test_checkin_routes.py 覆盖越权和 CSRF，原禁用路由不变。
- [ ] 运行 `python -m pytest -q -k "checkin or migration or account_scheduler"`，报告 API 实例、撤权钩子、测试结果。主控检查 A/B 集成。

## C　QQ 和插件

- [ ] 根据 B 的实际返回值，在 tests/test_qq_checkin.py 验证设计里的全部指令、限时确认与群策略。test_restricted_group 验证未获准游戏不可见且不可执行。运行 `python -m pytest -q tests/test_qq_checkin.py` 先红后绿。
- [ ] 在 qq/commands.py、消息路由和新 qq/checkin.py 接上 B。本人确认绑定发令人和范围，群聊仅按游戏汇总。图片失败退文字，超时提示已受理且能查进度，记录和「我的」脱敏。
- [ ] 在 qq/checkin_private.py 和独立插件 astrbot_plugin_game_manage 的 gm_core.py、main.py 与 tests 中测私聊回执。test_private_unknown 断言 `resends == 0`、`group_sends == 0`。独立投递，发送前复核绑定，异常合并，兼容旧端。运行 `python -m pytest -q -k "qq_checkin or draw_private"` 和插件目录 `python -m pytest -q tests`，两边通过。

## D　网页和整体验收

- [ ] 在 frontend/src/web/accounts/checkin.test.js 验证暂停恢复不改变选择、排除账号或角色、默认关闭与最近 30 天边界。先运行 `node --test src/web/accounts/checkin.test.js` 确认失败。
- [ ] 在 AccountsPage.vue 和 CheckinSettings.vue 接入 B，复用既有请求封装和样式。展示实际授权范围、风险确认、时间、通知、排除、手动执行和简单日历。待确认和未开通不显示成漏签。运行 `npm.cmd test`、`npm.cmd run build:web`，验证窄屏和桌面。
- [ ] 主控审核分支差异、脱敏与迁移兼容性。运行云端全套 `python -m pytest -q --tb=short`，检查登录、采集、抽卡提醒和插件回归，记录环境限制。真实试签与正式开放单列，合并发布另议。

## Review Focus

1. 过期授权或解绑发生在查询之后、提交之前，必须取消写入。
2. 某区服角色已签不能推断同账号其他角色已签。
3. 超时和服务重启不能把未确认变成新写入。
4. 群策略、不同网站用户和不同 QQ 绑定不能互相泄露或代操作。
5. 定时错过刷新边界不消耗补签资源，清理后只保留今天及前 29 天。
