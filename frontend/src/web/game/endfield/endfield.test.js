import test from 'node:test'
import assert from 'node:assert/strict'
import { button, openApp, question, settleQuestion, text, until } from '../../test-utils/app.js'
import { createFakeCloud, fakeAccounts } from '../../test-utils/fake-cloud.js'
import { fakeEndfield } from '../../test-utils/fake-endfield.js'

const now = Date.now()
const words = node => node ? text(node) : ''
const main = () => words(document.getElementById('main')), sheet = () => document.querySelector('[role=dialog]')
const asked = (cloud, pattern) => cloud.requests.filter(request => pattern.test(request))
const later = (ms = 40) => new Promise(resolve => setTimeout(resolve, ms))
const [hypergryph, skland] = fakeAccounts().slice(2)
const role = (account, extra) => ({ ...account, roles: [{ ...account.roles[0], ...extra }] })
/** A Skland entry nothing pairs with the Hypergryph one: no UID and an unknown channel. */
const unpaired = (id, role_id, name) => role({ ...skland, account_id: id, channel: 'unknown', authorization_source: 'manual', parent_account_id: null, parent_role_id: null }, { role_id, display_name: name, game_uid: undefined })
const cloudOf = given => createFakeCloud({ now, games: fakeEndfield(now), ...given })
const open = (t, tab, cloud = cloudOf()) => openApp(t, { cloud, hash: `#/game/endfield?tab=${tab}` })
const operators = () => document.querySelector('[aria-label^=干员练度]')
const table = caption => [...document.querySelectorAll('table')].find(element => text(element.caption || element) === caption || element.caption?.textContent.includes(caption))
const marks = () => document.querySelector('ul[aria-label=地图点位]') || undefined
const row = (node, name) => [...node.querySelectorAll('tr, li')].find(element => text(element).includes(name))
async function pick(label, option) {
  document.querySelector(`[aria-label="${label}"], #${label}`).dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerType: 'mouse' }))
  const item = await until(() => [...document.querySelectorAll('[role=option]')].find(element => element.textContent.trim().startsWith(option)), option)
  item.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, button: 0, pointerType: 'mouse' })); await later()
}
const type = (field, value) => { field.value = value; field.dispatchEvent(new Event('input', { bubbles: true })) }

test('the overview shows both sources of one character, and never adds operators to weapons', async t => {
  await open(t, 'overview')
  await until(() => /今天还没签到/.test(main()) && /寻访摘要.*272/.test(main()))
  assert.match(main(), /理智上限 200/); assert.ok(document.querySelector('[role=img][aria-label="理智：74 / 200"]')); assert.match(main(), /每周任务还差 3/)
  assert.match(main(), /来源没有提供：通行证/, 'an unreported pass is unknown, not zero')
  assert.match(main(), /四号谷地等级 12≥46%武陵等级 5未知/, 'a count left out makes the share a lower bound')
  assert.match(main(), /干员寻访272 抽.*武器申领60 抽/); assert.doesNotMatch(main(), /332/)
  assert.doesNotMatch(main(), /需要.*授权|未配对/)
})

test('stamina kept from an earlier reading is not called full, and finished tasks lose their claim', async t => {
  const cloud = cloudOf(), payload = cloud.snapshots['sk-1'].account
  Object.assign(payload.report.overview.stamina, { current: 200, maximum: 200 })
  cloud.overrides['sk-1:account'] = { stale: true, error: '读取超时' }
  await open(t, 'overview', cloud)
  await until(() => /档案UID/.test(main()) && /每日活跃/.test(main()))
  assert.match(main(), /上次读取的数据，待更新/); assert.match(main(), /上次读取时已完成/); assert.match(main(), /等待更新/)
  assert.doesNotMatch(main(), /已满|做完了/)
})

test('with one authorization each page names the one it lacks, and the public parts stay open', async t => {
  const { visit, cloud } = await open(t, 'operators', cloudOf({ accounts: [hypergryph] }))
  await until(() => button('一键连接森空岛档案'))
  assert.match(main(), /需要森空岛档案授权.*稀有度与精英阶段分布/)
  button('查看攻略').click()
  await until(() => /社区攻略摘要/.test(main()) && /还没有你的角色数据/.test(main()))
  visit('#/game/endfield?tab=gacha'); await until(() => /干员寻访/.test(main()))
  assert.doesNotMatch(main(), /需要.*授权/)
  visit('#/game/endfield?tab=map'); await until(() => marks())
  assert.match(main(), /需要森空岛档案授权/)
  assert.deepEqual(asked(cloud, /skland|blueprints/), [])
})
test('without the Hypergryph authorization the draws are missing, not zero', async t => {
  const { visit } = await open(t, 'gacha', cloudOf({ accounts: [skland] }))
  await until(() => button('连接鹰角寻访'))
  assert.match(main(), /需要鹰角寻访授权/); assert.doesNotMatch(main(), /抽卡规划 |0 抽/)
  visit('#/game/endfield?tab=overview'); await until(() => /抽卡统计需要鹰角授权/.test(main()))
  assert.ok(document.querySelector('[role=img][aria-label="理智：74 / 200"]'))
})

