import { useState, useEffect } from 'react'
import { uploadApi } from '../../api'
import { usePolling } from '../../hooks/usePolling'
import StatusBadge from '../../components/StatusBadge'
import Toast, { useToast } from '../../components/Toast'
import LiveLog from '../../components/LiveLog'
import { Play, Square, RotateCcw, Search, Clock, Layers, Smartphone, AlertCircle } from 'lucide-react'

function StatCard({ label, value, icon: Icon, color }) {
  return (
    <div className="card p-4 flex items-center gap-4">
      <div className={`w-10 h-10 rounded-lg flex items-center justify-center bg-[var(--bg-hover)] ${color}`}>
        <Icon size={18} />
      </div>
      <div>
        <p className="text-2xl font-bold text-[var(--text-primary)] font-mono">{value ?? '—'}</p>
        <p className="text-xs text-[var(--text-muted)]">{label}</p>
      </div>
    </div>
  )
}

export default function UploadDashboard() {
  const [status,   setStatus]   = useState(null)
  const [devices,  setDevices]  = useState([])
  const [interval, setIv]       = useState('')
  const [loading,  setLoading]  = useState({})
  const { toast, show }         = useToast()

  const load = async () => {
    try {
      const [s, d] = await Promise.all([uploadApi.schedulerStatus(), uploadApi.listDevices()])
      setStatus(s)
      setDevices(d)
    } catch (e) { console.error(e) }
  }

  useEffect(() => { load() }, [])
  usePolling(load, 5000)

  const act = async (key, fn) => {
    setLoading(l => ({ ...l, [key]: true }))
    try {
      const r = await fn()
      show(r.status || r.msg || 'OK ✅')
      await load()
    } catch (e) { show(e.message, 'err') }
    finally { setLoading(l => ({ ...l, [key]: false })) }
  }

  const busySet    = new Set(status?.busy_devices || [])
  const totalQueue = devices.reduce((s, d) => s + (d.queue_size || 0), 0)

  return (
    <div className="flex flex-col h-full">
      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        <Toast toast={toast} />

        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-xl font-bold text-[var(--text-primary)]">Upload Dashboard</h1>
            <p className="text-xs text-[var(--text-muted)] mt-0.5">TikTok & Facebook scheduler</p>
          </div>
          <StatusBadge status={status?.running ? 'running' : 'stopped'} />
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard label="Devices"       value={devices.length}      icon={Smartphone}  color="text-blue-400" />
          <StatCard label="Queued tasks"  value={totalQueue}          icon={Layers}      color="text-amber-400" />
          <StatCard label="Poll interval" value={status?.poll_interval ? `${status.poll_interval}s` : '—'} icon={Clock} color="text-purple-400" />
          <StatCard label="Pending rows"  value={status?.queued_videos ?? '—'} icon={AlertCircle} color="text-emerald-400" />
        </div>

        {/* Controls */}
        <div className="card p-5 space-y-4">
          <h2 className="text-xs font-semibold text-[var(--text-muted)] uppercase tracking-wider">Control</h2>
          <div className="flex flex-wrap gap-3">
            <button onClick={() => act('start', uploadApi.schedulerStart)}
                    disabled={loading.start || status?.running} className="btn-primary">
              <Play size={14} />{loading.start ? 'Starting...' : 'Start'}
            </button>
            <button onClick={() => act('stop', uploadApi.schedulerStop)}
                    disabled={loading.stop || !status?.running} className="btn-secondary">
              <Square size={14} />{loading.stop ? 'Stopping...' : 'Stop'}
            </button>
            <button onClick={() => act('restart', uploadApi.schedulerRestart)}
                    disabled={loading.restart} className="btn-secondary">
              <RotateCcw size={14} className={loading.restart ? 'animate-spin' : ''} />Restart
            </button>
            <button onClick={() => act('poll', uploadApi.schedulerPoll)}
                    disabled={loading.poll || !status?.running} className="btn-secondary">
              <Search size={14} />Force Poll
            </button>
          </div>
          <div className="flex items-center gap-3">
            <label className="text-xs text-[var(--text-secondary)] shrink-0">Poll interval (s)</label>
            <input type="number" min="10" placeholder={status?.poll_interval || 60}
                   value={interval} onChange={e => setIv(e.target.value)} className="input w-24 text-sm" />
            <button className="btn-secondary text-xs" onClick={() => {
              const v = parseInt(interval)
              if (!v || v < 10) return show('Tối thiểu 10s', 'err')
              act('iv', () => uploadApi.schedulerInterval(v))
              setIv('')
            }}>Set</button>
          </div>
        </div>

        {/* Device queue list */}
        {devices.length > 0 && (
          <div className="card p-5 space-y-3">
            <h2 className="text-xs font-semibold text-[var(--text-muted)] uppercase tracking-wider">Device Queues</h2>
            <div className="space-y-2">
              {devices.map(d => (
                <div key={d.device_id}
                     className="flex items-center justify-between px-3 py-2.5 rounded-lg
                                bg-[var(--bg-hover)] border border-[var(--bg-border)]">
                  <div className="flex items-center gap-3">
                    <span className={`w-2 h-2 rounded-full ${d.connected ? 'bg-emerald-400' : 'bg-zinc-600'}`} />
                    <span className="text-sm font-medium">{d.name}</span>
                    <span className="text-xs text-[var(--text-muted)] font-mono hidden sm:block">{d.device_id}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    {busySet.has(d.device_id) && <StatusBadge status="busy" />}
                    {d.queue_size > 0 && (
                      <span className="text-xs px-2 py-0.5 rounded-full bg-blue-500/10
                                       text-blue-400 border border-blue-500/20 font-mono">
                        {d.queue_size} queued
                      </span>
                    )}
                    {d.battery != null && <span className="text-xs text-[var(--text-muted)]">🔋{d.battery}%</span>}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Live log pinned bottom */}
      <LiveLog
        fetchLogs={async () => {
          const s = await uploadApi.schedulerStatus()
          return s.logs || []
        }}
      />
    </div>
  )
}