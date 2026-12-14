// 휴대폰 알림(웹 푸시) 켜기·끄기. https 브라우저·홈 화면 앱에서만 돼요 (휴대폰 앱 안·http 에서는 안 돼요).
// 서버 쪽은 backend/app/push.py, 알림을 띄우는 곳은 public/sw.js
import { inNativeApp, subscribePush, unsubscribePush } from './api.js'

export function pushSupported() {
  return !inNativeApp() && window.isSecureContext && 'serviceWorker' in navigator && 'PushManager' in window
}

async function registration() {
  return (await navigator.serviceWorker.getRegistration()) ?? null
}

export async function currentPushSubscription() {
  const reg = await registration()
  return reg ? reg.pushManager.getSubscription() : null
}

// 서버의 공개 열쇠(base64url)를 브라우저가 원하는 바이트 배열로
function keyBytes(b64) {
  const s = atob((b64 + '='.repeat((4 - (b64.length % 4)) % 4)).replace(/-/g, '+').replace(/_/g, '/'))
  return Uint8Array.from(s, (c) => c.charCodeAt(0))
}

export async function enablePush(publicKey) {
  const reg = await registration()
  if (!reg) throw new Error('홈 화면 앱(또는 https 주소)에서만 알림을 켤 수 있어요.')
  if ((await Notification.requestPermission()) !== 'granted') {
    throw new Error('알림이 허용되지 않았어요. 휴대폰 설정에서 이 앱의 알림을 허용해 주세요.')
  }
  const sub =
    (await reg.pushManager.getSubscription()) ??
    (await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyBytes(publicKey) }))
  await subscribePush(sub.toJSON())
}

// 끄기 (로그아웃할 때도 불러요: 이 기기로 다른 사람 알림이 오지 않게)
export async function disablePush() {
  if (!pushSupported()) return
  const sub = await currentPushSubscription().catch(() => null)
  if (!sub) return
  await unsubscribePush(sub.endpoint).catch(() => {})
  await sub.unsubscribe().catch(() => {})
}
