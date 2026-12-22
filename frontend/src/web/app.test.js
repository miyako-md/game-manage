import test from 'node:test'
import assert from 'node:assert/strict'
import { byText, loadWeb, mount, settle } from './test-utils/mount.js'

const { App, Dialogs } = await loadWeb(`
  import { h } from 'vue'
  import { Dialog, DialogContent, DialogDescription, DialogTitle, DialogTrigger } from '@/components/ui/dialog'
  export { default as App } from '@/App.vue'
  export const Dialogs = () => h(Dialog, null, () => [h(DialogTrigger, null, () => '打开'),
    h(DialogContent, null, () => [h(DialogTitle, null, () => '标题'), h(DialogDescription, null, () => '说明')])])
`)

test('the unfinished page says so and leads back to the current site', t => {
  const page = mount(t, App)
  assert.match(page.querySelector('h1').textContent, /正在开发/)
  assert.equal(byText(page, 'a', '打开现有页面').getAttribute('href'), '/')
})

test('the appearance choice is the one the current site already saves', async t => {
  const page = mount(t, App), button = () => page.querySelector('button')
  assert.match(button().getAttribute('aria-label'), /跟随系统/)
  for (const [mode, label] of [['light', '浅色'], ['dark', '深色']]) {
    button().click(); await settle()
    assert.match(button().getAttribute('aria-label'), new RegExp(label))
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
