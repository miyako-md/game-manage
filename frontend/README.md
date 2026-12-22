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
- 图标从 `@lucide/vue` 按名称导入。构建时只读取用到的图标，否则内存会超过服务器限制。

## 开发

```powershell
npm run dev          # 现有界面，http://127.0.0.1:5173/
npm run dev:web      # 新界面，http://127.0.0.1:5173/next.html
npm test
```

两个开发服务使用同一个端口，不能同时启动。组件测试用 `src/web/test-utils/mount.js`，它按正式配置构建后在模拟浏览器中运行。
