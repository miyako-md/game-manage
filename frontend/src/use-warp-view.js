import { computed, ref, watch } from 'vue'

export const warpSites = Object.freeze({
  cn: { label: '国服', host: 'act.mihoyo.com', title: '米哈游', help: 'https://www.miyoushe.com/sr/article/77765524' },
  os: { label: '国际服', host: 'act.hoyolab.com', title: 'HoYoLAB', help: 'https://www.hoyolab.com/article/46452547' },
})

// The publisher owns the login and the page inside the frame. Only manage its
// public address, load state and outer size. A reload never needs a credential.
export function useWarpView() {
  const screen = ref(null), scale = ref(1), region = ref('cn')
  const opened = ref(false), generation = ref(0), loading = ref(false)
  const site = computed(() => warpSites[region.value])
  const address = computed(() => 'https://' + site.value.host + '/sr/event/gt-aio/gacha-records/index.html?lang=zh-cn')
  // Wide desktop user agents receive a 500px canvas even in a narrow iframe.
  watch(screen, (el, _, cleanup) => {
    if (!el || !globalThis.ResizeObserver) return
    const fit = () => { scale.value = Math.max(.4, Math.min(1, el.clientWidth / 500)) }
    const observer = new ResizeObserver(fit)
    observer.observe(el)
    fit()
    cleanup(() => observer.disconnect())
  }, { flush: 'post' })
  function show(id = region.value) {
    if (!Object.hasOwn(warpSites, id)) return
    region.value = id
    loading.value = true
    generation.value++
    opened.value = true
  }
  function select(id) {
    if (!Object.hasOwn(warpSites, id)) return
    if (opened.value) show(id)
    else region.value = id
  }
  return { site, address, region, generation, loading, opened, screen, scale, show, select }
}
