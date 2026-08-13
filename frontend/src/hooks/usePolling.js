import { useEffect, useRef } from 'react'

export function usePolling(fn, interval = 3000, enabled = true) {
  const ref = useRef(fn)
  ref.current = fn
  useEffect(() => {
    if (!enabled) return
    const id = setInterval(() => ref.current(), interval)
    return () => clearInterval(id)
  }, [interval, enabled])
}