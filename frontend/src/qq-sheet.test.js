import test from 'node:test'
import assert from 'node:assert/strict'
import { calendarContent, endText, leftText, readEvents, sourceNotes, startText, updatedText } from './qq-sheet/calendar-sheet.js'
import { choosePictures, createPictures } from './qq-sheet/pictures.js'
import { CALENDAR_HEADS } from './qq-sheet/pictures.js'
import { dateLine, drawLine, headline, nearEvents, periods, readCard, readings, updatedLine } from './qq-sheet/overview-sheet.js'
import { newsNotes, readNews, updatedText as newsUpdated } from './qq-sheet/news-sheet.js'
import { drawCode } from './qq-sheet/qr-code.js'
import { eventStandIn } from './web/app/art.js'

const NOW = Date.parse('2026-12-24T20:30:00+08:00')
const read = (gameId, payload, more = {}) => [[{ game_id: gameId }], { [gameId]: { events: { payload, state: 'ok', stale: false, fetched_at: '2026-12-24T12:00:00Z', ...more } } }]
const content = (payload, all = false, now = NOW, gameId = 'nte') => calendarContent(readEvents(...read(gameId, payload)), now, all)
const ends = (name, end, more) => ({ name, category: '限时活动', start_at: '2026-12-01T10:00:00+08:00', ...(end.length > 10 ? { end_at: end } : { end_date: end }), ...more })
const starts = (name, start) => ({ name, category: '限时活动', ...(start.length > 10 ? { start_at: start } : { start_date: start }), end_at: '2027-03-01T04:00:00+08:00' })
const names = list => list.map(event => event.name)

test('the calendar of all games lists up to and including the 21st day, by Beijing date', () => {
  const shown = content([ends('第 21 天最后一分钟', '2027-01-14T23:59:00+08:00'), ends('第 22 天零点', '2027-01-15T00:00:00+08:00'), ends('只有日期 21', '2027-01-14'), ends('只有日期 22', '2027-01-15'),
    starts('开始 21', '2027-01-14T23:59:00+08:00'), starts('开始 22', '2027-01-15T00:00:00+08:00'), starts('开始日期 21', '2027-01-14'), starts('开始日期 22', '2027-01-15')])
  assert.deepEqual(names(shown.live), ['第 21 天最后一分钟', '只有日期 21'])
  assert.deepEqual(names(shown.soon), ['开始日期 21', '开始 21'])
  assert.deepEqual([shown.later, shown.far], [2, 2])
  assert.deepEqual(shown.groups.map(group => [group.date, group.left, group.count]), [['1/14', 21, 2]])
  // Just after midnight in Beijing the same event is one day nearer.
  assert.equal(content([ends('第 22 天零点', '2027-01-15T00:00:00+08:00')], false, Date.parse('2026-12-24T16:01:00Z')).live.length, 1)
})

test('a QR code keeps whole pixels, at least 8 for a module, and a quiet zone of 4', () => {
  for (const count of [21, 37, 57]) {
    const { size, pixels, quiet } = drawCode(Array(count).fill('1'.repeat(count)))
    assert.deepEqual([size, quiet, pixels % size], [count + 8, 4, 0])
    assert.ok(pixels / size >= 8 && pixels <= 1000)
  }
  assert.equal(drawCode(['0110', '1001']).dark, 'M1 0h2v1h-2zM0 1h1v1h-1zM3 1h1v1h-1z')
})

test('one game lists everything and counts nothing as left out', () => {
  const shown = content([ends('很远', '2027-06-01T04:00:00+08:00'), starts('以后', '2027-05-01T04:00:00+08:00'), { name: '长期', category: '限时活动', start_date: '2026-12-01', permanent: true }, { name: '未定', category: '限时活动' }], true)
  assert.deepEqual([names(shown.live), names(shown.soon), names(shown.permanent), names(shown.unknown)], [['很远'], ['以后'], ['长期'], ['未定']])
  assert.deepEqual([shown.later, shown.far], [0, 0])
})

