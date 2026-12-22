import { onBeforeUnmount, onMounted, ref } from 'vue'
import { subscribeSessionInvalidation } from '../../../http-client.js'

/**
 * Reads a background job's status until it settles: every 2.5 s while it runs, otherwise every 30 s, and
 * no longer than ten minutes without the reader asking again. Leaving the page or the session ends it.
 * `read(signal)` loads the status, `running(status)` tells whether to look again soon.
 */
export function useJobWatch({ read, running, received = () => {}, failure }) {
  const status = ref(null), error = ref(''), message = ref(''), busy = ref(false), paused = ref(false)
  let over = false, generation = 0, turn = 0, count = 0, deadline = 0, timer, controller = new AbortController()
  function clear() { generation++; controller.abort(); controller = new AbortController(); clearTimeout(timer); status.value = null; busy.value = false; error.value = message.value = '' }
  const end = () => { over = true; clear() }, stop = subscribeSessionInvalidation(end)
  async function load() {
    if (over) return
    const mine = generation, id = ++turn, current = () => !over && mine === generation && id === turn
    clearTimeout(timer); count++
    try {
      const value = await read(controller.signal)
      if (!current()) return
      received(value, status.value); status.value = value; error.value = ''
    } catch (problem) { if (current() && problem.name !== 'AbortError') { error.value = failure; paused.value = true } return }
    if (count >= 120 || Date.now() >= deadline) paused.value = true
    else timer = setTimeout(load, running(status.value) ? 2500 : 30000)
  }
  function check() { count = 0; deadline = Date.now() + 600000; paused.value = false; return load() }
  /** One request by the reader; its outcome is dropped once the page or the session is gone. */
  async function act(action, explain) {
    if (over || busy.value) return
    const mine = generation, current = () => !over && mine === generation
    busy.value = true; error.value = message.value = ''
    try { await action(controller.signal, current) } catch (problem) { if (current() && problem.name !== 'AbortError') error.value = explain(problem) } finally { if (mine === generation) busy.value = false }
  }
  onMounted(check); onBeforeUnmount(() => { stop(); end() })
  return { status, error, message, busy, paused, check, act }
}
