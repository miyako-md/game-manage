import test from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { runInNewContext } from 'node:vm'
import { arknightsUids, parseArknights } from './archive-arknights.js'

const draw = {
  poolId: 'NORM_01', poolName: '常驻标准寻访', charId: 'char_001', charName: '芬',
  rarity: 2, isNew: false, gachaTs: '1767225600345', pos: 0,
}
const uid = '12345678901234567890'
const page = (list) => ({ data: { list }, uid })

test('官网单抽按北京时间显示，十连重复干员保留位置，毫秒决定同秒的批次顺序', () => {
  const rows = Array.from({length: 10}, (_, pos) => ({ ...draw, pos }))
  rows[5] = { ...draw, pos: 5, rarity: 5, charName: '能天使', isNew: true }
  const later = { ...draw, gachaTs: '1767225600346' }
  const file = page([later, ...rows.reverse()])
  const result = parseArknights(file)
  assert.equal(result.uid, uid)
  assert.equal(result.records.length, 11)
  assert.equal(new Set(result.records.map(row => row.id)).size, 11)
  assert.deepEqual(result.records.map(row => row.order), [345000,345001,345002,345003,345004,345005,345006,345007,345008,345009,346000])
  const six = result.records[5]
  assert.deepEqual({ ...six, id: undefined }, {
    id: undefined, pool:'normal', banner:'常驻标准寻访', name:'能天使', rank:6,
    time:'2026-01-01 08:00:00', order:345005, isNew:true, bannerId:'NORM_01', itemId:'char_001',
  })
  assert.equal(result.records[0].rank, 3)
  assert.match(six.id, /^[a-zA-Z0-9_.:-]{1,160}$/)
  assert.equal(parseArknights(page([rows[4]])).records[0].id, six.id)
})

test('旧版按 chars 展开，只按明确分类继承垫抽，不把联动或同名复刻并入标准寻访', () => {
  const batch = { ts:1767225600, pool:'某期寻访', chars:[{ name:'芬', rarity:2 }, { name:'芬', rarity:2 }] }
  const old = parseArknights({ data:{list:[batch]} }, '75', 'classic')
  assert.deepEqual(old.records.map(row => [row.name,row.rank,row.pool,row.order,row.time]), [
    ['芬',3,'classic',0,'2026-01-01 08:00:00'], ['芬',3,'classic',1,'2026-01-01 08:00:00'],
  ])
  assert.notEqual(old.records[0].id, old.records[1].id)
  const event = { ...draw, poolName:'联动', poolId:'MH_02', category:'MH_02' }
  const other = parseArknights([event, { ...event, poolId:'MH_03', pos:1 }], '75', 'normal')
  assert.ok(other.records.every(r => /^other:[A-Za-z0-9_.:-]{1,84}$/.test(r.pool)))
  assert.notEqual(other.records[0].pool, other.records[1].pool)
  const unknown = parseArknights([batch], '75')
  assert.match(unknown.warning, /分类|卡池/)
  assert.match(unknown.records[0].pool, /^other:/)
})

test('官网修正临时卡池名时仍识别原流水，同一个池名的不同编号不会共用 ID', () => {
  const first = {...draw, poolName:'未知寻访', category:'normal'}
  const corrected = {...first, poolName:'雪落心湖'}
  const id = row => parseArknights(page([row])).records[0].id
  assert.equal(id(first), id(corrected))
  assert.notEqual(id(corrected), id({...corrected, poolId:'NORM_02'}))
})

test('不带卡池编号的历史文件更新名称时保留同秒十个位置，跨格式也不丢重名干员', () => {
  const chars = Array.from({length:10}, () => ({name:'芬',rarity:2}))
  const previous = page([{ts:1767225600, pool:'未知寻访', chars}])
  const current = { format:'arknights-page-history',version:1, uid, records:chars.map((ch, pos) => ({
    category:'标准寻访', poolName:'雪落心湖', charName:ch.name, rank:3, gachaTs:'1767225600000', pos,
  })).reverse() }
  const ids = file => parseArknights(file).records.map(row => row.id)
  assert.equal(new Set(ids(previous)).size, 10)
  assert.deepEqual(ids(current), ids(previous))
})

