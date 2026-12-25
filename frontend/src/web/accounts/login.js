import { computed, onScopeDispose, ref, watch } from 'vue'
import { createAuthSession, loginAuth, sendAuthSms } from '../../auth-api.js'

const ACCOUNT_LOGIN = { create: createAuthSession, sms: sendAuthSms, login: loginAuth }
const CAPTCHA = 'https://static.geetest.com/v4/gt4.js', proven = proof => !!(proof?.lot_number && proof.captcha_output && proof.pass_token && proof.gen_time)

/**
 * The SMS login of one game: phone → login session → (Wuwa: security check) → SMS → code.
 * Another game, channel or phone number ends the attempt, and answers to an ended attempt are dropped.
 * `holder` is the element the security check is drawn into. `onDone` runs after the server saved the grant, with the choice and the answer.
 * `api` makes the three requests; without it the grant goes to the account that is signed in.
 */
export function useGameLogin({ onDone, api = ACCOUNT_LOGIN }) {
  const holder = ref(null)
  const game = ref('wuthering_waves'), channel = ref('official'), mobile = ref(''), code = ref(''), session = ref(null)
  const busy = ref(''), error = ref(''), notice = ref(''), now = ref(Date.now()), retryUntil = ref(0), captchaState = ref('')
  let attempt = 0, widget = 0, captcha = null, loadTimer = null, cancelScript = null, disposed = false
  const needsCaptcha = computed(() => game.value === 'wuthering_waves')
  const validMobile = computed(() => /^1[3-9]\d{9}$/.test(mobile.value)), validCode = computed(() => /^\d{4,8}$/.test(code.value))
  const remaining = computed(() => session.value ? Math.max(0, Math.ceil((session.value.expiresAt - now.value) / 1000)) : 0)
  const expired = computed(() => !!session.value && remaining.value === 0), cooldown = computed(() => Math.max(0, Math.ceil((retryUntil.value - now.value) / 1000)))
  const canStart = computed(() => !busy.value && validMobile.value && !cooldown.value)
  const canSend = computed(() => !busy.value && validMobile.value && !!session.value && !expired.value && !cooldown.value && (!needsCaptcha.value || captchaState.value === 'passed'))
  const canLogin = computed(() => !busy.value && validMobile.value && validCode.value && !!session.value && !expired.value)
  const active = computed(() => !!session.value && !expired.value)
  const current = mine => !disposed && mine === attempt

  function destroyCaptcha() {
    widget++
    clearTimeout(loadTimer); loadTimer = null
    cancelScript?.(); cancelScript = null
    try { captcha?.destroy() } catch { /* A failed external widget must not block the cleanup. */ }
    captcha = null; captchaState.value = ''
  }
  function reset() { attempt++; destroyCaptcha(); session.value = null; code.value = error.value = notice.value = busy.value = '' }
  function choose(next) { if (busy.value) return; reset(); game.value = next; mobile.value = '' }
  function chooseChannel(next) { if (busy.value || channel.value === next) return; reset(); channel.value = next }
  watch(mobile, reset, { flush: 'sync' })
  watch(expired, over => { if (over) { destroyCaptcha(); error.value = '这次登录已过期，请重新开始。' } })

  function loadScript() {
    if (typeof window.initGeetest4 === 'function') return Promise.resolve()
    return new Promise((resolve, reject) => {
      let script = document.querySelector('script[data-game-assistant-geetest]')
      const created = !script
      if (created) { script = document.createElement('script'); script.src = CAPTCHA; script.async = true; script.dataset.gameAssistantGeetest = 'true' }
      const finish = failed => {
        clearTimeout(timeout); script.removeEventListener('load', loaded); script.removeEventListener('error', broken); cancelScript = null
        if (failed) { script.remove(); reject(new Error('安全验证加载失败，请检查网络后重新开始。')) } else resolve()
      }
      const loaded = () => finish(typeof window.initGeetest4 !== 'function'), broken = () => finish(true), timeout = setTimeout(broken, 15000)
      cancelScript = broken
      script.addEventListener('load', loaded, { once: true }); script.addEventListener('error', broken, { once: true })
      if (created) document.head.appendChild(script)
    })
  }
  async function showCaptcha(mine, captcha_id) {
    const own = widget, alive = () => current(mine) && own === widget && !expired.value
    captchaState.value = 'loading'
    await loadScript()
    if (!alive()) return
    loadTimer = setTimeout(() => { if (alive()) { destroyCaptcha(); error.value = '安全验证加载超时，请重新开始。' } }, 20000)
    window.initGeetest4({ captchaId: captcha_id, product: 'float', language: 'zho' }, instance => {
      if (!alive()) { instance.destroy(); return }
      captcha = instance
      const mineStill = () => current(mine) && captcha === instance
      instance.onReady(() => { if (mineStill()) { clearTimeout(loadTimer); loadTimer = null; captchaState.value = 'ready' } })
      instance.onSuccess(() => { if (mineStill() && !expired.value) { const passed = proven(instance.getValidate()); captchaState.value = passed ? 'passed' : 'ready'; error.value = passed ? '' : '安全验证没有完成，请重试。' } })
      instance.onError(() => { if (mineStill()) { captchaState.value = 'ready'; error.value = '安全验证暂时不可用，请重新开始。' } })
      instance.onFail(() => { if (mineStill()) captchaState.value = 'ready' })
      instance.appendTo(holder.value)
    })
  }
  function failed(failure) {
    error.value = failure.message || '登录失败，请稍后重试。'; notice.value = ''
    if (failure.status === 429) retryUntil.value = Date.now() + (failure.retryAfter || 60) * 1000
    if (failure.status === 410 && session.value) { session.value = { ...session.value, expiresAt: 0 }; code.value = ''; destroyCaptcha() }
  }
  /** Runs one step; its result counts only while the attempt it belongs to is still the current one. */
  async function step(name, action) {
    const mine = attempt
    busy.value = name; error.value = notice.value = ''
    try { await action(mine) } catch (failure) { if (current(mine)) failed(failure) } finally { if (current(mine)) busy.value = '' }
  }
  async function start() {
    if (!canStart.value) return
    reset()
    await step('session', async mine => {
      const data = await api.create(game.value, game.value === 'endfield' ? { channel: channel.value } : undefined)
      if (!current(mine)) return
      if (!data.session_id || !(Number(data.expires_in) > 0) || (needsCaptcha.value && !data.captcha_id)) throw new Error('登录服务响应异常，请重新开始。')
      now.value = Date.now()
      session.value = { ...data, expiresAt: now.value + Number(data.expires_in) * 1000 }
      if (needsCaptcha.value) await showCaptcha(mine, data.captcha_id)
    })
  }
  async function send() {
    if (!canSend.value) return
    const body = { session_id: session.value.session_id, mobile: mobile.value }
    if (needsCaptcha.value) {
      const proof = captcha?.getValidate()
      if (!proven(proof)) { captchaState.value = 'ready'; error.value = '请先完成安全验证。'; return }
      body.captcha = { ...proof, captcha_id: session.value.captcha_id }
    }
    const mine = attempt
    await step('sms', async () => {
      const data = await api.sms(game.value, body)
      if (!current(mine)) return
      if (data.ok !== true) throw new Error('短信没有发送成功，请重试。')
      const wait = Number(data.retry_after)
      retryUntil.value = Date.now() + (Number.isFinite(wait) && wait > 0 ? wait : 60) * 1000
      notice.value = '短信已发送，请输入验证码。'
    })
    // A proof is good for one message; another one needs a new check on the same session.
    if (current(mine) && needsCaptcha.value && captcha) { captchaState.value = 'ready'; try { captcha.reset() } catch { destroyCaptcha() } }
  }
  async function login() {
    if (!canLogin.value) return
    await step('login', async mine => {
      const chosen = { game: game.value, channel: channel.value }
      const data = await api.login(chosen.game, { session_id: session.value.session_id, mobile: mobile.value, code: code.value })
      if (!current(mine)) return
      if (data.ok !== true) throw new Error('登录没有成功，请重试。')
      mobile.value = ''
      onDone(chosen, data)
    })
  }
  /** The main button: the login once there is a session, the start before that. */
  const submit = () => active.value ? login() : start()
  const clock = setInterval(() => { now.value = Date.now() }, 1000)
  onScopeDispose(() => { disposed = true; attempt++; clearInterval(clock); destroyCaptcha(); mobile.value = code.value = ''; session.value = null })
  return { holder, game, channel, mobile, code, session, busy, error, notice, captchaState, needsCaptcha, validMobile, remaining, expired, cooldown, active, canStart, canSend, canLogin, choose, chooseChannel, start, send, login, submit, reset }
}
