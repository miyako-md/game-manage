# 游戏管家

支持 Windows 本机单用户和 Linux 云端多用户的游戏看板，集中查看鸣潮、异环、明日方舟：终末地的账号数据、活动日历及公告资讯。后端使用 Python / FastAPI / SQLite，前端使用 Vue 3 / Vite；Windows 本机版可一键启动，网页与 API 共用 `8010` 端口。

本项目采用 **GPL-3.0-only**，见 [LICENSE](LICENSE) 和 [第三方说明](THIRD_PARTY_NOTICES.md)。公开版使用原创文字标识图标，不分发官方游戏图包。云端已部署，支持定时采集、管理员更新、每日备份和 QQ 群查询。

**开发接手从 [文档导航和当前状态](docs/README.md) 开始。** [云端运维](docs/cloud-operations.md) · [QQ 群机器人](docs/cloud-qq-interaction.md) · [B 站与活动日历](docs/bilibili-source.md)

安全边界和漏洞反馈见 [SECURITY.md](SECURITY.md)。

**鸣潮、异环支持社区短信登录；终末地官服与 B服寻访账号支持鹰角短信登录（B服须先完成官方角色关联，真实 B服账号验收待完成）。** 终末地的森空岛档案可用同一个鹰角通行证一键连接，也可手动粘贴官方会话。鸣潮、异环资讯和日历以 B 站官方动态为主；终末地优先读取官网公告。

## 当前功能

### P3-A 日常使用

- **今日总览**支持自定义首页模块和游戏顺序。自建待办按北京时间每天或每周一 04:00 重置，游戏进度仍以来源数据为准。体力预计回满时间只展示可用的来源时间。
- **活动日历**支持按类型筛选、关注、标记完成和隐藏已完成项。可从总览或搜索直达活动。布局、待办和个人标记按网站用户保存在当前浏览器，本机版独立保存。清除站点数据会丢失这些偏好。
- **截止时间**优先使用官方日期。跟随版本结束的活动可依据维护预告补全，缺少预告时参考连续两次相同的历史维护间隔，终末地还会参考同版多期理智补给的最后截止时间。虚线和“预计”表示推算，不能据此判断实际关服时间。寻访轮次不足时仅显示条件。预计提醒需单独确认，导入的文件不会自动修订，订阅会随客户端刷新。
- **管理员修正**在云端活动详情中按北京时间保存或恢复公共截止时间，适用于有开始日期的非永久单阶段活动，最长跨度 366 天。修正存入 snapshots.db，来源公布或更改确切截止时间后旧修正不再匹配。网站、QQ 日历和订阅共用结果。
- **系统日历**可导入导出的 ICS 文件。单项提醒需要在系统日历中导入并允许通知，之后修改或取消请在系统日历中操作。云端订阅按游戏提供公共排期，更新频率由日历客户端决定，链接持有者能读取这份排期。
- **更新显示**读取快照，“立即同步”请求采集个人数据，管理员“采集与回补”刷新公共来源并回补历史。授权过期后从首页进入对应登录面板，完成本人验证。

### P3-B 游戏档案与移动端

- 三款游戏都将概览、角色和抽卡放在前面。鸣潮新增探索收集入口，异环保留房产、载具与探索，终末地保留地区建设、帝江号和更多栏目。
- 总览优先展示上次打开的游戏。从普通游戏入口进入可恢复栏目，指定栏目的直达链接会优先打开目标页。视图偏好按网站用户保存在当前浏览器，清除站点数据会重置。
- 首次在宽度不超过 600 像素的窗口打开日历，默认按日期排列。可切回时间轴。日期列表按设备时区显示，未确认截止时间的活动单独分组。
- 在支持安装的浏览器中通过 HTTPS 打开网站，使用浏览器的安装或添加到主屏幕功能。公开图标支持缓存，打开网页和读取账号、日历仍需联网。

### 支持的游戏

| 游戏 | 已实现内容 | 登录方式 |
| --- | --- | --- |
| 鸣潮（官服） | 账号、体力、周期进度、角色练度、探索度、数据坞、公告与活动日历 | 看板「社区账号」中短信登录库街区 |
| 异环 | 账号、体力与日常、角色筛选/排序/收藏/对比、成就、探索、房产与载具详情、官方配队、社区抽卡统计、本地逐抽账本、公告与活动日历 | 看板「社区账号」中短信登录塔吉多 |
| 终末地（官服 / B服） | 总览待办、干员练度与配装、地区建设、帝江号、光荣之路、寻访战报及对应 QQ 图片；原官网资讯、挑战与工具箱 | 鹰角短信登录；本地与云端可由本人授权一键连接森空岛 |

