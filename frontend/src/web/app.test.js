import test from 'node:test'
import assert from 'node:assert/strict'
import { byText, loadWeb, mount, settle } from './test-utils/mount.js'
import { button, openApp, text, until } from './test-utils/app.js'
import { createFakeCloud } from './test-utils/fake-cloud.js'

const { Dialogs } = await loadWeb(`
  import { h } from 'vue'
  import { Dialog, DialogContent, DialogDescription, DialogTitle, DialogTrigger } from '@/components/ui/dialog'
  export const Dialogs = () => h(Dialog, null, () => [h(DialogTrigger, null, () => '打开'),
    h(DialogContent, null, () => [h(DialogTitle, null, () => '标题'), h(DialogDescription, null, () => '说明')])])
`)

test('the appearance choice is the one the current site already saves', async t => {
  await openApp(t)
  const toggle = await until(() => document.querySelector('[aria-label^=外观]')), label = () => toggle.getAttribute('aria-label')
  assert.match(label(), /跟随系统/)
  for (const [mode, name] of [['light', '浅色'], ['dark', '深色']]) {
    toggle.click(); await settle()
    assert.match(label(), new RegExp(name))
    assert.equal(document.documentElement.dataset.theme, mode)
    assert.equal(localStorage.getItem('gm-theme'), mode)
  }
})

test('dialogs open with a name, close with Escape and speak Chinese', async t => {
  const page = mount(t, Dialogs)
  byText(page, 'button', '打开').click(); await settle()
  const dialog = document.querySelector('[role=dialog]')
  assert.equal(document.getElementById(dialog.getAttribute('aria-labelledby')).textContent, '标题')
  assert.ok(byText(dialog, 'button', '关闭'))
  document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); await settle()
  assert.equal(document.querySelector('[role=dialog]'), null)
})

test('search finds a tab by game and name, and Enter opens it', async t => {
  await openApp(t)
  await until(() => /时刻表/.test(text()))
  document.dispatchEvent(new KeyboardEvent('keydown', { key: 'k', ctrlKey: true, bubbles: true })); await settle()
  const field = await until(() => document.querySelector('[role=dialog] input'))
  field.value = '终末地帝江号'; field.dispatchEvent(new Event('input', { bubbles: true })); await settle()
  const [option, ...rest] = document.querySelectorAll('[role=option]')
  assert.deepEqual([text(option), rest.length], ['帝江号终末地', 0])
  option.click()
  await until(() => location.hash === '#/game/endfield?tab=ship')
})

test('without Skland the side bar and the first page show no 理智, not the pulls counted instead', async t => {
  const cloud = createFakeCloud()
  cloud.accounts = cloud.accounts.filter(row => row.provider !== 'skland')
  cloud.snapshots['end-1'].gacha.pools = [{ key: 'E_CharacterGachaPoolType_Special', kind: 'character', total: 34, since_last_six: { count: 34, status: 'exact' } }]
  await openApp(t, { cloud })
  await until(() => /理智来自森空岛档案/.test(text()))
  assert.doesNotMatch(text(document.querySelector('[data-slot=side-bar]')), /34/)
  assert.match(text(document.querySelector('[data-slot=side-bar]')), /终末地，此授权不提供体力/)
  assert.doesNotMatch(text(document.querySelector('[aria-label=选择首屏显示的游戏]')), /34/)
  assert.ok(button('连接森空岛'))
})
