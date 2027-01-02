import test from 'node:test'
import assert from 'node:assert/strict'
import { createDashboard, percentOf, summaryFor, upcomingEvents, recentNews, readRoute } from './dashboard.js'
import { collectCalendarEvents, eventStatus } from './calendar.js'
import { dailyTasks } from './overview-data.js'

const game = { game_id: 'nte', display_name: '异环', capabilities: ['account', 'stamina', 'events'] }
test('mobile duplicate notices prefer Bilibili; a feed without a Bilibili primary keeps both different links', () => {
  const other = { game_id: 'endfield', display_name: '终末地' }
  const native = { title: '更新公告', url: 'https://community.test/1', published_at: '2026-09-16T00:00:00Z' }
  const bili = { ...native, url: 'https://t.bilibili.com/123', source: 'bilibili', published_at: '2026-09-15T00:00:00Z' }
  const snaps = {
    nte: { news: { primary_source: 'bilibili', payload: [bili] }, announcement: { payload: [native] } },
    endfield: { news: { payload: [bili] }, announcement: { payload: [native] } },
  }
  const rows = recentNews([game,other],snaps)
  assert.equal(rows.filter(r => r.gameId === 'nte').length, 1)
  assert.equal(rows.find(r => r.gameId === 'nte').source, 'bilibili')
  assert.equal(rows.filter(r => r.gameId === 'endfield').length, 2)
})
const snapshot = (payload) => ({ payload, stale: false, fetched_at: '2026-09-14T12:30:00Z' })
const deferred = () => { let resolve; const promise = new Promise((r) => { resolve = r }); return { promise, resolve } }

for (const source of ['ok', 'error', 'no_status', 'native_only', 'read_failed']) {
  test(`manual native failure reconciles with actual public source: ${source}`, async () => {
    let phase = 'initial'
    const native = '未找到版本公告，保留上次成功日历'
    const actual = 'B站官方动态第2页返回空列表'
    const d = createDashboard(api({
      refreshGame: async () => ({ results: { events: { ok: false, error: native }, stamina: { ok: false, error: '登录已失效' } } }),
      getSnapshot: async (_id, cap) => {
        if (cap !== 'events') return snapshot({})
        if (phase !== 'initial' && source === 'read_failed') throw Error('offline')
        const state = source === 'error' ? 'error' : 'ok'
        return { ...snapshot([{ name: '1.4活动' }]), poll_status: source === 'no_status' ? undefined : {
          game_id: 'nte', capability: cap, scope: source === 'native_only' ? undefined : 'public_source', state, error: state === 'error' ? actual : null,
          observed_at: phase === 'initial' ? '2026-10-05T10:00:00Z' : '2026-10-05T10:01:00Z',
        } }
      },
    }))
    await d.load(); phase = 'after'; await d.refresh('nte')
    assert.match(d.state.refreshErrors.nte, /登录已失效/)
    assert.equal(d.state.refreshErrors.nte.includes(native), !['ok', 'error'].includes(source))
    assert.equal(d.state.refreshErrors.nte.includes(actual), source === 'error')
    assert.equal(d.state.snapshots.nte.events.payload.length, 1)
  })
}

test('automatic public recovery clears persisted refresh warning without another collection', async () => {
  let calls = 0, recovered = false
  const d = createDashboard(api({
    refreshGame: async () => { calls++; return { results: { events: { ok: false, error: '未找到版本公告，保留上次成功日历' } } } },
    getSnapshot: async (_id, cap) => ({ ...snapshot(cap === 'events' ? [{ name: '1.4活动' }] : {}), poll_status: {
      game_id: 'nte', capability: cap, scope: cap === 'events' ? 'public_source' : undefined,
      state: recovered ? 'ok' : 'error', error: recovered ? null : 'B站分页失败',
      observed_at: recovered ? '2026-10-05T10:02:00Z' : '2026-10-05T10:01:00Z',
    } }),
  }))
  await d.load(); await d.refresh('nte'); assert.match(d.state.refreshErrors.nte, /B站分页失败/)
  recovered = true; await d.loadSnapshots('nte')
  assert.equal(d.state.refreshErrors.nte, ''); assert.equal(calls, 1)
})
function api(overrides = {}) {
  return { getGames: async () => [game], getStatus: async () => ({ notify: { enabled: false } }),
    getSnapshot: async (_id, cap) => snapshot(cap === 'events' ? [] : { nickname: '当前账号', current: 0, maximum: 120 }),
    refreshGame: async () => ({ results: { account: { ok: true } } }), ...overrides }
}

