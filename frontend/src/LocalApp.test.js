import test from 'node:test'
import assert from 'node:assert/strict'
import { Window } from 'happy-dom'
import { loadVue, mount, nodes, content, choose, flushAsyncComponents } from './test-utils/vue.js'
import { configureHttpClient } from './http-client.js'

const App = await loadVue(new URL('./LocalApp.vue', import.meta.url))
const NOW = Date.parse('2025-12-31T16:30:00Z')
const event = name => ({ name, category: '官方活动', start_at: '2025-12-20T12:00:00+08:00', end_at: '2026-01-20T12:00:00+08:00', source_url: 'https://example.com/fixture' })
const GAMES = [['wuthering_waves', '鸣潮'], ['nte', '异环']].map(([game_id, display_name]) => ({ game_id, display_name, capabilities: ['account', 'stamina', 'events', 'news'], credentials_configured: true }))
async function open(t, hash, width = 1440, games = GAMES) {
  const browser = new Window({ url: 'http://127.0.0.1/' + hash, width, height: 900 }), before = { window: globalThis.window, document: globalThis.document }
  Object.assign(globalThis, { window: browser, document: browser.document })
  configureHttpClient({ mode: 'local' })
  t.mock.timers.enable({ apis: ['Date', 'setInterval'], now: NOW })
  const calls = []
  t.mock.method(globalThis, 'fetch', async path => {
    calls.push(path)
    const [, , , game, , cap] = path.split('/'), snapshot = payload => ({ state: 'ok', fetched_at: '2025-12-31T16:00:00Z', payload })
    const data = path === '/api/games' ? games : path === '/api/sources/bilibili' ? { sources: [], login: { configured: false } }
      : path.endsWith('/profiles') ? { profiles: [] } : cap === 'account' ? snapshot({ nickname: `${game}角色`, level: 60 }) : cap === 'events' ? snapshot([event(`${game}活动`)]) : cap ? snapshot(null) : {}
    return new Response(JSON.stringify(data))
  })
  const root = mount(t, App); nodes(root, 'main')[0].focus = () => {}
  // After mount(), whose own hook takes the page down while the window is still there.
  t.after(() => { Object.assign(globalThis, before); browser.happyDOM.abort() })
  for (let i = 0; i < 4; i++) await flushAsyncComponents()
  return { root, calls, browser }
}
const link = (root, href) => nodes(root, 'nav').flatMap(node => nodes(node, 'a')).find(node => node.props.href === href)

test('the local archive opens the requested tab without a community page or a Bilibili poll', async t => {
  const games = [{ game_id: 'arknights', display_name: '明日方舟', capabilities: ['gacha'], credentials_configured: true },
    { game_id: 'star_rail', display_name: '崩坏：星穹铁道', capabilities: ['gacha'], credentials_configured: true }]
  const { root, calls, browser } = await open(t, '#/game/star_rail?tab=import', 390, games)
  const main = nodes(root, 'main')[0]
  for (const game of games)
    assert.equal(link(root,'#/game/'+game.game_id).props['aria-label'],game.display_name)
  assert.equal(link(root, '#/game/star_rail').props['aria-current'], 'page')
  const selected = () => nodes(main, 'button').filter(n => n.props['aria-pressed'] === true).map(content)
  assert.ok(selected().includes('导入与备份'), selected().join(', '))
  assert.doesNotMatch(content(main), /未登录|刷新数据|B站官方动态/)
  assert.ok(!calls.includes('/api/sources/bilibili'))
  browser.location.hash = '#/game/arknights'
  browser.dispatchEvent(new browser.Event('hashchange'))
  await flushAsyncComponents()
  assert.equal(link(root, '#/game/arknights').props['aria-current'], 'page')
  assert.ok(selected().includes('抽卡统计'), selected().join(', '))
})

test('archive-only games stay in navigation without becoming calendar sources', async t => {
  const archive = { game_id: 'arknights', display_name: '明日方舟', capabilities: ['gacha'], credentials_configured: true }
  const { root } = await open(t, '#/calendar', 1440, [...GAMES, archive])
  const options = nodes(root, 'ul').find(n => n.props.role === 'listbox' && n.props['aria-label'] === '筛选游戏')
  assert.ok(link(root, '#/game/arknights'))
  assert.match(content(options), /鸣潮.*异环/)
  assert.doesNotMatch(content(options), /明日方舟/)
})

test('a calendar address for an archive-only game shows every game, like the website', async t => {
  const archive = { game_id: 'arknights', display_name: '明日方舟', capabilities: ['gacha'], credentials_configured: true }
  const { root } = await open(t, '#/calendar?game=arknights', 1440, [...GAMES, archive])
  await flushAsyncComponents()
  assert.match(content(root), /nte活动/)
  assert.match(content(root), /wuthering_waves活动/)
})

test('the local page shows its games, follows the address and reads local routes only', async t => {
  const { root, calls, browser } = await open(t, '')
  const go = async hash => { browser.location.hash = hash; browser.dispatchEvent(new browser.Event('hashchange')); await flushAsyncComponents(); await flushAsyncComponents() }
  assert.equal(link(root, '#/').props['aria-current'], 'page')
  assert.match(content(root), /鸣潮/); assert.match(content(root), /异环/)
  assert.match(content(nodes(root, 'span').find(node => node.props.class === 'topbar-date')), /1月1日/, 'the date in Beijing, not in the zone of the browser')
  await go('#/calendar?game=nte')
  assert.match(content(root), /nte活动/); assert.doesNotMatch(content(root), /wuthering_waves活动/)
  choose(root, '筛选游戏', 'wuthering_waves'); await flushAsyncComponents()
  assert.match(content(root), /wuthering_waves活动/)
  await go('#/game/nte')
  assert.match(content(root), /nte角色 · Lv\.60/)
  assert.equal(link(root, '#/game/nte').props['aria-current'], 'page')
  await go('#/accounts')
  assert.match(content(root), /社区账号.*凭据在本机加密保存/)
  assert.ok(calls.length && calls.every(path => !/^\/api\/(identity|accounts|public|admin|qq)(\/|$)/.test(path)), calls.join(' '))
})

test('on a phone the drawer opens with the focus in it, and Escape gives it back', async t => {
  const { root, browser } = await open(t, '#/game/nte', 390)
  const toggle = nodes(root, 'button').find(node => String(node.props.class || '').split(/\s+/).includes('nav-menu-toggle')), aside = nodes(root, 'aside')[0]
  let focused = ''
  const at = name => ({ focus() { focused = name } })
  aside.querySelector = () => at('first'); aside.querySelectorAll = () => [at('first'), at('last')]; Object.assign(toggle, at('toggle')); Object.assign(nodes(root, 'main')[0], at('main'))
  await toggle.props.onClick(); await flushAsyncComponents()
  assert.deepEqual([toggle.props['aria-expanded'], focused], [true, 'first'])
  browser.dispatchEvent(new browser.KeyboardEvent('keydown', { key: 'Escape' })); await flushAsyncComponents()
  assert.deepEqual([toggle.props['aria-expanded'], focused], [false, 'toggle'])
})
