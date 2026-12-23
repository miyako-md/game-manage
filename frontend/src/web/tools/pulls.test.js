import test from 'node:test'
import assert from 'node:assert/strict'
import { ROW, cardsOf, figuresOf, leftOf, luckOf, roundOf } from './pulls.js'
import { fakeArchive } from '../test-utils/fake-wuwa.js'
import { fakeLedger, fakeNte } from '../test-utils/fake-nte.js'
import { fakeEndfield } from '../test-utils/fake-endfield.js'
import { gachaPools, poolCategories } from '../../endfield-gacha-summary.js'
import * as wuwa from '../game/wuwa/pulls.js'
import * as nte from '../game/nte/pulls.js'
import { communityView } from '../game/nte/model.js'
import { loadWeb } from '../test-utils/mount.js'

const endfield = await loadWeb(`export { rounds, topPulls } from '@/game/endfield/pulls.js'; export { artOf } from '@/game/endfield/art.js'`)

const NOW = Date.parse('2026-12-23T12:00:00+08:00'), RULES = { limited: { hard: 80 }, standard: { hard: 80 }, weapon: { hard: 40 } }

test('what is left needs a count and a limit above it; an unknown is never a zero', () => {
  assert.deepEqual([leftOf(34, 80), leftOf(0, 40), leftOf(80, 80), leftOf(null, 80), leftOf(12, null)], [46, 40, null, null, null])
  assert.deepEqual(figuresOf({ count: 34, cap: 80, average: 40, total: 212 }), [['最多还要', 46, '抽'], ['已有记录平均', 40, '抽']])
  assert.deepEqual(figuresOf({ count: null, cap: 80, average: null, total: 3 }), [['记录到', 3, '抽']])
})

test('a pull is early or late against its own pool, and a known minimum is never early', () => {
  assert.deepEqual([[35, 80], [36, 80], [62, 80], [23, 90], [69, 90], [70, 90]].map(([count, cap]) => luckOf({ count, cap })), ['early', '', 'late', 'early', '', 'late'])
  assert.deepEqual([luckOf({ count: 5, cap: 80, least: true }), luckOf({ count: 71, cap: 80, least: true }), luckOf({ count: 5 }), luckOf({ count: null, cap: 80 })], ['', 'late', '', ''])
})

test('characters lead the row, weapons fill it once each, and a name nobody knows comes last', () => {
  const disc = name => ({ name, item: true })
  assert.deepEqual(cardsOf([disc('甲'), { name: '？', item: true, vague: true }, { name: '真红' }, disc('甲'), disc('乙'), { name: '真红' }]).map(row => row.name), ['真红', '真红', '甲', '乙', '？'])
  assert.equal(cardsOf(Array.from({ length: 19 }, () => ({ name: '真红' }))).length, ROW, 'one row, never more')
})

test('Wuwa: the rule the reader wrote goes first, a lower bound stays one, and an unknown pool stays unknown', () => {
  const rounds = wuwa.rounds(fakeArchive(NOW, { rules: { 1: { hard_pity: 70, version: '示例' } } }), RULES), of = key => rounds.find(row => row.key === key)
  assert.deepEqual([of('1').count, of('1').least, of('1').cap, of('1').average], [12, false, 70, 59])
  assert.deepEqual([of('2').count, of('2').least, of('2').cap], [30, true, 40])
  assert.deepEqual([of('12').count, of('12').cap, of('12').average], [null, null, null])
  assert.equal(roundOf(rounds, '').key, '1'); assert.equal(roundOf(rounds, '12').key, '12'); assert.equal(roundOf([], ''), undefined)
  assert.equal(wuwa.rounds(fakeArchive(NOW), null).find(row => row.key === '2').cap, null, 'no rule, no limit')
})

test('Wuwa: five-stars of all pools, newest first; the count of the oldest one is not known', () => {
  const pulls = wuwa.goldPulls(fakeArchive(NOW), RULES)
  assert.equal(pulls.length, 4); assert.deepEqual([...pulls].sort((a, b) => b.time.localeCompare(a.time)), pulls)
  assert.deepEqual([pulls.at(-1).count, pulls.find(row => row.item).name], [null, '时和岁稔'])
  assert.equal(wuwa.goldPulls({ ...fakeArchive(NOW), analytics: null }).length, 4, 'an archive without statistics still has its list')
  assert.deepEqual(wuwa.goldPulls(null), [])
  assert.deepEqual(wuwa.ownedCards([{ name: '漂泊者', star_level: 5 }, { name: '秧秧', star_level: 4 }, { name: '今汐', star_level: 5, chain: null }]).map(row => [row.name, row.note]), [['今汐', '']])
})

