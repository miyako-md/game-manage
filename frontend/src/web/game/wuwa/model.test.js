import test from 'node:test'
import assert from 'node:assert/strict'
import { ownSnapshots } from './account.js'
import { activitySections } from './activities.js'
import { bossGroups, clearTime, floorStars, hologramRows, lastSeason, seasonName, slashRows, slashZones, starsText, towerRows, towerSeasons, towerSummary } from './combat.js'
import { fieldsOf, oneLine } from './fields.js'
import { poolRows } from './gacha.js'
import { explorationView, areaCount, echoLevels, landArt } from './exploration.js'
import { changesOf, historyRows } from './history.js'
import { collections, cycleCards, cycleRows, explorationOf } from './overview.js'
import { categoryRows, changeOf, currencies, periodGroups, periodName } from './resources.js'
import { filterRoles, statRows } from './roles.js'
import { fakeTower } from '../../test-utils/fake-wuwa.js'

const NOW = Date.parse('2026-12-23T12:00:00+08:00')
const owned = (id, server = 's') => ({ role_id: id, server_id: server })

test('data that names another account than the profile is not shown, and waits while the profile is still being read', () => {
  const snapshots = { account: { payload: { extra: owned('1') } }, roles: { payload: [null, { extra: { account_role_id: '2', server_id: 's' } }] }, combat: { payload: owned('1') }, resources: { payload: owned('1', 'other') }, stamina: { payload: { current: 1 } } }
  const own = ownSnapshots(snapshots)
  assert.deepEqual(Object.keys(own).filter(cap => own[cap].payload), ['account', 'combat', 'stamina'])
  assert.equal(own.roles.reading, false)
  assert.equal(ownSnapshots({ ...snapshots, account: { payload: null, reading: true } }).combat.reading, true)
})

test('a cycle is finished only by current, complete data whose reset has not passed', () => {
  const rows = [{ name: '甲', cur: 100, total: 100, refresh_at: '2026-12-24T04:00:00+08:00' }, { name: '乙', cur: 100, total: 100, refresh_at: '2026-12-23T04:00:00+08:00' }, { name: '丙', cur: null, total: 30 }, { name: '丁', cur: 0, total: 0 }]
  const read = current => cycleRows(rows, { current, now: NOW }).map(row => [row.value, row.total, row.done, row.note])
  assert.deepEqual(read(true), [[100, 100, true, '明日重置'], [100, 100, false, '已可重置，等待同步'], [null, 30, false, ''], [0, null, false, '']])
  assert.ok(read(false).every(row => row[2] === false), 'kept data finishes nothing')
  const cards = cycleCards([{ name: '先约电台', cur: 42, total: 70 }, { name: '战歌重奏收取次数', cur: 1, total: 3 }, { name: '活跃度', cur: 100, total: 100 }, { name: '甲', cur: null, total: 3 }], { current: true, now: NOW })
  assert.deepEqual([cards.main.map(card => [card.period, card.name, card.status]), cards.rest.map(card => card.name), cards.missing.map(card => card.name)], [[['今天', '活跃度', '做完了'], ['本周', '战歌重奏收取次数', '还差 2']], ['先约电台'], ['甲']])
})

test('a missing count stays unknown and a zero stays a zero', () => {
  assert.deepEqual(collections({ box_list: [null, { box_name: '箱', num: 0 }, { id: 3, num: null }] }).map(group => group.rows), [[{ label: '箱', value: 0 }, { label: '分类 3', value: null }], null, null])
  const map = explorationOf({ country_groups: [{ name: '甲', progress: null, areas: [{ name: '乙', progress: 0 }] }], detections: { total: 0, by_level: {} } })
  assert.deepEqual([map.regions[0].progress, map.regions[0].areas[0].progress, map.total, map.empty], [null, 0, 0, false])
  assert.equal(explorationOf({ country_groups: [], detections: { total: null } }).empty, true)
})

