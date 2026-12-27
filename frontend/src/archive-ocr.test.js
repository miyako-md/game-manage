import test from 'node:test'
import assert from 'node:assert/strict'
import { createRequire } from 'node:module'
import { archiveCells, recognizeArchive } from './archive-ocr.js'

const cell = (text, x, y, score = .95) => ({text, x, y, score})

test('方舟寻访按列找干员，不把池名或 NEW 当干员，也不靠名字猜星级', () => {
  const cells = [
    cell('寻访卡池',.2,.12), cell('获得干员',.48,.12), cell('获得时间',.81,.12),
    cell('NEW',.07,.33), cell('雪落心湖',.31,.33), cell('维什',.455,.33), cell('戴尔',.504,.33),
    cell('2026/01/01',.76,.328), cell('08:02:09',.89,.332),
    cell('中坚寻访',.2,.43), cell('W',.48,.43), cell('2026/1/1 08:01:09',.8,.43),
    cell('上一页',.23,.9),cell('2',.5,.9),cell('下一页',.8,.9),
  ]
  assert.equal(archiveCells(cells, 'arknights'),
    '2026-01-01 08:01:09 ? W\n2026-01-01 08:02:09 ? 维什戴尔')
})

test('星铁角色和光锥保留物品名，兼容同一行的类型、名称、星级、池别和时间', () => {
  const cells = [
    cell('光锥',.1,.32), cell('唯有沉默（4星）',.34,.32), cell('角色活动跃迁',.57,.32),
    cell('2026-02-28',.74,.32), cell('23：59：59',.86,.32),
    cell('角色三月七(4星)群星跃迁2026年2月28日23:58:55',.51,.45),
    cell('光锥',.18,.59), cell('记一位星神的陨落',.42,.59),
    cell('★★★★★',.59,.59), cell('2026.02.2823:55:05',.79,.59),
  ]
  assert.equal(archiveCells(cells, 'star_rail'), [
    '2026-02-28 23:55:05 5 记一位星神的陨落',
    '2026-02-28 23:58:55 4 三月七',
    '2026-02-28 23:59:59 4 唯有沉默',
  ].join('\n'))
})

test('时间相同的多抽按页面从下向上展开，重复行不合并，相邻行不会互相挪用星级', () => {
  const cells = []
  for (const [y, name] of [[.3,'芬'], [.32,'能天使 6★'], [.34,'芬']]) {
    cells.push(cell('某卡池',.2,y), cell(name,.5,y), cell('2026/12/12 12:13:14',.79,y))
  }
  assert.equal(archiveCells(cells,'arknights'), [
    '2026-12-12 12:13:14 ? 芬', '2026-12-12 12:13:14 6 能天使', '2026-12-12 12:13:14 ? 芬',
  ].join('\n'))
  assert.equal(archiveCells([cell('佩拉',.3,.3),cell('6★',.5,.3),cell('2026/12/12 12:13:14',.8,.3)],
    'star_rail'), '2026-12-12 12:13:14 ? 佩拉')
})

test('日期错误、截图缺列或无法识别逐抽记录时要提醒重新裁图', () => {
  const row = time => [cell('角色',.15,.2), cell('银狼',.3,.2), cell(time,.7,.2)]
  for (const bad of ['2026-02-29 19:30:22','2026-02-15','2026-12-11 29:20:55']) {
    assert.throws(() => archiveCells(row(bad), 'star_rail'), /时间/)
  }
  assert.throws(() => archiveCells([], 'arknights'), /截图/)
  assert.throws(() => archiveCells([cell('寻访卡池',.2,.1),cell('获得干员',.47,.1),
    cell('孤舟',.2,.4),cell('2026-12-15 00:05:12',.75,.4)],'arknights'), /名称|干员/)
})

test('启动识别前拦截无效图片、超限文件、无效游戏和已取消的任务', async () => {
  const image = new File(['test'], 'page.png', {type:'image/png'})
  await assert.rejects(recognizeArchive('other', image), /游戏/)
  for (const bad of [null, 'https://example.com/a.jpg', new Blob([], {type:'image/png'}),
    new File(['video'], 'clip.mp4', {type:'video/mp4'}), new Blob([new Uint8Array(8*1024*1024+1)], {type:'image/jpeg'})])
    await assert.rejects(recognizeArchive('star_rail', bad), /PNG|8 MiB/)
  await assert.rejects(recognizeArchive('arknights', image, AbortSignal.abort()), {name:'AbortError'})
  await assert.rejects(recognizeArchive('arknights', image), /浏览器/)
})

