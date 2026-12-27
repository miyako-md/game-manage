import test from 'node:test'
import assert from 'node:assert/strict'
import { button, openApp, question, settleQuestion, text, until } from '../../test-utils/app.js'
import { createFakeCloud } from '../../test-utils/fake-cloud.js'
import { SERVER, fakeArchive, fakeDetail, fakeWuwa } from '../../test-utils/fake-wuwa.js'

const NOW = Date.now(), ROLE = '/api/accounts/acc-wuwa/roles/wuwa-1/'
const later = (ms = 40) => new Promise(resolve => setTimeout(resolve, ms))
const main = () => text(document.getElementById('main')), sheet = () => document.querySelector('[role=dialog]')
const asked = (cloud, pattern) => cloud.requests.filter(request => pattern.test(request))
const fill = (selector, value) => { const field = document.querySelector(selector); field.value = value; field.dispatchEvent(new Event('input', { bubbles: true })) }
async function pick(label, wanted) {
  document.querySelector(`button[aria-label="${label}"], button#${CSS.escape(label)}`).dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerType: 'mouse' }))
  const option = await until(() => [...document.querySelectorAll('[role=option]')].find(item => text(item).includes(wanted)), `the option ${wanted}`)
  option.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, button: 0, pointerType: 'mouse' })); await later()
}
async function open(t, tab, change) {
  const cloud = createFakeCloud({ now: NOW, games: fakeWuwa(NOW) })
  change?.(cloud)
  const app = await openApp(t, { cloud, hash: `#/game/wuthering_waves?tab=${tab}` })
  await until(() => document.querySelector('nav[aria-label="鸣潮的栏目"]') && !/正在读取(?!站内提醒| QQ 提醒)/.test(main()), 'the tab')
  return { ...app, cloud }
}
/** A route that waits: `answer()` lets it reply. */
function held(cloud, key, value) { const gate = {}; cloud.routes[key] = () => new Promise(resolve => { gate.answer = () => resolve(value) }); return gate }

test('the overview names what is unknown instead of showing a zero, and lists the whole profile on demand', async t => {
  await open(t, 'profile', cloud => { cloud.snapshots['wuwa-1'].stamina = { current: null, maximum: 240, expected_full_at: null } })
  assert.match(main(), /结晶波片上限 240来源未提供/); assert.ok(document.querySelector('[role=img][aria-label="结晶波片：未知"]'))
  assert.match(main(), /今天活跃度做完了/); assert.ok(document.querySelector('[role=img][aria-label="活跃度：100 / 100"]')); assert.match(main(), /战歌重奏还差 2/)
  assert.match(main(), /冥歌海墟22,500 \/ 24,000，已可重置，等待同步/)
  assert.match(main(), /来源没有提供：来源没有给出数值的示例周期玩法/); assert.match(main(), /示例新地区未知/)
  assert.match(main(), /成就星数未提供/); assert.match(main(), /当前主角是今汐/)
  button('完整档案').click()
  const box = await until(sheet)
  assert.match(text(box), /UID100000001/); assert.match(text(box), /辉光奇藏箱0 个/); assert.match(text(box), /潮汐宝箱未知/); assert.match(text(box), /潮汐之遗未提供/); assert.match(text(box), /结晶单质312/)
})

test('data kept after a failure is called old and finishes nothing', async t => {
  await open(t, 'profile', cloud => { cloud.overrides['wuwa-1:progress'] = { stale: true, state: 'error', error: '来源请求超时' }; cloud.overrides['wuwa-1:exploration'] = { payload: null, state: 'error', error: '来源请求超时', fetched_at: null } })
  assert.match(main(), /日常和周常没有更新.*读取超时/); assert.match(main(), /活跃度上次读取时已完成/); assert.doesNotMatch(main(), /做完了/)
  assert.match(main(), /探索进度读取失败/)
})

