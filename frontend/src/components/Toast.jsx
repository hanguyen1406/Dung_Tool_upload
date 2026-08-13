export default function Toast({ toast }) {
  if (!toast) return null
  return (
    <div className={`fixed top-4 right-4 z-50 px-4 py-2.5 rounded-lg text-sm
                     font-medium shadow-lg animate-fade-up
                     ${toast.type === 'err'
                       ? 'bg-red-500/10 border border-red-500/30 text-red-400'
                       : 'bg-emerald-500/10 border border-emerald-500/30 text-emerald-400'}`}>
      {toast.msg}
    </div>
  )
}

// Hook dùng chung
import { useState, useCallback } from 'react'
export function useToast() {
  const [toast, setToast] = useState(null)
  const show = useCallback((msg, type = 'ok') => {
    setToast({ msg, type })
    setTimeout(() => setToast(null), 2500)
  }, [])
  return { toast, show }
}