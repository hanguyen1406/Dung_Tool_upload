import { useState } from 'react'
import { BrowserRouter, Routes, Route, useNavigate } from 'react-router-dom'
import Sidebar from './components/Sidebar'

// ── Upload tool pages ──────────────────────────────────────────────────────────
import UploadDashboard from './pages/upload/Dashboard'
import UploadAccounts  from './pages/upload/Accounts'
import UploadDevices   from './pages/upload/Devices'
import UploadSettings  from './pages/upload/Settings'
import UploadTikTokIds from './pages/upload/TikTokIds'

// ── Browser tool pages — thêm import của bạn vào đây ─────────────────────────
// import Dashboard   from './pages/Dashboard'
// import Accounts    from './pages/Accounts'
// import Warmup      from './pages/Warmup'
// ... etc

function AppInner({ dark, toggleDark }) {
  const [mode, setMode] = useState('browser')
  const navigate        = useNavigate()

  const handleSwitchMode = (newMode) => {
    setMode(newMode)
    navigate(newMode === 'upload' ? '/upload' : '/')
  }

  return (
    <div className="flex h-screen overflow-hidden bg-[var(--bg-base)] text-[var(--text-primary)]">
      <Sidebar
        dark={dark}
        toggleDark={toggleDark}
        mode={mode}
        onSwitchMode={handleSwitchMode}
      />

      <main className="flex-1 overflow-y-auto">
        <Routes>
          {/* ── Browser tool routes — thêm route của bạn vào đây ── */}
          {/* <Route path="/"            element={<Dashboard />} /> */}
          {/* <Route path="/accounts"    element={<Accounts />} /> */}
          {/* <Route path="/warmup"      element={<Warmup />} /> */}
          {/* ... etc */}

          {/* ── Upload tool routes ── */}
          <Route path="/upload"          element={<UploadDashboard />} />
          <Route path="/upload/accounts" element={<UploadAccounts />}  />
          <Route path="/upload/devices"  element={<UploadDevices />}   />
          <Route path="/upload/settings" element={<UploadSettings />}  />
          <Route path="/upload/ids"      element={<UploadTikTokIds />} />
        </Routes>
      </main>
    </div>
  )
}

export default function App() {
  const [dark, setDark] = useState(true)

  return (
    <div className={dark ? 'dark' : ''}>
      <BrowserRouter>
        <AppInner dark={dark} toggleDark={() => setDark(d => !d)} />
      </BrowserRouter>
    </div>
  )
}