test('a single unpaired entry is borrowed and named as such; its own pages stay unmarked', async t => {
  const { visit, cloud } = await open(t, 'operators', cloudOf({ accounts: [hypergryph, unpaired('acc-sk', 'sk-1', '示例管理员')] }))
  await until(() => operators())
  assert.match(main(), /本页使用森空岛档案「示例管理员 · 渠道未提供」，与当前鹰角寻访未配对为同一角色/)
  button('伊冯，查看配装').click(); await until(() => /示例长枪/.test(words(sheet())))
  assert.equal(asked(cloud, /\/acc-sk\/roles\/sk-1\/endfield\/skland\/operators\/op-01/).length, 1)
  visit('#/game/endfield?tab=gacha'); await until(() => /按卡池查看/.test(main()))
  assert.doesNotMatch(main(), /未配对/)
})

test('between several unpaired entries the reader chooses; a late answer of the entry left behind is dropped', async t => {
  const cloud = cloudOf({ accounts: [hypergryph, unpaired('acc-a', 'sk-1', '入口甲'), unpaired('acc-b', 'sk-b', '入口乙')] })
  cloud.snapshots['sk-b'] = { account: { schema_version: 1, base: { name: '乙档案' }, operators: [] } }
  let release
  cloud.routes['GET /api/accounts/acc-a/roles/sk-1/endfield/skland/attendance'] = () => new Promise(resolve => { release = () => resolve({ supported: true, status: 'signed', calendar: [], today_award: { name: '迟到的奖励' }, updated_at: '2026-01-01T00:00:00Z' }) })
  cloud.routes['GET /api/accounts/acc-b/roles/sk-b/endfield/skland/attendance'] = { supported: true, status: 'unknown', calendar: [], updated_at: null }
  await open(t, 'overview', cloud)
  await until(() => /森空岛档案有 2 个入口/.test(main()))
  assert.deepEqual(asked(cloud, /endfield\/skland/), [], 'nothing is guessed')
  button('入口甲 · 渠道未提供，森空岛档案').click()
  await until(() => release && /示例管理员/.test(main()))
  await pick('切换角色', '入口乙')
  await until(() => /乙档案/.test(main()))
  release(); await later()
  assert.doesNotMatch(main(), /迟到的奖励|今天已签到|四号谷地/)
})

test('a profile answered for another role is not shown', async t => {
  const cloud = cloudOf()
  cloud.overrides['sk-1:account'] = { role_id: 'someone-else' }
  await open(t, 'operators', cloud)
  await until(() => /森空岛档案读取失败/.test(main()))
  assert.doesNotMatch(main(), /伊冯/)
})

test('the roster keeps unknown values, and the sheet follows the operator opened last', async t => {
  const cloud = cloudOf()
  let release
  cloud.routes['GET /api/accounts/acc-sk/roles/sk-1/endfield/skland/operators/op-01'] = () => new Promise(resolve => { release = () => resolve({ operator: { name: '伊冯', weapon: { name: '迟到的武器' } } }) })
  await open(t, 'operators', cloud)
  const roster = await until(() => operators())
  assert.match(text([...roster.children].find(card => /示例干员乙/.test(text(card)))), /精英阶段 未知，潜能 未知等级未知近卫，未知/)
  assert.match(main(), /已记录干员13.*来源干员数14.*已知等级均值49\.4.*12 名有等级记录/)
  type(document.querySelector('[aria-label=查找干员]'), '示例干员'); await until(() => /筛选出 6 名，共 13 名/.test(main()))
  type(document.querySelector('[aria-label=查找干员]'), ''); await later()
  button('伊冯，查看配装').click(); await until(() => release)
  button('关闭', sheet()).click(); await until(() => !sheet())
  button('示例干员乙，查看配装').click()
  await until(() => /技能资料未知/.test(words(sheet())))
  release(); await later()
  assert.doesNotMatch(words(sheet()), /迟到的武器/)
  assert.match(words(sheet()), /来源没有提供战术道具，不能判断是否装备/); assert.match(words(sheet()), /获得时间未提供/)
  button('关闭', sheet()).click(); await until(() => !sheet())
  button('洁尔佩塔，查看配装').click()
  await until(() => /示例长枪/.test(words(sheet())))
  assert.match(words(sheet()), /正在显示上次读取的配装/); assert.match(words(sheet()), /配装没有更新/)
})

