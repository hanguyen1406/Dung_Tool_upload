export default function StatusBadge({ status }) {
  const s = (status || '').toLowerCase()

  if (s === 'logged_in')
    return <span className="badge-success">✓ logged_in</span>

  if (s === 'login_failed')
    return <span className="badge-warning">⚠ login_failed</span>

  if (['success', 'live', 'completed', 'running', 'connected'].includes(s))
    return <span className="badge-success">● {status}</span>

  if (['ready', 'warming'].includes(s))
    return <span className="badge-warning">◐ {status}</span>

  if (['failed', 'die', 'error', 'otp_failed', 'tiktok_reg_failed',
       'fb_reg_failed', 'outlook_failed', 'stopped', 'offline'].includes(s))
    return <span className="badge-error">✕ {status}</span>

  if (['created', 'pending', 'registering'].includes(s))
    return <span className="badge-info">◌ {status}</span>

  if (s === 'busy')
    return <span className="badge-warning">⚡ busy</span>

  return <span className="badge-neutral">— {status || 'Unknown'}</span>
}