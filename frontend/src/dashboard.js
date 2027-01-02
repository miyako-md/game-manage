import { archiveCovers, archives } from './archive-games.js'
import { reactive } from 'vue'
import { DAY_MS, collectCalendarEvents, eventGeometry, parseBeijingTime, safeUrl } from './calendar.js'
import { capabilityLabel } from './cloud-display.js'

const PUBLIC_CAPS = new Set(['events', 'announcement', 'news', 'teams'])
const GAME_STYLE = {
  wuthering_waves: { mark: '鸣', icon: '/game-icons/wuthering_waves-mark.svg', iconLight: '/game-icons/wuthering_waves-mark-light.svg', color: 'var(--game-wuwa)', vivid: 'var(--game-wuwa-vivid)', vivid2: 'var(--game-wuwa-2)', tone: 'var(--game-wuwa-tone)', english: 'WUTHERING WAVES', resource: '结晶波片' },
  nte: { mark: '异', icon: '/game-icons/nte-mark.svg', iconLight: '/game-icons/nte-mark-light.svg', color: 'var(--game-nte)', vivid: 'var(--game-nte-vivid)', vivid2: 'var(--game-nte-2)', tone: 'var(--game-nte-tone)', english: 'NEVERNESS TO EVERNESS', resource: '本性像素' },
  endfield: { mark: '终', icon: '/game-icons/endfield-mark.svg', iconLight: '/game-icons/endfield-mark-light.svg', color: 'var(--game-endfield)', vivid: 'var(--game-endfield-vivid)', vivid2: 'var(--game-endfield-2)', tone: 'var(--game-endfield-tone)', english: 'ARKNIGHTS: ENDFIELD', resource: '理智' },
  ...Object.fromEntries(Object.entries(archives).map(([id, { mark, icon, resource, english, high, action }]) => {
    const line = '--game-' + id.replace('_', '-')
    return [id, {
      mark, icon, resource, english,
      color: 'var(' + line + ')', vivid: 'var(' + line + '-vivid)', vivid2: 'var(' + line + '-2)', tone: 'var(' + line + '-tone)',
      archive: { rarity: high + '★', action, cover: archiveCovers[id] },
    }]
  })),
}
// Versioned private payloads: an old snapshot shape is shown as missing, never misread.
const VERSIONED_GAMES = new Set(['nte', 'endfield'])
export const ENDFIELD_SPECIAL_POOL = 'E_CharacterGachaPoolType_Special'
// Colours are theme variables (style.css): `color` is the ink step that reads as text by day and by night,
// `tone` the pale panel behind it, `vivid` the line for bars and single-series charts, and `vivid2` the
// validated slot the game takes when several games share one chart.
export const gameStyle = (id) => GAME_STYLE[id] || { mark: '游', color: 'var(--text-muted)', vivid: 'var(--accent-fill)', vivid2: 'var(--chart-7)', tone: 'var(--control-track)', english: 'MY GAME', resource: '体力' }
// The custom properties a .game-theme block reads (style.css).
export const gameVars = (id) => { const style = gameStyle(id); return { '--game-accent': style.color, '--game-vivid': style.vivid, '--game-vivid-2': style.vivid2, '--game-tone': style.tone } }
export const finiteValue = (value) => typeof value === 'number' && Number.isFinite(value) ? value : null
// Numbers, or numeric strings (some sources send stats as text); anything else is unknown.
const numberOf = (value) => typeof value === 'number' || (typeof value === 'string' && value.trim() !== '') ? finiteValue(Number(value)) : null
/** How far `current` is towards `total`, 0–100; null unless both are known and `total` is positive. */
export function percentOf(current, total) {
  const done = numberOf(current), whole = numberOf(total)
  return done != null && done >= 0 && whole != null && whole > 0 ? Math.min(100, (done / whole) * 100) : null
}
export function formatTime(value, options = {}) {
  const ts = typeof value === 'number' ? value : parseBeijingTime(value)
  if (ts == null || !Number.isFinite(ts)) return '未提供'
  return new Intl.DateTimeFormat('zh-CN', {
    timeZone: 'Asia/Shanghai', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23', ...options,
  }).format(new Date(ts))
}
// The archive snapshot describes the most recently edited profile. A background
// read may be newer than the actual import and must never change its timestamp.
export function archiveSummary(snapshot) {
  const data = snapshot?.payload?.schema_version === 1 ? snapshot.payload : null
  const count = value => Number.isSafeInteger(value) && value >= 0 ? value : null
  const total = count(data?.total), high = count(data?.high)
  return {
    metric: 'archive', value: total, profiles: count(data?.profiles),
    high: total != null && high != null && high <= total ? high : null,
    latest: typeof data?.latest === 'string' && parseBeijingTime(data.latest) != null ? data.latest.slice(0, 16).replace('T', ' ') : null,
    fetchedAt: parseBeijingTime(data?.updated_at) != null ? data.updated_at : null,
    stale: !!snapshot?.stale, hasStamina: false, pityStatus: null, percent: null, maximum: null,
  }
}
export function summaryFor(game, snapshots = {}) {
  if (gameStyle(game.game_id).archive) return archiveSummary(snapshots.gacha)
  const validPayload = (cap) => {
    const p = snapshots[cap]?.payload
    if (!p || typeof p !== 'object' || Array.isArray(p)) return null
    if (VERSIONED_GAMES.has(game.game_id) && !PUBLIC_CAPS.has(cap) && p.schema_version !== 1) return null
    return p
  }
  const account = validPayload('account')
  const stamina = validPayload('stamina')
  const hasStamina = game.capabilities.includes('stamina')
  // Games without stamina show headhunting pity instead.
  const metric = hasStamina ? 'stamina' : 'gacha'
  const pity = metric === 'gacha' ? validPayload('gacha')?.pools?.find?.(pool => pool?.key === ENDFIELD_SPECIAL_POOL)?.since_last_six : null
  const value = finiteValue(metric === 'stamina' ? stamina?.current : pity?.count)
  const maximum = finiteValue(stamina?.maximum)
  const primary = snapshots[metric] || snapshots.account
  return {
    nickname: account?.nickname || null, level: finiteValue(account?.level), hasStamina, metric,
    pityStatus: pity?.status || null,
    value, maximum, percent: metric === 'stamina' ? percentOf(value, maximum) : null,
    expectedFullAt: stamina?.expected_full_at || null,
    fetchedAt: primary?.fetched_at || null, stale: !!primary?.stale,
  }
}

