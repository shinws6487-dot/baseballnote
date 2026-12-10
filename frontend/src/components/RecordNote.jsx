import { useState } from 'react'
import { editAnalysis } from '../api.js'
import { FATIGUE, conditionLabel } from '../format.js'
import { ErrorBox } from './Common.jsx'

// 결과 화면의 '메모·컨디션' 카드. 올린 뒤에도 고칠 수 있어요.
// 고치면 서버가 컨디션 카드(통증, 투구 수 차이 등)가 들어 있는 피드백을 다시 만들어 돌려줘요 → onSaved(새 결과)
export default function RecordNote({ analysis, onSaved }) {
  const [editing, setEditing] = useState(false)
  const isBat = analysis.kind === 'bat'
  const condition = conditionLabel(analysis.condition)

  if (!editing) {
    return (
      <section className="card record-note">
        <div className="record-note-text">
          <strong className="small">메모·컨디션</strong>
          <span className="small">{analysis.memo || <span className="muted">메모 없음</span>}</span>
          {condition && <span className="muted small">{condition}</span>}
        </div>
        <button type="button" className="tiny-button" onClick={() => setEditing(true)}>
          고치기
        </button>
      </section>
    )
  }
  return (
    <EditForm
      analysis={analysis}
      isBat={isBat}
      onCancel={() => setEditing(false)}
      onSaved={(next) => {
        setEditing(false)
        onSaved(next)
      }}
    />
  )
}

function EditForm({ analysis, isBat, onCancel, onSaved }) {
  const c = analysis.condition || {}
  const [memo, setMemo] = useState(analysis.memo || '')
  const [pitchCount, setPitchCount] = useState(c.pitch_count ?? '')
  const [fatigue, setFatigue] = useState(c.fatigue || '')
  const [pain, setPain] = useState(Boolean(c.pain))
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function save(e) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      const changes = { memo, fatigue: fatigue || null, pain }
      // 빈칸이면 null = '입력 안 함'으로 지워요
      if (!isBat) changes.pitch_count = pitchCount === '' ? null : Number(pitchCount)
      onSaved(await editAnalysis(analysis.id, changes))
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <form className="card record-note-form" onSubmit={save}>
      <strong className="small">메모·컨디션 고치기</strong>
      {!isBat && (
        <div className="condition-row">
          <label htmlFor="edit-count" className="small">
            오늘 몇 번째 공?
          </label>
          <input id="edit-count" type="number" inputMode="numeric" min="1" max="300" className="count-input"
            value={pitchCount} onChange={(e) => setPitchCount(e.target.value)} placeholder="예: 40" />
        </div>
      )}
      <div className="chips" role="group" aria-label="피로도">
        {Object.entries(FATIGUE).map(([v, label]) => (
          <button key={v} type="button" className={`chip ${fatigue === v ? 'chip-on' : ''}`} aria-pressed={fatigue === v}
            onClick={() => setFatigue(fatigue === v ? '' : v)}>
            {label}
          </button>
        ))}
        <button type="button" className={`chip ${pain ? 'chip-on' : ''}`} aria-pressed={pain} onClick={() => setPain((v) => !v)}>
          통증 있음
        </button>
      </div>
      <div className="field">
        <label htmlFor="edit-memo">메모</label>
        <input id="edit-memo" type="text" maxLength={200} value={memo} onChange={(e) => setMemo(e.target.value)} />
      </div>
      <ErrorBox message={error} />
      <div className="confirm-row">
        <button type="submit" className="outline-button record-note-save" disabled={busy}>
          {busy ? '저장 중…' : '저장'}
        </button>
        <button type="button" className="text-button" onClick={onCancel}>
          취소
        </button>
      </div>
    </form>
  )
}
