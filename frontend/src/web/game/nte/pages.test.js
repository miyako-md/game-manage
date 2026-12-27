import test from 'node:test'
import assert from 'node:assert/strict'
import { button, openApp, text, until } from '../../test-utils/app.js'
import { createFakeCloud } from '../../test-utils/fake-cloud.js'
import { fakeNte } from '../../test-utils/fake-nte.js'

const OWN = '/api/accounts/acc-nte/roles/nte-1/', FAVORITES = 'game-manage:cloud:nte:user-1:acc-nte:nte-1:favorites:v1'
const pause = (time = 40) => new Promise(resolve => setTimeout(resolve, time))
const all = (selector, node = document.body) => [...node.querySelectorAll(selector)]
const block = title => all('section').find(section => section.querySelector('h2') && text(section.querySelector('h2')) === title)
const sheet = () => document.querySelector('[role=dialog]')
const asked = (cloud, pattern) => cloud.requests.filter(request => pattern.test(request))
const names = () => all('[aria-label=我的角色] .role-name', block('角色练度')).map(text)
async function open(t, tab, change = () => {}, options = {}) {
  const now = Date.now(), cloud = createFakeCloud({ now, games: fakeNte(now) })
  change(cloud, now)
  const app = await openApp(t, { cloud, hash: `#/game/nte?tab=${tab}`, ...options })
  await until(() => document.querySelector('nav[aria-label="异环的栏目"]'), 'the game page')
  return app
}
const type = async (label, value) => { const field = document.querySelector(`input[aria-label="${label}"]`); field.value = value; field.dispatchEvent(new Event('input', { bubbles: true })); await pause() }
/** Picks one entry of a menu the way a mouse does. */
async function pick(label, option) {
  document.querySelector(`button[aria-label="${label}"]`).dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerType: 'mouse' }))
  const item = await until(() => all('[role=option]').find(element => text(element) === option), option)
  item.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, button: 0, pointerType: 'mouse' })); await pause()
}

test('the overview says 未知 for what the source left out, and an older shape is not read', async t => {
  await open(t, 'overview', cloud => { cloud.snapshots['nte-1'].record = { cards: [{ nickname: '旧格式名片' }] } })
  await until(() => block('账号档案') && /示例鉴定师/.test(text(block('账号档案'))))
  assert.match(text(block('账号档案')), /房产3 \/ 8/); assert.match(text(block('账号档案')), /载具4 \/ 未知/)
  assert.match(text(block('成就')), /收藏未知 \/ 90/); assert.match(text(block('成就')), /引力61 \/ 53已达目标/)
  assert.match(text(block('日常和周常')), /今天日常活跃做完了.*本周周本还剩 2 次.*都市活力86 \/ 100/); assert.match(text(), /本性像素上限 240已满，不再恢复/)
  assert.match(text(block('探索度')), /新赫兰1768 \/ 1500100%.*还没有公布目标的示例区域25 \/ 未知未知/)
  assert.ok(document.querySelector('[role=img][aria-label="载具：未知"]'), 'the meter names the unknown instead of drawing a zero')
  assert.match(text(block('社区名片')), /格式已经更新/); assert.doesNotMatch(text(), /旧格式名片/)
})

test('a failed reading keeps the old numbers but claims neither 已满 nor 已完成', async t => {
  await open(t, 'overview', cloud => { cloud.overrides['nte-1:stamina'] = { state: 'error', error: '来源没有响应', stale: true, fetched_at: '2026-01-01T08:00:00+08:00' } })
  const day = await until(() => block('日常和周常') && /日常活跃/.test(text(block('日常和周常'))) && block('日常和周常'))
  assert.match(text(day), /没有更新.*上次读取时已完成.*上次读取时还剩 2 次/); assert.doesNotMatch(text(), /已满|做完了/)
})

