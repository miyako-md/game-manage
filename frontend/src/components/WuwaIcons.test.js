import test from 'node:test'
import assert from 'node:assert/strict'
import { nextTick, reactive } from 'vue'
import { loadVue, mount, content, nodes } from '../test-utils/vue.js'
import { characterIcon } from '../wuwa-icons.js'

test('a missing role picture retries the same character catalog before showing its initial', async t => {
  const Roles = await loadVue(new URL('./WuwaRoles.vue', import.meta.url))
  const root = mount(t, Roles, { snap: { payload: [{ role_id: 1102, name: '散华', level: 60, icon_url: 'https://web-static.kurobbs.com/missing.png' }] } })
  const picture = () => nodes(root, 'img').find(node => node.props.alt === '散华')
  assert.equal(picture().props.src, 'https://web-static.kurobbs.com/missing.png')
  picture().props.onError(); await nextTick()
  assert.equal(picture().props.src, characterIcon(1102))
  picture().props.onError(); await nextTick()
  assert.equal(picture(), undefined)
  assert.match(content(root), /散华/)
})

test('the role detail shows its outfit, the level and every skill and chain', async t => {
  const Detail = await loadVue(new URL('./WuwaRoleDetail.vue', import.meta.url))
  const data = {
    role: { role_name: '角色甲', level: 0, role_icon_url: 'https://web-static.kurobbs.com/role.png', role_pic_url: 'https://web-static.kurobbs.com/pic.png', attribute_name: '冷凝', breach: 6 },
    role_skin: { skin_name: '外观甲', skin_icon: 'https://web-static.kurobbs.com/skin.png' },
    skill_list: Array.from({ length: 9 }, (_, i) => ({ level: i, skill: { name: `技能${i}` } })),
    chain_list: Array.from({ length: 6 }, (_, i) => ({ order: i + 1, name: `链${i}`, unlocked: i < 2 })),
  }
  const byClass = (root, name) => nodes(root, 'div').concat(nodes(root, 'section')).filter(n => String(n.props.class ?? '').split(/\s+/).includes(name))
  const leveled = { ...data, level: 90 }
  assert.match(content(mount(t, Detail, { data: leveled })), /等级\s*90/)
  const web = mount(t, Detail, { data })
  assert.ok(nodes(web, 'img').some(n => n.props.class === 'wuwa-skin'))
  assert.match(content(web), /已解锁 2 \/ 6/)
  assert.deepEqual(byClass(web, 'wuwa-chain').map(n => n.props.class.split(' ').includes('wuwa-locked')), [false, false, true, true, true, true])
  for (const name of ['basics', 'attrs', 'weapon', 'skills', 'chains', 'echoes']) assert.equal(byClass(web, `wuwa-detail-${name}`).length, 1, name)
  assert.match(content(web), /技能0 Lv\.0.*技能8 Lv\.8/)
})

test('real panel displays provided skill and chain icons and tolerates empty echo slots', async t => {
  const Detail = await loadVue(new URL('./WuwaRoleDetail.vue', import.meta.url))
  const root = mount(t, Detail, { data: {
    role: { role_name: '角色甲', role_icon_url: 'https://web-static.kurobbs.com/role.png' },
    skill_list: [{ level: 0, skill: { name: '技能甲', type: '共鸣回路', description: '完整技能条件', icon_url: 'https://web-static.kurobbs.com/skill.png' } }],
    chain_list: [{ name: '共鸣链甲', order: 1, unlocked: false, icon_url: 'https://web-static.kurobbs.com/chain.png' }],
    phantom_data: { equip_phantom_list: [null] },
  } })
  const urls = nodes(root, 'img').map(n=>n.props.src)
  assert.ok(urls.includes('https://web-static.kurobbs.com/skill.png'))
  assert.ok(urls.includes('https://web-static.kurobbs.com/chain.png'))
  assert.match(content(root), /技能甲.*共鸣回路.*Lv.0/)
  assert.doesNotMatch(content(root), /完整技能条件/)
  assert.match(content(root), /暂无装备声骸数据/)
})

test('broken icons fall back to a name marker and retry when the source changes', async t => {
  const Icon = await loadVue(new URL('./WuwaIcon.vue', import.meta.url))
  const props = reactive({ src: 'https://web-static.kurobbs.com/a.png', name: '武器甲' })
  const root = mount(t, Icon, props)
  nodes(root, 'img')[0].props.onError()
  await nextTick()
  assert.equal(nodes(root, 'img').length, 0)
  assert.match(content(root), /武/)
  props.src = 'https://web-static.kurobbs.com/b.png'
  await nextTick()
  assert.equal(nodes(root, 'img').length, 1)
})

