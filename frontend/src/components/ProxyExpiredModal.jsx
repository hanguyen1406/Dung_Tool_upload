import { useState } from 'react'
import {
  AlertTriangle, Shield, Calendar, RefreshCw,
  X, CheckCircle, Loader2, Info,
} from 'lucide-react'

const REASON_MSG = {
  date_expired:      'Proxy đã hết hạn thuê theo ngày',
  connection_failed: 'Proxy không kết nối được',
  unknown:           'Proxy không khả dụng',
}

export default function ProxyExpiredModal({ email, proxy, reason, message, onRetry, onClose }) {
  const [proxyStr,    setProxyStr]    = useState('')
  const [expiryDate,  setExpiryDate]  = useState('')
  const [loading,     setLoading]     = useState(false)
  const [done,        setDone]        = useState(false)
  const [error,       setError]       = useState('')
  const [testLoading, setTestLoading] = useState(false)
  const [testResult,  setTestResult]  = useState(null)  // null | 'ok' | 'dead'

  // ── Test proxy trước khi lưu ──
  const testProxy = async () => {
    if (!proxyStr.trim()) { setError('Nhập proxy trước khi test'); return }
    setTestLoading(true); setTestResult(null)
    try {
      const r = await fetch('/api/accounts/check-proxy', {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ proxy_str: proxyStr.trim() }),
      })
      const data = await r.json()
      setTestResult(data.alive ? 'ok' : 'dead')
    } catch {
      setTestResult('dead')
    } finally { setTestLoading(false) }
  }

  // ── Lưu proxy mới + retry ──
  const handleUpdate = async () => {
    if (!proxyStr.trim()) { setError('Vui lòng nhập proxy mới'); return }
    setLoading(true); setError('')
    try {
      const r = await fetch('/api/accounts/update-proxy', {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({
          email,
          proxy_str:   proxyStr.trim(),
          expiry_date: expiryDate || '',
        }),
      })
      const data = await r.json()
      if (data.status !== 'success') throw new Error(data.message)

      setDone(true)
      // Đợi 1s → retry action
      setTimeout(() => {
        onClose()
        if (onRetry) onRetry()
      }, 1000)
    } catch (e) {
      setError('Lỗi: ' + e.message)
    } finally { setLoading(false) }
  }

  return (
    <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center z-50 p-4"
         onClick={e => e.target === e.currentTarget && onClose()}>
      <div className="card max-w-md w-full animate-fade-up shadow-2xl shadow-black/50 overflow-hidden">

        {/* ── Accent bar ── */}
        <div className="h-1 bg-gradient-to-r from-amber-500 via-orange-500 to-red-500" />

        {/* ── Header ── */}
        <div className="px-5 py-4 border-b border-[var(--bg-border)] flex items-start gap-3">
          <div className="w-10 h-10 rounded-xl bg-amber-500/10 border border-amber-500/20
                          flex items-center justify-center shrink-0">
            <Shield size={18} className="text-amber-400" />
          </div>
          <div className="flex-1 min-w-0">
            <h2 className="font-display font-bold text-[var(--text-primary)]">
              Proxy Hết Hạn
            </h2>
            <p className="text-xs text-[var(--text-muted)] mt-0.5">
              {REASON_MSG[reason] || message}
            </p>
          </div>
          <button onClick={onClose} className="btn-icon p-1.5 shrink-0">
            <X size={14} />
          </button>
        </div>

        {/* ── Body ── */}
        <div className="p-5 space-y-4">
          {/* Account + proxy info */}
          <div className="rounded-lg border border-[var(--bg-border)] bg-[var(--bg-surface)] p-3 space-y-1.5">
            <div className="flex items-center gap-2 text-xs">
              <span className="text-[var(--text-muted)] w-14 shrink-0">Account</span>
              <span className="font-mono text-blue-400 truncate">{email}</span>
            </div>
            {proxy && (
              <div className="flex items-center gap-2 text-xs">
                <span className="text-[var(--text-muted)] w-14 shrink-0">Proxy cũ</span>
                <span className="font-mono text-red-400/80 truncate line-through">{proxy}</span>
              </div>
            )}
            <div className="flex items-center gap-1.5 text-xs text-amber-400 pt-0.5">
              <AlertTriangle size={11} />
              {reason === 'date_expired'
                ? 'Đã quá hạn thuê — cần gia hạn hoặc đổi proxy mới'
                : 'Proxy không phản hồi — có thể đã hết hạn hoặc bị block'}
            </div>
          </div>

          {/* Proxy input */}
          <div className="space-y-1.5">
            <label className="text-xs font-medium text-[var(--text-secondary)]">
              Proxy mới <span className="text-red-400">*</span>
            </label>
            <div className="flex gap-2">
              <input
                className="input flex-1 font-mono text-xs"
                placeholder="host:port:user:pass  hoặc  socks5://user:pass@host:port"
                value={proxyStr}
                onChange={e => { setProxyStr(e.target.value); setTestResult(null) }}
              />
              <button
                onClick={testProxy}
                disabled={testLoading || !proxyStr.trim()}
                className="btn-secondary px-3 shrink-0 text-xs"
                title="Test proxy"
              >
                {testLoading
                  ? <Loader2 size={12} className="animate-spin" />
                  : 'Test'}
              </button>
            </div>
            {/* Test result indicator */}
            {testResult && (
              <div className={`flex items-center gap-1.5 text-xs ${
                testResult === 'ok' ? 'text-accent-green' : 'text-red-400'
              }`}>
                {testResult === 'ok'
                  ? <><CheckCircle size={11} /> Proxy hoạt động tốt</>
                  : <><AlertTriangle size={11} /> Proxy không kết nối được — kiểm tra lại</>}
              </div>
            )}
          </div>

          {/* Expiry date */}
          <div className="space-y-1.5">
            <label className="text-xs font-medium text-[var(--text-secondary)] flex items-center gap-1.5">
              <Calendar size={11} />
              Ngày hết hạn mới
              <span className="text-[var(--text-muted)] font-normal">(tùy chọn)</span>
            </label>
            <input
              type="date"
              className="input text-sm w-full"
              value={expiryDate}
              min={new Date().toISOString().split('T')[0]}
              onChange={e => setExpiryDate(e.target.value)}
            />
            {expiryDate && (
              <p className="text-xs text-blue-400 flex items-center gap-1">
                <Info size={10} />
                Hệ thống sẽ tự cảnh báo khi proxy sắp hết hạn
              </p>
            )}
          </div>

          {/* Formats hint */}
          <div className="rounded-lg bg-[var(--bg-surface)] border border-[var(--bg-border)] p-3">
            <p className="text-xs text-[var(--text-muted)] mb-1.5 font-medium">Format hỗ trợ:</p>
            <div className="space-y-1 font-mono text-xs text-[var(--text-secondary)]">
              <p>171.252.44.123:49085:username:password</p>
              <p>socks5://username:password@host:port</p>
              <p>http://username:password@host:port</p>
            </div>
          </div>

          {/* Error */}
          {error && (
            <div className="flex items-center gap-2 text-xs text-red-400
                            bg-red-500/5 border border-red-500/20 rounded-lg px-3 py-2">
              <AlertTriangle size={11} className="shrink-0" />
              {error}
            </div>
          )}

          {/* Success */}
          {done && (
            <div className="flex items-center gap-2 text-sm text-accent-green
                            bg-emerald-500/5 border border-emerald-500/20 rounded-lg px-3 py-2">
              <CheckCircle size={14} />
              Cập nhật thành công! Đang tiếp tục...
            </div>
          )}
        </div>

        {/* ── Footer ── */}
        <div className="px-5 py-4 border-t border-[var(--bg-border)] flex items-center justify-between gap-3">
          <p className="text-xs text-[var(--text-muted)]">
            Proxy sẽ được lưu vào DB cho account này
          </p>
          <div className="flex gap-2 shrink-0">
            <button onClick={onClose} className="btn-secondary" disabled={loading}>
              Bỏ qua
            </button>
            <button
              onClick={handleUpdate}
              disabled={loading || done || !proxyStr.trim()}
              className="btn-primary"
            >
              {loading
                ? <><Loader2 size={13} className="animate-spin" /> Đang lưu...</>
                : done
                ? <><CheckCircle size={13} /> Đã lưu</>
                : <><RefreshCw size={13} /> Cập nhật & Tiếp tục</>}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}