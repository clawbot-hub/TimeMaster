import { useEffect } from 'react'
import { useNotifStore } from '../store/useNotifStore'

export function usePushNotifications() {
  const { isSubscribed, loading, subscribe, unsubscribe } = useNotifStore()

  useEffect(() => {
    // Register service worker on mount
    if ('serviceWorker' in navigator) {
      navigator.serviceWorker.register('/sw.js').catch(console.error)
    }
  }, [])

  return { isSubscribed, loading, subscribe, unsubscribe }
}
