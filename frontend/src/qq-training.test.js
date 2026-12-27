import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createSSRApp, h } from 'vue'
import { renderToString } from 'vue/server-renderer'
import { loadVue } from './test-utils/vue.js'
import { readRole } from './qq-sheet/role-sheet.js'

const Head = await loadVue(new URL('./qq-sheet/TrainingHead.vue', import.meta.url))
const role = { name: '长离', game: 'wuthering_waves', level: 90, facts: ['热熔', '迅刀'], pips: { text: '共鸣链 2 / 6' } }
const plan = { play: '速切输出', score: '85.53', state: '还能提升', summary: '升到推荐等级后 90.00 分',
  required: ['武器 80 → 90，先突破'], optional: ['变奏技能 1 → 10'], pending: [],
  gear: '声骸品质 161.72 / 250', equipment: ['第 5 件换攻击百分比'] }
async function html(picture, game = role.game) {
  const app = createSSRApp({ render: () => h(Head, { role: { ...role, game }, picture }) })
  app.provide('pictures', { images: new Set(), art: new Set(), missing: new Set(), failed: new Set() })
  return renderToString(app)
}

test('the new header keeps the prerequisite with the task and separates gear from training', async () => {
  const page = await html(plan)
  for (const fact of [role.name, role.pips.text, plan.play, plan.score, plan.summary, ...plan.required,
    ...plan.optional, '声骸总分', '161.72', '/ 250', ...plan.equipment]) assert.ok(page.includes(fact), fact)
  assert.ok(page.indexOf(plan.required[0]) < page.indexOf(plan.optional[0]))
  assert.ok(page.indexOf(plan.optional[0]) < page.indexOf('声骸总分'))
  assert.ok(page.indexOf('161.72') < page.indexOf(plan.equipment[0]))
})

test('only a complete WuWa score gets the large echo total, even at zero or full marks', async () => {
  for (const score of ['0.00', '161.72', '250.00']) {
    const page = await html({ ...plan, gear: `声骸品质 ${score} / 250` })
    assert.match(page, /声骸总分.*<strong[^>]*class="num"[^>]*>[\d.]+<\/strong>.*\/ 250/)
    assert.equal(page.split(`>${score}</strong>`).length, 2)
    assert.equal(page.split('/ 250').length, 2)
    assert.match(page, /85\.53.*\/ 100/)
  }
  const gearOnly = await html({ ...plan, score: null, state: '', summary: '', required: [], optional: [], equipment: [] })
  assert.match(gearOnly, /声骸总分.*161\.72/)
  assert.doesNotMatch(gearOnly, /\/ 100/)
  for (const gear of ['', '声骸已评 3 件，小计 98.12 分', '声骸小计 0.00 分']) {
    const page = await html({ ...plan, gear })
    assert.doesNotMatch(page, /声骸总分|gear-total|\/ 250/)
    if (gear) assert.ok(page.includes(gear.slice(2)))
  }
  assert.doesNotMatch(await html(plan, 'nte'), /声骸总分|gear-total/)
  assert.doesNotMatch(await html({ ...plan, gear: '声骸品质 250.01 / 250' }), /声骸总分|gear-total/)
})

test('short headings distinguish training from optional goals and name each loadout once', async () => {
  for (const [game, gear, heading, metric] of [
    ['wuthering_waves', plan.gear, '声骸总分', '161.72'],
    ['nte', '空幕词条潜力小计 113.56', '空幕', '词条潜力小计 113.56'],
    ['endfield', '基质匹配 2/3', '装备', '基质匹配 2/3'],
  ]) {
    const page = await html({ ...plan, gear }, game)
    assert.match(page, />优先</)
    assert.match(page, />可选</)
    assert.ok(page.includes('>' + heading + '<') && page.includes(metric))
    assert.equal(page.split(heading).length, 2)
    assert.doesNotMatch(page, /接着练|有余力再练|还可以练|怎么刷|怎么配|还能提升/)
  }
  const met = await html({ ...plan, state: '已达推荐', summary: '', required: [] })
  assert.match(met, /已达推荐.*>可选</)
  assert.doesNotMatch(met, />优先</)
  const partial = await html({ ...plan, gear: '声骸已评 3 件，小计 98.12 分', equipment: [] })
  assert.match(partial, /声骸.*已评 3 件，小计 98.12 分/)
})