test('the roster is searched by alias and pinyin, filtered and sorted with unknown values last', () => {
  const roles = [{ role_id: 1102, name: '散华', level: 70, chain: 6, attribute: '冷凝', weapon: '迅刀', star_level: 4, extra: { total_skill_level: 28 } }, { role_id: 1304, name: '今汐', level: 90, chain: 2, attribute: '衍射', weapon: '长刃', star_level: 5, extra: { total_skill_level: 46 } }, { role_id: 1202, name: '炽霞', level: null, chain: null, attribute: '热熔', weapon: '佩枪', star_level: 4 }]
  const names = options => filterRoles(roles, options).map(role => role.name)
  assert.deepEqual(names({ search: 'jinxi' }), ['今汐'])
  assert.deepEqual(names({ search: '没有这个人' }), [])
  assert.deepEqual(names({ rarity: '4', sort: 'level' }), ['散华', '炽霞'])
  assert.deepEqual(names({ sort: 'chain' }), ['散华', '今汐', '炽霞'])
  assert.deepEqual(names({ attribute: '衍射', weapon: '迅刀' }), [])
  assert.deepEqual(statRows([null, { attribute_name: '暴击', attribute_value: null }]), [{ name: '暴击', value: '未知', index: 1 }], 'a row keeps its place in the source, because the score names it by that')
})

test('combat records keep unknown stars unknown and name a boss once with its hardest clear', () => {
  const tower = towerSummary(fakeTower(NOW + 86400000 * 5, 2), NOW)
  assert.deepEqual([tower.stars, tower.floors, tower.ends, tower.others.map(zone => [zone.name, zone.got, zone.cap])], [{ got: 30, cap: 36 }, { full: 10, total: 12 }, '5 天后结束', [['稳定区', 12, 12], ['实验区', 20, 24]]])
  assert.equal(towerSummary(null, NOW).stars.got, null)
  assert.deepEqual([floorStars({ star: 2 }), floorStars({ star: null, max_star: 3 }), floorStars({ star: 0, max_star: 3 })], ['已得 2 星', '未知 / 3 星', '0 / 3 星'])
  assert.deepEqual(towerRows([{ area_name: '甲', star: null, max_star: 12 }, { star: 3 }]).map(row => [row.name, row.text]), [['甲', null], ['区域 2', '3']])
  const bosses = bossGroups({ challenge_info: { a: [{ boss_name: '甲', difficulty: 2, pass_time: 30 }, { boss_name: '甲', difficulty: 4, pass_time: 0, roles: [{ role_id: 1 }] }, { boss_name: '甲', difficulty: 6, pass_time: 0 }], b: [{ difficulty: 1, pass_time: 9 }], c: [{ difficulty: 1 }] } })
  assert.deepEqual(bosses.map(boss => [boss.name, boss.best?.difficulty, boss.records.length]), [['甲', 4, 3], ['未知首领', 1, 1], ['未知首领', undefined, 1]])
})

test('a difficulty without a time and a team is no clear, and 0 is no time', () => {
  assert.deepEqual([0, null, '', 48, '02:30'].map(pass_time => clearTime({ pass_time })), ['', '', '', '48 秒', '02:30'])
  const listed = count => bossGroups({ challenge_info: Object.fromEntries(Array.from({ length: count }, (_, index) => [index, [1, 6].map(difficulty => ({ boss_name: `首领${index}`, difficulty, pass_time: 0 }))])) })
  assert.deepEqual(hologramRows(listed(25)).map(row => [row.name, row.text]), [['来源列出的首领', '25'], ['通关时间和队伍', '未提供']], 'no hardest clear is claimed')
  assert.deepEqual(hologramRows([]), [])
  assert.deepEqual(hologramRows([...listed(1), ...bossGroups({ challenge_info: { x: [{ boss_name: '乙', difficulty: 5, pass_time: 60 }] } })]).map(row => row.text), ['难度 5', '1 / 2'])
  assert.deepEqual(slashRows(slashZones({ difficulty_list: [{ difficulty_name: '甲', all_score: 0, max_score: 6000 }, { difficulty_name: '乙', all_score: null, max_score: 6000 }] })).map(row => row.text), ['0 / 6,000', null])
})

