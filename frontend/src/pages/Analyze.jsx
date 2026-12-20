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

function Ranked({ label, items, sel, toggle }) {
  return (
    <>
      <h3 className="mt-6 mb-2 text-lg font-semibold text-slate-900">{label}</h3>
      <ul className="space-y-2">
        {items.map((i) => (
          <li key={i.id} className="rounded-lg border border-slate-200 bg-white p-3 text-sm">
            <label className="flex cursor-pointer items-start gap-3">
              <input type="checkbox" className="mt-1" checked={sel.has(i.id)} onChange={() => toggle(i.id)} />
              <div className="flex-1">
                <div className="flex justify-between">
                  <span className="font-medium text-slate-800">
                    {i.title} {i.subtitle && <span className="text-slate-400">· {i.subtitle}</span>}
                  </span>
                  <span className="text-slate-500">{i.score} matches</span>
                </div>
                {i.hits.length > 0 && <div className="mt-1 text-xs text-slate-400">{i.hits.join(', ')}</div>}
              </div>
            </label>
          </li>
        ))}
      </ul>
    </>
  )
}

export default function Analyze({ go }) {
  const [form, setForm] = useState({ company: '', role: '', jd_text: '' })
  const [res, setRes] = useState(null)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState(null)
  const [selP, setSelP] = useState(new Set())
  const [selE, setSelE] = useState(new Set())
  const [gen, setGen] = useState(null)
  const [genBusy, setGenBusy] = useState(false)
  const [genErr, setGenErr] = useState(null)
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  const toggle = (setter) => (id) =>
    setter((prev) => { const n = new Set(prev); n.has(id) ? n.delete(id) : n.add(id); return n })

  const run = async () => {
    setBusy(true); setErr(null); setGen(null)
    try {
      const r = await api('/api/jd/analyze', { method: 'POST', body: form })
      setRes(r)
      setSelP(new Set(r.projects.filter((x) => x.score > 0).map((x) => x.id)))
      setSelE(new Set(r.experience.filter((x) => x.score > 0).map((x) => x.id)))
    } catch (e) { setErr(e.message) }
    finally { setBusy(false) }
  }

  const generate = async () => {
    setGenBusy(true); setGenErr(null); setGen(null)
    try {
      const r = await api('/api/generate', {
        method: 'POST',
        body: {
          ...form,
          project_ids: [...selP],
          experience_ids: [...selE],
          forbidden_terms: [...res.required.missing, ...res.preferred.missing],
        },
      })
      setGen(r)
    } catch (e) { setGenErr(e.message) }
    finally { setGenBusy(false) }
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
          <Ranked label="Projects (tick what to include)" items={res.projects} sel={selP} toggle={toggle(setSelP)} />
          <Ranked label="Experience (tick what to include)" items={res.experience} sel={selE} toggle={toggle(setSelE)} />

          <div className="mt-6 rounded-xl border border-slate-200 bg-white p-5">
            <button onClick={generate} disabled={genBusy || (selP.size + selE.size === 0)}
              className="rounded-lg bg-green-700 px-4 py-2 text-sm text-white disabled:opacity-50">
              {genBusy ? 'Generating... (AI + PDF, up to a minute)' : 'Generate resume'}
            </button>
            {genErr && <p className="mt-2 text-sm text-red-700">{genErr}</p>}

            {gen && (
              <div className="mt-4 space-y-3 text-sm">
                <p className={gen.compiled ? 'text-green-700' : 'text-amber-700'}>
                  {gen.compiled
                    ? `Saved as version #${gen.id}.`
                    : `Saved version #${gen.id}, but the PDF did not compile: ${gen.log}`}
                </p>
                {gen.issues.length > 0 && (
                  <div className="rounded bg-amber-50 p-3 text-amber-900">
                    <p className="font-semibold">The validator rejected some rewrites and kept your original wording:</p>
                    {gen.issues.map((i, k) => (
                      <div key={k} className="mt-2">
                        <p className="font-medium">{i.item}</p>
                        <ul className="ml-4 list-disc">{i.problems.map((p, j) => <li key={j}>{p}</li>)}</ul>
                      </div>
                    ))}
                  </div>
                )}
                {gen.issues.length === 0 && (
                  <p className="text-slate-500">Validator: every claim traced back to your profile.</p>
                )}
                <button onClick={() => go('Versions')} className="text-blue-600 hover:underline">
                  Open in Versions →
                </button>
              </div>
            )}
          </div>
        </>
      )}
    </>
  )
}