test('ended events disappear, and an event without a known start still has its deadline', () => {
  const shown = content([ends('结束', '2026-12-24T20:30:00+08:00'), ends('昨天', '2026-12-23'), ends('今天', '2026-12-24'), { name: '只知截止', category: '限时活动', end_at: '2026-12-26T04:00:00+08:00' }])
  assert.deepEqual(names(shown.live), ['今天', '只知截止'])
  assert.deepEqual([shown.permanent.length, shown.unknown.length], [0, 0])
})

test('an event read twice is shown once, under its real category', () => {
  const twice = { start_date: '2026-12-22', end_at: '2027-01-14T09:59:00+08:00' }, broken = { ...twice, name: '卡池', category: '、[另一个]角色活动唤取，「武器」武器活动唤取限时开启！' }, good = { ...twice, name: '卡池', category: '角色活动唤取' }
  for (const rows of [[good, broken], [broken, good]]) assert.deepEqual(readEvents(...read('wuthering_waves', rows)).map(event => event.category), ['角色活动唤取'])
  assert.equal(readEvents(...read('wuthering_waves', [broken]))[0].category, '活动')
})

test('times say 约 when they are worked out and stay dates when only a date is known', () => {
  const [exact, about, day, aboutDay] = readEvents(...read('nte', [ends('a', '2027-01-07T04:00:00+08:00'), ends('b', '2027-01-07T04:00:00+08:00', { end_estimated: true }), ends('c', '2027-01-07'), ends('d', '2027-01-07', { end_precision: 'estimated' })]))
  assert.deepEqual([exact, about, day, aboutDay].map(endText), ['04:00', '约 04:00', '', '约 1月7日'])
  const [tomorrow, later] = readEvents(...read('nte', [starts('a', '2026-12-25T10:00:00+08:00'), starts('b', '2027-01-02')]))
  assert.deepEqual([tomorrow, later].map(event => startText(event, NOW)), ['明天 10:00', '1月2日'])
  assert.deepEqual([0, 1, 2].map(leftText), ['今天', '明天', '还有 2 天'])
})

test('only the names that always mean the limited pool are changed', () => {
  assert.equal(readEvents(...read('nte', [{ name: 'a', category: '角色卡池' }]))[0].category, '限定角色棋盘')
  assert.equal(readEvents(...read('endfield', [{ name: 'a', category: '角色寻访' }]))[0].category, '角色寻访')
})

test('pools are large unless there is one; two of a day are both large', () => {
  const at = '2027-01-07T04:00:00+08:00', pool = name => ends(name, at, { category: '角色卡池' }), shape = rows => content(rows).groups.map(group => [names(group.large), names(group.small)])[0]
  assert.deepEqual(shape([pool('一'), ends('甲', at), ends('乙', at)]), [[], ['一', '甲', '乙']])
  assert.deepEqual(shape([ends('甲', at), pool('一'), pool('二')]), [['一', '二'], ['甲']])
  assert.deepEqual(shape([ends('甲', at), ends('乙', at)]), [['甲', '乙'], []])
})

test('old, failed and missing data are named for their game', () => {
  const notes = (payload, more) => sourceNotes(...read('nte', payload, more), NOW).map(note => note.text)
  assert.deepEqual(notes(null, { state: 'never' }), ['还没有活动数据'])
  assert.deepEqual(notes(null, { state: 'error' }), ['活动数据读取失败'])
  assert.deepEqual(notes([ends('a', '2027-01-07')], { stale: true, fetched_at: '2026-12-20T12:00:00Z' }), ['活动数据已过期，更新于 12月20日'])
  assert.deepEqual(notes([ends('a', '2027-01-07', { source_stale: true, fetched_at: '2026-12-19T12:00:00Z' }), ends('b', '2027-01-07')]), ['1 个活动的数据已过期，更新于 12月19日'])
  assert.deepEqual(notes([]), ['没有公布的活动'])
  assert.deepEqual(notes([ends('a', '2027-01-07')]), [])
  const games = [{ game_id: 'a' }, { game_id: 'b' }], row = fetched_at => ({ events: { payload: [], fetched_at } })
  assert.equal(updatedText(games, { a: row('2026-12-23T12:00:00Z'), b: row('2026-12-23T12:00:00Z') }, id => id), '12月23日')
  assert.equal(updatedText(games, { a: row('2026-12-23T12:00:00Z'), b: row('2026-12-22T12:00:00Z') }, id => id), 'a 12月23日、b 12月22日')
})

