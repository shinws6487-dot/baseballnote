import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { changeNickname, changePassword, deleteAccount, exportCsvUrl, getAccount, inNativeApp, listBlocks, unblockUser } from '../api.js'
import { useAuth } from '../authContext.js'
import { ErrorBox, Loading, PageHeader } from '../components/Common.jsx'

// 내 계정: 닉네임·비밀번호 바꾸기, 내 기록 내려받기, 로그아웃, 회원 탈퇴
// 투구 영상은 신체 정보라서, '내 정보를 모두 지우기'(탈퇴)를 앱 안에서 바로 할 수 있게 했어요.
export default function Account() {
  const { user, logout, updateUser, forgetUser } = useAuth()
  const navigate = useNavigate()
  const [info, setInfo] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    getAccount().then(setInfo).catch((e) => setError(e.message))
  }, [])

  async function doLogout() {
    await logout()
    navigate('/login', { replace: true })
  }

  return (
    <main className="page">
      <PageHeader title="내 계정" subtitle={info ? `아이디 ${info.username} · 회원 번호 ${info.user_id}` : undefined} />
      <ErrorBox message={error} />
      {!info && !error && <Loading />}

      {info && (
        <>
          <NicknameForm
            current={user.nickname}
            onSaved={(nickname) => {
              updateUser({ nickname })
              setInfo({ ...info, nickname })
            }}
          />
          <PasswordForm />

          <section className="card account-card">
            <h2>내 기록 내려받기</h2>
            <p className="small muted">완료된 기록을 엑셀에서 열 수 있는 CSV 파일로 받아요. 탈퇴하기 전에 받아 두세요.</p>
            {inNativeApp() ? (
              <p className="small">앱에서는 파일을 받을 수 없어요. 휴대폰 브라우저로 로그인해서 받아 주세요.</p>
            ) : (
              <div className="grid-2">
                <a href={exportCsvUrl('pitch')} download className="outline-button">
                  투구 기록
                </a>
                <a href={exportCsvUrl('bat')} download className="outline-button">
                  타격 기록
                </a>
              </div>
            )}
          </section>

          <BlockedPeople />

          <section className="card account-card">
            <h2>개인정보</h2>
            <p className="small muted">
              {info.privacy_agreed_at
                ? `${new Date(info.privacy_agreed_at).toLocaleDateString('ko-KR')}에 개인정보 처리방침에 동의했어요.`
                : '이 계정은 동의 절차가 생기기 전에 가입했어요.'}
            </p>
            <Link to="/privacy" className="link-text small">
              개인정보 처리방침 보기
            </Link>
          </section>

          {info.is_admin && (
            <section className="card account-card">
              <h2>운영자</h2>
              <Link to="/admin/reports" className="link-text small">
                신고 처리하기 (팀장이 쓴 글·댓글의 신고)
              </Link>
            </section>
          )}

          <button type="button" className="secondary-button" onClick={doLogout}>
            로그아웃
          </button>

          <DeleteAccount
            info={info}
            onDeleted={() => {
              forgetUser()
              navigate('/login', { replace: true })
            }}
          />
        </>
      )}
    </main>
  )
}

// 내가 차단한 사람: 이 사람들의 글·댓글·알림은 나에게만 안 보여요
function BlockedPeople() {
  const [list, setList] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => {
    listBlocks().then(setList).catch((e) => setError(e.message))
  }, [])

  async function unblock(userId) {
    setError('')
    try {
      await unblockUser(userId)
      setList(list.filter((b) => b.user_id !== userId))
    } catch (e) {
      setError(e.message)
    }
  }

  return (
    <section className="card account-card">
      <h2>차단한 사람</h2>
      {list && list.length === 0 && (
        <p className="small muted">없어요. 팀원 화면에서 차단하면 그 사람의 글·댓글·알림이 나에게만 안 보여요.</p>
      )}
      {list && list.length > 0 && (
        <ul className="blocked-list">
          {list.map((b) => (
            <li key={b.user_id} className="row-between">
              <span className="small">{b.nickname}</span>
              <button type="button" className="tiny-button" onClick={() => unblock(b.user_id)}>
                차단 해제
              </button>
            </li>
          ))}
        </ul>
      )}
      <ErrorBox message={error} />
    </section>
  )
}

