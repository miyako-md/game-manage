# 云端运行、发布与恢复

## 版本核对

1. 更新远端引用后执行 `git rev-parse HEAD origin/main origin/codex/cloud-qq-public`。若有差异，核对提交和改动文件。单纯更新文档无需重启业务。
2. 比对 [HTTPS 健康接口](https://game.rekibot.cloud/api/health) 的 `version.commit` 和 `version.frontend_commit`、服务器 current 的实际目录、Git HEAD 与受控文件差异。确认网页、QQ、更新器、备份定时器状态。
3. 检查 `frontend/dist/build-info.json` 的 commit 和 mode。Windows 单用户使用 local，生产使用 cloud。跨平台比对资源时用同一提交、换行格式、依赖锁和构建模式，单独核对额外保留的历史缓存。云端使用 [正式构建脚本](../scripts/cloud/build_frontend.py)，它会在 index.html 添加云端模式标记。2026-12-20 用 LF 源文件构建并统一入口换行，135 个产物的 SHA-256 均与线上对应文件一致。
4. 在项目虚拟环境执行 `node scripts/export_qq_guides.mjs --check`，检查三款攻略快照。生产内部接口仅通过受控服务调用，渲染和消息送达分别记录。

## 角色评分发布与撤回

北京时间 2026-12-27 17:23:27 由 `81603dc` 切换到 [#98](https://github.com/miyako-md/game-manage/pull/98) 的 `2439f65`。主分支和部署分支检查成功，安装和状态查询均为 `completed`。公网前后端、实际目录、构建信息及发布包的 593 个网页文件一致。首页、`/next.html`、`/classic.html` 均提供新版入口，未登录访问鸣潮和异环的评分接口返回 401。

本站只在 API 单元 `game-manage-cloud-trial.service` 的 `role-scoring.conf` 中设置 `GA_ROLE_SCORING_PROFILES=batch:all:88f43c627fad31b8`。没有改通用默认值。网页和 QQ 共用这项设置。实际 API 进程已核对该值，在已安装的代码上用合成资料独立核对 131 个定义、162 套玩法、284 个项目。另用正式浏览器、字体和公开立绘在隔离网络中生成三张 1080 像素宽的 QQ 图，未发送到 QQ。更多记录见[开发与验收](role-scoring-development.md)第 143 轮。

如需暂停，按[分游戏与分项目选择](role-scoring-release.md#版本与启用)替换该单元的全量键，或撤下该配置文件恢复原关闭状态。核对云端 TOML 顶层没有显式覆盖后执行 `systemctl daemon-reload`，按运维窗口重启 API。确认新查询不再带有已撤回项目。不要清空个人评分库或账号档案。应用版本回退另按[发布和回退](#发布和回退)处理。

## 签到发布与回退

2026-12-26 15:02（北京时间）切换到 [#95](https://github.com/miyako-md/game-manage/pull/95) 的 `81603dc`。前后端提交一致，账号库已从 v4 升级到 v5，完整性快检和外键检查通过。未登录访问签到设置和历史均返回 401。配套插件 v0.4.0 的签到私聊通道已连接，尚待验证真实日报。

**开放范围**　服务默认配置为空。本站在 `game-manage-cloud-trial.service` 的 `checkin-projects.conf` 中将 `GA_CLOUD_CHECKIN_PROJECTS` 设为下列 JSON，控制手动和定时签到。库街区社区仅支持查询和提示手动领取。

```json
{"wuthering_waves.game":0,"nte.game":0,"nte.community":0,"endfield.game":0,"endfield.community":0}
```

数值是北京时间从零点起的分钟数。五项暂按零点换日，尚未跨日核实，尤其要核对森空岛。用户默认关闭自动签到，开启后默认早上错峰执行，默认只通知异常。

**首次跨日验收**

1. 检查切换后的首次夜间备份任务结果、备份文件可读性和隔离恢复后的 v5 库。定时器等待中不能证明上次备份成功。
2. 选择已由本人开启全部五项、早上时段和每日汇总的测试账号。对照官方在换日前后的签到日和状态。次日 06:00–08:00 等待自然调度，不提前手签。核对每个角色和社区账号的结果，已签项目没有再提交。发现日期不符先暂停对应项目。
3. 检查鸣潮延迟到账的奖励是否只读补入原记录。请收件人确认只收到一次 QQ 私聊汇总，群里没有奖励明细。不要手动调用领取接口探活。见[签到和私聊回执](cloud-qq-interaction.md#签到和私聊回执)。

**暂停和恢复**　获准操作后，从配置中移除异常项目，或用 `{}` 暂停全部项目。修改 systemd 配置后执行 `systemctl daemon-reload`，重启 `game-manage-cloud-trial.service`，复核健康状态和可用项目。用户偏好仍保留，恢复前应核实平台日和已有记录。优先发布兼容 v5 的修复。不可用只支持 v4 的旧程序直接打开 v5 库。确需恢复时，先停止写入并保全当前数据，使用切换前的备份及独立密钥在隔离目录恢复，核对切换后新增的数据与已领取记录再决定如何切回。

## 现有站点（2026-12-20 核对）

[游戏管家](https://game.rekibot.cloud) 已启用 HTTPS、多用户、定时采集、QQ 群查询与每日备份。Windows 本机版独立使用 `127.0.0.1:8010`。手机流量登录见文末历史记录，[24 小时基础运行观察](cloud-24h-acceptance-2026-10-14.md) 于 10 月通过。最近一次发布和未验收事项见[文档导航](README.md)。

| 检查对象 | 当前部署 | 容易混淆的地方 |
| --- | --- | --- |
| 发布 | `/opt/game-manage-cloud-managed/current` 指向 `releases/<提交号>` | 下方不带 `-managed` 的路径仅是新装示例 |
| API | `game-manage-cloud-trial.service`，回环端口 8020 | 名称保留 trial，实际服务公网用户 |
| 更新助手 | `game-manage-updater.service`，跟踪 `codex/cloud-qq-public` | 单独更新 `main` 不会切换当前站点 |
| QQ | [OneBot 群机器人](cloud-qq-interaction.md) 使用掌机隧道 | 官方客户端服务进程存活不能证明群消息送达 |
| 夜间备份 | `game-manage-cloud-trial-backup.timer` 触发同名 service | 定时器正常等待时，最近一次任务仍可能失败 |

### 只读核查

在已获访问权限的服务器上运行。核对公网响应的 `ready`、`version.commit`、`version.frontend_commit` 和实际发布目录。健康检查通过后，仍要查各游戏内容和采集时间。

```sh
curl -fsS https://game.rekibot.cloud/api/health
readlink -f /opt/game-manage-cloud-managed/current
systemctl show game-manage-cloud-trial.service -p ActiveState -p NRestarts -p WorkingDirectory
systemctl is-active game-manage-updater.service game-manage-cloud-trial-proxy.service
systemctl list-timers game-manage-cloud-trial-backup.timer --all
systemctl show game-manage-cloud-trial-backup.service -p Result -p ExecMainStatus -p ExecMainExitTimestamp -p ExecStart -p DropInPaths
```

### 发布和回退

1. 对照 [CI](../.github/workflows/ci.yml) 核对要发布的完整提交号。比较线上版本、主分支和部署分支。当前环境将同一个通过检查的提交快进到部署分支。遇到分叉先查清差异，不强推。
2. 核对可读备份和独立密钥。按[从电脑发布](#从电脑发布)执行 `check`，确认目标和发布授权后执行 `install`。断线时使用 `status` 查询，避免重复提交。
3. 要求任务为 `completed`，前后端和发布目录均匹配目标。核对三款游戏的采集状态、日历版本、代表性活动日期和 QQ 回图。分类规则变化时等历史回补完成，再确认主来源。
4. 若失败，先查助手状态、当前目录和健康响应，确认是否已经恢复。若需人工恢复，先确认写入是否恢复、有无新增数据和数据库兼容性。保留现有数据，隔离恢复与目标程序匹配的备份后再安排切换。不要直接用旧程序打开新结构。

### 从电脑发布

服务器构建网页的内存不够（现有网站约需 385 MB，限制为 320 MB），因此改在电脑上打包。需要 Git、Node.js 22 以上、Python 3.11 以上、已登录的 `gh`，以及能用 sudo 的 SSH 主机名。

```powershell
python scripts/cloud/publish_release.py check --server gm-admin     # 上传并核对，不改动线上版本
python scripts/cloud/publish_release.py install --server gm-admin   # 核对后输入版本号确认，再切换
python scripts/cloud/publish_release.py status --server gm-admin    # 查看进度或上次结果
```

- 只能发布部署分支在 GitHub 上的最新提交，并且该提交的 CI 已成功。不能安装较旧的提交，撤回改动用新提交。
- 服务器端是 [install_release.py](../scripts/cloud/install_release.py)。备份、切换、健康检查、退回和中断恢复沿用更新助手的代码，只把下载和网页构建换成上传的包。它作为独立服务 `game-manage-release-install` 运行，SSH 断开不影响安装。
- 安装期间更新助手会暂停，结束后恢复。已有更新任务，或状态为 `recovery_required` 时拒绝安装。
- 准备失败不影响网站。新版本检查未通过时退回原版本和原数据。
- **不要再用网页上的“系统更新”执行更新。** 它仍在服务器上构建，可能超时。已安装的助手还缺少一处修复：新版本反复崩溃会用完 systemd 的启动次数（5 分钟 3 次），原版本也无法启动。重装助手后才会生效。

CI 每次都在一次性机器上用真实服务演练：只核对、正常发布、无法启动的版本退回、中途终止后重试。2026-12-23 首次用于线上，从 `54c237a` 更新到 `71b0117`，停服务到检查通过约 6 秒，QQ 服务随后恢复运行。

### 网页的网址

[build_frontend.py](../scripts/cloud/build_frontend.py) 把同一个页面写到 `/`、`/next.html` 和 `/classic.html`。`/classic.html` 原来是旧版网页，现在只为旧书签保留。

旧版网页已从代码中删除（2026-12-25 上线）。更新助手不会安装较旧的提交，要恢复旧版网页，需要撤销删除它的提交，再作为新提交发布。

### 网页图片缓存

新界面的官方图片由服务下载、裁剪后放在 `cloud_data_root` 旁边的 `web-art/`，与 `qq-public-assets/` 并排。清单固定为 353 张，约 36 MB（原有 260 张按平均大小估算约 16 MB，QQ 角色图新增的 93 张本机实测 20 MB）。服务启动 60 秒后在后台逐张补齐，网页用的图在前，只给 QQ 用的 93 张在最后，清单里去掉或改过的旧图会自动删除。这个目录不进备份，删掉后会重新生成。

日志里的 `web_art_failed` 表示某张图没有取到，10 分钟后可再试，期间网页显示备用图。官方换了地址时运行 `scripts/update_web_art.py`，更新清单后发布。

### 线程上限

服务单元的 `TasksMax=128` 同时算上 QQ 出图的浏览器（常驻约 105 个线程）。网站自己的工作线程由 `cloud_app.py` 的 `WORKER_THREADS` 限制为 6 个。日志出现 `can't start new thread` 说明又到了上限，用 `systemctl show <服务名> -p TasksCurrent -p TasksMax` 查看。

### 图片处理后的内存

2026-12-24 新版 QQ 图上线后，发 6 张图，主服务从 319 MB 涨到 781 MB，最高 843 MB（限速线 896 MB）。主进程 344 MB 里有 207 MB 是多个线程解压大图后留下、没有还给系统的内存。

当天给主服务加了三个环境变量：`MALLOC_ARENA_MAX=2`、`MALLOC_MMAP_THRESHOLD_=262144`、`MALLOC_TRIM_THRESHOLD_=262144`。用合成图片在服务器上测试，处理完后的占用从 108 MB 降到 16 MB，最高从 297 MB 降到 207 MB。真实出图的效果还没确认。线上写在服务的环境文件里，仓库模板写在 [game-manage.service](../deploy/cloud/game-manage.service)。

QQ 角色图上线前另加两项限制，服务器上的效果还没测：

- 同时解码的图片最多 2 张（`qq/assets.py` 的 `DECODING`）。
- 出图页面每画 30 张关掉重开（`qq/a_rendering.py` 的 `PAGE_IMAGES`）。本机连续出 90 张时，不换页面浏览器各进程合计从 0.5 GB 涨到约 1.4 GB，换页面后回落到约 0.6 GB。这是 Windows 上的数，各进程共用的内存会重复计算，只用来比较。

### P3-C5 提醒兼容性

提醒沿用 reminders.db 的个人规则、投递和站内消息表，未新增表。启用卡池提醒后，规则 JSON 含 draw_deadline_hours。旧版本模型严格拒绝未知字段，人工回退前须检查规则兼容性，在隔离副本验证并保留升级后增量。不要直接用旧版改写新规则。未启用该提醒的规则不保存此字段。发布助手自动恢复与人工回退应分开处理。

### 每日备份故障排查（2026-12-22 更新）

12 月 6 日上线 OneBot 后，旧备份任务仍从 10 月发布目录导入代码，无法识别 `reminders.db` 新表。12 月 7 日至 19 日连续失败，返回码 2。12 月 19 日改用已演练的 `ec9cad0` 备份程序，并在 `2cb929e` 发布后再次验证成功。当时备份程序固定版本，不随网页更新切换。

12 月 20 日至 22 日再次连续失败。P3-C6 为 `reminders.db` 新增 `qq_draw_rules` 和 `qq_draw_delivery`，`ec9cad0` 的检查报 `unsupported_auxiliary_schema`。12 月 22 日用 `d6f2b0d` 完成隔离备份和恢复，17 个数据库的完整性和行数核对通过，随后切换定时任务并手动触发成功。切换后的首次夜间定时执行尚待核对。

- **备份程序跟随线上版本**：[run-nightly-backup.sh](../deploy/cloud/run-nightly-backup.sh) 每次执行时取 `current` 指向的发布目录，并从 API 服务的启动参数读取实际配置和数据位置。目录不是 root 所有或可被他人改写时拒绝执行。线上副本由 systemd 覆盖文件启用，修改脚本后需另行安装。用 `--check-target` 只核对目标，不备份。发布含表结构变更的版本后，仍应手动触发一次并校验新集合。
- 先看有效的 `ExecStart` 和覆盖配置。单看仓库里的 service 模板会漏掉线上覆盖项。按实际运行配置定位身份库和数据根目录，不能靠目录名猜。当前备份集合在 `/var/lib/game-manage-cloud-trial-backups/`。
- 最近一次服务结果应为 `success`、退出码 0，且时间与最新完整集合一致。核对 `complete.json`、`cloud/manifest.json`、`qq-state.db` 和校验值。`.pending-*` 是未发布的暂存集合，排查时保留。
- 新增数据文件或修改表结构时，对照 [inventory 和辅助表检查](../scripts/cloud/backup.py)、[定时任务](../scripts/cloud/nightly_backup.py) 和 [恢复校验](../scripts/cloud/restore.py)。先在受限新目录建集，使用集合的 `cloud/` 子目录隔离恢复，单独检查 QQ 状态库。验证后才更换定时任务，复查正式执行结果。不要关闭结构检查来消除报错。
- 定时任务会执行保留策略。手工触发也会清理超期集合。发布前快照、夜间备份和[异机副本](cloud-local-backup.md)需分别验证。

### P3-A 管理员运行检查

管理员总览每两分钟读取 `GET /api/admin/dashboard-status`，服务端缓存 30 秒。备份检查通过只读 systemd 查询最近退出结果，失败或超过 27 小时未完成时提示。它无法证明集合可以恢复。OneBot 通知超过 5 分钟未拉取或最老待发项超过 10 分钟时提示。该检查不消费队列。页面关闭后不会向群或私人账号发送运维消息。

日历检查随云端公共采集运行。核对被过滤的更新公告、版本落后、同版本骤减（原有至少 6 项且减少超过一半）、有新采纳公告但排期连续三天不变等情况。连续异常安排一次历史回补，遵守来源退避。原生日历回退或骤减时保留旧快照。B 站读取保护只在进程内保留上一次可用日历，最多 24 小时。检查入口见 [calendar_health.py](../src/game_assistant/sources/calendar_health.py)。

### 云端日历订阅

仅为 API 服务注入独立的 `GAME_MANAGE_ICS_SECRET`（建议 32 随机字节转十六进制）。未设置时无法订阅，文件导出仍可用。网站登录后通过 `/api/calendar/subscription` 取得按游戏签名的链接。日历客户端无网站会话，只凭该链接读取活动名称和时间，不包含私人标记、账号、凭据或通知。相同范围共用链接，轮换密钥后所有旧链接失效。不要记录带查询参数的订阅网址。输出缓存 5 分钟，不主动触发采集。

## 新建实例与配置示例

以下路径、服务名与用户均为示例。已部署环境沿用上方的受管发布流程。

使用独立发布目录 `/opt/game-manage-cloud/releases/<revision>`，`current` 指向已验收版本；不要修改 LOLhelper 的目录、配置、密钥、端口或现有 `sync.rekibot.cloud`/`:8443` Caddy 站点。API 使用 `game-manage-cloud` 用户，QQ 使用 `game-manage-qq` 用户；两个用户没有彼此数据目录写权限。API 只有一个 worker 和一个 OS 锁保护的调度器。QQ 不运行游戏调度器。

先检查拟用的回环端口 `ss -ltnp`；模板 API 为 `127.0.0.1:8020`。端口在 `[runtime].port`、Caddy 上游、`QQ_INTERNAL_URL` 三处同步配置。服务只能绑定回环地址；外网通过新 Caddy 站点进入。`QQ_INTERNAL_HOST=game.rekibot.cloud` 提供应用 Host 校验要求的 authority，网络连接仍直达回环。Caddy 明确拒绝 `/internal` 和 `/internal/*`，其中 QQ bearer 接口和运维检查不能从外网访问。

操作者在独立发布环境安装 Python 项目及 `qq` extra（只有启用 QQ 时），前端按锁文件执行 `npm ci`。不要安装到本地正式使用的虚拟环境。将 `deploy/cloud/cloud.example.toml` 复制到操作者专用位置 `/etc/game-manage-cloud/cloud.toml` 并设置所有实际路径；示例不是可直接启用的配置，外置密钥和前端产物必须先准备好。运行入口不会自动读取旧 `config.toml`、导入本地凭据或生成替代密钥。

```sh
python scripts/cloud/build_frontend.py --frontend frontend
python -m game_assistant.cloud_runtime --config /etc/game-manage-cloud/cloud.toml --check
python -m game_assistant.cloud_runtime --config /etc/game-manage-cloud/cloud.toml
```

前端构建工具显式设置 `VITE_SERVICE_MODE=cloud`，依次执行 `npm run build` 和 `npm run build:web`，成功后给网站页面添加模式标记，并写到三个网址。云端模式的第一次构建只出 QQ 图片页面 `render-b.html`，不出 Windows 本机版的页面。更新助手从 `index.html` 开始查找旧标签页还要用的文件，以后若有页面使用另外的文件，要在 `index.html` 里写出它们的名字。专用静态 helper 只公开实际 dist 文件的精确路径，拒绝符号链接、数据目录和未知 artifact；JSON 仅允许已知图标来源 `game-icons/sources.json` 与不含私密配置的版本标记 `build-info.json`。它不公开配置、密钥、数据库或源码，不使用 catch-all 覆盖运行时账户 API。

管理员可在网页右上角打开“系统更新”，检查受保护配置指定的分支。执行更新需先安装独立助手，配置和首次接入步骤见[网页更新助手说明](../deploy/cloud/updater-setup.md)。普通网站用户无此入口和接口权限；网站进程不获得写程序目录或启停服务的权限。现有无 Git 发布记录的安装需先经人工建立可核验版本，不会直接改造线上目录。

外置 grant 密钥必须是 32 字节随机二进制，Linux 文件 owner 为 API 用户，权限 `0600`，父目录仅授权该用户。例：在已创建、授权的专用密钥目录中使用下面命令；文件独占创建，已有密钥不会覆盖。不要把密钥内容写入配置、日志或报告。

```sh
python -c 'import os; f=os.open("/etc/game-manage-cloud/grants.key",os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600); os.write(f,os.urandom(32)); os.close(f)'
```

网站初始管理员使用已有 identity 管理 CLI／服务，在专用数据库初始化；密码、验证码、人机验证由操作者处理。QQ AppID、AppSecret、allowlist 和独立服务 token 使用 owner-only 环境文件，参照 `service.env.example` 与 `qq.env.example`，填好后的文件不得提交。API `GA_QQ_SERVICE_TOKEN` 与 QQ `QQ_SERVICE_TOKEN` 必须相同，但不复用游戏授权密钥。网站 Cookie 不能替代 QQ bearer。镜像功能默认关闭；若后续进行受控图片验收，可安装 Ubuntu `fonts-noto-cjk` 并通过 `GA_QQ_IMAGE_FONT_PATH` 指向系统 NotoSansCJK 字体，禁止打包 Windows 字体。官方 QQ 上传与 OneBot 插件回图的验收范围不同，按对应通道分别核查。

鸣潮开始登录需要查询服务器的实际出口公网 IP。运营者可在云端 TOML 顶层设置 `wuwa_login_public_ip_url`，默认 `https://api.ipify.org`；当前允许 `https://api64.ipify.org`（IPv4/IPv6）及 `https://checkip.amazonaws.com`。值不带 query（包括 `?format=json`）、fragment 或用户凭据；仅选择服务器已实测可达且返回纯文本有效公网 IP 的来源。HTTPS 证书正常校验，单次超时 10 秒，无自动回退、重试或代入 SSH 地址；无效／私网结果会拒绝初始化。该选项只来自运营者配置，网站登录请求不能指定查询 URL，不改变手机号、极验或短信流程。普通 wheel 安装须在新 release 中重新安装包并核对实际导入版本，不能只改发布目录源码假设已生效。

### QQ 自动建账号的上限

`qq_register_limit` 写在云端 TOML 里，和其他 `qq_` 设置在一起，默认 30，范围 0 到 1000。它是在群里登录游戏（终末地扫码，鸣潮和异环用链接）能自动建出的网站账号数，只数没有停用的。填 0 时不自动建，已经绑定的人仍然可以登录。改完要重启主服务。

现在有几个，在服务器上只读查询：

```sql
SELECT COUNT(DISTINCT u.user_id) FROM users u JOIN qq_link_codes c ON c.user_id=u.user_id
WHERE u.disabled_at IS NULL AND c.code_id LIKE 'qq-login:%';
```

解除绑定不会腾出名额，停用账号才会。

`登录 鸣潮`、`登录 异环` 的链接用 `qq_dashboard_url` 拼成，并且要 `qq_dashboard_urls_approved = true`。缺一个就不发链接，改写在网站登录的步骤。链接和网站短码只在主服务的内存里，重启或发布后没用完的作废，让群友重新发指令。这部分不改数据库版本，可以直接退回上一个版本。

## 采集周期与手动刷新

公共资讯、日历和异环配队由 `cloud_public_poll_seconds` 控制。[代码](../src/game_assistant/config.py)和[模板](../deploy/cloud/cloud.example.toml)默认 21600 秒，现有站点自 12 月 6 日起显式设为 3600 秒。私人数据默认 900 秒。终末地官网另有缓存。过期判断还考虑各来源间隔、最近成功时间和失败状态。不要用本机版的 10 分钟 B 站周期推算云端。

需要立即更新时，管理员在「今日总览」点「采集与回补」：每个游戏立即排一次公共采集（终末地强制刷新官网缓存，B 站回补近 60 天；B 站处于失败退避时跳过 B 站并在进度中注明），同时刷新管理员本人各账号的私人数据；同一游戏已在采集时合并，不重复排队，全站 5 分钟内只能触发一次。

每日攻略检查（以下为 2026-10-22 的 M9 机制记录，当前目录数量见[攻略复核](guide-ocr-batch.md)）：调度器键 `('guides','daily')`，北京时间每天 `cloud_guide_check_time`（默认 `"05:30"`，`HH:MM`，启动时校验）后运行一次。顺序：鸣潮全角色（46 个静态条目 + 默认权重表中无静态条目的角色；角色间隔 3 秒；只在首选帖变化时提炼，每轮最多 8 个）→ 深塔（到期才查）→ 异环 2 个收录帖（缓存超过 24 小时才请求）→ 异环攻略作者轩儿Zero 的帖子列表（塔吉多免登录接口 `/bbs/wapi/getUserPostList?uid=10208854&count=20`，24 小时缓存，1 次请求）：标题为“异环角色 | V… <角色>培养攻略一图流”或“异环V…全角色养成一图流”、且帖子 ID 大于目录对应来源的帖子列为新帖（2026-10-28 起）。新帖不自动提炼：目录里没有的角色在攻略页先展示新帖原图（标“新帖 · 仅原图”），已有角色提示“作者已发布更新版本”。使用独立供应者信号量 `kurobbs_public`，不占用私人轮询的全局并发；复用 `public_tools` 上同一组攻略服务实例，与管理员按钮共用锁。运行记录在 `public.wuwa-guides.sqlite3` 的 `guide_runs` 表，重启不重跑当天已开始的时段；API 关停时取消进行中的检查并记为 `stopped`（`stop_code=shutdown`）。库街区 429/403 立即停止鸣潮部分并跳过深塔，日志 `guide_job_stopped code=http:429`；每轮结束一行 `guide_job_finished outcome=ok|partial|stopped|failed checked=… extracted=… failed=…`，不含玩家标识。该键**不要写进服务器 TOML**：默认值即生效，旧版本回滚时会拒绝未知键；确需改时间再显式加一行。

管理员接口（管理员 + CSRF，与其他 `/api/admin/*` 一致）：`GET /api/admin/guides` 返回任务状态（`idle/queued/running`、上次运行、下次时间、冷却剩余秒数）、鸣潮名单检查覆盖、待处理新帖、提炼失败与检索失败码、深塔当期覆盖与失败码、异环原帖读取时间/过期/失败/摘要变化、作者帖子列表检查时间与新攻略帖（`nte.author_checked_at`、`nte.new_posts`）；鸣潮待处理新帖带 `state`（`not_extracted` 未提炼 / `extracted_empty` 已提炼但没识别到内容，原帖是图片且线上无 OCR / `awaiting_review` 有静态攻略、提炼结果待人工核对）、原帖链接，未提炼的可在卡片上直接调用 `POST /api/admin/wuwa/guides/updates/extract` 立即提炼。以上只读缓存不访问上游；`POST /api/admin/guides/check` 把同一后台任务立即排队，已排队或运行中时合并（202 `{"state":"queued"|"merged","retry_after":600}`），全站 10 分钟冷却（429 `guide_check_cooldown` + `Retry-After`），调度器未运行时 503 `scheduler_unavailable`。

`game-manage.service` 与 `game-manage-qq.service` 是待审核模板。只在新独立路径安装；检查 `systemd-analyze verify` 后再启用。资源初值：API `MemoryHigh=512M/MemoryMax=768M`，QQ `192M/256M`；CPU 配额分别 150%/50%，失败最多 300 秒内重启 3 次。OOM 停止后查看失败并告警，不能无限重启。数值是试运行初值，不是容量结论。`journald-cloud.conf` 安装到专用 `/etc/systemd/journald@game-manage-cloud.conf.d/limits.conf`，namespace 日志保留最多 64MiB/7 天，运行时最多 16MiB；不调整现有服务全局日志策略。

合并 Caddy 片段到操作者审核的新配置后先运行 `caddy validate --config <reviewed-config>`。只有校验成功、域名解析/TLS 实测及明确切换授权后才 reload；模板不得替换整份服务器配置。`__Host-ga_session`/preauth 为 Secure、HTTPOnly、SameSite=Lax，无 Domain、Path=/，要求真实 HTTPS。HTTP 页面不能作为网站登录验收。

## 方舟寻访与星铁跃迁

网站账号功能启用时，可从侧栏或手机「档案」进入[两个独立的抽卡档案](arknights-star-rail.md)。不用在服务器上运行 Windows 客户端。云端只注册方舟授权和档案接口，星铁的本机浏览器与临时链接接口不在云端开放。前端使用 `scripts/cloud/build_frontend.py` 构建。

- 方舟由用户主动扫码，或明确选择本人在本站已登录的终末地通行证。服务器需要直接通过 HTTPS 访问 `as.hypergryph.com`、`binding-api-account-prod.hypergryph.com` 及 `ak.hypergryph.com`。未完成的扫码使用单进程内存，重启后需重新发起。长查询最长 150 秒，同时最多 6 个网站账号刷新。请核对反代超时，转发 Cookie、`X-CSRF-Token` 与 `X-Archive-User`，避免记录请求体或缓存私人响应。
- 如另设内容安全策略，二维码需要 `img-src data:`，官方图片涉及 `web.hycdn.cn`、`act-upload.mihoyo.com`、`upload-os-bbs.hoyolab.com`、`is1-ssl.mzstatic.com`。星铁内嵌视图需要 `frame-src https://act.mihoyo.com https://act.hoyolab.com`。保留本站原有策略中正常业务需要的来源，勿使用通配符放开任意网站。
- 逐抽档案和规划随 `snapshots.db` 备份。独立扫码凭据或授权引用位于首次绑定时才创建的 `draw-credentials.db`。升级运行服务时一并升级备份及恢复工具，旧脚本可能拒绝识别新文件。恢复会核对该库的表结构、网站用户、用途和密文。外置授权密钥必须单独保管。没有普通游戏授权也可能存在方舟授权。

## 在线备份与新目录恢复（示例）

已有 identity CLI 只读取 Settings 键，不能直接读取含 `[runtime]` 的运行配置。使用 `identity-admin.example.toml` 另建操作者配置，确保 cloud_db_path 与运行配置完全相同且为绝对路径，然后执行 `python -m game_assistant.identity.cli --config /etc/game-manage-cloud/identity-admin.toml bootstrap-admin`。管理员口令由终端 getpass 输入；不要交给代理或写入脚本。

在线备份使用 SQLite backup API，支持源 WAL 正在写入；不复制主库文件代替在线备份，也不复制 WAL/SHM。副本转换为 DELETE journal 以形成独立可读文件。清单包含身份库、snapshots、private_scope 验证的全部私人账本、已知公共数据库和静态迁移报告/manifest。未知数据文件、未来身份版本、符号链接、重叠目录或已有目标会失败；日志和 scheduler 锁不备份。若出现公共 credentials sidefile，工具拒绝而不静默丢失，需先核对云端隔离配置。QQ 独立进程 state.db 属于 replay/传输状态，另做在线 SQLite 备份；不包含游戏凭据，也不能替代中央库备份。

```sh
python scripts/cloud/backup.py --source /var/lib/game-manage-cloud/data --identity /var/lib/game-manage-cloud/identity.db --destination /operator-chosen-backup/new-backup-id --key /etc/game-manage-cloud/grants.key
python scripts/cloud/restore.py --source /operator-chosen-backup/new-backup-id --destination /var/lib/game-manage-restore/new-drill-id --key /operator-separate-key-restore/grants.key --live-root /var/lib/game-manage-cloud/data
```

目标目录必须尚不存在且不与输入或密钥路径重叠。恢复生成 `identity.db`、`data/*` 与脱敏 restore-report，须新建配置指向恢复目录，原运行库和备份原件保持不变。恢复核对版本、完整文件清单、SHA-256、SQLite quick_check、密钥指纹，并对全部启用 grant 实际 AES-GCM 解密验证；没有 active grant 明确报告 `no_active_grants`，不伪称有凭据可读。清单不是数字签名；备份及清单必须放在可信、访问受控的存储。

一致性范围是**逐文件在线一致性**，manifest 固定记录 `whole_system_snapshot=false`。不同 SQLite 文件之间没有原子跨库事务；并发撤销／刷新／建分片可能令跨文件状态不同时。工具检测 inventory 变化，但不能证明跨库同一时点。需要最终切换快照时先停止 API 和 QQ／所有写入者，记录停写证据，再备份并恢复演练；工具不因一个命令参数就声称整系统快照。中断的 `.b-*`/`.r-*` 暂存目录不会发布，保留供操作者检查，不自动删除或当成成功重用。

单次 `backup.py` 不清理旧集合。`nightly_backup.py` 保留最近 7 天的集合，并在此前 4 个七天区间内各保留最新一份。同机备份无法覆盖整机丢失。密钥须另行安全保管并验证可恢复性。

## 合成 HTTPS 与验收

在独立开发副本根目录执行，先按[开发导航](README.md)安装依赖。构建会替换该副本的 `frontend/dist`，不要与正在使用的本机看板共用产物。

以下只操作新建合成目录，账号数据、授权、资讯与日期全部为 fixture；真实社区授权和 QQ 内部发送路径被拒绝，轮询仅允许手动触发本地缓存 adapter，没有周期采集。localhost 证书由已安装的 cryptography 生成，仅 7 天有效且未加入全局信任。浏览器须确认该本机测试证书；公网必须使用正常可信 TLS。为浏览器验收新建 2 用户目录，为 ASGI 负载新建 20 用户目录，不能指向生产数据。

```powershell
$qa = Join-Path '.superpowers' ("qa-" + [guid]::NewGuid().ToString('N'))
npm --prefix frontend ci
.\.venv\Scripts\python.exe scripts/cloud/build_frontend.py --frontend frontend
.\.venv\Scripts\python.exe scripts/cloud/qa_fixture.py create --destination $qa --frontend-dist frontend/dist --users 2 --port 8446
.\.venv\Scripts\python.exe scripts/cloud/qa_fixture.py serve --destination $qa
```

访问 `https://localhost:8446`，合成账号 `qa_user_01`/`qa_user_02`，共用仅测试密码 `Synthetic-test-password-01`。创建命令只显示这些合成登录信息；绝不显示密钥。创建已有目录会拒绝，不要重建覆盖已生成实例。退出服务用 Ctrl+C。

```powershell
$loadQa = Join-Path '.superpowers' ("load-" + [guid]::NewGuid().ToString('N'))
.\.venv\Scripts\python.exe scripts/cloud/qa_fixture.py create --destination $loadQa --users 20 --port 8445
.\.venv\Scripts\python.exe scripts/cloud/verify.py --source $loadQa --requests 600 --output "$loadQa.json"
```

verify 只接受 synthetic marker；轮流测 20 用户 × 3 游戏缓存查询、真实会话隔离（非本人统一 404）、真实 scheduler 刷新合并。数据均在本地，无真实上游压力。P95 <2 秒、HTTP 错误率 <1% 是初始提议指标；本地 ASGI 延迟不含公网/TLS、真实 QQ、客户端渲染，不能外推 Ubuntu 2 核约 2GB 的容量、图片峰值或 24 小时稳定性。正式负载验收还需分阶段增加并发并记录实际 Linux 内存、写锁、OOM、原 LOLhelper 健康及 QQ 端到端延迟。

首次试运行的历史验收清单包括 Linux 安装／启动／外置密钥解密／关停与重启；完整后端及前端回归；至少两名真实用户、两设备、手机流量验证归属、会话撤销、授权复用和来源日期；真实 QQ 官方沙箱到业务查询；受控图片测试；24 小时资源与原服务观察。上述项目需要各自的验收记录，合成测试只覆盖其中一部分。

## 历史切换记录

### 2026-10-13 试运行状态（当时配置）

公网 `https://game.rekibot.cloud` 已启用且用户手机流量登录、鸣潮/异环查询和公共公告/日历显示通过。后端独立 release 为 `e20e18285e3eeb8de0b2ebbe55b899f69d8476c7`，前端保持 `4828931`；旧 LOLhelper 和原 Caddy 站点保持。周期从 01:52:43（UTC+8）启用，单 worker、单 OS 锁、全局/来源并发 1，私人 900 秒、公共 600 秒；终末地公共源自身缓存 4 小时。

有限观察从 10 月 13 日 01:54:49（UTC+8）到 10 月 14 日约 01:54:51，每 5 分钟采样。transient unit 为 `game-manage-cloud-trial-observe-20261013T012533-7368cc76.service`，结果目录 `/var/lib/game-manage-cloud-trial-observation/20261013T012533-7368cc76/logs`；停止观察只能停止该独立 unit，不停止业务服务。观察器到期自行结束，助手每小时跟进 ID `24` 在终态审查后暂停。无结果或样本不足须记为中断/未完成，不能按时间推定通过。详细边界见 [试运行准备与观察](cloud-trial-readiness.md) 和 [验收记录](cloud-implementation-acceptance.md)。

保留版本化程序、锁文件、迁移报告和原库最终一致性备份。正式 QQ 审核、DNS/TLS启用与公网访问切换须材料齐备后单独确认。切换前停写旧系统；新库启用后新增记录独立导出核对。回退先停新进程，使用匹配旧 schema 的旧程序与旧库备份，不让旧程序读取新 schema，不自动将新记录混入旧库。不删除旧发布或旧备份。解除 QQ 绑定／旧会话及迁移后的游戏重新授权要求按对应迁移报告执行；任何降级必须记录。
