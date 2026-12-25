import test from 'node:test'
import assert from 'node:assert/strict'
import { button, click, invalidateSession, openPanel, submit, text, turn, type } from '../../test-utils/panels.js'

const LOGIN = '/api/admin/bilibili-source/login', QR = { session_id: 'qr-1', state: 'waiting_scan', qr_image: 'data:image/png;base64,FAKE', qr_expires_in: 180 }
/** The grant's row, opened. `given` answers what a test stages, by "METHOD last/part". */
async function grant(t, given = {}) {
  const panel = await openPanel(t, 'BilibiliGrant', (method, path, body) => {
    const key = `${method} ${path.slice(LOGIN.length + 1)}`, value = given[key]
    if (value !== undefined) return typeof value === 'function' ? value(body) : value
    if (key === 'GET status') return { configured: false }
    if (key === 'POST sessions') return body.mode === 'qr' ? QR : { session_id: 'cookie-1', state: 'ready' }
    if (method === 'DELETE') return { state: 'cancelled' }
    assert.fail('unexpected ' + key)
  })
  await click('B 站公共来源授权，更换授权', panel.page)
  return panel
}
const field = () => document.getElementById('bili-sessdata')

test('SESSDATA has left the page before the request is answered, and goes only into its body', async t => {
  let answer
  const { page, asked, calls } = await grant(t, { 'POST sessions/cookie-1/cookie': () => new Promise(resolve => { answer = resolve }) })
  assert.deepEqual([field().type, field().autocomplete, page.querySelectorAll('input').length], ['password', 'off', 1])
  await type('bili-sessdata', ' SAMPLE-SECRET '); await submit('bili-sessdata')
  assert.equal(field().value, '')
  assert.deepEqual(asked('POST', '/sessions').map(call => call.body), [{ mode: 'cookie' }])
  const [sent] = asked('POST', '/cookie')
  assert.deepEqual([sent.body, sent.token], [{ sessdata: 'SAMPLE-SECRET' }, 'token'])
  assert.ok(calls.every(call => !call.path.includes('SAMPLE')))
  answer({ state: 'complete', account: { configured: true, nickname: '来源账号' } }); await turn()
  assert.match(text(page), /当前账号：来源账号.*授权已加密保存/)
  assert.doesNotMatch(page.innerHTML, /SAMPLE-SECRET/)
})

test('a refused SESSDATA is forgotten and the account that was there stays', async t => {
  const { page } = await grant(t, { 'GET status': { configured: true, nickname: '原来源账号' }, 'POST sessions/cookie-1/cookie': { status: 400, body: { detail: '原授权已保留', error_code: 'INVALID_CREDENTIALS', state: 'failed' } } })
  await type('bili-sessdata', 'SAMPLE-BAD'); await submit('bili-sessdata')
  assert.equal(field().value, '')
  assert.match(text(page), /原来源账号.*原授权已保留/)
})

test('a first status that comes late does not hide the grant that was saved meanwhile', async t => {
  let first, reads = 0
  const { page } = await grant(t, {
    'GET status': () => ++reads === 1 ? new Promise(resolve => { first = resolve }) : { configured: true, nickname: '新来源账号' },
    'POST sessions/cookie-1/cookie': { state: 'complete', account: { configured: true, nickname: '新来源账号' } },
  })
  await type('bili-sessdata', 'SAMPLE-NEW'); await submit('bili-sessdata')
  first({ configured: false }); await turn()
  assert.match(text(page), /当前账号：新来源账号/); assert.doesNotMatch(text(page), /还没有配置/)
  await click('刷新状态', page)
  assert.equal(reads, 2); assert.match(text(page), /当前账号：新来源账号/)
})

