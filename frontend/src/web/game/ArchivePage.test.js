import { heroArt } from '../app/art.js'
import { archiveCovers } from '../../archive-games.js'
import test from 'node:test'
import assert from 'node:assert/strict'
import { button, openApp, question, settleQuestion, text, until } from '../test-utils/app.js'
import { createFakeCloud, fakeAccounts } from '../test-utils/fake-cloud.js'
import { settle } from '../test-utils/mount.js'

const rail = 'star_rail', ark = 'arknights'
const record = { id: '9250000000000000001', pool: '11', banner: '角色活动跃迁', name: '希儿', rank: 5, time: '2026-01-02 12:00:00', order: 0 }
const profile = { uid: '123', timezone: 8, revision: 'initial', records: [record] }
const field = label => document.querySelector('#main [aria-label="' + label + '"]')
const main = () => document.getElementById('main')
async function input(label, value) {
  const node = field(label)
  assert.ok(node, label)
  node.value = String(value)
  node.dispatchEvent(new Event(node.tagName === 'SELECT' ? 'change' : 'input', { bubbles: true }))
  await settle()
}
async function pick(label, name) {
  field(label).dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerType: 'mouse' }))
  const target = await until(() => [...document.querySelectorAll('[role=option]')].find(el => text(el) === name))
  target.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, button: 0, pointerType: 'mouse' }))
  await settle()
}
async function upload(data) {
  const file = main().querySelector('input[type=file][accept*="json"]')
  Object.defineProperty(file, 'files', { value: [new File([JSON.stringify(data)], 'draws.json')], configurable: true, writable: true })
  file.dispatchEvent(new Event('change', { bubbles: true }))
  await settle()
}
async function start(t, game, tab, initial = [], accounts = []) {
  const cloud = createFakeCloud({ accounts, snapshots: {} }), base = '/api/draw-archive/' + game + '/'
  const saved = new Map(initial.map(p => [p.uid, p])), writes = []
  cloud.routes['GET ' + base + 'profiles'] = () => ({ profiles: [...saved.values()].map(({ uid }) => ({ uid })) })
  for (const uid of ['123', '456', '789']) cloud.routes['GET ' + base + 'profiles/' + uid] = () => saved.get(uid)
  for (const action of ['preview', 'import', 'plan', 'delete']) {
    cloud.routes['POST ' + base + action] = body => {
      writes.push([action, body])
      if (action === 'preview') return { added: 1, duplicates: 2, conflicts: body.uid === '456' ? 1 : 0, preview_id: 'preview-one' }
      if (action === 'import') { saved.set(body.uid, { ...body, revision: 'saved' }); return { added: 1, duplicates: 2 } }
      if (action === 'delete') saved.delete(body.uid)
      return { ok: true, revision: 'new' }
    }
  }
  const { visit } = await openApp(t, { cloud, hash: '#/game/' + game + '?tab=' + tab })
  await until(() => main()?.querySelector('h1'))
  await settle()
  return { writes, cloud, visit }
}

