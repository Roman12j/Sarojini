const API_BASE = import.meta.env.VITE_API_BASE_URL || (import.meta.env.DEV ? 'http://127.0.0.1:8000/api/v1' : '/api/v1')
const ACCESS_KEY = 'tc.access'
const REFRESH_KEY = 'tc.refresh'

export const authTokens = {
  access: () => sessionStorage.getItem(ACCESS_KEY),
  refresh: () => sessionStorage.getItem(REFRESH_KEY),
  save: (access: string, refresh: string) => { sessionStorage.setItem(ACCESS_KEY, access); sessionStorage.setItem(REFRESH_KEY, refresh) },
  clear: () => { sessionStorage.removeItem(ACCESS_KEY); sessionStorage.removeItem(REFRESH_KEY) },
}

async function rawRequest(path: string, options: RequestInit = {}, retry = true): Promise<Response> {
  const headers = new Headers(options.headers)
  const isForm = options.body instanceof FormData
  if (!isForm && options.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
  const access = authTokens.access()
  if (access) headers.set('Authorization', `Bearer ${access}`)
  const cartToken = localStorage.getItem('tc.cart')
  if (cartToken) headers.set('X-Cart-Token', cartToken)
  let response = await fetch(`${API_BASE}${path}`, { ...options, headers })
  if (response.status === 401 && retry && authTokens.refresh() && !path.includes('/auth/login')) {
    const refreshResponse = await fetch(`${API_BASE}/auth/token/refresh`, { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({refresh: authTokens.refresh()}) })
    if (refreshResponse.ok) {
      const next = await refreshResponse.json()
      authTokens.save(next.access, next.refresh || authTokens.refresh()!)
      return rawRequest(path, options, false)
    }
    authTokens.clear()
  }
  return response
}

async function parse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const payload = await response.json().catch(() => null)
    const detail = payload?.detail || Object.values(payload || {}).flat().join(' ') || `Request failed (${response.status})`
    throw new Error(String(detail))
  }
  if (response.status === 204) return undefined as T
  const contentType = response.headers.get('Content-Type') || ''
  if (contentType.includes('application/pdf')) return await response.blob() as T
  return await response.json() as T
}

export const api = {
  get: <T>(path: string) => rawRequest(path).then(parse<T>),
  post: <T>(path: string, body?: unknown) => rawRequest(path, { method: 'POST', body: body instanceof FormData ? body : JSON.stringify(body ?? {}) }).then(parse<T>),
  patch: <T>(path: string, body?: unknown) => rawRequest(path, { method: 'PATCH', body: body instanceof FormData ? body : JSON.stringify(body ?? {}) }).then(parse<T>),
  delete: <T>(path: string) => rawRequest(path, { method: 'DELETE' }).then(parse<T>),
  login: async (username: string, password: string) => parse<{user: User; access: string; refresh: string}>(await rawRequest('/auth/login', { method:'POST', body: JSON.stringify({username,password}) }, false)),
}
export type User = { id:number; username:string; first_name:string; last_name:string; email:string; phone:string; role:string; is_admin:boolean }
export type Page<T> = { results:T[]; count:number; next:string|null; previous:string|null }