test('a subtotal is labelled once and internal checks stay off the image', async () => {
  const page = await html({ ...plan, state: '', score: null, summary: '已知小计 39.33 分',
    required: ['变轨 8 → 9'], optional: [], pending: ['必需节点待核'], gear: '', equipment: [] })
  assert.doesNotMatch(page, /0\.00|已达推荐|资料不全|待核|待确认|不分先后|推荐目标|\/ 100/)
  assert.equal(page.split('已知小计 39.33 分').length, 2)
  assert.match(page, /变轨 8 → 9/)
  assert.match(await html({ ...plan, score: '0.00' }), /0\.00/)
  assert.doesNotMatch(await html({ ...plan, state: '', score: null, summary: '', required: [], optional: [] }), /练度|资料不全|\/ 100/)
})

test('a reviewed header and its date refer to the scored detail even if the roster is newer', () => {
  const source = { fetched_at: '2026-12-27T02:00:00Z' }, observed = { fetched_at: '2026-12-26T02:00:00Z' }
  const data = { entry: { name: '长离', level: 90 }, source, observed, detail: { role: { level: 80 } } }
  const view = raw => readRole({ game: 'wuthering_waves', display_data: raw }, Date.parse(source.fetched_at))
  assert.equal(view(data).level, 90)
  const reviewed = { ...data, role_progress: { picture: plan }, entry: { ...data.entry, level: 80 } }
  assert.equal(view(reviewed).level, 80)
  assert.match(view(reviewed).time, /培养、属性和声骸/)
  const conflict = { ...reviewed, entry: { ...reviewed.entry, level: null }, detail: { role: { level: 80 }, level: 90 } }
  assert.equal(view(conflict).level, null)
})

const Sheet = await loadVue(new URL('./qq-sheet/RoleSheet.vue', import.meta.url))
const mark = { position: 2, score: '11.10', limit: 50, main: 'change', tip: '保留暴伤，再刷暴击',
  tones: ['high', 'low', 'none'] }
const echo = { level: 25, cost: 1, phantom_prop: { name: '融火虫' },
  main_props: [{ attribute_name: '生命', attribute_value: '22.8%' }, { attribute_name: '生命', attribute_value: '2280' }],
  sub_props: [{ attribute_name: '暴击伤害', attribute_value: '12.6%' },
    { attribute_name: '共鸣技能伤害加成', attribute_value: '6.4%' }, { attribute_name: '防御', attribute_value: '50' }] }
const stamp = '2026-12-26T10:00:00Z'
const snapshot = (marks, items = [null, echo]) => ({
  game: 'wuthering_waves', as_of: stamp, display_data: {
    entry: { name: '长离', level: 90 }, source: { fetched_at: stamp }, detail: { phantom_data: { equip_phantom_list: items } },
    role_progress: { picture: plan, marks },
  },
})
async function sheetHtml(snapshot) {
  const app = createSSRApp({ render: () => h(Sheet, { snapshot }) })
  app.provide('pictures', { images: new Set(), art: new Set(), missing: new Set(), failed: new Set() })
  return renderToString(app)
}

test('each marked piece retains its source slot, target and original substat rows', async () => {
  const shot = snapshot([mark])
  shot.display_data.guide = '长离'
  const piece = readRole(shot, Date.parse(stamp)).pieces[0]
  assert.equal(piece.position, 2)
  assert.deepEqual(piece.sub.map(row => row.tone), mark.tones)
  assert.equal(piece.mark, mark)
  const html = await sheetHtml(shot)
  for (const word of ['第 2 件', '融火虫', '主属性', '建议更换', mark.score, mark.tip, '高权重', '低权重', '不计分', '攻略指令', '鸣潮 长离 攻略', '非官方']) assert.ok(html.includes(word), word)
  assert.doesNotMatch(html, /查配队和加点，发|游戏管家建议，非官方|怎么刷/)
  assert.doesNotMatch(html, /白字为|未评分|未知|没有.+?数据|待核|待确认|不分先后/)
  assert.match(html, /data-tone="high"[^>]*>[^<]*.*?暴击伤害/)
  assert.match(html, /data-tone="low"[^>]*>[^<]*.*?共鸣技能伤害/)
})

