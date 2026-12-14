import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { clearPitchDay, getWorkload, setPitchDay, setWorkloadShare } from '../api.js'
import { ErrorBox, Loading, PageHeader, TabBar } from '../components/Common.jsx'

// 누적 투구 수: 최근 28일 동안 하루에 몇 개를 던졌는지.
// '몇 개까지 괜찮다'는 정답은 말하지 않아요 (나이·팀·대회 규정마다 달라요). 숫자만 보여 주고 판단은 선수·코치가 해요.
export default function Workload() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)

  useEffect(() => {
    let alive = true
    getWorkload()
      .then((d) => alive && setData(d))
      .catch((e) => alive && setError(e.message))
    return () => {
      alive = false
    }
  }, [reload])

  return (
    <main className="page page-with-tabs">
      <PageHeader title="투구 수" subtitle="최근 4주 동안 던진 공" />
      <ErrorBox message={error} />
      {!data && !error && <Loading />}
      {data && (
        <>
          <Summary data={data} />
          <DayBars days={data.days} today={data.today} />
          <DayForm key={reload} today={data.today} days={data.days} onSaved={() => setReload((n) => n + 1)} />
          {data.shares.length > 0 && <ShareWithCoach shares={data.shares} />}
          <p className="muted small">
            하루 투구 수와 쉬는 날은 나이·팀·대회 규정에 따라 달라요. 앱은 정답 숫자를 정하지 않아요.
            숫자가 평소와 다르게 늘었다면 코치와 먼저 이야기해 보세요.{' '}
            <Link to="/ai" className="link-text">
              AI 코치 도우미에게 물어보기
            </Link>
          </p>
        </>
      )}
      <TabBar />
    </main>
  )
}

function Summary({ data }) {
  const since = data.days_since_last
  return (
    <section className="workload-summary">
      <div className="card stat">
        <span className="muted tiny">최근 7일</span>
        <strong className="stat-number">{data.sum7}구</strong>
        <span className="muted tiny">
          던진 날 {data.throw_days7}일{data.known_days7 < 7 ? ` · ${7 - data.known_days7}일은 기록 없음` : ''}
        </span>
      </div>
      <div className="card stat">
        {/* 그 전 기간에 기록이 1주 이상 쌓여야 평균을 보여 줘요 (모르는 날을 0으로 치지 않으려고) */}
        <span className="muted tiny">
          {data.prev_week_avg != null ? `그 전 ${Math.round(data.prev_span_days / 7)}주 (주당 평균)` : '그 전 주당 평균'}
        </span>
        <strong className="stat-number">{data.prev_week_avg != null ? `${data.prev_week_avg}구` : '—'}</strong>
        <span className="muted tiny">
          {data.prev_week_avg != null ? `4주 합계 ${data.sum28}구` : '기록이 1주 넘게 쌓이면 보여요'}
        </span>
      </div>
      <div className="card stat">
        <span className="muted tiny">마지막으로 던진 날</span>
        <strong className="stat-number">{since == null ? '—' : since === 0 ? '오늘' : `${since}일 전`}</strong>
        <span className="muted tiny">{data.streak > 1 ? `오늘까지 ${data.streak}일 연속` : ' '}</span>
      </div>
    </section>
  )
}

// 28일 막대. 막대 높이 = 그날 투구 수. 기록이 없는 날은 점선, 쉰 날(0)은 '쉼'.
function DayBars({ days, today }) {
  const max = Math.max(30, ...days.map((d) => d.pitches || 0))
  return (
    <section className="card">
      <div className="day-bars" role="img" aria-label={`최근 28일 투구 수. 오늘 ${days.at(-1).pitches ?? '기록 없음'}`}>
        {days.map((d) => {
          const label = `${d.date.slice(5).replace('-', '/')} ${d.pitches == null ? '기록 없음' : d.pitches === 0 ? '쉼' : `${d.pitches}구`}`
          return (
            <div key={d.date} className={`day-bar ${d.date === today ? 'is-today' : ''}`} title={label}>
              {d.pitches == null ? (
                <span className="bar-unknown" />
              ) : d.pitches === 0 ? (
                <span className="bar-rest">쉼</span>
              ) : (
                <span className={`bar-fill ${d.source === 'video' ? 'from-video' : ''}`}
                  style={{ height: `${Math.max(6, (d.pitches / max) * 100)}%` }} />
              )}
            </div>
          )
        })}
      </div>
      <div className="row-between tiny muted">
        <span>{days[0].date.slice(5).replace('-', '/')}</span>
        <span>오늘</span>
      </div>
      <p className="tiny muted legend">
        <span className="legend-dot" /> 직접 적은 수 <span className="legend-dot from-video" /> 영상의 &lsquo;몇 번째 공&rsquo;으로
        짐작 (촬영한 날 기준) <span className="legend-line" /> 기록 없음
      </p>
    </section>
  )
}

