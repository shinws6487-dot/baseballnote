import { useEffect, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { getPlayerShared, getTeamComparison } from '../api.js'
import { ErrorBox, Loading, PageHeader } from '../components/Common.jsx'
import CompareView from '../components/CompareView.jsx'
import { VIDEO_KINDS, formatDate, pitchLabel } from '../format.js'

// 코치용 '공유 영상 나란히 보기': 한 선수가 '이 팀에 공유한' 영상 두 개를 골라 비교해요.
// 공유하지 않은 기록은 목록에도 없어요. 컨디션은 선수가 '같이 보여 주기'를 고른 글만 비교에 들어가요.
// 주소: /community/:id/compare/:userId?before=글번호&after=글번호
export default function TeamCompare() {
  const { id, userId } = useParams()
  const [params, setParams] = useSearchParams()
  const [shared, setShared] = useState(null)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    getPlayerShared(id, userId).then(setShared).catch((e) => setError(e.message))
  }, [id, userId])

  const items = shared?.items ?? []
  const after = params.get('after')
  const picked = items.find((x) => String(x.post_id) === after)
  // 처음엔 '비교할 수 있는'(공유 영상이 2개 이상인) 종류 중 최근 영상의 종류로 시작해요
  const comparable = items.find((x) => items.filter((y) => y.kind === x.kind).length >= 2)
  const kind = params.get('kind') ?? picked?.kind ?? comparable?.kind ?? items[0]?.kind ?? 'pitch'
  const list = items.filter((x) => x.kind === kind)
  const kinds = [...new Set(items.map((x) => x.kind))]
  const before = params.get('before')

  // 처음에는 같은 종류의 최근 두 개를 골라요
  useEffect(() => {
    if (shared && list.length >= 2 && (!before || !after)) {
      setParams({ kind, before: String(list[1].post_id), after: String(list[0].post_id) }, { replace: true })
    }
  }, [shared, list, kind, before, after, setParams])

  const pairKey = `${before}-${after}`
  const data = result?.key === pairKey ? result.value : null
  useEffect(() => {
    if (!before || !after) return
    getTeamComparison(id, before, after)
      .then((value) => setResult({ key: `${before}-${after}`, value }))
      .catch((e) => setError(e.message))
  }, [id, before, after])

  const choose = (which) => (e) => setParams({ kind, before, after, [which]: e.target.value })
  const notEnough = shared && list.length < 2

  return (
    <main className="page">
      <PageHeader title="공유 영상 비교" subtitle={shared ? `${shared.player.nickname} · 이 팀에 공유한 영상만` : undefined}
        backTo={`/community/${id}/overview`} />
      <ErrorBox message={error} />
      {!shared && !error && <Loading />}

      {kinds.length > 1 && (
        <div className="grid-2" role="group" aria-label="비교할 영상 종류">
          {['pitch', 'bat'].map((k) => (
            <button key={k} type="button" className={`toggle ${kind === k ? 'toggle-on' : ''}`} aria-pressed={kind === k}
              onClick={() => {
                setResult(null)
                setParams({ kind: k })
              }}>
              {VIDEO_KINDS[k]}
            </button>
          ))}
        </div>
      )}

      {notEnough && (
        <p className="card empty">
          이 팀에 공유한 {VIDEO_KINDS[kind]} 영상이 2개 이상 있어야 비교할 수 있어요. 선수에게 같은 자리에서 찍은 영상을 하나 더
          공유해 달라고 해 보세요.
        </p>
      )}

      {shared && !notEnough && (
        <div className="grid-2">
          {[
            ['before', '이전', before],
            ['after', '이후', after],
          ].map(([tone, label, value]) => (
            <div key={tone} className={`pick pick-${tone}`}>
              <label htmlFor={`team-pick-${tone}`} className={`tiny strong text-${tone}`}>
                {label}
              </label>
              <select id={`team-pick-${tone}`} value={value ?? ''} onChange={choose(tone)}>
                {list.map((x) => (
                  <option key={x.post_id} value={x.post_id}>
                    {formatDate(x.created_at)} · {pitchLabel(x)}
                    {x.reliability === 'low' ? ' · 신뢰도 낮음' : ''}
                  </option>
                ))}
              </select>
            </div>
          ))}
        </div>
      )}

      {before && after && !data && !error && <Loading />}
      {data && (
        <>
          <CompareView data={data} kind={kind} />
          <div className="grid-2">
            <Link to={`/community/post/${data.before.post_id}`} className="outline-button">
              이전 글에 댓글
            </Link>
            <Link to={`/community/post/${data.after.post_id}`} className="outline-button">
              이후 글에 댓글
            </Link>
          </div>
        </>
      )}
    </main>
  )
}
