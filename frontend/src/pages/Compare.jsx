import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { getComparison, listAnalyses } from '../api.js'
import { ErrorBox, Loading, PageHeader, TabBar } from '../components/Common.jsx'
import CompareView from '../components/CompareView.jsx'
import { VIDEO_KINDS, formatDate, pitchLabel } from '../format.js'

export default function Compare() {
  const [params, setParams] = useSearchParams()
  const [doneList, setDoneList] = useState(null)
  // 비교 결과 + 어느 두 기록(before-after)의 결과인지 이름표. 고른 기록이 바뀌면 이름표가 달라져서 자동으로 '불러오는 중'이 돼요.
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  const before = params.get('before')
  const after = params.get('after')

  // 완료된 기록 목록 (선택 상자용)
  useEffect(() => {
    listAnalyses('done')
      .then(setDoneList)
      .catch((e) => setError(e.message))
  }, [])

  // 투구와 타격은 서로 비교할 수 없어서, 한 종류만 골라 보여 줘요.
  // 주소에 비교 대상이 있으면 그 기록의 종류, 없으면 가장 최근 기록의 종류로 시작해요.
  const kinds = [...new Set((doneList ?? []).map((a) => a.kind))]
  const picked = doneList?.find((a) => String(a.id) === after)
  const kind = params.get('kind') ?? picked?.kind ?? doneList?.[0]?.kind ?? 'pitch'
  const list = (doneList ?? []).filter((a) => a.kind === kind)

  // 비교 대상이 없으면 최근 2개를 골라요. 사진 파일이 지워진 기록은 사진이 안 나와서,
  // 사진이 있는 기록 2개가 있으면 그쪽을 먼저 골라요.
  useEffect(() => {
    if (doneList && list.length >= 2 && (!before || !after)) {
      const withFiles = list.filter((a) => !a.files_missing)
      const pool = withFiles.length >= 2 ? withFiles : list
      setParams({ kind, before: String(pool[1].id), after: String(pool[0].id) }, { replace: true })
    }
  }, [doneList, list, kind, before, after, setParams])

  const pairKey = `${before}-${after}`
  const data = result?.key === pairKey ? result.value : null

  useEffect(() => {
    if (!before || !after) return
    getComparison(before, after)
      .then((value) => setResult({ key: `${before}-${after}`, value }))
      .catch((e) => setError(e.message))
  }, [before, after])

  const choose = (which) => (e) => {
    const next = { kind, before, after, [which]: e.target.value }
    setParams(next)
  }

  function switchKind(k) {
    setResult(null)
    setParams({ kind: k })    // 비교 대상은 그 종류의 최근 2개로 다시 골라요
  }

  const notEnough = doneList && list.length < 2

  return (
    <main className="page page-with-tabs">
      <PageHeader title="비포·애프터 비교" />
      <ErrorBox message={error} />

      {kinds.length > 1 && (
        <div className="grid-2" role="group" aria-label="비교할 영상 종류">
          {['pitch', 'bat'].map((k) => (
            <button key={k} type="button" className={`toggle ${kind === k ? 'toggle-on' : ''}`} aria-pressed={kind === k}
              onClick={() => switchKind(k)}>
              {VIDEO_KINDS[k]}
            </button>
          ))}
        </div>
      )}

      {notEnough && (
        <div className="stack">
          <p className="card empty">완료된 {VIDEO_KINDS[kind]} 기록이 2개 이상 있어야 비교할 수 있어요.</p>
          <Link to="/upload" className="primary-button">
            새 영상 올리기
          </Link>
        </div>
      )}

      {doneList && !notEnough && (
        <div className="grid-2">
          <PickBox label="이전" tone="before" value={before} list={list} onChange={choose('before')} />
          <PickBox label="이후" tone="after" value={after} list={list} onChange={choose('after')} />
        </div>
      )}

      {!data && !notEnough && !error && <Loading />}
      {data && (
        <>
          <CompareView data={data} kind={kind} />

          <Link to="/trends" className="secondary-button">
            전체 기록의 지표 흐름 보기
          </Link>
          <Link to="/upload" className="primary-button">
            새 영상 올리기
          </Link>
        </>
      )}

      <TabBar />
    </main>
  )
}

function PickBox({ label, tone, value, list, onChange }) {
  const id = `pick-${tone}`
  return (
    <div className={`pick pick-${tone}`}>
      <label htmlFor={id} className={`tiny strong text-${tone}`}>
        {label}
      </label>
      <select id={id} value={value ?? ''} onChange={onChange}>
        {list.map((a) => (
          <option key={a.id} value={a.id}>
            {formatDate(a.created_at)} · {pitchLabel(a)}
            {a.files_missing ? ' · 사진 없음' : ''}
            {a.reliability === 'low' ? ' · 신뢰도 낮음' : ''}
          </option>
        ))}
      </select>
    </div>
  )
}