看板有四个主要入口：

- **今日总览**：游戏摘要、体力、临近截止的活动、公告资讯。
- **游戏档案**：按游戏能力展示概览、角色、探索、抽卡统计、公告资讯。
- **活动日历**：独立横向时间轴，支持游戏筛选、近30天／整月／14天、翻页和活动详情。默认将今天放在偏左侧，同游戏活动紧凑排列。
- **社区账号**：鸣潮、异环与终末地登录、重新登录、退出及登录状态。

B服的官方关联步骤、渠道边界和验证范围见[终末地 B服绑定说明](docs/endfield-bilibili-server.md)。终末地工具箱的连接方法、数据来源、缓存及真实账号验证范围见[终末地工具箱说明](docs/endfield-toolbox.md)。公开官网和地图已实测；私人接口仍需使用者自己的官方会话核对。

终末地网页与 QQ 共用报告口径，支持 `终末地 总览 / 角色 / 探索 / 帝江号 / 光荣之路 / 挑战 / 寻访战报` 与 `终末地 角色 精确名称`。正式页面采用分层导航和紧凑账号栏，QQ 采用终末地工业风长图；35 名官网干员各有头像和人物图目录，缺图降级。帝江号提供注明模型来源的心情与信赖快照换算，奖章支持分类整理，配装补充已观测战术道具。QQ 默认读取本人已有缓存，配装与挑战复用网页已查看资料，保留各自时间、未知值和记录边界。八类图片已用合成账号验证，实际 QQ 送达仍需在运行环境验收。见[指令与图片说明](docs/cloud-qq-interaction.md)、[第一期计划](docs/superpowers/plans/2026-10-15-endfield-web-qq-phase-one.md)及[最新迭代验收](docs/superpowers/plans/2026-10-15-endfield-ship-honor-loadout.md)。蓝图扩展、生产计算器、互动地图、Wiki 与养成规划、MaaEnd 远程控制暂缓。

概览提供与森空岛分开的鹰角寻访摘要；挑战页支持三分类独立时间与失败后保留资料。寻访图表区分四星和未知稀有度，QQ多池战报先展示各池统计，再均衡安排出货明细，逐池说明显示范围。范围与验收见[报告连续性计划](docs/superpowers/plans/2026-10-15-endfield-report-continuity.md)。

异环「抽卡统计」默认展示三池统计卡、头像与出 S 抽数横条，以及塔吉多官方近期评价和欧非标签，见[标签来源说明](docs/nte-community-gacha-ui.md)。页面下方的可选「本地逐抽账本」支持逐抽 JSON 校验预览、去重导入、分池查询、导出与分段备份。垫抽根据已导入记录的连续性计算；保底剩余需要自行核对并设置对应卡池规则。当前尚未取得国服完整历史自动同步接口，社区出 S 汇总不能替代逐抽记录，国服导出兼容性尚待实测。详见[抽卡实现形式与待补接口](docs/nte-gacha.md)。

## 第一次运行

### 环境

- Windows 10 / 11 支持本机版。以下安装命令只用于本机版，Linux 云端使用[专用入口和独立配置](docs/cloud-operations.md)。
- Python **3.11 或以上**；CI 覆盖 3.11 / 3.12，初次安装建议使用这两个版本。
- Node.js **22.12 或以上**；CI 使用 Node.js 22。
- Git。

在 PowerShell 中执行：

```powershell
git clone https://github.com/miyako-md/game-manage.git
cd game-manage
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
Copy-Item config.example.toml config.toml
cd frontend
npm ci --registry=https://registry.npmjs.org
cd ..
.\启动游戏管家.bat
```

已有 `config.toml` 的机器不要再次覆盖配置。模板已配置鸣潮、异环的官方 B 站 UID，私人游戏账号通过页面登录。

启动脚本根据 `package.json` 和 `package-lock.json` 的内容指纹检查依赖，变化或安装不完整时执行 `npm ci` 并重建看板；只有安装成功才保存标记。首次运行脚本会校验安装一次。随后启动或复用后台，并在默认浏览器打开 **http://127.0.0.1:8010/**。正常使用不需要另开 `5173`。启动脚本固定监听该地址，`config.toml` 不能改变监听地址或端口。

