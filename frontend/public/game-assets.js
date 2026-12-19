// Only bundled, public artwork. Never intercept API, HTML, auth, remote or signed URLs.
const cacheName = 'gm-public-art-v1'
self.addEventListener('fetch', event => {
  const req = event.request
  const url = new URL(req.url)
  if (req.method !== 'GET' || req.destination !== 'image' || url.origin !== self.location.origin ||
      url.search || !/^\/(?:game-manage(?:-192|-512)?|game-icons\/[\w-]+)\.(?:svg|png|webp)$/.test(url.pathname)) return
  event.respondWith((async () => {
    const cached = await caches.match(req,{cacheName}).catch(()=>null)
    try {
      const response = await fetch(req)
      if (response.ok && !response.redirected && /^image\//.test(response.headers.get('content-type') || '') &&
          !/no-store|private/i.test(response.headers.get('cache-control') || '')) {
        const copy = response.clone()
        await caches.open(cacheName).then(cache=>cache.put(req,copy)).catch(()=>{})
      }
      return response
    } catch (error) {
      if (cached) return cached
      throw error
    }
  })())
})
