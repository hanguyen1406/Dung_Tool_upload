import { useState, useEffect } from 'react'
import { api } from '../api'
import { usePolling } from '../hooks/usePolling'
import { useProxyCheck } from '../hooks/useProxyCheck'
import StatusBadge from '../components/StatusBadge'
import ProxyExpiredModal from '../components/ProxyExpiredModal'
import { Flame, Play, RefreshCw, ChevronRight, Loader2 } from 'lucide-react'

function WarmupProgress({ day }) {
  return (
    <div className="flex items-center gap-1.5">
      {[1,2,3].map(d => (
        <div key={d} className={`w-8 h-8 rounded-full border-2 flex items-center justify-center text-xs font-mono
          ${d < day  ? 'border-accent-green bg-accent-green/10 text-accent-green' :
            d === day ? 'border-blue-500 bg-blue-500/10 text-blue-400 animate-pulse' :
                       'border-[var(--bg-border)] text-[var(--text-muted)]'}`}>
          {d < day ? '✓' : d}
        </div>
      ))}
      <span className={`ml-1 text-xs font-medium ${
        day >= 3 ? 'text-accent-green' : 'text-[var(--text-secondary)]'
      }`}>
        {day === 0 ? 'Chưa bắt đầu' : day >= 3 ? 'Sẵn sàng ✓' : `Ngày ${day}/3`}
      </span>
    </div>
  )
}