test('refreshing every game only reads the two manual archives and still collects community data', async () => {
  const reads = [], refreshes = []
  const archives = ['arknights', 'star_rail'].map(game_id => ({ game_id, capabilities: ['gacha'] }))
  const dashboard = createDashboard(api({
    getGames: async () => [game, ...archives],
    refreshGame: async id => { refreshes.push(id); return { results: {} } },
    getSnapshot: async (id, capability) => { reads.push([id, capability]); return snapshot({}) },
  }))
  await dashboard.load()
  reads.length = 0
  await Promise.all(dashboard.state.games.map(row => dashboard.refresh(row.game_id)))
  assert.deepEqual(refreshes, ['nte'])
  assert.deepEqual(reads.filter(([id]) => id !== 'nte'), [['arknights', 'gacha'], ['star_rail', 'gacha']])
  assert.ok(!Object.values(dashboard.state.refreshing).some(Boolean))
  dashboard.dispose()
})

test('failed snapshot reads retain last data and expose affected capability', async () => {
  let fail = false
  const d = createDashboard(api({ getSnapshot: async () => { if (fail) throw Error('offline'); return snapshot({ nickname: '旧快照' }) } }))
  await d.load(); fail = true; await d.loadSnapshots()
  assert.equal(d.state.snapshots.nte.account.payload.nickname, '旧快照')
  assert.match(d.state.readErrors.nte, /account/)
})

test('a session cancellation of a current read is a read error; a superseded read stays silent', async () => {
  let cancel = false, pending = null
  const d = createDashboard(api({ getSnapshot: async (_id, cap, { signal }) => {
    // The HTTP client's cancellation when the session is invalidated.
    if (cancel && cap === 'account') throw new DOMException('会话或角色已变化', 'AbortError')
    if (pending && cap === 'account') return new Promise((_resolve, reject) => signal.addEventListener('abort', () => reject(new DOMException('aborted', 'AbortError'))))
    return snapshot({ nickname: '旧快照' })
  } }))
  await d.load(); cancel = true; await d.loadSnapshots()
  assert.equal(d.state.snapshots.nte.account.payload.nickname, '旧快照')
  assert.match(d.state.snapshots.nte.account.readError, /读取失败/)
  assert.match(d.state.readErrors.nte, /account/)
  cancel = false; await d.loadSnapshots()
  assert.equal(d.state.readErrors.nte, '')
  pending = true
  const superseded = d.loadSnapshots()
  await new Promise(setImmediate)
  pending = null
  await Promise.all([d.loadSnapshots(), superseded])
  assert.equal(d.state.readErrors.nte, '')
  assert.equal(d.state.snapshots.nte.account.readError, undefined)
  d.dispose()
})

test('account invalidation prevents previous in-flight private snapshots reappearing', async () => {
  const pending = deferred()
  let delayed = false
  const d = createDashboard(api({ getSnapshot: async (_id, cap) => delayed && cap === 'account' ? pending.promise : snapshot({ nickname: '已保存' }) }))
  await d.load(); delayed = true
  const oldRead = d.loadSnapshots('nte')
  d.invalidateGame('nte')
  pending.resolve(snapshot({ nickname: '不应出现的旧账号' })); await oldRead
  assert.equal(d.state.snapshots.nte.account, undefined)
  assert.ok(d.state.snapshots.nte.events)
})

test('a late older read cannot overwrite a newer read', async () => {
  let delayed = false; const pending = deferred()
  const d = createDashboard(api({ getSnapshot: async (_id, cap) => delayed && cap === 'account' ? pending.promise : snapshot({ nickname: '新' }) }))
  await d.load(); delayed = true; const old = d.loadSnapshots('nte')
  delayed = false; await d.loadSnapshots('nte')
  pending.resolve(snapshot({ nickname: '旧' })); await old
  assert.equal(d.state.snapshots.nte.account.payload.nickname, '新')
})

