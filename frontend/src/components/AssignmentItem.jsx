import { useState } from 'react'
import { Link } from 'react-router-dom'
import { listAnalyses, markAssignmentDone, submitAssignmentVideo, undoAssignment } from '../api.js'
import { dueLabel, formatDate, pitchLabel } from '../format.js'
import { ErrorBox } from './Common.jsx'
import ConditionShare from './ConditionShare.jsx'

// 선수가 받은 과제 하나: 제목·설명·마감 + '했어요' 버튼 (한마디를 남길 수 있어요)
// '영상으로 제출'을 고르면 내 기록 하나를 팀에 공유하면서 '했어요'가 돼요 (새로 찍어 올릴 수도 있어요).
// '내 과제' 화면과 팀 과제 화면에서 같이 써요.
export default function AssignmentItem({ item, showGroup = false, onChange }) {
  const [note, setNote] = useState('')
  const [open, setOpen] = useState(false) // false / 'done' 한마디만 / 'video' 영상으로 제출
  const [records, setRecords] = useState(null) // 영상으로 제출할 때 고를 내 기록 (열 때 불러와요)
  const [pick, setPick] = useState('')
  const [shareCondition, setShareCondition] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const done = Boolean(item.done_at)
  const due = dueLabel(item.due_date)

  async function run(fn) {
    setBusy(true)
    setError('')
    try {
      const r = await fn()
      onChange({ ...item, done_at: r.done_at, done_note: r.done_note, post_id: r.post_id ?? null })
      setOpen(false)
      setNote('')
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  function openVideo() {
    setOpen('video')
    if (records === null) {
      listAnalyses('done')
        .then(setRecords)
        .catch((e) => {
          setRecords([])
          setError(e.message)
        })
    }
  }

  return (
    <article className={`card task ${done ? 'task-done' : ''}`}>
      <div className="row-between">
        <strong className="task-title">{item.title}</strong>
        {done ? (
          <span className="badge badge-done">했어요</span>
        ) : (
          due && <span className={`badge ${due === '마감 지남' || due === '오늘 마감' ? 'badge-failed' : 'badge-new'}`}>{due}</span>
        )}
      </div>
      {item.body && <p className="small task-body">{item.body}</p>}
      <span className="tiny muted">
        {[showGroup ? item.group_name : null, `${item.author.nickname} 코치`, item.due_date ? `마감 ${formatDate(item.due_date)}` : null]
          .filter(Boolean)
          .join(' · ')}
      </span>
      {done && item.done_note && <p className="small task-note">내 한마디: {item.done_note}</p>}
      {done && item.post_id && (
        <Link to={`/community/post/${item.post_id}`} className="link-text small">
          제출한 영상 보기
        </Link>
      )}

      {done ? (
        <button type="button" className="text-button muted" disabled={busy} onClick={() => run(() => undoAssignment(item.id))}>
          아직 안 했어요로 되돌리기
        </button>
      ) : open ? (
        <div className="stack-sm">
          {open === 'video' && (
            <>
              <label htmlFor={`rec-${item.id}`} className="small strong">
                제출할 영상
              </label>
              {records === null ? (
                <span className="muted small">기록을 불러오는 중…</span>
              ) : (
                <select id={`rec-${item.id}`} value={pick} onChange={(e) => setPick(e.target.value)}>
                  <option value="">내 기록 고르기</option>
                  {records.map((a) => (
                    <option key={a.id} value={a.id}>
                      {formatDate(a.created_at)} · {pitchLabel(a)}
                    </option>
                  ))}
                </select>
              )}
              <Link to={`/upload?assignment=${item.id}`} className="link-text small">
                지금 새로 찍어 올리기 (분석이 끝나면 결과 화면에서 제출해요)
              </Link>
              <ConditionShare analysis={records?.find((a) => String(a.id) === pick)} checked={shareCondition}
                onChange={setShareCondition} id={`share-${item.id}`} />
            </>
          )}
          <label htmlFor={`note-${item.id}`} className="small strong">
            코치에게 남길 한마디 (선택)
          </label>
          <input
            id={`note-${item.id}`}
            className="task-input"
            maxLength={200}
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder={open === 'video' ? '예: 3번째 영상이 제일 잘 찍혔어요' : '예: 하체 밸런스 연습 20분 했어요'}
          />
          <div className="grid-2">
            <button type="button" className="outline-button" onClick={() => setOpen(false)}>
              취소
            </button>
            {open === 'video' ? (
              <button type="button" className="primary-button small-button" disabled={busy || !pick}
                onClick={() => run(() => submitAssignmentVideo(item.id, Number(pick), note, shareCondition))}>
                영상으로 제출
              </button>
            ) : (
              <button type="button" className="primary-button small-button" disabled={busy}
                onClick={() => run(() => markAssignmentDone(item.id, note))}>
                했어요
              </button>
            )}
          </div>
        </div>
      ) : (
        <div className="grid-2">
          <button type="button" className="secondary-button small-button" onClick={openVideo}>
            영상으로 제출
          </button>
          <button type="button" className="outline-button small-button" onClick={() => setOpen('done')}>
            했어요로 표시
          </button>
        </div>
      )}
      <ErrorBox message={error} />
    </article>
  )
}
