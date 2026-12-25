import { clearCsrf, obtainCsrf, requestJson } from './http-client.js'
import { AuthError, requestLogin } from './auth-api.js'
export function generateQqLinkCode(){return requestJson('/api/qq/link-codes',{method:'POST'})}
export function listQqLinks(){return requestJson('/api/qq/link-attempts')}
export function unlinkQqLink(linkId){return requestJson(`/api/qq/links/${encodeURIComponent(linkId)}`,{method:'DELETE'})}

// The one-time login link of the group. Its ticket goes in the body only: addresses end up in logs.
async function ticketRequest(action, body, { fresh = false, timeoutMs } = {}) {
  if (fresh) await obtainCsrf(true).catch(() => { throw new AuthError('无法连接网站，请检查网络后重试') })
  try { return await requestLogin(`/api/qq/login/${action}`, 'POST', body, timeoutMs) }
  catch (error) { if (error.status === 403) clearCsrf(); throw error }
}
export const openTicket = ticket => ticketRequest('open', { ticket }, { fresh: true })
/** The login of one game through a link, in the shape useGameLogin asks for. The token of a visitor lives 15 minutes, less than the link and a login together. */
export const ticketLogin = ticket => ({
  create: () => ticketRequest('sessions', { ticket }, { fresh: true }),
  sms: (_game, body) => ticketRequest('sms', { ticket, ...body }),
  login: (_game, body) => ticketRequest('login', { ticket, ...body }, { timeoutMs: 120000 }),
})