`dev` 包含测试所需的 NumPy / OpenCV，普通看板不依赖 OCR 引擎。要使用独立的长图 OCR 辅助命令，可另执行 `.\.venv\Scripts\python.exe -m pip install -e ".[ocr]"`；未安装时命令会给出提示。OCR 不会自动将图片日期导入日历。

### 更新已有安装

网页右上角的“系统更新”会打开版本弹窗。点击“检查更新”读取配置分支的最新提交（Windows 为 `main`，当前云端为 `codex/cloud-qq-public`）；确认更新后，页面会显示准备、备份、重启和版本核对进度，完成后可刷新页面。检查阶段只比较提交号。执行前，助手会拒绝本地改动、分叉、回退或无法证明为后继的目标。

Windows 的受管理启动入口会启动独立更新助手；使用前须安装 Git、Node.js/npm 和 `uv`，并将程序数据保留在原安装的 `data/` 内。首次安装使用 pip 的用户可按下节安装 `uv`。云端入口仅向网站管理员开放，首次使用前需由服务器管理员安装助手，见[网页更新助手说明](deploy/cloud/updater-setup.md)。

已经通过网页更新并启用独立发布目录后，继续使用网页更新。此时 `launch.ps1 -Rebuild` 会明确拒绝，不会重建原目录却继续运行另一个版本。需要人工恢复时先按助手说明核对当前版本与备份。

尚未启用网页更新的安装仍可按原流程手动升级。在仓库根目录执行，先保留自己的 `config.toml` 和 `data/`；升级时无需再次复制配置模板：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/stop.ps1
git pull --ff-only
.\.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel
.\.venv\Scripts\python.exe -m pip install --upgrade -e ".[dev]"
cd frontend
npm ci --registry=https://registry.npmjs.org
cd ..
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/launch.ps1 -Rebuild
```

若 Git 提示本地改动冲突，先保存并处理改动，再继续升级。不要删除 `data/` 来解决依赖问题。

### 使用锁定的后端依赖（可选）

仓库提交 `uv.lock`，CI 按它安装依赖。上面的 pip 流程适合一般安装，但会解析当前满足版本范围的依赖。需要与锁文件一致时，可用以下命令替代 pip 安装项目的步骤：

```powershell
python -m pip install uv==0.12.3
uv sync --locked --extra dev
# 需要 OCR 引擎时改用：uv sync --locked --extra dev --extra ocr
```

`uv sync` 使用项目的 `.venv` 并清理未声明的依赖，因此请勿与其他项目共用虚拟环境。维护依赖时更新 `pyproject.toml` 后执行 `uv lock --default-index https://pypi.org/simple`，将锁文件一同提交。前端以 `package-lock.json` 和 `npm ci` 固定依赖。

### 日常启动与停止

双击根目录的 **[启动游戏管家.bat](启动游戏管家.bat)** 即可。重复运行会复用健康的受管后台；关闭网页或启动窗口不会停止后台。

```powershell
# 启动但不打开浏览器
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/launch.ps1 -NoBrowser

# 强制重建看板后启动
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/launch.ps1 -Rebuild

# 查询状态、重启、停止
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/status.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/restart.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/stop.ps1
```

日志位于 `data/runtime/service.log`。若8010被非本项目管理的进程占用，脚本会报错并保留该进程。登录后自启动默认关闭，启用和撤销见[本地运行说明](docs/local-runtime.md)。

## 配置游戏账号

打开看板的 **「社区账号」**，选定游戏后按页面提示操作：

| 游戏 | 操作 | 程序自动处理 |
| --- | --- | --- |
| 鸣潮 | 输入手机号，开始登录，手动完成人机验证，发送并填写短信验证码，登录并保存 | 登录 token、绑定角色、设备标识、roleBox 会话票据 b-at，以及短期票据续期 |
| 异环 | 输入手机号，开始登录，发送并填写短信验证码，登录并保存 | 塔吉多 access/refresh token、绑定角色和令牌续期 |
| 终末地 | 输入鹰角通行证手机号，开始登录，发送并填写短信验证码，登录并保存 | 通行证 token、官服角色；寻访记录授权在每次同步时临时换取 |

登录后进入对应游戏，点击「刷新数据」。主登录态或刷新令牌失效时，回到此页面重新登录即可。退出只清除本工具中该游戏的登录状态和私人快照，不注销社区账号，也不删除公共资讯。

