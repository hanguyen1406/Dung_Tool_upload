import { useState, useEffect } from 'react'
import { uploadApi } from '../../api'
import { usePolling } from '../../hooks/usePolling'
import StatusBadge from '../../components/StatusBadge'
import Toast, { useToast } from '../../components/Toast'
import {
  RefreshCw, StopCircle, Flame, Play, Pause,
  Clock, ChevronDown, ChevronUp, Layers,
} from 'lucide-react'

// ── Warm Schedule ─────────────────────────────────────────────────────────────
function WarmSchedule({ accountId }) {
  const [data,    setData]    = useState(null)
  const [open,    setOpen]    = useState(false)
  const [loading, setLoading] = useState(false)

  const load = async () => {
    setLoading(true)
    try { setData(await uploadApi.accountWarmSchedule(accountId)) }
    catch (e) { setData({ sessions: [], error: e.message }) }
    finally { setLoading(false) }
  }

  useEffect(() => { if (open) load() }, [open]) // eslint-disable-line
  useEffect(() => {
    if (!open) return
    const id = setInterval(load, 30000)
    return () => clearInterval(id)
  }, [open]) // eslint-disable-line

  const SLOT_COLOR = {
    'sáng':  'text-amber-400  bg-amber-400/10  border-amber-400/20',
    'trưa':  'text-orange-400 bg-orange-400/10 border-orange-400/20',
    'chiều': 'text-blue-400   bg-blue-400/10   border-blue-400/20',
    'tối':   'text-purple-400 bg-purple-400/10 border-purple-400/20',
  }

  return (
    <div className="border-t border-[var(--bg-border)] pt-3 mt-1">
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center gap-2 text-xs text-[var(--text-secondary)]
                   hover:text-[var(--text-primary)] transition-colors group"
      >
        <Flame size={12} className="text-orange-400 shrink-0" />
        <span className="font-medium">Lịch Warm hôm nay</span>
        {data?.is_warming && (
          <span className="flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px]
                           bg-orange-500/10 border border-orange-500/20 text-orange-400">
            <span className="w-1.5 h-1.5 rounded-full bg-orange-400 animate-pulse" />
            Đang warm
          </span>
        )}
        {!open && data?.sessions?.length > 0 && (
          <span className="ml-auto text-[10px] px-2 py-0.5 rounded-full
                           bg-[var(--bg-hover)] text-[var(--text-muted)] border border-[var(--bg-border)]">
            {data.sessions.length} session còn lại
          </span>
        )}
        <span className={open ? 'ml-auto' : ''}>
          {open ? <ChevronUp size={12} className="opacity-40" /> : <ChevronDown size={12} className="opacity-40" />}
        </span>
      </button>

      {open && (
        <div className="mt-2 space-y-1.5">
          {loading && !data && (
            <div className="flex items-center gap-2 text-xs text-[var(--text-muted)]">
              <RefreshCw size={11} className="animate-spin" /> Đang tải...
            </div>
          )}
          {data?.error && <p className="text-xs text-red-400">⚠ {data.error}</p>}
          {data?.sessions?.length === 0 && !loading && (
            <p className="text-xs text-[var(--text-muted)]">
              Hết session hôm nay — generate lại lúc 6h sáng mai
            </p>
          )}
          {(data?.sessions || []).map((s, i) => (
            <div key={i} className="flex items-center gap-3 px-3 py-2 rounded-lg
                                    bg-[var(--bg-base)] border border-[var(--bg-border)]">
              <span className={`text-[10px] px-2 py-0.5 rounded-full border font-medium shrink-0
                                ${SLOT_COLOR[s.slot] || 'text-[var(--text-muted)] bg-[var(--bg-hover)] border-[var(--bg-border)]'}`}>
                {s.slot}
              </span>
              <div className="flex items-center gap-1.5 text-xs font-mono text-[var(--text-primary)]">
                <Clock size={11} className="text-[var(--text-muted)]" />
                {s.start}
              </div>
              <span className="text-xs text-[var(--text-muted)] ml-auto">~{s.duration_m} phút</span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

// ── Queue tasks ───────────────────────────────────────────────────────────────
function QueueTasks({ tasks }) {
  if (!tasks?.length) return null
  return (
    <div className="space-y-1">
      {tasks.map((t, i) => (
        <div key={i} className="flex items-center gap-2 text-xs px-2 py-1.5
                                rounded bg-[var(--bg-base)] border border-[var(--bg-border)]">
          <span className="text-[var(--text-muted)] font-mono shrink-0">row {t.row}</span>
          <span className="text-[var(--text-secondary)] truncate flex-1">{t.title || '—'}</span>
          <span className="text-[var(--text-muted)] shrink-0">{t.scheduled}</span>
        </div>
      ))}
    </div>
  )
}

// ── Account card ──────────────────────────────────────────────────────────────
function AccountCard({ acc, onAction }) {
  const [expanded, setExpanded] = useState(false)

  const platformColor = acc.platform === 'tiktok'
    ? 'bg-pink-500/10 border-pink-500/20 text-pink-400'
    : 'bg-blue-500/10 border-blue-500/20 text-blue-400'

  const platformIcon = acc.platform === 'tiktok' ? '🎵' : '📘'

  return (
    <div className="card p-4 space-y-3">
      {/* ── Header ── */}
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          {/* Platform badge */}
          <span className={`text-xs px-2 py-1 rounded-lg border font-mono shrink-0 ${platformColor}`}>
            {platformIcon} {acc.platform}
          </span>
          {/* Account ID */}
          <div className="min-w-0">
            <p className="font-semibold text-[var(--text-primary)] truncate">{acc.id || '—'}</p>
            <p className="text-xs text-[var(--text-muted)]">{acc.device_name}</p>
          </div>
        </div>

        {/* Status pills */}
        <div className="flex items-center gap-2 shrink-0 flex-wrap justify-end">
          {acc.is_warming && (
            <span className="flex items-center gap-1 px-2 py-0.5 rounded-full text-xs
                             bg-orange-500/10 border border-orange-500/20 text-orange-400">
              <span className="w-1.5 h-1.5 rounded-full bg-orange-400 animate-pulse" />
              Warming
            </span>
          )}
          {acc.warmer_alive && !acc.is_warming && (
            <span className="flex items-center gap-1 px-2 py-0.5 rounded-full text-xs
                             bg-emerald-500/10 border border-emerald-500/20 text-emerald-400">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
              Warmer on
            </span>
          )}
          {!acc.warmer_alive && (
            <span className="flex items-center gap-1 px-2 py-0.5 rounded-full text-xs
                             bg-zinc-500/10 border border-zinc-500/30 text-zinc-500">
              Warmer off
            </span>
          )}
          {acc.busy && <StatusBadge status="busy" />}
          {acc.queue_count > 0 && (
            <span className="flex items-center gap-1 px-2 py-0.5 rounded-full text-xs
                             bg-blue-500/10 border border-blue-500/20 text-blue-400 font-mono">
              <Layers size={10} />
              {acc.queue_count}
            </span>
          )}
        </div>
      </div>

      {/* ── Queue tasks (nếu có) ── */}
      {expanded && acc.queue_tasks?.length > 0 && (
        <div className="space-y-1.5">
          <p className="text-xs font-medium text-[var(--text-muted)] uppercase tracking-wider">
            Queue tasks
          </p>
          <QueueTasks tasks={acc.queue_tasks} />
        </div>
      )}

      {/* ── Warm schedule (chỉ TikTok) ── */}
      {acc.platform === 'tiktok' && (
        <WarmSchedule accountId={acc.account_id} />
      )}

      {/* ── Actions ── */}
      <div className="flex items-center gap-2 pt-1 border-t border-[var(--bg-border)] flex-wrap">
        {acc.platform === 'tiktok' && (
          <>
            <button
              onClick={() => onAction('pause', acc)}
              disabled={!acc.warmer_alive || acc.is_warming === false}
              className="btn-secondary text-xs"
            >
              <Pause size={11} /> Pause Warmer
            </button>
            <button
              onClick={() => onAction('resume', acc)}
              disabled={acc.warmer_alive}
              className="btn-secondary text-xs"
            >
              <Play size={11} /> Resume Warmer
            </button>
          </>
        )}
        <button
          onClick={() => onAction('force-stop', acc)}
          className="btn-secondary text-xs"
        >
          <StopCircle size={11} /> Force Stop
        </button>
        {acc.queue_count > 0 && (
          <button
            onClick={() => setExpanded(e => !e)}
            className="btn-secondary text-xs ml-auto"
          >
            {expanded ? <ChevronUp size={11} /> : <ChevronDown size={11} />}
            Queue ({acc.queue_count})
          </button>
        )}
      </div>
    </div>
  )
}

// ── Main page ─────────────────────────────────────────────────────────────────
export default function UploadAccounts() {
  const [accounts, setAccounts] = useState([])
  const [filter,   setFilter]   = useState('all')   // all | tiktok | facebook
  const [loading,  setLoading]  = useState({})
  const { toast, show }         = useToast()

  const load = async () => {
    try { setAccounts(await uploadApi.listAccounts()) }
    catch (e) { console.error(e) }
  }

  useEffect(() => { load() }, [])
  usePolling(load, 6000)

  const handleAction = async (action, acc) => {
    const key = `${action}-${acc.account_id}`
    setLoading(l => ({ ...l, [key]: true }))
    try {
      let r
      if (action === 'pause')       r = await uploadApi.pauseWarmer(acc.account_id)
      else if (action === 'resume') r = await uploadApi.resumeWarmer(acc.account_id)
      else if (action === 'force-stop') r = await uploadApi.forceStopAccount(acc.account_id)
      show(r?.message || r?.status || 'OK ✅')
      await load()
    } catch (e) { show(e.message, 'err') }
    finally { setLoading(l => ({ ...l, [key]: false })) }
  }

  const filtered = accounts.filter(a =>
    filter === 'all' || a.platform === filter
  )

  const stats = {
    total:   accounts.length,
    warming: accounts.filter(a => a.is_warming).length,
    busy:    accounts.filter(a => a.busy).length,
    queued:  accounts.reduce((s, a) => s + (a.queue_count || 0), 0),
  }

  return (
    <div className="p-6 space-y-5">
      <Toast toast={toast} />

      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-[var(--text-primary)]">Accounts</h1>
          <p className="text-xs text-[var(--text-muted)] mt-0.5">
            {stats.total} tài khoản · {stats.warming} đang warm · {stats.queued} task chờ
          </p>
        </div>
        <button onClick={load} className="btn-secondary text-xs">
          <RefreshCw size={13} /> Refresh
        </button>
      </div>

      {/* Filter tabs */}
      <div className="flex gap-2">
        {[
          { key: 'all',      label: 'Tất cả' },
          { key: 'tiktok',   label: '🎵 TikTok' },
          { key: 'facebook', label: '📘 Facebook' },
        ].map(({ key, label }) => (
          <button key={key} onClick={() => setFilter(key)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors
                    ${filter === key
                      ? 'bg-blue-600/10 text-blue-500 border border-blue-500/20'
                      : 'text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] border border-transparent'}`}>
            {label}
            <span className="ml-1.5 text-[var(--text-muted)]">
              ({accounts.filter(a => key === 'all' || a.platform === key).length})
            </span>
          </button>
        ))}
      </div>

      {/* Account list */}
      <div className="space-y-3">
        {filtered.map(acc => (
          <AccountCard
            key={acc.account_id}
            acc={acc}
            onAction={handleAction}
          />
        ))}
        {filtered.length === 0 && (
          <div className="card p-10 text-center text-[var(--text-muted)] text-sm">
            Không có tài khoản nào
          </div>
        )}
      </div>
    </div>
  )
}