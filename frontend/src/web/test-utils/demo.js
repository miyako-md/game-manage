import { createFakeCloud } from './fake-cloud.js'
import { fakeEndfield } from './fake-endfield.js'
import { fakeNte } from './fake-nte.js'
import { fakeWuwa } from './fake-wuwa.js'
/** The data of the demo server: everything the pages can show at once. */
export function createDemo() {
  const now = Date.now()
  return createFakeCloud({ now, games: [...fakeWuwa(now), ...fakeNte(now), ...fakeEndfield(now)] })
}
