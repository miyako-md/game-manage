import { test } from 'node:test'
import assert from 'node:assert/strict'
import { calendarEventKey, categoryOf, eventCountdown, exportCalendar, alarmTime } from './calendar-tools.js'

const row = { gameId: 'nte', name: '雪停的夜', gameName: '异环', category: '时装折扣', start_date: '2026-12-17', end_at: '2027-01-28T05:59:00+08:00' }
const now = Date.parse('2027-01-26T21:59:00Z')
test('calendar selection survives reordered snapshots and distinguishes phases', () => {
  assert.equal(calendarEventKey(row),calendarEventKey({...row,id:'changed',source_post_id:'other'}))
  assert.notEqual(calendarEventKey(row),calendarEventKey({...row,start_date:'2027-01-02'}))
  assert.equal(categoryOf(row),'商城活动')
  assert.equal(categoryOf({category:'弧盘研募'}),'武器卡池')
  assert.equal(categoryOf({category:'签到'}),'签到福利')
  assert.equal(categoryOf({category:'角色卡池'}),'角色卡池')
  assert.equal(categoryOf({category:'网页充值活动'}),'网页活动')
  assert.equal(categoryOf({category:'材料双倍'}),'资源双倍')
})
test('do not guess a countdown or alarm when time is imprecise', () => {
  assert.match(eventCountdown(row,now),/1 天/)
  assert.equal(alarmTime(row,1),now+23*3600000)
  const vague = {...row,end_at:null,end_date:'2027-01-28'}
  assert.equal(alarmTime(vague,1),null)
  assert.equal(eventCountdown(vague,now),'')
  const result = exportCalendar([vague,{}],{},now)
  assert.equal(result.count,1)
  assert.match(result.text,/DTEND;VALUE=DATE:20270129/)
})
test('single and bulk exports share stable entries, interpreting unzoned instants as Beijing time', () => {
  const precise = {...row,name:'跨年活动',start_date:null,start_at:'2026-12-31 23:00',end_at:'2027-01-01 09:00'}
  const day = {...row,end_at:null,end_date:'2026-12-31'}
  const snapshot = Date.parse('2026-12-20T12:00:00Z')
  const prefs = {[calendarEventKey(precise)]:{hours:3}}
  const single = exportCalendar([precise],prefs,snapshot)
  const bulk = exportCalendar([day,precise,{...row,start_date:'2026-11-31'}],prefs,snapshot)
  assert.equal(bulk.count,2)
  assert.ok(bulk.text.includes(single.text.match(/BEGIN:VEVENT[\s\S]*END:VEVENT/)[0]))
  assert.match(bulk.text,/DTSTART:20261231T150000Z\r\nDTEND:20270101T010000Z/)
  assert.match(bulk.text,/DTEND;VALUE=DATE:20270101/)
  assert.match(bulk.text,/TRIGGER;VALUE=DATE-TIME:20261231T220000Z/)
  for (const changed of [{...precise,stale:true},precise]) {
    const saved = {[calendarEventKey(precise)]:{hours:3,done:!changed.stale}}
    assert.ok(!exportCalendar([changed],saved,snapshot).text.includes('VALARM'))
  }
})
test('iCalendar folds UTF-8 safely, escapes hostile titles and carries an absolute Beijing deadline alarm', () => {
  const attack = {...row,name:'雪'.repeat(50)+'\nBEGIN:VEVENT,;'}
  const out = exportCalendar([attack],{[calendarEventKey(attack)]:{hours:1}},now)
  assert.equal(out.text.match(/\r\nBEGIN:VEVENT/g).length,1)
  assert.ok(out.text.split('\r\n').every(line=>Buffer.byteLength(line)<=75))
  assert.match(out.text,/TRIGGER;VALUE=DATE-TIME:20270127T205900Z/)
  assert.match(out.text,/DTSTART;VALUE=DATE:20261217/)
  assert.match(out.text,/DTEND;VALUE=DATE:20270129/)
  assert.match(out.text,/DESCRIPTION:截止 2027-01-28 05:59/)
  assert.match(exportCalendar([{...row,start_date:null}],{},now).text,/DTSTART:20270127T215900Z/)
  assert.equal(exportCalendar([{...row,start_date:'2028-01-01'}],{},now).count,0)
})
