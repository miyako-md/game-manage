# QQ image runtime

Official protocol checks, repaired upload fields and platform-side conditions
are recorded in [the 2026-10-17 documentation review](qq-official-compliance.md).
The dimensions and typography below are project reading constraints, not
pixel limits specified by QQ.

Every picture is one 1080-pixel wide long image, drawn by `dist/render-b.html`
(`frontend/src/qq-sheet/`). The two former pages, `render.html` and `render-a.html`,
were removed on 2026-12-25, with the components and data only they used. Build the
page with `npm ci && npm run build` in `frontend`. Rendering needs no public
screenshot service and does not grant anonymous API access. Existing cloud static
validation accepts its HTML/JS/CSS files. Source maps, credentials, account profiles
and private database files must never be placed in `dist`.

## The page

The kinds are listed in `browser_rendering.KINDS`: `calendar`, `overview` (我的),
`summary` (one game), `news`, `account`, `tip` (every notice), `help`, `role`, `roster`,
`guide`, `pulls` (抽卡), `plan` (抽卡规划), `trial` (试抽) and the twelve kinds below.
`events` and `recent_events` are drawn as the calendar; only their text differs. A reply
without a picture of its own is sent as text. The styles share nothing with the website.

No text may be smaller than 26 pixels, nothing may overflow or overlap, and no internal
name may show. Noto Sans SC (400/700/900) and Barlow Condensed (600/700) are packed as
woff2 files. A font that fails to load fails the render. The configured server
font is used only for characters the packed files lack.

| Picture | Source |
| --- | --- |
| Scenes and characters | `web-art/` beside the data folder, read from disk by names in `web_art.json`. Links, other names and downloads are refused. Behind an event they are reduced to 640 pixels |
| Event | `own_images`, else an `image_urls` entry no other event shares, else the website's stand-in scene. Two events use one scene only when the scenes run out |

The overview is built in `qq/overview.py`, one card per game copied field by field;
`validate_snapshot` rejects a card with anything else in it. The page judges
stamina, daily tasks and the most urgent game with the website's own functions.
Python marks the few activities that are shown, so only their pictures are
requested, together with one official portrait (cache mode `portrait`). The other
activities travel along because the choice of stand-in scenes depends on them:
an activity has the same picture here and in the calendar. The help picture holds
the lines of `commands.REGISTRY` and reads nothing.

`summary` is the overview of one game with the same card and functions. `news`
(`qq/news.py`), `account` (`qq/account_view.py`) and `tip` (`qq/tips.py`) are made
from whitelisted fields only, and each module's `clean` is what `validate_snapshot`
compares with. Covers of articles use the cache mode `event`; an article without a
cover gets a scene of its game that no other article in the picture has.

`role` and `roster` are built in `qq/role_sheet.py` from whitelisted fields; its
`clean` functions are what `validate_snapshot` compares with. Identifiers stay out,
except the piece IDs of 异环, which carry the shape of a drive. The score has its own
files, `role-score.js` and `RoleScore.vue`: everything the picture says about a score
comes from them. `guide` keeps its former content and adds `blocks`, the sections by
subject (`guides.blocks`), with its credit and warnings; the text reply uses the same.

`pulls`, `plan` and `trial` are built in `qq/pull_sheet.py` and `qq/draw_decision.py`.
Python writes every sentence and number once, in fields listed in `qq/draw_sheet.py`
(`SHAPES`), and the text reply is made from the same fields. Balances, account data and
the pull log never reach the page. The count on top is `overview.draw_facts`, so it equals
the overview. Pictures list 3 large and 12 small records, whatever the history holds. The
WuWa history is read with `ledger.summary`, which covers all pulls instead of the newest
500. A trial carries its own results, so each one has its own cache entry.

The other twelve kinds have one content function each, and the text reply is made from
the same content. `qq/report_sheet.py` lists their fields (`SHAPES`):

| Module | Kinds |
| --- | --- |
| `qq/wuwa_sheet.py` | `lands` (探索), `combat` (挑战), `income` (资源) |
| `qq/nte_sheet.py` | `areas` (探索), `achievements` (成就), `houses` (房产), `cars` (车辆), `teams` (配队) |
| `qq/endfield_sheet.py` | `regions` (探索), `challenges` (挑战), `ship` (帝江号), `medals` (奖章) |

Numbers of characters, places and accounts stay in Python: a house names its residents, a
team is chosen by the roster of its reader without carrying it. Pictures of houses, cars
and teams use the cache mode `event`, faces and medals `icon`, the operators of the ship
`portrait`. A picture that is missing leaves a ground with the first letter, or a hexagon
for a medal. Scenes and figures on top are named in `qq-sheet/report-sheet.js`.
Every list has a limit (constants at the top of each module) and says how many entries it
leaves out, so that the largest samples stay below 16,000 pixels and 1 MiB.