test('filters narrow the roster, and up to four characters stay chosen for comparison across them', async t => {
  await open(t, 'characters')
  await until(() => block('角色练度') && names().length === 15)
  assert.deepEqual(names().slice(1, 3), ['真红', '伊洛伊'], 'newest first'); assert.equal(names().at(-1), '编号未知的角色')
  const box = name => document.querySelector(`[aria-label="对比 ${name}"]`)
  assert.ok(!box('真红'), 'a card opens its panel until choosing starts')
  button('对比').click(); await pause()
  box('真红').click(); await pause()
  assert.equal(button('查看对比').disabled, true)
  await type('搜索角色', 'zaowu')
  assert.deepEqual(names(), ['早雾'])
  box('早雾').click(); await type('搜索角色', '')
  button('暗').click(); await pause()
  assert.deepEqual(names(), ['安魂曲'])
  box('安魂曲').click(); await pause()
  button('清除筛选').click(); await pause()
  box('明音').click(); await pause()
  assert.equal(box('浔').disabled, true, 'a fifth cannot be chosen')
  button('查看对比').click()
  const table = await until(() => sheet()?.querySelector('table'))
  assert.deepEqual(all('thead th', table).slice(1).map(text), ['真红', '早雾', '安魂曲', '明音'])
  assert.deepEqual(all('tr', table).filter(row => row.querySelector('th') && text(row.querySelector('th')) === '等级').map(row => all('td', row).map(text))[0], ['80', '80', '未提供', '80'])
  button('移出对比 早雾', sheet()).click(); await pause()
  assert.equal(box('浔').disabled, false)
})

test('a star changes only its own entry in what other tabs stored, and follows them', async t => {
  await open(t, 'characters', undefined, { storage: { [FAVORITES]: '["1003"]' } })
  const star = await until(() => button('收藏 真红'))
  assert.ok(button('取消收藏 早雾'))
  // Another tab starred 9999 and this one has not heard of it yet.
  localStorage.setItem(FAVORITES, '["1003","9999"]')
  star.click(); await pause()
  assert.deepEqual(JSON.parse(localStorage.getItem(FAVORITES)), ['1003', '9999', '1076'])
  localStorage.setItem(FAVORITES, '["1076"]')
  dispatchEvent(new StorageEvent('storage', { key: FAVORITES })); await pause()
  assert.ok(button('收藏 早雾')); assert.ok(button('取消收藏 真红'))
  assert.equal(names()[0], '真红', 'the starred one leads')
  button('只看收藏').click(); await pause()
  assert.deepEqual(names(), ['真红'])
  // Without storage the choice still holds on this page, and is not lost to an older stored one.
  const real = localStorage, swap = value => Object.defineProperty(globalThis, 'localStorage', { configurable: true, writable: true, value })
  swap({ getItem: key => real.getItem(key), setItem() { throw new Error('denied') } }); t.after(() => swap(real))
  button('只看收藏').click(); await pause(); button('收藏 早雾').click(); await pause()
  assert.match(text(), /收藏保存失败/)
  dispatchEvent(new StorageEvent('storage', { key: FAVORITES })); await pause()
  assert.ok(button('取消收藏 早雾'))
  swap(real)
  button('收藏 伊洛伊').click(); await pause()
  assert.deepEqual(JSON.parse(localStorage.getItem(FAVORITES)), ['1076', '1003', '1075'])
})

test('the public guides stay in reach when the roster could not be read', async t => {
  await open(t, 'characters', cloud => { cloud.overrides['nte-1:roles'] = { payload: null, fetched_at: null, state: 'auth_expired', error: 'auth_expired', stale: true } })
  await until(() => /角色数据读取失败/.test(text())); assert.doesNotMatch(text(), /共 0 名/)
  button('角色攻略').click(); await until(() => block('角色攻略')); assert.equal(location.hash, '#/game/nte?tab=guides')
})

