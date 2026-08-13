import { useState } from 'react'
import { ArrowLeftRight, Zap, Upload, X } from 'lucide-react'

// Đổi URL này nếu tool browser chạy port khác
const BROWSER_TOOL_URL = 'http://localhost:5000'
const UPLOAD_TOOL_URL  = 'http://localhost:5173'  // chính nó

const tools = [
  {
    id:    'upload',
    label: 'Upload Tool',
    desc:  'TikTok & Facebook',
    icon:  Upload,
    url:   UPLOAD_TOOL_URL,
    color: 'text-blue-400',
    bg:    'bg-blue-500/10 border-blue-500/20',
    dot:   'bg-blue-400',
    current: true,
  },
  {
    id:    'browser',
    label: 'Browser Tool',
    desc:  'Reg & Warmup',
    icon:  Zap,
    url:   BROWSER_TOOL_URL,
    color: 'text-amber-400',
    bg:    'bg-amber-500/10 border-amber-500/20',
    dot:   'bg-amber-400',
    current: false,
  },
]

export default function FloatingSwitch() {
  const [open, setOpen] = useState(false)

  return (
    <div className="fixed bottom-5 right-5 z-50 flex flex-col items-end gap-2">

      {/* Tool menu */}
      {open && (
        <div className="flex flex-col gap-2 animate-fade-up mb-1">
          {tools.map(t => {
            const Icon = t.icon
            return (
              <a
                key={t.id}
                href={t.url}
                target={t.current ? '_self' : '_blank'}
                rel="noopener noreferrer"
                onClick={() => setOpen(false)}
                className={`flex items-center gap-3 px-4 py-3 rounded-xl border
                            bg-[var(--bg-surface)] ${t.bg}
                            shadow-lg shadow-black/30 backdrop-blur-sm
                            hover:scale-[1.02] transition-transform min-w-[180px]`}
              >
                <div className={`w-8 h-8 rounded-lg flex items-center justify-center
                                 border ${t.bg}`}>
                  <Icon size={15} className={t.color} />
                </div>
                <div className="flex-1 min-w-0">
                  <div className={`text-sm font-semibold ${t.color}`}>{t.label}</div>
                  <div className="text-xs text-[var(--text-muted)]">{t.desc}</div>
                </div>
                {t.current && (
                  <span className="text-[10px] px-1.5 py-0.5 rounded-full
                                   bg-blue-500/20 text-blue-400 border border-blue-500/30 font-mono shrink-0">
                    here
                  </span>
                )}
              </a>
            )
          })}
        </div>
      )}

      {/* Toggle button */}
      <button
        onClick={() => setOpen(o => !o)}
        className={`w-11 h-11 rounded-full shadow-lg shadow-black/40 flex items-center justify-center
                    transition-all duration-200 border
                    ${open
                      ? 'bg-[var(--bg-surface)] border-[var(--bg-border)] rotate-180 text-[var(--text-secondary)]'
                      : 'bg-blue-600 border-blue-500 hover:bg-blue-500 text-white'
                    }`}
        title="Switch tool"
      >
        {open
          ? <X size={16} />
          : <ArrowLeftRight size={16} />
        }
      </button>
    </div>
  )
}