// 그날 던진 공 수 적기 (영상을 안 찍은 날도). 0 = 쉰 날.
function DayForm({ today, days, onSaved }) {
  const [day, setDay] = useState(today)
  const current = days.find((d) => d.date === day)
  const logged = current?.source === 'log'
  const [pitches, setPitches] = useState(logged ? String(current.pitches) : '')
  const [note, setNote] = useState(logged ? current.note : '')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  function pickDay(value) {
    setDay(value)
    const d = days.find((x) => x.date === value)
    setPitches(d?.source === 'log' ? String(d.pitches) : '')
    setNote(d?.source === 'log' ? d.note : '')
  }

  async function save(value) {
    setError('')
    setBusy(true)
    try {
      await setPitchDay(day, Number(value), note)
      onSaved()
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }

  async function clear() {
    setBusy(true)
    try {
      await clearPitchDay(day)
      onSaved()
    } catch (e) {
      setError(e.message)
      setBusy(false)
    }
  }

  return (
    <form className="card account-card" onSubmit={(e) => { e.preventDefault(); save(pitches) }}>
      <h2>던진 공 적기</h2>
      <p className="small muted">영상을 안 찍은 날도 적어 두면 4주 흐름이 정확해져요. 적은 수가 영상보다 먼저예요.</p>
      <div className="condition-row">
        <label htmlFor="wl-day" className="small">날짜</label>
        <input id="wl-day" type="date" value={day} max={today} onChange={(e) => pickDay(e.target.value)} className="date-input" />
      </div>
      <div className="condition-row">
        <label htmlFor="wl-count" className="small">던진 공</label>
        <input id="wl-count" type="number" inputMode="numeric" min="0" max="500" value={pitches}
          onChange={(e) => setPitches(e.target.value)} placeholder="예: 45" className="count-input" />
      </div>
      <div className="field">
        <label htmlFor="wl-note">메모 (선택)</label>
        <input id="wl-note" type="text" maxLength={100} value={note} onChange={(e) => setNote(e.target.value)}
          placeholder="예: 연습 경기 3이닝, 불펜 30개" />
      </div>
      <ErrorBox message={error} />
      <div className="grid-2">
        <button type="submit" className="outline-button" disabled={busy || pitches === ''}>
          저장
        </button>
        <button type="button" className="outline-button" disabled={busy} onClick={() => save(0)}>
          이날은 쉬었어요
        </button>
      </div>
      {logged && (
        <button type="button" className="text-button muted" disabled={busy} onClick={clear}>
          이날 적은 기록 지우기
        </button>
      )}
    </form>
  )
}

// 팀마다 '코치에게 보여 주기'. 켜면 그 팀의 팀장·코치가 요약 숫자(최근 7일·마지막 투구일)만 봐요 (기본 꺼짐).
function ShareWithCoach({ shares }) {
  const [on, setOn] = useState(() => Object.fromEntries(shares.map((s) => [s.group_id, s.share])))
  const [error, setError] = useState('')

  async function toggle(groupId, share) {
    setError('')
    try {
      await setWorkloadShare(groupId, share)
      setOn((o) => ({ ...o, [groupId]: share }))
    } catch (e) {
      setError(e.message)
    }
  }

  return (
    <section className="card">
      <h2 className="small strong">코치에게 보여 주기</h2>
      <p className="muted tiny">
        켠 팀의 팀장·코치는 &lsquo;팀 한눈에 보기&rsquo;에서 최근 7일 합계와 마지막으로 던진 날만 봐요. 날짜별 메모는 안 보여요.
      </p>
      {shares.map((s) => (
        <label key={s.group_id} className="check">
          <input type="checkbox" checked={!!on[s.group_id]} onChange={(e) => toggle(s.group_id, e.target.checked)} />
          {s.name}
        </label>
      ))}
      <ErrorBox message={error} />
    </section>
  )
}