test('another character starts empty: nothing of the first one stays, not even in data that still names it', async t => {
  await open(t, 'combat')
  assert.match(main(), /残响之塔12 \/ 12星深境之塔6 \/ 12星/)
  await pick('切换角色', '示例小号甲')
  await until(() => /暂无同步数据逆境深塔/.test(main()), 'the empty combat page')
  assert.doesNotMatch(main(), /12星|首领/); assert.ok(!button('逆境深塔'), 'there is nothing to open')
  assert.ok(button('逆境深塔的社区攻略'), 'public guides stay available')
})

test('the roster is filtered and searched, and says so when nothing is left', async t => {
  await open(t, 'roles')
  const names = () => [...document.querySelectorAll('[aria-label^=角色列表] .role-name')].map(text)
  assert.equal(names().length, 14); assert.match(main(), /等级分布1 位未知，没有计入/)
  button('衍射').click(); await later(); assert.equal(names().length, 4); assert.match(main(), /筛选出 4 位，共 14 位/)
  await pick('排序', '共鸣链优先'); assert.equal(names()[0], '维里奈')
  fill('input[aria-label=搜索角色]', 'changli'); await later(); assert.deepEqual(names(), []); assert.match(main(), /没有符合条件的角色/)
  button('清除筛选').click(); await later(); assert.equal(names().length, 14)
})

test('the reviewed list uses only the new echo scores until the original score is requested', async t => {
  const { cloud } = await open(t, 'roles')
  const data = fakeDetail([1304, '今汐', '衍射', '长刃', 5, 90, 2, 6])
  const heading = '声骸品质 161.72 / 250（A）'
  cloud.routes[`GET ${ROLE}wuwa/roles/1304`] = {
    fetched_at: new Date(NOW).toISOString(), payload: { role_id: '100000001', server_id: SERVER, character_id: '1304', data },
    role_progress: { schema: 'wuwa-progress-v1', title: '今汐', lines: [heading], notes: [],
      sections: [{ heading: '培养', summary: [], details: [] }, { heading: '声骸', summary: [heading], details: [] }],
      marks: [{ position: 1, limit: 50, score: '32.25', grade: 'A', main: 'change', tip: '保留双暴', tones: ['high', 'low', 'none', 'none', 'none'] }] },
  }
  button('今汐').click()
  const gear = await until(() => sheet()?.querySelector('section[aria-label="声骸"] .group\\/echo')?.closest('section'), 'echoes')
  assert.match(text(gear), /32\.25.*保留双暴/)
  assert.doesNotMatch(text(gear), /38\.52|评分设置/)
  assert.equal(gear.querySelectorAll('li [data-weight="high"]').length, 1)
  assert.equal(gear.querySelectorAll('li [data-weight="low"]').length, 1)
  button('原有评分', gear).click()
  await until(() => text(gear).includes('38.52'), 'original score')
  assert.doesNotMatch(text(gear), /32\.25/)
  button('管家推荐', gear).click()
  await until(() => text(gear).includes('32.25'), 'reviewed score')
  assert.doesNotMatch(text(gear), /38\.52/)
})

test('a panel shows its character only: a late answer to the one closed before is dropped, a failure can be retried', async t => {
  const { cloud } = await open(t, 'roles')
  const first = held(cloud, `GET ${ROLE}wuwa/roles/1304`, { payload: { role_id: '100000001', server_id: SERVER, character_id: '1304', data: fakeDetail([1304, '迟到的今汐', '衍射', '长刃', 5, 90, 2, 6]) } })
  button('今汐').click(); await until(() => first.answer)
  button('关闭', sheet()).click(); await until(() => !sheet())
  cloud.routes[`GET ${ROLE}wuwa/roles/1505`] = 502
  button('守岸人').click(); await until(() => /面板读取失败.*来源暂时不可用/.test(text(sheet() || document.body)))
  first.answer(); await later()
  assert.doesNotMatch(text(sheet()), /迟到的今汐/)
  delete cloud.routes[`GET ${ROLE}wuwa/roles/1505`]
  button('重试', sheet()).click()
  await until(() => /总 COST 12/.test(text(sheet())))
  // The last echo has no substats, so the set has no score while the other four do.
  await until(() => /整套声骸还不能评分，下面是单件的分数/.test(text(sheet())))
  assert.match(text(sheet()), /默认权重，非官方。权重来自 XWUID/); assert.match(text(sheet()), /角.*38\.52 \/ 50 分SS/); assert.match(text(sheet()), /副词条未提供/)
})