test('arklog 带有原始流水号时可以和官方逐抽文件对齐，不信任时间或位置不匹配的编号', () => {
  const logged = {id:'NORM_01:char_001:1767225600345:0',poolKey:'normal',pool:'常驻标准寻访',item:'芬',
    time:'2026-01-01T00:00:00.345Z',pos:0,isNew:false,rarity:3}
  const asLog = row => parseArknights({records:[row]},uid).records[0]
  assert.deepEqual(asLog(logged),parseArknights(page([draw])).records[0])
  assert.equal(asLog({...logged,pos:1}).bannerId, undefined)
  assert.equal(asLog({...logged,id:'NORM_01:char_001:1767225600346:0'}).bannerId, undefined)
})

test('手动填写的独立卡池能与官网同名卡池合并，空名称不能创建卡池', async () => {
  const { arknightsPoolKey } = await import('./archive-arknights.js')
  assert.equal(typeof arknightsPoolKey, 'function')
  const item = {...draw, category:'summer_fest', poolId:null, poolName:'夏日寻访'}
  const [row] = parseArknights(page([item])).records
  assert.match(arknightsPoolKey('夏日寻访'), /^other:[A-Za-z0-9_.:-]{1,84}$/)
  assert.equal(arknightsPoolKey(' 夏日寻访 '), row.pool)
  for (const invalid of ['',null,'  ','https://example.com/','cookie=private'])
    assert.throws(() => arknightsPoolKey(invalid), /卡池/)
})

test('进入预览的姓名、池名和标识字段拒绝凭据片段与链接，报错不包含原值', () => {
  for (const key of ['poolName','charName','charId','poolId']) {
    for (const value of ['https://example.test/private', 'authkey=private', 'Cookie: private',
      'stoken=private','session_id=private','x-role-token: private','Authorization: private',
      'authkey＝private','字段\u2028private']) {
      assert.throws(() => parseArknights(page([{...draw, [key]:value}])), e =>
        e.message.includes('第 1 条') && !e.message.includes('private'))
    }
  }
})

test('arklog 的 rarity 已经是星级，时区、池别和同批位置保留', () => {
  const snapshot = { last_sync:'2026-01-02T09:00:00Z', records:[
    { id:'unused', poolKey:'classic', pool:'中坚甄选', item:'闪灵', rarity:6, isNew:false,
      time:'2025-12-31T19:00:00.345-05:00', pos:2 },
  ] }
  const [row] = parseArknights(snapshot, '44').records
  assert.deepEqual([row.rank,row.time,row.order,row.name,row.pool], [6,'2026-01-01 08:00:00',345002,'闪灵','classic'])
})

test('ArkRecord 和 AceDroidX 多账号只导入明确选择的明日方舟角色，剔除其他数据', () => {
  const file = { info:{ export_app:'ArkRecord', version:'v2.0' },
    arknights:[{uid:'13',list:[draw]}, {uid:'23', nickName:'hidden', ledger:['hidden'],
      list:[{...draw, category:'normal', charName:'翎羽', secret:'hidden'}]}],
    endfield:[{uid:'9', list:[draw]}] }
  const backup = {gacha:{ arknights:{ '13':{char:[draw]}, '23':{char:file.arknights[1].list} },endfield:{ '9':{} } }}
  for (const source of [file, backup]) {
    assert.deepEqual(arknightsUids(source), ['13','23'])
    assert.throws(() => parseArknights(source), /UID/)
    assert.throws(() => parseArknights(source,'9'), /UID/)
    const result = parseArknights(source, '23')
    assert.equal(result.uid, '23')
    assert.deepEqual(result.records.map(row => row.name), ['翎羽'])
    assert.ok(!JSON.stringify(result).includes('hidden'))
  }
})

