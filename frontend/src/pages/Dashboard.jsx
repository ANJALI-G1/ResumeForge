import { useEffect, useState } from 'react'
import { api } from '../api'

function StatCard({ label, value }) {
  return (
    <div className="rounded-xl bg-white p-5 shadow-sm border border-slate-200">
      <p className="text-sm text-slate-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-slate-900">{value}</p>
    </div>
  )
}

export default function Dashboard({ go }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    api('/api/dashboard').then(setData).catch((e) => setError(e.message))
  }, [])

  if (error) return <div className="rounded-lg bg-red-50 p-4 text-red-700">Backend not reachable: {error}</div>
  if (!data) return <p className="text-slate-500">Loading...</p>

  return (
    <>
      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard label="Master Profile" value={data.profile_status} />
        <StatCard label="Uploaded resumes" value={data.uploads_count} />
        <StatCard label="Saved versions" value={data.versions_count} />
      </div>
      <div className="mt-6 flex gap-3">
        <button onClick={() => go('Upload')} className="rounded-lg bg-slate-900 px-4 py-2 text-sm text-white">Upload resume</button>
        <button onClick={() => go('Profile')} className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm">Open profile</button>
      </div>
      <h2 className="mt-8 mb-3 text-lg font-semibold text-slate-900">Recent resumes</h2>
      {data.recent_versions.length === 0 ? (
        <p className="text-slate-500">No resumes generated yet.</p>
      ) : (
        <ul className="space-y-2">
          {data.recent_versions.map((v) => (
            <li key={v.id} className="rounded-lg bg-white p-3 border border-slate-200">{v.company} - {v.role}</li>
          ))}
        </ul>
      )}
    </>
  )
}