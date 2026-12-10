"""AI 코치 도우미 API (수업 16강의 /chat 창구).

- GET  /api/ai/status  AI(Ollama)가 준비됐는지
- POST /api/ai/chat    질문하기. analysis_id 를 주면 그 기록을 근거로 답해요.

권한: 기록을 근거로 물을 때는 '그 기록을 볼 수 있는 사람'만 (내 기록, 또는 내가 팀원인 팀에 공유된 기록).
      팀원이 공유된 기록을 물을 때는 그 선수의 다른(이전) 기록 정보는 AI 에게도 넘기지 않아요.
개인정보: 대화 내용은 저장하지 않아요. 지금은 내 PC 의 Ollama 만 써서 기록이 PC 밖으로 나가지 않아요.
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session

from .. import config
from ..access import can_see_condition, can_view_analysis
from ..ai import coach, knowledge, llm
from ..db import get_session
from ..models import Analysis, User
from ..ratelimit import FailureLimiter
from ..security import current_user

router = APIRouter(prefix="/api/ai", tags=["ai"])

# PC 의 AI 는 한 번에 한 질문씩 오래 걸려서, 한 사람이 너무 많이 보내지 못하게 해요 (10분에 20번).
AI_LIMIT_USER = FailureLimiter(max_failures=20, window_seconds=10 * 60)


class ChatIn(BaseModel):
    question: str
    analysis_id: Optional[int] = None
    history: list[dict] = []


def _kb(client):
    return knowledge.get_knowledge_base(client, config.KNOWLEDGE_DIR, config.AI_CACHE_DIR)


@router.get("/status")
def status(user: User = Depends(current_user)):
    try:
        client = llm.get_client()
    except llm.AIUnavailable as e:
        return {"ready": False, "message": str(e)}
    return {**client.status(), "documents": len(knowledge.load_chunks(config.KNOWLEDGE_DIR))}


@router.post("/chat")
def chat(body: ChatIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    question = body.question.strip()
    if not question:
        raise HTTPException(400, "질문을 적어 주세요.")
    if len(question) > coach.MAX_QUESTION:
        raise HTTPException(400, f"질문은 {coach.MAX_QUESTION}자까지예요.")

    a: Analysis | None = None
    record_text = None
    notes: list[str] = []
    show_condition = False
    if body.analysis_id is not None:
        a = db.get(Analysis, body.analysis_id)
        if a is None or not can_view_analysis(db, a, user):
            raise HTTPException(404, "분석 기록을 찾을 수 없어요.")
        if a.status != "done":
            raise HTTPException(400, "분석이 끝난 기록만 AI 에게 물어볼 수 있어요.")
        mine = a.user_id == user.id
        # 남의 공유 영상이면, 컨디션(통증 등)은 '같이 보여 주기'를 고른 경우에만 AI 에게도 넘겨요
        show_condition = can_see_condition(db, a, user)
        record_text = coach.record_context(db, a, include_previous=mine, include_condition=show_condition)
        if not body.history:                     # 첫 질문에만 '먼저 볼 점'을 보여 줘요
            notes = coach.record_notes(db, a, include_previous=mine)

    # 내 최근 투구 수도 참고해요 (내 투구 기록을 물을 때·기록을 고르지 않은 일반 질문일 때만. 남의 기록이면 안 넣어요)
    if a is None or (a.user_id == user.id and a.kind == "pitch"):
        workload = coach.workload_context(db, user)
        if workload:
            record_text = (record_text + "\n\n" if record_text else "") + "[내 최근 투구 수]\n" + workload

    wait = AI_LIMIT_USER.try_attempt(f"user:{user.id}")
    if wait:
        raise HTTPException(429, f"AI 에게 너무 많이 물어봤어요. {max(1, wait // 60)}분 뒤에 다시 물어봐 주세요.",
                            headers={"Retry-After": str(wait)})
    try:
        client = llm.get_client()
        return coach.answer(client, _kb(client), question, record_text, coach.clean_history(body.history),
                            query=coach.search_query(question, a, db, include_previous=bool(a and a.user_id == user.id)),
                            condition_pain=bool(a and a.pain and show_condition), kind=a.kind if a else None, notes=notes)
    except llm.AIUnavailable as e:
        AI_LIMIT_USER.forgive(f"user:{user.id}")      # AI 가 꺼져서 못 한 질문은 횟수에서 빼요
        raise HTTPException(503, str(e)) from e