test('WuWa grades stay with the total and each scored source position, including complete zeroes', async () => {
  const full = { ...echo, sub_props: [...echo.sub_props, ...echo.sub_props.slice(0, 2)] }
  const marks = ['SS', 'S', 'B', 'ACE', 'C'].map((grade, i) => ({
    ...mark, position: i + 1, grade, score: ['39.21', '37.34', '24.07', '50.00', '11.10'][i], tones: Array(5).fill('high'),
  }))
  const shot = snapshot(marks, Array(5).fill(full))
  shot.display_data.role_progress.picture = { ...plan, gear: '声骸品质 161.72 / 250（A）' }
  const page = await sheetHtml(shot)
  assert.match(page, /声骸总分.*161\.72.*\/ 250.*data-grade="A"/)
  assert.deepEqual([...page.matchAll(/data-grade="([^"]+)"/g)].map(m => m[1]), ['A', 'SS', 'S', 'B', 'ACE', 'C'])
  assert.match(page, /第 4 件.*50\.00.*data-grade="ACE".*>ACE</)
  const max = await html({ ...plan, gear: '声骸品质 250.00 / 250（ACE）' })
  assert.match(max, /250\.00.*data-grade="ACE"/)
  assert.match(await html({ ...plan, gear: '声骸品质 0.00 / 250（C）' }), /0\.00.*data-grade="C"/)
  assert.doesNotMatch(await html(plan), /data-grade=/)
  assert.doesNotMatch(await html(shot.display_data.role_progress.picture, 'nte'), /data-grade=/)
  shot.display_data.role_progress.picture.gear = '声骸已评 3 件，小计 100.62 分'
  shot.display_data.detail.phantom_data.equip_phantom_list = [full, null, full, full, null]
  marks[0].score = null
  const partial = await sheetHtml(shot)
  assert.doesNotMatch(partial, /声骸总分|\/ 250/)
  assert.deepEqual([...partial.matchAll(/data-grade="([^"]+)"/g)].map(m => m[1]), ['B', 'ACE'])
})

test('never move marks to another slot, borrow a legacy flag or infer a missing tone', () => {
  for (const marks of [[{ ...mark, position: 1 }], [mark, mark], [{ ...mark, limit: 100 }],
    [{ ...mark, tones: ['high'] }], [{ ...mark, tones: ['high', 'bad', 'none'] }], []]) {
    const piece = readRole(snapshot(marks), Date.parse(stamp)).pieces[0]
    assert.ok(!piece.mark)
    assert.ok(piece.sub.every(s => !s.tone))
  }
  const empty = snapshot([{ ...mark, tones: ['high', '', 'none'] }])
  assert.deepEqual(readRole(empty, Date.parse(stamp)).pieces[0].sub.map(row => row.tone), ['high', '', 'none'])
})

test('a missing substat keeps its own index and flat attack is distinct from percentage attack', async () => {
  const item = { ...echo, main_props: [...echo.main_props].reverse(), sub_props: [
    { attribute_name: '攻击力', attribute_value: '10.1%' }, null,
    { attribute_name: '攻击', attribute_value: '40' },
    { attribute_name: '防御力', attribute_value: '10.9％' },
  ] }
  const shot = snapshot([{ ...mark, tones: ['high', '', 'low', 'none'] }], [null, item])
  const rows = readRole(shot, Date.parse(stamp)).pieces[0].sub
  assert.deepEqual(rows.map(row => row.tone), ['high', 'low', 'none'])
  const html = await sheetHtml(shot)
  assert.match(html, /生命百分比 22.8%.*建议更换.*固定生命 2280/)
  assert.match(html, /data-tone="high"[^>]*><span[^>]*>攻击百分比</)
  assert.match(html, /data-tone="low"[^>]*><span[^>]*>固定攻击</)
  assert.match(html, /data-tone="none"[^>]*><span[^>]*>防御百分比</)
  const shifted = snapshot([mark], [null, item])
  assert.ok(!readRole(shifted, Date.parse(stamp)).pieces[0].mark)
})

test('NTE uses one-based core plus drive positions, and describes suitability without claiming activation', async () => {
  const shot = { game: 'nte', as_of: stamp, display_data: { source: { fetched_at: stamp },
    entry: { name: '早雾', level: 80, suit: { core: [null], pie: [{ id: 'cell3_style1', name: '驱动',
      properties: [{ name: '暴击率', id: 'critbase', value: '5%' }] }] } },
    role_progress: { picture: { ...plan, play: '辅助', gear: '空幕副项潜力小计 15.00', equipment: [] },
      marks: [{ ...mark, position: 2, score: '15.00', limit: 30, main: '', tip: '', tones: ['low'] }] } } }
  const piece = readRole(shot, Date.parse(stamp)).pieces[0]
  assert.equal(piece.position, 2)
  assert.equal(piece.sub[0].tone, 'low')
  const html = await sheetHtml(shot)
  assert.match(html, /低权重/)
  assert.doesNotMatch(html, /已生效|待核|未知|没有.+?数据/)
})

test('NTE shows one board grade and the individual cartridge and drive grades independently', async () => {
  const properties = ['暴击率', '暴击伤害', '攻击力加成', '防御力'].map(name => ({ name, value: '5%' }))
  const core = { id: 'nature_orange', name: '空幕', properties }
  const drives = Array.from({ length: 5 }, (_, i) => ({ id: 'cell4_style1_' + (i + 1) + '_orange', name: 'Ⅳ型驱动', properties }))
  const marks = ['ACE', 'SSS', 'SS', 'A', 'C', 'D'].map((grade, i) => ({
    ...mark, position: i + 1, main: '', tip: '', grade, limit: i ? 40 : 100,
    score: ['100.00', '30.00', '24.00', '16.00', '10.00', '0.00'][i], tones: ['high', 'high', 'low', 'none'],
  }))
  const picture = { ...plan, play: '副输出', gear: '空幕词条潜力 180.00 / 300（SS）', equipment: [] }
  const shot = { game: 'nte', as_of: stamp, display_data: { source: { fetched_at: stamp },
    entry: { name: '浔', level: 80, suit: { core: [core], pie: drives } }, role_progress: { picture, marks } } }
  const graded = page => [...page.matchAll(/data-grade="([^"]+)"/g)].map(m => m[1])
  const page = await sheetHtml(shot)
  assert.match(page, /空幕词条潜力.*<strong[^>]*>180\.00<\/strong>.*\/ 300.*data-grade="SS"/)
  assert.deepEqual(graded(page), ['SS', 'ACE', 'SSS', 'SS', 'A', 'C', 'D'])
  assert.deepEqual(graded(await html(picture)), [])
  assert.deepEqual(graded(await html({ ...picture, gear: '空幕词条潜力 300.01 / 300（ACE）' }, 'nte')), [])
  assert.deepEqual(graded(await html({ ...picture, gear: '空幕词条潜力 0.00 / 300（D）' }, 'nte')), ['D'])
  picture.gear = '空幕词条潜力小计 140.00'
  drives[0] = null
  marks[4].score = null
  const partial = await sheetHtml(shot)
  assert.doesNotMatch(partial, /\/ 300|第 2 件/)
  assert.deepEqual(graded(partial), ['ACE', 'SS', 'A', 'D'])
})

test('a perfect roll with a different main stat is worth keeping and partial lists do not prove empty slots', async () => {
  const shot = snapshot([{ ...mark, score: '50.00', tip: '副词条满分，先保留，主属性可选攻击百分比' }])
  const html = await sheetHtml(shot)
  assert.match(html, /主属性.*非推荐/)
  assert.match(html, /满分，先保留/)
  assert.doesNotMatch(html, /建议更?换|只装了|没有声骸|未评分/)
  const detail = shot.display_data.detail
  detail.role_attribute_list = [{ attribute_name: '攻击' }, { attribute_name: '生命', attribute_value: '15600' }]
  detail.weapon_data = { weapon: { weapon_name: '赫奕流明' }, main_prop_list: [{ attribute_name: '攻击' }] }
  const partial = await sheetHtml(shot)
  assert.match(partial, /15600/)
  assert.doesNotMatch(partial, /未知|没有属性数据|只装了/)
})

test('an incomplete Endfield profile omits empty mastery and tactical names on a coaching card', async () => {
  const shot = { game: 'endfield', as_of: stamp, display_data: { source: { fetched_at: stamp },
    entry: { name: '佩丽卡', level: 80, tactical_item: {}, skills: [
      { mastery: 1 }, { name: '战技', level: 8 },
    ] }, role_progress: { picture: { ...plan, play: '易伤', gear: '', equipment: [] } } } }
  const html = await sheetHtml(shot)
  assert.match(html, /战技/)
  assert.doesNotMatch(html, /名字未知|没有效果说明|战术道具|没有装备/)
})

test('a new gear assessment never falls back to old colours for rejected rows', async () => {
  const shot = snapshot([{ ...mark, position: 1, tones: ['high'] }], [{ ...echo, phantom_prop: { name: '融火虫', phantom_id: 1 } }])
  shot.display_data.detail.assessment = { origin: 'user_configured', status: 'scored', value: 47, max_value: 50,
    item_results: [{ item_id: 'echo:0:1', status: 'scored', value: 47, max_value: 50,
      contributions: [{ observation_id: 'sub_props:0', effective: true }] }] }
  const reviewed = await sheetHtml(shot)
  assert.match(reviewed, /161.72/)
  assert.doesNotMatch(reviewed, /白字为|原有声骸评分|个人权重|data-tone=|47 \/ 50/)
  delete shot.display_data.role_progress
  const legacy = await sheetHtml(shot)
  assert.match(legacy, /白字为有效词条/)
  assert.match(legacy, /个人权重/)
})

test('training-only NTE play stays independent of the old scoring tool and labels the activation count', async () => {
  const shot = { game: 'nte', as_of: stamp, display_data: {
    source: { fetched_at: stamp },
    entry: { id: '1003', name: '早雾', level: 80,
      suit: { name: '测试空幕', activation_count: 1, core: [{ id: 'orange', name: '卡带', level: 20 }], pie: [] },
      assessment: { origin: 'user_configured', status: 'scored', value: 88, max_value: 100, grade: 'S',
        item_results: [{ item_id: 'core:0:orange', status: 'scored', value: 88, max_value: 100, grade: 'S' }] } },
    role_progress: { picture: { ...plan, play: '纯辅助', score: null, state: '', summary: '角色和弧盘 40.00 / 40',
      required: [], optional: [], gear: '', equipment: [] } },
  } }
  const body = await sheetHtml(shot)
  assert.match(body, /纯辅助/)
  assert.doesNotMatch(body, /原有装备|个人权重|88 \/ 100|测试空幕 1 件|白字为有效词条/)
  assert.match(body, /测试空幕.*激活数 1/)
  delete shot.display_data.role_progress
  assert.match(await sheetHtml(shot), /个人权重/)
})

test('skill guidance has its own label even with no optional level goals', async () => {
  const shot = snapshot([])
  shot.display_data.role_progress.picture = { ...plan, required: [], optional: [] }
  shot.display_data.role_progress.skill_notes = ['共鸣技能 7 级，推荐 10 级']
  const body = await sheetHtml(shot)
  assert.match(body, />技能<.*共鸣技能 7 级，推荐 10 级/)
  assert.doesNotMatch(body, />可选</)
})
