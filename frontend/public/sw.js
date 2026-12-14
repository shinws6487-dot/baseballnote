// 서비스 워커: 앱 화면(HTML·JS·CSS·아이콘)만 저장해 두어 홈 화면 앱이 빨리 열리게 해요.
// 개인 정보가 담긴 /api, /media 요청은 저장하지 않고 항상 서버에서 받아요.
const CACHE = 'pitch-note-v4' // 아이콘·화면을 바꾸면 숫자를 올려요 (예전 저장본을 지우고 새로 받게)

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE).then((c) => c.addAll(['/', '/manifest.webmanifest'])))
  self.skipWaiting()
})

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))),
  )
  self.clients.claim()
})

self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url)
  if (event.request.method !== 'GET' || url.origin !== location.origin) return
  if (url.pathname.startsWith('/api') || url.pathname.startsWith('/media')) return

  // 화면 이동: 먼저 서버에서 받고, 안 되면(오프라인) 저장해 둔 화면을 보여 줘요.
  if (event.request.mode === 'navigate') {
    event.respondWith(fetch(event.request).catch(() => caches.match('/')))
    return
  }

  // 빌드된 파일과 아이콘: 저장된 것을 먼저 쓰고, 없으면 받아서 저장해요.
  if (url.pathname.startsWith('/assets/') || url.pathname.startsWith('/icons/')) {
    event.respondWith(
      caches.match(event.request).then(
        (hit) =>
          hit ||
          fetch(event.request).then((res) => {
            const copy = res.clone()
            caches.open(CACHE).then((c) => c.put(event.request, copy))
            return res
          }),
      ),
    )
  }
})

// 휴대폰 알림(웹 푸시): 서버(app/push.py)가 보낸 알림을 화면에 띄워요. 내용은 "새 댓글이 있어요" 정도만 와요.
self.addEventListener('push', (event) => {
  let data = {}
  try {
    data = event.data ? event.data.json() : {}
  } catch {
    /* 모양이 다르면 기본 문구로 */
  }
  event.waitUntil(
    self.registration.showNotification(data.title || '야구 노트', {
      body: data.body || '새 알림이 있어요.',
      icon: '/icons/icon-192.png',
      data: { url: data.url || '/#/notifications' },
    }),
  )
})

// 알림을 누르면 열려 있는 앱 창으로 가고, 없으면 새로 열어요
self.addEventListener('notificationclick', (event) => {
  event.notification.close()
  const url = new URL(event.notification.data?.url || '/', location.origin).href
  event.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((wins) => {
      const win = wins.find((w) => w.url.startsWith(location.origin))
      return win ? win.navigate(url).then((w) => (w || win).focus()) : self.clients.openWindow(url)
    }),
  )
})