test('the sheet of an operator is named after it, takes the focus, closes with Escape and gives the focus back to its card', async t => {
  await open(t, 'operators')
  const card = await until(() => button('洁尔佩塔，查看配装')); card.focus(); card.click(); await until(() => /示例长枪/.test(words(sheet())))
  assert.equal(text(document.getElementById(sheet().getAttribute('aria-labelledby'))), '洁尔佩塔'); assert.ok(document.getElementById(sheet().getAttribute('aria-describedby')))
  await until(() => sheet().contains(document.activeElement), 'the focus in the sheet')
  document.activeElement.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }))
  await until(() => !sheet() && document.activeElement === card, 'the focus on the card')
})

test('lower bounds read ≥ and stay out of the averages; weapons have their own scale and count', async t => {
  await open(t, 'gacha')
  await until(() => /按卡池查看/.test(main()))
  assert.match(main(), /已垫≥34 抽/); assert.match(main(), /平均出六星40 抽/)
  assert.match(text(row(table('特许寻访的六星记录'), '示例干员甲')), /≥71 抽/)
  assert.match(main(), /部分卡池没有读取成功示例武库：接口暂时没有响应/); assert.match(main(), /另有 3 条武器记录的类型不明确/)
  assert.match(main(), /这里只有最近 3 次六星，账本共 4 次/)
  button('武器申领当期已垫 10').click(); await until(() => table('武器申领的六星记录'))
  assert.match(main(), /标尺是 30 抽/)
  assert.match(text(table('武器申领的六星记录')), /行舟申领.*20 抽，六星 0，五星 3/)
  assert.doesNotMatch(text(table('武器申领的六星记录')), /已垫 ?≥?0/, 'a minimum of zero proves nothing')
})

test('the first screen counts the chosen pool against its limit, and one choice serves the whole page', async t => {
  await open(t, 'gacha')
  const now = await until(() => { const found = document.querySelector('[aria-label=这一轮的卡池]')?.closest('section'); return found && /保底上限/.test(text(found)) && found })
  assert.match(text(now), /≥34 抽没出六星.*最多还要46抽已有记录平均40抽.*实际抽数可能更多/, 'a known minimum still limits what is left')
  const cards = [...document.querySelectorAll('ol')].find(list => /伊冯62抽/.test(text(list)))
  assert.deepEqual([...cards.children].map(card => text(card.querySelector('p'))), ['伊冯', '洁尔佩塔', '示例干员甲', '小刻', '破碎君王'], 'operators lead, the weapon fills the row')
  assert.match(text(cards), /示例干员甲≥71抽/)
  button('武器申领', now).click(); await until(() => /10 抽没出六星/.test(text(now)))
  assert.match(text(now), /最近一期“熔铸申领”的抽数，每期重新计算/)
  assert.ok(table('武器申领的六星记录'), 'the detail follows')
})

test('single draws are read on demand, keep their page when the next one fails, and mark gifts', async t => {
  const cloud = cloudOf(), path = 'GET /api/accounts/acc-hg/roles/end-1/endfield/gacha/records'
  await open(t, 'gacha', cloud)
  await until(() => /按卡池查看/.test(main()))
  assert.deepEqual(asked(cloud, /gacha\/records/), [])
  const list = [...document.querySelectorAll('details')].find(element => /^逐条记录/.test(text(element.querySelector('summary')))), show = async value => { list.open = value; list.dispatchEvent(new Event('toggle')); await later() }
  await show(true); await until(() => /第 1 至 50 条，共 275 条/.test(text(list)))
  cloud.routes[path] = 503
  button('下一页', list).click(); await until(() => list.querySelector('[role=alert]'))
  assert.match(text(list), /第 1 至 50 条/)
  delete cloud.routes[path]
  button('重试', list).click(); await until(() => /第 51 至 100 条/.test(text(list)))
  button('武器申领当期已垫 10').click(); await until(() => table('抽卡逐条记录') && /第 1 至 3 条，共 3 条/.test(text(list)))
  assert.match(cloud.requests.at(-1), /pool_key=&offset=0&limit=50&kind=weapon/)
  assert.match(text(row(list, '示例赠礼')), /额外奖励/); assert.match(text(row(list, '示例旧武器')), /类型待核验/)
  await show(false); assert.doesNotMatch(text(list), /示例赠礼/)
})