test('official Warp page only opens by choice, reloads in place and never sends login details to the site', async t => {
  const { cloud, writes } = await start(t, rail, 'gacha')
  const frame = () => main().querySelector('iframe')
  assert.equal(frame(), null)
  assert.equal(button('本机连接', main()), undefined)
  await input('官方跃迁统计区服', 'os')
  assert.equal(frame(), null)
  button('查看官方统计', main()).click()
  await settle()
  const first = frame()
  assert.match(first.getAttribute('src'), /^https:\/\/act\.hoyolab\.com\/sr\/event\/gt-aio\/gacha-records\//)
  assert.equal(first.getAttribute('referrerpolicy'), 'no-referrer')
  const help = () => main().querySelector('a[href*="/article/"]')
  assert.equal(help().getAttribute('href'), 'https://www.hoyolab.com/article/46452547')
  assert.doesNotMatch(text(main()), /微信「崩坏星穹铁道官方」/)
  assert.doesNotMatch(first.getAttribute('sandbox'), /allow-top-navigation/)
  button('刷新跃迁统计', main()).click()
  await settle()
  assert.notEqual(frame(), first)
  await input('官方跃迁统计区服', 'cn')
  assert.match(frame().getAttribute('src'), /^https:\/\/act\.mihoyo\.com\//)
  assert.equal(help().getAttribute('href'), 'https://www.miyoushe.com/sr/article/77765524')
  assert.match(text(main()), /微信「崩坏星穹铁道官方」/)
  const third = frame()
  button('更新显示', main()).click()
  await settle()
  assert.ok(frame() === third, 'cache reload leaves the official frame alone')
  button('收起', main()).click()
  await settle()
  assert.equal(frame(), null)
  assert.deepEqual(writes, [])
  assert.ok(!cloud.requests.some(x => /\/(link|portal|connection)$/.test(x)))
})

test('an active website passport can be chosen explicitly and only an approved role starts a sync', async t => {
  const base = '/api/draw-archive/arknights/'
  const { cloud, writes } = await start(t, ark, 'gacha', [], fakeAccounts().filter(row => row.provider === 'hypergryph'))
  const source = { account_id: 'acc-hg', role_id: 'end-1', display_name: '终末地用户', game_uid: '900001', channel: 'official' }
  const role = { uid: '123', display_name: '测试博士', channel: 'official' }
  const saved = { ...role, revision: 'rev-a', source: 'endfield' }
  const calls = []
  cloud.routes['POST ' + base + 'connection'] = body => {
    calls.push(body)
    switch (body.action) {
      case 'sources': return { sources: [source] }
      case 'endfield': return { state: 'roles', attempt: 'select-one', roles: [role] }
      case 'bind':
        cloud.routes['GET ' + base + 'profiles'] = { profiles: [{ uid: '123' }], passport: { connection: saved } }
        return { connection: saved }
      case 'refresh':
      case 'rescan':
        return { history: { uid: '123', list: [{ category: 'normal', poolName: '标准寻访', pos: 0,
          gachaTs: '1768000000001', charName: '能天使', rarity: 5 }] } }
      default: throw Error('Unexpected action')
    }
  }
  button('连接鹰角账号', main()).click()
  await settle()
  assert.match(text(main()), /当前云端服务器/)
  assert.deepEqual(calls, [])
  button('沿用本站终末地授权', main()).click()
  await settle()
  const choose = uid => [...main().querySelectorAll('button')].find(b => text(b).includes(uid)).click()
  choose(source.game_uid)
  await settle()
  assert.deepEqual(calls, [{ action: 'sources' }, { action: 'endfield', account_id: 'acc-hg', role_id: 'end-1' }])
  assert.deepEqual(writes, [])
  choose('测试博士')
  await settle()
  assert.deepEqual(calls[2], { action: 'bind', attempt: 'select-one', uid: '123', channel: 'official' })
  assert.deepEqual(calls[3], { action: 'refresh', revision: 'rev-a' })
  assert.deepEqual(writes.map(x => x[0]), ['preview', 'import'])
  assert.match(text(main()), /能天使/)
  assert.doesNotMatch(JSON.stringify(writes), /acc-hg|select-one|900001|rev-a/)
  button('更新显示', main()).click()
  await settle()
  assert.equal(calls.length, 4, 'updating the display only reloads the saved profile')
  button('刷新寻访记录', main()).click()
  await settle()
  assert.deepEqual(calls[4], { action: 'refresh', revision: 'rev-a' })
  button('导入与备份', main()).click()
  await settle()
  button('重新核对近 90 天', main()).click()
  await settle()
  assert.deepEqual(calls.at(-1), { action: 'rescan', revision: 'rev-a' })
})

test('refreshing the website display never switches or syncs a different connected UID', async t => {
  const base = '/api/draw-archive/arknights/'
  const archived = { ...profile, records: [{ ...record, name: '山', rank: 6, pool: 'normal' }] }
  const { cloud, writes } = await start(t, ark, 'gacha', [archived, { ...archived, uid: '456' }])
  cloud.routes['GET ' + base + 'profiles'] = {
    profiles: [{ uid: '123' }, { uid: '456' }],
    passport: { connection: { uid: '123', revision: 'rev-a', channel: 'official', display_name: '授权角色' } },
  }
  await input('切换 UID', '456')
  for (let i = 0; i < 2; i++) {
    button('更新显示', main()).click()
    await settle()
    assert.equal(field('切换 UID').value, '456')
    assert.match(text(main()), /当前 UID 的档案会保留/)
  }
  assert.equal(cloud.requests.filter(path => path.endsWith('/connection')).length, 0)
  assert.deepEqual(writes, [])
})

test('a disconnected website user never sees a local or other owner’s passport', async t => {
  const foreign = fakeAccounts().filter(a => a.provider === 'hypergryph').map(row => ({ ...row, user_id: 'foreign' }))
  const { cloud } = await start(t, ark, 'gacha', [], foreign)
  button('登录授权', main()).click()
  await settle()
  assert.ok(button('森空岛扫码', main()))
  assert.doesNotMatch(text(main()), /沿用(本站|本机)终末地/)
  assert.ok(!cloud.requests.some(x => x.endsWith('/connection')))
})

test('empty archive opens isolated demo with browsable pools, filters and no writes', async t => {
  const { writes, cloud, visit } = await start(t, rail, 'gacha')
  assert.ok(button('导入记录', main()))
  const hero = main().querySelector('.page-head img')
  assert.equal(hero.getAttribute('src'), heroArt(rail))
  hero.dispatchEvent(new Event('error'))
  await settle()
  assert.equal(hero.getAttribute('src'), archiveCovers.star_rail)
  button('查看演示', main()).click()
  await settle()
  assert.match(text(main()), /549/)
  assert.match(text(main()), /流萤|山|阮•梅/)
  assert.match(text(main()), /最近的五星/)
  assert.ok(main().querySelector('ol img'))
  assert.equal(main().querySelector('svg[width="192"] circle[stroke-dasharray]'), null)
  assert.match(text(main()), /分池统计/)
  await pick('这一轮的卡池', '光锥活动跃迁')
  assert.match(text(field('统计的卡池')), /光锥活动跃迁/)
  assert.match(text(main()), /拂晓之前/)
  field('确认记录连续').click()
  await settle()
  assert.match(text(main()), /保底上限 80 抽/)
  assert.ok(main().querySelector('svg[width="192"] circle[stroke-dasharray]'))
  await pick('统计的卡池', '角色活动跃迁')
  assert.match(text(field('这一轮的卡池')), /角色活动跃迁/)
  assert.doesNotMatch(text(main()), /保底上限/)
  await pick('统计的月份', '2026-07')
  assert.match(text(main()), /当月抽数/)
  assert.doesNotMatch(text(main().querySelector('tbody')), /2026-09/)
  button('逐抽明细', main()).click()
  await settle()
  assert.equal(location.hash, '#/game/star_rail?tab=records')
  assert.equal(main().querySelectorAll('tbody tr').length, 20)
  button('下一页', main()).click()
  await settle()
  assert.match(text(main()), /2\s*\/\s*28/)
  await input('搜索名称或卡池', '希儿')
  assert.equal(main().querySelectorAll('tbody tr').length, 1)
  visit('#/game/star_rail?tab=plan')
  await settle()
  assert.equal(button('保存规划', main()), undefined)
  assert.ok(field('目标抽数').disabled)
  button('导入与备份', main()).click()
  await settle()
  assert.equal(main().querySelector('input[type=file]'), null)
  assert.equal(button('删除档案', main()), undefined)
  button('退出演示', main()).click()
  await settle()
  assert.ok(main().querySelector('input[type=file]'))
  assert.equal(writes.length, 0)
  assert.ok(!cloud.requests.some(url => /\/link$/.test(url)))
})

test('cloud UIGF preview only sends the chosen UID, blocks conflicts, and checks before deletion', async t => {
  const { writes } = await start(t, rail, 'import')
  const list = [{ id: '1683425160001357994', gacha_type: '11', gacha_id: '2001', name: '希儿', item_id: '1001', rank_type: '5', time: record.time }]
  await upload({ info: { version: 'v4.2' }, hkrpg: ['123', '456'].map(uid => ({ uid, timezone: 8, list })), nap: [{ private: 'other-game' }] })
  assert.deepEqual(writes, [])
  await input('导入 UID', '456')
  button('预览记录', main()).click()
  await settle()
  assert.equal(writes[0][1].uid, '456')
  assert.ok(button('确认导入', main()).disabled)
  assert.match(text(main()), /冲突/)
  await input('导入 UID', '123')
  assert.equal(button('确认导入', main()), undefined)
  button('预览记录', main()).click()
  await settle()
  assert.equal(writes[1][1].uid, '123')
  assert.doesNotMatch(JSON.stringify(writes[1][1]), /other-game|"456"/)
  assert.match(text(main()), /重复/)
  button('确认导入', main()).click()
  await settle()
  assert.equal(writes[2][1].preview_id, 'preview-one')
  assert.equal(location.hash, '#/game/star_rail?tab=gacha')
  assert.match(text(main()), /希儿/)
  button('导入与备份', main()).click()
  await settle()
  assert.ok(button('导出 UIGF', main()))
  button('删除档案', main()).click()
  await until(() => question.open)
  assert.match(question.title, /123/)
  settleQuestion(false)
  await settle()
  assert.equal(writes.length, 3)
  button('删除档案', main()).click()
  await until(() => question.open)
  settleQuestion(true)
  await settle()
  assert.deepEqual(writes.at(-1), ['delete', { uid: '123', revision: 'saved' }])
  assert.equal(button('删除档案', main()), undefined)
})

test('Arknights page export without UID needs explicit identity and a fresh preview after edits', async t => {
  const { writes } = await start(t, ark, 'import')
  assert.ok(main().querySelector('a[href="https://ak.hypergryph.com/user/headhunting"]'))
  assert.ok(main().querySelector('a[href="/arknights-history.user.js"]'))
  assert.match(text(main()), /脚本管理器/)
  await upload({ format: 'arknights-page-history', version: 1, list: [
    { poolName: '标准寻访', name: '能天使', pos: 0, rank: 6, ts: '2026-11-23 16:20:30' },
  ] })
  assert.equal(writes.length, 0)
  await input('导入 UID', '789')
  button('预览记录', main()).click()
  await settle()
  assert.equal(writes[0][1].uid, '789')
  assert.equal(writes[0][1].records[0].rank, 6)
  button('截图与补录', main()).click()
  await settle()
  assert.equal(button('确认导入', main()), undefined)
  assert.ok(main().querySelector('input[type=file][accept*="image/png"]'))
  await input('补录 UID', '123')
  await input('逐抽记录', '2026-01-02 19:00:00 6 能天使')
  button('预览记录', main()).click()
  await settle()
  assert.equal(writes[1][1].records[0].name, '能天使')
  assert.ok(button('确认导入', main()))
  await input('逐抽记录', '2026-01-02 19:00:00 6 银灰')
  assert.equal(button('确认导入', main()), undefined)
})

test('changing profile clears continuity and the plan excludes ordinary passes from limited pulls', async t => {
  const { writes } = await start(t, rail, 'gacha', [profile, { ...profile, uid: '789' }])
  field('确认记录连续').click()
  await settle()
  assert.match(text(main()), /最多 90 抽/)
  await input('切换 UID', '789')
  assert.doesNotMatch(text(main()), /最多 90 抽/)
  button('攒抽规划', main()).click()
  await settle()
  await input('目标抽数', 30)
  await input('星琼', 3200)
  await input('星轨专票', 3)
  await input('星轨通票', 15)
  await input('预计新增星琼', 320)
  assert.match(text(main()), /当前缺口\s*7\s*抽/)
  assert.match(text(main()), /预计缺口\s*5\s*抽/)
  button('保存规划', main()).click()
  await settle()
  assert.deepEqual(writes, [['plan', { uid: '789', revision: 'initial', plan: { target: '', currency: 3200, tickets: 3, extra: 15, income: 320, goal: 30 } }]])
})

test('canceling a UID change restores the displayed selection and refresh keeps unsaved edits', async t => {
  const { writes, cloud } = await start(t, rail, 'plan', [profile, { ...profile, uid: '789' }])
  await input('目标名称', '准备复刻')
  await input('切换 UID', '789')
  await until(() => question.open)
  settleQuestion(false)
  await settle()
  assert.equal(field('切换 UID').value, '123')
  const side = document.querySelector('[data-slot=side-bar]')
  button('更新显示', side).click()
  await settle()
  assert.equal(field('目标名称').value, '准备复刻')
  assert.ok(!cloud.requests.some(request => request.endsWith('profiles/789')))
  assert.equal(writes.length, 0)
})

test('changing tabs by address keeps drafts without asking, and leaving the game still asks', async t => {
  await start(t, rail, 'plan', [profile])
  await input('目标名称', '准备复刻')
  for (const tab of ['records', 'plan']) {
    location.hash = '#/game/' + rail + '?tab=' + tab
    await settle()
    await settle()
    assert.equal(question.open, false)
    assert.match(location.hash, new RegExp('tab=' + tab))
  }
  assert.equal(field('目标名称').value, '准备复刻')
  for (const hash of ['#/game/' + ark, '#/']) {
    location.hash = hash
    await until(() => question.open)
    settleQuestion(false)
    await settle()
    assert.match(location.hash, new RegExp(rail))
  }
  assert.equal(field('目标名称').value, '准备复刻')
  const closing = new Event('beforeunload', { cancelable: true })
  dispatchEvent(closing)
  assert.equal(closing.defaultPrevented, true)
})

test('a pasted UID of spaces cannot be previewed, and surrounding spaces are removed', async t => {
  const { writes } = await start(t, rail, 'import')
  button('截图与补录', main()).click()
  await settle()
  await input('逐抽记录', '2026-12-01 11:25:00 5 希儿')
  await input('补录 UID', '   ')
  assert.equal(button('预览记录', main()).disabled, true)
  await input('补录 UID', ' 123 ')
  button('预览记录', main()).click()
  await settle()
  assert.equal(writes[0][1].uid, '123')
})

test('manual input for unrecognized limited pools requires a name and previews the correct timezone', async t => {
  const { writes } = await start(t, ark, 'import')
  button('截图与补录', main()).click()
  await settle()
  await input('补录 UID', '123')
  await input('补录卡池', 'other')
  await input('逐抽记录', '2026-12-01 11:25:00 6 能天使')
  button('预览记录', main()).click()
  await settle()
  assert.equal(writes.length, 0)
  assert.match(text(main()), /请填写本期卡池/)
  await input('卡池名称', '本期限定')
  button('预览记录', main()).click()
  await settle()
  assert.equal(writes[0][1].timezone, 8)
  assert.equal(writes[0][1].records[0].banner, '本期限定')
  assert.match(writes[0][1].records[0].pool, /^other:/)
  button('取消预览', main()).click()
  await settle()
  assert.equal(button('确认导入', main()), undefined)
  assert.equal(field('逐抽记录').value, '2026-12-01 11:25:00 6 能天使')
  assert.equal(field('补录 UID').value, '123')
  button('记录文件', main()).click()
  await until(() => question.open)
  settleQuestion(false)
  await settle()
  assert.equal(field('卡池名称').value, '本期限定')
})

test('a preview error cannot offer to reload over an unfinished first import or trial plan', async t => {
  const { cloud } = await start(t, rail, 'plan')
  await input('目标抽数', 155)
  button('去导入', main()).click()
  await settle()
  button('截图与补录', main()).click()
  await settle()
  await input('补录 UID', '123')
  const draft = '2026-06-03 10:30:00 6 希儿'
  await input('逐抽记录', draft)
  button('预览记录', main()).click()
  await settle()
  assert.ok(main().querySelector('[role=alert]'))
  button('攒抽规划', main()).click()
  await settle()
  assert.ok(!button('重试', main()), 'no destructive retry with a draft')
  button('更新显示', main()).click()
  await settle()
  assert.equal(field('目标抽数').value, '155')
  button('导入与备份', main()).click()
  await settle()
  assert.equal(field('逐抽记录').value, draft)
  assert.deepEqual(cloud.requests.filter(path => path.includes('/api/draw-archive/')),
    Array(2).fill('GET /api/draw-archive/star_rail/profiles'))
})

test('a trial plan survives the first import and is only saved on request', async t => {
  const { writes } = await start(t, rail, 'plan')
  await input('目标名称', '试算')
  await input('目标抽数', 155)
  button('去导入', main()).click()
  await settle()
  button('截图与补录', main()).click()
  await settle()
  await input('补录 UID', '123')
  await input('逐抽记录', '2026-06-03 10:30:00 5 希儿')
  button('预览记录', main()).click()
  await settle()
  button('确认导入', main()).click()
  await settle()
  button('攒抽规划', main()).click()
  await settle()
  assert.equal(field('目标名称').value, '试算')
  assert.equal(field('目标抽数').value, '155')
  assert.deepEqual(writes.map(([action]) => action), ['preview', 'import'])
  button('保存规划', main()).click()
  await settle()
  assert.equal(writes.at(-1)[1].plan.goal, 155)
})

test('a different import UID cannot silently discard or inherit the current plan draft', async t => {
  const { writes } = await start(t, rail, 'plan', [profile])
  await input('目标名称', '第一份规划')
  button('导入与备份', main()).click()
  await settle()
  button('截图与补录', main()).click()
  await settle()
  await input('补录 UID', '789')
  await input('逐抽记录', '2026-06-03 10:30:00 5 希儿')
  button('预览记录', main()).click()
  await settle()
  button('确认导入', main()).click()
  await until(() => question.open)
  settleQuestion(false)
  await settle()
  assert.equal(writes.length, 1)
  button('确认导入', main()).click()
  await until(() => question.open)
  settleQuestion(true)
  await settle()
  assert.equal(writes.at(-1)[1].uid, '789')
  button('攒抽规划', main()).click()
  await settle()
  assert.equal(field('目标名称').value, '')
})

test('cloud preserves the chosen server time and never sends link-like manual rows', async t => {
  const { writes } = await start(t, rail, 'import', [profile])
  button('导出 UIGF', main()).click()
  await settle()
  assert.match(text(main()), /改用通用备份/)
  button('截图与补录', main()).click()
  await settle()
  await input('服务器时区', -5)
  await input('逐抽记录', '2026-02-01 12:00:00 5 https://invalid.example/?authkey=synthetic')
  button('预览记录', main()).click()
  await settle()
  assert.equal(writes.length, 0)
  assert.doesNotMatch(main().querySelector('[role=alert]').textContent, /authkey|synthetic/)
  await input('逐抽记录', '2026-02-01 12:00:00 5 希儿')
  button('预览记录', main()).click()
  await settle()
  assert.equal(writes[0][1].timezone, -5)
  assert.equal(writes[0][1].records[0].time, '2026-02-01 12:00:00')
})

test('long pool names use a picker, and unknown ranks exclude the unverified interval', async t => {
  const records = [
    { ...record, id: '1', rank: 6, pool: 'normal', banner: '标准寻访', name: '银灰' },
    { ...record, id: '2', rank: null, pool: 'normal', banner: '标准寻访', name: '未知' },
    { ...record, id: '3', rank: 6, pool: 'normal', banner: '标准寻访', name: '棘刺' },
    { ...record, id: '4', rank: 6, pool: 'other:testing', banner: '限定寻访系列模拟测试的长标题', name: '能天使' },
  ]
  await start(t, ark, 'gacha', [{ ...profile, records }])
  assert.match(text(main()), /间隔未知/)
  assert.match(text(main()), /未知\s*1 抽/)
  assert.equal(field('这一轮的卡池').getAttribute('role'), 'combobox')
  await pick('这一轮的卡池', '限定寻访系列模拟测试的长标题')
  assert.match(text(main()), /本期单独统计/)
  button('查看明细', main()).click()
  await settle()
  assert.equal(main().querySelectorAll('tbody tr').length, 1)
  assert.equal(field('筛选卡池').value, 'other:testing')
  assert.equal(field('筛选星级').value, '6')
  assert.match(text(main().querySelector('tbody')), /能天使/)
})
