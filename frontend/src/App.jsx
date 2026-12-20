import { useState } from 'react'
import Dashboard from './pages/Dashboard'
import Upload from './pages/Upload'
import Profile from './pages/Profile'
import Analyze from './pages/Analyze'
import Versions from './pages/Versions'

const TABS = ['Dashboard', 'Upload', 'Profile', 'Analyze', 'Versions']

export default function App() {
  const [tab, setTab] = useState('Dashboard')
  return (
    <div className="min-h-screen bg-slate-50">
      <header className="bg-white border-b border-slate-200">
        <div className="mx-auto max-w-5xl px-6 pt-4">
          <h1 className="text-xl font-bold text-slate-900">ResumeForge</h1>
          <p className="text-sm text-slate-500">One master profile. Every opportunity.</p>
          <nav className="mt-3 flex gap-1">
            {TABS.map((t) => (
              <button key={t} onClick={() => setTab(t)}
                className={`px-4 py-2 text-sm border-b-2 ${
                  tab === t ? 'border-slate-900 font-semibold text-slate-900'
                            : 'border-transparent text-slate-500 hover:text-slate-800'}`}>
                {t}
              </button>
            ))}
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-6 py-8">
        {tab === 'Dashboard' && <Dashboard go={setTab} />}
        {tab === 'Upload' && <Upload go={setTab} />}
        {tab === 'Profile' && <Profile />}
        {tab === 'Analyze' && <Analyze go={setTab} />}
        {tab === 'Versions' && <Versions />}
      </main>
    </div>
  )
}