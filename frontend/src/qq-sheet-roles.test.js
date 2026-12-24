import test from 'node:test'
import assert from 'node:assert/strict'
import { pictured } from './qq-sheet/guide-sheet.js'
import { createPictures } from './qq-sheet/pictures.js'
import { artOf, guidePicture, heroPicture } from './qq-sheet/portrait.js'
import { nameSize, readRole, readRoster, shorten, timeLine } from './qq-sheet/role-sheet.js'
import { readScore } from './qq-sheet/role-score.js'

const NOW = Date.parse('2026-12-24T20:30:00+08:00'), at = (time, stale = false) => ({ fetched_at: `2026-12-${time}:00+08:00`, state: stale ? 'error' : 'ok', stale }), SOURCE = at('24T20:27')
const role = (game, entry, more = {}) => readRole({ game, display_data: { entry, detail: null, source: SOURCE, observed: null, form: '', art: '', guide: '', fallback_url: null, ...more } }, NOW)
const pairs = object => Object.entries(object).map(([name, value]) => ({ name, value })), attributes = object => Object.entries(object).map(([attribute_name, attribute_value]) => ({ attribute_name, attribute_value }))
const words = rows => rows.map(row => `${row.name} ${row.value}`)

test('three large numbers are filled up from the next ones, and a 0 is only counted', () => {
  const full = role('nte', { name: '真红', properties: pairs({ 生命值: '16060', 攻击力: '1932', 暴击率: '54.8%', 暴击伤害: '112.6%', 环合强度: 0, 治疗加成: '0%', 通用伤害增强: '10.2%' }) })
  assert.deepEqual([words(full.big), words(full.rest), full.zeros], [['暴击率 54.8%', '暴击伤害 112.6%', '攻击力 1932'], ['生命值 16060', '通用伤害增强 10.2%'], 2])
  const some = role('nte', { name: '真红', properties: pairs({ 生命值: '1', 暴击伤害: '2%', 充能效率: '3%' }) })
  assert.deepEqual([words(some.big), some.rest], [['暴击伤害 2%', '充能效率 3%', '生命值 1'], []])
  const wuwa = role('wuthering_waves', { name: '今汐', attribute: '衍射' }, { detail: { role_attribute_list: attributes({ 防御: '1', 共鸣效率: '2%', 攻击: '3', 暴击: '4%', 衍射伤害加成: '5%', 热熔伤害加成: '0%', 共鸣技能伤害加成: '6%' }) }, observed: SOURCE })
  assert.deepEqual([words(wuwa.big), words(wuwa.rest), wuwa.zeros], [['暴击 4%', '衍射伤害 5%', '攻击 3'], ['防御 1', '共鸣效率 2%', '共鸣技能伤害 6%'], 1])
})

test('what was not read is said, never a 0', () => {
  const bare = role('wuthering_waves', { name: '今汐', level: null })
  assert.deepEqual([bare.bare, bare.level, bare.pips.count, bare.pips.text], [true, null, null, '共鸣链未知'])
  assert.deepEqual([role('nte', { name: '海月', level: 1 }).bare, role('endfield', { name: '伊冯' }).bare], [true, true])
  const gaps = role('wuthering_waves', { name: '今汐', chain: 0 }, { observed: SOURCE, detail: { weapon_data: null, skill_list: [{ level: null, skill: { type: '常态攻击', name: '甲' } }], phantom_data: { cost: null, equip_phantom_list: [{ level: null, phantom_prop: {}, sub_props: [] }, null] } } })
  assert.deepEqual([gaps.gear, gaps.noGear, gaps.skills[0].level, gaps.pips.text, gaps.pieces[0].name, gaps.pieces[0].sub, gaps.pieces[0].unscored, gaps.set.text], [null, '没有武器数据', '未知', '共鸣链 0 / 6', '声骸名字未知', undefined, '等级未知，未评分', '总 COST 未知，只装了 1 件声骸'])
  const operator = role('endfield', { name: '伊冯', evolve_phase: 0, skills: [{ name: '战技', level: 9, mastery: 0 }], equipment: [{ slot: 'x', slot_label: '新部位', name: '甲', level: 1 }], weapon: { name: '乙', gem: { name: '基质', terms: [{ name: '攻击提升', cost: null }] } } })
  assert.deepEqual([operator.equipment.map(row => `${row.label} ${row.name} ${row.text}`.trim()), operator.gem.terms[0].value, operator.mastery, operator.pips], [['护甲 没有装备', '护手 没有装备', '配件一 没有装备', '配件二 没有装备', '新部位 甲 1 级'], '', '', { count: 0, of: 4, shape: 'square', text: '精英阶段 0，潜能未知' }])
  assert.equal(role('endfield', { name: '伊冯', weapon: { name: '乙' } }).equipment[0].name, '还没有读到')
})