test('an incomplete region has no total, and the ship keeps values it cannot convert', async t => {
  const { visit } = await open(t, 'regions')
  const valley = await until(() => table('四号谷地各区域'))
  assert.match(words(document.querySelector('[aria-label=四号谷地的合计]')), /宝箱33 \/ 63.*装备制造模板未知/); assert.match(text(valley), /未知 \/ 3/)
  assert.match(main(), /派驻：没有派驻.*派驻：未提供/); assert.match(main(), /900 ?\/ 未知/); assert.match(main(), /据点 数量未知/)
  visit('#/game/endfield?tab=ship'); await until(() => /总控中枢/.test(main()))
  assert.doesNotMatch(main(), /原始数值 心情/)
  button('显示原始数值').click(); await later()
  assert.match(main(), /心情—.{0,4}超出换算范围.{0,8}原始数值 心情 12000，信赖 未知/); assert.match(main(), /弧光.{0,4}心情0%该休息了/)
  assert.match(main(), /心情—心情未知信赖 亲近 100%/); assert.equal(main().match(/该休息了/g).length, 2, 'an unknown mood and one of exactly 20% are not low')
  assert.match(main(), /培育舱空闲舱室.{0,4}2级.{0,4}没有安排干员/); assert.match(main(), /会客室进驻情况未知.{0,4}等级未知.{0,4}来源没有提供驻守干员/); assert.match(main(), /非官方模型.*不推算现在的状态.*不是游戏里的规则/)
})

test('medals and challenges tell apart nothing found, nothing read and nothing recorded', async t => {
  const cloud = cloudOf(), { visit } = await open(t, 'honor', cloud)
  const medals = () => document.querySelector('[aria-label=已记录的奖章]')
  await until(medals)
  assert.match(main(), /来源成就总数71.*已记录奖章54/); assert.ok(![...document.querySelectorAll('dt')].some(element => text(element) === '已镀层'), 'a partial count would read as the total')
  type(document.querySelector('[aria-label=查找奖章]'), '没有这枚'); await until(() => /没有匹配的奖章/.test(main()))
  button('清除筛选').click(); await until(medals); assert.match(words(row(medals(), '远行者')), /探索，等级 3已镀层/); assert.match(words(row(medals(), '未分类的奖章')), /未提供分类，等级 未知镀层未知/)
  visit('#/game/endfield?tab=challenges'); await until(() => button('战争回响'))
  assert.match(main(), /示例赛季四21星第一周已通关 ≥4 \/ 6 关12星/); assert.match(main(), /危机合约.*历史最高值900挑战次数0次/)
  assert.match(main(), /影拓丰碑.{0,20}更新这次没有更新，显示的是旧数据/); assert.doesNotMatch(main().split('影拓丰碑')[0], /旧数据/)
  button('战争回响').click(); await until(() => /险境.*状态未知/.test(words(sheet())))
  assert.match(words(sheet()), /不代表完整历史/); assert.match(words(sheet()), /示例赛季一.*星数未知/); assert.match(words(sheet()), /已有荣誉首个满星.*27 星合成荣誉首次通关时间未知星数未知/)
  button('关闭', sheet()).click(); await until(() => !sheet())
  cloud.snapshots['sk-1'].combat = { schema_version: 1, reports: [] }
  button('更新显示').click(); await until(() => /暂无同步数据影拓丰碑还没有数据.*不代表没有打过/.test(main())); assert.ok(!button('影拓丰碑'), 'there is nothing to open')
})

test('changing a map filter starts at the first page; a failure says so and shows no older marks', async t => {
  const cloud = cloudOf()
  await open(t, 'map', cloud)
  await until(() => marks())
  button('下一页').click(); await until(() => /第 21 至 40 项，共 130 项/.test(main()))
  await pick('map-type', '矿点'); await until(() => /第 1 至 20 项，共 65 项/.test(main()))
  assert.match(cloud.requests.at(-1), /type_id=ore&offset=0/)
  Array.from(marks().querySelectorAll('button')).find(element => text(element).startsWith('蓝铁矿点')).click(); await until(() => /在山坡北侧/.test(words(sheet())))
  button('关闭', sheet()).click(); await until(() => !sheet())
  cloud.routes['GET /api/public/endfield/map'] = 503
  document.querySelector('#map-query').form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); await until(() => /地图读取失败/.test(main()))
  assert.equal(marks(), undefined)
  button('查询干员').click(); await until(() => /第 1 至 20 项，共 26 项/.test(main()))
  button('武器').click(); await later()
  assert.doesNotMatch(main(), /示例干员 1/, 'the list of another kind is gone')
})

