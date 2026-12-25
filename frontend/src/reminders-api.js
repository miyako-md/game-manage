import { requestJson } from './http-client.js'
const groupPath = group => `/api/admin/qq/groups/${encodeURIComponent(group)}/settings`
export const getGroupSettings = group => requestJson(groupPath(group))
export const saveGroupSettings = (group,settings) => requestJson(groupPath(group),{method:'PUT',body:settings})