test('a panel is named after its character, takes the focus, closes with Escape and gives the focus back to its card', async t => {
  await open(t, 'roles')
  const card = button('今汐'); card.focus(); card.click(); await until(() => /总 COST 12/.test(text(sheet() || document.body)))
  assert.equal(text(document.getElementById(sheet().getAttribute('aria-labelledby'))), '今汐'); assert.ok(document.getElementById(sheet().getAttribute('aria-describedby')))
  await until(() => sheet().contains(document.activeElement), 'the focus in the panel')
  document.activeElement.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }))
  await until(() => !sheet() && document.activeElement === card, 'the focus on the card')
})

test('the guide opens without the private panel, compares with the last seen weapon and names every source', async t => {
  await open(t, 'roles', cloud => { cloud.routes[`GET ${ROLE}wuwa/roles/1304`] = 502 })
  button('今汐').click(); await until(() => /面板读取失败/.test(text(sheet() || document.body)))
  button('培养攻略', sheet()).click()
  await until(() => /武器推荐.*已核对原帖/.test(text(sheet())) && sheet().querySelector('[aria-label=已佩戴]'))
  assert.match(text(sheet()), /配队，按你拥有的角色数排序/); assert.match(text(sheet()), /社区里的新攻略.*检索到 2 篇/)
  for (const link of sheet().querySelectorAll('article a')) { assert.match(link.href, /^https:\/\/www\.kurobbs\.com\/forum\/post\/\d+$/); assert.equal(link.rel, 'noopener noreferrer') }
})

test('the guide browser never lends a guide to a namesake, and only administrators can search the community again', async t => {
  await open(t, 'roles', cloud => { cloud.user = { user_id: 'user-1', is_admin: false } })
  button('公开攻略').click(); await until(() => sheet() && /个角色形态/.test(text(sheet())))
  fill('input[aria-label=搜索攻略]', '漂泊者'); await later()
  assert.ok([...sheet().querySelectorAll('li button')].every(item => /编号 \d+/.test(text(item))), 'forms of the lead are told apart by number')
  fill('input[aria-label=搜索攻略]', '今汐'); await later()
  sheet().querySelector('li button').click(); await until(() => /技能加点优先级/.test(text(sheet())))
  await until(() => /社区里的新攻略/.test(text(sheet()))); assert.ok(!button('检查更新', sheet()))
  button('我的今汐', sheet()).click(); await until(() => /总 COST 12/.test(text(sheet() || document.body)))
})

test('a link is previewed first, sent once and cleared; only confirming writes', async t => {
  const { cloud } = await open(t, 'gacha'); await until(() => /已导入200 抽/.test(main()))
  assert.match(main(), /武器精准调谐.*已垫 ≥30 抽/); assert.match(main(), /未知卡池 12.*垫抽未知/); assert.match(main(), /不代表完整历史/)
  button('导入记录').click(); await until(sheet)
  fill('#gacha-link', 'https://example.invalid/?record_id=SECRET'); await later()
  button('预览链接').click(); await until(() => document.querySelector('[aria-label=导入预览]'))
  assert.match(text(document.querySelector('[aria-label=导入预览]')), /收到32 条新增4 条重复28 条还没有写入.*读取失败：角色新旅唤取/)
  assert.equal(document.querySelector('#gacha-link').value, ''); assert.doesNotMatch(document.body.innerHTML, /SECRET/)
  assert.deepEqual(asked(cloud, /gacha\/import/), [])
  button('确认导入').click(); await until(() => !sheet() && /已导入204 抽/.test(main()))
  assert.match(main(), /收到 32 条，新增 4 条.*部分卡池没有读到/)
})