// M8: the score is part of the echo section (header total and source, a badge per echo), never a block of its own.
const scoredDetail = () => ({
  role: { role_id: 1205, role_name: '角色甲' },
  phantom_data: { cost: 11, equip_phantom_list: [
    { cost: 4, phantom_prop: { name: '声骸甲' } }, null, { cost: 3, phantom_prop: { name: '声骸乙' } }, { phantom_prop: { name: '声骸丙' } },
  ] },
})
const echoItems = () => [
  { item_id: 'echo:0:unknown', status: 'scored', value: '38.52', grade: 'ss', max_value: 50, cost: 4 },
  { item_id: 'echo:2:unknown', status: 'scored', value: '31.58', grade: 'a', max_value: 50, cost: 3 },
  { item_id: 'echo:3:unknown', status: 'unscorable', reason: 'UNKNOWN_COST', value: null, grade: null, max_value: null, cost: null },
]
const defaultAssessment = (attribution, scored = true) => ({ status: scored ? 'scored' : 'unscorable', value: scored ? '146.82' : null, grade: scored ? 'b' : null, max_value: 250,
  partial: !scored, partial_known_total: scored ? null : '70.10', origin: 'builtin_default', unofficial: true, attribution, source: 'builtin_default', model_version: 'builtin-1', item_results: echoItems() })
const noDefault = { status: 'unconfigured', value: null, reason: 'NO_WEIGHTS', model_version: 'unconfigured', source: 'user_configured', origin: null, item_results: [], partial: null }
const badgeTexts = root => nodes(root, 'p').filter(n => n.props.class === 'wuwa-echo-score').map(content)
const echoHeader = root => content(nodes(nodes(root, 'section').find(n => String(n.props.class).includes('wuwa-detail-echoes')), 'h3')[0]).trim()
const blocks = root => nodes(root, 'section').filter(n => String(n.props.class ?? '').includes('personal-assessment'))
const ok = body => ({ ok: true, status: 200, json: async () => body })
const reply = assessment => ok({ configuration: { items: [] }, assessment })
const settle = async () => { for (let i = 0; i < 6; i++) await nextTick() }


test('effective stat rows take the accent, the others recede, unknown rows stay plain', async t => {
  const Detail = await loadVue(new URL('./WuwaRoleDetail.vue', import.meta.url))
  const props = names => names.map(n => ({ attribute_name: n, attribute_value: '1%' }))
  const data = { role: { role_id: 1205, role_name: '角色甲' }, phantom_data: { cost: 4, equip_phantom_list: [
    { cost: 4, phantom_prop: { name: '声骸甲' }, main_props: props(['暴击', '攻击']), sub_props: props(['暴击伤害', '防御', '共鸣效率']) },
    { cost: 1, phantom_prop: { name: '声骸乙' }, main_props: props(['攻击']), sub_props: props(['生命']) },
  ] } }
  const flag = (row, effective) => ({ observation_id: row, effective })
  const assessment = { ...defaultAssessment('xwuid_snapshot'), item_results: [
    { item_id: 'echo:0:unknown', status: 'scored', value: '30.00', grade: 'a', max_value: 50, contributions: [flag('main_props:0', true), flag('main_props:1', true), flag('sub_props:0', true), flag('sub_props:1', false)] },
  ] }
  const tones = root => nodes(root, 'div').filter(n => /stat-(in)?effective/.test(String(n.props.class ?? ''))).map(n => `${content(n).split(' ')[0]}:${n.props.class}`)
  const expected = ['暴击:stat-effective', '攻击:stat-effective', '暴击伤害:stat-effective', '防御:stat-ineffective']
  liveDetail(t, { equipped: () => reply(assessment) })
  const web = mount(t, Detail, { liveAssessment: true, data })
  await settle()
  assert.deepEqual(tones(web), expected, 'the unflagged 共鸣效率 and the unscored echo stay plain')
})

