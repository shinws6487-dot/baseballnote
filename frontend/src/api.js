// 서버(FastAPI)와 통신하는 함수 모음. 화면 코드에서는 이 함수들만 불러 써요.
// 로그인 정보는 쿠키로 오가서, 따로 토큰을 챙길 필요가 없어요.

// 로그인이 풀렸을 때(401) 앱 전체에 알려서 로그인 화면으로 보내요.
function notifyExpired(path) {
  if (!path.startsWith('/api/auth/')) window.dispatchEvent(new Event('auth:expired'))
}

async function request(path, { method = 'GET', json, ...rest } = {}) {
  const options = { method, credentials: 'same-origin', ...rest }
  if (json !== undefined) {
    options.headers = { 'Content-Type': 'application/json' }
    options.body = JSON.stringify(json)
  }
  const res = await fetch(path, options)
  if (!res.ok) {
    if (res.status === 401) notifyExpired(path)
    let message = '서버와 통신하지 못했어요. 서버가 켜져 있는지 확인해 주세요.'
    try {
      const body = await res.json()
      if (typeof body.detail === 'string') message = body.detail
    } catch {
      /* 본문이 JSON이 아니면 기본 메시지 사용 */
    }
    const err = new Error(message)
    err.status = res.status
    throw err
  }
  return res.status === 204 ? null : res.json()
}

// ----- 로그인 -----
export const me = () => request('/api/auth/me')
export const login = (username, password) => request('/api/auth/login', { method: 'POST', json: { username, password } })
// agreePrivacy: 개인정보 처리방침 동의 체크 (서버가 동의 없이는 가입을 막아요)
export const signup = (username, nickname, password, agreePrivacy, over14) =>
  request('/api/auth/signup', { method: 'POST', json: { username, nickname, password, agree_privacy: agreePrivacy, over_14: over14 } })
export const logout = () => request('/api/auth/logout', { method: 'POST' })

// ----- 내 계정 -----
export const getAccount = () => request('/api/account')
export const changeNickname = (nickname) => request('/api/account/nickname', { method: 'PATCH', json: { nickname } })
export const changePassword = (currentPassword, newPassword) =>
  request('/api/account/password', {
    method: 'POST',
    json: { current_password: currentPassword, new_password: newPassword },
  })
// 회원 탈퇴: 비밀번호를 한 번 더 받아요. 되돌릴 수 없어요.
export const deleteAccount = (password) => request('/api/account/delete', { method: 'POST', json: { password } })

// ----- 내 분석 (투구·타격) -----
// filters: { kind: 'pitch' | 'bat', q: '검색어' } — 서버가 메모·구종에서 검색어를 찾아요 (수업 21강 검색 API)
export function listAnalyses(status, filters = {}) {
  const params = new URLSearchParams()
  if (status) params.set('status', status)
  if (filters.kind) params.set('kind', filters.kind)
  if (filters.q?.trim()) params.set('q', filters.q.trim())
  const qs = params.toString()
  return request(qs ? `/api/analyses?${qs}` : '/api/analyses')
}
// ----- AI 코치 도우미 (PC 의 Ollama) -----
export const aiStatus = () => request('/api/ai/status')
export const aiChat = ({ question, analysisId = null, history = [] }) =>
  request('/api/ai/chat', { method: 'POST', json: { question, analysis_id: analysisId, history } })

// 내 완료 기록 CSV 파일 주소 (링크로 열면 로그인 쿠키가 같이 가서 바로 내려받아져요)
export const exportCsvUrl = (kind) => `/api/analyses/export.csv?kind=${kind}`

// 휴대폰 앱(안드로이드·iOS) 안에서 열렸는지 (capacitor.config.js 의 appendUserAgent).
// 앱 화면은 파일 내려받기를 못 해서, CSV 는 휴대폰 브라우저에서 받도록 안내해요.
export const inNativeApp = () => navigator.userAgent.includes('PitchNoteApp')
export const getAnalysis = (id) => request(`/api/analyses/${id}`)
// 메모·컨디션 고치기: { memo, pitch_count, fatigue, pain } 중 바꿀 것만. 새 결과(피드백 포함)를 돌려줘요.
export const editAnalysis = (id, changes) => request(`/api/analyses/${id}`, { method: 'PATCH', json: changes })
export const deleteAnalysis = (id) => request(`/api/analyses/${id}`, { method: 'DELETE' })
export const getComparison = (before, after) => request(`/api/compare?before=${before}&after=${after}`)

