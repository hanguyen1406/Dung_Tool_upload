import { useEffect, useRef, useState } from 'react'
import { usePolling } from '../hooks/usePolling'
import { Terminal, X, ChevronDown } from 'lucide-react'

// Màu theo nội dung log
function classify(line) {
  if (/✅|▶|🌱|started|ready|success/i.test(line))  return 'text-emerald-400'
  if (/❌|crash|error|thất bại|failed/i.test(line))  return 'text-red-400'
  if (/⚠️|timeout|warn/i.test(line))                 return 'text-amber-400'
  if (/🔍|📥|📦|polling|enqueue/i.test(line))        return 'text-blue-400'
  return 'text-[var(--text-secondary)]'
}

export default function LiveLog({ fetchLogs, enabled = true, maxLines = 150 }) {
  // fetchLogs: async function trả về array of string
  const [logs,    setLogs]    = useState([])
  const [visible, setVisible] = useState(true)
  const [pinned,  setPinned]  = useState(true)
  const prevCountRef          = useRef(0)
  const bottomRef             = useRef(null)

  const load = async () => {
    if (!fetchLogs) return
    try {
      const incoming = await fetchLogs()
      if (!Array.isArray(incoming)) return
      if (incoming.length === prevCountRef.current) return
      prevCountRef.current = incoming.length
      setLogs(incoming.slice(-maxLines))
    } catch (_) {}
  }

  usePolling(load, 2500, enabled)
  useEffect(() => { load() }, []) // eslint-disable-line

  useEffect(() => {
    if (pinned) bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [logs, pinned])

  if (!visible) return (
    <button
      onClick={() => setVisible(true)}
      className="fixed bottom-4 right-4 flex items-center gap-2 px-3 py-1.5
                 bg-[var(--bg-surface)] border border-[var(--bg-border)] rounded text-xs
                 text-[var(--text-secondary)] hover:text-[var(--text-primary)] z-10"
    >
      <Terminal size={12} /> Live Log
    </button>
  )

  return (
    <div className="border-t border-[var(--bg-border)] bg-[var(--bg-base)]">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-2 border-b border-[var(--bg-border)]">
        <div className="flex items-center gap-2 text-xs text-[var(--text-secondary)]">
          <Terminal size={12} className="text-emerald-400" />
          <span className="font-mono font-semibold">LIVE LOG</span>
          <span className="text-[var(--text-muted)]">— {logs.length} lines</span>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setPinned(p => !p)}
            className={`text-xs px-2 py-0.5 rounded border transition-colors
              ${pinned
                ? 'border-emerald-500/40 text-emerald-400 bg-emerald-500/10'
                : 'border-[var(--bg-border)] text-[var(--text-muted)]'}`}
          >
            {pinned ? '⏬ Auto-scroll' : '⏸ Paused'}
          </button>
          <button
            onClick={() => { setLogs([]); prevCountRef.current = 0 }}
            className="text-[var(--text-muted)] hover:text-[var(--text-secondary)]"
          >
            <X size={13} />
          </button>
          <button
            onClick={() => setVisible(false)}
            className="text-[var(--text-muted)] hover:text-[var(--text-secondary)]"
          >
            <ChevronDown size={13} />
          </button>
        </div>
      </div>

      {/* Lines */}
      <div className="h-40 overflow-y-auto px-4 py-2 font-mono text-xs space-y-0.5">
        {logs.length === 0
          ? <span className="text-[var(--text-muted)]">Chờ log...</span>
          : logs.map((line, i) => (
            <div key={i} className={`leading-relaxed ${classify(line)}`}>{line}</div>
          ))}
        <div ref={bottomRef} />
      </div>
    </div>
  )
}