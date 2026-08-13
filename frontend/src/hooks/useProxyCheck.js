/**
 * useProxyCheck.js
 * Kiểm tra proxy trước khi thực hiện action.
 * Nếu expired/dead → mở ProxyExpiredModal với onRetry = callback thật sự.
 */
import { useState, useCallback } from 'react'

export function useProxyCheck() {
  const [proxyModal, setProxyModal] = useState(null)

  /**
   * @param {string}   email      - account cần kiểm tra
   * @param {Function} onRetry    - hàm gọi lại SAU KHI user đã update proxy
   * @returns {Promise<boolean>}  - true = proxy OK, false = expired (modal đã mở)
   */
  const checkProxy = useCallback(async (email, onRetry) => {
    try {
      const r    = await fetch('/api/accounts/check-proxy', {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ email }),
      })
      const data = await r.json()

      // Proxy OK → tiếp tục bình thường
      if (data.alive !== false) return true

      // Proxy expired/dead → mở modal, truyền onRetry thật sự
      setProxyModal({
        email,
        proxy:   data.proxy   || '',
        reason:  data.reason  || 'unknown',
        message: data.message || 'Proxy không khả dụng',
        onRetry,   // ← đây là doLogin([email]) hoặc runWarmup(day) thật
      })
      return false

    } catch {
      // Lỗi mạng → không block
      return true
    }
  }, [])

  const closeModal = useCallback(() => setProxyModal(null), [])

  return { checkProxy, proxyModal, closeModal }
}