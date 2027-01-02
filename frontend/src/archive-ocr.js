import { parseBeijingTime } from './calendar.js'
import { browserReader } from './history-ocr.js'

const dateStart = /20\d\d[-./年]/
const stamp = /(20\d\d)[-./年](\d{1,2})[-./月](\d{1,2})日?(\d\d):(\d\d):(\d\d)/
const rating = /[([【]?(?:([3-6])(?:星|★)|([★☆]{3,}))[)\]】]?/g
const railPools = /(?:(?:光锥|角色)(?:活动|联动)?|群星|始发)跃迁/g
const unknown = '未识别到逐抽记录。请截取一页清晰的历史列表，保留名称和精确到秒的时间。'

function parseTime(cells, line) {
  const m = cells.map(c => c.text).join('').match(stamp)
  if (m) {
    const value = m[1] + '-' + m[2].padStart(2,'0') + '-' + m[3].padStart(2,'0') + ' ' +
      m[4] + ':' + m[5] + ':' + m[6]
    if (parseBeijingTime(value) !== null) return value
  }
  throw Error('截图第 ' + line + ' 行时间不完整或日期无效，请保留完整日期、时分秒再试。')
}

function item(cells, game, heading, line) {
  const ark = game === 'arknights'
  const ranks = new Set()
  const names = []
  for (const cell of cells) {
    let text = cell.text.split(dateStart)[0]
    text = text.replace(rating, (_, digit, stars) => {
      ranks.add(Number(digit || stars.length))
      return ''
    })
    if (ark) text = text.replace(/^(?:NEW|(?:常驻|限时)?(?:标准|中坚)寻访|中坚甄选)/i, '')
    else text = text.replace(railPools, '').replace(/^(?:角色|光锥)/, '')
    if (!/[\u3400-\u9fffA-Za-z]/.test(text) || /UID|https?:|账号|登录|密码|验证码|token|cookie/i.test(text)) continue
    if (heading && Math.abs(cell.x - heading.x) > .15) continue
    names.push({x:cell.x, text})
  }

  // The pool precedes the operator on the official Arknights page. Rejoin
  // adjacent fragments of a name while keeping the preceding column out.
  const chosen = names.pop()
  if (!chosen) throw Error('截图第 ' + line + ' 行未识别到名称，请保留完整的名称列。')
  let name = chosen.text
  let x = chosen.x
  while (names.length && x - names.at(-1).x < .09) {
    const previous = names.pop()
    name = previous.text + name
    x = previous.x
  }
  const rank = [...ranks][0]
  // Colors and known character names are not evidence in the OCR text.
  return (ranks.size === 1 && rank <= (ark ? 6 : 5) ? rank : '?') + ' ' + name
}

/** Draft only. Neither this conversion nor the reader writes to an archive. */
export function archiveCells(cells, game) {
  const normalized = cells.map(c => ({
    ...c, text:c.text.normalize('NFKC').replace(/\s/g, '').replace(/[–—−]/g, '-'),
  }))
  const dates = normalized.filter(c => dateStart.test(c.text)).sort((a,b) => a.y - b.y)
  if (!dates.length) throw Error('截图中' + unknown)
  const heading = normalized.find(c => c.y < dates[0].y && /^(获得干员|干员名称|物品名称|物品名|跃迁结果)$/.test(c.text))
  const rows = dates.map((date, i) => {
    // Use the midpoint between neighbouring dates as a hard row boundary.
    const top = i ? (date.y + dates[i-1].y) / 2 : 0
    const bottom = i + 1 < dates.length ? (date.y + dates[i+1].y) / 2 : 1
    const near = normalized.filter(c => c.y >= top && c.y < bottom && Math.abs(c.y-date.y) < .03)
      .sort((a,b) => a.x - b.x)
    return {time:parseTime(near, i+1), y:date.y, item:item(near, game, heading, i+1)}
  })
  rows.sort((a,b) => a.time.localeCompare(b.time) || b.y - a.y)
  return rows.map(row => row.time + ' ' + row.item).join('\n')
}

export async function recognizeArchive(game, fileOrFiles, signal = new AbortController().signal, onProgress) {
  if (!['arknights','star_rail'].includes(game)) throw Error('此游戏暂不支持截图识别。')
  signal.throwIfAborted()
  const files = Array.isArray(fileOrFiles) ? fileOrFiles.slice() : [fileOrFiles]
  if (!files.length || files.length > 30) throw Error('每次请选择 1 至 30 张截图。')
  let bytes = 0
  for (const [index,file] of files.entries()) {
    if (!(file instanceof Blob) || !['image/png','image/jpeg','image/webp'].includes(file.type)
        || !file.size || file.size > 8 * 1024 * 1024)
      throw Error('第 ' + (index+1) + ' 张截图无效，请选择非空的 PNG、JPEG 或 WebP，每张不超过 8 MiB。')
    bytes += file.size
  }
  if (bytes > 64 * 1024 * 1024) throw Error('本批截图总大小超过 64 MiB，请分批识别。')
  if (typeof Worker !== 'function' || typeof createImageBitmap !== 'function' || typeof document === 'undefined')
    throw Error('此浏览器不支持本地图片识别，请使用新版桌面浏览器或直接填写逐抽记录。')

  // Tesseract's pending recognize() may never settle when its worker is
  // terminated. Give the caller a prompt cancellation in both loading phases.
  let reader, cancel, page = 0
  const interrupted = new Promise((_, reject) => {
    cancel = () => reject(signal.reason)
    signal.addEventListener('abort', cancel, {once:true})
  })
  async function readBatch() {
    const pages = []
    for (const file of files) {
      page++
      onProgress?.(page, files.length)
      signal.throwIfAborted()
      reader ??= await browserReader(game, signal, archiveCells)
      signal.throwIfAborted()
      const text = await reader.read(file)
      signal.throwIfAborted()
      const duplicate = pages.indexOf(text)
      if (duplicate !== -1)
        throw Error('截图识别结果与第 ' + (duplicate+1) + ' 张完全相同，请复核是否选择了重复页面。')
      pages.push(text)
    }
    // Pages arrive newest first. Each is already oldest first internally.
    // Stable sorting on the server's timestamp keeps tied rows in that order.
    return pages.reverse().flatMap(text => text.split('\n'))
      .sort((a,b) => a.slice(0,19).localeCompare(b.slice(0,19))).join('\n')
  }
  try {
    return await Promise.race([interrupted, readBatch()])
  } catch (error) {
    signal.throwIfAborted()
    const prefix = files.length > 1 && reader ? '第 ' + page + ' 张识别失败。' : ''
    if (error?.message?.includes('截图')) throw Error(prefix + error.message)
    if (error?.name === 'InvalidStateError') throw Error(prefix + '无法解码图片，请重新保存为 PNG 或 JPEG 截图。')
    throw Error(prefix + (reader ? '截图识别失败，请裁出完整的记录列表后重试。' : '中文识别组件加载失败，请刷新页面或改用手动填写。'))
  } finally {
    signal.removeEventListener('abort', cancel)
    // browserReader already terminates its worker on abort.
    if (!signal.aborted) reader?.close()
  }
}