test('after a lost answer the result can be looked up without sending the secret again', async t => {
  let checks = 0
  const { page, asked } = await grant(t, {
    'POST sessions/cookie-1/cookie': () => { throw new TypeError('Failed to fetch') },
    'GET sessions/cookie-1': () => ++checks === 1 ? { state: 'verifying' } : { state: 'complete', account: { configured: true, nickname: '已保存的账号' } },
  })
  await type('bili-sessdata', 'SAMPLE-UNSURE'); await submit('bili-sessdata')
  assert.match(text(page), /连接中断，授权结果尚未确认/)
  await click('检查结果', page); await click('检查结果', page)
  assert.equal(asked('POST', '/cookie').length, 1)
  assert.equal(field().value, '')
  assert.match(text(page), /当前账号：已保存的账号/)
})

test('a grant that cannot be read is unknown, not missing', async t => {
  const { page } = await grant(t, { 'GET status': { configured: false, state: 'storage_error' } })
  assert.match(text(page), /读取授权失败，无法确认是否已配置/); assert.doesNotMatch(text(page), /还没有配置/)
})

test('a status that can no longer be read takes back that nothing is configured', async t => {
  let reads = 0
  const { page } = await grant(t, { 'GET status': () => { if (++reads > 1) throw new TypeError('Failed to fetch'); return { configured: false } } })
  assert.match(text(page), /还没有配置/)
  await click('刷新状态', page)
  assert.match(text(page), /还没有确认授权状态/); assert.doesNotMatch(text(page), /还没有配置/)
})

test('a code is made only when asked for, can be given up, and forgets a typed secret', async t => {
  t.mock.timers.enable({ apis: ['setTimeout'] })
  const { page, asked } = await grant(t)
  assert.equal(asked('POST', '/sessions').length, 0)
  await type('bili-sessdata', 'SAMPLE-TYPED')
  await click('改用扫码', page)
  assert.deepEqual(asked('POST', '/sessions').map(call => [call.body, call.token]), [[{ mode: 'qr' }, 'token']])
  assert.deepEqual([page.querySelectorAll('img').length, page.querySelectorAll('input').length], [1, 0])
  await click('取消', page)
  assert.equal(page.querySelector('img'), null)
  assert.equal(asked('DELETE', '/sessions/qr-1').length, 1)
  await click('改用 SESSDATA', page)
  assert.equal(field().value, '')
})

test('a lost connection stops looking at the code until the reader asks', async t => {
  t.mock.timers.enable({ apis: ['setTimeout'] })
  const { page, asked } = await grant(t, { 'POST sessions/qr-1/qr/poll': () => { throw new TypeError('Failed to fetch') }, 'GET sessions/qr-1': { state: 'complete', account: { configured: true } } })
  await click('改用扫码', page)
  t.mock.timers.tick(3000); await turn(); t.mock.timers.tick(9000); await turn()
  assert.equal(asked('POST', '/poll').length, 1)
  await click('检查结果', page)
  assert.match(text(page), /授权已加密保存/)
})

test('the end of the site session clears the secret and drops a code that arrives after it', async t => {
  t.mock.timers.enable({ apis: ['setTimeout'] })
  let answer
  const { page, asked } = await grant(t, { 'GET status': { configured: true, nickname: '来源账号' }, 'POST sessions': () => new Promise(resolve => { answer = resolve }) })
  await type('bili-sessdata', 'SAMPLE-TYPED'); invalidateSession(); await turn()
  assert.equal(field().value, ''); assert.doesNotMatch(text(page), /来源账号，/)
  await click('改用扫码', page); invalidateSession(); answer(QR); await turn()
  t.mock.timers.tick(10000); await turn()
  assert.equal(page.querySelector('img'), null); assert.equal(asked('POST', '/poll').length, 0)
})