| Character picture | Source |
| --- | --- |
| 鸣潮 | `wuwa-full-*`, else the card, the portrait on a ground, or only the ground |
| 异环 | `nte-poster-*`, then the same |
| 终末地 | `endfield-full-*`, else the official half-length portrait |
| List | six cards (`wuwa-card-*`, `nte-card-*`, portraits of 终末地), 192-pixel avatars for the rest |

`portrait.js` places each figure by `crop`, `at`, or `head` and `box` in `web_art.json`;
`hero` overrides the rule. After adding a character, check that its face is clear of
the name, the level and the score.

At most two pictures are decoded at once (`assets.DECODING`). The page closes after 30
images (`a_rendering.PAGE_IMAGES`), and the next render opens a fresh one.

Event pictures are the cache mode `event`: at most 640 pixels, with references,
fingerprints and files apart from the other modes. The shared host list is
unchanged. Only this mode also accepts originals under `https://i0.hdslb.com/bfs/`,
where many banners are published, with the same address, TLS, redirect, byte and
pixel checks. Only this mode accepts a query,
and only the publisher cuts written by `sources/event_pictures.py`. Whole
pictures are requested from the same image services at 640 pixels wide.

Pictures are JPEG 4:2:0 at quality 82, 78 or 74, whichever first fits the byte
limit; a capture below 400 KB stays lossless PNG.

`python scripts/qq_samples.py --out DIR` draws samples from invented data through
the real service and renderer (`--events`, `--news`, `--now`, `--art`). The names
of the kinds select all samples of a kind. Set
`QQ_RENDER_TEST_EXECUTABLE` and `QQ_RENDER_TEST_FONT` first.

When the browser has to start, the page opens while the
event pictures are fetched, and the reply waits at most 2.5 seconds for them
instead of five. The renderer owns the opening: a reply that runs out of time
leaves it running and the next one joins it. Chromium starts with
`--disable-gpu`, because the first capture otherwise often waited
over a second. This was measured with Edge on Windows, not on the server.

The updater does not carry this page's files over from the previous release: only
the service opens the page, from its own release, and its fonts alone are over
300 files, above the updater's limit of 512 together with the site's.

## Runtime

Install the explicitly optional Python extra (`uv sync --extra qq-render`) during
deployment preparation. The locked runtime is Playwright 1.58.0. Install its
matching Chromium and OS libraries in that preparation step, never at service
runtime. Set `qq_browser_render_executable_path` only to the service's dedicated
installed Chromium, or leave empty to use that Playwright installation's default
browser. No user's Chrome/Edge profile or bundled Codex runtime is selected.

`qq_browser_render_enabled` defaults true; `qq_browser_render_dist_path` defaults
to the repository's `frontend/dist`. Configure `qq_image_font_path` to a
service-readable Noto Simplified Chinese font, obtained under its own license.
No Windows font is bundled. Real CJK glyphs of that font are checked before a render.
Missing build, font or browser produces the existing text fallback.

The renderer retains a bounded browser context with no storage state or account
token, timezone Asia/Shanghai, reduced motion and blocked service workers. Each
job unmounts the prior Vue application and mounts only the current authorized snapshot. It disposes that DOM immediately
after capture. Only the page, its built assets,
the configured font, the kept scenes and pre-sanitized public asset cache can resolve. API requests,
external navigation and unexpected resources abort; attempts at active requests
invalidate rendering. Optional missing images show placeholders; required font
or a broken layout fails readiness. The job/fingerprint marker must
match before the picture is captured.

Role guides use 46 static WuWa entries, 24 NTE entries and 36 Endfield
entries, plus source-specific overlays. A named query can match cached
roles and gear for the current binding. Only positive recommendations from
the public guides enter the rendered card. Other group members can see
these choices. Missing bindings, details or matches leave the public guide
available. No live account requests are made by this command.

On the cloud (cloud accounts enabled) the static catalog stays the base and the QQ
reply reads the website's guide caches synchronously on every request (no upstream
request, nothing cached in the process): `GuideUpdates.cached_by_id` for WuWa and
`GuideService.status`/`cached` for NTE posts. A WuWa entry shows the
catalog content unless the stored extraction has all five sections reviewed (the
website rule), plus 「库街区有新攻略帖，待核查（检查于 …）」 when the preferred new post
is not among the shown sources. A WuWa role without a catalog entry, resolved by
name through `guide_jobs.guide_roster()`, shows its stored extraction with the
header mark 「自动提炼·待校对」. NTE adds 「原帖有更新，摘要待复核」 when the post
fingerprint changed. Pages show 「攻略检查于 …」 when the time is known and the
source image count with a pointer to the website; original images are never sent.
These lines travel in the whitelisted `guide.freshness` field (`mark`, at most four
`lines` of 120 characters). Without the services (cloud accounts disabled) the
reply is exactly the static catalog reply.

