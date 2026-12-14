import { useState } from 'react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { useAuth } from '../authContext.js'
import { ErrorBox } from '../components/Common.jsx'

// 로그인 뒤 돌아갈 주소(?next=...)는 '이 앱 안의 주소'만 받아요.
// 누군가 로그인 링크에 다른 사이트 주소를 끼워 넣어 사람을 데려가지 못하게 하려는 거예요.
//   허용: /analyses/3, /groups/1?tab=feed
//   거부: https://..., //다른사이트, /\다른사이트, javascript:...
function safeNext(raw) {
  if (!raw || !raw.startsWith('/') || raw.startsWith('//') || raw.includes('\\')) return '/'
  return raw
}

// 로그인 / 회원가입 화면 (mode 로 구분)
export default function AuthPage({ mode }) {
  const isSignup = mode === 'signup'
  const { user, login, signup } = useAuth()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const next = safeNext(params.get('next'))

  const [username, setUsername] = useState('')
  const [nickname, setNickname] = useState('')
  const [password, setPassword] = useState('')
  const [password2, setPassword2] = useState('')
  const [agree, setAgree] = useState(false) // 개인정보 처리방침 동의 (가입할 때만)
  const [over14, setOver14] = useState(false) // 만 14세 이상 확인 (14세 미만은 보호자 동의가 필요해서 가입을 막아요)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  if (user) return <Navigate to={next} replace />

  async function submit(e) {
    e.preventDefault()
    setError('')
    if (isSignup && password !== password2) {
      setError('비밀번호 확인이 맞지 않아요.')
      return
    }
    if (isSignup && !agree) {
      setError('개인정보 처리방침에 동의해야 가입할 수 있어요.')
      return
    }
    if (isSignup && !over14) {
      setError('만 14세 이상만 가입할 수 있어요.')
      return
    }
    setBusy(true)
    try {
      if (isSignup) await signup(username, nickname, password, agree, over14)
      else await login(username, password)
      navigate(next, { replace: true })
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  const other = isSignup ? '/login' : '/signup'
  const otherWithNext = params.get('next') ? `${other}?next=${encodeURIComponent(next)}` : other

  return (
    <main className="page auth-page">
      <div className="auth-brand">
        <img src="/icons/icon-192.png" alt="" width="64" height="64" />
        <h1>야구 노트</h1>
        <p className="muted small">투구·타격 폼 변화를 기록하고, 팀원과 의견을 나눠요</p>
      </div>

      <form className="card auth-card" onSubmit={submit}>
        <h2>{isSignup ? '회원가입' : '로그인'}</h2>

        <div className="field">
          <label htmlFor="username">아이디</label>
          <input
            id="username"
            autoComplete="username"
            autoCapitalize="none"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder={isSignup ? '영어 소문자·숫자 4~20자' : ''}
            required
          />
        </div>

        {isSignup && (
          <div className="field">
            <label htmlFor="nickname">닉네임</label>
            <input
              id="nickname"
              value={nickname}
              onChange={(e) => setNickname(e.target.value)}
              placeholder="팀원에게 보이는 이름 (2~12자)"
              maxLength={12}
              required
            />
          </div>
        )}

        <div className="field">
          <label htmlFor="password">비밀번호</label>
          <input
            id="password"
            type="password"
            autoComplete={isSignup ? 'new-password' : 'current-password'}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder={isSignup ? '8자 이상' : ''}
            required
          />
        </div>

        {isSignup && (
          <div className="field">
            <label htmlFor="password2">비밀번호 확인</label>
            <input
              id="password2"
              type="password"
              autoComplete="new-password"
              value={password2}
              onChange={(e) => setPassword2(e.target.value)}
              required
            />
          </div>
        )}

        {isSignup && (
          <div className="consent">
            <p className="small muted">
              올린 영상(몸의 움직임)과 분석 결과, 컨디션(통증 여부 포함)을 저장해요. 다른 곳에 넘기지 않고,
              탈퇴하면 바로 지워져요.{' '}
              {/* 새 탭으로 열어요: 같은 탭에서 열면 지금까지 입력한 내용이 사라져요 */}
              <Link to="/privacy" target="_blank" rel="noopener" className="link-text">
                개인정보 처리방침 전체 보기
              </Link>
            </p>
            <label className="check">
              <input type="checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)} />
              개인정보 처리방침을 읽었고 동의해요 (필수)
            </label>
            <label className="check">
              <input type="checkbox" checked={over14} onChange={(e) => setOver14(e.target.checked)} />
              만 14세 이상이에요 (필수)
            </label>
          </div>
        )}

        <ErrorBox message={error} />

        <button type="submit" className="primary-button" disabled={busy}>
          {busy ? '잠시만요…' : isSignup ? '가입하고 시작하기' : '로그인'}
        </button>
      </form>

      <p className="center small">
        {isSignup ? '이미 계정이 있나요? ' : '처음이신가요? '}
        <Link to={otherWithNext} className="link-text">
          {isSignup ? '로그인' : '회원가입'}
        </Link>
      </p>
    </main>
  )
}
