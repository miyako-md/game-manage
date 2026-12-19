import { test } from 'node:test'
import { browserCalendarBoundary, calendarBoundary, eventStatus } from './calendar.js'
import assert from 'node:assert/strict'
import { calendarEventKey, categoryOf, eventCountdown, exportCalendar, alarmTime } from './calendar-tools.js'

const row = { gameId: 'nte', name: '雪停的夜', gameName: '异环', category: '时装折扣', start_date: '2026-12-17', end_at: '2027-01-28T05:59:00+08:00' }
const now = Date.parse('2027-01-26T21:59:00Z')
test('estimated deadlines remain tentative in dates, status, countdown and opt-in alarms', () => {
  const event = {...row,end_precision:'estimated',end_basis:'根据过往周期',end_text:'下版本维护前'}
  assert.match(browserCalendarBoundary(event,'end'),/预计/)
  assert.match(calendarBoundary({...event,end_precision:'version_end',end_estimated:true},'end'),/预计/)
  assert.match(eventStatus(event,now+90000000),/预计/)
  assert.match(eventCountdown(event,now),/预计/)
  const exportOne = prefs => exportCalendar([event],{[calendarEventKey(event)]:prefs},now).text.replace(/\r\n /g,'')
  const plain = exportOne({hours:1})
  assert.match(plain,/STATUS:TENTATIVE/)
  assert.match(plain,/SUMMARY:.*预计截止/)
  assert.match(plain,/DESCRIPTION:.*根据过往周期/)
  assert.doesNotMatch(plain,/VALARM/)
  assert.match(exportOne({hours:1,estimateAccepted:event.end_at}),/BEGIN:VALARM[\s\S]*DESCRIPTION:.*预计截止/)
})
test('manual and conditional deadlines carry provenance in the calendar', () => {
  const manual={...row,end_precision:'manual',end_basis:'公告补录'}
  assert.match(calendarBoundary(manual,'end'),/管理员/)
  assert.match(exportCalendar([manual],{},now).text,/管理员/)
  const conditional={...row,end_at:null,end_precision:'version_end',end_text:'下版本维护前'}
  assert.equal(eventStatus(conditional,now),'条件截止')
  assert.equal(alarmTime(conditional,1),null)
  assert.match(exportCalendar([conditional],{},now).text,/下版本维护前/)
  const linked = {...row,end_precision:'dependent',end_basis:'第三期寻访',end_text:'三轮寻访后'}
  assert.match(calendarBoundary(linked,'end'),/2027-01-28 05:59 · 关联活动截止/)
  assert.match(browserCalendarBoundary(linked,'end'),/关联活动截止/)
})
test('calendar selection survives reordered snapshots and distinguishes phases', () => {
  assert.equal(calendarEventKey(row),calendarEventKey({...row,id:'changed',source_post_id:'other'}))
  const open = {...row,end_at:null,end_date:null,end_precision:'version_end'}
  for (const end_precision of ['estimated','manual','version_end']) {
    assert.equal(calendarEventKey(open),calendarEventKey({...open,end_precision,end_at:'2027-01-07T04:00:00+08:00'}))
  }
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