test('the reviewed list keeps the cartridge and drives separate from the original scoring tool', async t => {
  await open(t, 'characters', cloud => {
    cloud.overrides['nte-1:roles'] = { role_progress: { 1003: {
      title: '早雾', lines: ['空幕词条潜力小计 76.47'], marks: [
        { position: 1, limit: 100, score: '76.47', grade: 'SSS', main: 'ok', tip: '', tones: ['high', 'none', 'low'] },
      ],
    } } }
  })
  ;(await until(() => button('查看 早雾 的面板'))).click()
  const gear = await until(() => sheet()?.querySelector('section[aria-label="卡带与驱动"]'))
  assert.match(text(gear), /76\.47 \/ 100 分SSS/)
  assert.doesNotMatch(text(gear), /116\.05/)
  assert.equal(gear.querySelectorAll('li [data-weight="high"]').length, 1)
  assert.equal(gear.querySelectorAll('li [data-weight="low"]').length, 1)
  button('原有评分', gear).click()
  await until(() => /116\.05/.test(text(gear)))
  assert.doesNotMatch(text(gear), /76\.47/)
  button('管家推荐', gear).click()
  await until(() => /76\.47/.test(text(gear)))
  assert.doesNotMatch(text(gear), /116\.05/)
})

test('a character opens beside the list, credits the unofficial weights and follows a new reading', async t => {
  const { cloud } = await open(t, 'characters')
  ;(await until(() => button('查看 早雾 的面板'))).click()
  await until(() => sheet() && /异环工坊/.test(text(sheet())), 'the score of the pieces')
  assert.match(text(sheet()), /默认评分，非官方.*默认权重，非官方。权重配置来自：异环工坊/)
  const pieces = all('section[aria-label="卡带与驱动"] li', sheet()).map(text)
  assert.match(pieces[0], /116\.05 \/ 150 分SSS.*等级 20，满分 150/); assert.match(pieces[4], /等级 未知/); assert.doesNotMatch(pieces[4], / \/ 20|满分/)
  assert.doesNotMatch(text(sheet()), /效果说明|Effect2/)
  const entries = cloud.snapshots['nte-1'].roles.entries
  cloud.snapshots['nte-1'].roles = { schema_version: 1, entries: entries.map(role => role.id === '1003' ? { ...role, level: 81 } : role) }
  button('更新显示').click()
  await until(() => /等级81/.test(text(sheet())), 'the new level')
  cloud.snapshots['nte-1'].roles = { schema_version: 1, entries: [] }
  button('更新显示').click()
  await until(() => /还没有角色/.test(text()) && (!sheet() || sheet().dataset.state === 'closed'), 'the sheet to close')
})

test('a panel is named after its character, takes the focus and gives it back to its card; a comparison asked for in it closes first', async t => {
  await open(t, 'characters')
  const card = await until(() => button('查看 早雾 的面板')); card.focus(); card.click(); await until(() => sheet()?.querySelector('section[aria-label="卡带与驱动"]'))
  assert.equal(text(document.getElementById(sheet().getAttribute('aria-labelledby'))), '早雾'); assert.ok(document.getElementById(sheet().getAttribute('aria-describedby')))
  await until(() => sheet().contains(document.activeElement), 'the focus in the panel')
  const escape = () => document.activeElement.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }))
  const ask = button('和别人对比', sheet()); ask.focus(); ask.click(); await pause()
  button('和真红对比', sheet()).click()
  const table = await until(() => all('[role=dialog] table').find(element => /角色对比/.test(text(element.closest('[role=dialog]').querySelector('h2'))))); assert.deepEqual(all('thead th', table).slice(1).map(text), ['早雾', '真红'])
  await until(() => table.closest('[role=dialog]').contains(document.activeElement), 'the focus in the comparison')
  escape(); await until(() => !table.isConnected && document.activeElement === ask, 'the focus on the button of the panel')
  escape(); await until(() => !sheet() && document.activeElement === card, 'the focus on the card')
})