test('a changed input drops the preview of the old one, and a closed sheet keeps nothing', async t => {
  const { cloud } = await open(t, 'gacha'); await until(() => button('导入记录')); button('导入记录').click(); await until(sheet)
  const choose = content => { const input = document.querySelector('#gacha-file'); Object.defineProperty(input, 'files', { configurable: true, value: [new File([content], 'a.json')] }); input.dispatchEvent(new Event('change', { bubbles: true })) }
  choose('{bad'); await later(); assert.deepEqual(asked(cloud, /preview/), [], 'a chosen file is not read yet')
  button('预览文件').click(); await until(() => /文件不是有效的 JSON/.test(text(sheet())))
  choose('{"info":{"uid":"100000001"},"list":[1,2]}'); await later(); button('预览文件').click()
  await until(() => button('确认导入')); assert.match(text(sheet()), /预览：逐抽记录/)
  sheet().querySelector('label [role=checkbox]').click(); await later()
  assert.ok(!button('确认导入'), 'the confirmation about coverage changed')
  button('预览文件').click(); await until(() => button('确认导入'))
  button('关闭', sheet()).click(); await until(() => !sheet()); button('导入记录').click(); await until(sheet)
  assert.ok(!button('确认导入')); assert.deepEqual(asked(cloud, /gacha\/import/), [])
})

test('the clipboard is read on request and only a link of this account is sent', async t => {
  let clip = `https://aki-gm-resources.aki-game.com/aki/gacha/index.html#/record?player_id=999&svr_id=${SERVER}&record_id=abc`
  Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { readText: async () => clip } })
  const { cloud } = await open(t, 'gacha'); await until(() => button('从剪贴板读取链接'))
  button('从剪贴板读取链接').click(); await until(() => sheet() && /没有当前角色和区服的官方记录链接/.test(text(sheet())))
  assert.deepEqual(asked(cloud, /preview/), [])
  clip = clip.replace('999', '100000001'); button('从剪贴板读取', sheet()).click()
  await until(() => button('确认导入')); assert.equal(asked(cloud, /preview/).length, 1)
})

test('the first screen counts the round of one pool and shows the latest five-stars, with everything else closed', async t => {
  await open(t, 'gacha'); await until(() => /保底上限 80 抽/.test(main()))
  assert.match(main(), /12 抽没出五星.*最多还要68抽已有记录平均59抽/); assert.match(main(), /最近的五星守岸人59抽/)
  assert.ok([...document.querySelectorAll('#main details')].every(element => !element.open))
  document.querySelector('[aria-label=这一轮的卡池]').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerType: 'mouse' }))
  const other = await until(() => [...document.querySelectorAll('[role=option]')].find(element => text(element) === '武器精准调谐'))
  other.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, button: 0, pointerType: 'mouse' }))
  await until(() => /≥30 抽没出五星.*最多还要50抽/.test(main()))
})

test('an archive that only holds a summary shows its five-stars and does not call the record empty', async t => {
  await open(t, 'gacha', cloud => { cloud.routes[`GET ${ROLE}wuwa/gacha`] = { ...fakeArchive(NOW, { pulls: [] }), state: 'available', aggregates: fakeArchive(NOW).aggregates } })
  await until(() => /汇总里的五星.*没有核对过.*今汐74抽/.test(main()))
  assert.match(main(), /没有逐抽明细，不能计算垫了多少抽/); assert.doesNotMatch(main(), /还没有五星|从 未知 到/)
})

test('a changed plan asks before the page is left, and stays as typed when the answer is no', async t => {
  await open(t, 'gacha'); const known = await until(() => [...document.querySelectorAll('#main label')].find(label => /我知道这个池的保底进度/.test(text(label)))?.querySelector('[role=checkbox]'))
  known.click(); await until(() => /保底进度有改动，还没有保存/.test(main())); const typed = document.querySelector('#odds-pity').value
  const away = () => [...document.querySelectorAll('nav[aria-label="鸣潮的栏目"] a, nav[aria-label="鸣潮的栏目"] button')].find(link => text(link) === '探索').click()
  away(); await until(() => question.open); assert.match(question.title, /放弃未保存的修改/); settleQuestion(false); await later()
  assert.match(main(), /保底进度有改动，还没有保存/); assert.equal(document.querySelector('#odds-pity').value, typed)
  away(); await until(() => question.open); settleQuestion(true); await until(() => !/抽卡规划/.test(main()))
})

