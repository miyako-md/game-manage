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
