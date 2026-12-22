import test from 'node:test'
import assert from 'node:assert/strict'
// The browser has to exist before Vue loads.
import { loadWeb, mount } from '../../test-utils/mount.js'
import { h, nextTick, reactive } from 'vue'

const { RoleAssessment, provideWorkspace, configureHttpClient, invalidateSession, contributionRows } = await loadWeb(`
  export { default as RoleAssessment } from '@/tools/RoleAssessment.vue'
  export { provideWorkspace } from '@/app/workspace.js'
  export { contributionRows } from '@/tools/assessment.js'
  export { configureHttpClient, invalidateSession } from '@/../http-client.js'
`)
configureHttpClient({ mode: 'local' })
const text = node => node.textContent.replace(/\s+/g, ' ').trim()
const later = async () => { await nextTick(); await new Promise(resolve => setTimeout(resolve, 15)) }
const echo = value => ({ id: 'echo', kind: 'echo', stats_complete: true, stats: [{ canonical_id: 'attack_flat', observation_id: 'one', value, unit: 'flat', role: 'sub' }] })
const scored = value => ({ status: 'scored', value, origin: 'user_configured', model_version: 'v1' })
const saved = id => ({ id, revision: 1, data: { name: id, items: [echo('1')] } })

/** The tool against a small server. A key of `held` ("METHOD /path below the character") waits until release(key, answer). */
function tool(t, { props = {}, answers = {}, held = [] } = {}) {
  const calls = [], waiting = {}, events = []
  t.mock.method(globalThis, 'fetch', (path, options = {}) => {
    const [, character, rest] = /assessment\/[^/]+\/([^/]+)(.*)/.exec(path), key = `${options.method || 'GET'} ${rest || '/'}`
    calls.push(`${character} ${key}`)
    const reply = value => new Response(JSON.stringify(value), { headers: { 'Content-Type': 'application/json' } })
    if (held.includes(key) && !waiting[key]) return new Promise(resolve => { waiting[key] = value => resolve(reply(value)) })
    const body = options.body && JSON.parse(options.body)
    const standard = { 'GET /equipped': { configuration: { items: [echo('100')], observed_at: null }, assessment: scored('7.00') }, 'POST /score': scored('10.00'), 'POST /compare': { model_version: 'v1', a: scored('1'), b: scored('2'), delta: '1', percent_delta: '100.00' }, 'POST /configurations': { id: 'c' },
      'GET /': { model: { game: 'wuthering_waves', character_id: character, version: 'model-of-' + character, source: 'user_configured', wuwa_weights: { attack_flat: '0.1' } }, configurations: [saved('a'), saved('b')] } }
    const answer = answers[key] ?? standard[key] ?? {}
    return Promise.resolve(reply(typeof answer === 'function' ? answer(body) : answer))
  })
  const given = reactive({ game: 'wuthering_waves', characterId: 'one', scopeKey: 's', ...props }), handle = {}
  const page = mount(t, { setup() { provideWorkspace({ guard: () => () => {} }) }, render: () => h(RoleAssessment, { ...given, ref: value => { handle.tool = value }, onAssessment: value => events.push(['assessment', value?.value]), onState: value => events.push(['state', value.opened]) }) })
  const find = name => [...page.querySelectorAll('button, input, textarea')].find(node => (node.getAttribute('aria-label') || text(node)) === name || page.querySelector(`label[for="${node.id}"]`)?.textContent.trim() === name)
  const press = async name => { assert.ok(find(name), `no control ${name}`); find(name).click(); await later() }
  const tab = async name => { [...page.querySelectorAll('[role=tab]')].find(node => text(node) === name).dispatchEvent(new MouseEvent('mousedown', { bubbles: true, button: 0 })); await later() }
  const fill = async (name, value) => { const field = find(name); field.value = value; field.dispatchEvent(new Event('input', { bubbles: true })); await later() }
  async function pick(label, wanted) {
    find(label).dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerType: 'mouse' })); await later()
    const option = [...document.querySelectorAll('[role=option]')].find(node => text(node) === wanted)
    option.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, button: 0, pointerType: 'mouse' })); await later()
  }
  const json = () => JSON.parse(find('装备（JSON）').value)
  return { page, given, handle, calls, events, find, press, tab, fill, pick, json, release: async (key, value) => { waiting[key](value); await later() } }
}
const OPEN = '调整权重或对比配置'

test('an answer counts only for the input it was asked for', async t => {
  const { page, press, tab, fill, release } = tool(t, { held: ['POST /score', 'POST /compare'] })
  await press(OPEN); await tab('装备与评分'); await press('导入已同步的装备')
  await press('装备 1声骸，1 个词条，已核对完整'); await press('计算评分')
  await fill('装备 1 词条 1 的数值', '200'); await release('POST /score', scored('10.00'))
  assert.doesNotMatch(text(page), /10\.00/); await press('计算评分'); assert.match(text(page), /10\.00/)
  await tab('对比'); await press('按同一份权重对比'); await tab('权重'); await fill('攻击 的权重', '0.2')
  await release('POST /compare', { model_version: 'v1', a: scored('1'), b: scored('2'), delta: '1', percent_delta: '100.00' })
  await tab('对比'); assert.doesNotMatch(text(page), /100\.00%/)
})

test('saving a configuration keeps weights that are still being edited', async t => {
  const { page, press, tab, fill, find } = tool(t)
  await press(OPEN); await fill('攻击 的权重', '0.9')
  await tab('装备与评分'); await press('保存这套配置')
  assert.match(text(page), /权重有改动还没有保存/)
  await tab('权重'); assert.equal(find('攻击 的权重').value, '0.9')
})

