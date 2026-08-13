/**
 * Registration.jsx — TikTok registration flow
 * Features:
 *  - Upload file (.txt/.csv/.xlsx) cho accounts VÀ proxies
 *  - Textarea fallback nếu muốn nhập tay
 *  - POST /api/start-registration với đúng format API
 */
import { useState, useRef } from 'react'
import { api } from '../api'
import {
  Terminal, Play, Upload, X, FileText,
  Loader2, ChevronDown, ChevronUp, Info,
} from 'lucide-react'

/* ── Parse file thành array of lines ── */
async function parseFile(file) {
  const text = await file.text()
  return text.split('\n').map(l => l.trim()).filter(Boolean)
}

/* ── Parse xlsx bằng SheetJS CDN ── */
async function parseXlsx(file) {
  if (!window.XLSX) {
    await new Promise((res, rej) => {
      const s = document.createElement('script')
      s.src = 'https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js'
      s.onload = res; s.onerror = rej
      document.head.appendChild(s)
    })
  }
  const buf   = await file.arrayBuffer()
  const wb    = window.XLSX.read(buf, { type: 'array' })
  const ws    = wb.Sheets[wb.SheetNames[0]]
  const rows  = window.XLSX.utils.sheet_to_json(ws, { header: 1 })
  return rows.map(r => r.filter(Boolean).join('|')).filter(Boolean)
}

/* ── Dropzone component ── */
function Dropzone({ label, lines, onLines, accept = '.txt,.csv' }) {
  const [drag, setDrag] = useState(false)
  const [file, setFile] = useState(null)
  const ref = useRef()

  const handleFile = async (f) => {
    setFile(f)
    try {
      const parsed = f.name.endsWith('.xlsx') ? await parseXlsx(f) : await parseFile(f)
      onLines(parsed)
    } catch (e) { alert('Lỗi đọc file: ' + e.message) }
  }

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <label className="text-sm font-medium text-[var(--text-primary)]">{label}</label>
        {lines.length > 0 && (
          <span className="text-xs text-blue-500 font-mono">{lines.length} dòng</span>
        )}
      </div>

      {/* Dropzone area */}
      <div
        className={`dropzone ${drag ? 'active' : ''} ${file ? 'border-blue-500/40 bg-blue-500/5' : ''}`}
        onDragOver={e => { e.preventDefault(); setDrag(true) }}
        onDragLeave={() => setDrag(false)}
        onDrop={e => { e.preventDefault(); setDrag(false); const f = e.dataTransfer.files[0]; if (f) handleFile(f) }}
        onClick={() => ref.current?.click()}
      >
        <input ref={ref} type="file" accept={accept} className="sr-only"
          onChange={e => { const f = e.target.files[0]; if (f) handleFile(f) }} />

        {file ? (
          <div className="flex items-center gap-3 w-full">
            <div className="w-10 h-10 rounded-lg bg-blue-500/10 flex items-center justify-center shrink-0">
              <FileText size={18} className="text-blue-500" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-[var(--text-primary)] truncate">{file.name}</p>
              <p className="text-xs text-[var(--text-muted)]">{lines.length} dòng đã đọc</p>
            </div>
            <button onClick={e => { e.stopPropagation(); setFile(null); onLines([]) }}
              className="btn-icon p-1.5 shrink-0">
              <X size={13} />
            </button>
          </div>
        ) : (
          <>
            <div className="w-10 h-10 rounded-full bg-[var(--bg-hover)] flex items-center justify-center">
              <Upload size={18} className="text-[var(--text-muted)]" />
            </div>
            <div className="text-center">
              <p className="text-sm text-[var(--text-secondary)]">Kéo thả hoặc <span className="text-blue-500">chọn file</span></p>
              <p className="text-xs text-[var(--text-muted)] mt-1">{accept}</p>
            </div>
          </>
        )}
      </div>

      {/* Textarea fallback */}
      <details className="group">
        <summary className="text-xs text-[var(--text-muted)] cursor-pointer hover:text-[var(--text-secondary)]
                            flex items-center gap-1 select-none list-none">
          <ChevronDown size={12} className="group-open:rotate-180 transition-transform" />
          Hoặc nhập tay
        </summary>
        <textarea
          className="input mt-2 h-24 resize-none font-mono text-xs"
          placeholder={label.includes('proxy') ? '171.252.44.123:49085:user:pass' : 'email@outlook.com.vn|matkhau'}
          value={lines.join('\n')}
          onChange={e => onLines(e.target.value.split('\n').map(l=>l.trim()).filter(Boolean))}
        />
      </details>
    </div>
  )
}