// 영상 업로드는 진행률을 보여 주려고 XMLHttpRequest 를 써요 (fetch 는 업로드 진행률을 못 알려 줘요).
// recordedOn: 촬영한 날 'YYYY-MM-DD' (누적 투구 수를 찍은 날로 세요)
// 인터넷이 끊겨 실패하면 err.network = true 예요 (Upload 화면이 영상을 휴대폰에 보관해 두고 나중에 다시 올려요).
export function uploadAnalysis(
  { file, kind, hand, pitchType, armStyle, pitchCount, fatigue, pain, memo, recordedOn, trimStart, trimEnd },
  onProgress,
) {
  return new Promise((resolve, reject) => {
    const form = new FormData()
    form.append('video', file)
    form.append('kind', kind ?? 'pitch')
    form.append('hand', hand)
    form.append('pitch_type', pitchType)
    form.append('arm_style', armStyle)
    form.append('pitch_count', pitchCount ?? '')
    form.append('fatigue', fatigue ?? '')
    form.append('pain', pain ? '1' : '0')
    form.append('memo', memo)
    form.append('recorded_on', recordedOn ?? '')
    form.append('trim_start', trimStart ?? '') // 분석할 구간 (초). 비우면 영상 처음·끝
    form.append('trim_end', trimEnd ?? '')

    const xhr = new XMLHttpRequest()
    xhr.open('POST', '/api/analyses')
    xhr.withCredentials = true
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable && onProgress) onProgress(e.loaded / e.total)
    }
    xhr.onload = () => {
      let body = null
      try {
        body = JSON.parse(xhr.responseText)
      } catch {
        /* 무시 */
      }
      if (xhr.status >= 200 && xhr.status < 300) resolve(body)
      else {
        if (xhr.status === 401) notifyExpired('/api/analyses')
        reject(new Error(body?.detail || '업로드에 실패했어요.'))
      }
    }
    xhr.onerror = () => {
      const err = new Error('서버와 연결되지 않았어요. 와이파이와 서버 상태를 확인해 주세요.')
      err.network = true
      reject(err)
    }
    xhr.send(form)
  })
}

// ----- 커뮤니티: 팀 -----
export const listGroups = () => request('/api/groups')
export const createGroup = (name, kind, description) =>
  request('/api/groups', { method: 'POST', json: { name, kind, description } })
export const joinGroup = (inviteCode) => request('/api/groups/join', { method: 'POST', json: { invite_code: inviteCode } })
export const getGroup = (id) => request(`/api/groups/${id}`)
export const deleteGroup = (id) => request(`/api/groups/${id}`, { method: 'DELETE' })
export const resetInviteCode = (id) => request(`/api/groups/${id}/invite-code`, { method: 'POST' })
// 팀장 넘기기: 나는 코치가 되고, 고른 팀원이 팀장이 돼요
export const transferOwner = (groupId, userId) =>
  request(`/api/groups/${groupId}/owner`, { method: 'POST', json: { user_id: userId } })
export const setMemberRole = (groupId, userId, role) =>
  request(`/api/groups/${groupId}/members/${userId}`, { method: 'PATCH', json: { role } })
export const removeMember = (groupId, userId) =>
  request(`/api/groups/${groupId}/members/${userId}`, { method: 'DELETE' })

// ----- 커뮤니티: 게시글·댓글 -----
export const listPosts = (groupId, beforeId) =>
  request(`/api/groups/${groupId}/posts${beforeId ? `?before_id=${beforeId}` : ''}`)
// shareCondition: 영상의 컨디션(투구 수·피로·통증)도 팀원에게 보여 줄지 (기본: 안 보여 줌)
export const createPost = (groupId, body, analysisId, shareCondition = false) =>
  request(`/api/groups/${groupId}/posts`, {
    method: 'POST',
    json: { body, analysis_id: analysisId ?? null, share_condition: shareCondition },
  })
export const getPost = (id) => request(`/api/posts/${id}`)
export const deletePost = (id) => request(`/api/posts/${id}`, { method: 'DELETE' })
export const toggleLike = (id) => request(`/api/posts/${id}/like`, { method: 'POST' })
export const addComment = (postId, body, moment) =>
  request(`/api/posts/${postId}/comments`, { method: 'POST', json: { body, moment: moment || null } })
