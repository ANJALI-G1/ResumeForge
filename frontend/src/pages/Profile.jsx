import { useEffect, useState } from 'react'
import { api } from '../api'

const SECTIONS = {
  experience: { title: 'Experience', fields: [
    ['company', 'Company'], ['role', 'Role'], ['location', 'Location'],
    ['start', 'Start'], ['end', 'End'], ['bullets', 'Bullets (one per line)', 'list']] },
  projects: { title: 'Projects', fields: [
    ['name', 'Name'], ['tech', 'Tech (one per line)', 'list'],
    ['links', 'Links (one per line: Label | URL)', 'linklist'],
    ['bullets', 'Bullets (one per line)', 'list']] },
  education: { title: 'Education', fields: [
    ['institution', 'Institution'], ['degree', 'Degree'], ['field', 'Field'],
    ['start', 'Start'], ['end', 'End'], ['grade', 'Grade']] },
  skills: { title: 'Skills', fields: [
    ['category', 'Category'], ['items', 'Skills (one per line)', 'list']] },
  certifications: { title: 'Certifications', fields: [
    ['name', 'Name'], ['issuer', 'Issuer'], ['year', 'Year']] },
  achievements: { title: 'Achievements', fields: [['text', 'Achievement', 'area']] },
}

const PERSONAL = [
  ['name', 'Name'], ['email', 'Email'], ['phone', 'Phone'], ['location', 'Location'],
  ['summary', 'Summary', 'area'],
  ['links', 'Links (one per line: Label | URL)', 'linklist'],
]

const lines = (s) => s.split('\n').map((x) => x.trim()).filter(Boolean)

const toDraft = (item, fields) =>
  Object.fromEntries(fields.map(([k, , t]) => [k,
    t === 'list' ? (item[k] || []).join('\n')
    : t === 'linklist' ? (item[k] || []).map((l) => `${l.label} | ${l.url}`).join('\n')
    : item[k] || '']))

const fromDraft = (d, fields) =>
  Object.fromEntries(fields.map(([k, , t]) => [k,
    t === 'list' ? lines(d[k])
    : t === 'linklist' ? lines(d[k]).map((s) => {
        const [label, ...rest] = s.split('|')
        return { label: label.trim(), url: rest.join('|').trim() }
      })
    : d[k]]))

function Form({ fields, initial, onSave, onCancel }) {
  const [d, setD] = useState(toDraft(initial, fields))
  const set = (k) => (e) => setD({ ...d, [k]: e.target.value })
  return (
    <div className="space-y-2">
      {fields.map(([k, label, t]) => (
        <label key={k} className="block text-sm">
          <span className="text-slate-600">{label}</span>
          {t === 'list' || t === 'area' || t === 'linklist' ? (
            <textarea rows={t === 'list' ? 4 : 3} value={d[k]} onChange={set(k)}
              className="mt-1 w-full rounded border border-slate-300 p-2 text-sm" />
          ) : (
            <input value={d[k]} onChange={set(k)}
              className="mt-1 w-full rounded border border-slate-300 p-2 text-sm" />
          )}
        </label>
      ))}
      <div className="flex gap-2 pt-1">
        <button onClick={() => onSave(fromDraft(d, fields))}
          className="rounded bg-slate-900 px-3 py-1 text-sm text-white">Save</button>
        <button onClick={onCancel}
          className="rounded border border-slate-300 px-3 py-1 text-sm">Cancel</button>
      </div>
    </div>
  )
}

function ItemView({ item, fields }) {
  return (
    <div className="text-sm text-slate-700">
      {fields.map(([k, label, t]) => {
        const v = item[k]
        if (!v || (Array.isArray(v) && !v.length)) return null

        if (t === 'linklist')
          return (
            <div key={k}>
              <span className="text-slate-400">Links: </span>
              {v.map((l, i) =>
                /^https?:\/\//.test(l.url)
                  ? <a key={i} href={l.url} target="_blank" rel="noreferrer"
                      className="mr-3 text-blue-600 hover:underline">{l.label || l.url}</a>
                  : <span key={i} className="mr-3 text-slate-400">{l.label}</span>
              )}
            </div>
          )

        if (t === 'list')
          return (
            <div key={k} className="mt-1">
              <span className="text-slate-400">{label.split(' (')[0]}:</span>
              <ul className="ml-4 list-disc">{v.map((x, i) => <li key={i}>{x}</li>)}</ul>
            </div>
          )

        return (
          <div key={k}><span className="text-slate-400">{label}: </span>{v}</div>
        )
      })}
      {item.id !== 'personal' && (
        <div className="mt-1 text-xs text-slate-400">
          {item.id} · {item.source_upload_id ? `from upload #${item.source_upload_id}` : 'added manually'}
        </div>
      )}
    </div>
  )
}