test('pictures: its own, its notice, then a scene of the game that no other event shows', () => {
  const event = (id, more = {}) => ({ id, name: id, gameId: 'nte', category: '限时活动', ...more })
  const cities = Array.from({ length: 10 }, (_, index) => `scene-nte-city-${index + 1}`)
  const pictures = createPictures({ images: ['https://x/own.jpg', 'https://x/notice.jpg'], art: [...cities, 'scene-nte'] })
  const chosen = choosePictures([event('own', { own_images: ['https://x/gone.jpg', 'https://x/own.jpg'], image_urls: ['https://x/notice.jpg'] }), event('kept', { own_images: ['/api/art/scene-nte-city-3.webp'] }),
    event('notice', { image_urls: ['https://x/cover.jpg', 'https://x/notice.jpg'] }), event('gone', { own_images: ['https://x/gone.jpg'] }), ...'abcdef'.split('').map(id => event(id))], pictures)
  assert.equal(chosen.own, 'https://x/own.jpg')
  assert.equal(chosen.kept, '/art/event/scene-nte-city-3.webp')
  assert.equal(chosen.notice, 'https://x/notice.jpg')
  assert.equal(new Set(Object.values(chosen)).size, 10)
  assert.deepEqual([...pictures.missing], ['gone'])
  // The same scene as on the site when nothing else wants it.
  assert.equal(choosePictures([event('单独')], createPictures({ art: cities })).单独, eventStandIn(event('单独')).replace('/api/art/', '/art/event/'))
  assert.equal(choosePictures([event('没有图')], createPictures()).没有图, '')
})

// --- 我的

const AT = '2026-12-24T12:27:00Z', OLD = '2026-12-20T12:30:00Z'
const part = (payload, more) => ({ payload, fetched_at: AT, state: 'ok', complete: null, stale: false, ...more })
const failed = { state: 'error', stale: true, fetched_at: OLD }
const stamina = (current, maximum, full, more) => part({ schema_version: 1, current, maximum, expected_full_at: full, ...more })
const FULL = '2026-12-25T05:18:00+08:00', TIDE = [{ name: '活跃度', cur: 60, total: 100 }, { name: '战歌重奏收取次数', cur: 1, total: 3 }, { name: '结晶单质', cur: 9, total: 480 }]
const game = (id, more) => readCard({ game_id: id, account: part({ schema_version: 1, nickname: '某人', level: 80 }), draw: {}, ...more }, NOW)
const wuwa = more => game('wuthering_waves', { stamina: stamina(152, 240, FULL), progress: part(TIDE), ...more })
const nte = (more, state) => game('nte', { stamina: { ...stamina(240, 240, null, { city_current: 86, city_maximum: 100, daily_activity: 100, weekly_remaining: 2, ...more }), ...state } })
const endfield = more => game('endfield', { stamina: stamina(74, 200, '2026-12-25T11:36:00+08:00'), progress: part({ schema_version: 1, items: [{ id: 'daily', name: '每日活跃', cur: 100, total: 100 }, { id: 'weekly', name: '每周任务', cur: 7, total: 10 }] }), ...more })
const todos = card => card.todos.map(todo => `${todo.name} ${todo.value}`)