test('an empty archive offers the import, a failed one a retry', async t => {
  const { cloud } = await open(t, 'gacha', cloud => { cloud.routes[`GET ${ROLE}wuwa/gacha`] = 502 })
  await until(() => /抽卡记录读取失败.*来源暂时不可用/.test(main()))
  cloud.routes[`GET ${ROLE}wuwa/gacha`] = fakeArchive(NOW, { pulls: [] }); button('重新读取').click()
  await until(() => /还没有抽卡记录/.test(main())); assert.doesNotMatch(main(), /没出五星|最多还要\d/)
  assert.equal([...document.querySelectorAll('#main h3')].find(element => text(element) === '各卡池'), undefined)
  assert.match(main(), /你的五星共鸣者导入记录后，这里换成最近抽到的五星/); assert.doesNotMatch(main(), /漂泊者共鸣链/)
  button('导入记录').click(); await until(sheet)
})

test('combat parts fail on their own, and a boss opens every record it has', async t => {
  await open(t, 'combat')
  assert.match(main(), /战术全息.*暂时无法读取.*的旧数据/); assert.doesNotMatch(main().split('战术全息')[0], /暂时无法读取/)
  assert.match(main(), /最高通关难度难度 6有通关记录的首领2 \/ 8个/); assert.match(main(), /禁忌海域未知/)
  button('战术全息').click(); await until(sheet)
  const boss = name => [...sheet().querySelectorAll('details')].map(text).find(item => item.includes(name))
  assert.match(boss('示例首领·角'), /最高通关难度 6，208 秒难度 6.*难度 5/)
  assert.match(boss('示例首领·角'), /散华/, 'a number alone is named by the own roster')
  // A time of 0 without a team is how the source writes a difficulty it knows nothing about.
  assert.match(boss('云闪之鳞'), /6 个难度，没有通关记录.*通关时间未提供/); assert.doesNotMatch(boss('云闪之鳞'), /0 秒/)
  button('关闭', sheet()).click(); await until(() => !sheet())
  button('冥歌海墟').click(); await until(sheet)
  assert.match(text(sheet()), /禁忌海域未知 \/ 6,000/); assert.match(text(sheet()), /示例海隙第三关得分未知未评级/); assert.match(text(sheet()), /上半场2,600 分今汐/)
})

test('the overview shows what runs in this game now, and a poster opens the event', async t => {
  await open(t, 'profile')
  const posters = [...[...document.querySelectorAll('section')].find(section => text(section.querySelector('h2')) === '进行中的活动').querySelectorAll('button')]
  assert.deepEqual(posters.slice(0, 3).map(poster => /主题签到活动|深境区本期|示例角色唤取/.exec(text(poster))?.[0]), ['主题签到活动', '深境区本期', '示例角色唤取'], 'what ends first is in front')
  assert.deepEqual(posters.map(poster => poster.classList.contains('max-3xl:hidden')), [false, false, false, true], 'the fourth only on a large screen')
  assert.match(main(), /全部 6 个/)
  posters[0].click(); await until(sheet); assert.match(text(sheet()), /联觉等级达到 8 级/)
})

test('a chosen report stays through polling, and a slower one never replaces a newer choice', async t => {
  const { cloud } = await open(t, 'resources'), report = (kind, period, coin) => ({ payload: { role_id: '100000001', server_id: SERVER, kind, period, data: { total_coin: coin, total_star: null } }, fetched_at: null })
  assert.match(main(), /贝币1,843,200/); assert.match(main(), /版本补偿未知/)
  const slow = held(cloud, `GET ${ROLE}wuwa/resources/week/4`, report('week', '4', 11))
  cloud.routes[`GET ${ROLE}wuwa/resources/version/3.8`] = report('version', '3.8', 22)
  await pick('报告周期', '示例第四周'); assert.match(main(), /正在读取示例第四周，下面仍是上一份报告/)
  await pick('报告周期', '3.8 版本'); await until(() => /贝币22/.test(main()))
  slow.answer(); await later(); assert.match(main(), /贝币22/); assert.match(main(), /星声未知/)
  button('更新显示').click(); await later(150); assert.match(main(), /贝币22/)
  cloud.routes[`GET ${ROLE}wuwa/resources/week/4`] = 502; await pick('报告周期', '示例第四周')
  await until(() => /示例第四周读取失败.*下面仍是上一份报告/.test(main())); assert.match(main(), /贝币22/)
})