test('?tab=guides opens the guides, stays in the address and leads back to the roster', async t => {
  const { cloud } = await open(t, 'guides')
  await until(() => block('角色攻略') && /早雾的培养攻略/.test(text()))
  await pause(); assert.equal(location.hash, '#/game/nte?tab=guides')
  assert.equal(text(document.querySelector('nav[aria-label="异环的栏目"] [aria-current=page]')), '角色')
  assert.match(text(block('角色攻略')), /作者发布了更新的版本.*下面的摘要仍按旧版原图整理/)
  assert.ok(asked(cloud, /GET \/api\/public\/nte\/guides\/sources\/1/).length)
  await type('查找攻略', '副C')
  assert.deepEqual(all('li button[aria-current]', block('角色攻略')).map(element => text(element.querySelector('.font-medium:not([aria-hidden])'))), ['主角·零'])
  await type('查找攻略', '')
  button('查看我的早雾').click()
  await until(() => sheet()?.querySelector('section[aria-label="卡带与驱动"]'))
  assert.equal(text(document.getElementById(sheet().getAttribute('aria-labelledby'))), '早雾')
  assert.ok(button('培养攻略', sheet()), 'the panel is shown, the guide is one press away')
  location.hash = '#/game/nte?tab=characters'
  await until(() => block('角色练度'))
})

test('a late guide source is dropped, a failed one says so, and a character without a guide gets no other', async t => {
  let release
  const { cloud, visit } = await open(t, 'guides', cloud => {
    cloud.routes['GET /api/public/nte/guides/sources/1'] = () => new Promise(resolve => { release = resolve })
    cloud.routes['GET /api/public/nte/guides/sources/2'] = () => ({ status: 502, body: { detail: '原帖暂时无法读取，请稍后重试' } })
  })
  await until(() => release && /早雾的培养攻略/.test(text()))
  all('li button[aria-current]').find(element => /明音/.test(text(element))).click()
  await until(() => /明音的培养攻略/.test(text()) && /暂时无法读取/.test(text()))
  release({ id: 1, images: ['https://bbs-upload.tajiduo.com/1.png'], paragraphs: ['迟到的原帖文字'], fetched_at: null }); await pause()
  assert.doesNotMatch(text(), /迟到的原帖文字/)
  assert.match(text(), /还没有整理成文字.*第 1、2 页是这个角色/)
  visit('#/game/nte?tab=characters')
  ;(await until(() => button('薄荷 的攻略'))).click()
  await until(() => /还没有这个角色的攻略.*不会拿来代替/.test(text(sheet() || document.body)))
  assert.equal(asked(cloud, /GET \/api\/public\/nte\/guides$/).length, 1, 'the catalog is read once')
})

/** One line of a panel that opens, by its title. */
const fold = title => all('details').find(element => element.querySelector('summary h3') && text(element.querySelector('summary h3')) === title)

test('community numbers never become a pity; the ledger shows a lower bound with ≥ and the unknown as unknown', async t => {
  const { cloud } = await open(t, 'gacha')
  await until(() => block('社区统计') && block('逐抽账本') && /≥7 抽/.test(text(block('逐抽账本'))))
  assert.deepEqual(all('h2').map(text), ['这一轮', '最近的 S 级', '抽卡规划', '社区统计', '逐抽账本'])
  assert.ok(all('details', block('逐抽账本')).includes(fold('分池统计')) && fold('逐抽记录'), 'the records stand behind lines of the ledger')
  assert.ok(all('details').every(element => !element.open), 'nothing is open at first')
  const community = text(block('社区统计'))
  assert.match(community, /不能用来推算保底/); assert.match(community, /弧盘研募803未知来源没有给出保底/); assert.match(community, /联动棋盘未知未知未知/)
  assert.doesNotMatch(community, /≥|当前垫抽 |距.{0,6}保底最多/)
  const rows = all('li', block('逐抽账本')).filter(row => /当前垫抽/.test(text(row))).map(text)
  assert.match(rows[0], /弧盘研募.*当前垫抽 ≥7 抽距 S 保底未知/)
  assert.match(rows[1], /神秘盲盒.*计数抽取的次数未知.*当前垫抽 未知/); assert.equal(button('设置神秘盲盒的规则'), undefined); assert.ok(button('设置弧盘研募的规则'))
  assert.match(rows[2], /限定角色棋盘.*当前垫抽 12 抽距你设的 S 保底最多 78 抽/)
  button('同步社区统计').click()
  await until(() => asked(cloud, /^POST .*refresh/).length)
  assert.deepEqual(asked(cloud, /^POST .*refresh/), [`POST ${OWN}refresh/gacha`], 'only the community statistics are asked for')
})

