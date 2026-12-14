import { useEffect, useState } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import * as api from './api.js'
import { AuthContext, useAuth } from './authContext.js'
import { Loading } from './components/Common.jsx'
import { disablePush } from './webPush.js'

// 앱 전체에서 "지금 로그인한 사람"을 알 수 있게 해 줘요.
// user: undefined = 확인 중, null = 로그인 안 함, {id, nickname} = 로그인함
export function AuthProvider({ children }) {
  const [user, setUser] = useState(undefined)

  useEffect(() => {
    api.me().then(setUser).catch(() => setUser(null))
    const onExpired = () => setUser(null)
    window.addEventListener('auth:expired', onExpired)
    return () => window.removeEventListener('auth:expired', onExpired)
  }, [])

  const value = {
    user,
    async login(username, password) {
      setUser(await api.login(username, password))
    },
    async signup(username, nickname, password, agreePrivacy, over14) {
      setUser(await api.signup(username, nickname, password, agreePrivacy, over14))
    },
    async logout() {
      await disablePush().catch(() => {}) // 이 기기로 다음 사람에게 내 알림이 가지 않게 (로그인 상태일 때 끊어야 해요)
      await api.logout().catch(() => {})
      setUser(null)
    },
    // 닉네임을 바꾼 뒤 화면 곳곳(홈 인사말 등)에 바로 보이게 해요
    updateUser(changes) {
      setUser((u) => (u ? { ...u, ...changes } : u))
    },
    // 탈퇴한 뒤: 서버가 이미 로그인을 지웠으니 화면 상태만 비워요
    forgetUser() {
      setUser(null)
    },
  }
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

// 로그인해야 볼 수 있는 화면을 감싸요. 로그인 안 했으면 로그인 화면으로 보내고,
// 로그인한 뒤에는 원래 가려던 화면(next)으로 돌아와요.
export function RequireAuth({ children }) {
  const { user } = useAuth()
  const location = useLocation()
  if (user === undefined) return <Loading />
  if (!user) {
    const next = encodeURIComponent(location.pathname + location.search)
    return <Navigate to={`/login?next=${next}`} replace />
  }
  return children
}