test('automatic load reads cache only; failed manual collection reports errors after reading snapshot', async () => {
  let calls = 0
  const d = createDashboard(api({ refreshGame: async () => { calls++; return { results: { stamina: { ok: false, error: '登录已失效' } } } } }))
  await d.load(); await d.loadSnapshots(); assert.equal(calls, 0)
  await d.refresh('nte')
  assert.equal(calls, 1); assert.match(d.state.refreshErrors.nte, /登录已失效/)
  assert.equal(d.state.refreshing.nte, false)
})

test('refresh result belonging to a previous account is discarded', async () => {
  const pending = deferred()
  const d = createDashboard(api({ refreshGame: () => pending.promise }))
  await d.load(); const refresh = d.refresh('nte'); d.invalidateGame('nte')
  pending.resolve({ results: { account: { ok: false, error: '旧账号错误' } } }); await refresh
  assert.equal(d.state.refreshErrors.nte, undefined)
  assert.equal(d.state.snapshots.nte.account, undefined)
})

test('older refresh cleanup cannot clear the new account refresh indicator', async () => {
  const oldSnapshot = deferred(), newRefresh = deferred()
  let holdSnapshot = false, newAccount = false
  const d = createDashboard(api({
    getSnapshot: async (_id, cap) => holdSnapshot && cap === 'account' ? oldSnapshot.promise : snapshot({ nickname: '当前' }),
    refreshGame: async () => newAccount ? newRefresh.promise : { results: { account: { ok: true } } },
  }))
  await d.load(); holdSnapshot = true
  const old = d.refresh('nte'); await new Promise(setImmediate)
  d.invalidateGame('nte'); holdSnapshot = false; newAccount = true
  const current = d.refresh('nte')
  assert.equal(d.state.refreshing.nte, true)
  oldSnapshot.resolve(snapshot({ nickname: '旧' })); await old
  assert.equal(d.state.refreshing.nte, true)
  newRefresh.resolve({ results: { account: { ok: true } } }); await current
  assert.equal(d.state.refreshing.nte, false)
})

test('stamina summary preserves real zero and unknown denominator', () => {
  const s = summaryFor(game, { stamina: snapshot({ schema_version: 1, current: 0, maximum: null }) })
  assert.equal(s.value, 0); assert.equal(s.maximum, null); assert.equal(s.percent, null)
  const unknown = summaryFor(game, { stamina: snapshot({ schema_version: 1, current: null, maximum: 120 }) })
  assert.equal(unknown.value, null); assert.equal(unknown.percent, null)
})

test('Endfield summary shows special headhunting pity', () => {
  const endfield = { game_id: 'endfield', display_name: '终末地', capabilities: ['account', 'gacha', 'events'] }
  const gacha = snapshot({ schema_version: 1, pools: [
    { key: 'E_CharacterGachaPoolType_Standard', since_last_six: { count: 40, status: 'exact' } },
    { key: 'E_CharacterGachaPoolType_Special', since_last_six: { count: 12, status: 'lower_bound' } }] })
  const s = summaryFor(endfield, { account: snapshot({ schema_version: 1, nickname: '管理员', level: 52 }), gacha })
  assert.deepEqual([s.metric, s.value, s.pityStatus, s.percent, s.nickname], ['gacha', 12, 'lower_bound', null, '管理员'])
  assert.equal(s.fetchedAt, gacha.fetched_at)
  const legacy = summaryFor(endfield, { gacha: snapshot({ pools: gacha.payload.pools }) })
  assert.equal(legacy.value, null)
  assert.equal(summaryFor({ ...endfield, capabilities: ['account'] }, {}).metric, 'gacha')
})

test('a local archive reports its saved pull count, never a polling time or Endfield pity', () => {
  for (const game_id of ['arknights', 'star_rail']) {
    const game = { game_id, capabilities: ['gacha'], credentials_configured: true }
    const payload = { schema_version: 1, total: 125, high: 3, profiles: 2, latest: '2026-09-11 21:30:00', updated_at: '2026-09-12T13:32:00Z' }
    const read = update => summaryFor(game, { gacha: snapshot({ ...payload, ...update }) })
    const current = read({})
    assert.deepEqual([current.metric, current.value, current.fetchedAt, current.pityStatus, current.percent],
      ['archive', 125, '2026-09-12T13:32:00Z', null, null])
    const empty = read({ total: 0, profiles: 0, high: 0, latest: null, updated_at: null })
    assert.equal(empty.value, 0)
    assert.equal(empty.fetchedAt, null)
    for (const update of [{ schema_version: 2 }, { total: -1 }, { total: 0.5 }]) assert.equal(read(update).value, null)
    assert.equal(summaryFor(game).value, null)
  }
})

