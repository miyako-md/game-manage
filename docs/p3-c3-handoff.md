# 历史交接 · P3-C2 至 P3-C3

> P3-C3 至 C6、P4-A 和 P4-B 已交付。当前接手请看[开发导航](README.md)。下文保留当时的操作条件与计划。

交接日期为 2026-12-19。工作目录为 `C:\claude\game-manage`。新窗口先读本页，再按需查[开发导航](README.md)、[项目说明](../README.md)及[云端运维](cloud-operations.md)。

## 新窗口从这里开始

用户本轮要求写交接，准备在新窗口继续开发。**建议先做 P3-C3 三款游戏抽卡统计升级，同时只读调研 P3-C4-A 资源余额。两项均未开工。** 具体开发、推送和部署范围以新窗口用户指令为准。用户希望助手自行安排评审、测试、排错和验收，不把测试工作交给用户。沟通用中文，优先给结果、页面入口和未验证边界。

1. 检查工作区及线上版本，保留已有改动。本交接和导航更新可能尚未提交。不要把交接里的提交号当成永远不变的最新版本。
2. 先列三款游戏各一份脱敏样例或合成数据，核对现有接口究竟能提供哪些字段。标出可直接展示、需推算、缺少依据三类，重点确认哪些池有可靠的 UP 身份、重置和继承规则。
3. 先用合成数据做各游戏的统计摘要和边界测试，再把共用展示放到现有抽卡页。同步整理资源余额可行性表。不要从真实账号采集样本或实发 QQ 来完成常规测试。

```powershell
git status -sb
git log -3 --oneline
git ls-remote origin refs/heads/main refs/heads/codex/cloud-qq-public
(Invoke-RestMethod 'https://game.rekibot.cloud/api/health').version | Select-Object commit,frontend_commit
```

## 已验证基线

