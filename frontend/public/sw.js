// Service Worker for TimeMaster push notifications

self.addEventListener('push', (event) => {
  if (!event.data) return
  const data = event.data.json()
  const title = data.title ?? 'TimeMaster'
  const options = {
    body: data.body ?? '',
    tag: data.tag ?? 'timemaster',
    data: data.data ?? {},
    icon: '/vite.svg',
  }
  event.waitUntil(self.registration.showNotification(title, options))
})

self.addEventListener('notificationclick', (event) => {
  event.notification.close()
  const actionUrl = event.notification.data?.action_url ?? '/'
  event.waitUntil(
    clients.matchAll({ type: 'window', includeUncontrolled: true }).then((clientList) => {
      for (const client of clientList) {
        if (client.url === actionUrl && 'focus' in client) {
          return client.focus()
        }
      }
      if (clients.openWindow) {
        return clients.openWindow(actionUrl)
      }
    })
  )
})