test('a card says how full the stamina is and what is left to do', () => {
  assert.equal(dateLine(NOW), '12月24日 星期四 20:30')
  assert.deepEqual([wuwa().who, wuwa().line.text, todos(wuwa())], ['某人 80 级', '明天 05:18 回满', ['活跃度 60 / 100', '战歌重奏 还剩 2 次']])
  assert.deepEqual([nte().line, todos(nte())], [{ text: '已满', warn: true }, ['日常活跃 已完成', '周本 还剩 2 次', '都市活力 86 / 100']])
  assert.deepEqual(todos(endfield()), ['每日活跃 已完成', '每周任务 还差 3 项'])
  assert.deepEqual([nte({ current: 300 }).line.text, nte({ current: 300 }).stamina.value], ['已满', 300])
  // What is not known is left out, a zero stays a zero.
  assert.deepEqual(todos(nte({ daily_activity: null, weekly_remaining: 0, city_current: 0, city_maximum: null })), ['周本 已完成', '都市活力 0 / 未知'])
})

test('old, expired and missing readings never look current', () => {
  const old = nte({}, failed), expired = nte({}, { ...failed, state: 'auth_expired' })
  assert.deepEqual([old.line.text, ...todos(old)], ['12月20日 20:30 的数据，待更新', '日常活跃 待更新', '周本 待更新', '都市活力 待更新'])
  assert.deepEqual([expired.line.text, ...todos(expired)], ['授权已过期，需要重新授权', '日常活跃 待更新', '周本 待更新', '都市活力 待更新'])
  assert.deepEqual([game('endfield', {}).line.text, game('nte', { stamina: part(null, { fetched_at: null, state: 'never' }) }).line.text], ['没有接入森空岛，看不到理智', '还没有读取过'])
  assert.equal(game('endfield', {}).stamina.value, null)
  // Yesterday's activity is not today's; a week whose reset has passed is not finished.
  assert.equal(todos(nte({}, { fetched_at: '2026-12-23T12:00:00Z' }))[0], '日常活跃 待更新')
  assert.deepEqual(todos(wuwa({ progress: part([{ name: '战歌重奏', cur: 3, total: 3, refresh_at: '2026-12-24T04:00:00+08:00' }]) })), ['战歌重奏 待更新'])
})

test('the first line is about the game the website would put first', () => {
  const say = (...cards) => { const { card, title, text } = headline(cards); return [card.game_id, title, text] }
  assert.deepEqual(say(wuwa(), nte(), endfield()), ['nte', '体力已满', '周本还剩 2 次'])
  assert.deepEqual(say(endfield(), wuwa()), ['wuthering_waves', '明天 05:18 回满', '现在 152 / 240，活跃度还差 40，战歌重奏还剩 2 次'])
  const expired = nte({}, { ...failed, state: 'auth_expired' })
  assert.deepEqual(say(expired, endfield())[0], 'endfield')
  assert.deepEqual(say(game('endfield', {}), expired), ['nte', '授权已过期', '重新授权后继续更新'])
  assert.deepEqual(say(nte({}, failed)), ['nte', '体力待更新', '12月20日 20:30 的数据是 240 / 240'])
  assert.deepEqual(say(game('endfield', {})), ['endfield', '看不到理智', '没有接入森空岛'])
})

test('the footer names the oldest reading that no card names itself', () => {
  const at = (id, time) => game(id, { stamina: { ...stamina(1, 240, FULL), fetched_at: time } })
  assert.deepEqual(readings([at('nte', '2026-12-24T12:27:00Z'), at('wuthering_waves', '2026-12-24T12:10:00Z')], NOW), { late: {}, updated: '20:10' })
  assert.deepEqual(readings([at('nte', '2026-12-24T12:27:00Z'), at('wuthering_waves', '2026-12-23T12:10:00Z')], NOW), { late: { wuthering_waves: '体力更新于 12月23日 20:10' }, updated: '20:27' })
  assert.deepEqual(readings([nte({}, failed), game('endfield', {})], NOW), { late: {}, updated: '' })
})