test('Wuwa: a summary of a third party gives its five-stars, never its mark of the current count', () => {
  const only = { ...fakeArchive(NOW, { pulls: [] }), aggregates: fakeArchive(NOW).aggregates }
  assert.deepEqual(wuwa.summaryPulls(only, RULES).map(row => [row.name, row.count, row.cap]), [['今汐', 74, 80]])
  assert.deepEqual(wuwa.rounds(only, RULES), []); assert.deepEqual(wuwa.summaryPulls(null), [])
})

test('NTE: only the imported pulls have a round, and the mystery box has none', () => {
  const ledger = fakeLedger(NOW), rounds = nte.rounds(ledger, ledger.rules, RULES)
  assert.deepEqual(rounds.map(row => [row.label, row.count, row.least, row.cap, row.average]), [['限定角色棋盘', 12, false, 90, 44], ['弧盘研募', 7, true, 40, null]])
  assert.deepEqual(nte.rounds(null, [], RULES), [])
  assert.deepEqual(nte.ledgerPulls(ledger, RULES).map(row => [row.name, row.count, row.item]), [['真红', 44, false], ['伊洛伊', null, false]])
})

test('NTE: a community pool without an average is left out, and discs without a limit take the rating of the source', () => {
  const view = communityView(fakeNte(NOW)[0].snapshots.gacha), pulls = nte.communityPulls(view, new Map())
  assert.deepEqual(nte.averages(view).map(row => [row.label, row.average, row.cap]), [['限定棋盘', 53.6, 90], ['常驻棋盘', 41, 90]])
  assert.deepEqual(cardsOf(pulls, 5).map(row => row.name), ['真红', '伊洛伊', '明音', '海月', '浔'])
  const [red, moon] = ['真红', '海月'].map(name => pulls.find(row => row.name === name))
  assert.deepEqual([red.pictures.length, moon.pictures.length, moon.faces.length > 0, moon.look], [1, 0, true, 'poster'], 'a small portrait is never passed as the picture of the card')
  const disc = pulls.find(row => row.name === '穿过胭红蜃景')
  assert.deepEqual([disc.item, disc.cap, disc.luck], [true, null, 'early'])
  assert.deepEqual(nte.averages(communityView(null)), [])
})

test('Endfield: every kind of pool keeps its own count, and the weapon count names its banner', () => {
  const gacha = fakeEndfield(NOW).map(entry => entry.snapshots?.gacha).find(Boolean), pools = gachaPools(gacha), rounds = endfield.rounds(poolCategories(pools), RULES)
  assert.deepEqual(rounds.map(row => [row.label, row.count, row.least, row.cap]), [['特许寻访', 34, true, 80], ['基础寻访', 17, false, 80], ['武器申领', 10, false, 40]])
  assert.match(rounds[2].note, /熔铸申领/)
  assert.deepEqual(endfield.topPulls(pools, RULES).map(row => [row.name, row.count, row.least, row.cap]), [['伊冯', 62, false, 80], ['破碎君王', 30, false, 40], ['洁尔佩塔', 18, false, 80], ['示例干员甲', 71, true, 80], ['小刻', 43, true, 80]])
  const none = endfield.rounds([{ key: 'E_CharacterGachaPoolType_Beginner', label: '启程寻访', kind: 'character', since_last_six: { count: 0, status: 'lower_bound' } }], RULES)[0]
  assert.deepEqual([none.count, none.cap], [null, null], 'a minimum of zero proves nothing')
})

test('a character without an upright picture is drawn from the small portrait, also in Endfield and Wuwa', () => {
  const avatar_url = 'https://bbs.hycdn.cn/new.png', six = { status: 'exact', pulls: 20, obtained_at: NOW }
  const of = item => endfield.artOf(item)
  assert.deepEqual(of({ name: '以后的干员', avatar_url }), { figure: [], faces: [avatar_url] })
  assert.match(of({ name: '小刻', ...six }).figure[0], /sweetpie/); assert.match(of({ name: '米米诺' }).faces[0], /mimino/)
  const [card] = wuwa.ownedCards([{ name: '今汐', star_level: 5, chain: 1, role_id: 1304 }])
  assert.equal(card.look, 'glow'); assert.ok(card.pictures.every(url => url.startsWith('/api/art/'))); assert.ok(card.faces.length)
})
