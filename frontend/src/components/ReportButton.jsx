import { useState } from 'react'
import { reportComment, reportPost } from '../api.js'
import { REPORT_REASONS } from '../format.js'
import { ErrorBox } from './Common.jsx'

// 글·댓글 '신고' 버튼. 누르면 이유를 고르는 작은 칸이 펼쳐져요.
// 신고는 팀장에게만 가고(팀장이 쓴 글이면 운영자에게), 신고한 사람 이름은 누구에게도 안 보여요.
// target: { kind: 'post' | 'comment', id }
export default function ReportButton({ target }) {
  const [open, setOpen] = useState(false)
  const [reason, setReason] = useState('')
  const [detail, setDetail] = useState('')
  const [done, setDone] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  if (done) return <span className="muted tiny">신고했어요. {done === 'operator' ? '운영자' : '팀장'}가 확인할 거예요.</span>
  if (!open) {
    return (
      <button type="button" className="tiny-button" onClick={() => setOpen(true)}>
        신고
      </button>
    )
  }

  async function submit() {
    setError('')
    setBusy(true)
    try {
      const send = target.kind === 'post' ? reportPost : reportComment
      const r = await send(target.id, reason, detail)
      setDone(r.to_operator ? 'operator' : 'owner')
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }

  return (
    <div className="report-box">
      <span className="small strong">무엇이 불편했나요?</span>
      <div className="chips" role="group" aria-label="신고 이유">
        {Object.entries(REPORT_REASONS).map(([v, label]) => (
          <button key={v} type="button" className={`chip ${reason === v ? 'chip-on' : ''}`} aria-pressed={reason === v}
            onClick={() => setReason(v)}>
            {label}
          </button>
        ))}
      </div>
      <input type="text" maxLength={200} value={detail} onChange={(e) => setDetail(e.target.value)}
        placeholder="덧붙일 말 (선택)" aria-label="덧붙일 말" className="report-detail" />
      <span className="muted tiny">팀장에게만 보이고(팀장 글이면 운영자에게), 누가 신고했는지는 알려 주지 않아요.</span>
      <ErrorBox message={error} />
      <div className="confirm-row">
        <button type="button" className="danger-button" disabled={!reason || busy} onClick={submit}>
          신고하기
        </button>
        <button type="button" className="text-button" onClick={() => setOpen(false)}>
          취소
        </button>
      </div>
    </div>
  )
}
