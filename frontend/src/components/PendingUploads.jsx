import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { uploadAnalysis } from '../api.js'
import { VIDEO_KINDS, formatDate } from '../format.js'
import { listPending, removePending } from '../pendingUploads.js'

// 인터넷이 약해서 못 올리고 휴대폰에 보관해 둔 영상 (홈 화면 맨 위).
// - 인터넷이 다시 연결되면(online 이벤트) 자동으로 차례대로 올려요.
// - 직접 '다시 올리기'를 누를 수도 있고, 필요 없으면 '지우기'로 휴대폰에서 지워요.
export default function PendingUploads() {
  const [items, setItems] = useState([])
  const [state, setState] = useState({}) // 영상별 상태: { [id]: { progress, error, doneId } }
  const running = useRef(false)

  const refresh = useCallback(() => listPending().then(setItems), [])

  const retryAll = useCallback(async () => {
    if (running.current) return
    running.current = true
    try {
      for (const item of await listPending()) {
        setState((s) => ({ ...s, [item.id]: { progress: 0 } }))
        try {
          const created = await uploadAnalysis(item.fields, (p) =>
            setState((s) => ({ ...s, [item.id]: { progress: p } })))
          await removePending(item.id)
          setState((s) => ({ ...s, [item.id]: { doneId: created.id } }))
        } catch (e) {
          setState((s) => ({ ...s, [item.id]: { error: e.message } }))
          if (e.network) break // 아직 연결이 안 되면 나머지도 실패하니 멈춰요
        }
      }
    } finally {
      running.current = false
    }
  }, [])

  useEffect(() => {
    // 처음 열 때 목록을 읽고, 인터넷이 되면 바로 한 번 올려 봐요
    listPending().then((list) => {
      setItems(list)
      if (list.length && navigator.onLine) retryAll()
    })
    window.addEventListener('online', retryAll)
    return () => window.removeEventListener('online', retryAll)
  }, [retryAll])

  async function discard(id) {
    await removePending(id)
    refresh()
  }

  if (items.length === 0) return null
  return (
    <section className="card pending-card" aria-live="polite">
      <strong>휴대폰에 보관한 영상 {items.length}개</strong>
      <span className="muted small">인터넷이 약해서 못 올린 영상이에요. 연결되면 자동으로 올려요.</span>
      <ul className="card-list">
        {items.map((item) => {
          const st = state[item.id] ?? {}
          return (
            <li key={item.id} className="pending-row">
              <span className="small">
                {VIDEO_KINDS[item.fields.kind] ?? '투구'} 영상 · 찍은 날 {formatDate(item.fields.recordedOn || item.savedAt)}
              </span>
              {st.doneId ? (
                <Link to={`/analyzing/${st.doneId}`} className="link-text small">
                  올렸어요 · 분석 보기
                </Link>
              ) : st.progress !== undefined && !st.error ? (
                <span className="muted tiny">올리는 중… {Math.round(st.progress * 100)}%</span>
              ) : (
                <span className="pending-actions">
                  {st.error && <span className="tiny error-text">{st.error}</span>}
                  <button type="button" className="text-button" onClick={retryAll}>
                    다시 올리기
                  </button>
                  <button type="button" className="text-button muted" onClick={() => discard(item.id)}>
                    지우기
                  </button>
                </span>
              )}
            </li>
          )
        })}
      </ul>
    </section>
  )
}
