import { create } from 'zustand'
import { notificationsApi } from '../api/notifications'

interface NotifState {
  isSubscribed: boolean
  loading: boolean
  error: string | null

  subscribe: () => Promise<void>
  unsubscribe: () => Promise<void>
}

export const useNotifStore = create<NotifState>((set) => ({
  isSubscribed: false,
  loading: false,
  error: null,

  subscribe: async () => {
    set({ loading: true, error: null })
    try {
      const { data } = await notificationsApi.getVapidKey()
      const reg = await navigator.serviceWorker.ready
      const sub = await reg.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: _urlBase64ToUint8Array(data.public_key).buffer as ArrayBuffer,
      })
      const json = sub.toJSON()
      await notificationsApi.subscribe({
        endpoint: sub.endpoint,
        p256dh: json.keys?.p256dh ?? '',
        auth: json.keys?.auth ?? '',
        user_agent: navigator.userAgent,
      })
      set({ isSubscribed: true, loading: false })
    } catch (err) {
      set({ error: String(err), loading: false })
    }
  },

  unsubscribe: async () => {
    set({ loading: true, error: null })
    try {
      const reg = await navigator.serviceWorker.ready
      const sub = await reg.pushManager.getSubscription()
      if (sub) {
        await notificationsApi.unsubscribe(sub.endpoint)
        await sub.unsubscribe()
      }
      set({ isSubscribed: false, loading: false })
    } catch (err) {
      set({ error: String(err), loading: false })
    }
  },
}))

function _urlBase64ToUint8Array(base64String: string): Uint8Array {
  const padding = '='.repeat((4 - (base64String.length % 4)) % 4)
  const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/')
  const rawData = atob(base64)
  return Uint8Array.from([...rawData].map((c) => c.charCodeAt(0)))
}