test('periods stand by date, and one that has passed shows no result', () => {
  const rows = [{ name: '逆境深塔·深境区', cur: 30, total: 36, refresh_at: '2027-01-12T04:00:00+08:00' }, { name: '冥歌海墟·再生-湍渊', cur: 24000, total: 24000, refresh_at: '2026-12-24T04:00:00+08:00' },
    { name: '电台等级', cur: 41, total: 0 }, { name: '终焉矩阵-稳态协议', cur: 0, total: 0 }, { name: '本周经验', cur: 1, total: 9 }, { name: '活跃度', cur: 1, total: 100 }]
  const tiles = periods([wuwa({ progress: part(rows) }), endfield({ challenge: part({ name: '警觉赛季', stars: 21, end_at: '2027-01-07T04:00:00+08:00', end_estimated: true }) })], NOW)
  assert.deepEqual(tiles.map(tile => [tile.name, tile.value, tile.total, tile.unit, tile.when]), [['冥歌海墟', null, null, '分', '已重置，等待更新'], ['战争回响', 21, null, '星', '约 1月7日 结束，约 14 天后'],
    ['逆境深塔 深境区', 30, 36, '星', '1月12日 重置，19 天后'], ['电台等级', 41, null, '级', '结束时间未提供']])
  assert.equal(periods([wuwa({ progress: part([rows[0]], failed) })], NOW)[0].old, '12月20日 20:30 的数据')
  assert.equal(periods([wuwa({ progress: part([{ ...rows[0], refresh_at: '2026-12-25T04:00:00+08:00' }]) })], NOW)[0].when, '明天 04:00 重置')
  assert.deepEqual(periods([nte(), endfield()], NOW), [])
})

test('near events show the marked ones, the start first, with the calendar\'s picture for each', () => {
  const rows = [ends('没有图甲', '2026-12-30T04:00:00+08:00'), ends('封面共用乙', '2026-12-31T04:00:00+08:00', { image_urls: ['https://web.hycdn.cn/cover.jpg'] }), ends('封面共用丙', '2027-01-04T04:59:00+08:00', { image_urls: ['https://web.hycdn.cn/cover.jpg'], shown: true }),
    ends('有图', '2026-12-29T04:00:00+08:00', { own_images: ['https://web.hycdn.cn/own.jpg'] }), { ...starts('要开始', '2026-12-25T10:00:00+08:00'), shown: true }, ends('预计', '2027-01-07T04:00:00+08:00', { end_estimated: true, shown: true }), ends('今天', '2026-12-24T23:59:00+08:00', { shown: true })]
  const [games, snapshots] = read('nte', rows), { shown, listed, notes } = nearEvents({ games, snapshots }, NOW)
  assert.deepEqual(shown.map(event => [event.name, event.when, event.left]), [['要开始', '12月25日 10:00 开始', '明天开始'], ['今天', '12月24日 23:59 截止', '今天截止'], ['封面共用丙', '1月4日 截止', '还有 11 天'], ['预计', '约 1月7日 截止', '约 14 天']])
  assert.deepEqual([names(listed).includes('有图'), notes], [false, []])
  const places = ['scene-nte', ...Array.from({ length: 10 }, (_, index) => `scene-nte-city-${index + 1}`)], { groups, soon } = content(rows)
  const calendar = choosePictures([...groups.flatMap(group => [...group.large, ...group.small]), ...soon], createPictures({ art: places, images: ['https://web.hycdn.cn/own.jpg'] }), CALENDAR_HEADS)
  const here = choosePictures(listed, createPictures({ art: places }), CALENDAR_HEADS)
  for (const event of shown) assert.equal(here[event.id], calendar[event.id], event.name)
  assert.deepEqual(nearEvents({ games, snapshots: { nte: { events: { payload: null, state: 'error' } } } }, NOW).notes, [{ gameId: 'nte', text: '活动数据读取失败' }])
})