test('the current round comes from the imported pulls alone; without them the averages of the community stand there', async t => {
  const { cloud, visit } = await open(t, 'gacha')
  const now = await until(() => block('这一轮'))
  await until(() => /保底上限 90 抽/.test(text(now)))
  assert.match(text(now), /12 抽没出 S 级.*最多还要78抽已有记录平均44抽/)
  assert.deepEqual(all('li', block('最近的 S 级')).map(row => text(row.querySelector('p'))), ['真红', '伊洛伊', '明音', '海月', '浔', '娜娜莉', '穿过胭红蜃景', '错误的门', '名称待核验'], 'characters lead, newest first')
  cloud.routes[`GET ${OWN}nte/gacha/summary`] = () => ({ total_records: 0, pools: [], analytics: { pools: [] } })
  visit('#/game/nte?tab=teams'); await until(() => block('官方配队')); visit('#/game/nte?tab=gacha')
  const average = await until(() => block('平均出 S'))
  assert.match(text(average), /53\.6 抽出一个 S 级.*近期评价一般过路人.*社区不提供当前垫抽，导入逐抽记录后能看到/); assert.doesNotMatch(text(average), /最多还要|没出 S/)
  button('导入记录', average).click(); await until(sheet)
})

test('an empty ledger, a failed one and one that answers after leaving', async t => {
  let release
  const { cloud, visit } = await open(t, 'gacha', cloud => { cloud.routes[`GET ${OWN}nte/gacha/summary`] = () => ({ status: 503, body: { detail: '账本暂时不可用' } }) })
  await until(() => /账本读取失败账本暂时不可用/.test(text()))
  assert.match(text(block('平均出 S')), /账本读取失败，暂时看不到当前垫抽/); assert.doesNotMatch(text(), /还没有(逐抽|抽卡)记录/)
  assert.doesNotMatch(text(block('逐抽账本')), /已保存|0 条/, 'nothing is claimed about an unread ledger')
  cloud.routes[`GET ${OWN}nte/gacha/summary`] = () => new Promise(resolve => { release = resolve })
  button('重新读取').click()
  await until(() => release)
  visit('#/game/nte?tab=teams')
  await until(() => block('官方配队'))
  const before = cloud.requests.length
  release({ total_records: 987, pools: [], analytics: { pools: [] } }); await pause()
  assert.equal(cloud.requests.length, before, 'nobody reads on for a page that is gone'); assert.doesNotMatch(text(), /987/)
  cloud.routes[`GET ${OWN}nte/gacha/summary`] = () => ({ total_records: 0, pools: [], analytics: { pools: [] } })
  visit('#/game/nte?tab=gacha')
  await until(() => /还没有逐抽记录/.test(text()))
})