凭据默认保存到 `data/assistant.credentials.json`，Windows 使用当前系统用户的 DPAPI 加密，短信验证码不落盘。旧版 `config.toml` 手填字段仅保留兼容；已保存的页面登录优先，正常使用可不填写这些字段。详见[社区登录说明](docs/community-login.md)。

## 手游资讯与活动日历

鸣潮、异环以官方 B 站动态为主来源，社区公告作为补充和回退；终末地优先读取官网公告，B 站官号作为无官网快照时的回退。模板已包含以下公开账号，UID是游戏官方账号，不是用户自己的账号：

```toml
[bilibili_sources]
wuthering_waves = "1955897084"
nte = "3546636978489848"
endfield = "1265652806"
```

已有 `config.toml` 的机器可在 `[bilibili_sources]` 下加上 `endfield` 这一行以启用 B 站回退来源。终末地版本公告用「版本名」标识，“版本更新维护前”在下个版本的维护预告发布前显示为截止未知，口径见[终末地数据说明](docs/endfield-data.md)。

本机版默认回补最近 **60 天**，约每 **10 分钟**检查一次，页面底部可查看采集状态和筛选记录。云端跟随公共采集，2026-12-19 核对的线上配置为 **每小时**。失败时退避并保留已有记录。

**B 站登录与游戏社区登录相互独立。** [本机版](docs/bilibili-source.md)支持扫码、账号密码、短信及备用 Cookie 导入。[云端公共采集](docs/cloud-bilibili-authorization.md)由管理员单独授权，支持 SESSDATA 或扫码。

收录与解析规则：

- 保留正文有明确日期、与游戏内更新、活动或卡池直接相关的图文通知。
- 日历排除视频、社交抽奖和宣传动态。版本更新公告中的游戏内抽奖次数上限按规则 9 处理。正式版本公告中的网页活动也可收录，资讯列表另有展示规则。
- 长公告补读全文，保留作者、动态ID、正文、原链接和日期依据；截断且无法取得全文的内容不会直接采纳。
- 版本总公告生成日历基础数据，独立活动和卡池通知补充时间与后续调整。同版本优先 B 站。异环官方社区已有可用的新版日历、B 站仍停在旧版时，先展示新版，避免混入旧活动。
- “版本更新后”保留为相对时间。只有日期时按日期展示活动条，详情明确具体时刻未知，不自动填成00:00或维护预计结束时刻。
- 新版本前瞻不替代当前版本；多阶段保留独立时段。图片内日期暂不自动OCR入库。

遇到“采集成功但版本没变”，按 [B 站筛选与日历排查](docs/bilibili-source.md) 逐层检查原文、分类、版本和合并结果。

## 数据刷新与可信度

| 数据 | 当前来源与处理 | 边界 |
| --- | --- | --- |
| 鸣潮体力、单质、活跃度等 | 先刷新角色面板，再读取对应字段；深塔使用专项接口的周期性深境区 | 不承诺与游戏零延迟同步；失败保留旧快照 |
| 鸣潮角色、探索、数据坞 | 短信登录自动取得的 roleBox 会话 | 主登录过期需重新登录，不要求重新抓包 |
| 异环账号与游戏数据 | 塔吉多角色及专项接口；手动刷新清除本地复用缓存 | 官方体力、都市活力存在同步延迟，清缓存不能修复上游数据 |
| 异环抽卡 | 社区统计及出S明细；另有本机逐抽 JSON 账本 | 社区统计不能推算当前保底；账本依据导入覆盖计算，尚未接通国服全历史自动同步 |
| 终末地账号与寻访记录 | 鹰角通行证授权后查询绑定角色与官方寻访记录，本机账本累积保存 | 2026-10-14 单个官服账号验证通过；官方约只保留 90 天，首次同步较多时分几次完成 |

本机版默认体力5分钟轮询，进度／账号／角色等主要为1小时，探索／数据坞／部分慢变化数据为4小时。看板每60秒读取本地快照；「刷新数据」会触发采集，B站任务异步执行。各来源独立记录成功时间、失败次数与错误，缺失值不直接当作零。来源细节：[鸣潮](docs/wuwa-data.md) · [异环](docs/nte-data.md)。

## 配置与本地数据

主要配置集中在 `config.toml`，完整模板见[config.example.toml](config.example.toml)。