function Section({ name, cfg, items, reload }) {
  const [editing, setEditing] = useState(null) // item id, 'new', or null
  const [err, setErr] = useState(null)

  const run = async (fn) => {
    try { setErr(null); await fn(); setEditing(null); reload() }
    catch (e) { setErr(e.message) }
  }

  return (
    <section className="mt-6">
      <div className="mb-2 flex items-center justify-between">
        <h3 className="text-lg font-semibold text-slate-900">
          {cfg.title} <span className="text-sm text-slate-400">({items.length})</span>
        </h3>
        <button onClick={() => setEditing('new')}
          className="text-sm text-blue-600 hover:underline">+ Add</button>
      </div>
      {err && <p className="mb-2 text-sm text-red-700">{err}</p>}
      <div className="space-y-2">
        {editing === 'new' && (
          <div className="rounded-lg border border-blue-300 bg-white p-4">
            <Form fields={cfg.fields} initial={{}} onCancel={() => setEditing(null)}
              onSave={(b) => run(() => api(`/api/profile/items/${name}`, { method: 'POST', body: b }))} />
          </div>
        )}
        {items.map((it) => (
          <div key={it.id} className="rounded-lg border border-slate-200 bg-white p-4">
            {editing === it.id ? (
              <Form fields={cfg.fields} initial={it} onCancel={() => setEditing(null)}
                onSave={(b) => run(() => api(`/api/profile/items/${name}/${it.id}`, { method: 'PUT', body: b }))} />
            ) : (
              <div className="flex justify-between gap-4">
                <ItemView item={it} fields={cfg.fields} />
                <div className="flex shrink-0 gap-3 self-start text-sm">
                  <button onClick={() => setEditing(it.id)}
                    className="text-blue-600 hover:underline">Edit</button>
                  <button onClick={() => run(() => api(`/api/profile/items/${name}/${it.id}`, { method: 'DELETE' }))}
                    className="text-red-600 hover:underline">Delete</button>
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
    </section>
  )
}

export default function Profile() {
  const [state, setState] = useState(null)
  const [editPersonal, setEditPersonal] = useState(false)
  const [err, setErr] = useState(null)

  const reload = () => api('/api/profile').then(setState).catch((e) => setErr(e.message))
  useEffect(() => { reload() }, [])

  if (err) return <div className="rounded-lg bg-red-50 p-4 text-red-700">{err}</div>
  if (!state) return <p className="text-slate-500">Loading...</p>
  if (!state.data)
    return <p className="text-slate-600">No profile yet. Go to the Upload tab and click "Build profile" on a resume.</p>

  const { data, approved } = state
  const p = data.personal

  const savePersonal = async (b) => {
    await api('/api/profile/personal', { method: 'PUT', body: b })
    setEditPersonal(false); reload()
  }

  const resetProfile = async () => {
    if (!window.confirm('Delete the whole profile? Your uploads stay.')) return
    await api('/api/profile', { method: 'DELETE' })
    reload()
  }

  return (
    <>
      <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-white p-4">
        <div>
          <span className={`rounded-full px-3 py-1 text-xs font-semibold ${approved ? 'bg-green-100 text-green-800' : 'bg-amber-100 text-amber-800'}`}>
            {approved ? 'Approved' : 'Draft'}
          </span>
          <span className="ml-3 text-sm text-slate-500">
            {approved ? 'Any edit moves it back to draft.' : 'Review every section, then approve.'}
          </span>
        </div>
        <div className="flex gap-2">
          <button onClick={resetProfile}
            className="rounded-lg border border-red-300 px-4 py-2 text-sm text-red-700">
            Reset profile
          </button>
          {!approved && (
            <button onClick={async () => { await api('/api/profile/approve', { method: 'POST' }); reload() }}
              className="rounded-lg bg-green-700 px-4 py-2 text-sm text-white">Approve profile</button>
          )}
        </div>
      </div>

      <section className="mt-6">
        <div className="mb-2 flex items-center justify-between">
          <h3 className="text-lg font-semibold text-slate-900">Personal</h3>
          <button onClick={() => setEditPersonal(true)}
            className="text-sm text-blue-600 hover:underline">Edit</button>
        </div>
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          {editPersonal ? (
            <Form fields={PERSONAL} initial={p}
              onCancel={() => setEditPersonal(false)} onSave={savePersonal} />
          ) : (
            <ItemView item={{ ...p, id: 'personal' }} fields={PERSONAL} />
          )}
        </div>
      </section>

      {Object.entries(SECTIONS).map(([name, cfg]) => (
        <Section key={name} name={name} cfg={cfg} items={data[name] || []} reload={reload} />
      ))}
    </>
  )
}