test('NTE legacy raw data cannot silently become a valid account or stamina summary', () => {
  const s = summaryFor(game, { account: snapshot({ nickname: '旧结构' }), stamina: snapshot({ current: 50, maximum: 100 }) })
  assert.equal(s.value, null); assert.equal(s.nickname, null)
})

test('expired and malformed events are excluded from upcoming summary without guessing dates', () => {
  const now = Date.parse('2026-09-14T12:00:00Z')
  const items = upcomingEvents([game], { nte: { events: snapshot([
    { name: '已结束', end_at: '2026-09-14T19:00:00+08:00' },
    { name: '仍进行', end_at: '2026-09-15T03:59:00+08:00' },
    { name: '未知', end_at: null },
    { name: '损坏的开始时间', start_at: 'bad', end_at: '2026-09-15T03:59:00+08:00' },
    { name: '逆序', start_at: '2026-09-20T00:00:00+08:00', end_at: '2026-09-16T00:00:00+08:00' },
  ]) } }, now)
  assert.deepEqual(items.map(e => e.name), ['仍进行'])
  assert.equal(items[0].remainingDays, 1)
})

test('news are sorted by timestamp, unsafe links omitted and duplicate sources merged', () => {
  const g = { ...game, capabilities: ['announcement', 'news'] }
  const news = recentNews([g], { nte: { announcement: snapshot([{ title: '较早', published_at: '2026-09-13T00:00:00Z', url: 'https://example.com/old' }]),
    news: snapshot([{ title: '较新', published_at: '2026-09-14T00:00:00Z', url: 'javascript:alert(1)' }, { title: '较早', url: 'https://example.com/old' }]) } })
  assert.deepEqual(news.map(n => n.title), ['较新', '较早'])
  assert.equal(news[0].url, null)
})

test('hash routes support calendar game links and fail closed on malformed locations', () => {
  assert.deepEqual(readRoute('#/calendar?game=nte'), { page: 'calendar', game: 'nte' })
  assert.deepEqual(readRoute('#/game/wuthering_waves'), { page: 'game', game: 'wuthering_waves' })
  assert.deepEqual(readRoute('#/game/wuthering_waves?tab=gacha'), { page: 'game', game: 'wuthering_waves', tab: 'gacha' })
  assert.deepEqual(readRoute('#/accounts'), { page: 'accounts', game: '' })
  assert.deepEqual(readRoute('#/game/%E0%A4'), { page: 'overview', game: '' })
})

test('collection status is loaded and cleared for a switched private account', async () => {
  const d = createDashboard(api({ getStatus: async () => ({ notify: { enabled: false }, collection: [
    { game_id: 'nte', capability: 'account', state: 'auth_expired' },
    { game_id: 'nte', capability: 'events', state: 'ok' },
  ] }) }))
  await d.load()
  assert.equal(d.state.collection[0].state, 'auth_expired')
  d.invalidateGame('nte')
  assert.deepEqual(d.state.collection.map(row => row.capability), ['events'])
})

test('snapshot collection status replaces older status but cannot be rolled back by a status response', async () => {
  const d = createDashboard(api({ getStatus: async () => ({ collection: [{ game_id: 'nte', capability: 'account', state: 'error', last_attempt_at: '2026-09-14T12:00:00Z' }] }),
    getSnapshot: async (_id, cap) => ({ ...snapshot({ nickname: '当前' }), poll_status: { game_id: 'nte', capability: cap, state: 'ok', last_attempt_at: '2026-09-14T12:01:00Z' } }),
  }))
  await d.load(); await d.loadStatus()
  assert.equal(d.state.collection.find(row => row.capability === 'account').state, 'ok')
})