test('activities keep every field the source sends', async t => {
  await open(t, 'activities')
  assert.match(main(), /示例赏令19 天后结束等级43 \/ 70/); assert.match(main(), /地图数未知 \/ 9/); assert.match(main(), /没有给出进度数字/)
  button('千道门扉的异想').click(); await until(sheet)
  assert.match(text(sheet()), /名称 示例收藏二，已解锁 否/); assert.match(text(sheet()), /来源的其他内容（1）strange_key/)
})

test('the archive starts with the characters, opens a record and never turns an old request into the new list', async t => {
  const { cloud } = await open(t, 'history'); await until(() => /等级 80 → 90/.test(main()))
  assert.match(main(), /首次记录/); assert.doesNotMatch(main(), /深塔|深境区/); assert.ok(button('补记现有数据'))
  const slow = held(cloud, `GET ${ROLE}wuwa/history`, null), tab = name => [...document.querySelectorAll('[aria-label=记录的类型] button')].find(item => text(item) === name)
  tab('完整面板变化').click(); await until(() => slow.answer)
  const stale = slow.answer; delete cloud.routes[`GET ${ROLE}wuwa/history`]
  tab('角色练度变化').click(); await until(() => /等级 80 → 90/.test(main()))
  stale(); await later(); assert.match(main(), /等级 80 → 90，共鸣链 1 → 2，技能总等级 40 → 46，另有 1 项数值变化/)
  document.querySelector('#main ul li button').click(); await until(sheet)
  assert.match(text(sheet()), /等级变化.*数值变化.*等级8090\+10/)
})

test('the scoring tool saves, compares and restores for the character on screen', async t => {
  const { cloud } = await open(t, 'roles')
  button('守岸人').click(); await until(() => button('评分设置')); button('评分设置').click()
  await until(() => /现在用的是声骸公式/.test(text(sheet())))
  button('改用自己的权重').click(); await until(() => document.querySelector('[aria-label=要添加的词条]'))
  await pick('要添加的词条', '暴击率'); button('添加', sheet()).click(); await until(() => document.querySelector('[aria-label="暴击率 的权重"]'))
  fill('[aria-label="暴击率 的权重"]', '0.5'); await later(); assert.match(text(sheet()), /有改动，保存后才会用于评分/)
  const path = `PUT ${ROLE}assessment/wuthering_waves/1505/model`; let sent; cloud.routes[path] = body => { sent = body; return {} }
  button('保存权重', sheet()).click(); await until(() => sent)
  assert.deepEqual([sent.wuwa_weights, sent.wuwa_echo_profile, sent.source, sent.attribution], [{ crit_rate: '0.5' }, undefined, 'user_configured', null], 'one formula per model')
  delete cloud.routes[path]; await until(() => !button('保存权重', sheet()).disabled)
  button('改用自己的权重').click(); await later(); button('保存权重', sheet()).click(); await until(() => button('恢复默认', sheet()))
  button('恢复默认', sheet()).click(); await until(() => question.open); assert.deepEqual(asked(cloud, /^DELETE/), [])
  settleQuestion(true); await until(() => asked(cloud, /^DELETE .*1505\/model/).length === 1)
  await until(() => /默认权重，非官方/.test(text(sheet())) && !/保存权重/.test(text(sheet())))
})

