import test from 'node:test'
import assert from 'node:assert/strict'
import { parseStarRail, exportUigf } from './archive-star-rail.js'

const row = {
  id: '1683425160001357994', gacha_type: '11', gacha_id: '2078',
  item_id: '1001', name: '三月七', rank_type: '4', item_type: '角色',
  count: '1', time: '2024-02-29 23:59:59',
}
const account = { uid: '123456789', timezone: 8, list: [row] }
const uigf = { info: { version: 'v4.2' }, hkrpg: [account] }
const response = (rows, tz = 8) => ({ retcode: 0, data: { region_time_zone: tz, list: rows } })

test('UIGF isolates Star Rail accounts and keeps same-second 19-digit IDs exact', () => {
  const doc = {
    ...uigf, hk4e: [{ uid: '000', list: [row] }], nap: [{ uid: '001' }],
    hkrpg: [
      { ...account, list: [{ ...row, authkey: 'private' }] },
      { uid: 600000001, timezone: -5, list: [row] },
      { ...account, list: [{ ...row, id: '1683425160001357995' }] },
    ],
  }
  const parsed = parseStarRail(doc)
  assert.deepEqual(parsed.map(p => [p.uid, p.timezone, p.records.length]), [
    ['123456789', 8, 2], ['600000001', -5, 1],
  ])
  assert.deepEqual(parsed[0].records[0], {
    id: '1683425160001357994', pool: '11', banner: '角色活动跃迁', name: '三月七',
    rank: 4, time: '2024-02-29 23:59:59', order: 0, bannerId: '2078', itemId: '1001', kind: '角色',
  })
  assert.equal(parsed[0].records[1].id, '1683425160001357995')
})

test('SRGF v1.0 and official responses preserve server time and handle optional detail fields', () => {
  const [legacy] = parseStarRail({
    info: { uid: '765432101', srgf_version: 'v1.0', region_time_zone: 1 },
    list: [{ ...row, name: undefined, rank_type: undefined, item_type: undefined }],
  })
  assert.equal(legacy.timezone, 1)
  assert.equal(legacy.records[0].time, '2024-02-29 23:59:59')
  assert.match(legacy.records[0].name, /1001/)
  assert.equal(legacy.records[0].rank, null)
  assert.match(legacy.warning, /星级/)
  const parsed = parseStarRail(response([{ ...row, uid: 600000001 }], '-5'))
  assert.equal(parsed[0].uid, '600000001')
  assert.equal(parsed[0].timezone, -5)
  assert.equal(parsed[0].records[0].time, '2024-02-29 23:59:59')
})

test('all six pools stay separate, including collaboration warps', () => {
  const rows = [1, 2, 11, 12, 21, 22].map((gacha_type, i) => ({ ...row, uid: '123', id: i + 1, gacha_type }))
  const [profile] = parseStarRail(response(rows))
  assert.deepEqual(profile.records.map(r => r.pool), ['1', '2', '11', '12', '21', '22'])
  assert.deepEqual(profile.records.map(r => r.banner), [
    '群星跃迁', '始发跃迁', '角色活动跃迁', '光锥活动跃迁', '角色联动跃迁', '光锥联动跃迁',
  ])
})

test('existing gacha-list files can be re-read without a separate UIGF export', () => {
  const common = { uid: '123456789', region_time_zone: 8, typeMap: {}, result: [['11', [row]]] }
  const compact = ['2024-02-29 23:59:59', '三月七', '角色', 4, '11', '1683425160001357994', '1001', '2078', '1']
  const aurora = { ...common, format: 'aurora-v1', game: 'starrail', result: [['11', [compact]]] }
  assert.deepEqual(parseStarRail(common), parseStarRail(uigf))
  assert.deepEqual(parseStarRail(aurora), parseStarRail(uigf))
  assert.throws(() => parseStarRail({ ...aurora, game: 'genshin' }))
  assert.throws(() => parseStarRail({ ...common, result: [['1', [row]]] }))
})

