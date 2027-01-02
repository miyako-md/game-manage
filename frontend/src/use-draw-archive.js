import { computed, reactive, ref, shallowRef, watch, onScopeDispose } from 'vue'
import { clearCsrf, isCloudMode, requestJson, safeDetail, subscribeSessionInvalidation } from './http-client.js'
import { linkedFile, readJsonFile, saveJson } from './gacha-file.js'
import { useArchivePassport } from './use-archive-passport.js'
import { appendScreenshot, archiveBackup, archiveStats, archives, archiveTabs, archiveUids, budget, exampleProfile, newPlan, parseArchive, previewManual, ruleNote } from './draw-archive.js'
import { exportUigf, parseStarRail } from './archive-star-rail.js'
import { isArchiveText } from './archive-field.js'

const fileLimitMiB = 8
const maxBytes = fileLimitMiB * 1024 * 1024
const empty = () => ({pool:'',month:'',rank:'',query:'',page:1})

/** Both workspaces share account isolation, import lifecycle and calculations.
 * Only the components own presentation, navigation and confirmation prompts. */
export function useDrawArchive(game, {owner='',initial='',changed=()=>{},navigate=()=>{},sample}={}) {
  const meta = archives[game], ak = game === 'arknights', cloud = isCloudMode()
  const canLink = !!(globalThis.showOpenFilePicker && globalThis.indexedDB && (!cloud || owner))
  const handle = shallowRef(null), key = JSON.stringify(['draw-archive',cloud?'cloud':'local',owner,game])
  const profile = shallowRef(null), preview = shallowRef(null), file = shallowRef(null)
  const poolId = ref(''), confirmed = ref(false), limit = ref(6)
  const filters = reactive(empty()), profiles = ref([]), demo = ref(false)
  const tab = ref(Object.hasOwn(archiveTabs,initial) ? initial : 'gacha')
  const uid = ref(''), category = ref(''), choices = ref([]), manual = ref(''), manualPool = ref(meta.priority[0]), banner = ref('')
  const zone = ref(8), link = ref(''), filename = ref(''), plan = ref(newPlan(game))
  const busy = ref(''), error = ref(''), note = ref(''), mode = ref('file')
  const portal = shallowRef(null), officialStats = shallowRef(null)
  const stats = computed(() => archiveStats(game, profile.value?.records || []))
  const previewSample = computed(() => {
    const p=preview.value
    if (!p) return []
    return p.added_sample?.length ? p.added_sample.map(i=>p.doc.records[i-1]).filter(Boolean) : p.doc.records.slice(0,3)
  })
  const conflictTimes = computed(() => {
    const p=preview.value
    if (!p?.conflicts || p.conflict_rows?.length!==p.conflicts) return []
    return [...new Set(p.conflict_rows.map(i=>p.doc.records[i-1]?.time).filter(Boolean))]
  })
  const skipCount = computed(() => {
    if (!conflictTimes.value.length) return 0
    const times=new Set(conflictTimes.value)
    return preview.value.doc.records.filter(r=>times.has(r.time)).length
  })
  const pool = computed(() => stats.value.pools.find(p=>p.id===poolId.value) || stats.value.pools[0])
  const rule = computed(() => pool.value ? ruleNote(game,pool.value,confirmed.value) : '')
  const estimate = computed(() => budget(game,plan.value))
  const planEdited = computed(() => {
    const saved=profile.value?.plan || newPlan(game)
    return !demo.value && Object.keys(saved).some(key => plan.value[key] !== saved[key])
  })
  const hasDraft = computed(() => planEdited.value || !!manual.value.trim() || !!preview.value || !!filename.value || !!link.value)
  const months = computed(() => [...new Set((profile.value?.records || []).map(r=>r.time.slice(0,7)))].reverse())
  const filtered = computed(() => {
    const q=filters.query.trim().toLowerCase()
    return (profile.value?.records || []).filter(r =>
      (!filters.pool || r.pool===filters.pool) && (!filters.month || r.time.startsWith(filters.month)) &&
      (!filters.rank || String(r.rank ?? '?')===filters.rank) &&
      (!q || (r.name+' '+r.banner).toLowerCase().includes(q))).reverse()
  })
  const pages = computed(() => Math.max(1,Math.ceil(filtered.value.length/20)))
  const rows = computed(() => filtered.value.slice((filters.page-1)*20,filters.page*20))
  watch([poolId, profile],()=>{confirmed.value=false;limit.value=6},{flush:'sync'})
  watch(()=>[filters.pool,filters.month,filters.rank,filters.query],()=>{ filters.page=1 },{flush:'sync'})
  let operation = null, stopped = false
  function resetPreview() { preview.value=null }
  watch([uid,category,manual,manualPool,banner,zone,mode,link],resetPreview,{flush:'sync'})
  function resetInput() {
    file.value = null; filename.value = ''; choices.value = []; preview.value=null
    uid.value = ''; manual.value = ''; link.value = ''; banner.value = ''; category.value = ''; zone.value = 8
  }
  function dispose() {
    stopped=true; passport.dispose(); operation?.abort(); resetInput(); profiles.value=[]; profile.value=null; handle.value=null
    portal.value=null; officialStats.value=null; plan.value=newPlan(game)
  }
  const stop = subscribeSessionInvalidation(dispose)
  onScopeDispose(()=>{ stop();dispose() })
  function select(id) {
    if (!Object.hasOwn(archiveTabs,id)) return
    if (passport.state.open && tab.value!==id) passport.close()
    if (tab.value === 'import' && id !== 'import') link.value=''
    tab.value=id; navigate(id)
  }
  function setProfile(next) {
    profile.value=next; poolId.value=''; Object.assign(filters,empty())
    plan.value={...(next?.plan || newPlan(game))}
    resetInput()
    uid.value=next?.uid || ''
    zone.value=next?.timezone ?? 8
  }
  function fail(e) {
    if (!stopped && e.name!=='AbortError') error.value=safeDetail(e.message,'操作未完成，请检查文件、网络和浏览器权限后重试')
  }
  async function run(label, action) {
    if (busy.value || stopped) return
    error.value=''; note.value=''; busy.value=label
    operation=new AbortController()
    try { await action(operation.signal) }
    catch(e) { fail(e) }
    finally { operation=null; busy.value='' }
  }
  const request = (part,body,signal=operation?.signal) => requestJson('/api/draw-archive/'+game+'/'+part, {
    signal, timeoutMs:part==='portal'?210000:part==='link'||part==='connection'?180000:30000,
    ...(cloud ? {headers:{'X-Archive-User':owner}} : {}),
    ...(body ? {method:'POST',body} : {}),
    async readResponse(response) {
      // The token may have rotated in another tab. The next write fetches a new one.
      const denied=cloud && response.status===403
      if (denied) clearCsrf()
      const value=await response.json().catch(()=>null)
      if (!response.ok) throw Error(safeDetail(value?.detail, response.status===413?'文件过大，请分批导入':denied?'操作验证已更新，请重试':'读取失败，请刷新后重试'))
      if (!value) throw Error('服务未返回记录')
      return value
    },
  })
  const hasPendingInput=()=>demo.value || !!(profile.value && planEdited.value) || !!preview.value || !!manual.value.trim() || !!filename.value
  const passport=useArchivePassport({
    enabled:ak && !sample, request, run, progress:message=>{busy.value=message},
    hasDraft:hasPendingInput, isBusy:()=>!!busy.value, fail,
    canChange:()=>{
      if (busy.value || demo.value || stopped) return false
      if (hasPendingInput()) {
        error.value='请先保存规划或处理未完成的导入，再刷新寻访记录'
        return false
      }
      return true
    },
    async sync(history,signal) {
      const doc=parseArchive(game,history,history.uid)
      // Switching import modes invalidates the previous draft synchronously.
      // Do it before presenting any conflicts from this refresh.
      mode.value='file'
      uid.value=doc.uid
      await compare(doc)
      signal.throwIfAborted()
      const result=preview.value
      if (result.conflicts || result.warning) {
        select('import')
        note.value='本次记录需要核对，档案尚未变更。请在导入预览中处理。'
        return
      }
      if (result.added) {
        await writePreview(result)
      } else {
        resetPreview()
        await load(doc.uid)
        select('gacha')
        note.value='已是最新记录，核对了 '+result.duplicates+' 抽。官网新记录可能延迟约 30 分钟。'
      }
    },
  })
  function setPortal(status) {
    // Another tab may have changed the saved role since the last refresh.
    const summary=officialStats.value
    const binding=summary && status?.regions?.[summary.region]
    if (summary && (!binding?.bound || binding.uid!==summary.uid)) officialStats.value=null
    portal.value=status || null
  }
  async function load(prefer='') {
    const {profiles:list,passport:status,portal:localPortal}=await request('profiles')
    const id=list.find(p=>p.uid===(prefer || status?.connection?.uid))?.uid || list[0]?.uid
    const next=id ? await request('profiles/'+id) : null
    profiles.value=list; demo.value=false; setProfile(next); passport.hydrate(status)
    setPortal(localPortal)
  }
  function official(action,region) {
    if (ak || cloud || demo.value || sample || !['cn','os'].includes(region)) return
    const labels={status:'正在读取本机连接',login:'请在本机 Edge 窗口登录并选择角色，关闭窗口可取消',refresh:'正在读取官方五星统计',forget:'正在解除本机连接'}
    if (!Object.hasOwn(labels,action)) return
    return run(labels[action],async signal=>{
      const expected=portal.value?.regions?.[region]?.uid || ''
      const data=action==='status'?{action}:{action,region,expected_uid:expected}
      if (action!=='status') officialStats.value=null
      try {
        const response=await request('portal',data)
        signal.throwIfAborted()
        const {regions,available,summary}=response
        setPortal({regions,available})
        if (summary) {
          if (response.region!==region || !summary.uid || !regions?.[region]?.bound
              || regions[region].uid!==summary.uid || (action==='refresh' && expected!==summary.uid))
            throw Error('官方页与当前角色不一致，已停止更新')
          officialStats.value={...summary,region}
        }
        if (action==='forget') note.value='已清除该区服的独立登录资料，逐抽档案不受影响'
      } catch (e) {
        if (action!=='status' && !signal.aborted && !stopped) {
          try {
            const status=await request('portal',{action:'status'})
            if (!signal.aborted && !stopped) setPortal(status)
          } catch { /* show original failure */ }
        }
        throw e
      }
    })
  }
  function reload() {
    return run('正在读取档案',async signal=>{
      if (hasDraft.value) {
        // Still check X-Archive-User on a cloud refresh. A rejected session
        // must clear local drafts, but a successful read must not replace them.
        if (cloud) await request('profiles')
        signal.throwIfAborted()
        note.value='已保留编辑中的内容，完成后可再次更新显示。'
        return
      }
      if (canLink) {
        try { handle.value=await linkedFile(key,'get') } catch { handle.value=null }
        signal.throwIfAborted()
      }
      await load(profile.value?.uid)
    })
  }
  function choose(id) {
    if (!profiles.value.some(p=>p.uid===id)) return
    return run('正在切换账号',async()=>{ if (passport.state.open) passport.close(); const next=await request('profiles/'+id); demo.value=false; setProfile(next) })
  }
  function showDemo() {
    if (busy.value) return
    if (passport.state.open) passport.close()
    demo.value=true; setProfile(sample?.() || exampleProfile(game)); uid.value=''; select('gacha')
  }
  async function compare(input) {
    const {warning='',...doc}=input
    if (!doc.records.length || doc.records.length>30000 || new Blob([JSON.stringify(doc)]).size>maxBytes-512)
      throw Error('每次请导入 1 至 30000 抽，整理后的文件须小于 8 MiB')
    const result=await request('preview',doc)
    preview.value={...result,doc,warning}
  }
  async function processFile(selected,signal) {
    resetPreview(); file.value=null; choices.value=[]; filename.value=''; category.value=''
    const data = await readJsonFile(selected, fileLimitMiB)
    signal.throwIfAborted()
    const ids=archiveUids(game,data)
    choices.value=ids; file.value=data; filename.value=selected.name
    if (ids.length===1) uid.value=ids[0]
    if (ids.length>1) {uid.value=''; return}
    // No implicit cross-account import for a page export without a UID.
    if (!ids.length) {uid.value=''; return}
    await compare(parseArchive(game,data,uid.value,category.value))
  }
  const openFile = selected => selected && run('正在解析文件',signal=>processFile(selected,signal))
  const previewFile = () => run('正在预览',async()=>{resetPreview(); await compare(parseArchive(game,file.value,uid.value,category.value))})
  function associate(action) {
    if (!canLink) return
    return run('正在读取关联文件',async signal=>{
      resetPreview()
      if (action==='forget') {
        await linkedFile(key,'delete'); handle.value=null; resetInput(); note.value='已解除关联，已导入的记录不受影响'; return
      }
      let selected=handle.value
      if (action==='pick') [selected]=await globalThis.showOpenFilePicker({multiple:false, types:[{description:'逐抽记录',accept:{'application/json':['.json']}}]})
      else if (await selected.requestPermission({mode:'read'})!=='granted') throw Error('未获得读取许可，请重新关联文件')
      signal.throwIfAborted()
      await processFile(await selected.getFile(),signal)
      signal.throwIfAborted()
      if (action==='pick') {
        try { await linkedFile(key,'put',selected);handle.value=selected }
        catch { note.value='浏览器无法记住文件，可继续使用本次预览' }
      }
    })
  }
  const previewRows = () => run('正在预览',async()=>{
    resetPreview()
    await compare(previewManual(game,uid.value,manualPool.value,manual.value,ak?8:zone.value,banner.value))
  })
  function pasteScreenshots(event) {
    const images=Array.from(event.clipboardData?.files || []).filter(file=>file.type.startsWith('image/'))
    if (!images.length) return
    event.preventDefault()
    return recognize(images)
  }
  function recognize(images) {
    if (!images || Array.isArray(images) && !images.length) return
    return run('正在本机识别截图',async signal=>{
      resetPreview()
      const {recognizeArchive}=await import('./archive-ocr.js')
      signal.throwIfAborted()
      const text=await recognizeArchive(game,images,signal,(i,total)=>{
        if (!signal.aborted) busy.value='正在本机识别截图 '+i+' / '+total
      })
      signal.throwIfAborted()
      manual.value=appendScreenshot(manual.value,text)
      note.value='请核对每行的名称、时间与顺序，并补齐标为 ? 的星级'
    })
  }
  function readLink() {
    if (cloud || ak || demo.value) return
    return run('正在逐池读取，最多约 150 秒',async()=>{
      const url=link.value.trim()
      link.value=''; resetPreview()
      const document=await request('link',{url})
      const [input]=parseStarRail(document)
      uid.value=input.uid
      await compare(input)
    })
  }
  function confirmImport() {
    const p=preview.value
    if (demo.value || !p?.added || p.conflicts || !p.preview_id) return
    return run('正在写入档案',()=>writePreview(p))
  }
  async function writePreview(p) {
      if (p!==preview.value || !p.added || p.conflicts || !p.preview_id)
        throw Error('记录预览已变化，请重新刷新')
      // A budget can be tried before the first import. Keep the draft in
      // memory for this UID, without copying it when changing accounts.
      const draft=planEdited.value && (!profile.value || profile.value.uid===p.doc.uid) ? {...plan.value} : null
      const result=await request('import',{...p.doc,preview_id:p.preview_id})
      resetInput(); changed()
      await load(p.doc.uid)
      select('gacha'); note.value='已新增 '+result.added+' 抽，跳过 '+result.duplicates+' 条重复记录'
      if (draft && profile.value?.uid===p.doc.uid) {
        plan.value=draft
        note.value+='。本页已保留规划草稿，可前往攒抽规划保存。'
      }
  }
  function skipConflicts() {
    const p=preview.value
    if (!p?.added || !skipCount.value || skipCount.value>=p.doc.records.length || demo.value) return
    return run('正在重新预览', async()=>{
      const times=new Set(conflictTimes.value)
      const records=p.doc.records.filter(r=>!times.has(r.time))
      const warning='已跳过冲突时间的整组记录，共 '+skipCount.value+' 抽。请再次核对，原档案保持不变。'
      await compare({...p.doc,records,warning:[warning,p.warning].filter(Boolean).join(' ')})
    })
  }
  function savePlan() {
    if (!profile.value || demo.value || !estimate.value) return
    return run('正在保存规划',async()=>{
      const {uid,revision}=profile.value, data={...plan.value,target:plan.value.target.trim()}
      if (data.target && !isArchiveText(data.target,40)) throw Error('请填写有效的目标名称，勿包含链接或登录凭据')
      const result=await request('plan',{uid,revision,plan:data})
      profile.value={...profile.value,plan:data,revision:result.revision}
      // Keep edits made while saving. Only the saved spelling replaces the draft.
      if (plan.value.target.trim()===data.target) plan.value.target=data.target
      resetPreview();note.value='规划已保存'
    })
  }
  function remove() {
    if (!profile.value || demo.value) return
    return run('正在删除档案',async()=>{
      if (passport.state.open) passport.close()
      const {uid,revision}=profile.value
      await request('delete',{uid,revision})
      setProfile(null);changed();await load();note.value='已删除这个 UID 的记录和规划'
    })
  }
  function download(uigf=false) {
    if (!profile.value || demo.value) return
    error.value=''
    try {
      const data=uigf?exportUigf(profile.value):archiveBackup(game,profile.value)
      saveJson((uigf?'UIGF':game)+'-'+profile.value.uid+'.json', data)
    } catch(e) {error.value=safeDetail(e.message,'导出失败，请重试')}
  }
  return reactive({game,ak,meta,cloud,passport,portal,officialStats,official,canLink,handle,tab,tabs:archiveTabs,profile,profiles,stats,pool,poolId,confirmed,rule,limit,
    filters,pages,filtered,rows,months,choices,uid,category,manual,manualPool,banner,zone,link,filename,preview,plan,estimate,planEdited,hasDraft,
    busy,error,note,demo,mode,select,reload,choose,showDemo,openFile,previewFile,associate,previewRows,recognize,pasteScreenshots,readLink,
    confirmImport,previewSample,skipConflicts,conflictTimes,skipCount,savePlan,remove,download,resetInput,cancel:()=>operation?.abort()})
}