| 配置 | 默认值／用途 |
| --- | --- |
| `wuwa_enabled` / `nte_enabled` / `endfield_enabled` | 是否启用对应游戏（英雄联盟已移除；旧配置里的 `lol_enabled` 仍可读取但不起作用） |
| `db_path` | `data/assistant.db`，快照、来源记录与提醒去重 |
| `stamina_seconds` | `300`，体力轮询间隔 |
| `activity_seconds` / `announcement_seconds` | `3600`，进度等／社区公告与活动轮询间隔 |
| `news_seconds` | `14400`，社区资讯及慢变化数据轮询间隔 |
| `bilibili_history_days` / `bilibili_poll_seconds` | `60` / `600`，B站回补窗口与轮询间隔 |
| `auth_store_path` | 留空使用数据库旁的凭据文件 |
| `auth_allowed_origins` | 所有 API 的浏览器 Origin 允许列表，默认仅本机8010、5173；写请求还需要 `X-Game-Assistant: 1`。不是公网用户鉴权。 |
| `notify_provider` / `notify_send_key` | 微信推送渠道与密钥，密钥留空即不发送 |

`config.toml`、`data/`、虚拟环境、node_modules和构建产物均不提交Git。换电脑后应重新登录社区；Windows凭据文件绑定原系统用户，不能当作通用配置直接复制使用。

### 可选微信提醒

可在配置中填写 Server酱或 PushPlus 的密钥，再重启后台。已有体力满、接近满、活动临期和连续失败提醒，按北京时间去重；客户端正常离线及未配置账号不累计故障告警。

**当前活动提醒仍由游戏适配器的事件轮询触发，尚未接入B站合并日历。** B站补出的活动能在看板看到，不代表都会触发微信提醒。异环体力还受官方同步延迟影响，开启相关提醒前应考虑这一限制。

## 开发与验证

开发模式在两个终端分别执行：

```powershell
# 终端一：后台
.\.venv\Scripts\python.exe -m uvicorn game_assistant.main:app --host 127.0.0.1 --port 8010

# 终端二：前端热更新
cd frontend
npm ci
npm run dev
```

开发看板位于 `http://127.0.0.1:5173/`，`/api`代理到8010。已运行受管后台时可直接复用，不要重复占用端口。

```powershell
# 后端测试
.\.venv\Scripts\python.exe -m pytest -q

# 前端测试和生产构建
cd frontend
npm test
npm run build
```

分模块测试、云端构建和最新验证记录见[开发导航](docs/README.md)。完整检查项以 [CI 工作流](.github/workflows/ci.yml) 为准。

```text
src/game_assistant/
  adapters/          鸣潮、异环、终末地适配器与字段解析
  auth/              短信登录、令牌续期、本地加密存储
  sources/           B站采集、筛选、日历解析与来源合并
  api.py             API与快照接口
  scheduler.py       游戏能力定时采集
frontend/            Vue看板与前端测试
scripts/             一键启动、启停管理、自启动
tests/               后端回归测试
docs/                使用说明、数据口径与历史设计记录
```

## 已知限制与排查入口

- 本机版只监听回环地址。云端通过独立的身份、账号与角色权限管理访问。不要把本机开发服务直接暴露到公网。
- 游戏社区和B站接口、登录规则可能变化；接口成功不等于数据已与游戏实时同步。
- B站未公开、已删除、仅图片载明日期或格式尚不支持的公告可能无法生成日历事件；“60天回补完成”表示已完成返回列表的窗口遍历。
- 图片 OCR 自动入库、异环国服完整逐抽历史自动同步、官方 UP 保底追踪、伤害计算尚未交付。异环逐抽文件导入已经可用。
- 终末地的森空岛数据通过鹰角通行证换取的会话或手动粘贴的官方会话读取，不伪造设备指纹；理智尚未接入定时提醒。2026-10-14 已用官服真实账号验证登录、寻访同步和森空岛读取，签到提交尚未实测，见[实施指导](docs/endfield-implementation-guide.md)。
- 登录问题先看「社区账号」和游戏采集状态；B站问题看来源面板；启动问题看 `data/runtime/service.log`。

更多记录：[登录说明](docs/community-login.md) · [终末地数据](docs/endfield-data.md) · [运行管理](docs/local-runtime.md) · [改动汇总](docs/changes-2026-09-16.md) · [分支与对话核查](docs/branch-audit-2026-09-16.md)。`docs/superpowers/`保存历史设计与实施过程，历史阶段描述不代表当前使用步骤。
