# Third-party notices

Game Assistant / 游戏管家 is distributed under **GPL-3.0-only**, as selected by the repository owner. See [LICENSE](LICENSE). Modified project files and original assets are licensed on the same terms; third-party packages retain their own licenses.

## Protocol references and acknowledgements

The community login and game adapters were implemented with reference to the following public protocol clients. This project does not redistribute their bot frameworks, rendering templates, texture packs, custom card designs, or portrait bundles; the only data derived from them is listed under "Bundled derived data" below. Protocol compatibility does not imply affiliation with the referenced projects or game publishers.

| Reference | Referenced revision | License / scope |
| --- | --- | --- |
| [NTEUID](https://github.com/tyql688/NTEUID) | `ba7790e13e39f9a825090853498848b51a06c3c9` | [GPL-3.0](https://github.com/tyql688/NTEUID/blob/ba7790e13e39f9a825090853498848b51a06c3c9/LICENSE); Laohu/Tajiduo login, request signing, endpoint and response-field references |
| [WutheringWavesUID](https://github.com/Celec7/WutheringWavesUID) | `1d693a2df0f940824cb34e102cec1cf3b381e70f` | [GPL-3.0](https://github.com/Celec7/WutheringWavesUID/blob/1d693a2df0f940824cb34e102cec1cf3b381e70f/LICENSE); Kuro login and roleBox session references. The original repositories (kvcfdd, tyql688) were deleted; links point to an archived mirror at the same commit. |
| [nonebot-plugin-skland](https://github.com/FrostN0v0/nonebot-plugin-skland) | `eb485b5c64cd5dfeec2f3f49afc2474527d18474` | [MIT](https://github.com/FrostN0v0/nonebot-plugin-skland/blob/eb485b5c64cd5dfeec2f3f49afc2474527d18474/LICENSE); endpoints and response fields for signing in to the Hypergryph passport with a QR code. No code is copied. |
| [Kuro-API-Collection](https://github.com/TomyJan/Kuro-API-Collection) | Endpoint documentation consulted during development | Historical protocol documentation; current behavior is validated by the adapters and tests. Documentation is linked, not bundled. |

Upstream contributors retain their rights to their work. See [community-login.md](docs/community-login.md) for the exact reference files and verification boundaries. Public SDK identifiers and request-signing constants are protocol parameters, not individual user credentials.

## Arknights and Honkai: Star Rail archive pages

The navigation fallbacks (`*-mark.svg`) use original lettering and geometry. The game icons, covers and portraits are publisher images loaded from fixed URLs. Rights remain with the respective owners. The catalogs contain links and identifiers. The cloud site uses its existing on-demand image cache for covers and icons. Portraits load directly from publisher URLs. The source distribution includes no collection of publisher image files. Example records are synthetic.

- **Arknights**. The cover is “整装出发” from the [Hypergryph website gallery](https://ak.hypergryph.com/). Portraits use the [Hypergryph character CDN](https://web.hycdn.cn/arknights/game/assets/char/avatar/char_103_angel.png). [ArknightsGameData](https://github.com/Kengxxiao/ArknightsGameData/blob/master/zh_CN/gamedata/excel/character_table.json) supplied the name and ID correspondence. The icon comes from the [publisher’s App Store listing](https://apps.apple.com/cn/app/id1454663939).
- **Honkai: Star Rail**. The cover comes from the [official launch post](https://www.hoyolab.com/article/17972159). Character and Light Cone images are listed in the [miHoYo Star Rail wiki catalog](https://api-static.mihoyo.com/common/blackboard/sr_wiki/v1/home/content/list?app_sn=sr_wiki&channel_id=17). The icon comes from the [publisher’s App Store listing](https://apps.apple.com/cn/app/id1523037824).

The Arknights query adapter references the [official inquiry page](https://ak.hypergryph.com/user/headhunting), [AceDroidX field notes](https://github.com/AceDroidX/arknights-gacha-export/blob/main/API.md) and [arklog](https://github.com/Gordenghost/arklog). The Star Rail summary viewer uses the official Warp Records tool for [China](https://www.miyoushe.com/sr/article/77765524) and [other regions](https://www.hoyolab.com/article/46452547). All official services retain their own terms. No endorsement or API stability is assumed.

The importers support [UIGF](https://uigf.org/zh/standards/uigf.html) and [SRGF](https://uigf.org/zh/standards/SRGF.html). [Arknights import notes](docs/arknights-import.md) and [Star Rail import notes](docs/star-rail-import.md) list the community export formats used for interoperability. The optional page helper is maintained by this project and runs in the user's browser.

## Bundled derived data

`src/game_assistant/assessment-defaults-wuwa.json` (the unofficial default Wuthering Waves echo weights) contains weights from XutheringWavesUID (XWUID).

| Item | Detail |
| --- | --- |
| Source | XutheringWavesUID-Resources (`https://cnb.cool/loping151/XutheringWavesUID-Resources`) at `93c75d6539cd6c1b3dbe151c02237cabb6af6a95`, files `XutheringWavesUID/resource/map/character/<ID>/calc.json` and `resource/map/CharId2Data.json`, fetched 2026-10-31T09:44:01Z (payload SHA-256 recorded in the file). The resource repository keeps no history, so the commit is a sync snapshot; the plugin itself is [Loping151/XutheringWavesUID](https://github.com/Loping151/XutheringWavesUID) at `b29863c0284028bc289464e9353ceebfe1311ce1`. |
| Author of the weights | Loping151 (XutheringWavesUID). 45 of the 64 entries are value-identical to the weights by tyql688 published under GPL-3.0 in [WutheringWavesUID](https://github.com/Celec7/WutheringWavesUID) at `1d693a2df0f940824cb34e102cec1cf3b381e70f`, which this file used until 2026-10-31. |
| Terms | The resource repository states no licence; the plugin repository is GPL-3.0. Its README states "本项目仅供学习使用，请勿用于商业用途，禁止将仅具有本插件功能的服务进行收费" (for learning only, not for commercial use, do not charge for a service that only offers this plugin's features). This project is not commercial and does not bundle the plugin. The website and QQ images show "权重来自 XWUID（XutheringWavesUID）" wherever these weights score. |
| Changes (2026-10-31) | Stat names mapped to this project's canonical IDs; skill damage expanded by `skill_weight` and element damage to the character's own element; zero weights, grades, colours, revision notes and `score_max` dropped (the maximum is recomputed and equals the upstream `score_max` of every entry); conditional variants (洛瑟菈 `condition.json`) ignored; characters listed without weights (1512) get no entry. Generated by `scripts/build_wuwa_default_weights.py`. |
| Not used | The plugin's damage calculation and comprehensive (150-point) score ship as compiled `waves_build` modules; nothing from them is used or bundled. |
| Test fixtures | `tests/fixtures/wuwa-xwuid-calc/` holds four unmodified upstream `calc.json` files, `CharId2Data.json` and the upstream `score_max` values of all 64 entries, from the same snapshot. |

Scores computed with these weights are unofficial preferences, not game data or official evaluations.

`src/game_assistant/assessment-defaults-nte.json` (the unofficial default Neverness to Everness drive/cartridge weights) contains weights from 异环工坊.

| Item | Detail |
| --- | --- |
| Source | 异环工坊 public endpoint `https://yh.zzzmap.com/api/open/game-character/weight-configs`, fetched 2026-10-27T16:44:35Z (payload SHA-256 recorded in the file) |
| Terms | The endpoint states no licence. Its response notice reads "请在页面注明 - 权重配置来自：异环工坊" (credit the source on the page); the website and QQ images show "权重配置来自：异环工坊" wherever these weights score. |
| Changes (2026-10-28) | Keyed by game character ID; weight keys mapped to the role API's stat IDs (the workshop's `damageupsychebase` is the API's `damageuppsychebase`); zero weights and keys outside the measured stat catalog dropped. Generated by `scripts/build_nte_default_weights.py`. |
| Not from the workshop | The scoring spec in the same file (stat catalog, quality factors) was measured on equipped items returned by the NTE role API; the cartridge main-stat references are the S-rank level-20 values listed by [GameWith](https://gamewith.net/nte/74169) (checked 2026-10-28), six of which were also measured on real items and agree. The formula follows the drive/cartridge scoring of NTE Drive Calc as already implemented in `assessment_nte_math.py`; no NTE Drive Calc (AGPL-3.0) file is bundled. |
| Test fixture | `tests/fixtures/nte-workshop-weights-sample.json` holds two unmodified character rows of the same response. |

## Assets and game names

The bundled `frontend/public/game-icons/*-mark.svg` files are original geometric/text identifiers created for this project and covered by its GPL-3.0-only license. They are not publisher-supplied logos. The downloaded official app icons used during private development are not included in the public repository or its published history.

Game names and trademarks belong to their respective owners. This is an independent, unofficial tool. Images and game data obtained at runtime from official community APIs remain subject to the providers' terms; the project's license does not grant rights to those external assets. No external avatar/card pack is bundled.

The website also loads game icons and general game illustrations from publishers' official websites and official app-store listings. Their source pages, image URLs, rights holders, and verification dates are recorded in `frontend/public/game-icons/sources.json`. These external images are not relicensed under GPL. Calendar illustrations come from the event's own images or its explicitly linked source/version notice; general game illustrations are used only as decoration on game pages and the overview. Missing images fall back to the original identifiers and themed surfaces.

QQ replies can include sanitized versions of these external illustrations and
catalog images. Source attribution and public accessibility do not establish
permission to reproduce them in bot messages. The operator must verify the
applicable rights and supply authorization evidence when the platform requires
it; the source records do not supply that evidence. See the
[QQ official-document review](docs/qq-official-compliance.md).

## Bundled font

The web interface bundles the Geist typeface (Copyright 2024 The Geist Project Authors, <https://github.com/vercel/geist-font>) through the npm package `@fontsource-variable/geist` 5.3.0. The built frontend contains its WOFF2 files. Geist is licensed under the SIL Open Font License 1.1, reproduced in [licenses/Geist-OFL-1.1.txt](licenses/Geist-OFL-1.1.txt). Chinese text falls back to the system font.

The redesigned cloud site (`frontend/src/web`) and the page of the QQ pictures (`frontend/src/qq-sheet`) bundle Noto Sans SC (900 for the site; 400, 700 and 900 for the pictures) (Copyright Google Inc., licence in [licenses/NotoSansSC-OFL-1.1.txt](licenses/NotoSansSC-OFL-1.1.txt)) and Barlow Condensed in Latin (600; 700 for the pictures; Copyright 2017 The Barlow Project Authors) through the npm packages `@fontsource/noto-sans-sc` and `@fontsource/barlow-condensed`, both under the SIL Open Font License 1.1. The site also bundles the Latin 400, 500 and 600 weights of Barlow (Copyright 2017 The Barlow Project Authors, <https://github.com/jpt/barlow>) through the npm package `@fontsource/barlow` 5.3.1, under the SIL Open Font License 1.1, reproduced in [licenses/Barlow-OFL-1.1.txt](licenses/Barlow-OFL-1.1.txt).

## Bundled interface components

`frontend/src/web/components/ui` and `frontend/src/web/shadcn-variants.css` are copied from [shadcn-vue](https://github.com/unovue/shadcn-vue) 2.9.0 (style `reka-nova`), a Vue port of [shadcn/ui](https://github.com/shadcn-ui/ui). Both are MIT licensed; the shadcn-vue notice is reproduced in [licenses/shadcn-vue-MIT.txt](licenses/shadcn-vue-MIT.txt). Changes: unused components left out, English labels for screen readers translated. The components build on Reka UI, VueUse, Vue Sonner, vue-input-otp (MIT), class-variance-authority (Apache-2.0) and Lucide icons (ISC), which are installed as npm packages.

## Package dependencies

Python and npm dependencies are installed separately. Their copyright notices and license files remain in the installed distributions. `pyproject.toml`, `uv.lock` and `frontend/package-lock.json` identify the dependencies; consult each package's included license for redistribution obligations. CI checks installation, tests and build; dependency availability or a passing check is not a publisher endorsement.
