// ==UserScript==
// @name         游戏管家 · 明日方舟寻访导出
// @namespace    https://github.com/miyako-md/game-manage
// @version      1.0.1
// @description  按需翻阅并导出官网寻访列表，仅保存本地 JSON
// @match        https://ak.hypergryph.com/user/headhunting*
// @noframes
// @run-at       document-idle
// @grant        none
// ==/UserScript==

(() => {
  'use strict'
  const onHistory = () => location.origin === 'https://ak.hypergryph.com'
    && location.pathname === '/user/headhunting' && window.top === window.self
  if (!onHistory() || document.getElementById('gm-ak-history')) return

  // Keep all site-specific selectors together. Never fall back to reading
  // the whole page when the site changes or the user switches sections.
  const sel = {
    root:'.Q0fxVJ', tabs:'.XcmqFz .sgiXi_', mobileTabs:'.gPM3hq .V2cLrU',
    active:'.u1Ype_, .on4ai0', table:'.SFeV9V', header:'.LrwtC8',
    empty:'.j10em3', row:'.ejX_jI .gy1mID', pool:'.MDlr04', name:'.VxsT4w', time:'.i5wQe6',
    first:'.CIDI9E', page:'.UEeNdi .W3e0Xf', buttons:'.UEeNdi .sgiXi_', disabled:'.PT8lcr',
  }
  const panel = document.createElement('aside')
  panel.id = 'gm-ak-history'
  panel.style.cssText = 'position:fixed;right:12px;bottom:12px;max-width:calc(100vw - 24px);box-sizing:border-box;padding:12px;background:#17242b;color:#fff;border:1px solid #66838e;z-index:2147483646;font:14px/1.5 sans-serif;border-radius:8px;box-shadow:0 4px 20px #0005'
  const status = document.createElement('div')
  status.setAttribute('role', 'status')
  status.textContent = '游戏管家 · 仅导出当前角色的寻访记录'
  panel.append(status)
  const button = (title, action) => {
    const el = document.createElement('button')
    el.type = 'button'
    el.style.cssText = 'padding:6px 9px;margin:8px 6px 0 0;background:#b8ecff;color:#102934;font:14px/1.5 sans-serif;border:none;border-radius:4px;cursor:pointer'
    el.textContent = title
    el.onclick = event => { if (event.isTrusted && !el.disabled) return action() }
    panel.append(el)
    return el
  }
  let running = false
  let cancelled = false
  const single = button('导出本类全部页', () => collect(false))
  const all = button('导出所有分类', () => collect(true))
  const stop = button('停止', () => { cancelled = true })
  stop.hidden = true
  document.body.append(panel)

  const label = el => el?.textContent.trim().replace(/\s+/g, '') || ''
  const delay = ms => new Promise(resolve => setTimeout(resolve, ms))
  function check() {
    if (cancelled || !onHistory()) throw Error('已停止，未保存文件。')
  }

  function controls() {
    check()
    const root = document.querySelector(sel.root)
    const table = root?.querySelector(sel.table)
    if (!table) throw Error('请先登录官网，进入「寻访记录」并等待列表加载。')
    const mobile = window.matchMedia('(orientation: portrait)').matches
    const tabs = [...root.querySelectorAll(mobile ? sel.mobileTabs : sel.tabs)]
    const active = tabs.find(tab => tab.matches(sel.active))
    if (!active || !label(active)) throw Error('未识别到寻访分类，请检查官网页面。')
    return {tabs, table, category:label(active)}
  }

  function stars(row, name) {
    const color = getComputedStyle(name).color.replace(/\s/g, '')
    if (row.matches('.Mq8_OO') || getComputedStyle(row).backgroundImage?.includes('record6star')) return 6
    if (row.matches('.ejfu82') || color === 'rgb(255,157,28)') return 5
    if (row.matches('.gfxsBX') || color === 'rgb(189,143,252)') return 4
    // Never infer a rarity from a missing style. After a redesign it is unknown.
    if (color === 'rgb(166,166,166)') return 3
    return null
  }

  function readRow(row, category) {
    const poolName = row.querySelector(sel.pool)?.textContent.trim()
    const name = row.querySelector(sel.name)
    const charName = name?.textContent.trim()
    const time = row.querySelector(sel.time)?.textContent.trim()
    if (!poolName || !charName || !/^\d{4}\/\d\d\/\d\d \d\d:\d\d:\d\d$/.test(time))
      throw Error('寻访记录显示不完整，请刷新官网后重试。')
    // The website renders in the browser's timezone. Store a Unix instant so
    // a file opened in another timezone still represents the same second.
    const instant = Date.parse(time.replaceAll('/', '-').replace(' ', 'T'))
    if (!Number.isFinite(instant)) throw Error('未能识别获得时间。')
    return {category, poolName, charName, rank:stars(row, name), isNew:!!row.querySelector(sel.first), gachaTs:String(instant)}
  }

  function snapshot() {
    const {table, category} = controls()
    if (table.querySelector(sel.empty)) return {category, page:1, rows:[], signature:''}
    if (label(table.querySelector(sel.header)) !== '寻访卡池获得干员获得时间')
      throw Error('官网寻访表头已变化，已停止导出。')
    const page = Number(label(table.querySelector(sel.page)))
    const buttons = [...table.querySelectorAll(sel.buttons)]
    const next = buttons.find(el => label(el) === '下一页')
    const previous = buttons.find(el => label(el) === '上一页')
    const rows = [...table.querySelectorAll(sel.row)].map(row => readRow(row, category))
    if (!rows.length || !next || !Number.isInteger(page) || page < 1)
      throw Error('未识别到完整寻访页，请等待加载完成后重试。')
    // Compare only list data. React may update the category and page number
    // before replacing the old rows, especially on slower connections.
    const signature = JSON.stringify(rows.map(r => [r.gachaTs, r.charName, r.poolName]))
    return {category, page, rows, signature, previous, next:next.matches(sel.disabled) ? null : next}
  }

  async function turn(control, before, category, page) {
    check()
    control.click()
    await delay(600)
    for (let i = 0; i < 100; i++) {
      check()
      if (!document.body.classList.contains('wait')) {
        const after = snapshot()
        // The old tab can stay active while the site loads the new category.
        if (![category, before.category].includes(after.category)) throw Error('寻访分类已改变，请重新导出。')
        if (after.category === category && after.page === page && (after.signature !== before.signature || (!after.rows.length && i >= 5)))
          return after
      }
      await delay(150)
    }
    throw Error('等待翻页超时，未保存文件。请稍后重试。')
  }

  async function collect(everyCategory) {
    if (running || !onHistory()) return
    running = single.disabled = all.disabled = true
    cancelled = stop.hidden = false
    try {
      if (document.body.classList.contains('wait')) throw Error('请等待官网加载完成后再导出。')
      let current = snapshot()
      const categories = [current.category]
      if (everyCategory) {
        for (const tab of controls().tabs) if (label(tab) !== current.category) categories.push(label(tab))
      }
      const records = []
      for (const category of categories) {
        if (current.category !== category) {
          const tab = controls().tabs.find(el => label(el) === category)
          if (!tab) throw Error('寻访分类已改变，请重新导出。')
          current = await turn(tab, current, category, 1)
        }
        // Clicking the active tab does nothing on the site, so page back.
        while (current.page > 1) {
          if (!current.previous) throw Error('请先在官网回到第 1 页，再重新导出。')
          status.textContent = category + ' · 正在返回第 1 页'
          current = await turn(current.previous, current, category, current.page - 1)
        }
        const newestFirst = []
        const seen = new Set()
        while (true) {
          check()
          if (seen.has(current.signature) || current.page > 5000) throw Error('寻访页重复，请刷新后重新导出。')
          seen.add(current.signature)
          newestFirst.push(...current.rows)
          status.textContent = category + ' · 第 ' + current.page + ' 页，已读取 ' + (records.length + newestFirst.length) + ' 抽'
          if (!current.next) break
          current = await turn(current.next, current, category, current.page + 1)
          if (!current.rows.length) throw Error('寻访列表已变化，请刷新后重新导出。')
        }
        // A ten-pull can straddle two pages. Assign positions only after all
        // pages of this category have been combined in chronological order.
        const positions = new Map()
        for (const row of newestFirst.reverse()) {
          const key = row.gachaTs + ':' + row.poolName
          const pos = positions.get(key) || 0
          if (pos > 9) throw Error('同秒记录超过十条，无法判断抽取顺序，请刷新后重试。')
          positions.set(key, pos + 1)
          records.push({...row, pos})
        }
      }
      check()
      if (!records.length) throw Error('未查到寻访记录，官网可能延迟 30 分钟。')
      const data = JSON.stringify({format:'arknights-page-history', version:1, records})
      const link = document.createElement('a')
      link.download = 'arknights-history.json'
      link.href = URL.createObjectURL(new Blob([data], {type:'application/json'}))
      document.body.append(link)
      link.click()
      link.remove()
      setTimeout(() => URL.revokeObjectURL(link.href), 5000)
      status.textContent = '已导出 ' + records.length + ' 抽。请在游戏管家中填写对应 UID。'
    } catch (error) {
      status.textContent = error.message
    } finally {
      running = single.disabled = all.disabled = false
      stop.hidden = true
    }
  }
})()
