// ── Browser tool API (Flask :5000) ────────────────────────────────────────────
async function browserReq(method, path, body = null) {
  const opts = { method, headers: { 'Content-Type': 'application/json' } }
  if (body) opts.body = JSON.stringify(body)
  const r = await fetch('/api' + path, opts)
  const d = await r.json()
  if (!r.ok) throw new Error(d.detail || d.message || 'Request failed')
  return d
}

export const browserApi = {
  getHistory: () => browserReq('GET', '/history'),
  // thêm các endpoint browser tool ở đây
}

// ── Upload tool API (FastAPI :8000) ───────────────────────────────────────────
async function uploadReq(method, path, body = null) {
  const opts = { method, headers: { 'Content-Type': 'application/json' } }
  if (body) opts.body = JSON.stringify(body)
  const r = await fetch(path, opts)
  const d = await r.json()
  if (!r.ok) throw new Error(d.detail || 'Request failed')
  return d
}

export const uploadApi = {
  // Scheduler
  schedulerStatus:   ()        => uploadReq('GET',  '/scheduler/status'),
  schedulerStart:    ()        => uploadReq('POST', '/scheduler/start'),
  schedulerStop:     ()        => uploadReq('POST', '/scheduler/stop'),
  schedulerRestart:  ()        => uploadReq('POST', '/scheduler/restart'),
  schedulerPoll:     ()        => uploadReq('POST', '/scheduler/poll'),
  schedulerInterval: (seconds) => uploadReq('POST', '/scheduler/interval', { seconds }),

  // Devices
  listDevices:     ()    => uploadReq('GET',  '/devices/'),
  deviceStatus:    (id)  => uploadReq('GET',  `/devices/${id}/status`),
  forceStopTiktok: (id)  => uploadReq('POST', `/devices/${id}/force-stop-tiktok`),
  warmSchedule:    (id)  => uploadReq('GET',  `/devices/${id}/warm-schedule`),

  // Accounts
  listAccounts:        ()    => uploadReq('GET',  '/accounts/'),
  getAccount:          (id)  => uploadReq('GET',  `/accounts/${id}`),
  accountWarmSchedule: (id)  => uploadReq('GET',  `/accounts/${id}/warm-schedule`),
  pauseWarmer:         (id)  => uploadReq('POST', `/accounts/${id}/pause-warmer`),
  resumeWarmer:        (id)  => uploadReq('POST', `/accounts/${id}/resume-warmer`),
  forceStopAccount:    (id)  => uploadReq('POST', `/accounts/${id}/force-stop`),

  // Settings
  getSettings:    ()     => uploadReq('GET',  '/settings'),
  saveSettings:   (data) => uploadReq('POST', '/settings', data),
  getTiktokIds:   ()     => uploadReq('GET',  '/settings/tiktok-ids'),
  saveTiktokIds:  (data) => uploadReq('POST', '/settings/tiktok-ids', data),
  resetTiktokIds: ()     => uploadReq('POST', '/settings/tiktok-ids/reset'),
  getDefaultIds:  ()     => uploadReq('GET',  '/settings/tiktok-ids/default'),
}