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

test('an own picture keeps its subject in every frame; one too small for it gives way to the stand-in', async t => {
  const size = (element, width, height) => { for (const [key, value] of Object.entries({ offsetWidth: width, offsetHeight: height, clientWidth: width, clientHeight: height })) Object.defineProperty(element, key, { configurable: true, value }) }
  const observers = [], real = globalThis.ResizeObserver, own = window.ResizeObserver
  let frame = [320, 180]
  class Observer { constructor(call) { this.call = call } observe(element) { observers.push(() => this.call([{ target: element, contentRect: { width: frame[0], height: frame[1] } }])) } unobserve() {} disconnect() {} }
  globalThis.ResizeObserver = window.ResizeObserver = Observer; t.after(() => { globalThis.ResizeObserver = real; window.ResizeObserver = own })
  const load = async (event, width, height, room = [320, 180]) => {
    frame = room; show(t, event, now - hour); const root = document.body.lastElementChild, box = root.querySelector('[data-look]'); size(box, ...room)
    await nextTick(); observers.splice(0).forEach(run => run())
    const image = root.querySelector('img'); Object.defineProperty(image, 'naturalWidth', { value: width }); Object.defineProperty(image, 'naturalHeight', { value: height }); image.dispatchEvent(new window.Event('load')); await nextTick()
    return [box.dataset.look, box.querySelectorAll('img').length, [...box.querySelectorAll('img')].at(-1).getAttribute('src').startsWith(OWN) ? 'own' : 'stand-in']
  }
  assert.deepEqual(await load({ own_images: [OWN] }, 1920, 1080), ['fill', 1, 'own'])
  assert.deepEqual(await load({ own_images: [OWN] }, 1650, 300), ['flat', 2, 'own'])
  assert.deepEqual(await load({ own_images: [OWN] }, 450, 84), ['flat', 2, 'own'])
  assert.deepEqual(await load({ own_images: [OWN] }, 264, 84), ['whole', 2, 'own'])
  assert.deepEqual(await load({ own_images: [OWN] }, 450, 84, [640, 360]), ['coarse', 1, 'stand-in'], 'the large poster')
  assert.deepEqual(await load({ own_images: [OWN] }, 1650, 300, [640, 360]), ['flat', 2, 'own'])
  assert.deepEqual(await load({}, 1512, 400), ['fill', 1, 'stand-in'])
})
