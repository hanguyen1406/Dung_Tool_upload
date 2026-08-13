/**
 * WarmupTool.jsx — TikTok (& FB sau này) Warmup Tool
 *
 * Features:
 *  - Lấy accounts status='success' có tiktok_pass từ DB
 *  - Multi-select, search, sort
 *  - Chạy warmup TikTok qua POST /api/warmup/tiktok
 *  - Progress bar tracking qua /api/history polling
 *  - Config: số video, số luồng concurrent
 *  - Extendable: thêm platform (FB...) dễ dàng qua PLATFORMS config
 */
import { useState, useEffect, useMemo, useCallback } from 'react'
import { usePolling } from '../hooks/usePolling'
import StatusBadge from '../components/StatusBadge'
import {
  Flame, RefreshCw, Search, X, Play, Square,
  CheckSquare, Minus, Loader2, ChevronDown, ChevronUp,
  Zap, Clock, CheckCircle, XCircle, Users, Video,
  Settings2, Info, StopCircle, TrendingUp,
} from 'lucide-react'

// ══════════════════════════════════════════════════════════
// PLATFORM CONFIG — Thêm platform mới ở đây
// ══════════════════════════════════════════════════════════
const PLATFORMS = [
  {
    key:        'tiktok',
    label:      'TikTok',
    emoji:      '🎵',
    endpoint:   '/api/warmup/tiktok',
    historyKey: 'TikTok Warmup',
    color:      'text-pink-400',
    bg:         'bg-pink-500/10',
    border:     'border-pink-500/30',
    activeBg:   'bg-pink-600',
  },
  // Thêm Facebook sau:
  // {
  //   key:      'facebook',
  //   label:    'Facebook',
  //   emoji:    '📘',
  //   endpoint: '/api/warmup/facebook',
  //   historyKey: 'FB Warmup',
  //   color:    'text-blue-400',
  //   bg:       'bg-blue-500/10',
  //   border:   'border-blue-500/30',
  //   activeBg: 'bg-[#1877F2]',
  // },
]

// ══════════════════════════════════════════════════════════
// SUB-COMPONENTS
// ══════════════════════════════════════════════════════════

/** Thanh tiến trình có label */
function ProgressBar({ current, total, label, color = 'from-blue-600 to-blue-400' }) {
  const pct = total > 0 ? Math.round((current / total) * 100) : 0
  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between text-xs">
        <span className="text-[var(--text-secondary)] flex items-center gap-1.5">
          <Loader2 size={11} className="animate-spin text-blue-400" />
          {label}
        </span>
        <span className="font-mono text-blue-400 tabular-nums">{current}/{total} ({pct}%)</span>
      </div>
      <div className="h-1.5 bg-[var(--bg-border)] rounded-full overflow-hidden">
        <div
          className={`h-full bg-gradient-to-r ${color} rounded-full transition-all duration-500`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  )
}

/** Stat card nhỏ */
function MiniStat({ icon: Icon, value, label, color }) {
  return (
    <div className="card px-4 py-3 flex items-center gap-3">
      <Icon size={15} className={color} />
      <div>
        <p className={`text-lg font-display font-bold tabular-nums ${color}`}>{value}</p>
        <p className="text-[10px] text-[var(--text-muted)]">{label}</p>
      </div>
    </div>
  )
}

/** Badge trạng thái warmup của session */
function SessionBadge({ state }) {
  if (state === 'running')
    return <span className="badge badge-info flex items-center gap-1"><Loader2 size={9} className="animate-spin" /> Running</span>
  if (state === 'done')
    return <span className="badge badge-success">✓ Done</span>
  if (state === 'failed')
    return <span className="badge badge-error">✕ Failed</span>
  return null
}

