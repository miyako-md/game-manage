import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { ART, eventPictures, eventStandIn, faceArt, heroArt, newest, newestFull, nteArt, sceneArt, tintOf, wuwaArt } from './art.js'

const manifest = JSON.parse(readFileSync(new URL('../../../../src/game_assistant/web_art.json', import.meta.url)))

test('a character without an official picture gives none, so that the smaller one is shown', () => {
  assert.equal(wuwaArt('安娜'), ART + 'wuwa-card-anna.webp')
  assert.equal(wuwaArt('散华', 'scene'), '', 'not everyone has a painting')
  assert.equal(wuwaArt('没有的角色'), ''); assert.equal(wuwaArt(undefined), ''); assert.equal(nteArt('海月'), ''); assert.equal(nteArt('伊洛伊'), ART + 'nte-card-yi.webp')
  assert.equal(nteArt('法蒂娅'), nteArt('法帝娅'), 'the other spelling')
  assert.equal(wuwaArt('漂泊者'), '', 'the sex of the protagonist is not guessed'); assert.equal(wuwaArt('漂泊者-女-衍射'), ART + 'wuwa-card-rover2.webp')
  assert.equal(tintOf(null), tintOf('没有的属性'))
})

test('every game has a head and a face, and the head of 鸣潮 is its newest character', () => {
  for (const game of ['wuthering_waves', 'nte', 'endfield']) { assert.match(heroArt(game), /scene-/); assert.match(faceArt(game), /scene-face-/) }
  assert.ok(manifest.wuwa.roles[newest].full); assert.equal(newestFull, ART + `wuwa-full-${manifest.wuwa.roles[newest].id}.webp`)
  assert.equal(sceneArt('nothing'), '')
})

test('a banner shows the character it names or the game itself, never another character', () => {
  const event = (name, gameId = 'wuthering_waves', category = '') => ({ name, gameId, category })
  assert.equal(eventStandIn(event('角色活动唤取：安娜')), wuwaArt('安娜', 'scene'))
  assert.equal(eventStandIn(event('角色活动唤取「椿」')), wuwaArt('椿', 'scene'))
  assert.equal(eventStandIn(event('用心收集贝币的活动唤取')), heroArt('wuthering_waves'), 'an ordinary word is not the character 心')
  assert.equal(eventStandIn(event('还没有图的新角色唤取')), heroArt('wuthering_waves'))
  assert.equal(eventStandIn(event('特许寻访「某人」', 'endfield')), heroArt('endfield'))
  assert.equal(eventStandIn(event('娜娜莉限定棋盘', 'nte')), nteArt('娜娜莉', 'poster'))
  const first = eventStandIn(event('潮汐任务')); assert.match(first, /^\/api\/art\//); assert.equal(eventStandIn(event('潮汐任务')), first)
  assert.equal(eventStandIn({ gameId: 'unknown' }), '')
})

test('an event shows its own picture first, smaller where the publisher offers that, and never the cover of a version notice', () => {
  const cover = 'https://bbs-upload.tajiduo.com/version.jpeg', own = 'https://bbs-upload.tajiduo.com/board.jpeg', part = own + '?imageMogr2/cut/400x84x640x1174/format/webp'
  const event = { gameId: 'nte', name: '限时活动甲', image_urls: [cover] }, snapshots = { nte: { events: { payload: [event], artwork_sources: [] } } }
  assert.deepEqual(eventPictures({ ...event, own_images: [own] }, snapshots).slice(0, 2), [own + '?imageMogr2/thumbnail/1280x/format/webp', own])
  assert.equal(eventPictures({ ...event, own_images: [part] }, snapshots)[0], part, 'a part of a picture is asked for as it is')
  assert.equal(eventPictures({ ...event, own_images: ['https://i0.hdslb.com/bfs/new_dyn/a.jpg'] })[0], 'https://i0.hdslb.com/bfs/new_dyn/a.jpg@1280w.webp')
  assert.equal(eventPictures({ ...event, own_images: ['/api/art/scene-nte.webp'] })[0], '/api/art/scene-nte.webp')
  assert.equal(eventPictures({ ...event, own_images: 'broken' }, snapshots)[0], eventStandIn(event))
  assert.ok(!eventPictures(event, snapshots).includes(cover)); assert.equal(eventPictures(event, snapshots)[0], eventStandIn(event))
  assert.deepEqual(eventPictures({ gameId: 'unknown', name: '甲', image_urls: [cover] }), [cover], 'a game without pictures here keeps what its source gave')
})

test('events without a picture of their own do not share a stand-in while there are places left', () => {
  const rows = Array.from({ length: 10 }, (_, index) => ({ name: `活动${index}` })), snapshots = { wuthering_waves: { events: { payload: [...rows, rows[0]] } } }
  const first = rows.map(row => eventPictures({ ...row, gameId: 'wuthering_waves' }, snapshots)[0])
  assert.equal(new Set(first).size, 10); assert.ok(first.every(url => url.includes('scene-wuwa-place-')))
  const more = { wuthering_waves: { events: { payload: [...rows, { name: '又一个' }] } } }
  assert.match(eventPictures({ gameId: 'wuthering_waves', name: '又一个' }, more)[0], /scene-wuwa-place-/)
  assert.equal(eventPictures({ gameId: 'wuthering_waves', name: '沉溺', aliases: ['沉溺', '安娜'], category: '角色活动唤取' }, more)[0], wuwaArt('安娜', 'scene'), 'a banner shows whom it gives')
})