test('expected unavailable manual refresh is shown as source state without a fault banner', async () => {
  const d = createDashboard(api({ refreshGame: async () => ({ results: { account: { ok: false, error: '客户端未运行', error_kind: 'offline' } } }) }))
  await d.load(); await d.refresh('nte')
  assert.equal(d.state.refreshErrors.nte, '')
})

test('a newer observation of cleared collection state replaces older failures', async () => {
  let cleared = false
  const d = createDashboard(api({ getStatus: async () => ({ collection: [{ game_id: 'nte', capability: 'account',
    state: cleared ? 'never' : 'auth_expired', last_attempt_at: cleared ? null : '2026-09-14T12:00:00Z',
    observed_at: cleared ? '2026-09-14T12:03:00Z' : '2026-09-14T12:02:00Z' }] }),
  }))
  await d.load(); cleared = true; await d.loadStatus()
  assert.equal(d.state.collection[0].state, 'never')
})

test('late older observations cannot roll back a newer cleared status', async () => {
  let old = false
  const d = createDashboard(api({ getStatus: async () => ({ collection: [{ game_id: 'nte', capability: 'account',
    state: old ? 'error' : 'never', last_attempt_at: old ? '2026-09-14T12:00:00Z' : null,
    observed_at: old ? '2026-09-14T12:02:00Z' : '2026-09-14T12:03:00Z' }] }),
  }))
  await d.load(); old = true; await d.loadStatus()
  assert.equal(d.state.collection[0].state, 'never')
})
test('overview events agree with the calendar on date-only starts and stale source rows', () => {
  const now = Date.parse('2026-09-15T00:00:00+08:00')
  const snapshots = { nte: { events: snapshot([
    { name: '次日开放', start_date: '2026-09-16', end_at: '2026-09-20T03:59:00+08:00' },
    { name: '社区补充', end_at: '2026-09-18T03:59:00+08:00', source_stale: true },
  ]) } }
  const overview = upcomingEvents([game], snapshots, now)
  assert.deepEqual(overview.map(e => [e.name, e.upcoming, e.stale]), [['社区补充', false, true], ['次日开放', true, false]])
  const calendar = collectCalendarEvents([game], snapshots)
  assert.deepEqual(calendar.map(e => [e.name, eventStatus(e, now) === '未开始', e.stale]), [['次日开放', true, false], ['社区补充', false, true]])
})

test('percentOf takes numbers or numeric text and refuses unknown or non-positive totals', () => {
  assert.equal(percentOf(3, 12), 25)
  assert.equal(percentOf('3', '12'), 25)
  assert.equal(percentOf(15, 10), 100)
  assert.equal(percentOf(0, 10), 0)
  for (const [current, total] of [[null, 10], [5, 0], [5, null], [-1, 10], ['', 10], ['abc', 10], [true, 10], [5, Infinity]]) {
    assert.equal(percentOf(current, total), null, `${current} / ${total}`)
  }
})


test('overview deadlines retain date-only final days and expand phases like the calendar', () => {
  const now = Date.parse('2026-10-20T12:00:00+08:00')
  const day = { name: '日期截止', start_date: '2026-10-19', end_date: '2026-10-21', end_precision: 'day' }
  const phase = { name: '分阶段', phases: [{ start_date: '2026-10-19', end_date: '2026-10-21', end_precision: 'day' }] }
  const snapshots = { nte: { events: snapshot([day, day, phase, { name: '常驻', start_date: '2026-10-01', permanent: true, end_precision: 'permanent' }]) } }
  const items = upcomingEvents([game], snapshots, now)
  assert.deepEqual(items.map(item => item.name), ['日期截止', '分阶段 · 阶段 1'])
  assert.equal(items[0].endTime, Date.parse('2026-10-21T00:00:00+08:00'))
  assert.equal(items[0].endBoundary, Date.parse('2026-10-22T00:00:00+08:00'))
  assert.equal(upcomingEvents([game], snapshots, Date.parse('2026-10-21T23:59:00+08:00')).length, 2)
  assert.equal(upcomingEvents([game], snapshots, Date.parse('2026-10-22T00:00:00+08:00')).length, 0)
  const precise = { nte: { events: snapshot([{ name: '准确截止', end_at: '2026-10-20T12:01:00+08:00' }, { name: '未知截止' }]) } }
  assert.equal(upcomingEvents([game], precise, now).length, 1)
  assert.equal(upcomingEvents([game], precise, now + 60000).length, 0)
})


