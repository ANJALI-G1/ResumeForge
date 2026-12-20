import { useEffect, useState } from 'react'

function StatCard({ label, value }) {
  return (
    <div className="rounded-xl bg-white p-5 shadow-sm border border-slate-200">
      <p className="text-sm text-slate-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-slate-900">{value}</p>
    </div>
  )
}

export default function App() {
  const [data, setData] = useState(null)
  const [uploads, setUploads] = useState([])
  const [error, setError] = useState(null)
  const [msg, setMsg] = useState(null)
  const [busy, setBusy] = useState(false)

  const load = () => {
    fetch('/api/dashboard').then((r) => r.json()).then(setData)
      .catch((e) => setError(e.message))
    fetch('/api/uploads').then((r) => r.json()).then(setUploads).catch(() => {})
  }
  useEffect(load, [])

  const onUpload = async (e) => {
    const file = e.target.files[0]
    if (!file) return
    setBusy(true); setMsg(null)
    const form = new FormData()
    form.append('file', file)
    try {
      const r = await fetch('/api/uploads', { method: 'POST', body: form })
      const j = await r.json()
      if (!r.ok) throw new Error(j.detail || 'Upload failed')
      setMsg({ ok: true, text: `Uploaded ${j.filename} (${j.chars} characters)` })
      load()
    } catch (err) {
      setMsg({ ok: false, text: err.message })
    } finally {
      setBusy(false); e.target.value = ''
    }
  }

  const remove = async (id) => {
    await fetch(`/api/uploads/${id}`, { method: 'DELETE' })
    load()
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="bg-white border-b border-slate-200">
        <div className="mx-auto max-w-5xl px-6 py-4">
          <h1 className="text-xl font-bold text-slate-900">ResumeForge</h1>
          <p className="text-sm text-slate-500">One master profile. Every opportunity.</p>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-6 py-8">
        {error && (
          <div className="rounded-lg bg-red-50 p-4 text-red-700">
            Backend not reachable: {error}
          </div>
        )}
        {!data && !error && <p className="text-slate-500">Loading...</p>}

        {data && (
          <>
            <div className="grid gap-4 sm:grid-cols-3">
              <StatCard label="Master Profile" value={data.profile_status} />
              <StatCard label="Uploaded resumes" value={data.uploads_count} />
              <StatCard label="Saved versions" value={data.versions_count} />
            </div>

            <h2 className="mt-8 mb-3 text-lg font-semibold text-slate-900">
              Upload resume
            </h2>
            <div className="rounded-xl bg-white p-5 border border-slate-200">
              <input type="file" accept=".pdf,.docx" onChange={onUpload}
                disabled={busy}
                className="block text-sm text-slate-600" />
              <p className="mt-2 text-xs text-slate-400">PDF or DOCX, up to 5 MB</p>
              {busy && <p className="mt-2 text-sm text-slate-500">Uploading...</p>}
              {msg && (
                <p className={`mt-2 text-sm ${msg.ok ? 'text-green-700' : 'text-red-700'}`}>
                  {msg.text}
                </p>
              )}
            </div>

            <ul className="mt-4 space-y-2">
              {uploads.map((u) => (
                <li key={u.id}
                  className="flex items-center justify-between rounded-lg bg-white p-3 border border-slate-200">
                  <span className="text-sm text-slate-800">
                    {u.filename} <span className="text-slate-400">({u.chars} chars)</span>
                  </span>
                  <button onClick={() => remove(u.id)}
                    className="text-sm text-red-600 hover:underline">Delete</button>
                </li>
              ))}
            </ul>

            <h2 className="mt-8 mb-3 text-lg font-semibold text-slate-900">
              Recent resumes
            </h2>
            {data.recent_versions.length === 0 ? (
              <p className="text-slate-500">No resumes generated yet.</p>
            ) : (
              <ul className="space-y-2">
                {data.recent_versions.map((v) => (
                  <li key={v.id} className="rounded-lg bg-white p-3 border border-slate-200">
                    {v.company} - {v.role}
                  </li>
                ))}
              </ul>
            )}
          </>
        )}
      </main>
    </div>
  )
}