export default function Warmup() {
  const [accounts, setAccounts] = useState([])
  const [loading, setLoading]   = useState(true)
  const [running, setRunning]   = useState(false)

  // Proxy expiry check — áp dụng cho Login + Warmup, KHÔNG áp dụng Registration
  const { checkProxy, proxyModal: expiredModal, closeModal: closeExpiredModal } = useProxyCheck()

  const load = async () => {
    try {
      const all = await api.getAccounts()
      // Lấy tất cả accounts trong pipeline warmup
      // Bao gồm logged_in/success — nick đã login được nhưng chưa nuôi xong
      const WARMUP_EXCLUDE = ['tiktok_reg_failed','fb_reg_failed','otp_failed','outlook_failed','login_failed']
      const warm = (all || []).filter(a => {
        const s = (a.status || '').toLowerCase()
        if (WARMUP_EXCLUDE.includes(s)) return false
        const d = a.warmup_day
        // Có warmup_day hợp lệ (kể cả 0) hoặc status trong pipeline
        return (d !== undefined && d !== null) ||
               ['created','warming','ready','pending','logged_in','success','live'].includes(s)
      })
      setAccounts(warm)
    } catch (_) {} finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])
  usePolling(load, 6000)

  const byDay = (d) => accounts.filter(a => (a.warmup_day || 0) === d)

  // Chạy warmup — kiểm tra proxy từng account trước
  const runWarmup = async (day) => {
    setRunning(true)
    const dayAccs = byDay(day - 1)
    for (const acc of dayAccs) {
      if (!acc.email) continue
      // onRetry = () => runWarmup(day) → sau khi update proxy sẽ warmup lại
      const ok = await checkProxy(acc.email, () => runWarmup(day))
      if (!ok) { setRunning(false); return }
    }
    try {
      await api.startWarmup({ day })
    } catch (e) {
      alert(`Lỗi: ${e.message}`)
    } finally {
      setRunning(false)
      load()
    }
  }

  const createProfiles = async () => {
    setRunning(true)
    try { await api.createProfiles({}) }
    catch (e) { alert(e.message) }
    finally { setRunning(false); load() }
  }

  return (
    <div className="p-6 space-y-6 animate-fade-up">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-display font-bold text-xl text-[var(--text-primary)] flex items-center gap-2">
            <Flame size={18} className="text-accent-amber" />
            Warmup Manager
          </h1>
          <p className="text-xs text-[var(--text-muted)] mt-1">
            Nuôi profile 3 ngày trước khi đăng ký · Proxy được kiểm tra tự động
          </p>
        </div>
        <button onClick={load} className="btn-icon">
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
        </button>
      </div>

      {/* Flow diagram */}
      <div className="card p-5">
        <p className="text-xs font-medium text-[var(--text-secondary)] mb-4">Pipeline</p>
        <div className="flex items-center gap-2 flex-wrap text-xs">
          {[
            { label: 'Tạo Profile',    day: 0, color: 'bg-blue-500/10 border-blue-500/30 text-blue-400',     count: byDay(0).length },
            { label: 'Nuôi Ngày 1',    day: 1, color: 'bg-amber-500/10 border-amber-500/30 text-amber-400',  count: byDay(1).length },
            { label: 'Nuôi Ngày 2',    day: 2, color: 'bg-amber-500/10 border-amber-500/30 text-amber-400',  count: byDay(2).length },
            { label: 'Nuôi Ngày 3',    day: 3, color: 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400', count: byDay(3).length },
            { label: 'Sẵn sàng reg',   day: 4, color: 'bg-blue-600/10 border-blue-600/30 text-blue-500',     count: accounts.filter(a=>a.status==='ready').length },
          ].map((step, i, arr) => (
            <div key={step.day} className="flex items-center gap-2">
              <div className={`border rounded-lg px-4 py-2.5 text-center min-w-[88px]
                ${step.count > 0 ? step.color : 'bg-[var(--bg-surface)] border-[var(--bg-border)] text-[var(--text-muted)]'}`}>
                <div className="text-lg font-display font-bold tabular-nums">{step.count}</div>
                <div className="text-xs mt-0.5 opacity-80">{step.label}</div>
              </div>
              {i < arr.length - 1 && <ChevronRight size={14} className="text-[var(--text-muted)] shrink-0" />}
            </div>
          ))}
        </div>
      </div>

      {/* Actions */}
      <div className="card p-5 space-y-3">
        <h2 className="text-sm font-medium text-[var(--text-primary)]">Chạy thủ công</h2>
        <div className="flex flex-wrap gap-2">
          <button onClick={createProfiles} disabled={running}
            className="btn-secondary border-blue-500/30 text-blue-400 hover:bg-blue-500/10">
            <Play size={13} /> Tạo Profile (Ngày 0)
          </button>
          {[1,2,3].map(d => (
            <button key={d} onClick={() => runWarmup(d)} disabled={running}
              className={`btn-secondary flex items-center gap-1.5
                ${d === 3
                  ? 'border-emerald-500/30 text-emerald-400 hover:bg-emerald-500/10'
                  : 'border-amber-500/30 text-amber-400 hover:bg-amber-500/10'}`}>
              <Flame size={13} />
              Nuôi Ngày {d}
              <span className="ml-1 opacity-60 text-xs">({byDay(d-1).length})</span>
            </button>
          ))}
        </div>
        {running && (
          <div className="flex items-center gap-2 text-xs text-blue-400">
            <Loader2 size={12} className="animate-spin" />
            Đang chạy — proxy sẽ được kiểm tra tự động...
          </div>
        )}
      </div>

      {/* Account list */}
      <div className="card">
        <div className="px-5 py-3 border-b border-[var(--bg-border)]">
          <h2 className="text-sm font-medium text-[var(--text-primary)]">
            Danh sách warmup ({accounts.length})
          </h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="border-b border-[var(--bg-border)]">
              <tr className="text-xs text-[var(--text-muted)]">
                <th className="th">Email</th>
                <th className="th">Status</th>
                <th className="th">Tiến độ</th>
                <th className="th">Profile ID</th>
                <th className="th">Cookies</th>
                <th className="th">Proxy</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--bg-border)]">
              {accounts.length === 0 ? (
                <tr><td colSpan={6} className="px-5 py-10 text-center text-[var(--text-muted)] text-sm">
                  {loading ? <span className="flex items-center justify-center gap-2"><Loader2 size={14} className="animate-spin" />Đang tải...</span>
                           : 'Không có account đang warmup'}
                </td></tr>
              ) : accounts.map(acc => {
                const snap = typeof acc.warmup_cookie === 'string'
                  ? (() => { try { return JSON.parse(acc.warmup_cookie) } catch { return {} } })()
                  : (acc.warmup_cookie || {})
                const cookieCount = snap.count || 0
                const proxyInfo = (() => {
                  try {
                    const p = typeof acc.proxy === 'string' ? JSON.parse(acc.proxy) : acc.proxy
                    return p?.server || p?.raw || ''
                  } catch { return '' }
                })()

                return (
                  <tr key={acc.email || acc.id} className="table-row-hover">
                    <td className="td font-mono text-xs text-[var(--text-primary)]">{acc.email}</td>
                    <td className="td"><StatusBadge status={acc.status} /></td>
                    <td className="td"><WarmupProgress day={acc.warmup_day || 0} /></td>
                    <td className="td font-mono text-xs text-[var(--text-muted)]">{acc.ads_profile_id || '—'}</td>
                    <td className="td text-xs">
                      {cookieCount > 0
                        ? <span className="text-accent-green">{cookieCount}</span>
                        : <span className="text-[var(--text-muted)]">—</span>}
                    </td>
                    <td className="td font-mono text-xs text-[var(--text-muted)] max-w-[140px] truncate">
                      {proxyInfo || '—'}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Proxy Expired Modal */}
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
    </div>
  )
}