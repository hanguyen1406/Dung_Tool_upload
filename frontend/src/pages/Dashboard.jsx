import { useState, useEffect } from 'react'
import { api } from '../api'
import { usePolling } from '../hooks/usePolling'
import { Users, Flame, CheckCircle, XCircle, Clock, Zap } from 'lucide-react'
import { Link } from 'react-router-dom'

function StatCard({ label, value, icon: Icon, color, to }) {
  const card = (
    <div className="card p-5 flex items-center gap-4 hover:border-bg-hover transition-colors">
      <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${color}`}>
        <Icon size={18} />
      </div>
      <div>
        <p className="text-2xl font-display font-bold text-text-primary tabular-nums">{value ?? '—'}</p>
        <p className="text-xs text-text-secondary mt-0.5">{label}</p>
      </div>
    </div>
  )
  return to ? <Link to={to}>{card}</Link> : card
}

export default function Dashboard() {
  const [stats, setStats] = useState({})
  const [history, setHistory] = useState([])

  const load = async () => {
    try {
      const [s, h] = await Promise.all([api.getStats(), api.getHistory()])
      setStats(s || {})
      setHistory((h || []).slice(0, 20))
    } catch (_) {}
  }

  useEffect(() => { load() }, [])
  usePolling(load, 5000)

  const cards = [
    { label: 'Tổng accounts',  value: stats.total,          icon: Users,        color: 'bg-accent-blue/10 text-accent-blue',   to: '/accounts' },
    { label: 'Đã thành công',  value: stats.success,        icon: CheckCircle,  color: 'bg-accent-green/10 text-accent-green', to: '/accounts' },
    { label: 'Đang nuôi',      value: stats.warming,        icon: Flame,        color: 'bg-accent-amber/10 text-accent-amber', to: '/warmup'   },
    { label: 'Sẵn sàng reg',   value: stats.ready,          icon: Zap,          color: 'bg-accent-purple/10 text-accent-purple', to: '/register' },
    { label: 'Thất bại',       value: stats.failed,         icon: XCircle,      color: 'bg-accent-red/10 text-accent-red'                       },
    { label: 'Proxy active',   value: stats.active_proxies, icon: Clock,        color: 'bg-bg-hover text-text-secondary'                         },
  ]

  return (
    <div className="p-6 space-y-6 animate-fade-up">
      <div>
        <h1 className="font-display font-bold text-xl text-text-primary">Dashboard</h1>
        <p className="text-sm text-text-secondary mt-1">Tổng quan hệ thống</p>
      </div>

      {/* Stats grid */}
      <div className="grid grid-cols-2 lg:grid-cols-3 gap-3">
        {cards.map(c => <StatCard key={c.label} {...c} />)}
      </div>

      {/* Recent log */}
      <div className="card">
        <div className="px-5 py-3 border-b border-bg-border">
          <h2 className="text-sm font-medium text-text-primary">Hoạt động gần đây</h2>
        </div>
        <div className="divide-y divide-bg-border">
          {history.length === 0 ? (
            <p className="px-5 py-8 text-center text-text-muted text-sm">Chưa có log</p>
          ) : history.map((l, i) => (
            <div key={i} className="px-5 py-2.5 flex items-center gap-4 text-sm hover:bg-bg-hover transition-colors">
              <span className="text-text-muted font-mono text-xs w-16 shrink-0">{l.time}</span>
              <span className={`text-xs w-16 shrink-0 ${
                l.status === 'Success' ? 'text-accent-green' :
                l.status === 'Failed'  ? 'text-accent-red'   :
                l.status === 'Warning' ? 'text-accent-amber' : 'text-accent-blue'
              }`}>{l.status}</span>
              <span className="text-text-secondary truncate">{l.action}</span>
              <span className="text-text-muted text-xs truncate ml-auto max-w-[200px]">{l.uid || l.target_uid}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