test('invalid or ambiguous documents never silently attribute pulls to another UID', () => {
  for (const doc of [
    null, { info: { version: 'v4.1' }, hk4e: [account] },
    { ...uigf, info: { version: 'v5.0' } }, { ...uigf, hkrpg: [] },
    { ...uigf, hkrpg: [{ ...account, uid: '1a' }] },
    { ...uigf, hkrpg: [{ ...account, uid: '1'.repeat(21) }] },
    { ...uigf, hkrpg: [{ ...account, timezone: 13.5 }] },
    { ...uigf, hkrpg: [account, { ...account, timezone: -5 }] },
    { ...uigf, hkrpg: [{ ...account, list: [{ ...row, uid: '999' }] }] },
    { ...response([]), retcode: -101, message: 'private' }, response([]), response([row]),
    response([{ ...row, uid: '123' }, { ...row, uid: '124' }]),
    { data: { uid: '123', list: [{ ...row, uid: '987' }] } },
  ]) assert.throws(() => parseStarRail(doc), err => !String(err).includes('private'))
})

test('unsafe numbers, unsupported pools, malformed timestamps and aggregates are rejected', () => {
  for (const patch of [
    { id: 1683425160001357994 }, { id: '1'.repeat(20) }, { id: 'x' },
    { time: '2026-02-29 03:11:31' }, { time: '2026-01-01 24:00:00' }, { time: '2026-01-01T10:00:00Z' },
    { rank_type: '6' }, { gacha_type: '301' }, { gacha_type: '__proto__' },
    { count: '10' }, { name: {}, item_id: undefined }, { name: '', item_id: undefined },
  ]) assert.throws(() => parseStarRail(response([{ ...row, uid: '123', ...patch }])))
})

test('UIGF export round-trips records and omits secrets, unknown rank and unrelated profile fields', () => {
  const [profile] = parseStarRail({ ...uigf, hkrpg: [{ ...account, list: [
    row, { ...row, id: '1683425160001357995', gacha_type: '21', rank_type: null },
  ] }] })
  const exported = exportUigf({ ...profile, url: 'private', arbitrary: true })
  assert.equal(exported.info.version, 'v4.2')
  assert.ok(exported.info.export_app && exported.info.export_app_version)
  assert.ok(Math.abs(Date.now() / 1000 - Number(exported.info.export_timestamp)) < 3)
  assert.equal(exported.hkrpg[0].timezone, 8)
  assert.deepEqual(exported.hkrpg[0].list[0], row)
  assert.ok(!('rank_type' in exported.hkrpg[0].list[1]))
  assert.ok(!JSON.stringify(exported).includes('private'))
  assert.deepEqual(parseStarRail(exported), [profile])
})

test('records missing item or banner identifiers stay usable but cannot produce invalid UIGF', () => {
  for (const missing of ['gacha_id', 'item_id']) {
    const [profile] = parseStarRail(response([{ ...row, uid: '123', [missing]: undefined }]))
    assert.equal(profile.records[0].name, '三月七')
    assert.throws(() => exportUigf(profile), /通用备份/)
  }
})

test('official responses cannot hide a different UID or game in the outer wrapper', () => {
  const doc = response([{ ...row, uid: '123' }])
  for (const patch of [
    { uid: '124' }, { info: { uid: '124' }, data: { ...doc.data, uid: '123' } },
    { game_biz: 'nap_cn' }, { game: 'genshin' },
  ]) assert.throws(() => parseStarRail({ ...doc, ...patch }))
})

test('links and session fields are never returned even when placed in a display field', () => {
  for (const name of ['authkey = private', 'token: private', 'cookie=private', 'app://private']) {
    const doc = response([{ ...row, uid: '123', name }])
    assert.throws(() => parseStarRail(doc), err => !String(err).includes('private'))
    const [profile] = parseStarRail(uigf)
    profile.records[0].kind = name
    assert.throws(() => exportUigf(profile), err => !String(err).includes('private'))
  }
})