test('批次先检查每一张、总大小和数量，拒绝超限时不启动识别', async () => {
  const image = new Blob([new Uint8Array(8*1024*1024)],{type:'image/webp'})
  const tiny = new Blob(['one'],{type:'image/png'})
  const run = files => recognizeArchive('arknights',files)
  for (const files of [[],Array(31).fill(tiny)]) await assert.rejects(run(files),/30/)
  await assert.rejects(run([tiny,null]),/第 2 张.*PNG/)
  await assert.rejects(run([tiny,new Blob([image,'+'],{type:'image/png'})]),/第 2 张.*8 MiB/)
  await assert.rejects(run([...Array(8).fill(image),tiny]),/64 MiB/)
  await assert.rejects(run(Array(8).fill(image)),/浏览器/)
  await assert.rejects(run(Array(30).fill(tiny)),/浏览器/)
})

test('多页识别复用同一组件，整批成功后才返回可校对文本', async t => {
  // Feed synthetic OCR blocks into the actual browserReader without a browser,
  // language downloads or real account images. Install before its lazy import.
  const tesseract = createRequire(import.meta.url)('tesseract.js')
  const files = Array.from({length:3},(_,i)=>new File([String(i)],i+'.png',{type:'image/png'}))
  const progress = [], seen = []
  let started = 0, closed = 0, scan
  const globals = {
    Worker: class {},
    location:{origin:'http://localhost'},
    createImageBitmap:async file=>({file,width:800,height:500,close(){}}),
    document:{createElement:()=>({getContext(){return {drawImage:img=>{this.file=img.file}}}})},
  }
  for (const [key,value] of Object.entries(globals)) {
    const previous = Object.getOwnPropertyDescriptor(globalThis,key)
    Object.defineProperty(globalThis,key,{value,configurable:true})
    t.after(()=>{if(previous) Object.defineProperty(globalThis,key,previous);else delete globalThis[key]})
  }
  t.mock.method(tesseract,'createWorker',async()=>{
    started++
    let active = 0
    return {
      terminate(){closed++},
      async recognize(canvas) {
        const index=files.indexOf(canvas.file)
        seen.push(index)
        assert.equal(++active,1)
        try {
          const rows=await scan(index)
          const lines=rows.flatMap(([name,time],i)=>[name,'2026-02-13 08:00:'+time].map((text,j)=>{
            const x=canvas.width*(j ? .8 : .3), y=canvas.height*(.2+i*.1)
            return {text,bbox:{x0:x,x1:x,y0:y,y1:y},confidence:95}
          }))
          return {data:{blocks:[{paragraphs:[{lines}]}]}}
        } finally {active--}
      },
    }
  })
  const run = (input,signal) => recognizeArchive('star_rail',input,signal,(i,n)=>progress.push([i,n]))
  scan = i=>[
    [['银狼(5星)','06'],['三月七(4星)','03'],['芬','03']],
    [['丹恒','03'],['丹恒','03'],['佩拉','02']],
    [['希儿','04'],['青雀','01']],
  ][i]
  assert.equal(await run(files),[
    '01 ? 青雀','02 ? 佩拉','03 ? 丹恒','03 ? 丹恒','03 ? 芬','03 4 三月七','04 ? 希儿','06 5 银狼',
  ].map(s=>'2026-02-13 08:00:'+s).join('\n'))
  assert.deepEqual(progress,[[1,3],[2,3],[3,3]])
  assert.deepEqual(seen,[0,1,2])
  assert.equal(started,1)
  assert.equal(closed,1)
  assert.equal(await run(files[2]),'2026-02-13 08:00:01 ? 青雀\n2026-02-13 08:00:04 ? 希儿')
  assert.deepEqual(progress.at(-1),[1,1])

  scan = i=>[[i===1?'三月七':'丹恒','03']]
  await assert.rejects(run(files),e=>/第 1 张/.test(e.message) && /第 3 张/.test(e.message) && /重复|复核/.test(e.message))
  scan = i=>i===1?[]:[['丹恒','03']]
  await assert.rejects(run(files),/第 2 张.*未识别/)
  assert.deepEqual(seen.slice(-2),[0,1])
  const ctrl=new AbortController()
  scan = i=>{
    if (!i) return [['丹恒','03']]
    queueMicrotask(()=>ctrl.abort())
    return new Promise(()=>{})
  }
  await assert.rejects(run(files,ctrl.signal),{name:'AbortError'})
  assert.deepEqual(seen.slice(-2),[0,1])
  const early = new AbortController()
  await assert.rejects(recognizeArchive('arknights',files,early.signal,()=>early.abort()),{name:'AbortError'})
  await new Promise(resolve=>setImmediate(resolve))
  assert.equal(started,5)
  assert.equal(closed,started)

  scan = ()=>[['芬','03']]
  await assert.rejects(recognizeArchive('arknights',files),/第 2 张.*第 1 张/)
  assert.equal(closed,started)
})
