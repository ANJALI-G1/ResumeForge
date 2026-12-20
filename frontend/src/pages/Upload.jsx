import { useEffect, useState } from 'react'
import { api } from '../api'

export default function Upload({ go }) {
  const [uploads, setUploads] = useState([])
  const [msg, setMsg] = useState(null)
  const [busy, setBusy] = useState(null)
  

  const load = () => api('/api/uploads').then(setUploads).catch(() => {})
  useEffect(() => { load() }, [])

  const onUpload = async (e) => {
    const file = e.target.files[0]
    if (!file) return
    setBusy('upload'); setMsg(null)
    const form = new FormData()
    form.append('file', file)
    try {
      const j = await api('/api/uploads', { method: 'POST', body: form })
      setMsg({ ok: true, text: `Uploaded ${j.filename} (${j.chars} characters)` })
      load()
    } catch (err) {
      setMsg({ ok: false, text: err.message })
    } finally { setBusy(null); e.target.value = '' }
  }

  const build = async (id) => {
    setBusy(id); setMsg(null)
    try {
      const j = await api(`/api/profile/from-upload/${id}?reparse=true`, { method: 'POST' })
      setMsg({ ok: true, built: true, text: `Profile updated: ${j.added} items added, ${j.duplicates_skipped} duplicates skipped.` })
    } catch (err) {
      setMsg({ ok: false, text: err.message })
    } finally { setBusy(null) }
  }

  const remove = async (id) => { await api(`/api/uploads/${id}`, { method: 'DELETE' }); load() }

  return (
    <>
      <div className="rounded-xl bg-white p-5 border border-slate-200">
        <label className="inline-block cursor-pointer rounded-lg bg-slate-900 px-4 py-2 text-sm text-white hover:bg-slate-700">
          {busy === 'upload' ? 'Uploading...' : 'Choose resume (PDF or DOCX)'}
          <input type="file" accept=".pdf,.docx" onChange={onUpload}
            disabled={!!busy} className="hidden" />
        </label>
        <p className="mt-2 text-xs text-slate-400">Uploads automatically once you pick a file. Max 5 MB.</p>
        {busy && busy !== 'upload' && (
          <p className="mt-2 text-sm text-slate-500">Building profile... (AI parsing takes a few seconds)</p>
        )}
        {msg && <p className={`mt-2 text-sm ${msg.ok ? 'text-green-700' : 'text-red-700'}`}>{msg.text}</p>}
        {msg?.built && (
          <button onClick={() => go('Profile')} className="mt-2 text-sm text-blue-600 hover:underline">Review profile →</button>
        )}
      </div>

      <ul className="mt-4 space-y-2">
        {uploads.map((u) => (
          <li key={u.id} className="flex items-center justify-between rounded-lg bg-white p-3 border border-slate-200">
            <span className="text-sm text-slate-800">{u.filename} <span className="text-slate-400">({u.chars} chars)</span></span>
            <span className="flex gap-4">
              <button onClick={() => build(u.id)} disabled={!!busy}
                className="text-sm text-blue-600 hover:underline disabled:opacity-50">Build profile</button>
              <button onClick={() => remove(u.id)} className="text-sm text-red-600 hover:underline">Delete</button>
            </span>
          </li>
        ))}
      </ul>
    </>
  )
}