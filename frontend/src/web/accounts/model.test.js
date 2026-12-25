import test from 'node:test'
import assert from 'node:assert/strict'
import '../test-utils/dom.js'
import { gameCards, originOf } from './model.js'

const now = Date.parse('2026-12-23T12:00:00+08:00')
const grant = (provider, state = 'active', more = {}) => ({ account_id: provider + state, provider, state, roles: [], ...more })
const row = (game_id, more = {}) => ({ game_id, summary: { nickname: '示例', level: 60, fetchedAt: '2026-12-23T11:30:00+08:00' }, entry: { name: '角色名', server: '官服' }, expired: false, error: '', ...more })
const cardOf = (game, accounts, rows = []) => gameCards(accounts, rows, now).find(card => card.game === game)

test('a game without a grant, or with a revoked one only, is not connected; the revoked one stays in the sheet', () => {
  assert.deepEqual([cardOf('nte', []).state, cardOf('nte', []).name], ['none', '还没连接账号'])
  const card = cardOf('nte', [grant('tajiduo', 'revoked')])
  assert.deepEqual([card.state, card.accounts.length], ['none', 1])
})

test('a working grant shows its character, level and the time of the reading; what is missing is left out', () => {
  const card = cardOf('endfield', [grant('hypergryph'), grant('skland')], [row('endfield')])
  assert.deepEqual([card.state, card.name, card.about, card.note], ['ok', '示例', '官服，权限等级 60', '今天 11:30 更新'])
  const bare = cardOf('nte', [grant('tajiduo')], [row('nte', { summary: { nickname: null, level: null, fetchedAt: null }, entry: { name: '角色名', server: '授权 1' } })])
  assert.deepEqual([bare.name, bare.about, bare.note], ['角色名', '', '还没有同步过数据'])
})

test('one broken grant of Endfield is named, although the other works, and its own repair is offered', () => {
  const card = cardOf('endfield', [grant('hypergryph'), grant('skland', 'expired')], [row('endfield')])
  assert.deepEqual([card.state, card.repair, card.note], ['expired', 'skland', '森空岛档案已过期，显示的是今天 11:30 的数据'])
  assert.deepEqual(card.sources.map(source => source.state), ['ok', 'broken'])
  assert.deepEqual(cardOf('endfield', [grant('hypergryph')], [row('endfield')]).sources.map(source => source.state), ['ok', 'missing'])
})

test('a second grant that failed does not condemn the game; a failed reading and an expired one do not say 正常', () => {
  assert.equal(cardOf('wuthering_waves', [grant('kuro'), grant('kuro', 'expired')], [row('wuthering_waves')]).state, 'ok')
  const failed = cardOf('wuthering_waves', [grant('kuro')], [row('wuthering_waves', { error: 'timeout' })])
  assert.deepEqual([failed.state, failed.note], ['failed', '同步失败，显示的是今天 11:30 的数据'])
  const expired = cardOf('wuthering_waves', [grant('kuro')], [row('wuthering_waves', { expired: true })])
  assert.deepEqual([expired.state, expired.repair, expired.sources[0].state], ['expired', 'kuro', 'broken'])
  const refused = cardOf('endfield', [grant('hypergryph'), grant('skland')], [row('endfield', { expired: true, snapshots: { skland_account: { state: 'auth_expired' } } })])
  assert.deepEqual([refused.repair, refused.sources.map(source => source.state)], ['skland', ['ok', 'broken']])
})

test('a grant names its origin only as far as the server tells it', () => {
  const parent = grant('hypergryph', 'active', { account_id: 'parent', channel: 'official', roles: [{ role_id: 'r1', display_name: '示例管理员' }] })
  const derived = { authorization_source: 'passport', parent_account_id: 'parent', parent_role_id: 'r1' }
  const origin = (more, accounts = [parent]) => originOf(grant('skland', 'active', more), accounts)
  assert.deepEqual([origin(derived), origin({ authorization_source: 'manual' }), origin({}), origin(derived, []), origin(derived, [{ ...parent, state: 'revoked' }])],
    ['来自鹰角授权“示例管理员”', '手动连接', '来源未提供', '来自鹰角授权', '来自鹰角授权“示例管理员”（已撤销）'])
  assert.deepEqual(['official', 'bilibili', 'unknown'].map(channel => originOf({ ...parent, channel }, [])), ['官服', 'B 服', '渠道未提供'])
  assert.equal(originOf(grant('kuro'), []), '')
})
