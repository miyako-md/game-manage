import test from 'node:test'
import assert from 'node:assert/strict'
import { readLinkedFile } from './gacha-file.js'

const file = data => new Blob([JSON.stringify(data)])
function read(data, game = 'wuwa') {
  return readLinkedFile(new File([file(data)], 'draws.json'), game, '123:server')
}
const row = { pool:'1', resourceId:'10', time:'2026-01-01 00:00:00', history_gap_before:true }
const archive = { info:{ uid:'123', server_id:'server' }, list:[row] }
test('linked Wuwa file excludes unrelated metadata and keeps coverage gaps', async () => {
  const output = await read({ ...archive, extra:'private', list:[{ ...row, recordId:'private' }] })
  assert.deepEqual(output, archive)
})
test('wrong account, region, missing identity, other game and unknown JSON cannot auto-preview', async () => {
  for (const info of [{uid:'124'}, {uid:'123',server_id:'foreign'}, {}])
    await assert.rejects(read({ ...archive, info }))
  await assert.rejects(read(archive, 'nte'))
  await assert.rejects(read({ private:'unrelated' }))
  await assert.rejects(readLinkedFile({ name:'bad.json', size:2097153 }, 'wuwa', '123:server'), /2 MiB/)
})
test('linked NTE file preserves coverage and pool identity while removing foreign keys', async () => {
  const data = { format:'nte-history-export', format_version:1, banner:{id:'Arc_MiracleBox'},
    scan:{pages_seen:[1,3], skipped_records:1}, records:[{ uid:'one', timestamp:'2026-01-01 00:00:00',
      reward_id:'item',timestamp_group_ordinal:0,roll_result:2 }] }
  assert.deepEqual(await read({...data, path:'local'}, 'nte'), data)
  await assert.rejects(read({...data, format_version:2},'nte'))
  await assert.rejects(read(data))
})