export function upcomingEvents(games, snapshots, now = Date.now()) {
  return collectCalendarEvents(games, snapshots).flatMap(event => {
    const geometry = eventGeometry(event, { start: now, end: now + DAY_MS })
    if (geometry.kind === 'invalid' || geometry.end == null || geometry.end <= now) return []
    // Date-only deadlines belong to the stated day; geometry.end includes that
    // whole day and is used only to decide whether the event has ended.
    const endTime = parseBeijingTime(event.end_at || event.end_date)
    return [{ ...event, endTime, endBoundary: geometry.end,
      remainingDays: Math.ceil((geometry.end - now) / DAY_MS), upcoming: geometry.start != null && geometry.start > now }]
  }).sort((a, b) => a.endTime - b.endTime)
}

export function recentNews(games, snapshots) {
  const rows = games.flatMap(game => {
    const primary = ['nte', 'wuthering_waves', 'endfield'].includes(game.game_id) && snapshots[game.game_id]?.news?.primary_source === 'bilibili'
    return (primary ? ['news', 'announcement'] : ['announcement', 'news']).flatMap(cap => {
    const snap = snapshots[game.game_id]?.[cap]
    if (!Array.isArray(snap?.payload)) return []
    return snap.payload.filter(row => row && typeof row.title === 'string').map(row => ({ ...row,
      gameName: game.display_name, gameId: game.game_id, capability: cap, primary, stale: !!snap.stale || !!row.source_stale,
      url: safeUrl(row.url), publishedTime: parseBeijingTime(row.published_at) || 0 }))
  })})
  const selected = new Map()
  for (const row of rows) {
    const key = `${row.gameId}:${row.primary ? row.title.normalize('NFKC').replace(/[^\p{L}\p{N}]/gu, '') : row.url || row.title}`
    const previous = selected.get(key)
    const priority = item => item.primary && item.source === 'bilibili' ? 1 : 0
    if (!previous || priority(row) > priority(previous) || (priority(row) === priority(previous) && row.publishedTime > previous.publishedTime)) selected.set(key, row)
  }
  // Only configured mobile community supplements move behind primary notices.
  const supplement = row => row.primary && row.source !== 'bilibili' ? 1 : 0
  return [...selected.values()].sort((a, b) => supplement(a) - supplement(b) || b.publishedTime - a.publishedTime)
}

