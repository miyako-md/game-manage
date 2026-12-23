import { byText, loadWeb, mount } from '../../test-utils/mount.js'
import test from 'node:test'
import assert from 'node:assert/strict'
import { createFakeCloud } from '../../test-utils/fake-cloud.js'
import { fakeEndfield } from '../../test-utils/fake-endfield.js'

// The tab by itself, inside the workspace and the game it reads from.
const { Page, configureHttpClient } = await loadWeb(`
  import { defineComponent, h, onMounted } from 'vue'
  import { createWorkspace, provideWorkspace } from '@/app/workspace.js'
  import { provideGame } from '@/game/use-game.js'
  import NewsTab from '@/game/endfield/NewsTab.vue'
  export { configureHttpClient } from '@/../http-client.js'
  const Game = defineComponent({ setup() { provideGame('endfield'); return () => h(NewsTab) } })
  export const Page = defineComponent({ setup() { const workspace = provideWorkspace(createWorkspace()); onMounted(workspace.enter); return () => workspace.state.user ? h(Game) : null } })
`)
const now = Date.now(), PUBLIC = 'GET /api/public/endfield/public', REFRESH = 'POST /api/admin/endfield/public/refresh'
async function open(t, change = () => {}, user) {
  const cloud = createFakeCloud({ now, games: fakeEndfield(now), ...(user && { user }) })
  change(cloud)
  localStorage.clear(); configureHttpClient({ mode: 'cloud' }); history.replaceState(null, '', '/next.html#/game/endfield?tab=news')
  t.mock.method(globalThis, 'fetch', (path, init) => cloud.respond(path, init))
  return { page: mount(t, Page), cloud }
}
async function until(check) { for (let i = 0; i < 300; i++) { if (check()) return; await new Promise(resolve => setTimeout(resolve, 10)) } throw new Error('Timed out: ' + document.body.textContent.slice(0, 400)) }

test('notices of the official site join those of the collection; a failed refresh keeps them', async t => {
  const { page, cloud } = await open(t)
  await until(() => /官网示例公告/.test(page.textContent) && /版本更新维护说明/.test(page.textContent))
  cloud.routes[REFRESH] = 503
  const refresh = () => byText(page, 'button', '刷新资讯')
  await until(() => !refresh().disabled); refresh().click()
  await until(() => /采集失败，显示上次的内容/.test(page.textContent))
  assert.match(page.textContent, /官网示例公告/)
  assert.equal(cloud.requests.filter(request => request === 'POST /api/admin/endfield/public/refresh').length, 1)
})

test('readers without administration rights cannot refresh; a site that fails leaves the other sources', async t => {
  const { page } = await open(t, cloud => { cloud.routes[PUBLIC] = 503 }, { user_id: 'user-1', is_admin: false })
  await until(() => /官网公告读取失败/.test(page.textContent) && /版本更新维护说明/.test(page.textContent))
  assert.equal(byText(page, 'button', '刷新资讯'), undefined)
})

test('the three newest are cards, the others a list; a wide picture opens the article once, a long one stays in its text', async t => {
  const row = (index, extra) => ({ id: `p${index}`, title: `第${index}条示例`, summary: `摘要${index}`, body: '正文。', url: `https://example.invalid/p/${index}`, published_at: new Date(now - index * 3600000).toISOString(), source: 'bilibili', source_name: 'B站官号', content_status: 'full', images: [], ...extra })
  const wide = 'https://example.invalid/wide.png', long = 'https://example.invalid/long.png', second = 'https://example.invalid/second.png'
  const { page } = await open(t, cloud => { cloud.routes[PUBLIC] = 503; cloud.feeds.endfield.news = [row(1, { images: [wide, second], tags: [] }), row(2, { images: [long] }), ...[3, 4, 5].map(index => row(index))] })
  await until(() => /第5条示例/.test(page.textContent))
  const entry = index => [...page.querySelectorAll('button')].find(button => button.textContent.includes(`第${index}条示例`))
  assert.deepEqual([1, 2, 3, 4, 5].map(index => !!entry(index).closest('li')), [false, false, false, true, true])
  assert.match(entry(1).textContent, /摘要1/); assert.doesNotMatch(entry(4).textContent, /摘要4/)
  assert.ok([3, 4].every(index => entry(index).querySelector('img').getAttribute('src').startsWith('/api/art/')), 'a picture of the game stands in')
  const sheet = () => document.querySelector('[role=dialog]'), pictures = () => [...sheet().querySelectorAll('img')].map(image => image.getAttribute('src'))
  entry(1).click(); await until(sheet)
  assert.deepEqual(pictures(), [wide, second])
  sheet().querySelector('[data-slot=sheet-close]').click(); await until(() => !sheet())
  entry(2).click(); await until(() => sheet() && pictures().includes(long))
  const image = sheet().querySelector('img')
  Object.defineProperties(image, { naturalWidth: { value: 800 }, naturalHeight: { value: 5000 } }); image.dispatchEvent(new Event('load'))
  await until(() => pictures()[0] !== long)
  assert.match(pictures()[0], /^\/api\/art\//); assert.deepEqual(pictures().slice(1), [long])
})