test('不接受不同角色、缺少角色、失真的长 UID 或非寻访文件', () => {
  assert.deepEqual(arknightsUids({data:{list:[draw]}}), [])
  assert.throws(() => parseArknights([draw]), /UID/)
  assert.throws(() => parseArknights(page([draw]), '23'), /UID/)
  assert.throws(() => parseArknights(page([{...draw,uid:'23'}])), /UID/)
  for (const bad of [12345678901234567890, '3e5', '2'.repeat(21), '账号1']) {
    assert.throws(() => parseArknights({uid:bad, list:[draw]}), /UID/)
  }
  for (const file of [null, [], {data:{list:[]}}, {data:{token:'hidden'}}, {uid:'19',list:[{gacha_type:'1'}]},
    {reason:'MissingCookie'}, {code:1,data:{list:[draw]}}, {arknights:[{uid:'19',list:[]}]},
    {gacha:{arknights:{19:{char:[{}]}}}}, {records:[{name:'芬',pool:'标准寻访'}]},
    {format:'arknights-page-history',version:2,records:[{...draw,rank:3}]}]) {
    assert.throws(() => arknightsUids(file), /寻访|明日方舟/)
    assert.throws(() => parseArknights(file,'19'), /寻访|明日方舟/)
  }
})

test('关联文件初筛识别不带 UID 的官网助手、旧版批次和 arklog 文件', () => {
  const old = {ts:1767225600, pool:'某期寻访', chars:[{name:'芬',rarity:2}]}
  const log = {pool:'某期寻访',item:'芬',time:'2026-01-01 08:00:00',rarity:3,pos:0}
  const saved = {poolName:'某期寻访',charName:'芬',rank:null,gachaTs:'1767225600000',pos:0}
  for (const file of [{data:{list:[old]}}, {records:[log]},
    {format:'arknights-page-history',version:1,records:[saved]}]) {
    assert.deepEqual(arknightsUids(file), [])
    assert.equal(parseArknights(file,'19').records.length, 1)
  }
  assert.deepEqual(arknightsUids({arknights:[{uid:'19',list:[]},{uid:'20',list:[draw]}]}), ['20'])
})

test('坏行和错误的页序号必须报错，不能悄悄更改星级或顺序', () => {
  for (const bad of [{rarity:6},{rarity:1},{rarity:2.5},{rarity:null},{gachaTs:'invalid'},
    {charName:' '},{poolName:''},{pos:10},{pos:-1},{pos:null},{isNew:'false'}]) {
    assert.throws(() => parseArknights(page([draw, {...draw,...bad}])), /第 2 条/)
  }
  assert.throws(() => parseArknights({ records:[{
    time:'2026-02-29T14:00:00+08:00', pool:'中坚甄选', item:'闪灵', rarity:5, pos:0,
  }] },'42'), /时间/)
})

test('官网辅助导出的星级已转换，无法识别的样式保留未知星级', () => {
  const data = {
    format:'arknights-page-history', version:1,
    records:[{ ...draw, category:'限定寻访\n庆典', rank:null }, { ...draw, pos:1, category:'标准寻访', rank:5 }],
  }
  const {records, warning} = parseArknights(data, '55')
  assert.equal(records[0].rank, null)
  assert.match(records[0].pool, /^other:/)
  assert.match(warning, /未知星级/)
  assert.equal(records[1].rank, 5)
  assert.equal(records[1].pool, 'normal')
  assert.throws(() => parseArknights({...data, version:2}, '55'), /版本/)
})