The existing public asset cache has a bounded disk tier at `qq-public-assets`
beside the cloud data directory: at most 512 sanitized PNGs, 128 MiB and seven
days. It stores opaque URL/mode hashes and PNG bytes, with no URLs, account data,
credentials or uploaded file_info. Prewarming reviewed current assets during
release preparation keeps a service restart from downloading 153 medal icons in
the first reply's five-second asset budget. Memory remains capped at 256 images
and 32 MiB; network allowlists, DNS validation and source limits are unchanged.

The existing queue admits at most ten requests and runs one worker. The total
caller budget remains at most ten seconds. Cancelling an HTTP await does not free
the worker until the browser job finishes/closes its context. Shutdown drains the
queue and closes Chromium/Playwright. Cache entries include user/account/role,
all grants/snapshot fingerprints, payload/page/theme, font contents and built
component contents. Invalidation prevents results from being inserted again.
Final link/grant checks still occur after render; this alone is not an atomic
guarantee across QQ upload/send or concurrent revocation on the remote platform.

The outbound protocol remains one image with `msg_seq=1`: at most 1080 pixels wide, 16000 pixels tall,
16 million pixels and 1 MiB. Content exceeding those limits returns
the existing text explanation; it is never cropped or silently omitted. There is
one page: `render_snapshot.page` other than 1 is answered with the available range,
and the response keeps its fields `page` and `total_pages`. Upload receives up to 40 seconds
while reserving 5 seconds for the reply and remains bounded by the passive reply
deadline. Uncertain uploads are not retried and file_info is not cached.
The request passes its timeout explicitly to the QQ SDK: the SDK's default
30-second argument otherwise overrides the HTTPX client's configured timeout.
Connect/pool waits are capped at five seconds and the outer upload deadline still
covers the entire call. Files-only timing logs record numeric wire bytes,
connection, TLS, body-send and response-header wait durations. Trace metadata,
URLs, account identifiers, request bodies, credentials and file_info are never
logged. Measure upload separately from sample downloads: these share the host's
outbound bandwidth and can materially delay the request body.

The calendar receives the complete public activity snapshot, not the shortened text card.
Imported NTE pulls and community S records are separate sources and are never added
together. Neither missing history nor complete official calendar coverage is claimed.

Before deployment, measure this exact Linux Chromium/font build under the
existing systemd memory/task/CPU limits, verify its sandbox works without adding
`--no-sandbox`, and check shutdown. Windows isolated PNG evidence is not proof of
Linux resource limits, production installation or real QQ receipt.

For local browser acceptance, set `QQ_RENDER_TEST_EXECUTABLE` and
`QQ_RENDER_TEST_FONT`, build frontend, then run
`pytest -q tests/test_qq_browser_rendering.py`. Without these explicit paths,
real-browser tests skip and must not be reported as browser acceptance.


Calendar and event images enrich the complete event projection from the existing
public `news` cache only. Pictures belong to an event through an exact source
URL/post ID, or an explicitly matching version's declared `start_source`; titles
and dates never establish ownership. NTE API post links and public forum links
share their exact post ID, including the exact official
`www.tajiduo.com/bbs/index.html#/post?postId=<digits>` route; other fragments
remain rejected. Calendar/event/news titles never trigger character-catalog art. News timestamps/state/content participate in snapshot
fingerprints. No live article collection runs on a QQ
query, and absent artwork leaves the original event text intact.

The asset cache also has a mode for artwork with a 1080-pixel longest edge, which no
picture asks for since the former pages were removed; ordinary icons retain 192
pixels and official Endfield portraits 512. References and fingerprints include the mode, so a cached thumbnail cannot
replace a cover. All modes keep the same anonymous URL allowlist, pinned public
DNS/TLS connection and redirect refusal. Icons and portraits retain a 2 MiB /
4-million-pixel source limit. Artwork alone allows at most 6 MiB and 12 million
source pixels, including bounded Content-Length, chunked and unframed reads;
this admits official 3840×2160 JPEG covers while retaining bounded output.
Artwork downloads may use up to five seconds (`artwork_request_timeout`,
independently configurable); icons and portraits retain the three-second
`request_timeout` default. Every fetch is shortened to the remaining shared
prefetch deadline, still at most five seconds within the ten-second reply budget.
No retry extends that deadline. The renderer serves only already sanitized
in-memory PNGs. `render_snapshot.asset_requests` names exactly the pictures a kind may
show, and only those are prefetched. Missing and newly available image fingerprints produce
different screenshot cache keys.

Image failures preserve the record and its text; the page waits for its fallback
picture before it is measured.
