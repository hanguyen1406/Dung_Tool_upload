/**
 * Accounts.jsx — TikTok accounts table
 * Features:
 *  - Multi-select + Login (POST /api/accounts/login per email)
 *  - Export CSV / Google Sheets modal (POST /api/accounts/export + /export-to-sheets)
 *  - Sort, search, pagination
 */
import { useState, useEffect, useMemo } from 'react'
import { api } from '../api'
import { usePolling } from '../hooks/usePolling'
import StatusBadge from '../components/StatusBadge'
import ProxyExhaustedModal from '../components/ProxyExhaustedModal'
import ProxyExpiredModal from '../components/ProxyExpiredModal'
import { useProxyCheck } from '../hooks/useProxyCheck'
import {
  Search, RefreshCw, Download, LogIn, Upload,
  ChevronUp, ChevronDown, X, FileSpreadsheet,
  Loader2, CheckSquare, Square, Minus,
} from 'lucide-react'

const ALL_COLS = [
  { key: 'email',          label: 'Email',      mono: true  },
  { key: 'nickname',       label: 'Nickname',   mono: false },
  { key: 'tiktok_pass',    label: 'TK Pass',    mono: true  },
  { key: 'ads_profile_id', label: 'Profile ID', mono: true  },
  { key: 'status',         label: 'Status',     mono: false },
  { key: 'warmup_day',     label: 'Warmup',     mono: false },
  { key: 'proxy',          label: 'Proxy',      mono: true  },
]

const EXPORT_COLS = [
  { key: 'email',       label: 'Email'       },
  { key: 'username',    label: 'Username/Nick' },
  { key: 'tiktok_pass', label: 'TikTok Pass' },
  { key: 'status',      label: 'Status'      },
  { key: 'tiktok_link', label: 'TikTok Link' },
  { key: 'proxy',       label: 'Proxy'       },
  { key: 'ads_profile_id', label: 'Profile ID' },
]