// Real DOM with local, synthetic data. The only browser boundary replaced
// is downloading a file. No logged-in session or remote URL is needed.
const url = 'https://ak.hypergryph.com/user/headhunting'
async function browser(t, address = url) {
  const { Window } = await import('happy-dom')
  const window = new Window({ url:address })
  t.after(() => window.close())
  const { document, location } = window
  const files = []
  const source = await readFile(new URL('../public/arknights-history.user.js', import.meta.url), 'utf-8')
  const pending = new Map()
  const fileUrl = {
    createObjectURL: blob => { pending.set('blob:local', blob); return 'blob:local' },
    revokeObjectURL: key => pending.delete(key),
  }
  window.HTMLAnchorElement.prototype.click = function() {
    if (this.download) files.push(pending.get(this.href))
  }
  document.body.innerHTML = '<div class="Q0fxVJ"><div class="XcmqFz">' +
    '<div class="LbzcSW"><div class="sgiXi_ u1Ype_">标准寻访</div></div>' +
    '<div class="LbzcSW"><div class="sgiXi_">中坚寻访</div></div></div>' +
    '<div class="SFeV9V"><div class="LrwtC8"><div>寻访卡池</div><div>获得干员</div><div>获得时间</div></div>' +
    '<div class="ejX_jI"></div><div class="UEeNdi"><div class="sgiXi_">上一页</div>' +
    '<div class="W3e0Xf">1</div><div class="sgiXi_">下一页</div></div></div></div>'
  const query = selector => document.querySelector(selector)
  const button = name => [...document.querySelectorAll('button')].find(b => b.textContent === name)
  const start = name => {
    const control = button(name)
    assert.ok(control, '页面上应有' + name)
    return control.onclick({ isTrusted:true })
  }
  const expose = () => runInNewContext(source, {
    window, location, document, URL:fileUrl, Blob, getComputedStyle:window.getComputedStyle.bind(window),
    setTimeout:(fn, ms) => setTimeout(fn, Math.min(ms, 12)),
  })
  return {query, files, expose, start, button, window}
}

function tableRow(name, style = '', second = 0) {
  // The official site formats dates in the device's timezone.
  const d = new Date(1767225600000 + 1000 * second)
  const pad = value => String(value).padStart(2, '0')
  const date = [d.getFullYear(), d.getMonth()+1, d.getDate()].map(pad).join('/') + ' ' +
    [d.getHours(), d.getMinutes(), d.getSeconds()].map(pad).join(':')
  return '<div><div class="gy1mID ' + style + '">' + (style ? '<img class="CIDI9E">' : '') +
    '<div class="MDlr04">某期寻访</div><div class="VxsT4w"' + (style ? '' : ' style="color:rgb(166, 166, 166)"') + '>' + name +
    '</div><div class="i5wQe6">' + date + '</div></div></div>'
}

test('导出器只在官网寻访页工作，拒绝页面脚本模拟点击及切换路由后的操作', async t => {
  for (const path of [url.replace('.com/', '.com.example/'), url + '2', url.replace('https:', 'http:')]) {
    const site = await browser(t, path)
    site.expose()
    assert.equal(site.button('导出本类全部页'), undefined)
  }
  const site = await browser(t)
  site.query('.ejX_jI').innerHTML = tableRow('测试')
  site.query('.UEeNdi .sgiXi_:last-child').classList.add('PT8lcr')
  site.expose()
  const button = site.button('导出本类全部页')
  assert.ok(button)
  await button.onclick({ isTrusted:false })
  site.window.history.pushState({}, '', '/user/purchase')
  await button.onclick({ isTrusted:true })
  assert.equal(site.files.length, 0)
})

test('官网辅助等待翻页内容和分类切换，跨页十连顺序、重名、星级与首次获得标记均保留', async t => {
  const { query, files, expose, start, window } = await browser(t)
  const body = query('.ejX_jI')
  const next = query('.UEeNdi .sgiXi_:last-child')
  const current = query('.W3e0Xf')
  body.innerHTML = tableRow('翎羽', '', 60) + tableRow('白面鸮', 'ejfu82') + tableRow('芬').repeat(8)
  next.onclick = () => {
    current.textContent = '2'
    setTimeout(() => {
      body.innerHTML = tableRow('能天使', 'Mq8_OO')
      next.classList.add('PT8lcr')
    }, 35)
  }
  const tabs = window.document.querySelectorAll('.XcmqFz .sgiXi_')
  tabs[1].onclick = () => {
    tabs[0].classList.remove('u1Ype_')
    tabs[1].classList.add('u1Ype_')
    current.textContent = '1'
    setTimeout(() => { body.innerHTML = tableRow('桃金娘', 'gfxsBX', 120) }, 35)
  }
  expose()
  assert.equal(files.length, 0)
  await start('导出所有分类')
  assert.equal(files.length, 1, query('body').textContent)
  const data = JSON.parse(await files[0].text())
  const {records} = parseArknights(data, '15')
  assert.equal(records.length, 12)
  assert.equal(new Set(records.map(r => r.id)).size, 12)
  assert.deepEqual(records.slice(0,10).map(r => r.order), [0,1,2,3,4,5,6,7,8,9])
  assert.deepEqual(records.map(r => r.rank), [6,3,3,3,3,3,3,3,3,5,3,4])
  assert.equal(records[0].name, '能天使')
  assert.equal(records[0].time, '2026-01-01 08:00:00')
  assert.equal(records[0].isNew, true)
  assert.equal(records[1].isNew, false)
  assert.equal(records[10].pool, 'normal')
  assert.equal(records[11].pool, 'classic')
})

