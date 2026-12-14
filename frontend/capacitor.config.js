// 휴대폰 앱(안드로이드·iOS) 설정 — Capacitor 가 읽어요.
//
// 앱은 '서버 주소를 여는 껍데기'예요: 앱을 켜면 PITCH_NOTE_APP_URL 의 웹앱을 그대로 열어요.
// 왜 이렇게? 화면과 서버가 같은 주소라서 지금 쓰는 로그인 쿠키(HttpOnly)가 그대로 동작해요.
// (화면을 앱 안에 넣고 다른 주소의 서버를 부르면 iOS 가 쿠키를 '제3자 쿠키'로 보고 막아요)
// 그래서 화면을 고쳐도 서버만 새로 올리면 되고, 앱을 다시 내려받지 않아도 돼요.
//
// 사용법 (frontend 폴더, PowerShell)
//   $env:PITCH_NOTE_APP_URL = "https://내-서버-주소"
//   npm run app:sync
import { existsSync } from 'node:fs'

const url = process.env.PITCH_NOTE_APP_URL?.trim()

// 'npx cap sync/run/open' 처럼 앱을 만들 때만 주소가 꼭 필요해요. (주소 없이 sync 하면 빈 화면 앱이 돼요)
if (!url) {
  if (existsSync('android') || existsSync('ios')) {
    console.warn('\n[야구 노트] PITCH_NOTE_APP_URL 이 비어 있어요. 앱이 열 서버 주소(https://...)를 먼저 넣어 주세요.\n')
  }
} else if (!url.startsWith('https://')) {
  // 로그인 쿠키(Secure)·카메라는 https 에서만 제대로 동작해요.
  throw new Error(`PITCH_NOTE_APP_URL 은 https:// 로 시작해야 해요 (지금: ${url})`)
}

/** @type {import('@capacitor/cli').CapacitorConfig} */
export default {
  // 스토어에 한 번 올리면 바꿀 수 없는 앱 고유 이름이에요. 처음 올리기 전에만 바꿔요.
  appId: 'com.baseballnote.app',
  appName: '야구 노트',
  webDir: 'dist',
  backgroundColor: '#E9EFE7',
  // 화면 코드가 '휴대폰 앱 안'인지 알 수 있게 브라우저 정보 끝에 붙여요 (api.js 의 inNativeApp)
  appendUserAgent: 'PitchNoteApp',
  server: {
    ...(url ? { url } : {}),
    // 인터넷이 없거나 서버가 꺼져 있으면 앱 안에 넣어 둔 안내 화면을 보여 줘요 (public/offline.html)
    errorPath: 'offline.html',
  },
}
