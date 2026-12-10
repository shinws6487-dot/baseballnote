import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { myAssignments, submitAssignmentVideo } from '../api.js'
import ConditionShare from './ConditionShare.jsx'
import { ErrorBox } from './Common.jsx'

// 결과 화면의 '과제로 제출하기' 카드: 이 영상을 코치가 낸 과제에 제출해요.
// 제출하면 그 팀에 글로 공유되고 과제가 '했어요'가 돼요. 아직 안 한 과제가 없으면 아무것도 안 보여요.
// 과제 화면의 '영상 찍어 올리기'로 왔으면 그 과제를 먼저 골라 둬요 (Upload 화면이 sessionStorage 에 적어 둬요).
export default function AssignmentSubmit({ analysis }) {
  const [tasks, setTasks] = useState(null)
  const [taskId, setTaskId] = useState('')
  const [note, setNote] = useState('')
  const [shareCondition, setShareCondition] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [postId, setPostId] = useState(null)

  useEffect(() => {
    myAssignments()
      .then((list) => {
        const open = list.filter((t) => !t.done_at)
        setTasks(open)
        const wanted = sessionStorage.getItem('pn_assignment')
        if (wanted && open.some((t) => String(t.id) === wanted)) {
          setTaskId(wanted)
          sessionStorage.removeItem('pn_assignment')
        } else if (open.length === 1) {
          setTaskId(String(open[0].id))
        }
      })
      .catch(() => setTasks([]))
  }, [])

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      const r = await submitAssignmentVideo(Number(taskId), analysis.id, note, shareCondition)
      setPostId(r.post_id)
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  if (postId) {
    return (
      <section className="card assignment-submit">
        <strong>과제로 제출했어요</strong>
        <span className="small muted">팀에 글로 올라가서 코치가 볼 수 있어요.</span>
        <Link to={`/community/post/${postId}`} className="link-text small">
          올린 글 보기
        </Link>
      </section>
    )
  }
  if (!tasks || tasks.length === 0 || analysis.status !== 'done') return null

  return (
    <form className="card assignment-submit" onSubmit={submit}>
      <strong>코치 과제로 제출하기</strong>
      <label htmlFor="submit-task" className="small">
        어느 과제에 낼까요?
      </label>
      <select id="submit-task" value={taskId} onChange={(e) => setTaskId(e.target.value)}>
        <option value="">과제 고르기</option>
        {tasks.map((t) => (
          <option key={t.id} value={t.id}>
            {t.group_name} · {t.title}
          </option>
        ))}
      </select>
      <input className="task-input" maxLength={200} value={note} onChange={(e) => setNote(e.target.value)}
        placeholder="코치에게 남길 한마디 (선택)" aria-label="코치에게 남길 한마디" />
      <ConditionShare analysis={analysis} checked={shareCondition} onChange={setShareCondition} id="submit-share-condition" />
      <ErrorBox message={error} />
      <button type="submit" className="primary-button small-button" disabled={!taskId || busy}>
        {busy ? '제출하는 중…' : '이 영상으로 제출'}
      </button>
    </form>
  )
}
