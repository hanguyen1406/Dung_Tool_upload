import { NavLink, useNavigate } from 'react-router-dom'
import {
  LayoutDashboard, Users, Flame, Facebook,
  Terminal, Settings, ChevronRight, Sun, Moon,
  Zap, Rocket, Activity, Upload, Smartphone, Hash,
  ArrowLeftRight, UserCircle,
} from 'lucide-react'

const browserNav = [
  { to: '/',            icon: LayoutDashboard, label: 'Dashboard'   },
  { to: '/accounts',    icon: Users,           label: 'TikTok'      },
  { to: '/warmup',      icon: Flame,           label: 'Warmup'      },
  { to: '/warmup-tool', icon: Activity,        label: 'Warmup Tool' },
  { to: '/reg',         icon: Rocket,          label: 'Reg Manager' },
  { to: '/facebook',    icon: Facebook,        label: 'Facebook'    },
  { to: '/register',    icon: Terminal,        label: 'Đăng ký'     },
  { to: '/settings',    icon: Settings,        label: 'Cài đặt'     },
]

const uploadNav = [
  { to: '/upload',           icon: LayoutDashboard, label: 'Dashboard'  },
  { to: '/upload/accounts',  icon: UserCircle,      label: 'Accounts'   },
  { to: '/upload/devices',   icon: Smartphone,      label: 'Devices'    },
  { to: '/upload/settings',  icon: Settings,        label: 'Settings'   },
  { to: '/upload/ids',       icon: Hash,            label: 'TikTok IDs' },
]

const MODES = {
  browser: {
    nav:         browserNav,
    sublabel:    'v2.0 · SQLite',
    Icon:        Zap,
    iconBg:      'bg-blue-600 shadow-blue-600/40',
    serverDot:   'bg-emerald-500',
    serverLabel: 'Flask :5000',
    switchLabel: 'Upload Tool',
    SwitchIcon:  Upload,
    switchTo:    'upload',
    switchHome:  '/upload',
  },
  upload: {
    nav:         uploadNav,
    sublabel:    'Upload · :8000',
    Icon:        Upload,
    iconBg:      'bg-indigo-600 shadow-indigo-600/40',
    serverDot:   'bg-blue-400',
    serverLabel: 'FastAPI :8000',
    switchLabel: 'Browser Tool',
    SwitchIcon:  Zap,
    switchTo:    'browser',
    switchHome:  '/',
  },
}

export default function Sidebar({ dark, toggleDark, mode, onSwitchMode }) {
  const cfg      = MODES[mode] || MODES.browser
  const navigate = useNavigate()

  const handleSwitch = () => {
    onSwitchMode(cfg.switchTo)
    navigate(cfg.switchHome)
  }

  return (
    <aside className="w-[220px] shrink-0 flex flex-col h-screen sticky top-0
                      bg-[var(--bg-surface)] border-r border-[var(--bg-border)]
                      transition-colors duration-200">

      {/* Logo */}
      <div className="px-5 py-4 border-b border-[var(--bg-border)]">
        <div className="flex items-center gap-2.5">
          <div className={`w-8 h-8 rounded-lg flex items-center justify-center
                           shadow-lg ${cfg.iconBg}`}>
            <cfg.Icon size={15} className="text-white" />
          </div>
          <div>
            <span className="font-display font-bold text-[var(--text-primary)] text-sm tracking-wide">
              FARM<span className="text-blue-500">OS</span>
            </span>
            <p className="text-[10px] text-[var(--text-muted)] font-mono">{cfg.sublabel}</p>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 py-3 px-3 space-y-0.5 overflow-y-auto">
        {cfg.nav.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to} to={to} end={to === '/' || to === '/upload'}
            className={({ isActive }) =>
              `group flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm
               transition-all duration-150 relative overflow-hidden
               ${isActive
                 ? 'bg-blue-600/10 text-blue-500 border border-blue-500/20 font-medium'
                 : 'text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]'
               }`
            }
          >
            {({ isActive }) => (
              <>
                {isActive && (
                  <span className="absolute inset-y-0 left-0 w-0.5 bg-blue-500 rounded-full" />
                )}
                <Icon size={15} className="shrink-0" />
                <span>{label}</span>
                {isActive && <ChevronRight size={12} className="ml-auto opacity-50" />}
              </>
            )}
          </NavLink>
        ))}

        {/* Switch button */}
        <div className="pt-2 mt-1 border-t border-[var(--bg-border)]">
          <button
            onClick={handleSwitch}
            className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm
                       transition-all duration-150 group
                       text-[var(--text-secondary)] hover:bg-[var(--bg-hover)]
                       hover:text-[var(--text-primary)] border border-transparent
                       hover:border-[var(--bg-border)]"
          >
            <cfg.SwitchIcon size={15} className="shrink-0 text-blue-400" />
            <span className="flex-1 text-left">{cfg.switchLabel}</span>
            <ArrowLeftRight size={12} className="opacity-30 group-hover:opacity-70 transition-opacity" />
          </button>
        </div>
      </nav>

      {/* Footer */}
      <div className="px-4 py-3 border-t border-[var(--bg-border)] flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className={`w-2 h-2 rounded-full animate-pulse ${cfg.serverDot}`} />
          <span className="text-[10px] text-[var(--text-muted)] font-mono">{cfg.serverLabel}</span>
        </div>
        <button onClick={toggleDark} className="btn-icon p-1.5"
                title={dark ? 'Light mode' : 'Dark mode'}>
          {dark ? <Sun size={13} /> : <Moon size={13} />}
        </button>
      </div>
    </aside>
  )
}