import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { getTeamOverview } from '../api.js'
import { Avatar, ErrorBox, Loading, PageHeader, RoleBadge } from '../components/Common.jsx'
import { RELIABILITY, VIDEO_KINDS, formatDate, timeAgo } from '../format.js'

// 코치용 '팀 한눈에 보기' (팀장·코치만).
// 이 팀에 '공유한' 기록과 과제 현황만 보여요. 공유하지 않은 기록·투구 수 기록은 나오지 않아요.
// 점수·순위는 매기지 않아요. 누구에게 먼저 말을 걸어 볼지 정할 때 쓰는 '사실' 모음이에요.
export default function TeamOverview() {
  const { id } = useParams()
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    getTeamOverview(id).then(setData).catch((e) => setError(e.message))
  }, [id])

  return (
    <main className="page">
      <PageHeader title="팀 한눈에 보기" subtitle={data ? `${data.group.name} · 팀장·코치만 보여요` : undefined}
        backTo={`/community/${id}`} />
      <ErrorBox message={error} />
      {!data && !error && <Loading />}
      {data && (
        <>
          <p className="muted small">
            팀원이 이 팀에 공유한 영상과 과제만 모았어요. 공유하지 않은 기록은 보이지 않아요.
          </p>
          <ul className="card-list">
            {data.members.map((m) => (
              <MemberRow key={m.id} m={m} recentDays={data.recent_days} groupId={id} />
            ))}
          </ul>
        </>
      )}
    </main>
  )
}

function MemberRow({ m, recentDays, groupId }) {
  const s = m.latest_shared
  return (
    <li className="card overview-row">
      <div className="overview-head">
        <Avatar name={m.nickname} size={32} />
        <strong className="small">{m.nickname}</strong>
        <RoleBadge role={m.role} />
        <span className="muted tiny push-right">
          {m.last_activity ? `마지막 활동 ${timeAgo(m.last_activity)}` : '이 팀에서 쓴 글·댓글 없음'}
        </span>
      </div>

      {s ? (
        <Link to={`/community/post/${s.post_id}`} className="overview-shared">
          <span className="small">
            최근 공유: {formatDate(s.created_at)} {VIDEO_KINDS[s.kind]} 영상
            {s.reliability && <span className="muted"> · 신뢰도 {RELIABILITY[s.reliability]}</span>}
          </span>
          {/* pain 은 선수가 '컨디션·메모도 같이 보여 주기'를 골랐을 때만 true/false, 아니면 null (안 보여요) */}
          {s.pain && <span className="badge badge-failed">통증 기록 있음</span>}
          {s.check_titles.length > 0 && (
            <ul className="overview-checks tiny">
              {s.check_titles.map((t) => (
                <li key={t}>{t}</li>
              ))}
            </ul>
          )}
        </Link>
      ) : (
        <span className="muted small">이 팀에 공유한 영상이 아직 없어요.</span>
      )}
      {s && (
        <Link to={`/community/${groupId}/compare/${m.id}`} className="link-text small">
          공유 영상 두 개 나란히 비교하기
        </Link>
      )}

      <div className="overview-facts tiny">
        <span>최근 {recentDays}일 공유 {m.shared_recent}개</span>
        {/* workload 는 선수가 투구 수 화면에서 이 팀에 '코치에게 보여 주기'를 켰을 때만 와요 */}
        {m.workload && (
          <span>
            투구 수 최근 7일 {m.workload.sum7}구
            {m.workload.known_days7 < 7 && ` (${7 - m.workload.known_days7}일 기록 없음)`} · 마지막 투구{' '}
            {m.workload.days_since_last == null ? '없음' : m.workload.days_since_last === 0 ? '오늘' : `${m.workload.days_since_last}일 전`}
          </span>
        )}
        <span>
          과제 {m.tasks_open}개 남음 · {m.tasks_done}개 했어요
          {m.tasks_overdue > 0 && <strong className="overdue"> · 마감 지남 {m.tasks_overdue}</strong>}
        </span>
      </div>
    </li>
  )
}
