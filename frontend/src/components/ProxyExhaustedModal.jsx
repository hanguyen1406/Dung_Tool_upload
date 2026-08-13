import { useState } from 'react'
import { AlertTriangle, Upload, RefreshCw, X, FileText, CheckCircle } from 'lucide-react'

export default function ProxyExhaustedModal({ email, onRetry, onClose }) {
  const [proxyText, setProxyText] = useState('')
  const [file, setFile]           = useState(null)
  const [loading, setLoading]     = useState(false)
  const [done, setDone]           = useState(false)
  const [error, setError]         = useState('')

  const handleFile = async (f) => {
    setFile(f)
    const text = await f.text()
    setProxyText(text.trim())
  }

  const handleReload = async () => {
    const lines = proxyText.trim().split('\n').filter(l => l.trim())
    if (!lines.length) { setError('Vui lòng nhập ít nhất 1 proxy'); return }

    setLoading(true); setError('')
    try {
      const r = await fetch('/api/proxies/reload', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content: proxyText }),
      })
      const data = await r.json()

      if (data.status === 'success') {
        setDone(true)
        // Đợi 1s rồi retry login
        setTimeout(() => {
          onRetry(email)
          onClose()
        }, 1200)
      } else {
        setError(data.message || 'Lỗi không xác định')
      }
    } catch (e) {
      setError('Không kết nối được server: ' + e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center z-50 p-4"
         onClick={e => e.target === e.currentTarget && onClose()}>
      <div className="card max-w-md w-full animate-fade-up shadow-2xl shadow-black/50">

        {/* Header */}
        <div className="px-5 py-4 border-b border-[var(--bg-border)] flex items-start gap-3">
          <div className="w-9 h-9 rounded-lg bg-amber-500/10 border border-amber-500/20
                          flex items-center justify-center shrink-0 mt-0.5">
            <AlertTriangle size={16} className="text-amber-400" />
          </div>
          <div className="flex-1">
            <h2 className="font-display font-bold text-[var(--text-primary)]">
              Đã hết Proxy
            </h2>
            <p className="text-xs text-[var(--text-muted)] mt-0.5">
              Không tìm thấy proxy khả dụng để tạo profile AdsPower
            </p>
          </div>
          <button onClick={onClose} className="btn-icon p-1.5 shrink-0">
            <X size={14} />
          </button>
        </div>

        {/* Body */}
        <div className="p-5 space-y-4">
          {/* Info box */}
          <div className="px-3 py-2.5 rounded-lg bg-amber-500/5 border border-amber-500/20 text-xs
                          text-amber-300 leading-relaxed">
            <span className="font-mono text-amber-400">{email}</span>
            <br />
            File <span className="font-mono">proxies.txt</span> đã dùng hết.
            Nhập proxy mới bên dưới để tiếp tục.
          </div>

          {/* Dropzone */}
          <label className="dropzone cursor-pointer">
            <input type="file" accept=".txt,.csv" className="sr-only"
              onChange={e => { const f = e.target.files[0]; if (f) handleFile(f) }} />
            {file ? (
              <div className="flex items-center gap-3">
                <FileText size={18} className="text-blue-500" />
                <div>
                  <p className="text-sm font-medium text-[var(--text-primary)]">{file.name}</p>
                  <p className="text-xs text-[var(--text-muted)]">
                    {proxyText.split('\n').filter(Boolean).length} proxies
                  </p>
                </div>
              </div>
            ) : (
              <>
                <Upload size={18} className="text-[var(--text-muted)]" />
                <span className="text-sm text-[var(--text-secondary)]">
                  Upload file proxy <span className="text-blue-500">(.txt, .csv)</span>
                </span>
              </>
            )}
          </label>

          {/* Textarea */}
          <div className="space-y-1.5">
            <label className="text-xs text-[var(--text-secondary)] font-medium">
              Hoặc nhập tay
            </label>
            <textarea
              className="input h-32 resize-none font-mono text-xs"
              placeholder={
                "171.252.44.123:49085:user:pass\n" +
                "socks5://user:pass@host:port\n" +
                "host:port:user:pass"
              }
              value={proxyText}
              onChange={e => setProxyText(e.target.value)}
            />
            {proxyText && (
              <p className="text-xs text-blue-500">
                {proxyText.trim().split('\n').filter(Boolean).length} proxies sẽ được nạp
              </p>
            )}
          </div>

          {/* Error */}
          {error && (
            <p className="text-xs text-red-400 flex items-center gap-1.5">
              <AlertTriangle size={11} /> {error}
            </p>
          )}

          {/* Success */}
          {done && (
            <div className="flex items-center gap-2 text-sm text-accent-green">
              <CheckCircle size={14} />
              Nạp proxy thành công! Đang retry login...
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-5 py-4 border-t border-[var(--bg-border)] flex items-center justify-between gap-3">
          <p className="text-xs text-[var(--text-muted)]">
            Proxy sẽ được lưu vào <span className="font-mono">proxies.txt</span>
          </p>
          <div className="flex gap-2">
            <button onClick={onClose} className="btn-secondary">Bỏ qua</button>
            <button onClick={handleReload} disabled={loading || done || !proxyText.trim()}
              className="btn-primary">
              {loading
                ? <><RefreshCw size={13} className="animate-spin" /> Đang nạp...</>
                : <><RefreshCw size={13} /> Nạp & Retry</>}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}