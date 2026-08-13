import { useState, useEffect } from 'react'
import { uploadApi } from '../../api'
import Toast, { useToast } from '../../components/Toast'
import { Save, RotateCcw, RefreshCw, Info } from 'lucide-react'

const ID_FIELDS = [
  { key: 'btn_create',             label: 'Nút tạo video (+)',           group: 'Upload' },
  { key: 'tab_upload',             label: 'Tab Upload',                   group: 'Upload' },
  { key: 'tab_upload_fallback',    label: 'Tab Upload (fallback)',        group: 'Upload' },
  { key: 'video_first',            label: 'Video đầu tiên',               group: 'Upload' },
  { key: 'btn_next_1',             label: 'Nút Next (bước 1)',            group: 'Upload' },
  { key: 'btn_next_2',             label: 'Nút Next (bước 2)',            group: 'Upload' },
  { key: 'btn_next_2_fallback',    label: 'Nút Next (fallback)',          group: 'Upload' },
  { key: 'input_caption',          label: 'Ô nhập caption',               group: 'Upload' },
  { key: 'input_caption_fallback', label: 'Caption (fallback)',           group: 'Upload' },
  { key: 'btn_post',               label: 'Nút Đăng',                     group: 'Upload' },
  { key: 'btn_post_fallback',      label: 'Nút Đăng (fallback)',          group: 'Upload' },
  { key: 'share_btn',              label: 'Nút Share',                    group: 'Upload' },
  { key: 'share_btn_fallback',     label: 'Nút Share (fallback)',         group: 'Upload' },
  { key: 'tab_home',               label: 'Tab Trang chủ',                group: 'Navigation' },
  { key: 'btn_comment_icon',       label: 'Icon comment',                 group: 'Comment' },
  { key: 'comment_bar',            label: 'Comment bar',                  group: 'Comment' },
  { key: 'input_comment',          label: 'Ô nhập comment',               group: 'Comment' },
  { key: 'btn_send_comment',       label: 'Nút gửi comment',              group: 'Comment' },
  { key: 'btn_follow',             label: 'Nút Follow',                   group: 'Profile' },
  { key: 'text_following',         label: 'Text "Đang theo dõi"',         group: 'Profile' },
  { key: 'ads_sign',               label: 'Dấu hiệu quảng cáo',          group: 'Other' },
  { key: 'live_sign',              label: 'Dấu hiệu LIVE',                group: 'Other' },
]

const GROUPS = [...new Set(ID_FIELDS.map(f => f.group))]

export default function UploadTikTokIds() {
  const [ids,      setIds]     = useState({})
  const [defaults, setDefs]    = useState({})
  const [saving,   setSaving]  = useState(false)
  const { toast, show }        = useToast()

  useEffect(() => {
    Promise.all([uploadApi.getTiktokIds(), uploadApi.getDefaultIds()])
      .then(([cur, def]) => { setIds(cur); setDefs(def) })
      .catch(console.error)
  }, [])

  const save = async () => {
    setSaving(true)
    try {
      await uploadApi.saveTiktokIds(ids)
      show('Đã lưu TikTok IDs ✅')
    } catch (e) { show(e.message, 'err') }
    finally { setSaving(false) }
  }

  const reset = async () => {
    if (!confirm('Reset về default?')) return
    try {
      const d = await uploadApi.resetTiktokIds()
      setIds(d)
      show('Đã reset ✅')
    } catch (e) { show(e.message, 'err') }
  }

  const modified = (key) => ids[key] && defaults[key] && ids[key] !== defaults[key]

  return (
    <div className="p-6 space-y-5 pb-24">
      <Toast toast={toast} />

      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-[var(--text-primary)]">TikTok IDs</h1>
          <p className="text-xs text-[var(--text-muted)] mt-0.5">Resource ID / XPath của các element</p>
        </div>
        <div className="flex gap-2">
          <button onClick={reset} className="btn-secondary text-xs">
            <RotateCcw size={12} />Reset
          </button>
          <button onClick={save} disabled={saving} className="btn-primary text-xs">
            {saving ? <RefreshCw size={12} className="animate-spin" /> : <Save size={12} />}
            {saving ? 'Saving...' : 'Save'}
          </button>
        </div>
      </div>

      <div className="flex items-start gap-2 px-4 py-3 rounded-lg
                      bg-blue-500/5 border border-blue-500/20 text-xs text-blue-400">
        <Info size={13} className="shrink-0 mt-0.5" />
        <span>
          ID thay đổi theo version TikTok App. Dùng{' '}
          <span className="font-mono bg-blue-500/10 px-1 rounded">Appium Inspector</span>{' '}
          để lấy ID mới. Field có dấu chấm vàng = đã sửa khác default.
        </span>
      </div>

      {GROUPS.map(group => (
        <div key={group} className="card p-5 space-y-3">
          <h2 className="text-xs font-semibold text-[var(--text-muted)] uppercase tracking-wider
                         border-b border-[var(--bg-border)] pb-3">{group}</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {ID_FIELDS.filter(f => f.group === group).map(({ key, label }) => (
              <div key={key} className="space-y-1">
                <label className="text-xs font-medium text-[var(--text-secondary)] flex items-center gap-1.5">
                  {label}
                  {modified(key) && <span className="w-1.5 h-1.5 rounded-full bg-amber-400" />}
                </label>
                <input
                  className={`input w-full text-xs font-mono
                    ${modified(key) ? 'border-amber-500/40 bg-amber-500/5' : ''}`}
                  placeholder={defaults[key] || key}
                  value={ids[key] || ''}
                  onChange={e => setIds(i => ({ ...i, [key]: e.target.value }))}
                />
              </div>
            ))}
          </div>
        </div>
      ))}

      {/* Sticky bottom bar */}
      <div className="fixed bottom-0 left-[220px] right-0 px-6 py-3
                      bg-[var(--bg-base)] border-t border-[var(--bg-border)]
                      flex items-center justify-between z-10">
        <p className="text-xs text-[var(--text-muted)]">
          {ID_FIELDS.filter(f => modified(f.key)).length} field(s) modified
        </p>
        <div className="flex gap-2">
          <button onClick={reset} className="btn-secondary text-xs">
            <RotateCcw size={12} />Reset Default
          </button>
          <button onClick={save} disabled={saving} className="btn-primary text-xs">
            {saving ? <RefreshCw size={12} className="animate-spin" /> : <Save size={12} />}
            {saving ? 'Saving...' : 'Save All'}
          </button>
        </div>
      </div>
    </div>
  )
}