test('a reading older than the list, a failed one and an old one say since when', () => {
  const say = (source, observed) => timeLine(source, observed, '属性和声骸', NOW)
  assert.equal(say(SOURCE, null), '数据更新于 20:27'); assert.equal(say(SOURCE, SOURCE), '数据更新于 20:27')
  assert.equal(say(SOURCE, at('20T18:02')), '数据更新于 20:27，属性和声骸是 12月20日 18:02 读到的')
  assert.equal(say(at('24T18:00'), SOURCE), '数据更新于 20:27')
  assert.equal(say(at('21T08:12', true), null), '数据停在 12月21日 08:12')
  assert.equal(say(SOURCE, at('24T20:27', true)), '数据更新于 20:27，属性和声骸最近一次读取失败，还是 20:27 的')
  assert.equal(say(null, null), '没有可用的更新时间'); assert.equal(say(SOURCE, { fetched_at: null }), '数据更新于 20:27，属性和声骸没有读取时间')
})

test('every state of a score has its words, and only a shown number names its weights', () => {
  const echoes = [{ phantom_prop: { phantom_id: 1 } }, { phantom_prop: { phantom_id: 2 } }], pieces = [{ item: echoes[0], rows: [1] }, { item: echoes[1], rows: null }]
  const item = { item_id: 'echo:0:1', status: 'scored', value: 37.2, max_value: 50, grade: 's', contributions: [{ observation_id: 'sub_props:0', effective: true }, { observation_id: 'sub_props:1', effective: false }] }
  const base = { origin: 'builtin_default', attribution: 'xwuid_snapshot' }, say = (assessment, list = pieces) => readScore('wuthering_waves', assessment, echoes, list)
  const part = say({ ...base, status: 'unscorable', partial: true, partial_known_total: 37.2, item_results: [item] })
  assert.deepEqual([part.total, part.badge(echoes[0]), part.badge(echoes[1]), part.effective(echoes[0], 'sub_props:0'), part.effective(echoes[0], 'sub_props:1'), part.effective(echoes[1], 'sub_props:0'), part.marked],
    [{ value: '37.2', title: '声骸评分（1 件合计）', text: '第 2 件没有副词条数据' }, { value: '37.2', grade: 'S' }, null, true, false, undefined, true])
  assert.equal(part.credit, '声骸评分非官方，权重取自开源插件 XWUID。')
  const whole = say({ ...base, status: 'scored', value: 180, max_value: 250, grade: 'ss', item_results: [] })
  assert.deepEqual([whole.total.value, whole.total.text], ['180', 'SS 级，满分 250'])
  for (const [assessment, title] of [[{ status: 'unconfigured', model_version: 'unconfigured' }, '没有评分'], [{ status: 'unscorable' }, '不能评分'], [null, '没有评分']]) assert.deepEqual([say(assessment).total.title, say(assessment).total.value, say(assessment).credit], [title, undefined, ''])
  assert.deepEqual(say(null, []).total, { title: '没有评分', text: '没有声骸数据', value: undefined })
  assert.match(readScore('nte', { ...base, attribution: 'nte_workshop', status: 'scored', value: 1 }, {}, [{ item: {}, rows: [1] }]).credit, /权重配置来自：异环工坊/)
  assert.equal(say({ status: 'scored', value: 1, origin: 'user_configured' }).credit, '声骸评分用的是个人权重。')
})

