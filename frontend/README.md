# 前端

| 目录 | 用途 | 构建 |
| --- | --- | --- |
| `src/` | 现有云端网页、Windows 本机版、QQ 图片 | `npm run build`，配置在 `vite.config.js` |
| `src/web/` | 重新设计的云端网页，页面是 `next.html` | `npm run build:web`，配置在 `vite.web.config.js` |

第一次构建清空 `dist`，第二次只往里添加 `next.html` 和 `assets/web-*`。云端用 `scripts/cloud/build_frontend.py` 依次执行两次。

## src/web 的规则

- 可以使用 `src/` 下的 `.js` 逻辑模块，不能导入现有的组件和样式，它们与 QQ 图片共用。`build.test.js` 会检查。
- 别名 `@/` 指向 `src/web/`。基础组件在 `components/ui/`，来自 shadcn-vue，用 `npx shadcn-vue@2.9.0 add <名称>` 添加。添加后把读屏用的英文改成中文，并确认 `style.css` 没有被改动。
- 颜色和字体在 `style.css`。三款游戏用 `line-<游戏 ID>` 类取得自己的颜色，不直接写色值。
- 图标从 `@lucide/vue` 按名称导入。构建时只读取用到的图标。

| 目录 | 内容 |
| --- | --- |
| `app/` | `workspace.js` 管理会话、角色和缓存数据，`router.js` 管理网址，`stored.js` 管理浏览器里的偏好，`format.js` 是北京时间的写法，`confirm.js` 是确认框 |
| `shell/` | 登录页、侧栏、搜索、系统更新 |
| `today/` `calendar/` `accounts/` | 对应页面。计算放在 `model.js`，不依赖界面 |
| `game/` | `GamePage.vue` 是三款游戏共用的外框，`tabs.js` 登记栏目，`wuwa/` `nte/` `endfield/` 是各自的栏目 |
| `tools/` | 抽卡规划、概率、提醒、分池统计、文件关联、评分 |
| `components/` | 共用的展示组件 |
| `test-utils/` | 模拟云端和测试工具 |

栏目组件不接收参数，用 `useGame()` 取得当前角色的数据，见 `game/use-game.js`。换角色、换授权或换人时栏目会整个重建，所以栏目自己发的请求要在卸载后丢弃结果。

| 组件 | 用途 |
| --- | --- |
| `Block` | 一个区块：2px 顶线、标题、说明，操作放在 `#actions` |
| `DataState` | 判断一份快照能否显示，并说明未同步、读取失败、旧数据和空内容 |
| `Meter` `TrendLine` | 进度条、趋势线。未知值不画，也不当成 0 |
| `Facts` | 名称和数值的两列列表，缺少的值显示“未提供” |
| `Notice` | 页面里的提示，`tone` 为 `info`、`warning` 或 `error` |
| `Picture` | 依次尝试多个图片地址，全部失败时显示插槽内容 |
| `LineBadge` `OutLink` `ArticleList` `ArticleSheet` `SourceStatus` | 游戏徽标、外部链接、公告列表和正文、来源状态 |

### 显示规则

- 数据用表格和列表，区块之间用 `Block` 的顶线分隔，不用成片卡片。点一行在侧边面板（`Sheet`）里看详情。
- 未知显示“未知”“未提供”或“—”，不显示 0，也不参与合计和差额。下限写“≥”。
- 先判断数据新不新、完整不完整，再判断“已满”或“已完成”。
- 红色（`text-now`、`text-destructive`）只用于现在、已满、即将结束、错误和危险操作。
- 每个操作都能用键盘完成；只有图标的按钮要有 `aria-label`；触屏上的点击区域至少 44px 高。
- 删除、撤销、覆盖公共数据之前用 `confirm()` 询问。
- 界面文字用完整的短句，不用技术词和省略的写法。

## 开发

```powershell
npm run dev          # 现有界面，http://127.0.0.1:5173/
npm run dev:web      # 新界面，http://127.0.0.1:5173/next.html
npm run dev:web -- --mode demo   # 新界面加合成数据，不需要后端
npm test
```

两个开发服务使用同一个端口，不能同时启动。组件测试用 `src/web/test-utils/mount.js`，它按正式配置构建后在模拟浏览器中运行。
