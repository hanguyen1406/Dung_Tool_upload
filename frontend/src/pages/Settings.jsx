import { useState, useEffect } from 'react'
import { Settings as SettingsIcon, Save } from 'lucide-react'

export default function Settings() {
  const [cfg, setCfg] = useState({
    adsApiUrl:     '',
    warmupRpaId:   '',
    sheetUrl:      '',
    warmupHour:    9,
    concurrent:    3,
  })

  const update = (k, v) => setCfg(p => ({ ...p, [k]: v }))

  return (
    <div className="p-6 space-y-6 animate-fade-up max-w-xl">
      <div>
        <h1 className="font-display font-bold text-xl text-text-primary flex items-center gap-2">
          <SettingsIcon size={18} className="text-text-secondary" />
          Cài đặt
        </h1>
      </div>

      <div className="card p-5 space-y-5">
        <h2 className="text-sm font-medium text-text-primary border-b border-bg-border pb-2">AdsPower</h2>
        {[
          { label: 'API URL',       key: 'adsApiUrl',   placeholder: 'http://local.adspower.net:50325' },
          { label: 'Warmup RPA ID', key: 'warmupRpaId', placeholder: 'yucoFPxClftaO' },
        ].map(f => (
          <div key={f.key} className="space-y-1.5">
            <label className="text-xs text-text-secondary">{f.label}</label>
            <input className="input w-full font-mono text-xs"
              placeholder={f.placeholder}
              value={cfg[f.key]}
              onChange={e => update(f.key, e.target.value)} />
          </div>
        ))}
      </div>

      <div className="card p-5 space-y-5">
        <h2 className="text-sm font-medium text-text-primary border-b border-bg-border pb-2">Warmup</h2>
        <div className="grid grid-cols-2 gap-4">
          <div className="space-y-1.5">
            <label className="text-xs text-text-secondary">Chạy lúc (giờ)</label>
            <input type="number" min={0} max={23}
              className="input w-full" value={cfg.warmupHour}
              onChange={e => update('warmupHour', e.target.value)} />
          </div>
          <div className="space-y-1.5">
            <label className="text-xs text-text-secondary">Concurrent</label>
            <input type="number" min={1} max={10}
              className="input w-full" value={cfg.concurrent}
              onChange={e => update('concurrent', e.target.value)} />
          </div>
        </div>
      </div>

      <div className="card p-5 space-y-3">
        <h2 className="text-sm font-medium text-text-primary border-b border-bg-border pb-2">Google Sheets</h2>
        <div className="space-y-1.5">
          <label className="text-xs text-text-secondary">Sheet URL mặc định</label>
          <input className="input w-full font-mono text-xs"
            placeholder="https://docs.google.com/spreadsheets/d/..."
            value={cfg.sheetUrl}
            onChange={e => update('sheetUrl', e.target.value)} />
        </div>
      </div>

      <div className="text-xs text-text-muted p-4 bg-bg-surface rounded border border-bg-border font-mono">
        Cài đặt chi tiết chỉnh trong file <span className="text-accent-amber">.env</span> tại thư mục gốc.
        Frontend này hiển thị tham khảo.
      </div>
    </div>
  )
}
