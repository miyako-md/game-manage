# 公开一图流的更新与审核

[全量逐页记录与回图验收](guide-ocr-batch.md)涵盖三款游戏。下方三个样例用于说明审核方法。

网页与 QQ 只读已核对的资料。每日巡检发现新帖后，在维护机离线识别，人工核对并随版本发布。QQ 不调用 OCR，不代传作者图片，不修改链接开关。网站各条目提供原帖地址，QQ 标出站内路径、作者、版本和页码。

| 已复核样例 | 来源和定位 | 保留的限制 |
| --- | --- | --- |
| 异环 · 妮夏 | [轩儿Zero V1.6](https://www.tajiduo.com/bbs/index.html#/post?postId=561880&id=2) 第 2 页卡带和词条，第 3 页技能，第 4 页弧盘和配队。[官方公告](https://www.taptap.cn/moment/882229175841194701)核对限定弧盘 e8=Q# | 原作者限制搬运，驱动块形状与摆放请打开原帖第 2 页。此前版本未知的补充资料已移除 |
| 鸣潮 · 穗穗 | [轩儿Xuaner V3.5](https://www.kurobbs.com/forum/post/1533054619949035520) 第 2 页声骸、词条，第 3 页技能，第 5 页武器，第 6 页配队 | 技能读图方向、千咲与洛瑟菈等专名已对照原图，保留先前核对的第三队和渊海回声 |
| 终末地 · 伊冯 | [梦弈笑，2026-02-24](https://www.taptap.cn/moment/775333288578384886) 第 1 页武器、装备、属性、配队与技能 | 原帖未标版本。单列此来源，装备型号前缀存疑，配队昵称按原帖保留，不套用另一来源的版本或装备型号 |

## 更新步骤

1. 从待核验列表打开公开原帖，按原始页序在本机独立目录保存允许用于核对的图片。保留标题、署名与原帖信息。原图、原文和 OCR 草稿留在忽略目录，不随服务部署。
2. 使用项目 OCR 可选依赖和已有的 RapidOCR。在目录内写入从当前原帖独立核对的 `metadata.json`，字段为 `game,name,post,version,url`，post 用字符串，未知版本为 null。按 [核验清单](../src/game_assistant/guide_image_reviews.json) 的 file 命名图片。新增角色或新版面时以 `--template` 指向临时 JSON 数组，指定游戏、角色 ID、原帖、页码与区块，左上为原点，像素框为左、上、右、下。绝对路径及跨目录原图不接受。
3. 在仓库根目录运行下列命令。使用已安装 OCR 的 Python，按实际目录和角色替换参数。输出必须是新文件。

```powershell
$env:PYTHON="$PWD\.venv\Scripts\python.exe"
node scripts/export_qq_guides.mjs --ocr .pytest_cache/ocr-nte --game nte --id 妮夏 --out .pytest_cache/nte-pending.json
```

4. 待审结果保留逐行排序、置信度及区块坐标。任一行低于 0.92 或没有文字时标为 uncertain。角色、版本或来源不同，图片尺寸或 SHA-256 变化时，退回整页识别，禁止沿用旧框。缺页或无法解码时保留缺项。草稿没有发布权限，置信度达标仍要核查顺序、条件、技能图标、专名和池别。
5. 对照原帖逐块校对。无法确认的内容保留待核验，不写进摘要。只有五个区块和身份都核对后才将页码、指纹、坐标、OCR 状态和核对摘要录入清单，逐项标记 verified，并用 `game_assistant.guide_ocr.review_digest(row)` 记录本次复核内容的 approval 摘要。该值用于检测后续改动，不能代替代码审核。保留旧版已核验条目直至新条目通过核验。鸣潮按原帖 ID、版本、URL 和角色形态匹配，异环还用原帖指纹检查编辑，终末地补充图独立署名。
6. 运行 `node scripts/export_qq_guides.mjs` 导出并审差异，再执行 `node scripts/export_qq_guides.mjs --check`。核验记录、网页、QQ、图片渲染和来源回退测试全部通过后按[云端运维](cloud-operations.md)发布。失败保留旧版，升级器按现有备份和回退流程处理，无需迁移数据库。