test('rows of one pool never stand under another one that could not be read', async t => {
  let broken = false
  await open(t, 'gacha', cloud => {
    const read = cloud.routes[`GET ${OWN}nte/gacha/records`] ?? fakeNte(cloud.now)[0].routes['GET nte/gacha/records']
    cloud.routes[`GET ${OWN}nte/gacha/records`] = (body, url) => broken ? 503 : read(body, url)
  })
  await until(() => fold('逐抽记录')?.querySelector('tbody tr'))
  broken = true
  const [first, second] = await (async () => { const trigger = document.querySelector('button[aria-label="逐抽记录的卡池"]'); trigger.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerType: 'mouse' })); return until(() => { const found = all('[role=option]'); return found.length > 1 && found }) })()
  assert.ok(first); second.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, button: 0, pointerType: 'mouse' }))
  await until(() => /没有可以显示的记录/.test(text(fold('逐抽记录'))))
  assert.equal(fold('逐抽记录').querySelector('tbody tr'), null)
})

test('an import is written only after a preview and a confirmation; changing a statement voids the preview', async t => {
  const { cloud } = await open(t, 'gacha'), sent = []
  const handle = cloud.handle
  cloud.handle = (method, path, body) => { if (method === 'POST' && /nte\/gacha/.test(path)) sent.push([path.split('/').at(-1), body]); return handle(method, path, body) }
  ;(await until(() => button('导入记录'))).click()
  const input = await until(() => sheet()?.querySelector('input[type=file]'))
  const choose = async (name, content) => { Object.defineProperty(input, 'files', { configurable: true, value: [new File([content], name, { type: 'application/json' })] }); input.dispatchEvent(new Event('change', { bubbles: true })); await pause() }
  const confirmButton = () => button('确认导入到当前角色', sheet())
  await choose('坏的.json', '{')
  assert.match(text(sheet()), /不是有效的 JSON/); assert.equal(button('校验并预览', sheet()).disabled, true)
  await choose('记录.json', '{"format":"nte-history-export","format_version":1,"records":[{},{},{}]}')
  button('校验并预览', sheet()).click()
  await until(confirmButton)
  assert.match(text(sheet()), /文件里3 条新增2 条重复1 条/)
  assert.equal(confirmButton().disabled, true, 'the file does not say whose it is')
  all('fieldset label [role=checkbox]', sheet()).at(-1).click(); await pause()
  assert.equal(confirmButton(), undefined)
  button('校验并预览', sheet()).click()
  await until(() => confirmButton() && !confirmButton().disabled)
  assert.deepEqual(sent.map(([path]) => path), ['preview', 'preview'], 'nothing is written yet')
  confirmButton().click()
  await until(() => /导入完成：新增 2 条，重复 1 条/.test(text()))
  assert.deepEqual([sent[2][0], sent[2][1].preview_id, sent[2][1].identity_confirmed, sent[2][1].latest_confirmed], ['import', 'ticket-1', true, false])
  await until(() => /已保存 132 条记录/.test(text(block('逐抽账本'))))
})