test('a pending capability does not hide successful reads and a failure preserves its previous value', async () => {
  const pending = deferred()
  let delay = false, fail = false
  const d = createDashboard(api({ getSnapshot: async (_id, cap) => {
    if (cap === 'events' && delay) return pending.promise
    if (cap === 'events' && fail) throw Error('unavailable')
    return snapshot(cap === 'events' ? ['retained'] : { current: delay ? 20 : 10 })
  } }))
  await d.load()
  delay = true
  const reading = d.loadSnapshots()
  await new Promise(setImmediate)
  assert.equal(d.state.snapshots.nte.stamina.payload.current, 20)
  assert.deepEqual(d.state.snapshots.nte.events.payload, ['retained'])
  pending.resolve(snapshot(['new'])); await reading
  delay = false; fail = true
  await d.loadSnapshots()
  assert.deepEqual(d.state.snapshots.nte.events.payload, ['new'])
  assert.match(d.state.readErrors.nte, /events/)
  d.dispose()
})

test('initial successful capabilities appear before a pending peer and disposal cancels that read', async () => {
  const pending = deferred(), signals = []
  const d = createDashboard(api({ getSnapshot: async (_id, cap, options) => {
    signals.push(options.signal)
    return cap === 'events' ? pending.promise : snapshot({ current: 10 })
  } }))
  const loading = d.load()
  await new Promise(setImmediate)
  assert.equal(d.state.loading, true)
  assert.equal(d.state.snapshots.nte.stamina.payload.current, 10)
  d.dispose()
  assert.ok(signals.every(signal => signal.aborted))
  pending.resolve(snapshot(['late'])); await loading
  assert.equal(d.state.snapshots.nte.events, undefined)
  assert.equal(d.state.snapshots.nte.stamina.payload.current, 10)
})


test('retained completion follows the failed capability and recovers after a successful reread', async () => {
  const games = [
    { game_id: 'wuthering_waves', display_name: '鸣潮', capabilities: ['progress', 'stamina', 'events'] },
    { game_id: 'nte', display_name: '异环', capabilities: ['stamina', 'events'] },
  ]
  const now = Date.parse('2026-10-20T12:00:00+08:00')
  let fail = false
  const d = createDashboard(api({
    getGames: async () => games,
    getSnapshot: async (id, cap) => {
      if (fail && (id === 'wuthering_waves' && cap === 'progress' || id === 'nte' && cap === 'events')) throw Error('unavailable')
      const payload = cap === 'progress' ? [{ name: '活跃度', cur: 100, total: 100 }]
        : cap === 'stamina' ? { schema_version: 1, daily_activity: 100, current: 20, maximum: 100 } : []
      // Read after today's 04:00 reset: NTE's daily value is for the current cycle.
      return { payload, stale: false, state: 'ok', fetched_at: '2026-10-20T10:00:00+08:00' }
    },
  }))
  await d.load()
  assert.ok(dailyTasks(games, d.state.snapshots, now).every(task => task.done))
  fail = true; await d.loadSnapshots()
  const tasks = dailyTasks(games, d.state.snapshots, now)
  const retained = tasks.find(task => task.gameId === 'wuthering_waves')
  const fresh = tasks.find(task => task.gameId === 'nte')
  assert.deepEqual([retained.current, retained.done, retained.pending], [100, false, true])
  assert.deepEqual([fresh.current, fresh.done, fresh.pending], [100, true, false])
  assert.match(d.state.snapshots.wuthering_waves.progress.readError, /读取失败/)
  assert.equal(d.state.snapshots.wuthering_waves.stamina.readError, undefined)
  assert.equal(d.state.snapshots.nte.stamina.readError, undefined)
  assert.match(d.state.snapshots.nte.events.readError, /读取失败/)
  fail = false; await d.loadSnapshots()
  assert.equal(d.state.snapshots.wuthering_waves.progress.readError, undefined)
  assert.equal(d.state.snapshots.nte.events.readError, undefined)
  assert.ok(dailyTasks(games, d.state.snapshots, now).every(task => task.done && !task.pending))
  d.dispose()
})