test('官网无数据、表头改版或用户中止时不会下载残缺文件', async t => {
  const { query, files, expose, start } = await browser(t)
  expose()
  await start('导出本类全部页')
  query('.ejX_jI').innerHTML = tableRow('测试')
  query('.LrwtC8').firstElementChild.textContent = '其他业务'
  await start('导出本类全部页')
  query('.LrwtC8').firstElementChild.textContent = '寻访卡池'
  const running = start('导出本类全部页')
  await start('停止')
  await running
  assert.equal(files.length, 0)
})

test('新增单抽挤动页边界后，旧十连的 10 个 ID 和顺序保持一致，导出文件不携带 UID', async t => {
  const { query, files, expose, start } = await browser(t)
  const list = query('.ejX_jI')
  const next = query('.UEeNdi .sgiXi_:last-child')
  const nine = tableRow('白面鸮', 'ejfu82') + tableRow('芬').repeat(8)
  list.innerHTML = nine + tableRow('能天使', 'Mq8_OO')
  next.classList.add('PT8lcr')
  expose()
  await start('导出本类全部页')
  assert.equal(files.length, 1)
  const original = JSON.parse(await files[0].text())
  assert.deepEqual(arknightsUids(original), [])
  assert.throws(() => parseArknights(original), /UID/)
  const before = parseArknights(original, '123').records
  assert.equal(before.length, 10)

  list.innerHTML = tableRow('翎羽', '', 60) + nine
  next.classList.remove('PT8lcr')
  next.onclick = () => {
    query('.W3e0Xf').textContent = '2'
    list.innerHTML = tableRow('能天使', 'Mq8_OO')
    next.classList.add('PT8lcr')
  }
  await start('导出本类全部页')
  assert.equal(files.length, 2)
  const after = parseArknights(JSON.parse(await files[1].text()), '123').records
  assert.equal(after.length, 11)
  assert.deepEqual(after.slice(0,10), before)
  assert.equal(new Set([...before, ...after].map(r => r.id)).size, 11)
})

test('竖屏只从当前可见分类导出，未知样式不会误报星级', async t => {
  const {query, files, expose, start, window} = await browser(t)
  window.happyDOM.setViewport({width:390, height:844})
  query('.XcmqFz').outerHTML = '<div class="gPM3hq"><div class="V2cLrU on4ai0">中坚寻访</div></div>'
  query('.ejX_jI').innerHTML = tableRow('测试', 'unknown')
  query('.UEeNdi .sgiXi_:last-child').classList.add('PT8lcr')
  expose()
  await start('导出本类全部页')
  assert.equal(files.length, 1, query('body').textContent)
  const result = parseArknights(JSON.parse(await files[0].text()), '87')
  assert.equal(result.records[0].pool, 'classic')
  assert.equal(result.records[0].rank, null)
})

test('没有六星、五星、四星样式也没有三星颜色时标为未知，不当成三星', async t => {
  const {query, files, expose, start} = await browser(t)
  query('.ejX_jI').innerHTML = tableRow('测试').replace('rgb(166, 166, 166)', 'rgb(1, 2, 3)') + tableRow('芬')
  query('.UEeNdi .sgiXi_:last-child').classList.add('PT8lcr')
  expose()
  await start('导出本类全部页')
  const {records} = JSON.parse(await files[0].text())
  assert.deepEqual(Object.fromEntries(records.map(r => [r.charName, r.rank])), {测试:null, 芬:3})
})