- [生产站点](https://game.rekibot.cloud/)和 [GitHub 仓库](https://github.com/miyako-md/game-manage)。交接前复核本地 main、远端 main、生产分支 `codex/cloud-qq-public`、线上前端和后端均为 `1f1408be36cadc50f9b6d91f3e7f84b44a18e880`。
- P3-A 已完成日常使用、日历和截止时间补充修复。P3-B 已统一游戏档案和移动端体验。保留游戏专属模块、手机与掌机布局。
- P3-C0 已拆分 CI，同一提交的发布分支可复用已成功的主分支检查。最近一次[主分支 CI](https://github.com/miyako-md/game-manage/actions/runs/50491703852) 9 项作业通过，用时 6 分 40 秒，[发布分支检查](https://github.com/miyako-md/game-manage/actions/runs/50492386541)通过。GitHub CI 与服务器拉取、构建、备份耗时分开统计。
- P3-C1 已上线鸣潮剪贴板官方链接预览、异环社区统计同步、两款游戏关联 JSON 更新预览。仍需用户提供链接或文件，异环社区统计不含完整逐抽。
- P3-C2 已上线两款游戏的截图、录屏、人工核对、去重和预览后确认导入。云端版在浏览器端识别，按需加载本站模型，原图和视频留在设备上。本机版异环另有可选 RapidOCR。生产已验证三个 OCR 文件内容、版本、PWA、权限、日历和 18 个备份数据库。
- 验收使用合成账号、图片和 H.264 MP4、WebM。两款游戏先导入 5 条，再导入重叠的 10 条，均显示重复 5 条、新增 5 条。人工核对过时间、星级、点数等字段。**真实游戏截图识别率、真实手机和掌机上的视频解码仍未验证。** 后续有脱敏样本再校准，切勿宣传自动完整同步。

## P3-C3 建议范围与验收标准

目标是用户打开抽卡页能看懂这个池抽了多少、最近出了什么、垫了多少、数据是否可靠。沿用现有入口，避免重写采集、导入和登录流程。

| 优先顺序 | 交付 | 计算边界 |
| --- | --- | --- |
| 1 | 分池摘要、上次同步时间、来源、数据覆盖及补全入口 | 区分精确值、下限、未知和真实零值。记录不连续时说明原因 |
| 2 | 出金时间线、可确认的出金间隔、平均、最短、最长及样本数 | 只统计已知完整区间，排除缺页、跨重置、赠送等不合格样本。不能仅用页面当前 50 条推算总计 |
| 3 | 月份和卡池筛选，有可靠版本边界时再加版本筛选 | 明确时区和范围，无法归属的保留未知。切换账号或角色立即清空旧结果 |
| 4 | UP 命中、歪率、连歪、大小保底及剩余抽数 | 仅对可验证当期 UP、池规则和继承关系的记录计算，数据不足时隐藏或解释。下一次最高稀有度保底与目标角色保底分开显示 |

三款游戏可以共用展示组件，各自保留统计规则。不要把不同游戏、卡池或账号的抽数相加后推算保底。保持原有导入、导出、刷新和 QQ 渲染兼容。

## 代码入口

后端路径相对 `src/game_assistant/`，前端相对 `frontend/src/`。

| 范围 | 后端 | 前端 |
| --- | --- | --- |
| 鸣潮 | `wuwa_gacha.py`、`wuwa_gacha_archive.py`、`wuwa_archive_routes.py` | `components/WuwaGacha.vue`、`WuwaGachaSummary.vue`、`WuwaGachaImport.vue`、`wuwa-gacha.js` |
| 异环 | `nte_gacha.py`、`nte_gacha_routes.py` | `components/NteGachaPanel.vue`、`NteCommunityGacha.vue`、`NteGachaLedger.vue`、`nte-gacha-api.js` |
| 终末地 | `endfield_gacha.py` 的 `summary` 和 `_pool_summary`、`endfield_gacha_routes.py` | `components/EndfieldGachaPanel.vue`、`EndfieldGachaSummary.vue`、`endfield-gacha-summary.js` |
| 共用入口与隔离 | `private_routes.py`、`cloud_web_ui.py`、`api_security.py` | `CloudApp.vue`、`components/GameCard.vue`、`http-client.js`、`cloud-dashboard.js` |
| 双游戏媒体导入 | `nte_history_ocr.py` 只供本机异环 | `components/NteScreenshotImport.vue` 供两款共用、`history-ocr.js`、`history-video.js`、`nte-screenshots.js`、`../vite.config.js` |

- [鸣潮说明](wuwa-gacha-archive.md)中 mcgf/xhh 是五星汇总，不能展开成逐抽。链接失败池、来源缺口、截图警告都要保留。
- [异环账本](nte-gacha.md)与[社区统计](nte-community-gacha-ui.md)分开展示，避免重复计数。区分计数投掷、集点赠礼、沉眠地奖励和弧盘。社区的出 S 抽数不能当当前垫抽。
- 终末地沿用现有六星、免费抽、赠品、未分类武器、武器池换期及流水断点处理。长序号保留字符串。
- 截图没有官方流水编号。保持同秒多抽和同池同秒跨来源冲突保护。`SCREENSHOT_OCR` 不用于精确垫抽。用户更改预览或切换账号后，旧确认必须失效。
- 新增本机路由要在 `private_routes.py` 的 `LOCAL_ROUTE_POLICY` 明确分类。P3-C2 首轮 CI 在此失败，已修复。云端私有数据必须通过当前账号、角色权限和统一请求层。

## 后续路线

- **P3-C4-A** 核查各游戏当前货币、抽卡券、兑换库存、更新时间、适用池和换算依据。按自动读取、用户校准、暂不可得输出表格。鸣潮 `components/WuwaResources.vue` 中的 `total_star` 是期间星声收入，不能直接当余额。缺数据时允许手填并显示校准时间。
- **P3-C4-B** 目标角色、武器、多目标优先级、预计收入、卡池截止日和缺口。确定库存与预计收入分列，概率和保底计算须有可信规则。
- **P3-C5** 首页资源、抽卡目标、卡池截止提醒与 QQ 查询。沿用现有隐私边界，测试不实发消息。

## 测试和交付

在仓库根目录的 PowerShell 运行。先按修改范围做专项检查，再跑完整前端和双模式构建。云端构建另用项目脚本生成，避免覆盖正在使用的本机产物。

```powershell
.venv\Scripts\python.exe -m pytest tests/test_wuwa_gacha.py tests/test_wuwa_gacha_archive.py tests/test_nte_gacha.py tests/test_nte_gacha_routes.py tests/test_nte_history_ocr.py tests/test_endfield_gacha.py tests/test_private_data_isolation.py tests/test_qq_endfield_gacha_coverage.py -q --durations=15
npm.cmd test --prefix frontend
npm.cmd run build --prefix frontend
.venv\Scripts\python.exe scripts/cloud/qa_fixture.py --help
git diff --check
```

- 使用 `scripts/cloud/qa_fixture.py`、`scripts/cloud/build_frontend.py` 和临时数据库做合成验收。桌面 1440×960、手机 390×844、掌机 1280×720，从实际页面入口测试。包括空数据、首次同步、部分历史、完整历史、同秒十连、重复导入、切号、无权限及异常恢复。
- 本机 Windows 环境曾因缺少创建符号链接权限导致 Linux 更新器目录用例报 WinError 1314。核对 CI 中对应结果，不要删除用例。最近本地全量前端 1,252 项通过。
- 用户要求发布时，检查当前远端状态，先让目标提交通过 main CI，再将同一 SHA 快进到部署分支。按[云端运维](cloud-operations.md)使用正式更新器进行备份、部署和验证。复核线上前后端 SHA、登录保护、页面入口、PWA、日历及备份完整性。不要把凭据、授权链接、用户样本或运行数据库写入仓库。