test('a large ledger is exported in parts from where the server stopped, and a rule needs a check in the game', async t => {
  const { cloud } = await open(t, 'gacha'), saved = []
  t.mock.method(URL, 'createObjectURL', () => 'blob:test'); t.mock.method(URL, 'revokeObjectURL', () => {})
  t.mock.method(window.HTMLAnchorElement.prototype, 'click', function () { saved.push(this.download) })
  await until(() => button('导出') && !button('导出').disabled)
  button('导出').click()
  const parts = await until(() => sheet()?.querySelector('[role=checkbox]'))
  parts.click(); await pause()
  all('button', sheet()).find(element => text(element) === '导出').click()
  ;(await until(() => button('导出下一段', sheet()))).click()
  await until(() => /已经到末尾/.test(text(sheet())))
  assert.deepEqual(asked(cloud, /gacha\/export/).map(request => new URL(request.split(' ')[1], 'http://x').searchParams.get('offset')), ['0', '90'])
  assert.deepEqual(saved, ['nte-gacha-nte-1-from-1.json', 'nte-gacha-nte-1-from-91.json'])
  button('关闭', sheet()).click(); await until(() => !sheet())

  button('设置弧盘研募的规则').click()
  const limit = await until(() => document.getElementById('rule-limit'))
  const fill = (id, value) => { const field = document.getElementById(id); field.value = value; field.dispatchEvent(new Event('input', { bubbles: true })) }
  fill('rule-limit', '80'); fill('rule-note', '游戏内规则'); await pause()
  assert.ok(limit); assert.equal(button('保存规则').disabled, true)
  sheet().querySelector('[role=checkbox]').click(); await pause()
  let body
  const handle = cloud.handle
  cloud.handle = (method, path, sent) => { if (method === 'POST') body = sent; return handle(method, path, sent) }
  sheet().querySelector('form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }))
  await until(() => /规则已保存/.test(text()))
  assert.deepEqual(body, { pool_id: 'Arc_MiracleBox', s_hard_pity: 80, reset_reward_type: 'arc', source_note: '游戏内规则', confirmed: true })
})

test('assets keep an unknown owner apart; details open beside the list and speak the words of the game', async t => {
  await open(t, 'assets')
  await until(() => block('载具') && /街道之星/.test(text(block('载具'))) && block('探索') && /新赫兰/.test(text(block('探索'))))
  assert.match(text(block('房产')), /已拥有 3 \/ 8.*已入住 3 人海景公寓早雾、娜娜莉、角色 1999，家具 ≥2 \/ 4/); assert.match(text(block('房产')), /状态未知状态没有提供的示例房产/)
  assert.match(text(block('载具')), /已拥有 4 \/ 未知.*街道之星展示中146极速/)
  // What is not owned waits in a list of its own. A car the source says nothing about waits there too, but is counted and named apart.
  const missing = block('载具').querySelector('details')
  assert.match(text(missing), /^还没拥有的 4 辆，状态未知的 1 辆.*示例小电驴未拥有45极速/)
  assert.match(text(missing), /资料不全的示例载具状态未知/); assert.match(text(missing), /花篮自行车未拥有$/, 'a placeholder below zero is no speed')
  button('查找房产').click(); await pause()
  await pick('按拥有状态筛选房产', '未拥有')
  assert.match(text(block('房产')), /显示 1 \/ 5 项未拥有山间别墅$/)
  button('收起房产的查找').click(); await pause()
  assert.match(text(block('房产')), /海景公寓/)
  button('查找载具').click(); await pause(); await type('搜索载具', '超跑')
  assert.equal(block('载具').querySelector('details'), null); assert.match(text(block('载具')), /显示 1 \/ 9 项示例超跑未拥有267极速$/)
  button('收起载具的查找').click(); await pause()
  all('button', block('载具')).find(element => /街道之星/.test(text(element))).click()
  await until(sheet)
  assert.match(text(sheet()), /街道之星展示中.*极速146 km\/h.*车辆耐久来源未说明.*制动40 \/ 未知.*轮胎装饰/); assert.doesNotMatch(text(sheet()), /evmt_tyre|paint-red|v008/)
  assert.match(text(block('探索')), /新赫兰100%1768 \/ 1500已达目标/); assert.match(text(block('探索')), /港湾0%0 \/ 800/); assert.match(text(block('探索')), /示例区域—25 \/ 未知/)
})

test('official teams: search, a description kept as text, only safe pictures; empty and failed say so', async t => {
  const { cloud } = await open(t, 'teams', cloud => { cloud.snapshots['nte-1'].teams.entries[1] = { id: 'x', name: '示例组合', description: '<img onerror="bad">说明', icon_url: 'javascript:bad', image_urls: ['https://example.invalid/team.png', 'data:image/png,bad'] } })
  await until(() => block('官方配队') && /早雾配队/.test(text(block('官方配队'))))
  // Only characters the words name stand in the picture; the second one is not in the title.
  assert.match(text(all('li button', block('官方配队'))[0]), /^早雾残虹早雾配队2 张原图/)
  await type('搜索配队', '说明')
  all('li button', block('官方配队')).find(element => /示例组合/.test(text(element))).click()
  await until(sheet)
  assert.match(text(sheet()), /<img onerror="bad">说明/)
  assert.deepEqual(all('a', sheet()).map(link => link.getAttribute('href')), ['https://example.invalid/team.png'])
  cloud.snapshots['nte-1'].teams = { schema_version: 1, entries: [] }
  button('更新显示').click()
  await until(() => /目前没有官方配队推荐/.test(text()))
  cloud.overrides['nte-1:teams'] = { payload: null, state: 'error', error: '读取超时' }
  button('更新显示').click()
  await until(() => /官方配队读取失败/.test(text()))
})

test('the page with everything follows the order of the tabs and leaves out what the account does not have', async t => {
  await open(t, 'all', cloud => { cloud.accounts.find(account => account.provider === 'tajiduo').capabilities = ['account', 'gacha', 'roles', 'vehicles'] })
  await until(() => block('载具') && block('角色练度') && block('账号档案') && block('公告与资讯'))
  const titles = all('h2').map(text), order = ['账号档案', '角色练度', '抽卡规划', '社区统计', '逐抽账本', '载具', '公告与资讯']
  assert.deepEqual(titles.filter(title => order.includes(title)), order)
  assert.ok(!titles.some(title => ['日常和周常', '探索度', '成就', '房产', '探索', '官方配队'].includes(title)))
  // The two halves of the characters switch here without leaving this page.
  button('角色攻略', block('角色练度')).click()
  await until(() => block('角色攻略'))
  assert.equal(location.hash, '#/game/nte?tab=all')
  button('我的角色').click(); await until(() => block('角色练度'))
  assert.equal(location.hash, '#/game/nte?tab=all')
})

test('changing a saved play never borrows grades from a different setup', async t => {
  const path = `PUT ${OWN}assessment/nte/1003/play`
  let fake
  await open(t, 'characters', cloud => {
    fake = cloud
    cloud.overrides['nte-1:roles'] = { role_progress: { 1003: {
      title: '异环 · 早雾 · 兼顾输出', lines: ['空幕词条潜力小计 76.47'],
      marks: [{ position: 1, limit: 100, score: '76.47', grade: 'SSS', main: 'ok', tip: '', tones: ['high', 'none', 'low'] }],
      play: '兼顾输出', plays: [{ play: '兼顾输出' }, { play: '纯辅助',
        report: { title: '异环 · 早雾 · 纯辅助', lines: ['角色 70 级，等级小计 17.47 / 20'] } }],
    } } }
    cloud.routes[path] = 409
  })
  ;(await until(() => button('查看 早雾 的面板'))).click()
  const group = await until(() => sheet()?.querySelector('[aria-label="评分玩法"]'), 'play options')
  const gear = sheet().querySelector('section[aria-label="卡带与驱动"]')
  assert.equal(button('兼顾输出', group).getAttribute('aria-pressed'), 'true')
  button('纯辅助', group).click()
  await until(() => text(sheet()).includes('玩法没能保存'), 'unchanged after failed write')
  assert.match(text(gear), /76\.47/)
  fake.routes[path] = body => { assert.deepEqual(body, { play: '纯辅助' }); return body }
  button('纯辅助', group).click()
  await until(() => text(sheet()).includes('17.47'), 'switch to support')
  assert.doesNotMatch(text(gear), /76\.47|116\.05|SSS/)
  assert.equal(gear.querySelectorAll('[data-weight="high"]').length, 0)
  assert.equal(button('纯辅助', group).getAttribute('aria-pressed'), 'true')
  assert.equal(fake.requests.filter(x => x === path).length, 2)
  assert.equal(asked(fake, /PUT .*\/model$/).length, 0)
  fake.routes[path] = body => body
  button('兼顾输出', group).click()
  await until(() => text(gear).includes('76.47'), 'restore marks')
  assert.doesNotMatch(text(sheet()), /17\.47|玩法没能保存/)
})