const list = (game, entries) => readRoster({ game, display_data: { entries, source: SOURCE, command: 'x' } }, NOW), row = more => ({ name: '甲', form: '', art: '', level: 90, grade: 5, rank: 0, phase: null, icon_url: null, big_url: null, ...more })
test('the list counts only what is known', () => {
  assert.equal(list('wuthering_waves', [row(), row({ level: 80, grade: 4 })]).text, '2 名角色，五星 1 名，90 级 1 名')
  assert.equal(list('wuthering_waves', [row({ grade: null }), row({ level: null })]).text, '2 名角色，五星 1 名（1 名稀有度未知），90 级 1 名（1 名等级未知）')
  assert.equal(list('nte', [row({ grade: null, level: null })]).text, '1 名角色'); assert.equal(list('endfield', [row({ grade: 6 })]).text, '1 名干员，六星 1 名，90 级 1 名')
  assert.deepEqual([list('nte', []).text, list('nte', []).empty], ['', '读到的数据里没有角色'])
  assert.deepEqual(list('nte', [row({ rank: null, level: null, phase: 3 })]).rows[0].words, ['等级未知', '觉醒未知', '混频 3'])
  assert.deepEqual(list('endfield', [row({ rank: 2, phase: 4 })]).rows[0].words, ['90 级', '精英 4', '潜能 2'])
  const rover = list('wuthering_waves', [row({ name: '漂泊者', form: '湮灭', grade: 5 })]).rows[0]; assert.deepEqual([rover.name, rover.top], ['漂泊者 湮灭', true])
})

test('a longer name is smaller, and one without end is cut', () => {
  assert.deepEqual(['今汐', '娜娜莉', '洁尔佩塔', '异能者·零', '漂泊者 湮灭', '名'.repeat(20)].map(nameSize), [176, 150, 124, 108, 92, 64])
  assert.equal([...shorten('名'.repeat(80), 30)].length, 30); assert.equal(shorten('今汐', 30), '今汐')
})

const FACE = 'https://web-static.kurobbs.com/a.png'
test('without the whole figure the card stands in, then the portrait, then only the ground', () => {
  const kinds = (art, images = []) => heroPicture(createPictures({ art, images }), 'wuthering_waves', '今汐', FACE, 2).kind
  assert.deepEqual([kinds(['wuwa-full-jinxi', 'wuwa-card-jinxi']), kinds(['wuwa-card-jinxi']), kinds([], [FACE]), kinds([])], ['figure', 'card', 'face', 'none'])
  const pictures = createPictures({ art: ['nte-poster-zhenhong', 'endfield-full-yvonne', 'scene-endfield-steel', 'wuwa-full-sanhua', 'wuwa-scene-jinxi'] })
  assert.deepEqual([heroPicture(pictures, 'nte', '真红', null, 2).style.left, heroPicture(pictures, 'endfield', '伊冯', null, 2).ground, heroPicture(pictures, 'nte', '新角色', null, 3).kind, artOf('endfield', '佩丽卡', 'full')], ['-215px', '/art/scene-endfield-steel.webp', 'none', ''])
  // The poster never leaves its left edge open, however far the head has to move.
  for (const letters of [2, 3, 5, 20]) assert.ok(parseInt(heroPicture(pictures, 'nte', '真红', null, letters).style.left) <= 0)
  assert.deepEqual(['今汐', '散华', ''].map(name => guidePicture(pictures, 'wuthering_waves', name, null).kind), ['scene', 'figure', 'none'])
})

test('a guide only shows pictures of what its words name', () => {
  const show = (guide, key, parts, listed = []) => pictured(guide, { key, parts, listed, also: [] }).map(found => found.name), jinxi = { game: 'wuthering_waves', id: '1304', name: '今汐' }, yvonne = { game: 'endfield', name: '伊冯' }
  assert.deepEqual(show(jinxi, 'teams', ['今汐／折枝／守岸人；可将折枝替换为长离、吟霖。']), ['今汐', '折枝', '守岸人'])
  assert.deepEqual(show(jinxi, 'weapons', ['优先时和岁稔；没有时可用忌炎专武。']), ['时和岁稔'])
  assert.deepEqual(show(jinxi, 'skills', ['固有技能＞共鸣回路＞共鸣解放。']), ['共鸣回路', '共鸣解放'])
  assert.deepEqual([show(jinxi, 'stats', ['双暴']), show(jinxi, 'teams', ['先凑齐队伍。'])], [[], []])
  assert.deepEqual(show(yvonne, 'weapons', ['首选艺术暴君，月卡备选领航者。已有高精楔子时可优先考虑。'], ['艺术暴君', '作品：众生']), ['艺术暴君', '作品：众生', '领航者'])
  assert.deepEqual([show(yvonne, 'teams', ['阵容示例：莱万汀、诀。']), show(yvonne, 'teams', ['秘诀在于聚怪。'])], [['莱万汀', '诀'], []])
})