export function calendarHash(game, eventKey) {
  const params = new URLSearchParams()
  if (game && game !== 'all') params.set('game', game)
  if (eventKey) params.set('event', eventKey)
  return '#/calendar' + (params.size ? '?' + params : '')
}

export function readRoute(hash) {
  try {
    const url = new URL((hash || '').replace(/^#/, '') || '/', 'http://local')
    if (url.pathname === '/calendar') {
      const eventKey = url.searchParams.get('event')
      return { page: 'calendar', game: url.searchParams.get('game') || '', ...(eventKey ? { eventKey } : {}) }
    }
    if (url.pathname === '/accounts') return { page: 'accounts', game: '' }
    // ?tab= opens one tab of the game page (search jumps there); without it the page opens on its first tab.
    if (url.pathname.startsWith('/game/')) { const tab = url.searchParams.get('tab'); return { page: 'game', game: decodeURIComponent(url.pathname.slice(6)), ...(tab ? { tab } : {}) } }
  } catch { /* A malformed bookmark returns to the overview. */ }
  return { page: 'overview', game: '' }
}

export function createDashboard(api) {
  const state = reactive({ games: [], snapshots: {}, notify: null, accounts: {}, collection: [], readErrors: {}, refreshErrors: {}, refreshing: {},
    loading: false, loadError: '', serviceError: '', loadedAt: null })
  const requests = new Map(), epochs = new Map(), refreshResults = new Map(), reads = new Map()
  let catalogRequest = 0, statusRequest = 0, disposed = false

  function renderRefreshErrors(id) {
    const failed = Object.entries(refreshResults.get(id) || {}).filter(([, r]) => r?.ok !== true && !['offline', 'unconfigured', 'account_changed'].includes(r?.error_kind))
    state.refreshErrors[id] = failed.map(([cap, r]) => `${capabilityLabel(cap)}：${r?.error || '更新失败'}`).join('；')
  }

  function reconcileRefreshErrors(id, status) {
    const results = refreshResults.get(id), cap = status?.capability
    if (!results || !['news', 'events'].includes(cap) || status.scope !== 'public_source' || !results[cap] || results[cap].ok === true) return
    if (!['ok', 'error', 'auth_expired'].includes(status.state)) return
    results[cap] = { ok: status.state === 'ok', error: status.error, error_kind: status.error_kind }
    renderRefreshErrors(id)
  }

  function mergeCollection(rows) {
    if (!Array.isArray(rows)) return
    const merged = new Map(state.collection.map(row => [`${row.game_id}:${row.capability}`, row]))
    for (const row of rows) {
      if (!row?.game_id || !row?.capability) continue
      const key = `${row.game_id}:${row.capability}`, previous = merged.get(key)
      const observed = parseBeijingTime(row.observed_at), previousObserved = parseBeijingTime(previous?.observed_at)
      const latest = observed != null ? previousObserved == null || observed >= previousObserved
        : previousObserved == null && (parseBeijingTime(row.last_attempt_at) || 0) >= (parseBeijingTime(previous?.last_attempt_at) || 0)
      if (!previous || latest) merged.set(key, row)
    }
    state.collection = [...merged.values()]
  }

  async function loadStatus() {
    const request = ++statusRequest
    const results = await Promise.allSettled([api.getStatus(), api.getAuthStatus ? api.getAuthStatus() : Promise.resolve(null)])
    if (disposed || request !== statusRequest) return
    if (results[0].status === 'fulfilled') { state.notify = results[0].value?.notify || null; mergeCollection(results[0].value?.collection); state.serviceError = '' }
    else state.serviceError = '服务状态读取失败，请检查后端连接。'
    if (results[1].status === 'fulfilled' && results[1].value) state.accounts = results[1].value.accounts || {}
  }

  async function loadSnapshots(gameId) {
    const selected = gameId ? state.games.filter(g => g.game_id === gameId) : [...state.games]
    await Promise.all(selected.map(async game => {
      const id = game.game_id, request = (requests.get(id) || 0) + 1
      requests.set(id, request)
      reads.get(id)?.abort()
      const controller = new AbortController()
      reads.set(id, controller)
      const current = () => !disposed && request === requests.get(id)
      const failed = []
      await Promise.all(game.capabilities.map(async cap => {
        try {
          const value = await api.getSnapshot(id, cap, { signal: controller.signal })
          if (!current()) return
          if (!value || !('payload' in value)) throw new Error('invalid snapshot')
          state.snapshots[id] = { ...(state.snapshots[id] || {}), [cap]: value }
          if (value.poll_status) {
            mergeCollection([value.poll_status])
            reconcileRefreshErrors(id, state.collection.find(row => row.game_id === id && row.capability === cap))
          }
        } catch (error) {
          // Only this read's own abort (superseded or disposed) is silent. The HTTP
          // client cancels a still-current read with an AbortError too when the
          // session is invalidated, and that read did fail.
          if (current() && !(error?.name === 'AbortError' && controller.signal.aborted)) {
            failed.push(cap)
            const retained = state.snapshots[id]?.[cap]
            if (retained) state.snapshots[id] = { ...state.snapshots[id], [cap]: { ...retained, readError: '快照读取失败，保留已有数据。' } }
          }
        }
      }))
      if (!current()) return
      reads.delete(id)
      state.readErrors[id] = failed.length ? `快照读取失败（${failed.join('、')}），保留已有数据。` : ''
    }))
    if (!disposed) state.loadedAt = Date.now()
  }

  async function load() {
    const request = ++catalogRequest
    state.loading = true
    const status = loadStatus()
    try {
      const games = await api.getGames()
      if (disposed || request !== catalogRequest) return
      if (!Array.isArray(games)) throw Error('invalid catalog')
      state.games = games
      state.loadError = ''
      await loadSnapshots()
    } catch {
      if (!disposed && request === catalogRequest) state.loadError = '无法连接游戏数据服务，请确认后端已启动后重试。'
    } finally {
      await status
      if (!disposed && request === catalogRequest) state.loading = false
    }
  }

  function invalidateGame(id) {
    reads.get(id)?.abort(); reads.delete(id)
    statusRequest += 1
    epochs.set(id, (epochs.get(id) || 0) + 1)
    requests.set(id, (requests.get(id) || 0) + 1)
    state.snapshots[id] = Object.fromEntries(Object.entries(state.snapshots[id] || {}).filter(([cap]) => PUBLIC_CAPS.has(cap)))
    state.collection = state.collection.filter(row => row.game_id !== id || PUBLIC_CAPS.has(row.capability))
    delete state.readErrors[id]; delete state.refreshErrors[id]; delete state.accounts[id]
    refreshResults.delete(id)
    state.refreshing[id] = false
  }

  async function refresh(id) {
    if (state.refreshing[id]) return
    const epoch = epochs.get(id) || 0
    state.refreshing[id] = true
    try {
      // Imported archives only need the snapshot read in finally.
      if (gameStyle(id).archive) return
      const result = await api.refreshGame(id)
      if (disposed || epoch !== (epochs.get(id) || 0)) return
      refreshResults.set(id, { ...(result?.results || {}) })
      renderRefreshErrors(id)
    } catch {
      if (!disposed && epoch === (epochs.get(id) || 0)) {
        refreshResults.delete(id)
        state.refreshErrors[id] = '刷新请求失败，请检查连接后重试。'
      }
    } finally {
      if (!disposed && epoch === (epochs.get(id) || 0)) {
        await loadSnapshots(id)
        if (!disposed && epoch === (epochs.get(id) || 0)) state.refreshing[id] = false
      }
    }
  }

  return { state, load, loadSnapshots, loadStatus, refresh, invalidateGame, dispose() { disposed = true; for (const controller of reads.values()) controller.abort(); reads.clear() } }
}