export const deleteComment = (id) => request(`/api/comments/${id}`, { method: 'DELETE' })

// ----- 코치 과제 -----
// 코치용 팀 한눈에 보기 (팀장·코치만, 이 팀에 공유한 기록·과제만)
export const getTeamOverview = (groupId) => request(`/api/groups/${groupId}/overview`)
// 코치용: 한 선수가 이 팀에 공유한 영상 목록, 그중 두 개(게시글 번호) 비교
export const getPlayerShared = (groupId, userId) => request(`/api/groups/${groupId}/members/${userId}/shared`)
export const getTeamComparison = (groupId, beforePostId, afterPostId) =>
  request(`/api/groups/${groupId}/compare?before=${beforePostId}&after=${afterPostId}`)
export const listGroupAssignments = (groupId) => request(`/api/groups/${groupId}/assignments`)
export const createAssignment = (groupId, { title, body, dueDate, assigneeIds }) =>
  request(`/api/groups/${groupId}/assignments`, {
    method: 'POST',
    json: { title, body, due_date: dueDate || null, assignee_ids: assigneeIds ?? [] },
  })
export const deleteAssignmentBatch = (groupId, batch) =>
  request(`/api/groups/${groupId}/assignments/${batch}`, { method: 'DELETE' })
export const myAssignments = () => request('/api/assignments/mine')
export const markAssignmentDone = (id, note) => request(`/api/assignments/${id}/done`, { method: 'POST', json: { note } })
export const undoAssignment = (id) => request(`/api/assignments/${id}/undo`, { method: 'POST' })
// 과제를 영상으로 제출: 내 기록을 그 팀에 글로 공유하고 '했어요'로 바꿔요
export const submitAssignmentVideo = (id, analysisId, note, shareCondition) =>
  request(`/api/assignments/${id}/submit`, {
    method: 'POST',
    json: { analysis_id: analysisId, note, share_condition: shareCondition },
  })

// ----- 새 댓글 알림 -----
export const getNotifications = () => request('/api/notifications')
export const markNotificationsRead = () => request('/api/notifications/read', { method: 'POST' })

// ----- 신고 · 차단 -----
// reason: spam 도배·광고 / abuse 욕설·괴롭힘 / privacy 개인정보 노출 / other 기타
export const reportPost = (postId, reason, detail = '') =>
  request(`/api/posts/${postId}/report`, { method: 'POST', json: { reason, detail } })
export const reportComment = (commentId, reason, detail = '') =>
  request(`/api/comments/${commentId}/report`, { method: 'POST', json: { reason, detail } })
// 팀장만: status = 'open' 처리 전 / 'done' 처리함
export const getPushInfo = () => request('/api/notifications/push') // { enabled, public_key }
export const subscribePush = (sub) => request('/api/notifications/push', { method: 'POST', json: sub })
export const unsubscribePush = (endpoint) => request('/api/notifications/push/remove', { method: 'POST', json: { endpoint } })
export const getSite = () => request('/api/site') // 운영자 이름·연락처 (로그인 없이)
export const listOperatorReports = (status = 'open') => request(`/api/admin/reports?status=${status}`)
export const listReports = (groupId, status = 'open') => request(`/api/groups/${groupId}/reports?status=${status}`)
// action: 'dismiss' 문제없음 / 'remove' 내용 삭제
export const resolveReport = (reportId, action) =>
  request(`/api/reports/${reportId}/resolve`, { method: 'POST', json: { action } })
export const listBlocks = () => request('/api/blocks')
export const blockUser = (userId) => request('/api/blocks', { method: 'POST', json: { user_id: userId } })
export const unblockUser = (userId) => request(`/api/blocks/${userId}`, { method: 'DELETE' })

// ----- 누적 투구 수 (최근 28일, 내 기록만) -----
export const getWorkload = () => request('/api/workload')
// day: 'YYYY-MM-DD' (한국 날짜), pitches: 0 이면 쉰 날
export const setPitchDay = (day, pitches, note = '') =>
  request(`/api/workload/${day}`, { method: 'PUT', json: { pitches, note } })
export const setWorkloadShare = (groupId, share) =>
  request(`/api/workload/share/${groupId}`, { method: 'PUT', json: { share } })
export const clearPitchDay = (day) => request(`/api/workload/${day}`, { method: 'DELETE' })
