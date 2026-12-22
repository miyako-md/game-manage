import { onScopeDispose, ref, shallowRef, watch } from 'vue'
import { getGuideCatalog, getGuideSource } from '../../../nte-guides-api.js'

/** The public list of guides, read once when something first asks for it. */
export function useGuideCatalog() {
  const data = shallowRef(null), loading = ref(false), error = ref(''), controller = new AbortController()
  onScopeDispose(() => controller.abort())
  async function load() {
    if (data.value || loading.value) return
    loading.value = true; error.value = ''
    try { const answer = await getGuideCatalog(controller.signal); if (!controller.signal.aborted) data.value = answer }
    catch (failure) { if (!controller.signal.aborted && failure.name !== 'AbortError') error.value = failure.message }
    finally { if (!controller.signal.aborted) loading.value = false }
  }
  return { data, loading, error, load }
}

/** The original post behind one guide. An answer for another post, or after leaving, is dropped. */
export function useGuideSource(id) {
  const data = shallowRef(null), loading = ref(false), error = ref('')
  let ticket = 0, controller
  onScopeDispose(() => { ticket++; controller?.abort() })
  async function read(refresh = false) {
    const mine = ++ticket, post = id()
    controller?.abort(); controller = new AbortController()
    error.value = ''; loading.value = !!post
    if (!post) { data.value = null; return }
    try { const answer = await getGuideSource(post, refresh, controller.signal); if (mine === ticket) data.value = answer }
    catch (failure) { if (mine === ticket && failure.name !== 'AbortError') error.value = failure.message }
    finally { if (mine === ticket) loading.value = false }
  }
  watch(id, () => { data.value = null; read() }, { immediate: true })
  return { data, loading, error, read }
}
