# 明日方舟与崩坏：星穹铁道抽卡档案

在云端网页登录后，从侧栏进入游戏，手机从底部「档案」进入。首次使用可点「查看演示」，切换卡池、查看明细和试算攒抽，不会写入你的档案。两款游戏的登录方式和能保存的记录范围不同。

| 游戏 | 首次连接 | 在管家里更新 | 保存范围 |
| --- | --- | --- | --- |
| [明日方舟国服](arknights-import.md) | 「连接鹰角账号」→ 森空岛扫码确认，或明确选择沿用本人在本站的终末地通行证 → 选择方舟角色 | 选择角色后立即查询。以后点「刷新寻访记录」，手机与电脑使用同一网站账号即可 | 按 UID 合并[官网](https://ak.hypergryph.com/user/headhunting)近 90 天内可见的逐抽数据。已保存的旧记录继续保留。冲突交给本人确认 |
| [崩坏：星穹铁道](star-rail-import.md) | 选国服或国际服，点「打开官方统计」，在内嵌的米哈游或 HoYoLAB 页面登录并核对角色 | 同一浏览器内点「刷新跃迁统计」。切换网站用户不会退出官方页，共用设备请主动退出官方账号 | [国服](https://www.miyoushe.com/sr/article/77765524)和[国际服](https://www.hoyolab.com/article/46452547)官方统计提供卡池、五星与垫抽等汇总。管家不能从跨域页面读取完整三星至五星流水。逐抽档案与官方视图分开 |

两种方式均由本人点击触发，不需要配置代理、安装证书、扫描游戏缓存或交出游戏密码。方舟授权失效时需要重新登录。星铁的会话由官方和浏览器管理，换浏览器、跨站登录受限或会话到期时可能需要重新验证。跨站登录不可用时可从面板在新标签打开同一官方页。

### 网页用法

- **侧栏和搜索**。登录现有网站账号后，从侧栏、账号页或全站搜索进入游戏。直接打开 `#/game/arknights?tab=gacha` 或 `#/game/star_rail?tab=gacha` 也可以。沿用原来的网址与栏目记忆，手机端的两个游戏共用底栏「档案」菜单。
- **抽卡统计**。在「这一轮」切换卡池。左边看本轮抽数，右边看最近的六星或五星。「分池统计」按月查看间隔、最短和最长。没有可靠上限时，环内保留记录中的数字，不填充保底比例。网站通用的「更新显示」只重读已保存的档案。要查询官网，请用游戏面板里的「刷新寻访记录」或「刷新跃迁统计」。
- **已有记录**。从「逐抽明细」筛选月份、星级、名称或卡池。「攒抽规划」支持试算，建档后可以按 UID 保存。「导入与备份」提供旧记录迁入、补录和 JSON 备份。
- **站点部署**。使用仓库现有的[云端构建、部署与备份步骤](cloud-operations.md)，启用网站账号并配置外置授权密钥。使用同一网站账号的设备可共用已保存的档案和方舟连接，星铁官方页的登录状态仍由浏览器单独管理。

### 方舟刷新过程

1. 服务器向鹰角申请一次性扫码登录，只把二维码图片和本次操作编号发给浏览器。登录尝试绑定网站用户和会话，180 秒过期，离开授权页或主动取消时停止轮询。
2. 列出鹰角实际返回的方舟角色，核对 UID 和渠道。B 服需要通行证已关联角色，官网能返回并核实该角色。独立扫码不要求拥有终末地角色。如果沿用已有授权，管家只保存对所选通行证的引用，每次校验授权人、角色和版本。
3. 重新核对游戏 UID 和渠道，按分类用 `gachaTs` 和 `pos` 翻页。查询用的临时会话仅在本次调用内有效。官网数据可能延迟约 30 分钟，服务临时错误时原档案保留。
4. 浏览器按既有导入规则对比。新记录无冲突时自动入库，重叠不明时停在「导入与备份」。解除授权、删除某个 UID 的档案和退出网站相互独立。
5. 为减少重复查询，后端进程只短暂缓存脱敏后的完整分页结果，最多 20 个用户合计 8 MiB，最长 30 分钟。每次仍重新验证授权和各分类，回查至少两小时，在完整秒边界比对连续记录。未命中、边界有疑问或接近 90 日窗口时继续读到底。若官网修正更早的记录，可在「导入与备份」点「重新核对近 90 天」跳过缓存。进程重启后会重新全查。

### 已有逐抽文件或需要补录

| 手上的资料 | 推荐操作 |
| --- | --- |
| 方舟旧档 | 导入 ArkRecord、arklog、AceDroidX 或支持的历史 JSON。需要另存官网记录时可用[可选导出助手](../frontend/public/arknights-history.user.js) |
| 星铁逐抽记录 | 导入 [UIGF 4](https://uigf.org/zh/standards/uigf.html)、SRGF 1.0 或 gacha-list 文件。支持文件关联的浏览器可以记住你主动选定的文件 |
| 游戏历史截图 | 同一 UID、同一池的截图一起导入。识别后核对星级、时间和同秒顺序 |
| 本人仍有效的星铁官方记录链接 | Windows 本机版可在「临时链接」输入，云端不接收链接。链接本身带有访问权限，请勿分享或写入日志 |

星铁[4.3 更新说明](https://sr.mihoyo.com/news/164426?type=activity)列出普通跃迁近 12 个月、联动跃迁近 24 个月。过期记录只能从已有资料补入。建议定期导出备份。

## Windows 试用

1. 已安装开发依赖的工作区，双击根目录的[启动游戏管家.bat](../启动游戏管家.bat)。首次安装请沿用[项目 README](../README.md)中的 Windows 步骤，在本分支目录下执行。保留自己已有的 `config.toml`。本机的 `arknights_enabled` 和 `star_rail_enabled` 默认都为 `true`，设为 `false` 可隐藏相应游戏。
2. 从侧栏「我的游戏」进入明日方舟或崩坏：星穹铁道。也可在服务启动后直达[方舟](http://127.0.0.1:8010/#/game/arknights?tab=gacha)和[星铁](http://127.0.0.1:8010/#/game/star_rail?tab=gacha)。点「查看演示」可先用 549 抽合成记录试算，退出后不会写入演示数据。
3. 在「抽卡统计」里授权或查看官方统计。Windows 用户还可在星铁「本机连接」使用独立 Edge 会话查看可核实的五星和垫抽。需要完整逐抽档案时，在「导入与备份」里选择文件或补录。支持文件关联的浏览器仅在你点选后保存一个只读文件引用。换浏览器、改文件路径或清理站点数据后可能需要重新关联。选择文件后会把所选 UID 的规范化记录发送给当前管家服务作预览，点确认才持久化。
4. 预览会区分新增、重复、冲突，优先列出最近新增的三条。发现冲突时先核对 UID、时间和来源。同一批中同一流水号若对应不同时间，所有版本都标为冲突。混合批次可以跳过冲突时间的整组记录再预览。这样不会拆开十连，代价是该秒其余未归档的记录也会跳过。取消预览时保留已校对的草稿。
5. 在「逐抽明细」搜索名称、按池别、星级、月份筛选。到「攒抽规划」输入余额、目标和预期收入，导入首批数据后可保存到对应 UID。用「导出备份」保存个人记录和已保存的规划。

已有旧服务的源码安装，可以先停止受管服务、重建前端再启动。不要覆盖已有的账号配置。网页托管更新的安装请先核对正在运行的发行目录。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/stop.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/launch.ps1 -Rebuild
```

### 不安装服务也能看自己的记录

在已安装前端依赖的仓库根目录运行 `node frontend/preview/build.mjs`，打开 `data/deliverables/双游戏抽卡档案预览.html`。此单文件复用 Windows 版统计组件。演示联网时可从官方地址加载插画，离线时用文字和色块代替。试读时隐藏记录里的角色图，文件数据保留在当前浏览器内存。

先切到对应游戏，点「试读 JSON」，选择一份逐抽文件或通用备份。确认、选择或填写 UID，点「查看统计」。可以检索明细、看分布、试算预算。点「清除并返回演示」清除当前游戏的文件。切换游戏会保留另一款游戏的试读状态，关闭或刷新页面会清空两者。

单文件试读只在本页内存中计算，支持每次 1 至 30,000 抽、8 MiB 以内的 JSON。发现重复或冲突会提醒到正式版核对。批次合并、截图识别、关联更新、临时链接及持久化备份需要启动游戏管家。

### 两份可复现的样例

| 样例 | 导入后的检查点 |
| --- | --- |
| [明日方舟十连](../examples/draw-archive/arknights.json) | UID 10000001。10 抽，六星 2 次，最后一次六星后有 4 抽，重复干员各计一抽 |
| [星铁多个 UID](../examples/draw-archive/star_rail.json) | 选 100000002 得 6 抽，其中角色活动 5 抽、光锥活动 1 抽。角色池最近五星后有 1 抽。另一个 UID 100000003 仅有 1 抽 |

样例导入会像普通文件一样落库，试用后可按样例 UID 删除。只想看效果用「查看演示」即可。

### 截图校对

Windows 可用 Win+Shift+S 截图，再在补录框按 Ctrl+V。每批选择同一池子从新到旧的 1 至 30 张截图，单张不超过 8 MiB，合计不超过 64 MiB，保留名称与精确到秒的时间。每页按从下到上还原同秒顺序，跨页按输入页序倒排，原图在浏览器本地识别。

草稿按从旧到新排列。生僻人名、同秒十连、星级和时间都需人工核对。分次粘贴的两张截图若包含同一秒，系统会保留之前的草稿。请重新一次选择全部关联页面，或手动按顺序合并。标为 `?` 的星级需要补齐，每批最多补录 500 抽，同一秒最多 10 抽。下面是两条独立的输入示例。

```text
2026-01-02 19:00:00 6 能天使
2026-01-02 19:00:05 4 桃金娘
```

## 设计依据

原项目以 Python 注册表和能力标记分发游戏数据，本机使用 Vue 看板，云端有独立的导航与样式。本次把同一套导入逻辑接进两个界面，避免让没有社区授权的档案触发登录或定时任务。

五款游戏共用[网站页头和栏目](../frontend/src/web/game/GameHeader.vue)。抽卡页沿用 [PullScreen](../frontend/src/web/tools/PullScreen.vue)、[PullRound](../frontend/src/web/tools/PullRound.vue)、[PoolStats](../frontend/src/web/tools/PoolStats.vue) 与鸣潮的 [ShareBars](../frontend/src/web/game/wuwa/ShareBars.vue)。[档案统计页](../frontend/src/web/game/ArchiveStats.vue)只为这些组件转换卡池、出货、头像和统计字段。文件读写与终末地共用 [gacha-file.js](../frontend/src/gacha-file.js)。网站用户可在尚未连接任何社区账号时建档，因此归档与规划按游戏 UID 保存，不要求创建一个无效的社区授权。

| 现有实现 | 借用的做法 | 本次新增边界 |
| --- | --- | --- |
| [鸣潮离线档案](wuwa-gacha-archive.md) | 逐抽历史、截图 OCR、按池别看出货间隔 | 复用浏览器中文模型、环图和柱图。没有逐抽记录时不把汇总数展开 |
| [异环逐抽账本](nte-gacha.md) | 本人选择 JSON、浏览器记住文件、先预览再确认 | 关联按本机或网站用户及游戏分开，仍需核对文件内 UID。只读文件，不监视目录 |
| [终末地](endfield-data.md) | 分开处理鹰角寻访与森空岛资料，分池统计并标记未知值 | 明日方舟独立建档。仅经本人选择可引用终末地通行证，方舟角色必须另行核实，记录互不混合 |
| [原来的抽卡规划](p3-c4-b-draw-plan.md) | 单独校准余额，按目标看缺口 | 先支持每 UID 一个目标和手填收入。未接多目标、概率模拟、QQ 发送或截止提醒 |

### 统计口径

- 方舟区分标准、中坚，其他池按编号或名称独立统计。按[鹰角寻访规则](https://ak.hypergryph.com/news/2023033352)，连续 50 抽未出六星后概率递增。不能把 50 当作硬保底。无池号且名称相同的复刻，导入前要人工确认期次。
- 星铁区分群星、始发、角色活动、光锥活动、角色联动、光锥联动。只在用户确认上一五星至今无缺页时估算剩余上限，始发不推算循环保底。普通活动角色与光锥的上限分别按 90 和 80 抽处理，参考[官方说明](https://support.hoyoverse.com/hc/en-us/articles/50913710696217-How-does-the-pity-system-work-for-different-banners-and-reruns)。联动池单列，试算以当期同样采用上述上限为前提，需对照活动说明。不把五星自动判为当期 UP。
- 每个池从上一条已知最高星开始计数。首条出货、跨未知星级的区间不参与均值。垫抽 `0` 表示刚出最高星，`—` 表示不能确定。记录缺页可能让已观察到的间隔偏短。
- 方舟按每抽 600 合成玉，加单抽和十连寻访凭证，源石不自动折算。星铁按每抽 160 星琼，活动池只计星轨专票，星轨通票单列。当前可抽与计入预计收入后的抽数分别显示。达到预算不能保证获得指定角色。

### 代码入口与存储

| 层次 | 文件与行为 |
| --- | --- |
| 插件注册 | [registry.py](../src/game_assistant/registry.py) 仅在本机默认注册两个 `ArchiveAdapter`，公开能力只有 `gacha`。定时采集、QQ、公共日历和社区账号列表均跳过它们。本机总览按最近一次更新的 UID 读取摘要 |
| 归档服务 | [draw_archive.py](../src/game_assistant/draw_archive.py) 按网站用户、游戏、UID 分区，保留服务器时区。SQLite 事务在确认时核对内容和档案版本，过期预览必须刷新。读取空档案和首次预览不建表 |
| 接口 | [draw_archive_routes.py](../src/game_assistant/draw_archive_routes.py) 在 `/api/draw-archive/{game}/` 下提供 `profiles`、`profiles/{uid}`、`preview`、`import`、`plan`、`delete`。网站身份取自会话，写入和预览均须 CSRF。所有云端档案请求都要带页面加载时的网站用户 ID `X-Archive-User`，与当前会话不一致就拒绝，防止另一标签页换号后串档。方舟另有 `POST /api/draw-archive/arknights/connection`。星铁的 `link` 与 `portal` 只在 Windows 本机版的回环访问中可用 |
| 解析与统计 | [方舟](../frontend/src/archive-arknights.js)、[星铁](../frontend/src/archive-star-rail.js)、[OCR](../frontend/src/archive-ocr.js)、[统计和预算](../frontend/src/draw-archive.js)、[共用交互](../frontend/src/use-draw-archive.js)。长流水号始终作为字符串处理 |
| 本机与云端页面 | [本机看板](../frontend/src/components/ArchiveDashboard.vue) 使用服务原有的浮动导航避让和浅深色主题。[云端页面](../frontend/src/web/game/ArchivePage.vue) 沿用站点侧栏、手机菜单与标签页。[授权面板](../frontend/src/web/game/ArchiveConnection.vue)和[角色头像](../frontend/src/web/game/ArchivePortrait.vue)使用网站自己的组件 |

授权与查档逻辑在 [archive_passport.py](../src/game_assistant/archive_passport.py)、[archive_parent.py](../src/game_assistant/archive_parent.py) 和 [arknights_sync.py](../src/game_assistant/arknights_sync.py)。通行证登录流程复用项目已有的鹰角登录提供方，分页字段参考[社区接口记录](https://github.com/AceDroidX/arknights-gacha-export/blob/main/API.md)。相关站点可能调整接口，未承诺永久兼容。

封面和图标沿用[站内图片缓存](../src/game_assistant/web_art.py)，首次请求时读取，原有图片预热清单保持不变。站内读取失败后，浏览器尝试官方地址，图标还可回退至本地字标。干员、角色和光锥通过随档案页面加载的固定索引匹配，用官方 CDN 地址按需显示。图像请求不附加档案字段或网站来源，但外站可见请求的图片路径和访问者 IP。导入内容不能指定图源。未匹配或加载失败时回退到文字。图像权益和目录出处见[第三方说明](../THIRD_PARTY_NOTICES.md)。

每个用户每款游戏上限 20 个 UID，单个 UID 最多 30,000 抽，JSON 文件与请求上限 8 MiB。方舟优先比对时间、毫秒和十连位置，星铁以原流水号去重。补录与正式流水在同一秒重叠时提示冲突。导入已有 UID 时保留原规划，首次从通用备份建档才带入备份规划。星铁缺少卡池或物品编号时只能使用通用备份，避免输出不实的 UIGF。

### 手机、云端与备份

本机默认保存在 `data/assistant.db`。云端在启用网站账号的安装上使用 `cloud_data_root/snapshots.db`。两个部署分别保存，**没有后台双向同步**。电脑和手机若要看同一档案，使用同一个 HTTPS 站点和网站账号，或从本机导出通用备份后在网站导入。无需开放 Windows 的 8010 端口。

网站上独立扫码的方舟通行证或已确认的授权引用，按网站用户、用途和版本分别加密保存在 `cloud_data_root/draw-credentials.db`。使用网站已配置的外置授权密钥，首次绑定才建库。恢复站点时须保留原密钥和身份库。个人 JSON、离线迁移均不携带授权。星铁的网页会话只属于官方站点。Windows 单机独立扫码使用系统账号保护的单独凭据文件。

文件关联只属于当前浏览器，手机可直接选择 JSON 或截图。导出的备份包含 UID、明细和规划，请妥善保管。云端管理员需要保护数据库和整库备份。删除档案只删除当前服务上的所选 UID，已有备份与原始文件仍会保留。批量迁移请看[离线迁云](draw-archive-migration.md)。

## 验证与扩展

先用合成数据做回归。真人验收时，可选一次十连和一次单抽，对比官网、刷新和重新登录后的 UID、渠道、星级、同秒顺序、时区与重复数。方舟 B 服可见性、星铁两地登录后的会话持续时间和实际角色排版需要各自的本人账号确认。不要向开发者提供二维码、票据、带授权的链接或真实档案。

后续可沿用原有待办和日历接入理智、基建换班、公招、开拓力与周常。需要明确数据来源、授权范围和重置时间。若扩展大小保底与限定池井数，应先核实对应卡池的 UP 列表、继承规则和记录完整性。

以下命令在仓库根目录运行，需安装开发依赖、前端锁文件依赖、`qq-render` 可选依赖和 Playwright Chromium。浏览器脚本也支持 `--browser` 指向已安装的 Edge 或 Chromium。两套构建共用 `frontend/dist`，最后一步保留云端版。

```powershell
.venv/Scripts/python.exe -m pytest -q tests/test_archive_passport.py tests/test_archive_parent.py tests/test_arknights_sync.py tests/test_arknights_cache.py tests/test_archive_cloud_backup.py
.venv/Scripts/python.exe -m pytest -q tests/test_draw_archive.py tests/test_draw_archive_consistency.py tests/test_draw_archive_migration.py tests/test_star_rail_link.py tests/test_star_rail_portal.py tests/test_archive_portal_routes.py tests/test_star_rail_summary.py
npm --prefix frontend test
node frontend/preview/build.mjs
.venv/Scripts/python.exe scripts/verify_draw_archive.py --preview-only "data/deliverables/双游戏抽卡档案预览.html"
npm --prefix frontend run build
.venv/Scripts/python.exe scripts/verify_draw_archive.py --ocr --linked
.venv/Scripts/python.exe scripts/verify_draw_archive_connection.py
.venv/Scripts/python.exe scripts/cloud/build_frontend.py --frontend frontend
.venv/Scripts/python.exe scripts/verify_draw_archive_cloud.py
.venv/Scripts/python.exe scripts/verify_draw_archive_web_connections.py
```

默认浏览器验收使用临时数据库、合成用户、模拟游戏服务和独立浏览器上下文。需要验证公网素材时，可给 `verify_draw_archive_cloud.py` 加 `--official-images`，给 `verify_draw_archive_web_connections.py` 加 `--live`。后者仅打开匿名官方登录表单，不输入凭据。网站登录、跨端授权、账号隔离、失效、解绑、冲突和重复刷新均在临时站点演练，输出在 `data/` 下。部署和恢复时另见[云端运维](cloud-operations.md)。
