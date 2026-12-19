# 社区账号登录

以下是本机版流程。云端个人游戏账号在「账号与授权」中维护，[公共 B 站授权](cloud-bilibili-authorization.md)则由管理员管理。

本机 B 站动态源的登录位于各移动游戏页底部的「B站官方动态源」卡片，独立于游戏社区账号。打开后默认扫码，也可选择账号密码、中国大陆手机号验证码或备用 Cookie 导入。密码与短信需要先点击完成人工验证；验证通过后仍需手动点击登录或发送短信。密码与短信验证码不会保存。详见 [B站动态源说明](bilibili-source.md)。

在仪表盘顶部的「社区账号」中选择鸣潮、异环或终末地，输入手机号并点击「开始登录」。

- 鸣潮：先手动完成人机验证，再点击「发送验证码」，输入短信验证码后「登录并保存」。
- 异环：点击「发送验证码」，输入短信验证码后「登录并保存」。
- 终末地：选择官服或 B 服，使用鹰角通行证绑定的手机号完成短信登录。B 服须先在官方用户中心关联对应角色，详见 [B 服绑定](endfield-bilibili-server.md)。选择 B 服时不会改选官服。
- 使用社区已经绑定游戏角色的中国大陆手机号。当前自动使用接口返回的首个有效绑定角色。
- 页面收到成功结果后才显示已连接；短信验证码只用于当次登录，不保存在磁盘。
- 登录后从左侧进入对应游戏，点击「刷新数据」加载新账号数据；账号切换会清理旧的私人快照及采集状态，不能将尚未刷新时的空卡片当作登录失败。
- 「退出」仅清除本工具的登录状态和该游戏的私人快照，保留公告、活动等公共快照，不注销社区账号。

## 云端私人同步暂停

当前授权下只要有一项采集返回 `auth_expired`，[调度器](../src/game_assistant/scheduler.py) 会暂停该角色的自动采集。其他能力可能仍显示上次成功，核对最近成功时间和授权版本后，由账号持有人重新登录对应游戏，再确认新快照时间推进。公共日历单独采集，重新授权个人账号不能修复公告筛选错误。

## 本地凭据与旧配置

新登录保存在数据库旁的 `assistant.credentials.json`（可通过 `auth_store_path` 指定）。Windows 使用当前 Windows 用户的 DPAPI 加密。其他系统使用 AES-GCM 和同目录的 `.key` 文件，文件权限限当前用户；密文与密钥应一同备份。

不再需要填写 `wuwa_b_at`、`wuwa_did`、`wuwa_dev_code` 或塔吉多 token。没有新登录记录时仍兼容旧 `config.toml`；退出标记会阻止旧配置重新自动登录。删除整个凭据文件会恢复旧配置回退语义，因此正常退出请使用页面按钮。

鸣潮 token 和 roleBox 的 b-at 是不同凭据：短信登录取得 token 后，通过 `/aki/roleBox/requestToken` 换取 b-at；短期令牌失效时自动换取一次并重试。主登录 token 失效后需要重新短信登录。

短信登录得到 APP 端 token，后续账号与小组件请求使用 `source=ios`；旧网页版 token 配置继续使用 `source=h5`。首版已保存的短信登录凭据会自动识别为 APP 来源，无需重新接收验证码。

异环通过老虎短信登录换取塔吉多 access/refresh token。访问令牌会按本地 1 小时间隔或服务端拒绝时刷新，轮换后的令牌保存到本地。refresh token 失效后需要重新短信登录。旧配置中只有 refresh token 时也支持换取访问令牌。

异环账号、体力、角色、成就、探索、抽卡统计和社区名片现已接入专属卡片，详见 [异环展示说明](nte-data.md)。

终末地短信登录取得鹰角通行证 token 并加密保存。通行证没有续期接口：每次采集都用它重新授权，授权失败即提示重新登录；采集不占用登录锁，寻访同步翻页期间仍可退出或重新登录。详见 [终末地数据说明](endfield-data.md)。

## 运行

首次更新后执行 `.venv/Scripts/python.exe -m pip install -e .[dev]` 安装新依赖。前后端开发启动命令见 README。登录写接口只允许配置中的来源地址及本工具专用请求头，默认支持 `localhost/127.0.0.1` 的 8010 和 5173 端口。

本轮交付电脑端短信登录，二维码不是必需步骤。不要把 `127.0.0.1` 链接拿到手机上打开；局域网或反向代理部署需同时配置精确的 `auth_allowed_origins` 与监听地址，并自行保证访问控制。

## 异常提示

- 会话 10 分钟过期；错误验证码最多提交 5 次，重新开始会使该游戏上一次会话失效。
- 短信同游戏同手机号 60 秒冷却，本进程累计最多 5 次发送尝试 / 10 分钟；网络超时可能已经发出短信，因此失败尝试也计入限流。
- 人机验证加载失败时可重新开始；程序不代答人机验证。
- 主登录态失效显示「登录已失效」；在页面重新登录即可，无需抓包。
- Windows 用户改变、密文损坏或无法保存时会明确报错，不回显 token、不静默覆盖成空配置。

## 参考协议与验证边界

根据以下公开源码实现登录协议，未引入机器人框架、模板或图像资源：

- WutheringWavesUID `1d693a2df0f940824cb34e102cec1cf3b381e70f`：[登录](https://github.com/Celec7/WutheringWavesUID/blob/1d693a2df0f940824cb34e102cec1cf3b381e70f/WutheringWavesUID/wutheringwaves_login/login.py)、[HTTP 与令牌](https://github.com/Celec7/WutheringWavesUID/blob/1d693a2df0f940824cb34e102cec1cf3b381e70f/WutheringWavesUID/utils/api/requests.py)。原仓库 kvcfdd/tyql688 已删除，链接为同一提交的归档镜像。
- NTEUID `ba7790e13e39f9a825090853498848b51a06c3c9`：[老虎 SDK](https://github.com/tyql688/NTEUID/blob/ba7790e13e39f9a825090853498848b51a06c3c9/NTEUID/utils/sdk/laohu.py)、[塔吉多 SDK](https://github.com/tyql688/NTEUID/blob/ba7790e13e39f9a825090853498848b51a06c3c9/NTEUID/utils/sdk/tajiduo.py)。
- EndUID `7781451d69cabab5b61c56657bdbdfce89df6ed3`：[接口与登录](https://github.com/Loping151/EndUID/blob/7781451d69cabab5b61c56657bdbdfce89df6ed3/EndUID/utils/api/requests.py)；寻访授权链路另参考 bhaoo/endfield-gacha `72c526d`。终末地协议尚未经真实账号验证。

自动化验证使用模拟 HTTP 和独立临时数据，不发送真实短信。完整在线验收需要用户在页面完成人工验证及输入真实短信验证码，然后检查账号、体力与 roleBox 数据；不得将模拟通过视为真实账号在线通过。

2026-09-14 后续联调：用户完成鸣潮短信登录后，发现旧采集客户端固定 `source=h5` 导致账号/小组件返回 code 220。使用同一已保存凭据只修改为 `source=ios`，角色列表和小组件均返回 code 200。修复并重启后，鸣潮 8 项能力全部刷新成功，页面账号、体力和周期进度恢复；无需重发短信。随后用户完成异环登录，七类私人数据查询均已真实校准通过。
