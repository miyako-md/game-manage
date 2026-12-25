# 前端

| 目录 | 用途 | 构建 |
| --- | --- | --- |
| `src/` | Windows 本机版（`LocalApp.vue`）、QQ 图片（`src/qq-sheet/`）、和云端网页共用的逻辑 | `npm run build`，配置在 `vite.config.js` |
| `src/web/` | 云端网页，构建出 `next.html`，云端脚本把它写到 `/`、`/next.html` 和 `/classic.html` | `npm run build:web`，配置在 `vite.web.config.js` |

第一次构建清空 `dist`，第二次只往里添加 `next.html` 和 `assets/web-*`。云端用 `scripts/cloud/build_frontend.py` 依次执行两次，此时第一次只构建 QQ 图片页面，不含 Windows 本机版。

## src/web 的规则

- 可以使用 `src/` 下的 `.js` 逻辑模块，不能导入那里的组件和样式，它们属于 Windows 本机版。`build.test.js` 会检查。
- 别名 `@/` 指向 `src/web/`。基础组件在 `components/ui/`，来自 shadcn-vue，用 `npx shadcn-vue@2.9.0 add <名称>` 添加。添加后把读屏用的英文改成中文，并确认 `style.css` 没有被改动。
- 颜色和字体在 `style.css`。三款游戏用 `line-<游戏 ID>` 类取得自己的颜色，不直接写色值。游戏页的底色和圆角由 `<html data-page>` 决定。
- 压在图片上的文字放在 `on-art` 里，浅色主题下也保持浅色。
- 官方图片不进仓库。用 `app/art.js` 取得 `/api/art/` 的地址，交给 `Picture`，后面再列官方小图，插槽里放文字。
- 图标从 `@lucide/vue` 按名称导入。构建时只读取用到的图标。

| 目录 | 内容 |
| --- | --- |
| `app/` | `art.js` 给出图片地址，`workspace.js` 管理会话、角色和缓存数据，`router.js` 管理网址，`stored.js` 管理浏览器里的偏好，`format.js` 是北京时间的写法，`confirm.js` 是确认框 |
| `shell/` | 登录页、侧栏、搜索、系统更新 |
| `today/` `calendar/` `accounts/` | 对应页面。计算放在 `model.js`，不依赖界面 |
| `game/` | `GamePage.vue` 是三款游戏共用的外框，`tabs.js` 登记栏目，`wuwa/` `nte/` `endfield/` 是各自的栏目 |
| `tools/` | 抽卡规划、概率、提醒、分池统计、文件关联、评分 |
| `components/` | 共用的展示组件 |
| `test-utils/` | 模拟云端和测试工具 |

栏目组件不接收参数，用 `useGame()` 取得当前角色的数据，见 `game/use-game.js`。换角色、换授权或换人时栏目会整个重建，所以栏目自己发的请求要在卸载后丢弃结果。

| 组件 | 用途 |
| --- | --- |
| `Block` | 一个区块：标题、说明和一块面板，操作放在 `#actions`。`plain` 不要面板，`art` 是面板右侧的淡图 |
| `RoleCard` `RoleBanner` | 角色立绘卡、角色面板顶部的图 |
| `RoleStar` `StarFilter` | 收藏星标、“只看收藏”。收藏的读写在 `game/favorites.js`，三款游戏共用 |
| `EventPoster` `PullCards` | 活动海报、抽到的角色 |
| `Ring` | 圆环。未知值不画 |
| `DataState` | 判断一份快照能否显示，并说明未同步、读取失败、旧数据和空内容 |
| `Meter` `TrendLine` | 进度条、趋势线。未知值不画，也不当成 0 |
| `Facts` | 名称和数值的两列列表，缺少的值显示“未提供” |
| `Notice` | 页面里的提示，`tone` 为 `info`、`warning` 或 `error` |
| `Picture` | 依次尝试多个图片地址，全部失败时显示插槽内容 |
| `LineBadge` `OutLink` `ArticleList` `ArticleSheet` `SourceStatus` | 游戏徽标、外部链接、公告列表和正文、来源状态 |

### 显示规则

- 角色和活动用图片卡，其他数据用表格和列表，放在 `Block` 的面板里，面板里不再套面板。活动和角色的详情是居中的大卡（`Dialog`），其他明细在侧边面板（`Sheet`）里看。
- 图片只做陪衬：没有图时，页面上的文字仍然完整。
- 未知显示“未知”“未提供”或“—”，不显示 0，也不参与合计和差额。下限写“≥”。
- 先判断数据新不新、完整不完整，再判断“已满”或“已完成”。
- 红色（`text-now`、`text-destructive`）只用于现在、已满、即将结束、错误和危险操作。
- 每个操作都能用键盘完成；只有图标的按钮要有 `aria-label`；触屏上的点击区域至少 44px 高。
- 删除、撤销、覆盖公共数据之前用 `confirm()` 询问。
- 界面文字用完整的短句，不用技术词和省略的写法。
- 内容宽度跟着窗口变，最宽 2400px，由 `.wrap` 统一控制，栏目里不另设上限。窗口宽到 1728px（`3xl:`）时，卡片行多放一到两列；只有宽屏才放得下的卡片加 `max-3xl:hidden`。

### 图片清单

官方图片的地址和裁剪位置在 `src/game_assistant/web_art.json`，由服务器下载、裁剪和缓存（`web_art.py`）。鸣潮出新角色时：

1. 运行 `python scripts/update_web_art.py`，查看新角色的编号和变动的地址，加 `--write` 保存。
2. 在 `wuwa.roles` 里填写角色名和裁剪框 `crop`（左右中心、上边、宽度，单位为原图像素）。
3. 要放到页头就把 `wuwa.newest` 改成这个名字，然后发布一次。

异环的地址要手工填写。清单里没有的角色显示游戏内的小头像。

### 活动配图

活动只显示有依据的专属图，版本公告的封面不算。依据有两种，由 `src/game_assistant/sources/event_pictures.py` 写进活动的 `own_images`：

- 只讲这一个活动的公告，自动取它的图。
- 公告长图里的小图，人工核对后写进 `src/game_assistant/event_art.json`：游戏、版本、活动名和位置（左、上、宽、高，单位为原图像素）。裁剪由官方图床完成，不经过服务器。终末地“新版本导览”的图带透明渐变，放在 `web_art.json` 的 `event-` 条目里，由服务器处理一次。

清单只对写明的版本有效。新版本没有补清单时，活动改用自己公告的图，再没有就用同游戏的场景图。

## 开发

```powershell
npm run dev          # Windows 本机版，http://127.0.0.1:5173/
npm run dev:web      # 云端网页，http://127.0.0.1:5173/next.html
npm run dev:web -- --mode demo   # 云端网页加合成数据，不需要后端
npm test
```

两个开发服务使用同一个端口，不能同时启动。组件测试用 `src/web/test-utils/mount.js`，它按正式配置构建后在模拟浏览器中运行。
