import { archiveCovers, archiveIcons } from '../../archive-games.js'
import manifest from '../../../../src/game_assistant/web_art.json' with { type: 'json' }
import test from 'node:test'
import assert from 'node:assert/strict'
import { button, openApp, text, until } from '../test-utils/app.js'
import { createDemo } from '../test-utils/demo.js'
import { createFakeCloud } from '../test-utils/fake-cloud.js'
import { loadWeb, mount, settle } from '../test-utils/mount.js'
import { gameOf, GAMES } from './games.js'
import { faceArt, faceCandidates, heroArt, heroCandidates, isLocalArt } from './art.js'
import { parseRoute } from './router.js'

const archives = [['arknights', '明日方舟'], ['star_rail', '崩坏：星穹铁道']]
function withoutGrants() {
  const cloud = createFakeCloud({ accounts: [], snapshots: {} })
  for (const [id] of archives) cloud.routes[`GET /api/draw-archive/${id}/profiles`] = () => ({ profiles: [] })
  return cloud
}

test('draw archives have their own links and artwork, outside game grants and the public calendar', () => {
  for (const [id, name] of archives) {
    assert.equal(gameOf(id)?.display_name, name)
    assert.ok(!GAMES.some(game => game.game_id === id))
    assert.equal(parseRoute('#/game/' + id).game, id)
    assert.equal(parseRoute('#/calendar?game=' + id).game, '')
    assert.equal(faceArt(id), `/api/art/scene-face-${id}.webp`)
    assert.equal(heroArt(id), `/api/art/scene-${id}.webp`)
    assert.equal(manifest.scenes[id].url, archiveCovers[id])
    assert.equal(manifest.scenes[`face-${id}`].url, archiveIcons[id])
    assert.deepEqual(faceCandidates(id), [faceArt(id), archiveIcons[id], gameOf(id).icon])
    assert.deepEqual(heroCandidates(id), [heroArt(id), archiveCovers[id]])
    assert.ok([gameOf(id).icon, faceArt(id), heroArt(id)].every(isLocalArt))
  }
  for (const { game_id: id } of GAMES) {
    assert.deepEqual(faceCandidates(id), [faceArt(id)])
    assert.deepEqual(heroCandidates(id), [heroArt(id)])
  }
  assert.deepEqual(heroCandidates('https://example.com'), [])
  assert.deepEqual(faceCandidates('constructor'), [])
  assert.ok(!isLocalArt('/game-icons/other.svg') && !isLocalArt('/game-icons/../api/accounts'))
})

test('the development server offers read-only examples without pretending to save records or log in', async () => {
  const cloud = createDemo()
  for (const [id] of archives) {
    const base = '/api/draw-archive/' + id + '/'
    assert.deepEqual(await cloud.handle('GET', base + 'profiles'), { status: 200, body: { profiles: [] } })
    for (const action of ['connection', 'preview', 'import', 'delete', 'plan']) {
      const { status, body } = await cloud.handle('POST', base + action, {})
      assert.equal(status, 422)
      assert.match(body.detail, /仅供查看/)
    }
  }
})

test('archive badges try cached art, official icon, bundled mark, then text', async t => {
  const { Badge } = await loadWeb("export { default as Badge } from '@/components/LineBadge.vue'")
  for (const [game] of archives) {
    const badge = mount(t, Badge, { game })
    for (const expected of [faceArt(game), archiveIcons[game], gameOf(game).icon]) {
      const image = badge.querySelector('img')
      assert.equal(image?.getAttribute('src'), expected)
      assert.equal(image.getAttribute('referrerpolicy'), 'no-referrer')
      image.dispatchEvent(new Event('error'))
      await settle()
    }
    assert.equal(badge.querySelector('img'), null)
    assert.equal(text(badge), gameOf(game).mark)
  }
})

test('the welcome page opens archives directly and a login bookmark cannot grant one', async t => {
  const { visit } = await openApp(t, { cloud: withoutGrants() })
  await until(() => document.getElementById('welcome'))
  for (const [id] of archives) assert.ok(document.querySelector(`#main a[href="#/game/${id}"]`))
  visit('#/accounts?login=arknights')
  await until(() => document.querySelector('#main h1')?.textContent === '账号')
  assert.equal(document.querySelector('#login-title'), null)
})

test('a QQ ticket cannot open a game login form for an archive', async t => {
  const cloud = withoutGrants()
  cloud.tickets['archive-link'] = { game: 'star_rail' }
  await openApp(t, { hash: '#/qq-login/archive-link', cloud })
  await until(() => document.querySelector('#qq-login-title'))
  assert.equal(text(document.querySelector('#qq-login-title')), '链接没有打开')
  assert.equal(document.querySelector('form'), null)
})

