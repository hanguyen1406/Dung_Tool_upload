/**
 * RegDashboard.jsx — Registration Dashboard
 * Quản lý đăng ký TikTok + Facebook từ profiles đã warmup
 */
import { useState, useEffect, useMemo } from 'react'
import { usePolling } from '../hooks/usePolling'
import StatusBadge from '../components/StatusBadge'
import {
  Rocket, RefreshCw, Filter, CheckSquare, Square,
  Minus, Search, X, Play, Loader2, ChevronDown,
  CheckCircle, XCircle, Clock, AlertTriangle,
  TrendingUp, Flame, Users, Zap,
} from 'lucide-react'

// ── TikTok / FB status badge ─────────────────────────────
function PlatformBadge({ has, label }) {
  return has ? (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs
                     bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-medium">
      <CheckCircle size={10} /> {label}
    </span>
  ) : (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs
                     bg-[var(--bg-hover)] text-[var(--text-muted)] border border-[var(--bg-border)]">
      <XCircle size={10} /> {label}
    </span>
  )
}

// ── Warmup progress dots ─────────────────────────────────
function WarmupDots({ day }) {
  return (
    <div className="flex items-center gap-1.5">
      {[1,2,3].map(d => (
        <div key={d} className={`w-2 h-2 rounded-full transition-colors
          ${d <= day ? 'bg-blue-500 shadow-sm shadow-blue-500/50' : 'bg-[var(--bg-border)]'}`} />
      ))}
      <span className="text-xs font-mono text-[var(--text-muted)] ml-1">
        {day >= 3 ? '✓' : `${day}/3`}
      </span>
    </div>
  )
}

// ── Running progress bar ─────────────────────────────────
function ProgressBar({ current, total, label }) {
  const pct = total > 0 ? Math.round((current / total) * 100) : 0
  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-xs">
        <span className="text-[var(--text-secondary)] flex items-center gap-1.5">
          <Loader2 size={11} className="animate-spin text-blue-500" />
          {label}
        </span>
        <span className="font-mono text-blue-400">{current}/{total} ({pct}%)</span>
      </div>
      <div className="h-1.5 bg-[var(--bg-border)] rounded-full overflow-hidden">
        <div
          className="h-full bg-gradient-to-r from-blue-600 to-blue-400 rounded-full transition-all duration-500"
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  )
}

const FILTERS = [
  { key: 'all',          label: 'Tất cả',              icon: Users    },
  { key: 'no_tiktok',   label: 'Chưa có TikTok',      icon: XCircle  },
  { key: 'no_fb',       label: 'Chưa có Facebook',     icon: XCircle  },
  { key: 'tiktok_only', label: 'TikTok, chưa FB',      icon: Flame    },
]

