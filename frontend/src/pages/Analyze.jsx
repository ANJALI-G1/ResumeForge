import { useState } from 'react'
import { api } from '../api'

function Group({ title, color, items }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4">
      <h4 className={`mb-2 text-sm font-semibold ${color}`}>{title} ({items.length})</h4>
      {items.length === 0 ? (
        <p className="text-sm text-slate-400">None</p>
      ) : (
        <div className="flex flex-wrap gap-2">
          {items.map((s) => (
            <span key={s} className="rounded-full bg-slate-100 px-3 py-1 text-xs text-slate-700">{s}</span>
          ))}
        </div>
      )}
    </div>
  )
}

function Block({ label, data }) {
  return (
    <>
      <h3 className="mt-6 mb-2 text-lg font-semibold text-slate-900">{label}</h3>
      <div className="grid gap-3 sm:grid-cols-3">
        <Group title="Matched" color="text-green-700" items={data.matched} />
        <Group title="Partial" color="text-amber-700" items={data.partial} />
        <Group title="Missing" color="text-red-700" items={data.missing} />
      </div>
    </>
  )
}

function Ranked({ label, items }) {
  return (
    <>
      <h3 className="mt-6 mb-2 text-lg font-semibold text-slate-900">{label}</h3>
      <ul className="space-y-2">
        {items.map((i) => (
          <li key={i.id} className="rounded-lg border border-slate-200 bg-white p-3 text-sm">
            <div className="flex justify-between">
              <span className="font-medium text-slate-800">
                {i.title} {i.subtitle && <span className="text-slate-400">· {i.subtitle}</span>}
              </span>
              <span className="text-slate-500">{i.score} matches</span>
            </div>
            {i.hits.length > 0 && <div className="mt-1 text-xs text-slate-400">{i.hits.join(', ')}</div>}
          </li>
        ))}
      </ul>
    </>
  )
}

export default function Analyze() {
  const [form, setForm] = useState({ company: '', role: '', jd_text: '' })
  const [res, setRes] = useState(null)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState(null)
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  const run = async () => {
    setBusy(true); setErr(null)
    try { setRes(await api('/api/jd/analyze', { method: 'POST', body: form })) }
    catch (e) { setErr(e.message) }
    finally { setBusy(false) }
  }

  return (
    <>
      <div className="space-y-3 rounded-xl border border-slate-200 bg-white p-5">
        <div className="grid gap-3 sm:grid-cols-2">
          <input placeholder="Company" value={form.company} onChange={set('company')}
            className="rounded border border-slate-300 p-2 text-sm" />
          <input placeholder="Role" value={form.role} onChange={set('role')}
            className="rounded border border-slate-300 p-2 text-sm" />
        </div>
        <textarea rows={10} placeholder="Paste the job description here" value={form.jd_text}
          onChange={set('jd_text')} className="w-full rounded border border-slate-300 p-2 text-sm" />
        <button onClick={run} disabled={busy || form.jd_text.length < 30}
          className="rounded-lg bg-slate-900 px-4 py-2 text-sm text-white disabled:opacity-50">
          {busy ? 'Analyzing...' : 'Analyze'}
        </button>
        {err && <p className="text-sm text-red-700">{err}</p>}
      </div>

      {res && (
        <>
          {!res.profile_approved && (
            <p className="mt-4 rounded bg-amber-50 p-3 text-sm text-amber-800">
              Your profile is still a draft. Approve it on the Profile tab for reliable results.
            </p>
          )}
          <Block label="Required skills" data={res.required} />
          <Block label="Preferred skills" data={res.preferred} />
          <Ranked label="Projects, most relevant first" items={res.projects} />
          <Ranked label="Experience, most relevant first" items={res.experience} />
        </>
      )}
    </>
  )
}