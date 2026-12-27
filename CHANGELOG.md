# Changelog

## Unreleased

以下改动尚未另打版本标签。

- 角色详情和 QQ 新增[培养进度与配装建议](docs/role-scoring-release.md)，覆盖鸣潮、异环和终末地的 162 套玩法。网页保存的玩法可在 QQ 沿用。鸣潮声骸、异环卡带与驱动标注有效词条和评级，原有评分与个人权重保留。已于 12 月 27 日部署到云端。[#98](https://github.com/miyako-md/game-manage/pull/98)
- QQ 的 `登录 鸣潮` 和 `登录 异环` 改用新版提示图，登录链接单独发送，出图失败可回退到文字。[#94](https://github.com/miyako-md/game-manage/pull/94)
- 网页和 QQ 支持本人手动签到、按游戏和社区设置自动签到、排除账号和角色、查询最近 30 天记录。自动签到默认关闭。库街区社区保留手动领取。[#95](https://github.com/miyako-md/game-manage/pull/95)
- 账号库升至 v5。签到私聊日报及异常通知需配套游戏管家插件 v0.4.0。参见[操作与回退说明](docs/cloud-operations.md#签到发布与回退)。

## 0.2.0 — 2026-12-26

网页重做、QQ 出图重做、在 QQ 里登录。范围、验证情况和没确认的部分见[版本说明](docs/release-0.2.0.md)。从 0.1.0 到现在的改动都在这个版本里，较早的列在后面。

### 云端网页重做

- 首页 `/` 换成重新设计的网页，包含今日、活动日历、账号和三款游戏的全部栏目。`/next.html` 和 `/classic.html` 打开同一个网页。网址见[云端运维](docs/cloud-operations.md#网页的网址)。
- 左侧窄栏带三款游戏的体力圆环，今日页首屏给出现在最该做的事，活动日历有海报和时间轴，角色用官方立绘和海报展示，三款游戏各有自己的底色和形状。鸣潮页头使用最新角色。见[实施方案](docs/superpowers/plans/2026-12-23-cloud-web-redesign.md)和[换外观计划](docs/superpowers/plans/2026-12-23-cloud-web-look.md)。
- 页面内容随窗口变宽，最宽 2400 像素，大屏上卡片会多排一到两列。
- 鸣潮探索页重做：每个地区有图，列出没完成的区域和接近完成的区域。逆境深塔的往期记录并入挑战页，按赛季切换。
- 鸣潮和终末地的角色也能收藏。
- 活动显示自己的专属图，不再统一用版本公告的封面。活动数据新增 `own_images`，由单独公告或人工核对的 `event_art.json` 提供；`image_urls` 不变，QQ 出图不受影响。新版本没补清单时退回公告图，再退回场景图。
- 只公布日期的活动不再倒计时到小时。终末地的每日活跃过了 4:00 不再显示“做完了”。
- 修复一条公告合并公布多个卡池时活动重复、类别写错的问题。QQ 日历同样生效。
- 撤销授权、解除绑定、撤销会话、删除待办和修改公共截止时间之前会先询问。离开有未保存内容的抽卡规划时也会询问。
- 新增 `GET /api/art/{编号}.webp`：登录后可用，只提供清单 `web_art.json` 里的官方图片（现有 353 张），由服务器下载、裁剪并缓存在 `web-art/`。图片不进仓库。新角色的地址用 `scripts/update_web_art.py` 更新。
- 下载官方图片时允许重复的诊断响应头（异环官网的缓存会重复发送 `X-Cache-Lookup`），内容类型和长度等四项重复时仍然拒绝。QQ 出图使用同一处下载代码。
- QQ 图片的素材清单同步补上新的终末地干员和武器。
- 修复打开网页时偶尔有文件返回 500、页面空白的问题。服务最多 128 个线程，QQ 出图的浏览器常驻约 105 个，网页一次取几十个文件时会超限。现在网站最多同时用 6 个工作线程，多出的请求排队。

### 旧版网页清理

- 删除旧版云端网页和只被它使用的组件。`/classic.html` 保留给旧书签，打开的是新网页。菜单去掉“回到原界面”。Windows 本机版不变。
- 云端发布包不再包含 Windows 本机版的页面文件。
- 删除本机版组件里已经没有用处的图片模式（`imageMode`）。QQ 图片和本机版页面不变。
- QQ 抽卡规划图不再写预计收入的数量、日期和笔数，只写“算上了截止前会到账的资源”。概率和够抽次数的算法不变。
- 补上新网页的登录、账号关联、B 站授权和采集、攻略更新、日历和会话测试，新增 Windows 本机版整页测试。

### QQ 出图重做

- 日历、帮助、“我的”、单款总览、公告、账号和各种提示换成新版式，指令换成新写法。见[设计决定](docs/qq-image-redesign.md)和[实施计划](docs/superpowers/plans/2026-12-24-qq-image-redesign.md)。
- `日历` 只列 21 天内截止和 21 天内开始的活动，没列出的在图末写数量。`鸣潮 日历` 这类单款日历列出全部。数据过期、读取失败或还没有数据时，写明是哪款游戏。
- 新写法：`账号`、`网站`、`鸣潮 今汐`、`鸣潮 今汐 攻略`、`鸣潮 试抽 60`、`异环 成就`、`异环 配队`。旧写法继续能用，不写进帮助。`活动`、`近期活动` 现在回日历，`鸣潮 进度` 回鸣潮总览。游戏名后面只认公开目录里的角色名、别名和本人已有的角色，其他文字不回复。见[指令说明](docs/cloud-qq-interaction.md#常用指令)。
- “我的”不再列角色，改为体力和待办、本期进度、近期活动、抽卡。群成员能看到已垫抽数，填过抽卡规划的还能看到够抽几次。数据过期、授权过期、没有授权和缺记录都写明，不显示成 0。文字版同步。
- `鸣潮`、`异环`、`终末地` 换成单款总览：体力和待办、本期进度、最先截止的 6 个活动、各卡池的垫抽，不再列角色。终末地多了影拓丰碑和危机合约的历史最高值。
- `公告`、`鸣潮 公告` 恢复，不需要绑定。三款一起看每款 4 条，单款 12 条，写标题、类别和日期，不放网址。宣传片、音乐、直播和同人投稿不列出，版本、维护、卡池、修复和补偿类一律保留。
- `账号` 每个授权一行，写能查什么、是否过期、数据停在什么时候。没绑定、授权过期、没有这个角色、刷新等提示都改成“结论、原因、能做的事”一种版式。授权过期时发 `刷新` 会直接说明过期，不再写“查询暂不可用”。
- 鸣潮战歌重奏和异环周本的次数，如果是本周一 04:00 以前读到的，写“待更新”。手动填写的垫抽数，如果之后又有新的抽卡记录，就不再使用。
- 帮助只有一张图，`鸣潮 帮助` 也回这张。
- 角色详情、角色列表和攻略换成新版式。旧写法结果相同。
  - 角色详情用官方大图。没读到的属性、武器、技能和装备写明没有，不当成 0。异环为 0 的属性只写有几项。属性、武器和声骸的读取时间比角色列表旧时会写明。评分算法不变。
  - 角色列表前 6 名用大图，其余用头像，按等级从高到低排。顶部写总数、最高稀有度和满级的人数，未知的另写。
  - 攻略把同一主题的多个来源合在一块，文字版同步。图末写作者、标题、版本和核对日期。未核对、可能过时、版本未确认都会写明，不放网址。
- 抽卡、抽卡规划和试抽换成新版式。`保底` 并入 `抽卡`，`概率`、`决策` 并入 `抽卡规划`，旧写法和后面的卡池、抽数继续有效。
  - 抽卡写已垫抽数、共抽、最高稀有度个数、平均出一个、其他卡池和最近 15 条出货记录。记录再多也能出图，不再改发文字。
  - 抽卡规划最多列 5 个目标，以前群里只显示第一个。加了“抽多少次”柱图。没有规划时带抽数也能出图。
  - 试抽每一抽画一格，最多 500 抽。
- 剩下的 12 张图换成新版式：鸣潮 `探索`、`挑战`、`资源`，异环 `探索`、`成就`、`房产`、`车辆`、`配队`，终末地 `探索`、`挑战`、`帝江号`、`奖章`。文字版和图写同样的内容。
  - 每张图最上面写一个结论，例如探索完多少个区域、谁的心情偏低。未知、读取失败和旧数据都写明，不显示成 0。
  - 记录很多时也能出图，没列出的写数量。奖章列最近 16 枚，终末地挑战列最近一个赛季、3 期丰碑和 3 轮危机合约。
  - 异环房产写还缺哪些家具，住户显示名字。帝江号不再写心情和信赖的原始值。
- 修复鸣潮角色图上每件声骸都写“未评分”的问题：9 位的声骸编号被当成隐私号码隐去，评分对不上。有效词条的白字同样恢复，总分不变。
- 修复数值较长时（例如 `212.60%`）整张图不发、改发文字的问题。所有新版式的数字都不再折行，放不下就缩小，最小 26 像素。出图被排版检查拒绝时，日志写明是哪一类。
- `试抽` 不绑定、不授权也能用，从 0 抽开始算。没有写次数也没有抽卡规划时抽 60 次。绑定后仍从自己填的已垫抽数开始。
- 鸣潮的概率改用玩家统计的逐抽曲线：第 66 抽起逐步提高，第 80 抽必出。原来只算基础概率和 80 抽保底，约一半五星正好落在第 80 抽。QQ 和网页的抽卡规划、试抽都受影响，算出的概率比以前高。见[规则说明](docs/p4-b-rules.md)。
- 修复鸣潮卡池最近一次抽取排在 500 抽以前时，QQ 总览把已垫抽数写成未知的问题。
- 可以发 `鸣潮 漂泊者·湮灭`、`鸣潮 漂泊者·湮灭 攻略`。
- 官方大图多缓存 93 张：鸣潮其余 59 名角色的完整立绘、终末地 34 名干员的全身图。网页用的图先下载。
- 同时解码的图片限制为 2 张。出图页面每画 30 张换新，释放浏览器占用。
- 日历的活动图和网页一样先用专属图，再用公告图，最后用同游戏的场景图。活动图按最长 640 像素缓存，并允许 `i0.hdslb.com` 的原图，只用于活动图。出图时只读本地缓存，不下载。
- 新版式用 JPEG 4:2:0 压缩，小于 400 KB 的仍用无损 PNG。旧版式的压缩方式不变。
- 修复旧版式的图片压缩成 JPEG 后被判为出错、改发文字的问题。
- 修复浏览器还在启动时回复超时，会让之后的图片全部改发文字的问题。启动中的浏览器留给下一张图用。
- 浏览器需要冷启动时，一边打开页面一边取日历的活动图，不再先等 5 秒。截图改用软件绘制，减少首张图的等待和内存。
- 新增 `scripts/qq_samples.py`：用虚构数据走真实出图流程，输出样图、尺寸、体积、耗时和缺图。
- 删除旧的 QQ 出图代码：旧页面 `render.html`、`render-a.html`，`frontend/src/qq-image/`，只被它们用的组件、字段和压缩方式。新版式的图片和文字不变。`/internal/qq/query` 的 `events`、`recent_events` 仍可用，文字不变，图片改用日历，和群里发“活动”“近期活动”一致。发布包只检查 `render-b.html`，已安装的更新助手不用更换。

### 在 QQ 里登录

- 群里发 `登录 终末地`，机器人回二维码。用森空岛扫码并确认，再发 `完成`，就登录好了。还没有账号的自动建一个网站账号，并绑定这个 QQ。已经绑定的用原来的账号，鹰角通行证和森空岛一起更新。已有群友用真实账号登录成功。
  - 登录成功以前不建账号。同一条消息重复、同时发几次 `完成`，都只建一个账号。只有发起人的 `完成` 有效。
  - 自动建的账号没有可用的密码，用 `登录网站` 进网站。数量上限是新设置 `qq_register_limit`，默认 30，填 0 关闭。网站注册仍然要邀请码。
  - 二维码内容、扫码编号和通行证不进日志和回复文字。通行证和原来一样加密保存。
- `登录`、`注册` 列出每款游戏怎么登录。没有账号的，登录后自动建。
- `登录 鸣潮`、`登录 异环` 回一个 10 分钟内有效的链接，在网页里填手机号和验证码。不用登录网站，也不用先有账号。私聊里要先绑定过。异环已有群友用真实账号登录成功，鸣潮还没有确认。
  - 第一个开始登录的浏览器占用链接，换浏览器无效。再要一个链接，旧的作废。
  - 登录成功以前不建账号。同一手机号 60 秒最多一条短信，同一个 QQ 10 分钟最多 5 条，跨所有链接计算。
  - 手机号、验证码、链接和短码不进数据库、日志、报错和其他回复。服务重启后，没用完的链接和短码作废。
- `登录网站 短码`：在网页上拿到 6 位短码，发给机器人，那个浏览器就登录了，不用密码。管理员仍然要用密码。`退出网站` 结束自己账号的全部网站登录。
- 在网站登录游戏被限次时（429），返回 `Retry-After`。
- 消息里有手机号时，提醒撤回，不处理，也不记录。
- 没绑定、没授权和授权过期的提示，先写 `登录 [游戏]`。只写在当前聊天里真能用的，用不了的仍然写在网站登录。
- `绑定 绑定码` 的结果改成图片，写明原因和下一步。以前是一句文字。

### 2026-12-23 · 从电脑发布云端版本

- 新增 `scripts/cloud/publish_release.py`：在电脑上打包，经 SSH 上传安装，服务器不再构建网页。见[云端运维](docs/cloud-operations.md#从电脑发布)。
- 更新助手退回版本前先清除服务的启动次数限制，避免新版本反复崩溃后原版本也无法启动。已安装的助手需重装才生效。

### 2026-12-23 · 多标签页的待办和活动标记

- 同时打开两个标签页时，待办、首页模块设置、活动的关注和完成标记不再互相覆盖，另一个标签页的修改会立即显示。

### 2026-12-22 · QQ 新卡池提醒

- 开始时间明确、结束写“版本更新维护前”的活动和卡池现在也会提醒。“版本更新后”开放的卡池按官方公告的计划维护结束时间提醒，标明“预计”，公告没写维护时间就不提醒。推算的截止时间同样标明“预计”。同一卡池在同一版本只提醒一次，单独列出又在合并公告里的不重复，合并公告里的多个卡池分行列出。网站日历的时间显示不变。
- 日历和提醒补上鸣潮的武器联动唤取，包括官方动态漏写标题行的公告。

### 2026-12-22 · QQ 重要公告筛选

- 群里的重要公告不再推送纯武器卡池帖。同一轮采集中，有分阶段卡池汇总时省略其中的单个角色活动唤取，多条前瞻回顾只留最新一条。“限定”收窄为限定棋盘和限定S级角色，并补上“更新预告”。联动角色、寻访和返场照常通知。

### 2026-12-21 · QQ 群通知链接

- 重要公告通知里的原文链接不再被长数字脱敏改坏（鸣潮 kurobbs、B 站动态的帖子 ID 曾变成 `***`）。只在允许展示网址时附上官方域名的 https 链接。`GET /internal/qq/notices/pending` 每项新增 `created_at`，供群机器人插件合并临近的同类通知。

### 2026-12-20 · 三款游戏的网页和 QQ

- P3-C3 至 C6 支持分池统计、手动校准资源、多目标预算、首页倒计时与独立的 QQ 私聊截止提醒。见[设置与去重](docs/p3-c4-b-draw-plan.md)。
- P4-A 共用 128 条角色攻略，按来源、版本与页码审核一图流。鸣潮 21 个形态补齐 94 个技能图标位，双固有技能并列显示。见[核对记录](docs/guide-ocr-batch.md)。
- P4-B 支持保底校准、概率估算、模拟与多目标决策。见[适用条件](docs/p4-b-rules.md)。

### Earlier changes

- QQ group bot over OneBot (NapCat + AstrBot plugin, reached through an SSH tunnel to the loopback API): `POST /internal/qq/message` takes the raw message text, parses commands, redeems bindings and applies group policy in the cloud, and answers with the fixed Chinese texts (now in `qq/replies.py`) plus `matched`, false when the text was not one of our commands so a `/` wake message meant for another plugin gets no help reply. With `GA_QQ_APP_ID=onebot:<bot QQ>` the scheduler queues group notices every 5 minutes from collected public snapshots only (activity ends within 72 h / 24 h, newly started activities and pools with the game's activity card, new announcements whose title has an update, maintenance or pool keyword); the first snapshot of a game is a baseline and is not announced. The queue lives in `reminders.db` (`bot_notices`, `bot_notice_seen`) and is pulled through service-only `GET /internal/qq/notices/pending` and idempotent `POST /internal/qq/notices/{id}/ack`; unsent notices expire. No configuration key is added. `/internal/qq/query` and the official client are unchanged.
- League of Legends removed: the local-client (LCU) account and match history, match detail, 海克斯, LoL news and pro esports, with their routes, scheduler intervals, `match` / `stats` / `esports` capabilities, dashboard, overview card, search tabs, icons and docs. An old `config.toml` that still sets `lol_enabled` loads and ignores it; LoL tables and snapshots already in a local database are left untouched and no longer read.
- Web updates: the check reads only the branch head (one changed file, about 5 KB) and offers any different commit; the helper still refuses a target that does not descend from the running commit before stopping the service. The GitHub comparison it replaces carried every changed file with its patch, passed the 1 MiB response limit once main was far enough ahead (1.09-1.21 MB from c136add), and left every check failing with 版本来源响应异常.
- Endfield weapon requisition: count official `draw` records without requiring the operator-only `isFree` field; keep `gift*` rewards in the ledger without counting them as pulls or pity resets. Refresh legacy weapon payloads across known pages, preserve expired/unclassified history separately, validate pool identity and pagination, and keep the weapon ledger filter through pagination in local and cloud mode. Website and QQ images retain reward and unverified-history notices.
- Endfield headhunting sync: one pool's failure (including the weapon pool listing) no longer aborts the whole run, which left weapon requisition — synced last — without data. Each failure is kept on its pool and named with the server's hint on the analysis page and overview card; other pools keep syncing and failed ones retry next time. Expired logins still stop the run, and a run where every attempted pool failed still reports an error. Empty pages end a pool and a missing `hasMore` means no more pages, as in the reference clients.
- Endfield headhunting analysis, laid out like a community analysis page and split by pool: operator headhunting and weapon requisition are never added together (separate headline blocks, overview card lines, and an operator-only home pull card). One tile per operator pool type plus one for all weapon banners; each type's detail shows pity, totals, exact-interval average, fastest/slowest 6★ and a rarity bar, then 按期统计 — every banner (official poolId) with its own pulls, 6★/5★ counts and 6★ bars. The ledger now records each 6★'s banner and a per-banner breakdown (`banners`), which the QQ projection passes through; operator pity still runs through the type, weapon banners keep their own. Bars share one ruler per kind and no pity rule or win/loss judgement is assumed. Every ledger row shows its operator or weapon artwork. QQ 寻访战报 prints each type and banner with 6★ as three-column cards. Layout notes: `docs/endfield-data.md`.
- Endfield Bilibili-channel binding: choose the channel before Hypergryph SMS login, verify the complete bound identity before account/headhunting reads, retain channel-scoped cloud identities and enforce the same role in derived Skland grants. Unknown channel metadata is not promoted to official. Bilibili SESSDATA remains a separate public-source credential; upstream access restrictions, storage errors and uncertain request outcomes now have accurate status and recovery controls. Real Bilibili game-account acceptance remains pending; see `docs/endfield-bilibili-server.md`.

- Web updates: add an upper-right version dialog for local Windows and cloud administrators, with fixed official-main checks, pinned update confirmation and restart recovery. An independent helper prepares an isolated release before stopping services, backs up state and verifies matching backend/frontend commits; ahead/diverged or modified installs cannot be downgraded. Linux requires the documented operator setup. A lost browser response never resubmits an update.
- Calendar header: keep date badges inside their daily columns and put month labels on a separate line, preventing overlap in long cross-month ranges while preserving activity positions and the compact image-rendering layout.
- UI review: preserve unknown and partially observed task/challenge states, distinguish cached equipment from live equipment, restore QQ group-query visibility, and avoid describing every source retry delay as rate limiting. Cloud overview refresh remains busy until all account and public reads settle, including partial failures.
- Click feedback: overview refresh completes a visible 1.1-second turn even when data returns immediately, without delaying the data or keeping the button disabled. Common navigation, calendar, search and theme icons have small click animations; disabled controls, image rendering and reduced-motion preferences stay quiet.
- QQ official-protocol review: supply format-matched filenames for binary image uploads, subscribe only to group/C2C events, recognize current error codes without logging private responses, and pace uploads/replies while rechecking their deadline. Binding now explains data use and group visibility. The dated review separates verified code behavior from platform approval, game-art rights and data-deletion conditions that still need operator evidence.
- QQ chat images now use a dedicated 720px reading layout with larger text, illustrated calendar cards, character/weapon artwork and compact gacha rows. Each image is at most 1440px high; complete records and long descriptions continue through page commands that preserve the original game and character. Public covers use strict cached source matching and a separate bounded image cache; webpage layouts and single-image delivery remain intact.
- Drag refinement: cards make room independently instead of narrowing the entire page. Their response is bounded; both large and small cards allow the menu to overlap when there is no space. Phone drawers resist over-pulling and visibly rebound into their stops. Calendar timelines support mouse dragging in both directions while keeping touch scrolling and ordinary activity clicks.
- Web menus: replace all native select popups with the shared web-rendered menu, retaining option value types, disabled states, keyboard navigation, account/role boundaries and form actions. Standalone tabs, account headings and status/filter rows also participate in menu avoidance.
- Navigation and motion: a compact desktop menu can be dragged or moved with arrow keys to any corner, with content making room throughout the drag. On phones, the floating tab bar expands into an upward drawer by tap or swipe, with focus handling and scroll locking. Ordinary cards give bounded elastic press feedback while native touch scrolling remains available. Progress and donut arcs use inset round caps, including the daily mini rings; zero and complete states keep their original meaning. Cards and floating surfaces use softer layered shadows and coordinated radii.
- Web artwork: use official game icons with text fallbacks, source-matched event/version illustrations on the overview and game pages, and cover images in news lists. The calendar uses illustrated activity banners, category groups and highlighted recorded boundary dates; missing images retain readable labels and the QQ renderer keeps its compact layout.
- Mobile calendars: activity labels stay visible while the timeline scrolls sideways, undated activities keep their own visible section and source-matched thumbnails, and selecting another game or date range starts at the beginning. Date controls and the detail close button have larger touch targets.
- Assessment: a score or A/B comparison no longer stays next to input it was not computed from; editing during a pending request, editing the advanced JSON, switching character, ending the session or picking another A or B clears it, and a late answer is dropped. Observation IDs share one 256-character bound from save to compare, so /compare answers 422 instead of 500 and older over-long rows stay listable.
- Wuwa gacha archive: every exported page imports again (identical anonymous records stay on one page, summaries compare their diagnostics as a set, backup pages are saved compactly under the 2 MiB import limit); an own archive giving one pool two different rules is refused; expired import previews leave memory on the next store access.
- Endfield: an unreadable success answer from the tools API is an error that keeps the loaded profile, blueprint list and form, instead of an empty success.
- Cloud web: a logout that did not reach the server keeps a 退出登录 retry instead of a login form claiming the sign-out.
- QQ bot: the asset source registry drops its least recently used URLs instead of refusing every new one after 2048; image projections keep a public result's own stale flag and type.
- Removed unreachable code (about 1,570 production lines): the Pillow QQ card renderer and its fallbacks (every image is rendered by the shared Vue components in Chromium), the old QQ help text and render_result formatter, unreachable query branches and the unread paged flag, six components nothing mounts (CloudAccountDetails, CloudDataTree, CloudReadOnlyDetails, CloudSklandProfile, EndfieldOperatorLoadout, SourceStatusPanel) with the exports only they used, unused private-data backup, restore and clear helpers, and MATH_VERSION.
- Interface: rebuilt on the game-manage-ui-v1 mockup: a warm paper canvas under white hairline cards, one blue accent, one pale tone per game (with an ink, a line colour and a chart slot checked for contrast and colour-blind separation), radii from 28px down to 6px tags, faint shadows, and Geist for Latin text and digits (bundled under the OFL; Chinese keeps the system font and bot images keep theirs). The shell takes the mockup's sidebar and a top row with a ⌘K jump-to search over pages, games, their tabs, running events and known roles (navigation only; game pages accept `?tab=`); phones get a bottom tab bar. The overview leads with the featured game's tone hero (its main number, top role pictures that drift on scroll, a switcher), read-only daily and weekly progress with a ring, a rail of game cards with links to their tabs, a 7/30-day deadline chart with the next deadline, a pull summary from the Endfield ledger or the NTE community card, and event cards in their games' tones. The calendar gains a side column with what ends next or the selected event's detail; detail dialogs become right-side sheets; every game page follows the same card anatomy and role cards. Bot images keep their layout (heights move by at most about 25px); the byte-limit fixture draws 240 calendar rows because flat bars compress better. The first overview screen downloads 219 KiB of scripts and 101 KiB of styles locally, 176 and 72 KiB in the cloud, plus one 29 KiB font file (decoded; 183/67 and 143/43 before the rebuild). Rules, references and where the mockup was changed (contrast, cards backed by real data): `docs/frontend-motion.md`.
- Copy: sentences that restate the screen, reassure or disclaim are removed from page headers, sidebars, empty states, cards and QQ replies (about 150 lines), keeping data status, sources, estimation basis, time zone, irreversible consequences and credential notes. One name per thing (今日总览, 账号与授权, 退出登录, 加载中…, 北京时间 once per page); hints no longer point at a 账号设置 page that does not exist; local refresh errors name the data instead of raw keys like stamina; a leaked developer note in the Wuwa import and the NTE client's exception class names (ConnectTimeout) no longer reach the screen. Caveats that tests require stay.
- QQ bot: when an image cannot be delivered, members get the full text card instead of the bare image title; refusals by a group's game list or rate limit say so instead of '查询服务暂不可用'; resending a used binding code no longer locks its owner out of binding; a repeat query within the same minute reuses the rendered image; renders no longer re-hash the frontend build and the CJK font each time (cache key 11.3 ms -> 0.12 ms) and serve stored icon bytes; one user's authorization change no longer discards another user's image; reply text is no longer written to the bot state file; a domain right after Chinese text is masked.
- Cloud: the Endfield official tools route answers again (500 since main's tools change was merged); the account list no longer fails with 404 when a later login drops one role; content-hashed build files are cacheable and skip the session lookup, while index.html and API responses stay no-store.
- Calendars: a December notice for a January update no longer ends the current version early (maintenance dates without a year take the nearest year); a future Wuwa maintenance notice without activities no longer breaks the events fetch; NTE notices without createTime, null lists in role data, text with a bare '&' and undated pools listed by both Bilibili and Tajiduo are handled.
- Assessment and reminders: one malformed NTE value makes only that item unscorable (compare answered 500); empty echo slots no longer break 读取已采集装备 or the QQ score image, which also finds a character behind 100 newer detail rows of others; an NTE model whose weights do not fit its catalog is refused when saved; a set with a duplicated item id shows no double-counted partial total; stamina pushed over its cap triggers '体力已满' again.
- Wuwa gacha archive reads are linear in a pool's records (10,000 records 0.88 s -> 0.21 s).
- Cloud web: an expired game authorization no longer signs the user out of the site; switching authorization no longer drops the accounts page's first reads; server codes and engine errors (csrf_required, 'Failed to fetch', timeouts, JSON errors) are shown as Chinese text; account panels start over after a user switch in another tab; a reload of 网站会话 lists the sessions; the Wuwa record import can preview, set rules and export in the cloud; a past connection error banner clears; connected cloud accounts no longer read 状态未知; session and QQ code times are Beijing time; QQ activity and calendar images show the game mark instead of icon alt text.
- Removed unreachable code left by the cloud branch rewrite (find_version_post, EndfieldRecordContent.vue, resolveCharacter, the cloud() factory, 7 dead CSS selector groups, 26 unused imports); the four copies of the private-path link check share one helper.
- Endfield ship, honor and loadouts: static mood/trust percentages and trust stages with a cited conversion model, preserved raw observations and no time extrapolation; medal categories with web search/filter/sort and grouped QQ coverage; optional tactical items in web and QQ loadouts. Legacy snapshots remain readable. Plan and visual acceptance: `docs/superpowers/plans/2026-10-15-endfield-ship-honor-loadout.md`.
- Endfield report continuity: shared challenge pages for the dashboard and cloud account details, independent category timestamps, stale-data retention on retry failure, and cleared views on identity/category changes. Added a separately scoped passport headhunting summary, explicit history coverage and unknown-rarity counts. QQ uses the existing shared Vue renderer for every returned pool, category and report row; an image that exceeds the unchanged safety limits falls back as a whole rather than silently dropping content. Parser compatibility accepts observed scalar officer IDs and the legacy regional currency alias. Historical branch validation: `docs/superpowers/plans/2026-10-15-endfield-report-continuity.md`; integrated release plan: `docs/superpowers/plans/2026-10-15-pr-integration.md`.
- Endfield dashboard refinement: compact account controls and grouped navigation; industrial panels, independent loadout freshness and return-to-roster filters; full honor medal reports and QQ commands. Added reviewed official portraits for 35 operators with bounded image caching and avatar fallbacks, plus eight QQ report cards. QQ challenge queries now reuse scoped default-query caches with separate category timestamps, without loading credentials or fetching upstream data. Headhunting scans distinguish unvisited pools, completed empty pools and unknown legacy state, including migration compatibility. Synthetic browser and image validation: `docs/superpowers/plans/2026-10-15-endfield-dashboard-refinement.md`.
- Endfield Phase 1: shared web/QQ reports for daily overview, operator loadouts, roster training, regional development, Dijiang ship and headhunting history. Added filters, known-progress todos, collection deficits, source timestamps and explicit unknown/partial-history states; verified official-site catalog covers 35 operator avatars. Integrated current local login/UI changes with the scoped cloud/QQ branch. Validation uses synthetic account data, not live QQ delivery. Plan: `docs/superpowers/plans/2026-10-15-endfield-web-qq-phase-one.md`.
- Faster start: the local and cloud interfaces load separately, and game pages with their icon/guide catalogs, the cloud's account, calendar and session pages and the League of Legends dashboard load on first visit (initial script 875 KiB -> 219 KiB local / 176 KiB cloud, styles 247 KiB -> 101 / 72 KiB, decoded, after the interface rebuild below); a tab left open across an update shows a refresh prompt instead of a blank page. Opening LoL analysis on a large archive no longer stalls other requests (median wait 103 ms -> 0.4 ms).
- Calendar and sources: Bilibili notices without a year get the right year around New Year; an impossible time in an Endfield notice no longer breaks official news, the calendar or `/api/status`; rejected anonymous NTE feeds are a source error, not "登录已失效"; an upstream SMS rate limit keeps its cooldown (429).
- Dashboard fixes: the chosen Wuwa resource period survives the minute refresh; Escape on an ⓘ tip no longer closes the dialog behind it; Bilibili login keeps its session while the account is typed; NTE guides "只看已拥有" works; the NTE rule form only offers savable rules; an open LoL match stays open on refresh; source and sync panels follow the selected game and count unconfigured items; the local service being down reads in Chinese.
- Safety: one byte-counting body limit now covers every login route, chunked requests included; deeply nested JSON and mistyped gacha fields return 4xx instead of 500.
- Removed unreachable code: GameCard's generic capability map and StatsCard, unused helpers, exports, props and about 30 dead CSS selectors.
- Endfield: one-click Skland connection from the Hypergryph SMS login. The passport token is exchanged for a Skland session without a device id, the passport's own role is selected automatically, an expired session is exchanged again once, and the session is dropped when the passport logs out or switches account. Pasting a Skland cred remains as the manual fallback. Verified with a live official-server account on 2026-10-14 together with SMS login and headhunting sync; attendance sign-in is not yet verified. Design: `docs/superpowers/specs/2026-10-14-endfield-skland-passport-connect-design.md`.
- Fixed game navigation labels and icons disappearing after selection: animated backgrounds now keep their own stacking context when Vue updates theme classes. Game-specific colors remain intact in both themes.
- Refined the shared surfaces, navigation, game headers and overview cards using Option Pro's paper styling, with subtle hover lighting, restrained entrance motion and animated progress updates. Pointer effects respect reduced-motion preferences; navigation motion cleans up pending frames on unmount.
- Kept the compact activity timeline with inline labels, striped event bands and circular today markers. Aligned weekday, date and today text without overlap, while preserving exact date proportions, source details and per-game colors.
- Motion refinements preserve the initial PR's compact cards and centered Wuwa/NTE dialogs: selected mobile tabs stay visible, dialogs open and close with short transitions, and focus and scrolling are restored reliably. References and interaction rules are in `docs/frontend-motion.md`.
- Endfield toolbox: official-site news/calendar with stale-cache fallback, public map search and marker details, encrypted local Skland connection with explicit role selection, profile/operator/region/ship and challenge views, manual attendance, official reference tools, and local blueprint CRUD/export. Shared dashboard themes and controls are preserved.
- Added the official `E_CharacterGachaPoolType_Rerun` headhunting category. Public news/map reads and the official record-page enum were verified on 2026-09-28; private account flows were first verified with a live account on 2026-10-14 (attendance sign-in still unverified). See `docs/endfield-toolbox.md`.
- Arknights: Endfield (official server): Hypergryph account SMS login, account card, headhunting records synced from the official API into a local ledger (seqId de-duplication, resumable first sync, gap-aware pity counts), record list and export.
- Endfield Bilibili source (UID 1265652806) with an announcement parser for version-name titles, relative starts, “until the next version update” ends resolved from the next maintenance notice, dependent ends and multi-phase times.
- Bilibili rule version 5 keeps Endfield notices whose body mentions web events.
- Existing installations must add `endfield = "1265652806"` under `[bilibili_sources]` in `config.toml`.

## 0.1.0 — 2026-09-19

First public source release of the Windows localhost game dashboard.

- Vue dashboard and compact activity timeline for Wuthering Waves, NTE and League of Legends.
- Community login, source-backed account data, public announcements and local data storage.
- Consistent API Host/Origin checks and explicit write-request headers.
- Reproducible dependency lock, clean installation CI, optional OCR dependencies and frontend dependency fingerprinting.
- GPL-3.0-only licensing, third-party notices and original game identifier icons.
- Synthetic test identities and sanitized published Git history.

This release supports Windows local single-user use. Linux, public multi-user hosting, real SMS flows for arbitrary accounts and upstream data accuracy are not certified by automated tests. NTE stamina/city activity can be delayed by the official data source. See README for installation, upgrade and current feature boundaries.
