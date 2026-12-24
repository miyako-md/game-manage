import test from 'node:test'
import assert from 'node:assert/strict'
import { calendarContent, endText, leftText, readEvents, sourceNotes, startText, updatedText } from './qq-sheet/calendar-sheet.js'
import { choosePictures, createPictures } from './qq-sheet/pictures.js'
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