const SOURCE = { game_id: 'wuthering_waves', uid: '123', queue_state: 'idle', status: 'idle', pages: 0, failures: 0, history_complete: false, total: 12, article_count: 4 }
/** The collection's row, opened, with one source; `refresh` answers a request for new posts and may change the source. */
async function collection(t, refresh) {
  const server = { row: { ...SOURCE } }
  const panel = await openPanel(t, 'BilibiliCollection', method => method === 'POST' ? refresh(server) : { sources: [server.row] })
  await click('B 站动态采集，详情', panel.page)
  return { ...panel, server, reads: () => panel.asked('GET', '/status').length }
}

test('a collection is asked for once and then only watched, for ten minutes at most', async t => {
  t.mock.timers.enable({ apis: ['setTimeout', 'Date'], now: Date.now() })
  const { page, asked, server, reads } = await collection(t, server => { server.row = { ...SOURCE, queue_state: 'queued' }; return { state: 'queued' } })
  assert.equal(asked('POST', '/refresh').length, 0)
  await click('回补 60 天', page)
  assert.deepEqual(asked('POST', '/refresh').map(call => [call.path, call.body, call.token]), [['/api/admin/bilibili-source/wuthering_waves/refresh', { backfill: true }, 'token']])
  assert.equal(button('采集新动态', page).disabled, true)
  server.row = { ...SOURCE, queue_state: 'cooldown', status: 'ok', last_success: '2026-10-14T12:00:00+00:00', pages: 2, history_complete: true, next_retry: Date.now() / 1000 + 30 }
  t.mock.timers.tick(2500); await turn()
  assert.match(text(page), /采集完成.*读取 2 页/); assert.equal(button('回补 60 天', page).disabled, true)
  t.mock.timers.tick(3600000); await turn()
  const before = reads()
  t.mock.timers.tick(3600000); await turn()
  assert.equal(reads(), before); assert.match(text(page), /已停止自动刷新/)
  assert.equal(asked('POST', '/refresh').length, 1)
})

test('a collection that fails says so and keeps the counts', async t => {
  t.mock.timers.enable({ apis: ['setTimeout'] })
  const { page } = await collection(t, server => { server.row = { ...SOURCE, status: 'error', queue_state: 'backoff', failures: 1, http_status: 412, next_retry: Date.now() / 1000 + 120 }; return { state: 'queued' } })
  await click('采集新动态', page)
  assert.match(text(page), /采集失败，已有记录保留/)
  assert.match(text(page), /已收录公告 4 条.*保存 12 条.*连续失败 1 次.*HTTP 412/)
})

test('a refused collection names the reason it knows and the time to try again', async t => {
  const { page, asked } = await collection(t, server => {
    server.row = { ...SOURCE, status: 'error', queue_state: 'backoff', failures: 1, http_status: 502, next_retry: Date.parse('2026-10-17T12:34:00+08:00') / 1000 }
    return { status: 409, body: { detail: 'source_backoff' } }
  })
  await click('采集新动态', page)
  assert.match(text(page), /来源暂时不可用，请到可重试的时间再试/); assert.doesNotMatch(text(page), /频繁|限流|429/)
  await click('检查状态', page)
  assert.match(text(page), /已收录公告 4 条，10\/17 12:34 可以重试/)
  assert.equal(button('采集新动态', page).disabled, true)
  assert.equal(asked('POST', '/refresh').length, 1)
})

test('a source that is busy keeps what was shown', async t => {
  const { page } = await collection(t, () => ({ status: 409, body: { detail: 'source_busy' } }))
  await click('采集新动态', page)
  assert.match(text(page), /正在同步或排队/); assert.match(text(page), /来源 UID 123/)
})

test('the end of the site session drops a late status and stops the watch', async t => {
  t.mock.timers.enable({ apis: ['setTimeout'] })
  let answer
  const { page, calls } = await openPanel(t, 'BilibiliCollection', () => new Promise(resolve => { answer = resolve }))
  invalidateSession(); answer({ sources: [SOURCE] }); await turn()
  assert.doesNotMatch(text(page), /鸣潮/)
  t.mock.timers.tick(100000); await turn()
  assert.equal(calls.length, 1)
})
