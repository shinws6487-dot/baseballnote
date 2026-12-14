import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { listOperatorReports, listReports, resolveReport } from '../api.js'
import { ErrorBox, Loading, PageHeader } from '../components/Common.jsx'
import { timeAgo } from '../format.js'

const STATUS = { dismissed: '문제없음', removed: '내용 삭제' }

// 팀장 전용: 팀에 들어온 신고 보기·처리. 신고한 사람 이름은 보여 주지 않아요.
// operator 이면 운영자 화면(/admin/reports): 모든 팀에서 '팀장이 쓴 글·댓글'에 들어온 신고.
// 운영자는 팀원이 아니라서 글로 가는 링크 대신 신고할 때 복사해 둔 내용만 봐요.
export default function TeamReports({ operator = false }) {
  const { id } = useParams()
  const [tab, setTab] = useState('open') // open 처리 전 / done 처리함
  const [result, setResult] = useState(null) // { tab, list }: 어느 탭의 목록인지 같이 기억해요
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)

  useEffect(() => {
    let alive = true
    ;(operator ? listOperatorReports(tab) : listReports(id, tab))
      .then((list) => alive && setResult({ tab, list }))
      .catch((e) => alive && setError(e.message))
    return () => {
      alive = false
    }
  }, [id, tab, reload, operator])

  const list = result?.tab === tab ? result.list : null

  async function resolve(reportId, action) {
    setError('')
    try {
      await resolveReport(reportId, action)
      setReload((n) => n + 1)
    } catch (e) {
      setError(e.message)
    }
  }

  return (
    <main className="page">
      {operator ? (
        <PageHeader title="운영자 신고 처리" subtitle="팀장이 쓴 글·댓글에 들어온 신고" backTo="/account" />
      ) : (
        <PageHeader title="신고 처리" subtitle="팀장에게만 보여요" backTo={`/community/${id}`} />
      )}

      <div className="chips" role="tablist" aria-label="신고 목록">
        {[
          ['open', '처리 전'],
          ['done', '처리함'],
        ].map(([v, label]) => (
          <button key={v} type="button" role="tab" aria-selected={tab === v} className={`chip ${tab === v ? 'chip-on' : ''}`}
            onClick={() => setTab(v)}>
            {label}
          </button>
        ))}
      </div>

      <ErrorBox message={error} />
      {!list && !error && <Loading />}
      {list && list.length === 0 && (
        <p className="card empty">{tab === 'open' ? '처리할 신고가 없어요.' : '처리한 신고가 없어요.'}</p>
      )}
      {list && list.length > 0 && (
        <ul className="card-list">
          {list.map((r) => (
            <li key={r.id} className="card report-row">
              <span className="row-between">
                <strong className="small">
                  {r.reason_label}
                  <span className="muted"> · {r.target_kind === 'post' ? '글' : '댓글'} · {r.author}</span>
                  {operator && <span className="muted"> · {r.group_name}</span>}
                </strong>
                <span className="muted tiny">{timeAgo(r.created_at)}</span>
              </span>
              <blockquote className="report-excerpt small">{r.excerpt}</blockquote>
              {r.detail && <span className="small">신고 내용: {r.detail}</span>}
              {r.content_gone ? (
                <span className="muted tiny">이미 지워진 {r.target_kind === 'post' ? '글' : '댓글'}이에요.</span>
              ) : (
                r.post_id && !operator && (
                  <Link to={`/community/post/${r.post_id}`} className="link-text">
                    {r.target_kind === 'post' ? '글 보러 가기' : '댓글이 달린 글 보러 가기'}
                  </Link>
                )
              )}
              {r.status === 'open' ? (
                <div className="grid-2">
                  <button type="button" className="outline-button" onClick={() => resolve(r.id, 'dismiss')}>
                    문제없음
                  </button>
                  <button type="button" className="danger-button" disabled={r.content_gone}
                    onClick={() => resolve(r.id, 'remove')}>
                    {r.target_kind === 'post' ? '글 삭제' : '댓글 삭제'}
                  </button>
                </div>
              ) : (
                <span className="badge">{STATUS[r.status]}</span>
              )}
            </li>
          ))}
        </ul>
      )}
      <p className="muted small">
        같은 글·댓글에 들어온 신고는 한 번에 같이 처리돼요. 반복되면 팀원 화면에서 내보낼 수 있어요.
      </p>
    </main>
  )
}