export default function Registration() {
  const [accLines, setAccLines]     = useState([])
  const [proxyLines, setProxyLines] = useState([])
  const [threads, setThreads]       = useState(1)
  const [sheetUrl, setSheetUrl]     = useState('')
  const [passFormat, setPassFormat] = useState('')
  const [autoLogin, setAutoLogin]   = useState(true)
  const [running, setRunning]       = useState(false)
  const [result, setResult]         = useState(null)

  /* ── Parse account lines → [{email, password, proxy}] ── */
  const buildAccounts = () =>
    accLines.map(line => {
      const parts = line.split('|')
      return { email: parts[0]?.trim(), password: parts[1]?.trim() || '', proxy: parts[2]?.trim() || '' }
    }).filter(a => a.email)

  const start = async () => {
    const accounts = buildAccounts()
    if (!accounts.length) return alert('Chưa có account nào')
    setRunning(true); setResult(null)
    try {
      const res = await api.startRegistration({
        accounts,
        proxies:     proxyLines.filter(Boolean),
        threads:     Number(threads),
        pass_format: passFormat,
        auto_login:  autoLogin,
        sheet_url:   sheetUrl,
      })
      setResult(res)
    } catch (e) {
      setResult({ success: false, message: e.message })
    } finally { setRunning(false) }
  }

  return (
    <div className="p-6 max-w-2xl animate-fade-up">
      <div className="mb-6">
        <h1 className="font-display font-bold text-xl text-[var(--text-primary)] flex items-center gap-2">
          <Terminal size={18} className="text-blue-500" />
          Đăng ký TikTok
        </h1>
        <p className="text-xs text-[var(--text-muted)] mt-1">
          Chạy flow đăng ký tự động qua AdsPower + Playwright
        </p>
      </div>

      <div className="space-y-5">
        {/* ── Accounts upload ── */}
        <div className="card p-5">
          <Dropzone
            label="📋 Danh sách Accounts"
            lines={accLines}
            onLines={setAccLines}
            accept=".txt,.csv,.xlsx"
          />
          <p className="mt-2 text-xs text-[var(--text-muted)] flex items-center gap-1">
            <Info size={11} />
            Mỗi dòng: <code className="font-mono text-blue-400 ml-1">email|password</code>
            <span className="ml-1">hoặc</span>
            <code className="font-mono text-blue-400 ml-1">email|password|proxy</code>
          </p>
        </div>

        {/* ── Proxies upload ── */}
        <div className="card p-5">
          <Dropzone
            label="🌐 Danh sách Proxies (tùy chọn)"
            lines={proxyLines}
            onLines={setProxyLines}
            accept=".txt,.csv"
          />
          <p className="mt-2 text-xs text-[var(--text-muted)] flex items-center gap-1">
            <Info size={11} />
            Format: <code className="font-mono text-blue-400 ml-1">host:port:user:pass</code>
            <span className="ml-1">hoặc</span>
            <code className="font-mono text-blue-400 ml-1">socks5://user:pass@host:port</code>
          </p>
        </div>

        {/* ── Config ── */}
        <div className="card p-5 grid grid-cols-2 gap-4">
          <div className="space-y-1.5">
            <label className="text-xs font-medium text-[var(--text-secondary)]">Threads</label>
            <input type="number" min={1} max={10} value={threads}
              onChange={e => setThreads(e.target.value)} className="input" />
          </div>
          <div className="space-y-1.5">
            <label className="text-xs font-medium text-[var(--text-secondary)]">Pass Format</label>
            <input className="input font-mono text-xs"
              placeholder="VD: Abc@12345 (để trống = random)"
              value={passFormat} onChange={e => setPassFormat(e.target.value)} />
          </div>
          <div className="col-span-2 space-y-1.5">
            <label className="text-xs font-medium text-[var(--text-secondary)]">
              Google Sheets URL <span className="text-[var(--text-muted)] font-normal">(tùy chọn)</span>
            </label>
            <input className="input font-mono text-xs"
              placeholder="https://docs.google.com/spreadsheets/d/..."
              value={sheetUrl} onChange={e => setSheetUrl(e.target.value)} />
          </div>
          <div className="col-span-2 flex items-center gap-3">
            <label className="flex items-center gap-2 cursor-pointer">
              <div
                onClick={() => setAutoLogin(v => !v)}
                className={`w-9 h-5 rounded-full transition-colors relative cursor-pointer
                  ${autoLogin ? 'bg-blue-600' : 'bg-[var(--bg-border)]'}`}>
                <span className={`absolute top-0.5 w-4 h-4 rounded-full bg-white shadow
                  transition-transform ${autoLogin ? 'translate-x-4' : 'translate-x-0.5'}`} />
              </div>
              <span className="text-sm text-[var(--text-secondary)]">Auto login sau khi reg</span>
            </label>
          </div>
        </div>

        {/* ── Submit ── */}
        <button onClick={start} disabled={running || !accLines.length}
          className="btn-primary w-full justify-center py-3 text-base">
          {running
            ? <><Loader2 size={15} className="animate-spin" /> Đang chạy...</>
            : <><Play size={15} /> Bắt đầu đăng ký ({accLines.length} accounts)</>}
        </button>

        {/* ── Result ── */}
        {result && (
          <div className={`card p-4 text-sm border-l-4 relative
            ${result.success ? 'border-l-accent-green' : 'border-l-red-500'}`}>
            <button onClick={() => setResult(null)}
              className="absolute top-3 right-3 text-[var(--text-muted)] hover:text-[var(--text-primary)]">
              <X size={13} />
            </button>
            <p className={`font-medium mb-1 ${result.success ? 'text-accent-green' : 'text-red-400'}`}>
              {result.success ? '✅ Đã gửi' : '❌ Lỗi'}
            </p>
            <p className="text-[var(--text-secondary)] text-xs leading-relaxed">
              {result.message}
            </p>
            {running && (
              <p className="text-xs text-blue-400 mt-2 flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-blue-400 animate-pulse" />
                Xem Live Log bên dưới để theo dõi tiến trình
              </p>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
