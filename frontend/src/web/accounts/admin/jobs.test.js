import test from 'node:test'
import assert from 'node:assert/strict'
import { button, click, invalidateSession, openPanel, submit, text, turn, type } from '../../test-utils/panels.js'

const status = (job = {}) => ({
  job: { state: 'idle', last_run: { started_at: '2026-10-21T21:30:00+00:00', outcome: 'stopped', stop_code: 'http:429' }, next_run_at: '2026-10-22T21:30:00+00:00', retry_after: 0, ...job },
  wuthering_waves: { roles_total: 47, roles_checked: null, checked_at_oldest: null, extraction_failed: [{ character_id: '1102', name: '散华' }], failed: [{ character_id: '1408', name: '漂泊者', error_code: 'http:403' }],
    pending: [{ character_id: '1311', name: '心', post_id: '1555', title: '心培养攻略', author: '示例作者', published_at: '2026-09-30T15:00:00Z' }] },
  tower: { checked_at: null, current_period_covered: null, error_code: null },
  nte: { posts: [{ post_id: 1, title: '示例原帖', fetched_at: null, summary_changed: true, stale: true, error: false }] },
})
const guides = async (t, answer) => { const panel = await openPanel(t, 'GuideUpdates', answer); await click('攻略更新，详情', panel.page); return panel }

test('what the check could not find out is called unknown, never zero', async t => {
  const { page, calls } = await guides(t, () => status())
  assert.deepEqual(calls.map(call => [call.method, call.path]), [['GET', '/api/admin/guides']])
  const words = text(page)
  assert.match(words, /已停止，停止原因 http:429/)
  assert.match(words, /已检查 未知 \/ 47 名最早一次检查 未知/)
  assert.match(words, /新帖还没有提炼（1）/); assert.match(words, /提炼失败（1）散华/); assert.match(words, /漂泊者（http:403）/)
  assert.match(words, /收录情况未知/); assert.match(words, /读取于 未知，原帖有更新，摘要待核对，待更新/)
  assert.doesNotMatch(words, /已检查 0/)
})

test('a check is sent once, watched while it runs and then waits for its cooldown', async t => {
  t.mock.timers.enable({ apis: ['setTimeout', 'Date'], now: Date.now() })
  let row = status()
  const { page, asked } = await guides(t, method => method === 'GET' ? row : (row = status({ state: 'queued', retry_after: 600 }), { state: 'queued', retry_after: 600 }))
  await click('立即检查', page)
  assert.deepEqual(asked('POST', '/check').map(call => call.token), ['token'])
  assert.match(text(page), /已排入后台检查/); assert.equal(button('正在检查', page).disabled, true)
  const before = asked('GET', '/guides').length
  row = status({ last_run: { started_at: '2026-10-22T02:00:00+00:00', outcome: 'ok' }, retry_after: 300 })
  t.mock.timers.tick(2500); await turn()
  assert.equal(asked('GET', '/guides').length, before + 1)
  assert.match(text(page), /检查已完成.*之后可以再次检查/)
  button('立即检查', page).disabled = false; await click('立即检查', page)
  assert.equal(asked('POST', '/check').length, 1, 'not even a click during the cooldown sends another')
})

test('a cooldown the server names blocks the button; a scheduler that is away does not', async t => {
  let refusal = { status: 429, body: { detail: 'guide_check_cooldown', retry_after: 120 } }
  const answer = method => method === 'GET' ? status() : refusal
  const { page } = await guides(t, answer)
  await click('立即检查', page)
  assert.match(text(page), /立即检查冷却中，请稍后再试/); assert.equal(button('立即检查', page).disabled, true)
  page.remove()
  refusal = { status: 503, body: { detail: 'scheduler_unavailable' } }
  const { page: other, asked } = await openPanel(t, 'GuideUpdates', answer)
  await click('立即检查', other)
  assert.match(text(other), /后台调度暂不可用/); assert.equal(button('立即检查', other).disabled, false)
  await click('立即检查', other)
  assert.equal(asked('POST', '/check').length, 2)
})

