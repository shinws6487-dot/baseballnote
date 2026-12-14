"""누적 투구 수: 최근 28일 동안 하루에 몇 개를 던졌는지 모아 보여 줘요. (내 기록만)

하루 투구 수를 정하는 순서
1) 직접 적은 기록(PitchDay)이 있으면 그 값 (0 = 쉰 날)
2) 없으면 그날 찍은 투구 영상의 '오늘 몇 번째 공' 중 가장 큰 값 (예: 20구째, 65구째 영상 → 그날 최소 65개)
   '그날'은 영상의 촬영일(recorded_on)이에요. 촬영일을 안 적었으면 올린 날로 봐요.
3) 둘 다 없으면 '모름' (0으로 치지 않아요. 안 적은 날을 쉰 날로 착각하지 않게)

앱의 방향대로 '몇 개까지 던져도 된다'는 정답은 말하지 않아요.
나이·팀·대회 규정에 따라 다르니, 숫자(사실)만 보여 주고 판단은 선수·코치가 해요.

코치에게 보여 주기: 선수가 팀마다 직접 켠 경우만(Membership.share_workload, 기본 꺼짐)
그 팀의 팀장·코치가 '팀 한눈에 보기'에서 요약 숫자(최근 7일·마지막 투구일)를 봐요. 날짜별 메모는 안 보여요.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from ..access import require_member
from ..db import get_session
from ..models import Analysis, Group, Membership, PitchDay, User, now_utc
from ..security import current_user

router = APIRouter(prefix="/api/workload", tags=["workload"])

KST = timezone(timedelta(hours=9))
WINDOW = 28          # 보여 주는 날 수 (4주)


class PitchDayIn(BaseModel):
    pitches: int
    note: str = ""


def today_kst() -> date:
    return datetime.now(KST).date()


def _kst_day(dt: datetime) -> date:
    if dt.tzinfo is None:                     # SQLite 는 시간대를 안 저장해요 → UTC 로 봐요
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(KST).date()


def daily_pitches(db: Session, user: User, start: date, end: date) -> dict[date, dict]:
    """start~end(한국 날짜) 하루하루의 투구 수. 알 수 없는 날은 빠져 있어요."""
    out: dict[date, dict] = {}
    # 영상에서 짐작 (하루 앞뒤로 넉넉히 가져와서 한국 날짜로 다시 나눠요)
    # 찍은 날은 올린 날보다 늦을 수 없어서, '올린 시각 >= 시작일' 조건으로 빠지는 영상은 없어요.
    since = datetime.combine(start - timedelta(days=1), datetime.min.time(), tzinfo=timezone.utc)
    rows = db.exec(select(Analysis).where(Analysis.user_id == user.id, Analysis.kind == "pitch",
                                          Analysis.created_at >= since)).all()
    for a in rows:
        d = a.recorded_on or _kst_day(a.created_at)       # 찍은 날 (없으면 올린 날)
        if not start <= d <= end:
            continue
        info = out.setdefault(d, {"pitches": None, "source": "video", "note": "", "video_count": 0})
        info["video_count"] += 1
        if a.pitch_count and (info["pitches"] is None or a.pitch_count > info["pitches"]):
            info["pitches"] = a.pitch_count
    # 영상은 있는데 투구 수를 안 적은 날은 '모름'
    out = {d: v for d, v in out.items() if v["pitches"] is not None}
    # 직접 적은 기록이 이겨요
    logs = db.exec(select(PitchDay).where(PitchDay.user_id == user.id,
                                          PitchDay.day >= start, PitchDay.day <= end)).all()
    for log in logs:
        prev = out.get(log.day, {})
        out[log.day] = {"pitches": log.pitches, "source": "log", "note": log.note,
                        "video_count": prev.get("video_count", 0)}
    return out


def summarize(days: list[dict], today: date) -> dict:
    """화면 위쪽에 보여 줄 숫자들 (평가 말 없이 사실만)."""
    by_date = {d["date"]: d for d in days}
    last7 = [by_date[(today - timedelta(days=i)).isoformat()] for i in range(7)]
    earlier = [by_date[(today - timedelta(days=i)).isoformat()] for i in range(7, WINDOW)]

    def known(ds: list[dict]) -> list[dict]:          # 투구 수를 아는 날만
        return [d for d in ds if d["pitches"] is not None]

    sum7 = sum(d["pitches"] for d in known(last7))
    sum_earlier = sum(d["pitches"] for d in known(earlier))
    # '그 전 주당 평균'은 기록이 있는 기간으로 나눠요. 기록을 시작한 지 10일인데 3주로 나누면
    # 모르는 날을 0(쉰 날)으로 친 것과 같아서 평균이 실제보다 작게 나와요.
    # 그래서 그 전 기간에서 '처음 기록한 날 ~ 8일 전'까지만 세고, 1주가 안 되면 보여 주지 않아요.
    first = min((date.fromisoformat(d["date"]) for d in known(earlier)), default=None)
    span = ((today - timedelta(days=7)) - first).days + 1 if first else 0
    prev_avg = round(sum_earlier / (span / 7)) if span >= 7 else None
    thrown = [d for d in days if (d["pitches"] or 0) > 0]
    last_throw = thrown[-1]["date"] if thrown else None
    streak = 0                                          # 오늘부터 거꾸로, 연속으로 던진 날
    for d in reversed(days):
        if (d["pitches"] or 0) > 0:
            streak += 1
        else:
            break
    return {
        "sum7": sum7,
        "throw_days7": sum(1 for d in last7 if (d["pitches"] or 0) > 0),
        "known_days7": len(known(last7)),                # 7일 중 투구 수를 아는 날 (나머지는 '모름')
        "prev_week_avg": prev_avg,                       # 그 전 기간(최대 3주)의 주당 평균
        "prev_span_days": span,                          # 그 평균을 낸 날 수 (7~21)
        "sum28": sum7 + sum_earlier,
        "last_throw": last_throw,
        "days_since_last": (today - date.fromisoformat(last_throw)).days if last_throw else None,
        "streak": streak,
    }


class ShareIn(BaseModel):
    share: bool


def workload_of(db: Session, user: User) -> dict:
    """최근 28일 하루하루 투구 수와 요약 숫자 (내 화면, 그리고 허락한 팀의 코치 화면에서 같이 써요)."""
    today = today_kst()
    start = today - timedelta(days=WINDOW - 1)
    found = daily_pitches(db, user, start, today)
    days = []
    for i in range(WINDOW):                              # 오래된 날 → 오늘
        d = start + timedelta(days=i)
        info = found.get(d)
        days.append({"date": d.isoformat(), "pitches": info["pitches"] if info else None,
                     "source": info["source"] if info else None, "note": info["note"] if info else "",
                     "video_count": info["video_count"] if info else 0})
    return {"today": today.isoformat(), "days": days, **summarize(days, today)}


@router.get("")
def my_workload(user: User = Depends(current_user), db: Session = Depends(get_session)):
    rows = db.exec(select(Membership, Group).join(Group, Group.id == Membership.group_id)
                   .where(Membership.user_id == user.id).order_by(Group.name)).all()
    shares = [{"group_id": g.id, "name": g.name, "share": m.share_workload} for m, g in rows]
    return {**workload_of(db, user), "shares": shares}


@router.put("/share/{group_id}")
def set_share(group_id: int, body: ShareIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    """이 팀의 팀장·코치에게 내 투구 수 요약을 보여 줄지 (내가 직접 켜고 꺼요)."""
    _, m = require_member(db, group_id, user)
    m.share_workload = body.share
    db.add(m)
    db.commit()
    return {"group_id": group_id, "share": m.share_workload}


def _check_day(day: date) -> None:
    today = today_kst()
    if day > today:
        raise HTTPException(400, "앞으로의 날짜는 적을 수 없어요.")
    if day < today - timedelta(days=365):
        raise HTTPException(400, "1년 안의 날짜만 적을 수 있어요.")


@router.put("/{day}")
def set_day(day: date, body: PitchDayIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    """그날 던진 공 수 적기 (이미 적었으면 고쳐요). 0 = 쉰 날."""
    _check_day(day)
    if not 0 <= body.pitches <= 500:
        raise HTTPException(400, "투구 수는 0~500 사이로 적어 주세요. (0 = 쉰 날)")
    note = body.note.strip()
    if len(note) > 100:
        raise HTTPException(400, "메모는 100자 이내로 써 주세요.")
    row = db.exec(select(PitchDay).where(PitchDay.user_id == user.id, PitchDay.day == day)).first()
    if row is None:
        row = PitchDay(user_id=user.id, day=day, pitches=body.pitches, note=note)
    else:
        row.pitches, row.note, row.updated_at = body.pitches, note, now_utc()
    db.add(row)
    db.commit()
    return {"date": day.isoformat(), "pitches": row.pitches, "note": row.note}


@router.delete("/{day}", status_code=204)
def clear_day(day: date, user: User = Depends(current_user), db: Session = Depends(get_session)):
    """직접 적은 기록 지우기 (그날 영상이 있으면 다시 영상으로 짐작해요)."""
    row = db.exec(select(PitchDay).where(PitchDay.user_id == user.id, PitchDay.day == day)).first()
    if row:
        db.delete(row)
        db.commit()