test('a pool says what is certain and names what is missing', () => {
  const line = draw => { const { used, left, after, note } = drawLine({ game_id: 'nte', draw: { pool: '限定角色棋盘', rarity: 'S', hard: 90, count: null, available: null, ...draw } }, NOW); return [used, left, after, note] }
  assert.deepEqual(line({ state: 'exact', count: 12, left: 78, as_of: AT, available: 74 }), [12, 78, '抽内必出 S', '已垫 12 抽，现有资源够抽 74 次'])
  assert.deepEqual(line({ state: 'exact', count: 0, left: 90, as_of: OLD }), [0, 90, '抽内必出 S', '已垫 0 抽（截至 12月20日）'])
  assert.deepEqual(line({ state: 'manual', count: 5, left: 85, rarity: '五星' }), [5, 85, '抽内必出五星', '已垫 5 抽（手动填写）'])
  assert.deepEqual(line({ state: 'lower_bound', count: 34, available: 9, uncertain: true }), [null, null, '保底未知', '至少已垫 34 抽，更早的记录缺失，现有资源至少够抽 9 次'])
  assert.deepEqual([line({ state: 'none' }), line({ state: 'no_access' })], [[null, null, '没有记录', '没有逐抽记录'], [null, null, '没有接入', '没有接入鹰角通行证，看不到寻访记录']])
})

test('a weekly count read before Monday 04:00 waits for an update', () => {
  const read = time => ({ fetched_at: time }), week = time => [todos(wuwa({ progress: part(TIDE, read(time)) }))[1], todos(nte({}, read(time)))[1]]
  assert.deepEqual(week('2026-12-20T20:00:00Z'), ['战歌重奏 还剩 2 次', '周本 还剩 2 次'])
  assert.deepEqual(week('2026-12-20T19:59:59Z'), ['战歌重奏 待更新', '周本 待更新'])
  assert.equal(headline([nte({}, read('2026-12-20T19:59:59Z'))]).text, '')
  // With a reset time of its own, that one counts.
  assert.equal(todos(wuwa({ progress: part([{ name: '战歌重奏', cur: 1, total: 3, refresh_at: '2026-12-28T04:00:00+08:00' }], read('2026-12-24T01:00:00Z')) }))[0], '战歌重奏 还剩 2 次')
})

// --- one game

const full = (id, more) => readCard({ game_id: id, account: part({ nickname: '某人', level: 80 }), draw: {}, ...more }, NOW, true)

test('the picture of one game says only what is left, in the words of that game', () => {
  const card = full('wuthering_waves', { stamina: stamina(152, 240, FULL), progress: part([...TIDE, { name: '千道门扉的异想', cur: 4200, total: 6000, refresh_at: '2026-12-28T04:00:00+08:00' }]) })
  assert.deepEqual(todos(card), ['活跃度 60 / 100', '战歌重奏 还剩 2 次', '结晶单质 9 / 480'])
  assert.equal(headline([card], true).text, '活跃度还差 40，战歌重奏还剩 2 次')
  // 我的 has no room for the weekly run, and it is no task either.
  assert.deepEqual([todos(wuwa({ progress: part([{ name: '千道门扉的异想', cur: 1, total: 6000, refresh_at: '2026-12-28T04:00:00+08:00' }]) })), periods([card], NOW)], [[], []])
  assert.deepEqual(periods([card], NOW, true).map(tile => [tile.name, tile.value, tile.unit, tile.when]), [['千道门扉的异想', 4200, '分', '12月28日 重置，4 天后']])
  const energy = more => full('endfield', { stamina: stamina(200, 200, null, more) })
  assert.equal(headline([energy()], true).title, '理智已满')
  assert.equal(updatedLine(card, NOW), '数据更新于 20:27')
  assert.equal(updatedLine(full('nte', { stamina: { ...stamina(1, 240, FULL), ...failed } }), NOW), '数据停在 12月20日 20:30')
  assert.equal(updatedLine(full('nte', { stamina: { ...stamina(1, 240, FULL), ...failed, state: 'auth_expired' } }), NOW), '数据停在 12月20日 20:30')
  assert.equal(updatedLine(full('endfield', {}), NOW), '没有可用的更新时间')
})

