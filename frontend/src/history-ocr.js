export const wuwaPools = ['角色精准调谐','武器精准调谐','角色调谐（常驻池）','武器调谐（常驻池）','新手调谐','新手自选唤取','新手自选唤取（感恩定向唤取）','角色新旅唤取','武器新旅唤取']
const ntePools = [['限定棋盘','Lottery_LimitedCharacter'],['限定角色棋盘','Lottery_LimitedCharacter'],['标准棋盘','Lottery_Permanent'],['常驻棋盘','Lottery_Permanent'],['弧盘研募','Arc_MiracleBox']]
const labels = [['集点赠礼','points_gift'],['沉眠地','sleeping_land'],['额外奖励','chase_reward']]
const compact = text => text.normalize('NFKC').replace(/\s/g,'')
export function parseCells(cells, game) {
  const wuwa=game==='wuwa'
  const header=cells.filter(c=>c.y<.48).map(c=>c.text).join('')
  const pool=wuwa ? String(wuwaPools.findLastIndex(p=>header.includes(compact(p.split('（')[0])))+1).replace(/^0$/,'')
    : ntePools.find(([name])=>header.includes(name))?.[1] || ''
  let page=null, total=null
  for (const c of cells.filter(c=>c.y>.65)) {
    const m=c.text.match(/^第?(\d{1,4})页?(?:\/|共)(\d{1,4})页?$/)
    if (m) { page=+m[1];total=+m[2];break }
    if (Math.abs(c.x-.5)<.1 && /^第?\d{1,4}页?$/.test(c.text)) page=+c.text.match(/\d+/)[0]
  }
  const rows=[]
  const anchors=cells.filter(c=>c.x>.42 && /20\d\d[-./年]/.test(c.text)).sort((a,b)=>a.y-b.y)
  for (const anchor of anchors) {
    const near=cells.filter(c=>Math.abs(c.y-anchor.y)<.023).sort((a,b)=>a.x-b.x)
    const text=near.map(c=>c.text).join('')
    const m=text.match(/(20\d\d)[-./年](\d{1,2})[-./月](\d{1,2})日?(\d\d):(\d\d):(\d\d)/)
    const timestamp=m ? m[1]+'-'+m[2].padStart(2,'0')+'-'+m[3].padStart(2,'0')+' '+m[4]+':'+m[5]+':'+m[6] : ''
    const arc=pool==='Arc_MiracleBox'
    const type=text.match(/共鸣者|角色|武器/)?.[0] || ''
    const rank=wuwa ? text.match(/([345])(?:星|★)/)?.[1] : text.match(/[（(【\[]([SAB])[）)】\]]/)?.[1]
    const bonus=labels.find(([s])=>text.includes(s))
    const roll=near.find(c=>c.x<.35 && /^[1-6]点?$/.test(c.text))
    const quantity=near.find(c=>c.x>.46 && c.x<.66 && /^[xX×]?\d{1,5}$/.test(c.text))
    const names=near.filter(c=>c.x>.09 && c.x<.71).map(c=>c.text.split(/20\d\d[-./年]/)[0]
      .replace(/^(共鸣者|角色|武器)$|[345](星|★)|集点赠礼|沉眠地|额外奖励|[（(【\[]([SAB])[）)】\]]/g,''))
      .filter(s=>/[\u3400-\u9fffA-Za-z]/.test(s) && !/^[xX]?\d+点?$/.test(s))
    const name=names.sort((a,b)=>b.length-a.length)[0] || ''
    rows.push({name,timestamp,rank:rank||'',type,kind:wuwa?'wuwa':arc?'single_pull':bonus?.[1] || (roll?'dice':''),
      roll:roll ? +roll.text[0] : null, quantity:wuwa ? 1 : quantity ? +quantity.text.match(/\d+/)[0] : null,
      confidence:Math.min(...near.map(c=>c.score))})
  }
  return { pool, page, total, rows }
}

export async function browserReader(game, signal, convert = parseCells) {
  const {createWorker} = await import('tesseract.js')
  const root = location.origin+'/ocr/v6/'
  signal.throwIfAborted()
  const pending = createWorker('chi_sim',1,{
    workerPath:root+'worker.min.js', langPath:root, corePath:root+'core.wasm.js',
    workerBlobURL:false, cacheMethod:'none', errorHandler:()=>{},
  })
  let timer
  function deadline() {
    return new Promise((_, reject) => {
      timer=setTimeout(()=>reject(Error('截图识别超时，请刷新页面后重试')),45000)
    })
  }
  let worker
  try { worker = await Promise.race([pending,deadline()]) }
  catch (error) { pending.then(w=>w.terminate(),()=>{}); throw error }
  finally { clearTimeout(timer) }
  const close = () => { clearTimeout(timer); worker.terminate() }
  if (signal.aborted) { close(); signal.throwIfAborted() }
  signal.addEventListener('abort',close,{once:true})
  return {
    close(){signal.removeEventListener('abort',close);close()},
    async read(file) {
      const image=await createImageBitmap(file)
      const canvas=document.createElement('canvas')
      try {
        const {width:w,height:h}=image
        if (w*h>12000000 || Math.max(w,h)>6000) throw Error('请将截图缩小至 1200 万像素以内')
        const ratio=Math.min(1920/w,1440/h,1.5)
        canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio)
        canvas.getContext('2d').drawImage(image,0,0,canvas.width,canvas.height)
      } finally { image.close() }
      signal.throwIfAborted()
      const {data}=await Promise.race([worker.recognize(canvas,{tessedit_pageseg_mode:'11'},{blocks:true,text:true}), deadline()])
      clearTimeout(timer)
      const lines=(data.blocks||[]).flatMap(b=>b.paragraphs.flatMap(p=>p.lines))
      const cells=lines.map(({text,bbox:b,confidence})=>({text:compact(text),
        x:(b.x0+b.x1)/2/canvas.width,y:(b.y0+b.y1)/2/canvas.height,score:confidence/100}))
      return convert(cells,game)
    },
  }
}
