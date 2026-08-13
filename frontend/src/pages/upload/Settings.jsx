import { useState, useEffect } from 'react'
import { uploadApi } from '../../api'
import Toast, { useToast } from '../../components/Toast'
import { Save, RefreshCw } from 'lucide-react'

function Field({ label, ...props }) {
  return (
    <div className="space-y-1.5">
      <label className="text-xs font-medium text-[var(--text-secondary)]">{label}</label>
      <input className="input w-full text-sm" {...props} />
    </div>
  )
}

export default function UploadSettings() {
  const [cfg,    setCfg]    = useState({})
  const [saving, setSaving] = useState(false)
  const { toast, show }     = useToast()

  useEffect(() => {
    uploadApi.getSettings().then(setCfg).catch(console.error)
  }, [])

  const save = async () => {
    setSaving(true)
    try {
      await uploadApi.saveSettings({
        sheet_url:           cfg.sheet_url           || null,
        credentials_path:    cfg.credentials_path    || null,
        poll_interval:       parseInt(cfg.poll_interval)       || null,
        video_max_age_hours: parseInt(cfg.video_max_age_hours) || null,
      })
      show('Đã lưu ✅')
    } catch (e) { show(e.message, 'err') }
    finally { setSaving(false) }
  }

  return (
    <div className="p-6 space-y-5">
      <Toast toast={toast} />

      <h1 className="text-xl font-bold text-[var(--text-primary)]">Upload Settings</h1>

      <div className="card p-5 space-y-4">
        <h2 className="text-xs font-semibold text-[var(--text-muted)] uppercase tracking-wider
                       border-b border-[var(--bg-border)] pb-3">Farm Config</h2>
        <Field label="Google Sheet URL"
               placeholder="https://docs.google.com/spreadsheets/..."
               value={cfg.sheet_url || ''}
               onChange={e => setCfg(c => ({ ...c, sheet_url: e.target.value }))} />
        <Field label="Credentials Path"
               placeholder="data/credentials.json"
               value={cfg.credentials_path || ''}
               onChange={e => setCfg(c => ({ ...c, credentials_path: e.target.value }))} />
        <div className="grid grid-cols-2 gap-4">
          <Field label="Poll Interval (giây)" type="number" min="10" placeholder="60"
                 value={cfg.poll_interval || ''}
                 onChange={e => setCfg(c => ({ ...c, poll_interval: e.target.value }))} />
          <Field label="Video Max Age (giờ)" type="number" min="1" placeholder="24"
                 value={cfg.video_max_age_hours || ''}
                 onChange={e => setCfg(c => ({ ...c, video_max_age_hours: e.target.value }))} />
        </div>
        <button onClick={save} disabled={saving} className="btn-primary">
          {saving ? <RefreshCw size={13} className="animate-spin" /> : <Save size={13} />}
          {saving ? 'Saving...' : 'Save'}
        </button>
      </div>
    </div>
  )
}