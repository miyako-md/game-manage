function wait(video, event, signal) {
  return new Promise((resolve,reject) => {
    function finish(error) {
      clearTimeout(timer)
      video.removeEventListener(event,ready)
      video.removeEventListener('error',failed)
      signal.removeEventListener('abort',failed)
      if (error) reject(error)
      else resolve()
    }
    const ready = () => finish()
    const failed = () => finish(Error('无法解码录屏，请用浏览器支持的 MP4 或 WebM'))
    const timer = setTimeout(failed,12000)
    signal.addEventListener('abort',failed,{once:true})
    video.addEventListener('error',failed,{once:true})
    video.addEventListener(event,ready,{once:true})
  })
}

// Compare the record area in small blocks. A changing HUD outside the table
// should not create a frame, while a single changed timestamp can be relevant.
export function changed(a,b) {
  if (!a || !b) return true
  let count = 0
  for (let i=0; i<a.length; i+=4) {
    if (Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2])>105 && ++count>=12) return true
  }
  return false
}

export async function* historyFrames(file, signal, progress) {
  const video = document.createElement('video')
  video.muted = true
  video.playsInline = true
  const url = URL.createObjectURL(file)
  try {
    const ready = wait(video,'loadeddata',signal)
    video.src = url
    await ready
    const {duration,videoWidth:w,videoHeight:h} = video
    if (!Number.isFinite(duration) || duration<=0 || duration>90 || !w || !h || w*h>9000000)
      throw Error('录屏请控制在 90 秒、900 万像素以内')
    const mini=document.createElement('canvas'), full=document.createElement('canvas')
    mini.width=384; mini.height=180
    const ctx=mini.getContext('2d',{willReadFrequently:true})
    const scale=Math.min(1,1920/w,1440/h)
    full.width=Math.round(w*scale); full.height=Math.round(h*scale)
    let last, previous, found=0
    for (let t=.15;t<duration;t+=.5) {
      signal.throwIfAborted()
      const done=wait(video,'seeked',signal)
      video.currentTime=t
      await done
      signal.throwIfAborted()
      progress('提取稳定画面 · '+Math.ceil(t)+' / '+Math.ceil(duration)+' 秒')
      ctx.drawImage(video,w*.16,h*.25,w*.68,h*.59,0,0,mini.width,mini.height)
      const next=ctx.getImageData(0,0,mini.width,mini.height).data
      const stable=!changed(previous,next)
      previous=next
      if (!stable || !changed(last,next)) continue
      last=next
      full.getContext('2d').drawImage(video,0,0,full.width,full.height)
      const blob=await new Promise(resolve=>full.toBlob(resolve,'image/png'))
      if (!blob || blob.size>8388608) throw Error('画面过大，请降低录屏分辨率')
      found++
      yield new File([blob],'录屏 '+t.toFixed(1)+' 秒.png',{type:'image/png'})
    }
    if (!found) throw Error('未找到稳定画面，请每页静停至少 2 秒，或直接选择截图')
  } finally {
    video.removeAttribute('src')
    video.load()
    URL.revokeObjectURL(url)
  }
}