test('only a number beside its own limit becomes a progress row', () => {
  const [first, second] = activitySections({ b: { title: '乙', sort: 2, level: 4, max_level: 8, exp: 5, next_exp: null, end_time: '2026-12-25 04:00:00', items: [1] }, a: { sort: 1, high: { count: 0, total: 10 }, num: null, max_num: null, name: '文字' } }, NOW)
  assert.deepEqual([first.title, first.rows.map(row => [row.label, row.value, row.max])], ['未命名玩法', [['高难进度', 0, 10]]])
  assert.deepEqual([second.rows.map(row => [row.label, row.value, row.max, row.percent]), second.ends, second.facts], [[['等级', 4, 8, 50], ['经验', 5, null, null]], '2 天后结束', []], 'the row already tells the level')
  assert.deepEqual(activitySections({ a: { level: 4, level_name: '探路者', rank: 'A' } }, NOW)[0].facts, ['等级 4', '探路者', '评级 A'])
})

test('reports name their period, keep unknown sources visible and never guess a change', () => {
  assert.deepEqual([periodName('month', '202611'), periodName('month', '202613'), periodName('version', '3.8'), periodName('week', 4)], ['2026 年 11 月', '月周期 202613', '3.8 版本', '周周期 4'])
  assert.deepEqual(periodGroups({ periods: { week: [{ period: 4 }], month: null } }).map(group => group.periods.map(period => period.key)), [['week:4'], [], []])
  const [coin, star] = currencies({ total_coin: 0, coin_inc: '-15%', coin_list: [{ type: '甲', num: null }, { type: '乙', num: 3 }], total_star: null })
  assert.deepEqual([coin.total, coin.rows, star.total, star.rows], [0, [{ label: '乙', value: 3 }, { label: '甲', value: null }], null, []])
  assert.deepEqual([changeOf('-15%').up, changeOf(12).text, changeOf(0).up, changeOf(null).text], [false, '与上一期相比 +12', null, '与上一期相比：未知'])
  assert.equal(categoryRows({ item_list: [{ type: '甲', num: 1, extra: 2 }] }), null, 'another shape is shown field by field')
})

test('history tells what changed; a first record claims no change', () => {
  const delta = { 'extra.total_skill_level': { before: 40, after: 46, delta: 6 }, chain: { before: null, after: 2, delta: null }, items: { before: [], after: [{ level: 1 }], delta: null } }
  assert.deepEqual(changesOf(delta).plain.map(change => [change.label, change.before, change.after, change.change]), [['技能总等级', '40', '46', '+6'], ['共鸣链', '未知', '2', '—']])
  const [changed, first] = historyRows([{ id: 2, subject: '1', observed_at: '2026-12-02', payload: { name: '甲', level: 90 }, delta }, { id: 1, subject: '1', observed_at: '2026-12-01', payload: { name: '甲', level: 80 }, delta: null }])
  assert.equal(changed.summary, '技能总等级 40 → 46，共鸣链 未知 → 2，收集项目有变化')
  assert.deepEqual([changed.trend.map(point => point.value), first.summary, historyRows([{ id: 1, subject: '1', observed_at: '2026-12-01', payload: { level: 80 }, delta: null }])[0].trend], [[80, 90], '首次记录', null], 'one reading draws no line')
})

test('fields without a Chinese name are kept apart, and pictures are left out', () => {
  const parts = fieldsOf({ level: 0, unlock: false, badge: { count: 3, total: null }, strange: 1, icon_url: 'x', sort: 2 })
  assert.deepEqual([parts.flat, parts.nested.map(([label]) => label), parts.other], [[['等级', '0'], ['已解锁', '否']], ['徽章'], [['strange', 1]]])
  assert.equal(oneLine({ count: 3, total: null }), '数量 3，总量 未知')
})

test('pity shows a lower bound as one, and a limit only by the reader’s own rule', () => {
  const pool = pity => poolRows({ pools: [{ pool: 1, name: '甲', total: 5, pity }] })[0]
  assert.deepEqual([pool({ status: 'lower_bound', count: 30 }).pity, pool({ status: 'unknown', count: null }).pity, pool({ status: 'exact', count: 0, hard_pity_remaining: 80 }).pity, pool({ status: 'lower_bound', count: 30, hard_pity_remaining: null }).gauge], ['≥30', '未知', '0', null])
})

