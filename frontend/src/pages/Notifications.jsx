import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getNotifications, getPushInfo, markNotificationsRead } from '../api.js'
import { ErrorBox, Loading, PageHeader, TabBar } from '../components/Common.jsx'
import { dueLabel, momentLabel, timeAgo } from '../format.js'
import { currentPushSubscription, disablePush, enablePush, pushSupported } from '../webPush.js'

// 알림: 내 글에 달린 댓글, 내가 댓글 단 글에 이어진 댓글, 코치가 낸 새 과제 (내가 팀원인 팀만)
export default function Notifications() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    getNotifications()
      .then((d) => {
        setData(d)
        // 목록을 연 순간 '읽음'으로 해요. 이번 화면에서는 새 댓글 표시를 그대로 보여 줘요.
        if (d.unread) markNotificationsRead().then(() => window.dispatchEvent(new Event('notifications:read')))
      })
      .catch((e) => setError(e.message))
  }, [])

  return (
    <main className="page page-with-tabs">
      <PageHeader title="알림" subtitle="새 댓글과 코치가 낸 과제" backTo="/community" />
      <PushToggle />
      <ErrorBox message={error} />
      {!data && !error && <Loading />}
      {data && data.items.length === 0 && (
        <p className="card empty">아직 알림이 없어요. 팀에 영상을 공유하면 코치·팀원의 댓글이 여기 모여요.</p>
      )}
      {data && data.items.length > 0 && (
        <div className="card-list">
          {data.items.map((n) =>
            n.type === 'report' ? (
              <Link key={`r-${n.id}`} to={`/community/${n.group_id}/reports`} className={`card notice-row ${n.unread ? 'is-new' : ''}`}>
                <span className="row-between">
                  <strong className="small">
                    새 신고<span className="muted"> · {n.target_kind === 'post' ? '글' : '댓글'}</span>
                  </strong>
                  {n.unread && <span className="badge badge-new">처리 전</span>}
                </span>
                <span className="small">{n.body}</span>
                <span className="tiny muted">
                  {n.group_name} · {timeAgo(n.created_at)}
                </span>
              </Link>
            ) : n.type === 'assignment' ? (
              <Link key={`a-${n.id}`} to="/assignments" className={`card notice-row ${n.unread ? 'is-new' : ''}`}>
                <span className="row-between">
                  <strong className="small">
                    {n.author}
                    <span className="muted"> · 새 과제</span>
                  </strong>
                  {n.done ? (
                    <span className="badge badge-done">했어요</span>
                  ) : (
                    n.unread && <span className="badge badge-new">새 과제</span>
                  )}
                </span>
                <span className="small">{n.body}</span>
                <span className="tiny muted">
                  {[n.group_name, dueLabel(n.due_date), timeAgo(n.created_at)].filter(Boolean).join(' · ')}
                </span>
              </Link>
            ) : (
            <Link key={`c-${n.id}`} to={`/community/post/${n.post_id}`} className={`card notice-row ${n.unread ? 'is-new' : ''}`}>
              <span className="row-between">
                <strong className="small">
                  {n.author}
                  <span className="muted"> · {n.why === 'my_post' ? '내 글에 댓글' : '대화에 새 댓글'}</span>
                </strong>
                {n.unread && <span className="badge badge-new">새 댓글</span>}
              </span>
              <span className="small">
                {n.moment && <span className="chip-mini">{momentLabel(n.moment)}</span>}
                {n.body}
              </span>
              <span className="tiny muted">
                {n.group_name} · {timeAgo(n.created_at)}
              </span>
            </Link>
            ),
          )}
        </div>
      )}
      <TabBar />
    </main>
  )
}

// 휴대폰 알림(앱을 닫아도 오는 알림) 켜기·끄기. https 브라우저·홈 화면 앱에서만 돼요.
// 서버에 알림 열쇠가 없으면(아직 설정 안 함) 아무것도 안 보여요.
function PushToggle() {
  const [state, setState] = useState(() => (pushSupported() ? 'checking' : 'unsupported')) // checking / on / off / server-off
  const [key, setKey] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!pushSupported()) return
    Promise.all([getPushInfo(), currentPushSubscription()])
      .then(([info, sub]) => {
        setKey(info.public_key)
        setState(!info.enabled ? 'server-off' : sub ? 'on' : 'off')
      })
      .catch(() => setState('server-off'))
  }, [])

  async function toggle(on) {
    setBusy(true)
    setError('')
    try {
      if (on) await enablePush(key)
      else await disablePush()
      setState(on ? 'on' : 'off')
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  if (state === 'checking' || state === 'server-off') return null
  if (state === 'unsupported') {
    return <p className="muted tiny">앱을 닫아도 오는 휴대폰 알림은 https 주소의 브라우저나 홈 화면에 추가한 앱에서 켤 수 있어요.</p>
  }
  return (
    <section className="card">
      <label className="check">
        <input type="checkbox" checked={state === 'on'} disabled={busy} onChange={(e) => toggle(e.target.checked)} />
        이 휴대폰으로 알림 받기 (새 댓글·새 과제)
      </label>
      <p className="muted tiny">알림에는 댓글 내용 없이 &ldquo;새 댓글이 있어요&rdquo;만 보여요. 로그아웃하면 이 휴대폰 알림도 꺼져요.</p>
      <ErrorBox message={error} />
    </section>
  )
}