// The site ignores a click on the category that is already active.
function threePages(site, shown) {
  const {query} = site, names = ['翎羽', '白面鸮', '芬']
  const [previous, next] = query('.UEeNdi').querySelectorAll('.sgiXi_')
  const show = page => {
    shown = page
    query('.W3e0Xf').textContent = String(page)
    query('.ejX_jI').innerHTML = tableRow(names[page - 1], '', 10 - page)
    previous.classList.toggle('PT8lcr', page === 1)
    next.classList.toggle('PT8lcr', page === 3)
  }
  previous.onclick = () => show(shown - 1)
  next.onclick = () => show(shown + 1)
  show(shown)
  return previous
}
test('从第 3 页开始导出时先翻回第 1 页，记录完整且不重复', async t => {
  const site = await browser(t)
  threePages(site, 3)
  site.expose()
  await site.start('导出本类全部页')
  assert.equal(site.files.length, 1, site.query('body').textContent)
  const {records} = JSON.parse(await site.files[0].text())
  assert.deepEqual(records.map(r => r.charName), ['芬', '白面鸮', '翎羽'])
})
test('找不到上一页时提示先回到第 1 页，不下载残缺文件', async t => {
  const site = await browser(t)
  threePages(site, 2).remove()
  site.expose()
  await site.start('导出本类全部页')
  assert.equal(site.files.length, 0)
  assert.match(site.query('#gm-ak-history').textContent, /第 1 页/)
})

for (const [name, target, exported] of [['分类切换较慢时继续等待', 1, 1], ['等待时切到第三个分类会中止', 2, 0]]) test(name, async t => {
  const {query, files, expose, start, window} = await browser(t)
  query('.XcmqFz').insertAdjacentHTML('beforeend', '<div class="sgiXi_">限定寻访</div>')
  query('.ejX_jI').innerHTML = tableRow('翎羽', '', 60)
  query('.UEeNdi .sgiXi_:last-child').classList.add('PT8lcr')
  const tabs = window.document.querySelectorAll('.XcmqFz .sgiXi_')
  const open = (index, row, wait) => setTimeout(() => {
    tabs.forEach((tab, i) => tab.classList.toggle('u1Ype_', i === index))
    query('.ejX_jI').innerHTML = tableRow(row, 'gfxsBX', 120 + index)
  }, wait)
  // The helper first looks after 12 ms in this fixture.
  tabs[1].onclick = () => open(target, '桃金娘', 80)
  tabs[2].onclick = () => open(2, '砾', 80)
  expose()
  await start('导出所有分类')
  assert.equal(files.length, exported, query('#gm-ak-history').textContent)
  if (exported) assert.deepEqual(JSON.parse(await files[0].text()).records.map(r => r.category), ['标准寻访', '中坚寻访', '限定寻访'])
  else assert.match(query('#gm-ak-history').textContent, /分类已改变/)
})

test('毫秒导出恰好落在整秒时与只有秒的记录区分，缺少卡池编号也能识别', () => {
  const id = row => parseArknights(page([{...draw, poolId:undefined, ...row}])).records[0].id
  assert.equal(id({gachaTs:'1767225600000'}), 'ak:1767225600000:0:ms')
  assert.equal(id({gachaTs:1767225600000}), 'ak:1767225600000:0:ms')
  assert.equal(id({gachaTs:'1767225600'}), 'ak:1767225600000:0')
  assert.equal(id({gachaTs:'1767225600345'}), 'ak:1767225600345:0')
  assert.doesNotMatch(id({gachaTs:'1767225600000', poolId:'NORM_01'}), /:ms$/)
  const log = time => parseArknights({records:[{pool:'标准寻访',item:'芬',rarity:3,pos:0,time}]}, uid).records[0].id
  assert.equal(log('2026-01-01T00:00:00.000Z'), 'ak:1767225600000:0:ms')
  assert.equal(log('2026-01-01 08:00:00'), 'ak:1767225600000:0')
  const saved = {format:'arknights-page-history', version:1, uid, records:[{...draw, rank:3, poolId:undefined, gachaTs:'1767225600000'}]}
  assert.equal(parseArknights(saved).records[0].id, 'ak:1767225600000:0')
})
