// 인터넷이 약해서 못 올린 영상을 휴대폰(브라우저) 안에 잠깐 보관해요. → 연결되면 다시 올려요.
//
// 왜 IndexedDB 인가요?
// - localStorage 는 글자만, 그것도 5MB 정도까지만 저장돼요. 영상(수십 MB)은 못 넣어요.
// - IndexedDB 는 브라우저 안의 작은 데이터베이스라서 파일(Blob)도 그대로 저장할 수 있어요.
// 보관한 영상은 이 휴대폰 브라우저에만 있고, 다시 올리기에 성공하거나 '지우기'를 누르면 바로 지워요.

const DB_NAME = 'pitch-note'
const STORE = 'pending-uploads'

function openDb() {
  return new Promise((resolve, reject) => {
    if (typeof indexedDB === 'undefined') {
      reject(new Error('이 브라우저는 영상을 보관할 수 없어요.'))
      return
    }
    const req = indexedDB.open(DB_NAME, 1)
    req.onupgradeneeded = () => req.result.createObjectStore(STORE, { keyPath: 'id' })
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
  })
}

// 저장소 하나를 열고 일을 한 다음 닫아요. fn 은 저장소(store)를 받아 요청(request)을 돌려줘요.
async function withStore(mode, fn) {
  const db = await openDb()
  try {
    return await new Promise((resolve, reject) => {
      const tx = db.transaction(STORE, mode)
      const req = fn(tx.objectStore(STORE))
      tx.oncomplete = () => resolve(req?.result)
      tx.onerror = () => reject(tx.error)
      tx.onabort = () => reject(tx.error ?? new Error('보관하지 못했어요. 휴대폰 저장 공간을 확인해 주세요.'))
    })
  } finally {
    db.close()
  }
}

// fields: uploadAnalysis 에 넘길 값들 (file 포함)
export async function savePending(fields) {
  const item = { id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`, savedAt: new Date().toISOString(), fields }
  await withStore('readwrite', (s) => s.put(item))
  return item
}

export async function listPending() {
  try {
    const items = await withStore('readonly', (s) => s.getAll())
    return (items ?? []).sort((a, b) => a.savedAt.localeCompare(b.savedAt))
  } catch {
    return [] // 보관 기능을 못 쓰는 브라우저면 '없음'으로
  }
}

export const removePending = (id) => withStore('readwrite', (s) => s.delete(id))