export default function RegDashboard() {
  const [profiles, setProfiles]   = useState([])
  const [loading, setLoading]     = useState(true)
  const [filter, setFilter]       = useState('no_tiktok')
  const [minDay, setMinDay]       = useState(0)
  const [search, setSearch]       = useState('')
  const [selected, setSelected]   = useState(new Set())

  // Running state
  const [runTk, setRunTk]   = useState({ active: false, done: 0, total: 0, msg: '' })
  const [runFb, setRunFb]   = useState({ active: false, done: 0, total: 0, msg: '' })

  const load = async () => {
    try {
      const r = await fetch(`/api/reg/profiles?filter=${filter}&min_day=${minDay}`)
      if (r.ok) setProfiles(await r.json())
    } catch (_) {} finally { setLoading(false) }
  }

  useEffect(() => { setSelected(new Set()); load() }, [filter, minDay])
  usePolling(load, 8000)

  // Filter by search
  const filtered = useMemo(() => {
    if (!search) return profiles
    const q = search.toLowerCase()
    return profiles.filter(p =>
      (p.email||'').toLowerCase().includes(q) ||
      (p.nickname||'').toLowerCase().includes(q) ||
      (p.ads_profile_id||'').toLowerCase().includes(q)
    )
  }, [profiles, search])

  // Stats
  const stats = useMemo(() => ({
    total:     profiles.length,
    hasTk:     profiles.filter(p => p.has_tiktok).length,
    hasFb:     profiles.filter(p => p.has_fb).length,
    ready:     profiles.filter(p => p.warmup_day >= 3).length,
  }), [profiles])

  // Selection
  const allSel  = filtered.length > 0 && filtered.every(p => selected.has(p.email))
  const someSel = filtered.some(p => selected.has(p.email))

  const toggleAll = () => {
    const next = new Set(selected)
    if (allSel) filtered.forEach(p => next.delete(p.email))
    else        filtered.forEach(p => next.add(p.email))
    setSelected(next)
  }
  const toggle = (email) => {
    const next = new Set(selected)
    next.has(email) ? next.delete(email) : next.add(email)
    setSelected(next)
  }

  // ── Reg TikTok ─────────────────────────────────────────
  const startRegTikTok = async () => {
    const emails = [...selected]
    if (!emails.length) return
    setRunTk({ active: true, done: 0, total: emails.length, msg: 'Đang khởi động...' })
    try {
      const r = await fetch('/api/reg/tiktok', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ emails, threads: 1 }),
      })
      const d = await r.json()
      setRunTk(prev => ({ ...prev, msg: d.message || 'Đang chạy...', done: 0 }))
      // Poll log để track progress
      _pollProgress('tiktok', emails.length)
    } catch (e) {
      setRunTk({ active: false, done: 0, total: 0, msg: e.message })
    }
  }

  // ── Reg Facebook ───────────────────────────────────────
  const startRegFacebook = async () => {
    const emails = [...selected]
    if (!emails.length) return
    setRunFb({ active: true, done: 0, total: emails.length, msg: 'Đang khởi động...' })
    try {
      const r = await fetch('/api/reg/facebook', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ emails, threads: 1 }),
      })
      const d = await r.json()
      setRunFb(prev => ({ ...prev, msg: d.message || 'Đang chạy...' }))
      _pollProgress('facebook', emails.length)
    } catch (e) {
      setRunFb({ active: false, done: 0, total: 0, msg: e.message })
    }
  }

  // Poll /api/history để đếm done
  const _pollProgress = (platform, total) => {
    let done = 0
    const iv = setInterval(async () => {
      try {
        const r = await fetch('/api/history')
        const logs = await r.json()
        const recent = logs.filter(l => {
          const isRight = platform === 'tiktok'
            ? l.action?.includes('Registration') || l.action?.includes('TikTok')
            : l.action?.includes('Facebook') || l.action?.includes('FB')
          return isRight && (l.status === 'Success' || l.status === 'Failed')
        })
        done = Math.min(recent.length, total)
        const setter = platform === 'tiktok' ? setRunTk : setRunFb
        setter(prev => ({ ...prev, done }))
        if (done >= total) {
          clearInterval(iv)
          setter({ active: false, done: total, total, msg: `Hoàn thành ${total} profiles` })
          load()
        }
      } catch (_) {}
    }, 3000)
    // Auto clear sau 30 phút
    setTimeout(() => clearInterval(iv), 30 * 60 * 1000)
  }

  return (
    <div className="flex flex-col h-full animate-fade-up">

      {/* ── Header ── */}
      <div className="page-header">
        <div>
          <h1 className="font-display font-bold text-lg text-[var(--text-primary)] flex items-center gap-2">
            <Rocket size={17} className="text-blue-500" />
            Registration Dashboard
          </h1>
          <p className="text-xs text-[var(--text-muted)] mt-0.5">
            Quản lý đăng ký TikTok & Facebook từ profiles đã nuôi
          </p>
        </div>
        <button onClick={load} className="btn-icon"><RefreshCw size={14} className={loading ? 'animate-spin' : ''} /></button>
      </div>

      {/* ── Stats row ── */}
      <div className="px-6 py-3 grid grid-cols-4 gap-3 border-b border-[var(--bg-border)]">
        {[
          { label: 'Tổng profiles',    val: stats.total,  color: 'text-blue-400',    icon: Users       },
          { label: 'Warmup ≥ 3 ngày',  val: stats.ready,  color: 'text-emerald-400', icon: TrendingUp  },
          { label: 'Đã có TikTok',     val: stats.hasTk,  color: 'text-purple-400',  icon: CheckCircle },
          { label: 'Đã có Facebook',   val: stats.hasFb,  color: 'text-blue-300',    icon: CheckCircle },
        ].map(s => (
          <div key={s.label} className="card px-4 py-3 flex items-center gap-3">
            <s.icon size={16} className={s.color} />
            <div>
              <p className={`text-xl font-display font-bold tabular-nums ${s.color}`}>{s.val}</p>
              <p className="text-[10px] text-[var(--text-muted)] mt-0.5">{s.label}</p>
            </div>
          </div>
        ))}
      </div>

      {/* ── Filters + Search ── */}
      <div className="px-6 py-3 flex items-center gap-3 border-b border-[var(--bg-border)] flex-wrap">
        {/* Filter chips */}
        <div className="flex items-center gap-1.5 flex-wrap">
          <Filter size={13} className="text-[var(--text-muted)]" />
          {FILTERS.map(f => (
            <button key={f.key} onClick={() => setFilter(f.key)}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium
                         border transition-all
                ${filter === f.key
                  ? 'bg-blue-600/10 border-blue-500/40 text-blue-400'
                  : 'border-[var(--bg-border)] text-[var(--text-muted)] hover:border-blue-500/20 hover:text-[var(--text-secondary)]'
                }`}>
              <f.icon size={11} />
              {f.label}
            </button>
          ))}
        </div>

        {/* Min warmup day */}
        <div className="flex items-center gap-2 ml-auto">
          <span className="text-xs text-[var(--text-muted)]">Nuôi ≥</span>
          <select value={minDay} onChange={e => setMinDay(Number(e.target.value))}
            className="input py-1 px-2 text-xs w-20">
            <option value={0}>0 ngày</option>
            <option value={1}>1 ngày</option>
            <option value={2}>2 ngày</option>
            <option value={3}>3 ngày ✓</option>
          </select>
        </div>

        {/* Search */}
        <div className="relative">
          <Search size={12} className="absolute left-2.5 top-1/2 -translate-y-1/2 text-[var(--text-muted)]" />
          <input className="input pl-7 py-1.5 text-xs w-52"
            placeholder="Tìm email, nickname..."
            value={search} onChange={e => setSearch(e.target.value)} />
          {search && <button onClick={() => setSearch('')}
            className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[var(--text-muted)]">
            <X size={11} />
          </button>}
        </div>
      </div>

      {/* ── Action bar ── */}
      {selected.size > 0 && (
        <div className="mx-6 mt-3 px-4 py-3 rounded-xl border border-blue-500/20
                        bg-blue-500/5 flex items-center gap-4 flex-wrap animate-fade-up">
          <span className="text-sm text-blue-400 font-medium">
            {selected.size} profile đã chọn
          </span>
          <div className="flex items-center gap-2 ml-auto flex-wrap">
            {/* TikTok */}
            {!runTk.active ? (
              <button onClick={startRegTikTok}
                className="btn-primary bg-black border-white/10 hover:bg-white/5 text-white
                           hover:border-white/20 shadow-none">
                <span className="text-base">🎵</span>
                Reg TikTok ({selected.size})
              </button>
            ) : (
              <div className="min-w-[200px]">
                <ProgressBar current={runTk.done} total={runTk.total} label="TikTok" />
              </div>
            )}
            {/* Facebook */}
            {!runFb.active ? (
              <button onClick={startRegFacebook}
                className="btn-primary bg-[#1877F2]/10 border-[#1877F2]/40 text-[#60a5fa]
                           hover:bg-[#1877F2]/20 shadow-none">
                <span className="text-base">📘</span>
                Reg Facebook ({selected.size})
              </button>
            ) : (
              <div className="min-w-[200px]">
                <ProgressBar current={runFb.done} total={runFb.total} label="Facebook" />
              </div>
            )}
            <button onClick={() => setSelected(new Set())}
              className="btn-icon p-1.5 text-[var(--text-muted)]"><X size={13} /></button>
          </div>
        </div>
      )}

      {/* ── Result messages ── */}
      {(runTk.msg && !runTk.active) || (runFb.msg && !runFb.active) ? (
        <div className="mx-6 mt-2 flex gap-2 flex-wrap">
          {runTk.msg && !runTk.active && (
            <div className="flex-1 px-3 py-2 rounded-lg bg-emerald-500/5 border border-emerald-500/20
                            text-xs text-emerald-400 flex items-center gap-2">
              <CheckCircle size={12} /> TikTok: {runTk.msg}
              <button onClick={() => setRunTk(p=>({...p,msg:''}))} className="ml-auto"><X size={11}/></button>
            </div>
          )}
          {runFb.msg && !runFb.active && (
            <div className="flex-1 px-3 py-2 rounded-lg bg-blue-500/5 border border-blue-500/20
                            text-xs text-blue-400 flex items-center gap-2">
              <CheckCircle size={12} /> Facebook: {runFb.msg}
              <button onClick={() => setRunFb(p=>({...p,msg:''}))} className="ml-auto"><X size={11}/></button>
            </div>
          )}
        </div>
      ) : null}

      {/* ── Table ── */}
      <div className="flex-1 overflow-auto mt-3">
        <table className="w-full text-sm">
          <thead className="sticky top-0 bg-[var(--bg-surface)] border-b border-[var(--bg-border)] z-10">
            <tr>
              <th className="px-4 py-3 w-10">
                <button onClick={toggleAll} className="text-[var(--text-muted)] hover:text-blue-500 transition-colors">
                  {allSel ? <CheckSquare size={14} className="text-blue-500" /> :
                   someSel ? <Minus size={14} /> : <Square size={14} />}
                </button>
              </th>
              {[
                'Email', 'Nickname', 'Profile ID',
                'Nuôi', 'Cookies', 'Proxy',
                'TikTok', 'Facebook', 'Trạng thái',
              ].map(h => (
                <th key={h} className="px-3 py-3 text-left text-xs font-semibold
                                       uppercase tracking-wider text-[var(--text-muted)]">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--bg-border)]">
            {filtered.length === 0 ? (
              <tr><td colSpan={10} className="px-6 py-16 text-center text-[var(--text-muted)] text-sm">
                {loading
                  ? <span className="flex items-center justify-center gap-2">
                      <Loader2 size={14} className="animate-spin" /> Đang tải...
                    </span>
                  : 'Không có profile nào khớp bộ lọc'}
              </td></tr>
            ) : filtered.map(p => (
              <tr key={p.email || p.ads_profile_id}
                onClick={() => toggle(p.email)}
                className={`cursor-pointer table-row-hover transition-colors
                  ${selected.has(p.email)
                    ? 'bg-blue-500/5 border-l-2 border-l-blue-500'
                    : ''}`}
              >
                <td className="px-4 py-3">
                  {selected.has(p.email)
                    ? <CheckSquare size={14} className="text-blue-500" />
                    : <Square size={14} className="text-[var(--text-muted)]" />}
                </td>
                <td className="px-3 py-3">
                  <span className="font-mono text-xs text-[var(--text-primary)]">{p.email}</span>
                </td>
                <td className="px-3 py-3 text-xs text-[var(--text-secondary)]">
                  {p.nickname || p.uid || '—'}
                </td>
                <td className="px-3 py-3 font-mono text-xs text-[var(--text-muted)]">
                  {p.ads_profile_id || '—'}
                </td>
                <td className="px-3 py-3">
                  <WarmupDots day={p.warmup_day || 0} />
                </td>
                <td className="px-3 py-3">
                  {p.cookie_count > 0
                    ? <span className="text-xs text-blue-400 font-mono">{p.cookie_count}</span>
                    : <span className="text-xs text-[var(--text-muted)]">—</span>}
                </td>
                <td className="px-3 py-3 max-w-[120px]">
                  <span className="text-xs text-[var(--text-muted)] font-mono truncate block">
                    {p.proxy ? p.proxy.replace(/^(https?|socks5):\/\//, '').split('@').pop() : '—'}
                  </span>
                </td>
                <td className="px-3 py-3">
                  <PlatformBadge has={p.has_tiktok} label="TikTok" />
                </td>
                <td className="px-3 py-3">
                  <PlatformBadge has={p.has_fb} label="Facebook" />
                </td>
                <td className="px-3 py-3">
                  <StatusBadge status={p.status} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* ── Footer count ── */}
      <div className="px-6 py-2.5 border-t border-[var(--bg-border)] text-xs text-[var(--text-muted)]
                      flex items-center gap-4 bg-[var(--bg-surface)]">
        <span>{filtered.length} profiles</span>
        {selected.size > 0 && (
          <span className="text-blue-400">{selected.size} đã chọn</span>
        )}
        {(runTk.active || runFb.active) && (
          <span className="ml-auto flex items-center gap-1.5 text-amber-400">
            <Loader2 size={11} className="animate-spin" />
            Đang chạy đăng ký...
          </span>
        )}
      </div>
    </div>
  )
}