const STARS = 'game-manage:cloud:wuthering_waves:user-1:acc-wuwa:wuwa-1:favorites:v1', stored = () => JSON.parse(localStorage.getItem(STARS))
const cards = () => [...document.querySelectorAll('[aria-label^=角色列表] .role-name')].map(text)
test('starred characters come first, are kept per character and can be shown alone', async t => {
  await open(t, 'roles', cloud => { cloud.snapshots['wuwa-1'].roles.push({ ...cloud.snapshots['wuwa-1'].roles[0], role_id: null, name: '编号未知的角色' }) })
  const last = cards().filter(name => name !== '编号未知的角色').at(-1), star = button(`收藏 ${last}`)
  assert.ok(!button('收藏 编号未知的角色'), 'without a number there is nothing to keep')
  button('只看收藏').click(); await later()
  assert.match(main(), /还没有收藏的角色。点卡片右上角的星标/); button('只看收藏').click(); await later()
  const again = button(`收藏 ${last}`); assert.equal(again.getAttribute('aria-pressed'), 'false'); again.focus(); again.click(); await later()
  assert.ok(star && !sheet(), 'the star does not open the panel')
  assert.equal(cards()[0], last); assert.equal(document.activeElement, button(`取消收藏 ${last}`)); assert.equal(document.activeElement.getAttribute('aria-pressed'), 'true')
  button('今汐').click(); await until(() => button('收藏', sheet() || undefined)); button('收藏', sheet()).click(); await later()
  assert.ok(button('已收藏', sheet())); assert.deepEqual(stored(), [stored()[0], '1304']); assert.equal(stored().length, 2)
  button('只看收藏').click(); await later(); assert.equal(cards().length, 2); assert.match(main(), /筛选出 2 位，共 15 位/)
  await pick('切换角色', '示例小号甲')
  await until(() => cards().length === 2 && !cards().includes('今汐'), 'the other roster')
  assert.ok(![...document.querySelectorAll('button')].some(item => /^取消收藏/.test(item.getAttribute('aria-label'))), 'the stars stay with their character')
})

test('a star is added to what another tab saved, and a refused storage is said', async t => {
  await open(t, 'roles')
  localStorage.setItem(STARS, '["9999"]')
  button('收藏 今汐').click(); await later(); assert.deepEqual(stored(), ['9999', '1304'])
  localStorage.setItem(STARS, '[]'); dispatchEvent(new StorageEvent('storage', { key: STARS })); await later()
  const real = localStorage, swap = value => Object.defineProperty(globalThis, 'localStorage', { configurable: true, writable: true, value })
  assert.ok(button('收藏 今汐')); swap({ getItem: key => real.getItem(key), setItem() { throw new Error('denied') } }); t.after(() => swap(real))
  button('收藏 今汐').click(); await later()
  assert.match(main(), /收藏保存失败/); assert.ok(button('取消收藏 今汐'))
})

test('the regions open with what is left; finished, untouched and unknown ones do not pretend to be more', async t => {
  await open(t, 'exploration')
  const card = name => [...document.querySelectorAll('article')].find(item => item.getAttribute('aria-label') === name)
  assert.match(text(card('瑝珑')), /共 16 个区域，6 个已完成66\.56%云陵谷98\.2%/); assert.match(text(card('黎那汐塔')), /1 个未知.*里奥利海域未知/)
  assert.match(text(card('新联邦')), /共 7 个区域还没开始/); assert.doesNotMatch(text(card('新联邦')), /0%/); assert.equal(card('新联邦').querySelector('details').open, false)
  assert.ok(!card('黑海岸') && !card('示例新地区')); assert.match(main(), /黑海岸共 1 个区域，全部完成100%/); assert.match(main(), /示例新地区来源没有提供各区域的进度探索度未知/)
  assert.match(main(), /差一点就满85% 以上的区域.*云陵谷瑝珑98\.2%还差 1\.8%/); assert.match(main(), /205 只已收录轻波级96 只巨浪级67 只怒涛级30 只海啸级12 只/)
})

test('the tower switches between its seasons, each by its last reading', async t => {
  await open(t, 'combat'); await until(() => /上期（.*结束）36 \/ 36 星/.test(main()))
  button('逆境深塔').click(); await until(sheet)
  const list = () => [...sheet().querySelectorAll('[aria-label=各期深境区星数] button')]
  assert.equal(list().length, 5); assert.match(text(list()[0]), /^本期30 \/ 36/); assert.equal(list()[0].getAttribute('aria-pressed'), 'true')
  assert.match(text(sheet()), /满星层数10 \/ 12这一期19 天后结束/); assert.doesNotMatch(text(sheet()), /最后一次记录/)
  list()[1].click(); await later(); assert.equal(list()[1].getAttribute('aria-pressed'), 'true')
  assert.match(text(sheet()), /深境区星数36 \/ 36满星层数12 \/ 12最后一次记录/); assert.match(text(sheet()), /第 4 层.*今汐/)
  button('全部 6 期', sheet()).click(); await later(); assert.match(text(list()[5]), /未知$/)
  await pick('看哪一期', '本期'); assert.equal(list()[0].getAttribute('aria-pressed'), 'true')
})