/** Config panel */
function ConfigPanel({ config, onChange }) {
  return (
    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
      <div className="space-y-1.5">
        <label className="text-xs font-medium text-[var(--text-secondary)] flex items-center gap-1">
          <Video size={11} /> Số video / session
        </label>
        <input
          type="number" min={5} max={50} step={5}
          className="input text-sm"
          value={config.videos}
          onChange={e => onChange('videos', Number(e.target.value))}
        />
      </div>
      <div className="space-y-1.5">
        <label className="text-xs font-medium text-[var(--text-secondary)] flex items-center gap-1">
          <Zap size={11} /> Concurrent
        </label>
        <input
          type="number" min={1} max={5}
          className="input text-sm"
          value={config.concurrent}
          onChange={e => onChange('concurrent', Number(e.target.value))}
        />
      </div>
      <div className="space-y-1.5">
        <label className="text-xs font-medium text-[var(--text-secondary)] flex items-center gap-1">
          <Clock size={11} /> Thời gian tối thiểu
        </label>
        <select
          className="input text-sm"
          value={config.min_duration}
          onChange={e => onChange('min_duration', Number(e.target.value))}
        >
          <option value={600}>10 phút</option>
          <option value={900}>15 phút</option>
          <option value={1200}>20 phút</option>
          <option value={1800}>30 phút</option>
        </select>
      </div>
      <div className="space-y-1.5">
        <label className="text-xs font-medium text-[var(--text-secondary)] flex items-center gap-1">
          <TrendingUp size={11} /> Xác suất Like
        </label>
        <select
          className="input text-sm"
          value={config.like_rate}
          onChange={e => onChange('like_rate', Number(e.target.value))}
        >
          <option value={0.10}>10%</option>
          <option value={0.20}>20% (mặc định)</option>
          <option value={0.30}>30%</option>
        </select>
      </div>
    </div>
  )
}

// ══════════════════════════════════════════════════════════
// MAIN COMPONENT
// ══════════════════════════════════════════════════════════