test('a blueprint is deleted only after a yes, and a failed save keeps what was typed', async t => {
  const cloud = cloudOf()
  await open(t, 'blueprints', cloud)
  const remove = await until(() => button('删除“紧凑产线”'))
  remove.click(); await until(() => question.open); assert.match(question.title, /紧凑产线/)
  settleQuestion(false); await later()
  assert.deepEqual(asked(cloud, /^DELETE/), []); assert.match(main(), /紧凑产线/)
  remove.click(); await until(() => question.open); settleQuestion(true)
  await until(() => !/紧凑产线/.test(main())); assert.equal(asked(cloud, /^DELETE .*blueprints\/b1$/).length, 1)

  button('添加蓝图').click(); await until(() => sheet())
  type(sheet().querySelector('#blueprint-name'), '新蓝图'); type(sheet().querySelector('#blueprint-code'), 'NEW-CODE'); await later()
  const path = 'POST /api/accounts/acc-sk/roles/sk-1/endfield/blueprints', save = () => sheet().querySelector('form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }))
  cloud.routes[path] = { status: 409, body: { detail: '蓝图收藏已达 1000 条，请先整理已有收藏' } }
  save(); await until(() => /已达 1000 条/.test(words(sheet())))
  assert.equal(sheet().querySelector('#blueprint-code').value, 'NEW-CODE')
  button('取消', sheet()).click(); await until(() => question.open); settleQuestion(false); await later()
  assert.ok(sheet(), 'the input is still there')
  delete cloud.routes[path]
  save(); await until(() => !sheet() && /新蓝图/.test(main()))
})

test('a code that cannot be copied says how to take it by hand, and an empty notebook offers the first entry', async t => {
  const cloud = cloudOf(), written = []
  let allowed = true
  const before = Object.getOwnPropertyDescriptor(navigator, 'clipboard')
  Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: async value => { if (!allowed) throw new Error('denied'); written.push(value) } } })
  t.after(() => before ? Object.defineProperty(navigator, 'clipboard', before) : delete navigator.clipboard)
  await open(t, 'blueprints', cloud)
  await until(() => button('复制“紧凑产线”的分享码')); button('复制“紧凑产线”的分享码').click()
  await until(() => button('已复制“紧凑产线”的分享码')); assert.deepEqual(written, ['EFO01-EXAMPLE-0001'])
  allowed = false; button('复制“药剂装配，自动补料”的分享码').click()
  await until(() => /请选中上面的分享码手动复制/.test(main()))
  assert.equal(button('已复制“紧凑产线”的分享码'), undefined)
  cloud.routes['GET /api/accounts/acc-sk/roles/sk-1/endfield/blueprints'] = { items: [] }
  button('删除“紧凑产线”').click(); await until(() => question.open); settleQuestion(true)
  await until(() => /还没有收藏蓝图/.test(main()))
  button('添加蓝图').click(); await until(() => sheet()); assert.match(words(sheet()), /名称和分享码必须填写/)
})

test('stars belong to the Skland character, whichever entry is selected', async t => {
  const key = 'game-manage:cloud:endfield:user-1:acc-sk:sk-1:favorites:v1', names = () => [...operators().querySelectorAll('.role-name')].map(text)
  const cloud = cloudOf(); cloud.snapshots['sk-1'].account.report.training.items.push({ ...cloud.snapshots['sk-1'].account.report.training.items[0], id: '', name: '编号未知的干员' })
  await open(t, 'operators', cloud); await until(operators)
  assert.ok(!button('收藏 编号未知的干员'))
  button('只看收藏').click(); await until(() => /还没有收藏的角色/.test(main())); button('清除筛选').click(); await until(operators)
  button('收藏 秋栗').click(); await later()
  assert.ok(!sheet()); assert.equal(names()[0], '秋栗'); assert.deepEqual(JSON.parse(localStorage.getItem(key)), ['op-10'])
  button('秋栗，查看配装').click(); await until(() => sheet() && button('已收藏', sheet())); button('已收藏', sheet()).click(); await later()
  assert.ok(button('收藏', sheet())); assert.deepEqual(JSON.parse(localStorage.getItem(key)), [])
})