test('a tower history that fails or is empty leaves the live season alone', async t => {
  const { cloud } = await open(t, 'combat', cloud => { cloud.routes[`GET ${ROLE}wuwa/history`] = 502 })
  button('逆境深塔').click(); await until(sheet); await until(() => /以前各期没有读到/.test(text(sheet())))
  assert.match(text(sheet()), /30 \/ 36/); assert.doesNotMatch(main(), /上期/); assert.ok(!sheet().querySelector('[aria-label=各期深境区星数]'))
  cloud.routes[`GET ${ROLE}wuwa/history`] = { role_id: '100000001', server_id: SERVER, kind: 'tower', items: [], total: 0 }
  button('重新读取', sheet()).click(); await until(() => /还没有以前各期的记录/.test(text(sheet()))); assert.match(text(sheet()), /第 4 层/)
})

test('the tower history of one account never reaches the next one', async t => {
  const { cloud } = await open(t, 'combat'), slow = held(cloud, `GET ${ROLE}wuwa/history`, null)
  assert.ok(slow); await until(() => /上期/.test(main()))
  const other = cloud.snapshots['wuwa-1'].account; cloud.snapshots['wuwa-1'].account = { ...other, extra: { ...other.extra, role_id: '100000009' } }
  button('更新显示').click(); await until(() => !/上期/.test(main())); slow.answer?.(); await later(); assert.doesNotMatch(main(), /上期/)
})

test('play buttons switch the entire WuWa report and weighted rows without a new reading', async t => {
  const { cloud } = await open(t, 'roles')
  const data = fakeDetail([1304, '今汐', '衍射', '长刃', 5, 90, 2, 6])
  const profile = (play, score, tip, tone) => ({
    schema: 'wuwa-progress-v1', title: '今汐 · ' + play, lines: [tip], notes: [],
    sections: [{ heading: '培养', summary: [tip], details: [] }, { heading: '声骸', summary: [], details: [] }],
    marks: [{ position: 1, limit: 50, score, grade: 'A', main: 'ok', tip: '', tones: [tone, 'none', 'none', 'none', 'none'] }],
  })
  cloud.routes[`GET ${ROLE}wuwa/roles/1304`] = {
    fetched_at: new Date(NOW).toISOString(), payload: { role_id: '100000001', server_id: SERVER, character_id: '1304', data },
    role_progress: { ...profile('站场', '32.25', '共鸣技能 6 → 9', 'high'), play: '站场',
      plays: [{ play: '站场' }, { play: '速切', report: profile('速切', '30.11', '共鸣回路 8 → 10', 'low') }] },
  }
  cloud.routes[`PUT ${ROLE}assessment/wuthering_waves/1304/play`] = body => {
    assert.deepEqual(body, { play: '速切' })
    return body
  }
  button('今汐').click()
  const group = await until(() => sheet()?.querySelector('[aria-label="评分玩法"]'), 'WuWa play options')
  const gear = sheet().querySelector('section[aria-label="声骸"] .group\\/echo').closest('section')
  assert.match(text(gear), /32\.25/)
  button('速切', group).click()
  await until(() => text(sheet()).includes('共鸣回路 8 → 10'), 'second play')
  assert.doesNotMatch(text(sheet()), /共鸣技能 6 → 9|32\.25/)
  assert.match(text(gear), /30\.11/)
  assert.equal(gear.querySelectorAll('li [data-weight="low"]').length, 1)
  assert.equal(gear.querySelectorAll('li [data-weight="high"]').length, 0)
  assert.equal(asked(cloud, /GET .*\/wuwa\/roles\/1304$/).length, 1)
})
