import test from 'node:test'
import assert from 'node:assert/strict'
import { loadWeb, mount } from '../test-utils/mount.js'
import { nextTick } from 'vue'

const { EventPoster } = await loadWeb(`export { default as EventPoster } from '@/components/EventPoster.vue'`)
const now = new Date(2026, 11, 23, 15, 16).getTime(), at = time => new Date(time).toISOString(), hour = 3600000, OWN = 'https://bbs-upload.tajiduo.com/strip.jpeg'
const show = (t, event, start, end) => mount(t, EventPoster, { event: { gameId: 'nte', name: '活动', start_at: start == null ? undefined : at(start), ...event }, now, start, end })
const tag = (t, ...rest) => { show(t, ...rest); return document.body.lastElementChild.querySelector('.rounded-full').textContent }

test('the corner says what the schedule says, without hours the source never gave', t => {
  const started = now - 48 * hour, midnight = days => new Date(2026, 11, 23 + days).getTime()
  assert.equal(tag(t, { end_date: '2026-12-23', end_precision: 'day' }, started, midnight(1)), '今天截止')
  assert.equal(tag(t, { end_date: '2026-12-26', end_precision: 'day' }, started, midnight(4)), '剩 3 天')
  assert.equal(tag(t, { end_at: at(now + 5 * hour + 20 * 60000), end_precision: 'minute' }, started, now + 5 * hour + 20 * 60000), '剩 5 小时 20 分')
  assert.equal(tag(t, { end_at: at(now + 100 * hour), end_precision: 'estimated' }, started, now + 100 * hour), '预计剩 4 天')
  assert.equal(tag(t, { end_at: at(now + 100 * hour) }, undefined, now + 100 * hour), '剩 4 天')
})

test('what has no countdown keeps its words', t => {
  const started = now - 48 * hour
  assert.equal(tag(t, { permanent: true }, started), '永久开放')
  assert.equal(tag(t, {}, started), '截止未公布')
  assert.equal(tag(t, { end_precision: 'version_end', end_text: '版本更新维护前' }, started), '截止未公布')
  assert.equal(tag(t, { end_at: at(now - hour) }, started, now - hour), '已结束')
  assert.equal(tag(t, { end_at: at(now + 200 * hour) }, now + 73 * hour, now + 200 * hour), '3 天后开始')
})

test('a wide picture of the event is shown whole, a stand-in fills the frame', async t => {
  const size = (element, width, height) => { for (const [key, value] of Object.entries({ offsetWidth: width, offsetHeight: height, clientWidth: width, clientHeight: height })) Object.defineProperty(element, key, { configurable: true, value }) }
  const observers = [], real = globalThis.ResizeObserver, own = window.ResizeObserver
  class Observer { constructor(call) { this.call = call } observe(element) { observers.push(() => this.call([{ target: element, contentRect: { width: 320, height: 180 } }])) } unobserve() {} disconnect() {} }
  globalThis.ResizeObserver = window.ResizeObserver = Observer; t.after(() => { globalThis.ResizeObserver = real; window.ResizeObserver = own })
  const load = async (event, width, height, big) => {
    mount(t, EventPoster, { event: { gameId: 'nte', name: '活动', start_at: at(now - hour), ...event }, now, start: now - hour, big }); const root = document.body.lastElementChild; size(root.querySelector('.bg-muted'), 320, 180)
    await nextTick(); observers.splice(0).forEach(run => run())
    const image = root.querySelector('img'); Object.defineProperty(image, 'naturalWidth', { value: width }); Object.defineProperty(image, 'naturalHeight', { value: height }); image.dispatchEvent(new window.Event('load')); await nextTick()
    return [...root.querySelector('.bg-muted').querySelectorAll('img')].map(item => item.className.includes('object-contain') ? 'whole' : item.className.includes('blur') ? 'blurred' : 'filled')
  }
  assert.deepEqual(await load({ own_images: [OWN] }, 1650, 300), ['blurred', 'whole'])
  assert.deepEqual(await load({ own_images: [OWN] }, 1920, 1080), ['filled'])
  assert.deepEqual(await load({}, 1512, 400), ['filled'])
  assert.deepEqual(await load({ own_images: [OWN] }, 150, 48), ['blurred', 'whole'], 'small posters keep even a small picture')
  assert.deepEqual(await load({ own_images: [OWN] }, 150, 48, true), ['filled'])
  assert.match(document.body.lastElementChild.querySelector('img').getAttribute('src'), /^\/api\/art\//)
})