test('new posts stand under what they wait for, and only an article can be extracted here', async t => {
  const row = status(), item = (id, name, state, more) => ({ character_id: id, name, attribute: '', post_id: '15' + id, title: `${name}培养攻略`, author: '示例作者', published_at: '2026-10-01T00:00:00Z', url: `https://www.kurobbs.com/forum/post/15${id}`, kind: 'article', state, ...more })
  row.wuthering_waves.pending = [item('1311', '心', 'not_extracted'), item('1209', '莫宁', 'extracted_empty'), item('1211', '秧秧', 'awaiting_review'), item('1102', '散华', 'not_extracted', { kind: 'video' })]
  row.nte = { posts: [], author_checked_at: '2026-10-27T21:31:00Z', new_posts: [{ id: 515374, title: '示例新帖', role: '明音凛', known_role: false, published_at: '2026-10-07T00:00:00Z', url: 'https://www.tajiduo.com/bbs/index.html#/post?postId=515374&id=2' }] }
  const { page, asked } = await guides(t, method => method === 'GET' ? row : { candidates: [] })
  assert.match(text(page), /新帖还没有提炼（2）.*心.*没有识别到内容（1）.*莫宁.*等待人工核对（1）.*秧秧/)
  assert.match(text(page), /1 篇新帖待收录.*明音凛 示例新帖.*攻略页先显示原图/)
  const links = [...page.querySelectorAll('a')].map(link => link.getAttribute('href'))
  assert.ok(links.includes('https://www.kurobbs.com/forum/post/151209') && links.some(href => href.includes('postId=515374')))
  assert.equal([...page.querySelectorAll('button')].filter(element => text(element) === '立即提炼').length, 1)
  await click('立即提炼', page)
  assert.deepEqual(asked('POST', '/extract').map(call => [call.path, call.body]), [['/api/admin/wuwa/guides/updates/extract', { character_id: '1311', name: '心', attribute: '', post_id: '151311' }]])
  assert.match(text(page), /已提炼心的新帖/)
})

test('the end of the site session drops a late status of the guides and stops the watch', async t => {
  t.mock.timers.enable({ apis: ['setTimeout'] })
  let answer
  const { page, calls } = await openPanel(t, 'GuideUpdates', () => new Promise(resolve => { answer = resolve }))
  invalidateSession(); answer(status()); await turn()
  assert.doesNotMatch(text(page), /鸣潮角色攻略/)
  t.mock.timers.tick(100000); await turn()
  assert.equal(calls.length, 1)
})

test('group settings are saved for the group they were read for, with the values this form does not show', async t => {
  const settings = { allowed_games: ['nte'], public_topics: ['events'], image_preference: false, requests_per_minute: 20, timezone: 'Asia/Shanghai', quiet_start: '23:00', quiet_end: '07:00' }
  const { page, asked } = await openPanel(t, 'QqGroups', () => ({ settings, external_delivery: 'unsupported' }))
  await click('QQ 群设置，设置', page)
  await type('qq-group', 'group-a'); await submit('qq-group')
  assert.match(text(page), /可以查询的游戏.*用图片回复查询结果.*每分钟最多查询几次/)
  assert.doesNotMatch(text(page), /公共订阅|静默/)
  await type('qq-limit', '25'); await submit('qq-limit')
  const [saved] = asked('PUT', '/api/admin/qq/groups/group-a/settings')
  assert.deepEqual([saved.body, saved.token], [{ ...settings, requests_per_minute: 25 }, 'token'])
  assert.match(text(page), /群设置已保存/)
  await type('qq-group', 'group-b'); await submit('qq-limit')
  assert.match(text(page), /群标识改过了/)
  assert.equal(asked('PUT', '/settings').length, 1)
})
