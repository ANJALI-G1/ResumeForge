import { useEffect, useState } from 'react'
import { api } from '../api'

export default function Versions() {
  const [list, setList] = useState([])
  const [cur, setCur] = useState(null)
  const [tex, setTex] = useState('')
  const [stamp, setStamp] = useState(Date.now())
  const [msg, setMsg] = useState(null)
  const [busy, setBusy] = useState(false)

  const open = (id) =>
    api(`/api/versions/${id}`).then((v) => { setCur(v); setTex(v.tex); setStamp(Date.now()); setMsg(null) })

  const reload = () => api('/api/versions').then(setList)

  useEffect(() => {
    api('/api/versions').then((l) => { setList(l); if (l.length) open(l[0].id) })
  }, [])

  const recompile = async () => {
    setBusy(true); setMsg(null)
    try {
      const r = await api(`/api/versions/${cur.id}/tex`, { method: 'PUT', body: { tex } })
      setMsg(r.compiled ? { ok: true, text: 'Recompiled.' } : { ok: false, text: r.log })
      setStamp(Date.now()); reload()
    } catch (e) { setMsg({ ok: false, text: e.message }) }
    finally { setBusy(false) }
  }

  const remove = async (id) => {
    if (!window.confirm('Delete this version?')) return
    await api(`/api/versions/${id}`, { method: 'DELETE' })
    if (cur?.id === id) setCur(null)
    reload()
  }

  if (list.length === 0) return <p className="text-slate-600">No versions yet. Generate one from the Analyze tab.</p>

  return (
    <div className="grid gap-6 lg:grid-cols-[16rem_1fr]">
      <ul className="space-y-2">
        {list.map((v) => (
          <li key={v.id}
            className={`rounded-lg border bg-white p-3 text-sm ${cur?.id === v.id ? 'border-slate-900' : 'border-slate-200'}`}>
            <button onClick={() => open(v.id)} className="block w-full text-left">
              <div className="font-medium text-slate-800">{v.company || 'Untitled'}</div>
              <div className="text-slate-500">{v.role}</div>
              <div className="text-xs text-slate-400">#{v.id} · {v.created_at}</div>
            </button>
            <button onClick={() => remove(v.id)} className="mt-1 text-xs text-red-600 hover:underline">Delete</button>
          </li>
        ))}
      </ul>

      {cur && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-semibold text-slate-900">{cur.company} · {cur.role}</h3>
            {cur.has_pdf && (
              <a href={`/api/versions/${cur.id}/pdf?download=1`}
                className="rounded-lg bg-slate-900 px-4 py-2 text-sm text-white">Download PDF</a>
            )}
          </div>

          {cur.has_pdf ? (
            <iframe title="preview" src={`/api/versions/${cur.id}/pdf?t=${stamp}`}
              className="h-[800px] w-full rounded border border-slate-200 bg-white" />
          ) : (
            <p className="rounded bg-amber-50 p-3 text-sm text-amber-800">
              No PDF yet. Install Tectonic, or fix the LaTeX below and recompile.
            </p>
          )}

          <div>
            <h4 className="mb-1 text-sm font-semibold text-slate-700">LaTeX source (editable)</h4>
            <textarea rows={16} value={tex} onChange={(e) => setTex(e.target.value)}
              className="w-full rounded border border-slate-300 p-2 font-mono text-xs" />
            <button onClick={recompile} disabled={busy}
              className="mt-2 rounded-lg bg-green-700 px-4 py-2 text-sm text-white disabled:opacity-50">
              {busy ? 'Compiling...' : 'Save and recompile'}
            </button>
            {msg && (
              <pre className={`mt-2 whitespace-pre-wrap text-xs ${msg.ok ? 'text-green-700' : 'text-red-700'}`}>{msg.text}</pre>
            )}
          </div>
        </div>
      )}
    </div>
  )
}