test('an archive bookmark only needs the site session, even after switching games or refreshing', async t => {
  const { visit, cloud } = await openApp(t, { hash: '#/game/arknights?tab=records', cloud: withoutGrants() })
  const side = await until(() => document.querySelector('[data-slot=side-bar]'))
  for (const [id, name] of archives) {
    if (id === 'star_rail') visit('#/game/star_rail?tab=import')
    await settle()
    assert.equal(document.title, name + ' · 游戏管家')
    assert.equal(document.documentElement.dataset.page, id)
    const entry = side.querySelector(`a[href="#/game/${id}"]`)
    assert.equal(entry.getAttribute('aria-current'), 'page')
    assert.equal(entry.querySelector('img').getAttribute('src'), faceArt(id))
    assert.doesNotMatch(text(entry), /授权|体力/)
    const main = document.getElementById('main')
    await until(() => main.querySelector('h1')?.textContent.includes(name))
    assert.equal(button('添加授权', main), undefined)
    const reads = () => cloud.requests.filter(request => request === `GET /api/draw-archive/${id}/profiles`).length
    await until(() => reads() === 1, 'the first profile list')
    await settle()
    button('更新显示', side).click()
    await settle()
    assert.equal(reads(), 2, 'refresh reads the active archive again')
  }
  assert.deepEqual(cloud.requests.filter(request => /\/api\/(public\/games|accounts\/[^/]+\/roles)/.test(request)), [])
})

test('a signed-out archive visitor sees site login and reads no archive', async t => {
  const { cloud } = await openApp(t, { hash: '#/game/star_rail', cloud: createFakeCloud({ user: null }) })
  await until(() => button('登录'))
  assert.equal(location.hash, '#/game/star_rail')
  assert.ok(!cloud.requests.some(request => request.includes('/api/draw-archive/')))
})

test('refresh from the phone toolbar keeps a manual entry in progress', async t => {
  const { cloud } = await openApp(t, { hash: '#/game/arknights?tab=import', cloud: withoutGrants() })
  const main = await until(() => document.getElementById('main'))
  const manual = await until(() => button('截图与补录', main))
  manual.click()
  const field = await until(() => main.querySelector('[aria-label="逐抽记录"]'))
  field.value = '2026-01-02 19:00:00 6 银灰'
  field.dispatchEvent(new Event('input', { bubbles: true }))
  await settle()
  button('更新显示', main).click()
  await settle()
  assert.match(text(main), /已保留编辑中的内容/)
  assert.equal(main.querySelector('[aria-label="逐抽记录"]').value, '2026-01-02 19:00:00 6 银灰')
  // The second request only verifies the owner. No draft is sent or replaced.
  assert.deepEqual(cloud.requests.filter(request => request.includes('/api/draw-archive/')), Array(2).fill('GET /api/draw-archive/arknights/profiles'))
})

test('one phone menu opens both archives and tracks the active one', async t => {
  await openApp(t, { cloud: withoutGrants() })
  const nav = await until(() => document.querySelector('nav[aria-label=主导航]'))
  const menu = button('档案', nav)
  assert.ok(menu)
  menu.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerType: 'mouse' }))
  menu.dispatchEvent(new MouseEvent('click', { bubbles: true }))
  await until(() => document.querySelector('[role=menuitem]'))
  const items = [...document.querySelectorAll('[role=menuitem]')]
  assert.deepEqual(items.map(item => text(item)), archives.map(([, name]) => name))
  items[1].dispatchEvent(new PointerEvent('pointerup', { bubbles: true, button: 0 }))
  items[1].click()
  await until(() => location.hash.startsWith('#/game/star_rail') && menu.getAttribute('aria-current') === 'page')
})

test('search reaches archive tabs without any game grant', async t => {
  await openApp(t, { cloud: withoutGrants() })
  await until(() => document.querySelector('[data-slot=side-bar]'))
  document.dispatchEvent(new KeyboardEvent('keydown', { key: 'k', ctrlKey: true, bubbles: true }))
  const field = await until(() => document.querySelector('[role=dialog] input'))
  for (const [query, result] of [['明日方舟逐抽', '逐抽明细明日方舟'], ['星铁攒抽', '攒抽规划崩坏：星穹铁道']]) {
    field.value = query
    field.dispatchEvent(new Event('input', { bubbles: true }))
    await settle()
    assert.deepEqual([...document.querySelectorAll('[role=option]')].map(item => text(item)), [result])
  }
  document.querySelector('[role=option]').click()
  await until(() => location.hash === '#/game/star_rail?tab=plan')
})
