import { useState, useEffect } from 'react'
import { uploadApi } from '../../api'
import { usePolling } from '../../hooks/usePolling'
import StatusBadge from '../../components/StatusBadge'
import Toast, { useToast } from '../../components/Toast'
import { RefreshCw, StopCircle, Battery, Cpu, Clock, ChevronDown, ChevronUp, Flame } from 'lucide-react'

// ── Warm Schedule sub-component ───────────────────────────────────────────────
function WarmSchedule({ deviceId }) {
  const [data,    setData]    = useState(null)
  const [open,    setOpen]    = useState(false)
  const [loading, setLoading] = useState(false)

  const load = async () => {
    if (!open) return
    setLoading(true)
    try {
      setData(await uploadApi.warmSchedule(deviceId))
    } catch (e) {
      setData({ sessions: [], error: e.message })
    } finally {
      setLoading(false)
    }
  }

  // Load khi mở, refresh mỗi 30s
  useEffect(() => { load() }, [open]) // eslint-disable-line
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
    <div className="border-t border-[var(--bg-border)] pt-3">
      {/* Toggle header */}
      <button
        onClick={() => setOpen(o => !o)}
        className="w-full flex items-center gap-2 text-xs text-[var(--text-secondary)]
                   hover:text-[var(--text-primary)] transition-colors group"
      >
        <Flame size={12} className="text-orange-400 shrink-0" />
        <span className="font-medium">Lịch Warm hôm nay</span>

        {/* Warming indicator */}
        {data?.is_warming && (
          <span className="flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px]
                           bg-orange-500/10 border border-orange-500/20 text-orange-400">
            <span className="w-1.5 h-1.5 rounded-full bg-orange-400 animate-pulse" />
            Đang warm
          </span>
        )}

        {/* Session count badge khi đóng */}
        {!open && data?.sessions?.length > 0 && (
          <span className="ml-auto text-[10px] px-2 py-0.5 rounded-full
                           bg-[var(--bg-hover)] text-[var(--text-muted)] border border-[var(--bg-border)]">
            {data.sessions.length} session còn lại
          </span>
        )}

        <span className="ml-auto">
          {open
            ? <ChevronUp  size={12} className="opacity-40 group-hover:opacity-70" />
            : <ChevronDown size={12} className="opacity-40 group-hover:opacity-70" />
          }
        </span>
      </button>

      {/* Sessions list */}
      {open && (
        <div className="mt-3 space-y-1.5">
          {loading && !data && (
            <div className="flex items-center gap-2 text-xs text-[var(--text-muted)] py-1">
              <RefreshCw size={11} className="animate-spin" /> Đang tải...
            </div>
          )}

          {data?.error && (
            <p className="text-xs text-red-400">⚠ {data.error}</p>
          )}

          {data?.sessions?.length === 0 && !loading && (
            <p className="text-xs text-[var(--text-muted)] py-1">
              Hết session hôm nay — sẽ generate lại lúc 6h sáng mai
            </p>
          )}

          {(data?.sessions || []).map((s, i) => (
            <div key={i}
                 className="flex items-center gap-3 px-3 py-2 rounded-lg
                            bg-[var(--bg-base)] border border-[var(--bg-border)]">
              {/* Slot badge */}
              <span className={`text-[10px] px-2 py-0.5 rounded-full border font-medium shrink-0
                                ${SLOT_COLOR[s.slot] || 'text-[var(--text-muted)] bg-[var(--bg-hover)] border-[var(--bg-border)]'}`}>
                {s.slot}
              </span>

              {/* Time */}
              <div className="flex items-center gap-1.5 text-xs font-mono text-[var(--text-primary)]">
                <Clock size={11} className="text-[var(--text-muted)] shrink-0" />
                {s.start}
              </div>

              {/* Duration */}
              <span className="text-xs text-[var(--text-muted)] ml-auto">
                ~{s.duration_m} phút
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

// ── Main Devices page ─────────────────────────────────────────────────────────
export default function UploadDevices() {
  const [devices, setDevices] = useState([])
  const [loading, setLoading] = useState({})
  const { toast, show }       = useToast()

  const load = async () => {
    try { setDevices(await uploadApi.listDevices()) } catch (e) { console.error(e) }
  }

  useEffect(() => { load() }, [])
  usePolling(load, 8000)

  const forceStop = async (id) => {
    setLoading(l => ({ ...l, [id]: true }))
    try {
      const r = await uploadApi.forceStopTiktok(id)
      show(r.message || 'Done')
    } catch (e) { show(e.message, 'err') }
    finally { setLoading(l => ({ ...l, [id]: false })) }
  }

  // Chỉ hiển thị warm schedule nếu device có account TikTok
  const hasTiktok = (d) =>
    (d.account || d.accounts || []).some(a => a.platform === 'tiktok')

  return (
    <div className="p-6 space-y-5">
      <Toast toast={toast} />

      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-[var(--text-primary)]">Devices</h1>
          <p className="text-xs text-[var(--text-muted)] mt-0.5">{devices.length} device(s) in config</p>
        </div>
        <button onClick={load} className="btn-secondary text-xs">
          <RefreshCw size={13} />Refresh
        </button>
      </div>

      <div className="space-y-3">
        {devices.map(d => (
          <div key={d.device_id} className="card p-5 space-y-4">

            {/* ── Top row ── */}
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className={`w-3 h-3 rounded-full shrink-0 mt-0.5
                                 ${d.connected ? 'bg-emerald-400' : 'bg-zinc-600'}`} />
                <div>
                  <p className="font-semibold text-[var(--text-primary)]">{d.name}</p>
                  <p className="text-xs text-[var(--text-muted)] font-mono">{d.device_id}</p>
                </div>
              </div>
              <div className="flex items-center gap-2 flex-wrap justify-end">
                <StatusBadge status={d.connected ? 'connected' : 'offline'} />
                {d.busy && <StatusBadge status="busy" />}
              </div>
            </div>

            {/* ── Accounts ── */}
            {(d.account || d.accounts || []).length > 0 && (
              <div className="flex flex-wrap gap-2">
                {(d.account || d.accounts).map((acc, i) => (
                  <span key={i} className={`text-xs px-2 py-1 rounded-lg border font-mono
                    ${acc.platform === 'tiktok'
                      ? 'bg-pink-500/10 border-pink-500/20 text-pink-400'
                      : 'bg-blue-500/10 border-blue-500/20 text-blue-400'}`}>
                    {acc.platform === 'tiktok' ? '🎵' : '📘'} {acc.id || acc.platform}
                  </span>
                ))}
              </div>
            )}

            {/* ── Meta ── */}
            <div className="flex flex-wrap items-center gap-4 text-xs text-[var(--text-muted)]">
              {d.battery != null && (
                <span className="flex items-center gap-1">
                  <Battery size={12} /> {d.battery}%
                </span>
              )}
              {d.queue_size > 0 && (
                <span className="flex items-center gap-1 text-amber-400">
                  <Cpu size={12} /> {d.queue_size} queued
                </span>
              )}
              {d.appium_port && (
                <span className="font-mono">Appium :{d.appium_port}</span>
              )}
            </div>

            {/* ── Warm Schedule (chỉ hiện nếu có TikTok account) ── */}
            {d.connected && hasTiktok(d) && (
              <WarmSchedule deviceId={d.device_id} />
            )}

            {/* ── Actions ── */}
            <div className="flex gap-2 pt-1 border-t border-[var(--bg-border)]">
              <button
                onClick={() => forceStop(d.device_id)}
                disabled={loading[d.device_id] || !d.connected}
                className="btn-secondary text-xs"
              >
                <StopCircle size={12} />
                {loading[d.device_id] ? 'Stopping...' : 'Force Stop TikTok'}
              </button>
            </div>
          </div>
        ))}

        {devices.length === 0 && (
          <div className="card p-10 text-center text-[var(--text-muted)] text-sm">
            Không có device nào trong config
          </div>
        )}
      </div>
    </div>
  )
}