test('the regions show what to visit next, and never count what is unknown', () => {
  const areas = (...values) => values.map((progress, index) => ({ name: `区${index + 1}`, progress }))
  const view = explorationView({ regions: [{ name: '黑海岸', progress: 100, areas: areas(100) }, { name: '新联邦', progress: 0, areas: areas(0, 0) }, { name: '瑝珑', progress: 66.56, areas: areas(100, null, 40, 98.2, 0, 85, 84.9) }, { name: '没有听过的地区', progress: null, areas: [] }] })
  assert.deepEqual([view.open.map(region => region.name), view.rest.map(region => region.name)], [['瑝珑', '新联邦'], ['黑海岸', '没有听过的地区']])
  const [first, last] = view.open
  assert.deepEqual([first.open.map(area => area.progress), first.done.length, first.fresh.length, areaCount(first)], [[98.2, 85, 84.9, 40, null], 1, 1, '共 7 个区域，1 个已完成，1 个未知'])
  assert.deepEqual([last.untouched, last.open, areaCount(last)], [true, [], '共 2 个区域'])
  assert.deepEqual(view.near.map(area => [area.region, area.progress, area.left]), [['瑝珑', 98.2, 1.8], ['瑝珑', 85, 15]])
  // One unknown area is enough: the region may have been visited there. An unknown share is not a start either.
  assert.equal(explorationView({ regions: [{ name: '甲', progress: 0, areas: areas(0, null) }] }).open[0].untouched, false)
  assert.equal(explorationView({ regions: [{ name: '甲', progress: null, areas: areas(0, 0) }] }).open[0].untouched, false)
  assert.equal(explorationView({ regions: [{ name: '甲', progress: 100, areas: areas(100, 99.9) }] }).open[0].finished, false, 'the source rounds a region up before its last area is full')
  assert.deepEqual([landArt('瑝珑'), landArt('没有听过的地区'), landArt('constructor')], ['/api/art/scene-wuwa-land-huanglong.webp', '', ''])
})

test('the echoes by level share one bar, without what is unknown', () => {
  const { rows, unlisted } = echoLevels({ total: 10, levels: [{ label: '轻波级', value: 6 }, { label: '巨浪级', value: 2 }] })
  assert.deepEqual([rows.map(row => row.share), unlisted], [[75, 25], 2])
  assert.deepEqual([echoLevels({ total: 10, levels: [{ label: '甲', value: null }, { label: '乙', value: 0 }] })].map(result => [result.rows.map(row => row.share), result.unlisted]), [[[0, 0], 0]])
})

test('a tower season counts once, by its last reading, and the live season is never listed again', () => {
  const day = 86400000, end = NOW + 5 * day, at = time => new Date(time).toISOString()
  const item = (id, season, read, lost) => ({ id, season: at(season), observed_at: at(read), payload: fakeTower(season, lost) })
  // The first item of the past season was saved late: what counts is when it was read. Ends differ by moments.
  const items = [item(9, end + 30000, NOW - day, 2), item(8, NOW - 9 * day, NOW - 20 * day, 4), item(7, NOW - 9 * day + 60000, NOW - 10 * day, 0), item(6, NOW - 9 * day, NOW - 15 * day, 2), item(5, NOW - 380 * day, NOW - 381 * day, 1)]
  const seasons = towerSeasons(fakeTower(end, 1), items, NOW)
  assert.deepEqual(seasons.map(season => [seasonName(season, NOW), season.live, starsText(season)]), [['本期', true, '33 / 36 星'], ['12 月 14 日结束', false, '36 / 36 星'], ['2025 年 12 月 8 日结束', false, '33 / 36 星']])
  assert.equal(lastSeason(seasons), seasons[1]); assert.equal(lastSeason([seasons[0], seasons[2]]), null, 'seasons may be missing in between'); assert.equal(lastSeason([seasons[0]]), null)
  const lone = towerSeasons(null, items.slice(0, 1), NOW)
  assert.deepEqual([lone.length, lone[0].data, starsText(lone[0])], [1, null, '星数未知'], 'a season that still runs is no past one')
  assert.equal(seasonName(towerSeasons(fakeTower(NOW - day), [], NOW)[0], NOW), '12 月 22 日结束', 'an old reading is not called 本期')
})
