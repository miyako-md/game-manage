import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { ART, eventStandIn, faceArt, heroArt, newest, newestFull, nteArt, sceneArt, tintOf, wuwaArt } from './art.js'

const manifest = JSON.parse(readFileSync(new URL('../../../../src/game_assistant/web_art.json', import.meta.url)))

test('a character without an official picture gives none, so that the smaller one is shown', () => {
  assert.equal(wuwaArt('安娜'), ART + 'wuwa-card-anna.webp')
  assert.equal(wuwaArt('散华', 'scene'), '', 'not everyone has a painting')
  assert.equal(wuwaArt('没有的角色'), ''); assert.equal(wuwaArt(undefined), ''); assert.equal(nteArt('伊洛伊'), '')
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
