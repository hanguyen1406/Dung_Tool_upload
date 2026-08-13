import { useState, useEffect } from 'react'
import StatusBadge from '../components/StatusBadge'
import { Facebook as FbIcon, RefreshCw } from 'lucide-react'

export default function Facebook() {
  const [accounts, setAccounts] = useState([])
  const [loading, setLoading]   = useState(true)

  const load = async () => {
    try {
      const r = await fetch('/api/fb/accounts')
      if (r.ok) setAccounts(await r.json())
    } catch (_) {} finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  return (
    <div className="p-6 space-y-6 animate-fade-up">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-display font-bold text-xl text-text-primary flex items-center gap-2">
            <FbIcon size={18} className="text-accent-blue" />
            Facebook Accounts
          </h1>
          <p className="text-xs text-text-secondary mt-1">{accounts.length} accounts</p>
        </div>
        <button onClick={load} className="btn-ghost p-2">
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
        </button>
      </div>

      <div className="card">
        <table className="w-full text-sm">
          <thead className="border-b border-bg-border">
            <tr className="text-xs text-text-secondary">
              <th className="px-5 py-2.5 text-left font-medium">Email</th>
              <th className="px-3 py-2.5 text-left font-medium">Họ tên</th>
              <th className="px-3 py-2.5 text-left font-medium">FB Pass</th>
              <th className="px-3 py-2.5 text-left font-medium">Status</th>
              <th className="px-3 py-2.5 text-left font-medium">Profile ID</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-bg-border">
            {accounts.length === 0 ? (
              <tr><td colSpan={5} className="px-5 py-10 text-center text-text-muted text-sm">
                {loading ? 'Đang tải...' : 'Chưa có FB account nào'}
              </td></tr>
            ) : accounts.map(acc => (
              <tr key={acc.email} className="hover:bg-bg-hover transition-colors">
                <td className="px-5 py-2.5 font-mono text-xs text-text-primary">{acc.email}</td>
                <td className="px-3 py-2.5 text-xs text-text-secondary">{acc.full_name || '—'}</td>
                <td className="px-3 py-2.5 font-mono text-xs text-text-muted">
                  {acc.fb_password ? '••••••••' : '—'}
                </td>
                <td className="px-3 py-2.5"><StatusBadge status={acc.status} /></td>
                <td className="px-3 py-2.5 font-mono text-xs text-text-muted">
                  {acc.ads_profile_id || '—'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