export default function Accounts() {
  const [accounts, setAccounts]     = useState([])
  const [loading, setLoading]       = useState(true)
  const [search, setSearch]         = useState('')
  const [sort, setSort]             = useState({ key: 'status', dir: 'asc' })
  const [page, setPage]             = useState(1)
  const [selected, setSelected]     = useState(new Set())
  const [loginLoading, setLoginLoading] = useState(false)
  const [loginProgress, setLoginProgress] = useState({ done: 0, total: 0 })
  const [proxyModal, setProxyModal]         = useState(null)  // {email} or null

  // Proxy expiry check hook — dùng trước Login và Warmup
  const { checkProxy, proxyModal: expiredModal, closeModal: closeExpiredModal } = useProxyCheck()

  // Modal states
  const [showImport, setShowImport]   = useState(false)
  const [showExport, setShowExport]   = useState(false)
  const [importText, setImportText]   = useState('')
  const [importFile, setImportFile]   = useState(null)
  const [exportCols, setExportCols]   = useState(['email','username','tiktok_pass','status'])
  const [sheetUrl, setSheetUrl]       = useState('')
  const [exporting, setExporting]     = useState(false)
  const PER_PAGE = 25

  const load = async () => {
    try {
      const data = await api.getAccounts()
      setAccounts(Array.isArray(data) ? data : (data?.accounts || []))
    } catch (_) {} finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])
  usePolling(load, 8000)

  const filtered = useMemo(() => {
    let rows = accounts
    if (search) {
      const q = search.toLowerCase()
      rows = rows.filter(a =>
        (a.email||'').toLowerCase().includes(q) ||
        (a.nickname||a.uid||'').toLowerCase().includes(q) ||
        (a.status||'').toLowerCase().includes(q)
      )
    }
    return [...rows].sort((a, b) => {
      const av = a[sort.key] ?? '', bv = b[sort.key] ?? ''
      return sort.dir === 'asc'
        ? String(av).localeCompare(String(bv), undefined, { numeric: true })
        : String(bv).localeCompare(String(av), undefined, { numeric: true })
    })
  }, [accounts, search, sort])

  const pages    = Math.max(1, Math.ceil(filtered.length / PER_PAGE))
  const pageRows = filtered.slice((page - 1) * PER_PAGE, page * PER_PAGE)

  // Selection helpers
  const allOnPageSel = pageRows.length > 0 && pageRows.every(r => selected.has(r.email))
  const someOnPageSel = pageRows.some(r => selected.has(r.email))
  const toggleAll = () => {
    const next = new Set(selected)
    if (allOnPageSel) pageRows.forEach(r => next.delete(r.email))
    else              pageRows.forEach(r => next.add(r.email))
    setSelected(next)
  }
  const toggle = (email) => {
    const next = new Set(selected)
    next.has(email) ? next.delete(email) : next.add(email)
    setSelected(next)
  }

  // Sort toggle
  const toggleSort = (key) =>
    setSort(s => s.key === key ? { key, dir: s.dir === 'asc' ? 'desc' : 'asc' } : { key, dir: 'asc' })

  // ── Login (multi-select) ─────────────────────────────────
  const doLogin = async (emailList = null) => {
    const emails = emailList || (selected.size > 0 ? [...selected] : [])
    if (!emails.length) return alert('Chưa chọn account nào')
    setLoginLoading(true)
    setLoginProgress({ done: 0, total: emails.length })

    for (let i = 0; i < emails.length; i++) {
      const email = emails[i]

      // ── Kiểm tra proxy trước khi login ──
      // onRetry = () => doLogin([email]) → sau khi update proxy sẽ login lại đúng email này
      const proxyOk = await checkProxy(email, () => doLogin([email]))
      if (!proxyOk) {
        setLoginLoading(false)
        return  // ProxyExpiredModal đang hiện, onRetry sẽ tự retry
      }

      try {
        const r = await fetch('/api/accounts/login', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email }),
        })
        const data = await r.json()

        // Hết proxy → hiện modal, dừng loop
        if (r.status === 503 || data.error_type === 'proxy_exhausted') {
          setProxyModal({ email })
          setLoginLoading(false)
          return
        }
      } catch (_) {}

      setLoginProgress({ done: i + 1, total: emails.length })
      if (i < emails.length - 1) await new Promise(r => setTimeout(r, 500))
    }
    setLoginLoading(false)
  }

  // Retry sau khi user nạp proxy mới
  const retryLoginAfterProxy = (email) => doLogin([email])

  // ── Import ───────────────────────────────────────────────
  const parseFileContent = async (file) => {
    const text = await file.text()
    setImportText(text)
  }

  const doImport = async () => {
    const content = importText.trim()
    if (!content) return alert('Chưa có dữ liệu')
    try {
      const r = await api.importAccounts({ content })
      alert(`✅ Import ${r.count} accounts`)
      setShowImport(false); setImportText(''); setImportFile(null); load()
    } catch (e) { alert('Lỗi: ' + e.message) }
  }

  // ── Export ───────────────────────────────────────────────
  const getExportPayload = () => ({
    scope:        selected.size ? 'selected' : 'all',
    selected_ids: [...selected],
    columns:      exportCols,
  })

  const doExportCSV = async () => {
    setExporting(true)
    try {
      const data = await api.exportAccounts(getExportPayload())
      if (!data.rows?.length) return alert('Không có dữ liệu')
      const csv = [
        data.columns.join(','),
        ...data.rows.map(r => data.columns.map(c => `"${(r[c]||'').replace(/"/g,'""')}"`).join(','))
      ].join('\n')
      const a = document.createElement('a')
      a.href = URL.createObjectURL(new Blob(['\uFEFF'+csv], { type: 'text/csv;charset=utf-8' }))
      a.download = `accounts_${new Date().toISOString().slice(0,10)}.csv`
      a.click()
    } catch (e) { alert('Lỗi: ' + e.message) }
    finally { setExporting(false) }
  }

  const doExportSheets = async () => {
    if (!sheetUrl.includes('spreadsheets')) return alert('URL Google Sheets không hợp lệ')
    setExporting(true)
    try {
      const payload = getExportPayload()
      // Lấy data trước, rồi push lên Sheets
      const data = await api.exportAccounts(payload)
      await api.exportToSheets({ sheet_url: sheetUrl, columns: exportCols, rows: data.rows })
      alert(`✅ Đã sync ${data.rows?.length} rows lên Google Sheets`)
      setShowExport(false)
    } catch (e) { alert('Lỗi: ' + e.message) }
    finally { setExporting(false) }
  }

  const toggleExportCol = (key) =>
    setExportCols(prev => prev.includes(key) ? prev.filter(k => k !== key) : [...prev, key])

  // ── Proxy display ────────────────────────────────────────
  const fmtProxy = (proxy) => {
    if (!proxy) return '—'
    if (typeof proxy === 'string') {
      try { proxy = JSON.parse(proxy) } catch { return proxy }
    }
    return proxy?.server || proxy?.raw || '—'
  }

  return (
    <div className="flex flex-col h-full animate-fade-up">
      {/* ── Header ── */}
      <div className="page-header">
        <div>
          <h1 className="font-display font-bold text-lg text-[var(--text-primary)]">
            TikTok Accounts
          </h1>
          <p className="text-xs text-[var(--text-muted)] mt-0.5">
            {filtered.length} / {accounts.length} accounts
            {selected.size > 0 && (
              <span className="ml-2 text-blue-500 font-medium">
                · {selected.size} đã chọn
              </span>
            )}
          </p>
        </div>
        <div className="flex items-center gap-2 flex-wrap justify-end">
          <button onClick={load} className="btn-icon" title="Refresh">
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
          </button>
          {/* Login multi-select */}
          <button
            onClick={() => doLogin()}
            disabled={loginLoading || selected.size === 0}
            className="btn-secondary text-blue-500 border-blue-500/30 hover:bg-blue-500/10"
          >
            {loginLoading ? (
              <><Loader2 size={13} className="animate-spin" />
               {loginProgress.done}/{loginProgress.total}</>
            ) : (
              <><LogIn size={13} />
               Login{selected.size > 0 ? ` (${selected.size})` : ''}</>
            )}
          </button>
          <button onClick={() => setShowImport(true)} className="btn-secondary">
            <Upload size={13} /> Import
          </button>
          <button onClick={() => setShowExport(true)} className="btn-primary">
            <Download size={13} />
            Export{selected.size > 0 ? ` (${selected.size})` : ''}
          </button>
        </div>
      </div>

      {/* ── Search ── */}
      <div className="px-6 py-3 border-b border-[var(--bg-border)] bg-[var(--bg-surface)]">
        <div className="relative max-w-md">
          <Search size={13} className="absolute left-3 top-1/2 -translate-y-1/2 text-[var(--text-muted)]" />
          <input
            className="input pl-8 py-1.5 text-xs"
            placeholder="Tìm email, nickname, status..."
            value={search}
            onChange={e => { setSearch(e.target.value); setPage(1) }}
          />
          {search && (
            <button onClick={() => setSearch('')}
              className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[var(--text-muted)] hover:text-[var(--text-primary)]">
              <X size={12} />
            </button>
          )}
        </div>
      </div>

      {/* ── Table ── */}
      <div className="flex-1 overflow-auto">
        <table className="w-full text-sm">
          <thead className="sticky top-0 bg-[var(--bg-surface)] border-b border-[var(--bg-border)] z-10">
            <tr>
              {/* Checkbox header */}
              <th className="px-4 py-3 w-10">
                <button onClick={toggleAll} className="text-[var(--text-muted)] hover:text-blue-500 transition-colors">
                  {allOnPageSel ? <CheckSquare size={14} className="text-blue-500" /> :
                   someOnPageSel ? <Minus size={14} /> : <Square size={14} />}
                </button>
              </th>
              {ALL_COLS.map(col => (
                <th key={col.key}
                  className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider
                             text-[var(--text-muted)] cursor-pointer hover:text-[var(--text-primary)]
                             select-none transition-colors"
                  onClick={() => toggleSort(col.key)}
                >
                  <span className="flex items-center gap-1">
                    {col.label}
                    {sort.key === col.key && (
                      sort.dir === 'asc'
                        ? <ChevronUp size={11} className="text-blue-500" />
                        : <ChevronDown size={11} className="text-blue-500" />
                    )}
                  </span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--bg-border)]">
            {pageRows.length === 0 ? (
              <tr><td colSpan={ALL_COLS.length + 1}
                className="px-6 py-16 text-center text-[var(--text-muted)] text-sm">
                {loading
                  ? <span className="flex items-center justify-center gap-2">
                      <Loader2 size={14} className="animate-spin" /> Đang tải...
                    </span>
                  : 'Không có dữ liệu'}
              </td></tr>
            ) : pageRows.map(acc => (
              <tr key={acc.email || acc.id || idx}
                onClick={() => toggle(acc.email)}
                className={`table-row-hover cursor-pointer transition-colors
                  ${selected.has(acc.email) ? 'bg-blue-500/5 border-l-2 border-l-blue-500' : ''}`}
              >
                <td className="px-4 py-3">
                  {selected.has(acc.email)
                    ? <CheckSquare size={14} className="text-blue-500" />
                    : <Square size={14} className="text-[var(--text-muted)]" />}
                </td>
                <td className="px-4 py-3">
                  <span className="font-mono text-xs text-[var(--text-primary)] hover:text-blue-400 transition-colors">
                    {acc.email}
                  </span>
                </td>
                <td className="px-4 py-3 text-[var(--text-secondary)] text-xs">
                  {acc.nickname || acc.uid || '—'}
                </td>
                <td className="px-4 py-3 font-mono text-xs text-[var(--text-muted)]">
                  {acc.tiktok_pass ? '••••••••' : '—'}
                </td>
                <td className="px-4 py-3 font-mono text-xs text-[var(--text-muted)]">
                  {acc.ads_profile_id || '—'}
                </td>
                <td className="px-4 py-3"><StatusBadge status={acc.status} /></td>
                <td className="px-4 py-3">
                  {acc.warmup_day > 0 ? (
                    <div className="flex items-center gap-2">
                      <div className="flex gap-0.5">
                        {[1,2,3].map(d => (
                          <div key={d} className={`w-6 h-1.5 rounded-full transition-colors
                            ${d <= (acc.warmup_day||0)
                              ? 'bg-blue-500' : 'bg-[var(--bg-border)]'}`} />
                        ))}
                      </div>
                      <span className="text-xs text-[var(--text-muted)] font-mono">D{acc.warmup_day}</span>
                    </div>
                  ) : <span className="text-[var(--text-muted)] text-xs">—</span>}
                </td>
                <td className="px-4 py-3 font-mono text-xs text-[var(--text-muted)] max-w-[150px] truncate">
                  {fmtProxy(acc.proxy)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* ── Pagination ── */}
      {pages > 1 && (
        <div className="px-6 py-3 border-t border-[var(--bg-border)] flex items-center gap-3
                        text-xs text-[var(--text-muted)] bg-[var(--bg-surface)]">
          <span>{filtered.length} kết quả</span>
          <div className="ml-auto flex items-center gap-1">
            <button onClick={() => setPage(p => Math.max(1, p-1))} disabled={page<=1}
              className="btn-icon px-2.5 py-1.5 text-sm disabled:opacity-30">‹</button>
            {Array.from({ length: Math.min(pages, 7) }, (_, i) => i + 1).map(p => (
              <button key={p} onClick={() => setPage(p)}
                className={`w-8 h-8 rounded-lg text-xs font-medium transition-all
                  ${p === page
                    ? 'bg-blue-600 text-white shadow-md shadow-blue-600/30'
                    : 'hover:bg-[var(--bg-hover)] text-[var(--text-secondary)]'}`}>
                {p}
              </button>
            ))}
            <button onClick={() => setPage(p => Math.min(pages, p+1))} disabled={page>=pages}
              className="btn-icon px-2.5 py-1.5 text-sm disabled:opacity-30">›</button>
          </div>
        </div>
      )}

      {/* ══════ Import Modal ══════ */}
      {showImport && (
        <Modal title="Import Accounts" onClose={() => { setShowImport(false); setImportText(''); setImportFile(null) }}>
          <p className="text-xs text-[var(--text-muted)] mb-3">
            Format mỗi dòng: <code className="bg-[var(--bg-hover)] px-1.5 py-0.5 rounded font-mono text-blue-400">
              email|password
            </code>
          </p>
          {/* Dropzone */}
          <label className={`dropzone mb-3 ${importFile ? 'border-blue-500 bg-blue-500/5' : ''}`}>
            <input type="file" accept=".txt,.csv" className="sr-only"
              onChange={e => { const f = e.target.files[0]; if (f) { setImportFile(f); parseFileContent(f) } }} />
            {importFile ? (
              <>
                <div className="w-10 h-10 rounded-full bg-blue-500/10 flex items-center justify-center">
                  <Upload size={18} className="text-blue-500" />
                </div>
                <span className="text-sm font-medium text-[var(--text-primary)]">{importFile.name}</span>
                <span className="text-xs text-[var(--text-muted)]">
                  {importText.trim().split('\n').filter(Boolean).length} dòng
                </span>
              </>
            ) : (
              <>
                <div className="w-10 h-10 rounded-full bg-[var(--bg-hover)] flex items-center justify-center">
                  <Upload size={18} className="text-[var(--text-muted)]" />
                </div>
                <span className="text-sm text-[var(--text-secondary)]">
                  Kéo thả file hoặc click để chọn
                </span>
                <span className="text-xs text-[var(--text-muted)]">.txt, .csv</span>
              </>
            )}
          </label>
          <p className="text-xs text-[var(--text-muted)] mb-1">Hoặc nhập thủ công:</p>
          <textarea
            className="input h-32 resize-none font-mono text-xs mb-4"
            placeholder={"abc@outlook.com.vn|matkhau123\ndef@outlook.com.vn|matkhau456"}
            value={importText}
            onChange={e => setImportText(e.target.value)}
          />
          <div className="flex justify-end gap-2">
            <button onClick={() => { setShowImport(false); setImportText(''); setImportFile(null) }}
              className="btn-secondary">Hủy</button>
            <button onClick={doImport} className="btn-primary">
              <Upload size={13} /> Import
            </button>
          </div>
        </Modal>
      )}

      {/* ══════ Export Modal ══════ */}
      {showExport && (
        <Modal title="Xuất dữ liệu" onClose={() => setShowExport(false)} wide>
          {/* Scope info */}
          <div className="mb-4 px-3 py-2 rounded-lg bg-blue-500/5 border border-blue-500/20 text-xs
                          text-blue-400 flex items-center gap-2">
            <FileSpreadsheet size={13} />
            {selected.size > 0
              ? `Xuất ${selected.size} accounts đã chọn`
              : `Xuất tất cả ${accounts.length} accounts`}
          </div>

          {/* Column selector */}
          <p className="text-xs font-medium text-[var(--text-secondary)] mb-2">Chọn cột xuất:</p>
          <div className="grid grid-cols-2 gap-2 mb-4">
            {EXPORT_COLS.map(col => (
              <label key={col.key}
                className={`flex items-center gap-2 px-3 py-2 rounded-lg border cursor-pointer
                  transition-all text-sm
                  ${exportCols.includes(col.key)
                    ? 'border-blue-500/40 bg-blue-500/5 text-blue-400'
                    : 'border-[var(--bg-border)] text-[var(--text-muted)] hover:border-blue-500/20'}`}>
                <input type="checkbox" className="accent-blue-500"
                  checked={exportCols.includes(col.key)}
                  onChange={() => toggleExportCol(col.key)} />
                {col.label}
              </label>
            ))}
          </div>

          {/* Google Sheets URL */}
          <p className="text-xs font-medium text-[var(--text-secondary)] mb-1.5">
            Google Sheets URL <span className="text-[var(--text-muted)] font-normal">(để trống nếu chỉ xuất CSV)</span>
          </p>
          <input
            className="input font-mono text-xs mb-4"
            placeholder="https://docs.google.com/spreadsheets/d/..."
            value={sheetUrl}
            onChange={e => setSheetUrl(e.target.value)}
          />

          {/* Actions */}
          <div className="flex justify-end gap-2">
            <button onClick={() => setShowExport(false)} className="btn-secondary">Hủy</button>
            <button onClick={doExportCSV} disabled={exporting} className="btn-secondary text-accent-green">
              {exporting ? <Loader2 size={13} className="animate-spin" /> : <Download size={13} />}
              Xuất CSV
            </button>
            <button onClick={doExportSheets} disabled={exporting || !sheetUrl} className="btn-primary">
              {exporting ? <Loader2 size={13} className="animate-spin" /> : <FileSpreadsheet size={13} />}
              Sync Sheets
            </button>
          </div>
        </Modal>
      )}

      {/* ══════ Proxy Expired Modal (hết hạn theo ngày / dead) ══════ */}
      {expiredModal && (
        <ProxyExpiredModal
          email={expiredModal.email}
          proxy={expiredModal.proxy}
          reason={expiredModal.reason}
          message={expiredModal.message}
          onRetry={expiredModal.onRetry}
          onClose={closeExpiredModal}
        />
      )}

      {/* ══════ Proxy Exhausted Modal ══════ */}
      {proxyModal && (
        <ProxyExhaustedModal
          email={proxyModal.email}
          onRetry={retryLoginAfterProxy}
          onClose={() => setProxyModal(null)}
        />
      )}
    </div>
  )
}

/* ── Reusable Modal ── */
function Modal({ title, onClose, children, wide }) {
  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4"
      onClick={e => e.target === e.currentTarget && onClose()}>
      <div className={`card animate-fade-up w-full ${wide ? 'max-w-lg' : 'max-w-md'}
                       shadow-2xl shadow-black/40`}>
        <div className="flex items-center justify-between px-5 py-4 border-b border-[var(--bg-border)]">
          <h2 className="font-display font-semibold text-[var(--text-primary)]">{title}</h2>
          <button onClick={onClose} className="btn-icon p-1.5"><X size={15} /></button>
        </div>
        <div className="p-5">{children}</div>
      </div>
    </div>
  )
}