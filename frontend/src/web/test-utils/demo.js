import { createFakeCloud } from './fake-cloud.js'
import { fakeEndfield } from './fake-endfield.js'
import { fakeNte } from './fake-nte.js'
import { fakeWuwa } from './fake-wuwa.js'
/** The data of the demo server: everything the pages can show at once. */
export function createDemo() {
  const now = Date.now()
  const cloud = createFakeCloud({ now, games: [...fakeWuwa(now), ...fakeNte(now), ...fakeEndfield(now)] })
  // Offer the same read-only sample as a new website account. The Vite demo
  // does not own a grant store and must never simulate a successful sign-in.
  for (const game of ['arknights', 'star_rail']) {
    const base = '/api/draw-archive/' + game + '/'
    cloud.routes['GET ' + base + 'profiles'] = { profiles: [] }
    for (const action of ['connection', 'preview', 'import', 'plan', 'delete']) {
      cloud.routes['POST ' + base + action] = { status: 422, body: { detail: '开发演示仅供查看，请在抽卡统计页点「查看演示」' } }
    }
  }
  return cloud
}
