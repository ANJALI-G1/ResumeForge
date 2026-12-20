export async function api(url, opts = {}) {
  const { body, ...rest } = opts
  const isForm = body instanceof FormData
  const r = await fetch(url, {
    ...rest,
    headers: body && !isForm ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? (isForm ? body : JSON.stringify(body)) : undefined,
  })
  const j = await r.json().catch(() => ({}))
  if (!r.ok) throw new Error(j.detail || `HTTP ${r.status}`)
  return j
}