import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { listGroups } from '../api.js'

// 처음 쓰는 사람 안내 (홈 화면). 비교 기능은 같은 자리에서 찍은 기록이 '두 개' 있어야 의미가 있어서,
// 완료된 기록이 2개가 될 때까지 해야 할 일을 순서대로 보여 줘요. 끝난 단계에는 ✓ 표시.
export default function FirstSteps({ doneCount }) {
  const [hasTeam, setHasTeam] = useState(null)

  useEffect(() => {
    listGroups()
      .then((list) => setHasTeam(list.length > 0))
      .catch(() => setHasTeam(false))
  }, [])

  const steps = [
    {
      done: doneCount >= 1,
      title: '첫 영상 올리기',
      body: '투수 옆(타격은 배가 보이는 쪽)에서, 휴대폰을 고정하고 머리부터 발끝까지 나오게 찍어요. 이 영상이 기준 기록이 돼요.',
      to: '/upload',
      action: '영상 올리기',
    },
    {
      done: doneCount >= 2,
      title: '같은 자리에서 한 번 더',
      body: '며칠 뒤 같은 위치·같은 각도에서 다시 찍어 올리면, 지난번과 무엇이 달라졌는지 알려 줘요.',
      to: '/upload',
      action: '두 번째 영상 올리기',
    },
    {
      done: hasTeam === true,
      title: '팀에서 코치와 나누기 (선택)',
      body: '아카데미·동호회 초대 코드가 있으면 팀에 들어가 영상을 공유하고 장면마다 의견을 받을 수 있어요.',
      to: '/community',
      action: '팀 보러 가기',
    },
  ]
  const next = steps.find((s) => !s.done)

  return (
    <section className="card first-steps" aria-label="처음 시작하기">
      <h2>이렇게 시작해요</h2>
      <ol>
        {steps.map((s) => (
          <li key={s.title} className={s.done ? 'fs-done' : s === next ? 'fs-now' : ''}>
            <strong>
              {s.done && <span aria-label="끝남">✓ </span>}
              {s.title}
            </strong>
            {s === next && <p className="small muted">{s.body}</p>}
          </li>
        ))}
      </ol>
      {next && (
        <Link to={next.to} className="primary-button">
          {next.action}
        </Link>
      )}
    </section>
  )
}