export default function WarmupTool() {
  // ── Data ──────────────────────────────────────────────
  const [accounts, setAccounts]   = useState([])
  const [loading, setLoading]     = useState(true)
  const [search, setSearch]       = useState('')
  const [sort, setSort]           = useState({ key: 'warmup_day', dir: 'desc' })
  const [statusFilter, setStatusFilter] = useState('all')

  // ── Selection ─────────────────────────────────────────
  const [selected, setSelected]   = useState(new Set())

  // ── Config ────────────────────────────────────────────
  const [showConfig, setShowConfig] = useState(false)
  const [config, setConfig]         = useState({
    videos:       20,
    concurrent:   2,
    min_duration: 600,    // giây
    like_rate:    0.20,
  })
  const updateConfig = (k, v) => setConfig(p => ({ ...p, [k]: v }))

  // ── Run state per platform ────────────────────────────
  const initRun = () => ({ active: false, done: 0, total: 0, msg: '', state: null })
  const [runs, setRuns] = useState(
    Object.fromEntries(PLATFORMS.map(p => [p.key, initRun()]))
  )
  const setRun = (platform, patch) =>
    setRuns(prev => ({
      ...prev,
      [platform]: typeof patch === 'function'
        ? patch(prev[platform])
        : { ...prev[platform], ...patch },
    }))

  // ── Load accounts ─────────────────────────────────────
  const load = useCallback(async () => {
    try {
      const r    = await fetch('/api/accounts')
      const data = await r.json()
      const all  = Array.isArray(data) ? data : (data?.accounts || [])
      // Chỉ lấy accounts đã có TikTok (status=success) và có tiktok_pass
      // Chỉ lấy accounts đã đăng nhập thành công (logged_in)
      // Không cho warmup với nick chưa login
      const eligible = all.filter(a =>
        a.tiktok_pass && (a.status || '').toLowerCase() === 'logged_in'
      )
      setAccounts(eligible)
    } catch (_) {} finally { setLoading(false) }
  }, [])

  useEffect(() => { load() }, [load])
  usePolling(load, 10000)

  // ── Filter + Sort ─────────────────────────────────────
  const filtered = useMemo(() => {
    let rows = accounts

    if (statusFilter !== 'all') {
      if (statusFilter === 'warmed')   rows = rows.filter(a => (a.warmup_day || 0) >= 3)
      if (statusFilter === 'unwarmed') rows = rows.filter(a => (a.warmup_day || 0) === 0)
      if (statusFilter === 'warming')  rows = rows.filter(a => {
        const d = a.warmup_day || 0; return d > 0 && d < 3
      })
    }

    if (search) {
      const q = search.toLowerCase()
      rows = rows.filter(a =>
        (a.email || '').toLowerCase().includes(q) ||
        (a.nickname || '').toLowerCase().includes(q)
      )
    }

    return [...rows].sort((a, b) => {
      const av = a[sort.key] ?? ''
      const bv = b[sort.key] ?? ''
      const cmp = String(av).localeCompare(String(bv), undefined, { numeric: true })
      return sort.dir === 'asc' ? cmp : -cmp
    })
  }, [accounts, search, sort, statusFilter])

  // Stats
  const stats = useMemo(() => ({
    total:   accounts.length,
    warmed:  accounts.filter(a => (a.warmup_day || 0) >= 3).length,
    warming: accounts.filter(a => { const d = a.warmup_day || 0; return d > 0 && d < 3 }).length,
    fresh:   accounts.filter(a => (a.warmup_day || 0) === 0).length,
  }), [accounts])

  // ── Selection helpers ─────────────────────────────────
  const allSel  = filtered.length > 0 && filtered.every(a => selected.has(a.email))
  const someSel = filtered.some(a => selected.has(a.email))
  const toggleAll = () => {
    const next = new Set(selected)
    if (allSel) filtered.forEach(a => next.delete(a.email))
    else        filtered.forEach(a => next.add(a.email))
    setSelected(next)
  }
  const toggle = (email) => {
    const next = new Set(selected)
    next.has(email) ? next.delete(email) : next.add(email)
    setSelected(next)
  }

  // ── Sort helper ───────────────────────────────────────
  const handleSort = (key) =>
    setSort(s => s.key === key ? { key, dir: s.dir === 'asc' ? 'desc' : 'asc' } : { key, dir: 'asc' })
  const SortIcon = ({ k }) => sort.key !== k ? null :
    sort.dir === 'asc' ? <ChevronUp size={10} /> : <ChevronDown size={10} />

  // ── Start warmup ──────────────────────────────────────
  const startWarmup = async (platform) => {
    const emails = [...selected]
    if (!emails.length) return

    const pf = PLATFORMS.find(p => p.key === platform)
    setRun(platform, { active: true, done: 0, total: emails.length, msg: 'Đang khởi động...', state: 'running' })

    try {
      const r = await fetch(pf.endpoint, {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({
          emails,
          videos:       config.videos,
          concurrent:   config.concurrent,
          min_duration: config.min_duration,
          like_rate:    config.like_rate,
        }),
      })
      const d = await r.json()
      if (!r.ok) throw new Error(d.message || `HTTP ${r.status}`)
      setRun(platform, p => ({ ...p, msg: d.message || 'Đang chạy...' }))
      _pollProgress(platform, emails.length, pf.historyKey)
    } catch (e) {
      setRun(platform, { active: false, done: 0, total: 0, msg: e.message, state: 'failed' })
    }
  }

  const stopWarmup = (platform) => {
    // TODO: implement /api/warmup/stop
    setRun(platform, initRun())
  }

  // ── Poll /api/history để track progress ──────────────
  const _pollProgress = (platform, total, historyKey) => {
    let done = 0
    const iv = setInterval(async () => {
      try {
        const r    = await fetch('/api/history')
        const logs = await r.json()
        const relevant = (logs || []).filter(l =>
          (l.action || '').includes(historyKey) &&
          (l.status === 'Success' || l.status === 'Failed')
        )
        done = Math.min(relevant.length, total)
        setRun(platform, p => ({ ...p, done }))

        if (done >= total) {
          clearInterval(iv)
          const ok = relevant.filter(l => l.status === 'Success').length
          setRun(platform, {
            active: false, done: total, total,
            msg: `Hoàn thành: ${ok}/${total} thành công`,
            state: ok === total ? 'done' : 'failed',
          })
          load()
        }
      } catch (_) {}
    }, 3000)
    setTimeout(() => clearInterval(iv), 60 * 60 * 1000) // timeout 60 phút
  }

  // ── WarmupDay progress dots ───────────────────────────
  const WarmupDots = ({ day }) => (
    <div className="flex items-center gap-1">
      {[1, 2, 3].map(d => (
        <div key={d} className={`w-2 h-2 rounded-full transition-colors
          ${d <= day ? 'bg-blue-500' : 'bg-[var(--bg-border)]'}`} />
      ))}
      <span className="ml-1.5 text-xs font-mono text-[var(--text-muted)]">
        {day >= 3 ? '✓' : `${day}/3`}
      </span>
    </div>
  )

  const anyRunning = Object.values(runs).some(r => r.active)

  // ═══════════════════════════════════════════════════════
  // RENDER
  // ═══════════════════════════════════════════════════════
  return (
    <div className="flex flex-col h-full animate-fade-up">

      {/* ── Header ──────────────────────────────────────── */}
      <div className="page-header">
        <div>
          <h1 className="font-display font-bold text-lg text-[var(--text-primary)] flex items-center gap-2">
            <Flame size={17} className="text-pink-400" />
            Warmup Tool
          </h1>
          <p className="text-xs text-[var(--text-muted)] mt-0.5">
            Lướt TikTok tự động giống người thật · Tối thiểu 10 phút / session
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowConfig(v => !v)}
            className={`btn-secondary text-xs gap-1.5 ${showConfig ? 'border-blue-500/40 text-blue-400' : ''}`}
          >
            <Settings2 size={13} />
            Config
          </button>
          <button onClick={load} className="btn-icon">
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
          </button>
        </div>
      </div>

      {/* ── Stats row ────────────────────────────────────── */}
      <div className="px-6 py-3 grid grid-cols-4 gap-3 border-b border-[var(--bg-border)]">
        <MiniStat icon={Users}       value={stats.total}   label="Đủ điều kiện"  color="text-blue-400"    />
        <MiniStat icon={CheckCircle} value={stats.warmed}  label="Đã warmup ≥3"  color="text-emerald-400" />
        <MiniStat icon={Flame}       value={stats.warming} label="Đang nuôi"     color="text-amber-400"   />
        <MiniStat icon={Zap}         value={stats.fresh}   label="Chưa warmup"   color="text-purple-400"  />
      </div>

      {/* ── Config panel (collapsible) ───────────────────── */}
      {showConfig && (
        <div className="px-6 py-4 border-b border-[var(--bg-border)] bg-[var(--bg-surface)] animate-fade-up">
          <div className="flex items-center gap-2 mb-3">
            <Settings2 size={13} className="text-[var(--text-muted)]" />
            <span className="text-xs font-semibold text-[var(--text-secondary)] uppercase tracking-wider">
              Cấu hình Session
            </span>
            <div className="flex items-center gap-1 ml-2 text-xs text-[var(--text-muted)]">
              <Info size={10} />
              Áp dụng cho lần chạy tiếp theo
            </div>
          </div>
          <ConfigPanel config={config} onChange={updateConfig} />
        </div>
      )}

      {/* ── Filters + Search ─────────────────────────────── */}
      <div className="px-6 py-3 flex items-center gap-3 border-b border-[var(--bg-border)] flex-wrap">
        {/* Status filter chips */}
        <div className="flex items-center gap-1.5">
          {[
            { key: 'all',      label: 'Tất cả',     count: accounts.length },
            { key: 'warmed',   label: 'Đủ 3 ngày',  count: stats.warmed   },
            { key: 'warming',  label: 'Đang nuôi',  count: stats.warming  },
            { key: 'unwarmed', label: 'Chưa nuôi',  count: stats.fresh    },
          ].map(f => (
            <button
              key={f.key}
              onClick={() => { setStatusFilter(f.key); setSelected(new Set()) }}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-all
                ${statusFilter === f.key
                  ? 'bg-blue-600/10 border-blue-500/40 text-blue-400'
                  : 'border-[var(--bg-border)] text-[var(--text-muted)] hover:text-[var(--text-secondary)]'
                }`}
            >
              {f.label}
              <span className="ml-1.5 opacity-60 font-mono">{f.count}</span>
            </button>
          ))}
        </div>

        {/* Search */}
        <div className="relative ml-auto">
          <Search size={12} className="absolute left-2.5 top-1/2 -translate-y-1/2 text-[var(--text-muted)]" />
          <input
            className="input pl-7 py-1.5 text-xs w-52"
            placeholder="Tìm email, nickname..."
            value={search}
            onChange={e => { setSearch(e.target.value); setSelected(new Set()) }}
          />
          {search && (
            <button onClick={() => setSearch('')}
              className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[var(--text-muted)]">
              <X size={11} />
            </button>
          )}
        </div>
      </div>

      {/* ── Action bar (khi có selection) ────────────────── */}
      {selected.size > 0 && (
        <div className="mx-6 mt-3 px-4 py-3 rounded-xl border border-blue-500/20
                        bg-blue-500/5 flex items-center gap-4 flex-wrap animate-fade-up">
          <span className="text-sm text-blue-400 font-medium">
            {selected.size} account đã chọn
          </span>

          <div className="flex items-center gap-2 ml-auto flex-wrap">
            {PLATFORMS.map(pf => {
              const run = runs[pf.key]
              return run.active ? (
                <div key={pf.key} className="flex items-center gap-3 min-w-[220px]">
                  <div className="flex-1">
                    <ProgressBar
                      current={run.done}
                      total={run.total}
                      label={`${pf.emoji} ${pf.label}`}
                      color="from-pink-500 to-rose-400"
                    />
                  </div>
                  <button
                    onClick={() => stopWarmup(pf.key)}
                    className="btn-icon p-1.5 text-red-400 hover:bg-red-500/10 border-red-500/20"
                    title="Dừng"
                  >
                    <StopCircle size={14} />
                  </button>
                </div>
              ) : (
                <button
                  key={pf.key}
                  onClick={() => startWarmup(pf.key)}
                  disabled={anyRunning}
                  className={`btn-primary ${pf.bg} ${pf.border} ${pf.color}
                              shadow-none hover:opacity-90`}
                >
                  <span className="text-base">{pf.emoji}</span>
                  Warmup {pf.label}
                  <span className="ml-1 opacity-60 text-xs">({selected.size})</span>
                </button>
              )
            })}

            <button
              onClick={() => setSelected(new Set())}
              className="btn-icon p-1.5 text-[var(--text-muted)]"
            >
              <X size={13} />
            </button>
          </div>
        </div>
      )}

      {/* ── Run result messages ───────────────────────────── */}
      {PLATFORMS.some(pf => runs[pf.key].msg && !runs[pf.key].active) && (
        <div className="mx-6 mt-2 flex gap-2 flex-wrap">
          {PLATFORMS.filter(pf => runs[pf.key].msg && !runs[pf.key].active).map(pf => {
            const run = runs[pf.key]
            const isOk = run.state === 'done'
            return (
              <div key={pf.key}
                className={`flex-1 px-3 py-2 rounded-lg border text-xs flex items-center gap-2
                  ${isOk
                    ? 'bg-emerald-500/5 border-emerald-500/20 text-emerald-400'
                    : 'bg-red-500/5 border-red-500/20 text-red-400'
                  }`}
              >
                {isOk ? <CheckCircle size={12} /> : <XCircle size={12} />}
                <span className="font-medium">{pf.emoji} {pf.label}:</span>
                {run.msg}
                <button
                  onClick={() => setRun(pf.key, initRun())}
                  className="ml-auto opacity-60 hover:opacity-100"
                >
                  <X size={11} />
                </button>
              </div>
            )
          })}
        </div>
      )}

      {/* ── Table ────────────────────────────────────────── */}
      <div className="flex-1 overflow-auto mt-3">
        <table className="w-full text-sm">
          <thead className="sticky top-0 bg-[var(--bg-surface)] border-b border-[var(--bg-border)] z-10">
            <tr>
              {/* Checkbox all */}
              <th className="px-4 py-3 w-10">
                <button
                  onClick={toggleAll}
                  className="text-[var(--text-muted)] hover:text-blue-500 transition-colors"
                >
                  {allSel
                    ? <CheckSquare size={14} className="text-blue-500" />
                    : someSel
                    ? <Minus size={14} />
                    : <Square size={14} />}
                </button>
              </th>

              {/* Sortable headers */}
              {[
                { key: 'email',      label: 'Email'      },
                { key: 'nickname',   label: 'Nickname'   },
                { key: 'warmup_day', label: 'Nuôi'       },
                { key: 'status',     label: 'Trạng thái' },
              ].map(col => (
                <th
                  key={col.key}
                  className="px-3 py-3 text-left text-xs font-semibold uppercase tracking-wider
                             text-[var(--text-muted)] cursor-pointer hover:text-[var(--text-secondary)]
                             select-none"
                  onClick={() => handleSort(col.key)}
                >
                  <span className="flex items-center gap-1">
                    {col.label}
                    <SortIcon k={col.key} />
                  </span>
                </th>
              ))}

              <th className="px-3 py-3 text-left text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                Cookie
              </th>
              <th className="px-3 py-3 text-left text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                Proxy
              </th>
              <th className="px-3 py-3 text-left text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                Warmup Session
              </th>
            </tr>
          </thead>

          <tbody className="divide-y divide-[var(--bg-border)]">
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={8} className="px-6 py-16 text-center text-[var(--text-muted)] text-sm">
                  {loading
                    ? <span className="flex items-center justify-center gap-2">
                        <Loader2 size={14} className="animate-spin" /> Đang tải...
                      </span>
                    : accounts.length === 0
                    ? <span>
                        Không có account nào đủ điều kiện.{' '}
                        <span className="text-[var(--text-secondary)]">
                          Cần status=<code className="font-mono text-blue-400">success</code> và có TikTok password.
                        </span>
                      </span>
                    : 'Không có kết quả khớp bộ lọc'
                  }
                </td>
              </tr>
            ) : filtered.map(acc => {
              const isSel    = selected.has(acc.email)
              const day      = acc.warmup_day || 0
              const hasCookie = !!(acc.cookie || acc.warmup_cookie)

              // Parse proxy
              const proxyStr = (() => {
                try {
                  const p = typeof acc.proxy === 'string' ? JSON.parse(acc.proxy) : acc.proxy
                  return p?.server || p?.raw || ''
                } catch { return acc.proxy || '' }
              })()
              const proxyShort = proxyStr
                ? proxyStr.replace(/^(https?|socks5):\/\//, '').split('@').pop()
                : '—'

              // Find any running warmup for this email
              const activeRun = Object.entries(runs).find(
                ([, r]) => r.active && selected.has(acc.email) && isSel
              )

              return (
                <tr
                  key={acc.email}
                  onClick={() => toggle(acc.email)}
                  className={`cursor-pointer table-row-hover transition-colors
                    ${isSel
                      ? 'bg-blue-500/5 border-l-2 border-l-blue-500'
                      : ''}`}
                >
                  {/* Checkbox */}
                  <td className="px-4 py-3">
                    {isSel
                      ? <CheckSquare size={14} className="text-blue-500" />
                      : <Square size={14} className="text-[var(--text-muted)]" />}
                  </td>

                  {/* Email */}
                  <td className="px-3 py-3">
                    <span className="font-mono text-xs text-[var(--text-primary)]">{acc.email}</span>
                  </td>

                  {/* Nickname */}
                  <td className="px-3 py-3 text-xs text-[var(--text-secondary)]">
                    {acc.nickname || acc.uid || '—'}
                  </td>

                  {/* Warmup progress */}
                  <td className="px-3 py-3">
                    <WarmupDots day={day} />
                  </td>

                  {/* Status */}
                  <td className="px-3 py-3">
                    <StatusBadge status={acc.status} />
                  </td>

                  {/* Cookie indicator */}
                  <td className="px-3 py-3">
                    {hasCookie
                      ? <span className="text-xs text-emerald-400 flex items-center gap-1">
                          <CheckCircle size={10} /> Có
                        </span>
                      : <span className="text-xs text-[var(--text-muted)]">—</span>}
                  </td>

                  {/* Proxy */}
                  <td className="px-3 py-3 max-w-[130px]">
                    <span className="text-xs text-[var(--text-muted)] font-mono truncate block"
                          title={proxyStr}>
                      {proxyShort}
                    </span>
                  </td>

                  {/* Session state */}
                  <td className="px-3 py-3">
                    {activeRun
                      ? <div className="min-w-[130px]">
                          <ProgressBar
                            current={activeRun[1].done}
                            total={activeRun[1].total}
                            label="Warmup"
                            color="from-pink-500 to-rose-400"
                          />
                        </div>
                      : <span className="text-xs text-[var(--text-muted)]">—</span>
                    }
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>

      {/* ── Footer ────────────────────────────────────────── */}
      <div className="px-6 py-2.5 border-t border-[var(--bg-border)] bg-[var(--bg-surface)]
                      flex items-center gap-4 text-xs text-[var(--text-muted)]">
        <span>{filtered.length} accounts</span>
        {selected.size > 0 && (
          <span className="text-blue-400">{selected.size} đã chọn</span>
        )}
        {anyRunning && (
          <span className="ml-auto flex items-center gap-1.5 text-pink-400">
            <Loader2 size={11} className="animate-spin" />
            Đang warmup...
          </span>
        )}
        <span className="ml-auto text-[10px] font-mono text-[var(--text-muted)] opacity-60">
          videos={config.videos} · concurrent={config.concurrent} · min={config.min_duration / 60}min
        </span>
      </div>
    </div>
  )
}