function liveDetail(t, { equipped = () => reply(defaultAssessment('xwuid_snapshot')), model = { game: 'wuthering_waves', character_id: '1205', version: 'mine', source: 'user_configured', wuwa_weights: { attack_flat: '1' } } } = {}) {
  const calls = []
  t.mock.method(globalThis, 'fetch', async (path, options = {}) => {
    const key = `${options.method || 'GET'} ${path.replace(/^\/api\/assessment\/[^/]+\/[^/]+/, '')}`
    calls.push(key)
    if (key === 'GET /equipped') return equipped()
    if (key === 'DELETE /model') return ok({ deleted: true })
    return ok({ model, configurations: [] })
  })
  return { calls, root: null }
}
const press = async (root, label) => { await nodes(root, 'button').find(n => content(n) === label).props.onClick(); await settle() }

test('website: the live detail reads the equipped score on mount and shows it in the echo header, with no result panel', async t => {
  const Detail = await loadVue(new URL('./WuwaRoleDetail.vue', import.meta.url))
  const { calls } = liveDetail(t)
  const root = mount(t, Detail, { liveAssessment: true, data: scoredDetail() })
  await settle()
  assert.deepEqual(calls, ['GET /equipped'])
  assert.equal(echoHeader(root), '装备声骸 总 COST 11 总分 146.82 / 250 · B 非官方 · 权重来自 XWUID（XutheringWavesUID） 权重设置')
  assert.deepEqual(badgeTexts(root), ['38.52 SS', '31.58 A'])
  assert.deepEqual(blocks(root), []); assert.doesNotMatch(content(root), /默认评分|个人权重评分|装备 1：/)
})

test('website: 权重设置 opens the editor below the echoes; 恢复默认 deletes the personal model, closes it and reads the score again', async t => {
  const Detail = await loadVue(new URL('./WuwaRoleDetail.vue', import.meta.url))
  const { calls } = liveDetail(t)
  const root = mount(t, Detail, { liveAssessment: true, data: scoredDetail() })
  await settle(); await press(root, '权重设置')
  const [editor] = blocks(root)
  assert.ok(nodes(nodes(root, 'section').find(n => String(n.props.class).includes('wuwa-detail-echoes')), 'section').includes(editor), 'the editor opens inside the echo section')
  assert.match(content(editor), /个人权重设置.*保存权重模型.*恢复默认/)
  assert.ok(nodes(root, 'button').some(n => content(n) === '收起权重设置' && n.props['aria-expanded'] === true))
  assert.match(echoHeader(root), /总分 146.82/, 'the header keeps the equipped score while the editor is open')
  await press(root, '恢复默认')
  assert.deepEqual(calls, ['GET /equipped', 'GET ', 'DELETE /model', 'GET /equipped'])
  assert.deepEqual(blocks(root), []); assert.match(echoHeader(root), /总分 146.82 \/ 250 · B 非官方/)
  await press(root, '权重设置'); await press(root, '收起'); assert.deepEqual(blocks(root), [])
})

test('website: loading, a read failure and a character without default weights show compactly in the echo header', async t => {
  const Detail = await loadVue(new URL('./WuwaRoleDetail.vue', import.meta.url))
  let answer = null
  liveDetail(t, { equipped: () => answer ? answer() : new Promise(() => {}) })
  const loading = mount(t, Detail, { liveAssessment: true, data: scoredDetail() })
  await settle(); assert.match(echoHeader(loading), /正在读取评分… 权重设置$/)
  answer = () => ({ ok: false, status: 503, json: async () => ({ detail: 'unavailable' }) })
  const failed = mount(t, Detail, { liveAssessment: true, data: scoredDetail() })
  await settle(); assert.match(echoHeader(failed), /评分读取失败：/)
  assert.ok(nodes(failed, 'span').some(n => n.props.role === 'alert'))
  answer = () => reply(noDefault)
  const none = mount(t, Detail, { liveAssessment: true, data: scoredDetail() })
  await settle(); assert.equal(echoHeader(none), '装备声骸 总 COST 11 暂无默认权重 权重设置')
})

test('history entries keep the stand-alone editor block and request nothing', async t => {
  const Detail = await loadVue(new URL('./WuwaRoleDetail.vue', import.meta.url))
  const { calls } = liveDetail(t)
  const root = mount(t, Detail, { data: scoredDetail() })
  await settle()
  assert.deepEqual(calls, []); assert.deepEqual(badgeTexts(root), [])
  assert.equal(echoHeader(root), '装备声骸 总 COST 11')
  assert.match(content(blocks(root)[0]), /个人权重评分 配置权重与 A\/B 对比/)
})
