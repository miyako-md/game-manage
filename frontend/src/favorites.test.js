import test from 'node:test'
import assert from 'node:assert/strict'
import { favoritesOf } from './favorites.js'
import { configureHttpClient } from './http-client.js'
import { favoritesKey } from './nte-roles.js'

const scope = { user_id: 'user-1', account_id: 'acc', role_id: 'r/1' }

test('every game, user and character has an entry of its own, and the NTE one keeps its name', t => {
  configureHttpClient({ mode: 'cloud' }); t.after(() => configureHttpClient({ mode: 'local' }))
  assert.equal(favoritesKey(scope), 'game-manage:cloud:nte:user-1:acc:r%2F1:favorites:v1')
  const values = new Map(), storage = { getItem: key => values.get(key) ?? null, setItem: (key, value) => values.set(key, value) }
  const wuwa = favoritesOf('wuthering_waves'), endfield = favoritesOf('endfield')
  wuwa.save(scope, ['1304', '1304'], storage)
  assert.deepEqual(wuwa.load(scope, storage), { ids: ['1304'], error: null })
  for (const [game, other] of [[endfield, scope], [favoritesOf('nte'), scope], [wuwa, { ...scope, user_id: 'user-2' }], [wuwa, { ...scope, account_id: 'b' }], [wuwa, { ...scope, role_id: 'r2' }]]) assert.deepEqual(game.load(other, storage).ids, [])
  for (const missing of [null, undefined, 'uid', { ...scope, role_id: '' }, { ...scope, user_id: null }]) assert.equal(wuwa.key(missing), null)
  assert.equal(values.size, 1)
})

test('damaged entries and a refused storage are said, not thrown', () => {
  const game = favoritesOf('endfield'), read = raw => game.load('uid', { getItem: () => raw })
  for (const raw of ['{bad', '{}', '[1]', 'null']) assert.match(read(raw).error, /收藏读取失败/)
  assert.match(game.save('uid', ['a'], { setItem() { throw new Error('full') } }).error, /收藏保存失败/)
})
