import { Link } from 'react-router-dom'
import { useAuth } from '../authContext.js'
import { PageHeader } from '../components/Common.jsx'

// 개인정보 처리방침 (초안). 로그인하지 않아도 볼 수 있어요 (가입 화면에서 링크로 열어요).
// 실제로 서비스를 열기 전에 운영자 정보·연락처를 채우고 전문가 검토를 받아야 해요.
// 앱이 실제로 하는 일과 다르게 적으면 안 되니, 기능을 바꾸면 이 글도 같이 고쳐 주세요.
export default function Privacy() {
  const { user } = useAuth()
  return (
    <main className="page privacy-page">
      <PageHeader title="개인정보 처리방침" subtitle="초안 · 시행일은 서비스를 열 때 정해요" backTo={user ? '/account' : '/signup'} />

      <section className="card privacy-section">
        <h2>1. 어떤 정보를 저장하나요</h2>
        <ul>
          <li>계정: 아이디, 닉네임, 비밀번호(원래 글자가 아닌 바꾼 값만), 가입·동의 시각</li>
          <li>영상: 올린 투구·타격 영상과 거기서 뽑은 장면 사진, 관절 위치로 계산한 지표</li>
          <li>컨디션: 투구 수, 피로도, 통증 여부, 촬영한 날, 메모 (직접 입력한 경우만)</li>
          <li>투구 수 기록: 날짜별로 직접 적은 던진 공 수와 메모</li>
          <li>
            못 올린 영상: 인터넷이 약해서 못 올린 영상은 서버가 아니라 <strong>내 휴대폰 브라우저 안</strong>에 잠깐 보관해요.
            다시 올리거나 &lsquo;지우기&rsquo;를 누르면 바로 지워져요.
          </li>
          <li>팀 활동: 팀 이름, 글, 댓글, 좋아요, 코치 과제, 신고 내용, 내가 차단한 사람</li>
          <li>접속 정보: 로그인 쿠키, 무작위 대입을 막기 위한 IP 주소 (서버 메모리에만 잠깐, 최대 1시간)</li>
          <li>
            휴대폰 앱(안드로이드·iOS): 웹과 같은 서버를 여는 앱이라 더 모으는 정보는 없어요. 카메라·마이크·사진 보관함은
            영상을 찍거나 고를 때만 허락을 받아 쓰고, 같이 녹음된 소리는 영상 파일 안에 남지만 분석에는 쓰지 않아요.
          </li>
        </ul>
        <p className="small muted">
          영상은 몸의 움직임이 담긴 정보이고, 통증 여부는 건강과 관련된 정보예요. 그래서 꼭 필요한 곳에만 쓰고
          함부로 보이지 않게 지켜요.
        </p>
      </section>

      <section className="card privacy-section">
        <h2>2. 왜 저장하나요</h2>
        <ul>
          <li>지난 기록과 비교해 무엇이 달라졌는지 알려 드리려고</li>
          <li>내가 고른 팀원·코치와 영상을 나누고 의견을 주고받게 하려고</li>
          <li>AI 코치 도우미가 내 기록과 최근 투구 수를 참고해 답하게 하려고 (내가 질문할 때만)</li>
        </ul>
      </section>

      <section className="card privacy-section">
        <h2>3. 누가 볼 수 있나요</h2>
        <ul>
          <li>내 분석 기록은 나만 봐요.</li>
          <li>팀 게시글에 공유한 기록만 그 팀의 팀원이 볼 수 있어요. 전체 공개 기능은 없어요.</li>
          <li>
            공유한 영상의 컨디션(투구 수·피로·통증)과 메모는 공유할 때 &lsquo;컨디션·메모도 같이 보여 주기&rsquo;를 고른
            경우에만 팀원에게 보여요. 고르지 않으면 팀원의 화면·AI 도우미에게도 넘기지 않아요.
          </li>
          <li>과제를 영상으로 제출하면 그 영상이 과제를 낸 팀에 글로 공유돼요.</li>
          <li>팀장·코치의 '팀 한눈에 보기'와 '공유 영상 비교'에도 그 팀에 공유한 기록만 나와요. 투구 수 기록은 나만 봐요.</li>
          <li>
            신고는 그 팀의 팀장만 보고, 누가 신고했는지는 팀장에게도 알려 주지 않아요. 지금은 팀장의 글을 신고해도 그
            팀장에게 가요 (운영자 신고 창구는 준비 중이에요).
          </li>
          <li>
            다른 회사에 넘기거나 맡기지 않아요. AI 코치 도우미는 서버 컴퓨터 안의 AI(Ollama)로 돌아가서 기록이
            밖으로 나가지 않아요.
          </li>
        </ul>
      </section>

      <section className="card privacy-section">
        <h2>4. 언제까지 보관하나요</h2>
        <ul>
          <li>기록을 지우면 그 기록과 영상·장면 사진이 바로 지워져요.</li>
          <li>
            원본 영상은 올린 지 <strong>90일</strong>이 지나면 자동으로 지워요. 장면 사진 4장과 지표·피드백은 기록을 지울
            때까지 남아서, 지난 기록과 계속 비교할 수 있어요.
          </li>
          <li>
            탈퇴하면 계정과 모든 기록·영상·글이 바로 지워져요. 신고 처리 내역은 팀장의 기록이라 남지만, 그 안에 복사해 둔
            내 글 내용과 내가 쓴 신고 설명은 지워요.
          </li>
          <li>운영자가 고장에 대비해 만든 백업본에는 남아 있을 수 있어요. 백업본은 정해진 기간이 지나면 지워요.</li>
        </ul>
      </section>

      <section className="card privacy-section">
        <h2>5. 내가 할 수 있는 일</h2>
        <ul>
          <li>보기·내려받기: 앱에서 내 기록을 보고, CSV 파일로 내려받을 수 있어요.</li>
          <li>고치기: 닉네임은 내 계정 화면에서, 기록의 메모·컨디션은 결과 화면에서 고쳐요.</li>
          <li>지우기: 기록마다 지우거나, 내 계정 화면에서 탈퇴해 모두 지울 수 있어요.</li>
        </ul>
      </section>

      <section className="card privacy-section">
        <h2>6. 어떻게 지키나요</h2>
        <ul>
          <li>비밀번호는 되돌릴 수 없는 값(scrypt 해시)으로만 저장해요.</li>
          <li>로그인 쿠키는 화면 코드가 읽을 수 없게(HttpOnly) 두고, https 에서는 https 로만 보내요.</li>
          <li>영상·사진 주소도 볼 권한이 있는지 확인한 다음에만 보여 줘요.</li>
          <li>로그인·초대 코드를 여러 번 틀리면 잠시 막아요.</li>
        </ul>
      </section>

      <section className="card privacy-section">
        <h2>7. 아직 정하지 않은 것</h2>
        <ul>
          <li>운영자(개인정보 보호책임자) 이름과 연락처</li>
          <li>만 14세 미만 회원의 보호자 동의 절차</li>
          <li>백업본 보관 기간</li>
        </ul>
        <p className="small muted">서비스를 열기 전에 채우고 전문가 검토를 받을 예정이에요.</p>
      </section>

      {!user && (
        <p className="center small">
          <Link to="/signup" className="link-text">
            회원가입으로 돌아가기
          </Link>
        </p>
      )}
    </main>
  )
}
