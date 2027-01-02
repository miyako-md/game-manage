import { reactive } from 'vue'

// Only an opaque, one-use attempt and the QR pixels reach this page. Do not
// persist either across reloads, account switches, or authentication changes.
export function useArchivePassport({ enabled, request, run, canChange, hasDraft, isBusy, fail, sync, progress }) {
  const state = reactive({
    saved:null, reuse:false, unavailable:false, stale:false,
    open:false, stage:'', attempt:'', qr:'', roles:[], sources:[], polling:false,
  })
  let timer, pollRequest, epoch=0, stopped=false
  const post = (action, params={}) => request('connection',{action,...params})
  function hydrate(status) {
    if (!enabled || stopped) return
    state.saved=status?.connection || null
    state.reuse=!!status?.reuse
    state.stale=!!status?.stale
    state.unavailable=!!status?.unavailable
  }
  function reset() {
    clearTimeout(timer)
    pollRequest?.abort()
    pollRequest=null
    epoch++
    Object.assign(state,{open:false,stage:'',attempt:'',qr:'',roles:[],sources:[],polling:false})
  }
  function dispose() {
    stopped=true
    reset()
    state.saved=null; state.reuse=false
  }
  function close() {
    const attempt=state.attempt
    reset()
    // The server also expires abandoned QR codes independently.
    if (attempt && !stopped) request('connection',{action:'cancel',attempt},null).catch(()=>{})
  }
  function open() {
    if (!enabled || stopped || !canChange()) return
    reset()
    state.open=true; state.stage='choose'
  }
  function step(response,version) {
    if (version!==epoch || stopped) return
    if (response.attempt) state.attempt=response.attempt
    if (!state.attempt) throw Error('无法开始授权，请重试')
    // A draft started while the request was in flight comes first.
    if (hasDraft()) { close(); return }
    state.stage=response.state
    if (response.state==='roles' && response.roles?.length) {
      state.qr=''
      state.sources=[]
      state.roles=response.roles
      return
    }
    if (response.qr) state.qr=response.qr
    if (!['waiting','scanned'].includes(state.stage) || !state.qr?.startsWith('data:image/png;base64,'))
      throw Error('二维码已失效，请重新扫码')
    schedule(version)
  }
  function schedule(version) { timer=setTimeout(()=>poll(version),2500) }
  async function poll(version) {
    if (!enabled || stopped || version!==epoch) return
    if (hasDraft()) { close(); return }
    if (isBusy()) { schedule(version); return }
    // A poll should not disable unrelated controls or clear a draft.
    state.polling=true
    pollRequest=new AbortController()
    try {
      const result=await request('connection',{action:'poll',attempt:state.attempt},pollRequest.signal)
      step(result,version)
    } catch (error) {
      if (version===epoch && !stopped) {
        reset()
        if (!hasDraft()) { state.open=true; state.stage='choose' }
        fail(error)
      }
    } finally {
      if (version===epoch) { state.polling=false; pollRequest=null }
    }
  }
  function begin(reuse=false) {
    if (!enabled || stopped || !canChange() || !state.open || state.stage!=='choose') return
    if (reuse && !state.reuse) return
    const version=epoch
    return run(reuse?'正在核对鹰角角色':'正在获取森空岛二维码',async()=>{
      const result=await post(reuse?'reuse':'start')
      step(result,version)
    })
  }
  function sources() {
    if (!enabled || stopped || !canChange() || !state.open || state.stage!=='choose') return
    const version=epoch
    return run('正在核对本站的终末地账号', async () => {
      const result=await post('sources')
      if (stopped || version!==epoch) return
      if (!Array.isArray(result.sources) || !result.sources.length)
        throw Error('没有可用的终末地通行证，请使用森空岛扫码')
      state.sources=result.sources
      state.stage='sources'
    })
  }
  function useSource(source) {
    if (!enabled || stopped || !canChange() || state.stage!=='sources' || !state.sources.includes(source)) return
    const version=epoch
    return run('正在核对鹰角角色', async () => {
      const { account_id, role_id }=source
      step(await post('endfield', {account_id,role_id}), version)
    })
  }
  async function refreshSaved(signal,full=false) {
    const saved=state.saved
    let history
    progress('正在逐池读取寻访记录')
    try {
      history=(await post(full ? 'rescan' : 'refresh',{revision:saved.revision})).history
    } catch (e) {
      if (!stopped && !signal.aborted) {
        try { hydrate(await post('status')) } catch { /* keep the original error */ }
      }
      throw e
    }
    signal.throwIfAborted()
    progress('正在比对寻访记录')
    if (!history?.uid || saved.uid!==history.uid || saved.revision!==state.saved?.revision)
      throw Error('角色与当前授权不一致，已停止刷新')
    await sync(history,signal)
  }
  function bind(role) {
    if (!enabled || stopped || !canChange() || !state.roles.includes(role)) return
    const attempt=state.attempt
    return run('正在保存角色授权',async signal=>{
      // Once submitted, the selection can already be committed. A tab change
      // must no longer cancel the QR attempt or discard the bind response.
      reset()
      try {
        const {connection}=await post('bind',{attempt,uid:role.uid,channel:role.channel})
        if (stopped || signal.aborted) return
        if (connection?.uid!==role.uid || connection?.channel!==role.channel)
          throw Error('角色确认失败，请重新授权')
        state.saved=connection
        state.stale=false
      } catch (error) {
        if (!stopped && !signal.aborted) {
          // The confirmation may have been lost after the server saved it.
          // Reconcile the displayed role, but never import an unconfirmed UID.
          try { hydrate(await post('status')) } catch { hydrate(null) }
        }
        throw error
      }
      await refreshSaved(signal)
    })
  }
  function refresh(full=false) {
    if (!enabled || stopped || !canChange() || !state.saved || state.open || state.stale) return
    return run('正在逐池刷新寻访记录',signal=>refreshSaved(signal,full===true))
  }
  function forget() {
    if (!enabled || stopped || !state.saved) return
    const revision=state.saved.revision
    return run('正在解除连接',async()=>{
      await post('forget',{revision})
      reset(); state.saved=null; state.stale=false
    })
  }
  return reactive({state,hydrate,open,close,begin,sources,useSource,bind,refresh,forget,dispose})
}