function NicknameForm({ current, onSaved }) {
  const [nickname, setNickname] = useState(current)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  async function submit(e) {
    e.preventDefault()
    setError('')
    setMessage('')
    setBusy(true)
    try {
      const r = await changeNickname(nickname)
      onSaved(r.nickname)
      setMessage('닉네임을 바꿨어요.')
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  return (
    <form className="card account-card" onSubmit={submit}>
      <h2>닉네임</h2>
      <div className="field">
        <label htmlFor="nickname">팀원에게 보이는 이름 (2~12자)</label>
        <input id="nickname" value={nickname} maxLength={12} onChange={(e) => setNickname(e.target.value)} required />
      </div>
      {message && <p className="success-box">{message}</p>}
      <ErrorBox message={error} />
      <button type="submit" className="outline-button" disabled={busy || nickname.trim() === current}>
        닉네임 바꾸기
      </button>
    </form>
  )
}

function PasswordForm() {
  const [now, setNow] = useState('')
  const [next, setNext] = useState('')
  const [next2, setNext2] = useState('')
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  async function submit(e) {
    e.preventDefault()
    setError('')
    setMessage('')
    if (next !== next2) {
      setError('새 비밀번호 확인이 맞지 않아요.')
      return
    }
    setBusy(true)
    try {
      await changePassword(now, next)
      setNow('')
      setNext('')
      setNext2('')
      setMessage('비밀번호를 바꿨어요. 다른 기기에서는 다시 로그인해야 해요.')
    } catch (err) {
      setError(err.message)
    }
    setBusy(false)
  }

  return (
    <form className="card account-card" onSubmit={submit}>
      <h2>비밀번호 바꾸기</h2>
      <div className="field">
        <label htmlFor="pw-now">지금 비밀번호</label>
        <input id="pw-now" type="password" autoComplete="current-password" value={now}
          onChange={(e) => setNow(e.target.value)} required />
      </div>
      <div className="field">
        <label htmlFor="pw-next">새 비밀번호 (8자 이상)</label>
        <input id="pw-next" type="password" autoComplete="new-password" value={next}
          onChange={(e) => setNext(e.target.value)} minLength={8} required />
      </div>
      <div className="field">
        <label htmlFor="pw-next2">새 비밀번호 확인</label>
        <input id="pw-next2" type="password" autoComplete="new-password" value={next2}
          onChange={(e) => setNext2(e.target.value)} required />
      </div>
      {message && <p className="success-box">{message}</p>}
      <ErrorBox message={error} />
      <button type="submit" className="outline-button" disabled={busy}>
        비밀번호 바꾸기
      </button>
    </form>
  )
}

// 회원 탈퇴: 무엇이 지워지는지 먼저 보여 주고, 비밀번호를 한 번 더 받아요.
function DeleteAccount({ info, onDeleted }) {
  const [open, setOpen] = useState(false)
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const blocked = info.blocking_teams.length > 0

  async function submit(e) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      await deleteAccount(password)
      onDeleted()
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  if (!open) {
    return (
      <section className="danger-zone">
        <button type="button" className="text-button muted" onClick={() => setOpen(true)}>
          회원 탈퇴
        </button>
      </section>
    )
  }

  return (
    <form className="card account-card danger-card" onSubmit={submit}>
      <h2>회원 탈퇴</h2>
      <ul className="small delete-list">
        <li>분석 기록 {info.analysis_count}개와 서버에 있는 원본 영상·장면 사진</li>
        <li>내가 쓴 글·댓글·좋아요, 받은 과제와 낸 과제</li>
        <li>팀 {info.team_count}곳의 팀원 자격 (나 혼자 있는 팀은 팀째로)</li>
      </ul>
      <p className="small">
        <strong>모두 바로 지워지고 되돌릴 수 없어요.</strong> 필요하면 위에서 기록을 먼저 내려받아 두세요.
      </p>

      {blocked ? (
        <div className="small">
          <p>다른 팀원이 있는 팀의 팀장이에요. 팀원 화면에서 팀장을 먼저 넘겨 주세요.</p>
          <ul className="delete-list">
            {info.blocking_teams.map((t) => (
              <li key={t.id}>
                <Link to={`/community/${t.id}/members`} className="link-text">
                  {t.name} (팀원 {t.member_count}명)
                </Link>
              </li>
            ))}
          </ul>
        </div>
      ) : (
        <div className="field">
          <label htmlFor="pw-delete">확인을 위해 비밀번호를 입력해 주세요</label>
          <input id="pw-delete" type="password" autoComplete="current-password" value={password}
            onChange={(e) => setPassword(e.target.value)} required />
        </div>
      )}

      <ErrorBox message={error} />
      <div className="confirm-row">
        {!blocked && (
          <button type="submit" className="danger-button" disabled={busy || !password}>
            {busy ? '지우는 중…' : '모두 지우고 탈퇴'}
          </button>
        )}
        <button type="button" className="text-button" onClick={() => setOpen(false)}>
          취소
        </button>
      </div>
    </form>
  )
}