test('the weekly run stands last, and what has no end says that the source gives none', () => {
  const card = full('endfield', { challenge: part({ stars: 21, end_at: null }), monument: part({ passed: 5, total: 9, end_at: null }), crisis: part({ highest: 420 }) })
  assert.deepEqual(periods([card], NOW, true).map(tile => [tile.name, tile.value, tile.total, tile.unit, tile.when]), [['战争回响', 21, null, '星', '来源没有提供结束时间'], ['影拓丰碑', 5, 9, '关', '来源没有提供结束时间'], ['危机合约', 420, null, '', '历史最高']])
  const rows = [{ name: '千道门扉的异想', cur: 1, total: 6000, refresh_at: '2026-12-28T04:00:00+08:00' }, { name: '先约电台', cur: 1, total: 70, refresh_at: '2027-01-17T04:00:00+08:00' }, { name: '电台等级', cur: 3, total: 0 }]
  assert.deepEqual(periods([full('wuthering_waves', { progress: part(rows) })], NOW, true).map(tile => tile.name), ['先约电台', '千道门扉的异想', '电台等级'])
})

test('the activities of one game say when they end without its name', () => {
  const [games, snapshots] = read('nte', [ends('今天', '2026-12-24', { shown: true }), ends('明天', '2026-12-25T04:59:00+08:00', { shown: true }), ends('预计', '2027-01-07T04:00:00+08:00', { end_estimated: true, shown: true }), ends('很远', '2027-06-01', { shown: true })])
  assert.deepEqual(nearEvents({ games, snapshots }, NOW, true).shown.map(event => event.when), ['今天 截止', '明天 04:59 截止', '约 1月7日，还有 14 天', '6月1日，还有 159 天'])
})

test('articles have their cover, or a scene that no other article here has', () => {
  const cover = 'https://web.hycdn.cn/a.jpg', article = (title, more) => ({ game_id: 'nte', title, category: '活动', published_at: '2026-12-22T17:00:00Z', cover_url: null, ...more })
  const pictures = createPictures({ images: [cover], art: ['scene-nte-city-6', 'scene-nte-city-1'] })
  const rows = readNews([article('有', { cover_url: cover }), article('没下载到', { cover_url: 'https://web.hycdn.cn/b.jpg' }), article('没有'), article('也没有'), article('去年', { published_at: '2025-12-01T00:00:00Z' }), article('不知道', { published_at: null })], pictures, NOW)
  assert.deepEqual(rows.slice(0, 4).map(row => row.src), [cover, '/art/event/scene-nte-city-6.webp', '/art/event/scene-nte-city-1.webp', '/art/event/scene-nte-city-6.webp'])
  assert.deepEqual(rows.map(row => row.text), ['活动，12月23日', '活动，12月23日', '活动，12月23日', '活动，12月23日', '活动，2025年12月1日', '活动，日期未知'])
  assert.deepEqual([...pictures.missing], ['没下载到'])
})

test('a game without readable or listable articles says which and since when', () => {
  const source = more => ({ game_id: 'nte', state: 'ok', stale: false, fetched_at: '2026-12-24T12:10:00Z', readable: true, left_out: false, old: 0, ...more }), say = (more, articles = []) => newsNotes([source(more)], articles, NOW).map(note => note.text)
  assert.deepEqual([say({ readable: false, state: 'never' }), say({ readable: false, state: 'error' }), say({ stale: true, fetched_at: OLD }), say({}), say({ left_out: true }), say({ old: 2 }, [{ game_id: 'nte' }]), say({}, [{ game_id: 'nte' }])],
    [['还没有公告数据'], ['公告数据读取失败'], ['公告数据已过期，更新于 12月20日 20:30'], ['没有公告'], ['最近只有宣传内容，没有列出'], ['2 条公告的数据已过期，更新于 20:10'], []])
  assert.deepEqual([newsUpdated(source(), NOW), newsUpdated(source({ fetched_at: null }), NOW)], ['公告更新于 20:10。', ''])
})
