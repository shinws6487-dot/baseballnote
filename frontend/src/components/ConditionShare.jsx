import { conditionLabel } from '../format.js'

// 팀에 영상을 공유할 때 '컨디션·메모도 같이 보여 주기' 체크칸.
// 통증·피로·메모는 건강과 관련된 내용이 들어가기 쉬워서 기본은 꺼 둬요.
// 켜면 이 팀의 팀원이 컨디션·메모와 컨디션 카드를 같이 봐요. 고른 기록에 컨디션·메모가 없으면 아무것도 안 보여요.
export default function ConditionShare({ analysis, checked, onChange, id = 'share-condition' }) {
  const text = [conditionLabel(analysis?.condition), analysis?.memo ? `메모 "${analysis.memo}"` : '']
    .filter(Boolean)
    .join(' · ')
  if (!text) return null
  return (
    <div className="card condition-share">
      <label htmlFor={id} className="check-row">
        <input id={id} type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} />
        <span>
          <strong className="small">컨디션·메모도 같이 보여 주기</strong>
          <span className="tiny muted block">
            이 기록의 {text}. 켜면 팀원도 볼 수 있어요. 끄면 영상·지표만 보여요.
          </span>
        </span>
      </label>
    </div>
  )
}