test('a comparison belongs to its pair and names what cannot be compared', async t => {
  const { page, press, tab, pick } = tool(t, { answers: { 'POST /compare': { model_version: 'v1', a: scored('0'), b: { status: 'unscorable' }, delta: null, percent_delta: null, reason: 'BOTH_CONFIGURATIONS_REQUIRE_SCORE' } } })
  await press(OPEN); await tab('对比'); await press('按同一份权重对比')
  assert.match(text(page), /B 减 A—变化无法计算两套配置都能评分后才有差值/)
  await pick('配置 B', 'a'); assert.doesNotMatch(text(page), /无法计算/)
})

test('another character closes the editor and gets nothing of the one before; a lost session does the same', async t => {
  const { page, given, press, tab, find, calls, release } = tool(t, { held: ['POST /configurations'] })
  await press(OPEN); await tab('装备与评分'); await press('导入已同步的装备'); await press('保存这套配置')
  given.characterId = 'two'; await later(); const before = calls.length
  await release('POST /configurations', { id: 'late' })
  assert.deepEqual(calls.slice(before), [], 'a late answer starts nothing'); assert.ok(find(OPEN))
  await press(OPEN); assert.equal(find('模型版本').value, 'model-of-two'); await tab('装备与评分'); assert.match(text(page), /还没有装备/)
  invalidateSession(); await later(); assert.ok(find(OPEN)); assert.doesNotMatch(text(page), /会话或角色已变化/)
})

test('the equipped score is read only where asked for, and a missing default is said in words', async t => {
  const quiet = tool(t); await later(); assert.deepEqual(quiet.calls, [])
  const { page, events } = tool(t, { props: { autoLoad: true }, answers: { 'GET /equipped': { assessment: { status: 'unconfigured', model_version: 'unconfigured', reason: 'NO_WEIGHTS', value: null } } } })
  await later(); assert.match(text(page), /这个角色没有默认权重/); assert.doesNotMatch(text(page), /未配置|非官方/); assert.equal(events[0][0], 'state')
})

test('embedded it shows nothing until its host opens it, and the host gets the score', async t => {
  const { page, handle, events } = tool(t, { props: { autoLoad: true, embedded: true } })
  await later(); assert.equal(text(page), ''); assert.ok(events.some(([name, value]) => name === 'assessment' && value === '7.00'))
  handle.tool.open(); await later(); assert.match(text(page), /评分设置.*保存权重/); assert.deepEqual(events.at(-1), ['state', true])
  handle.tool.close(); await later(); assert.equal(text(page), '')
})

test('a broken JSON is refused in words and never sent', async t => {
  const { page, press, tab, fill, calls } = tool(t)
  await press(OPEN); await tab('高级'); const before = calls.length
  await fill('权重和公式（JSON）', '{bad'); await press('保存权重'); assert.match(text(page), /JSON 格式无效/)
  await fill('装备（JSON）', '[bad'); await press('计算评分'); assert.match(text(page), /JSON 格式无效/); assert.equal(calls.length, before)
})

test('NTE equipment keeps a stat nobody declared, and unknown quality and scope stay out instead of being guessed', async t => {
  let model
  const { find, press, tab, fill, pick, json } = tool(t, { props: { game: 'nte' }, answers: { 'GET /': { model: { version: 'unconfigured' }, configurations: [] }, 'PUT /model': body => { model = body; return {} } } })
  await press(OPEN); await fill('添加词条', 'critbase'); await press('添加'); await fill('critbase 的副词条权重', '1')
  await press('卡带主词条的满级参考值（0）'); await press('添加参考值'); await fill('参考 1 的适用范围', '甲'); await fill('参考 1 的适用范围', '')
  await tab('装备与评分'); await press('添加装备'); assert.ok(find('装备 1 的品质').disabled)
  await pick('装备 1 的类型', '卡带'); assert.ok(!find('装备 1 的品质').disabled); await pick('卡带主词条的单位', '百分数')
  await tab('高级'); let [item] = json()
  assert.deepEqual([item.kind, item.nte.quality, item.nte.substats_complete, item.nte.mainstat], ['cartridge', null, null, { canonical_id: null, value: null, unit: 'percent_points', context: { kind: 'cartridge' } }])
  item.nte.substats = [{ canonical_id: 'source-only', observation_id: 's1', value: '10', unit: 'flat' }]
  await fill('装备（JSON）', JSON.stringify([item])); await tab('装备与评分')
  assert.match(text(find('装备 1 词条 1')), /source-only（来源词条，还没有声明）/)
  await pick('装备 1 词条 1 的单位', '比例'); await tab('高级'); [item] = json(); assert.deepEqual([item.nte.substats[0].canonical_id, item.nte.substats[0].unit], ['source-only', 'ratio'])
  await press('保存权重')
  assert.deepEqual([model.nte_spec.eligible_substats, model.nte_profile.substat_weights, model.nte_spec.mainstat_reference_values[0].context], [['critbase'], { critbase: '1' }, { kind: 'cartridge' }])
})

test('contributions read as names, values and factors', () => {
  const [wuwa, nte] = contributionRows([{ contribution_id: 'crit_rate', observation_id: 'main_props:0', current_value: '22', unit: 'ratio', weight: '0.5', value: '11' }, { contribution_id: 'sub:atkup', current_value: null, weight: '1', factor: '0.8', value: '3' }], { formula: 'wuwa-echo-default-v1', names: { atkup: '攻击力百分比' } })
  assert.deepEqual(wuwa, { name: '暴击率', role: '主词条', value: '22%', factors: '权重 0.5', points: '11' })
  assert.deepEqual([nte.name, nte.role, nte.value, nte.factors], ['攻击力百分比', '副词条', '只计有无', '权重 1，因子 0.8'])
})
