import { onBeforeUnmount, ref, shallowRef } from 'vue'
import { friendlyDataError } from '../../../cloud-display.js'

const UNREACHABLE = '暂时无法连接服务，请稍后重试。'
/** An error in words for the reader; the server's own codes are never shown. */
export const readable = message => !message ? '' : message === UNREACHABLE ? message : friendlyDataError(message)

/**
 * One read at a time. A newer call, reset() or leaving the tab drops the older answer.
 * Data of an earlier success stays when a later read fails; `error` then says why it is old.
 */
export function useRequest(run, { words = readable } = {}) {
  const data = shallowRef(null), busy = ref(false), error = ref('')
  let ticket = 0, controller
  function stop() { ticket++; controller?.abort(); busy.value = false }
  async function load(...args) {
    stop()
    const mine = ticket
    controller = new AbortController(); busy.value = true; error.value = ''
    try {
      const answer = await run(controller.signal, ...args)
      if (mine !== ticket) return null
      data.value = answer
      return answer
    } catch (failure) {
      if (mine === ticket && failure.name !== 'AbortError') error.value = words(failure.message)
      return null
    } finally { if (mine === ticket) busy.value = false }
  }
  function reset() { stop(); data.value = null; error.value = '' }
  onBeforeUnmount(stop)
  return { data, busy, error, load, reset }
}

export function saveJson(name, data, space) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, space)], { type: 'application/json' }))
  const link = document.createElement('a')
  link.href = url; link.download = name; link.click()
  URL.revokeObjectURL(url)
}
