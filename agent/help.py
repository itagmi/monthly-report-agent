"""한글 도움말: 할 수 있는 일, 보내는 말 예시, 지금 학생 명단.

Hermes(`report_tool.py help`)와 직접 만든 봇(`bot.py`의 "도움말")이 같이 씁니다.
"""
from __future__ import annotations

from . import store

# (할 일, Hermes에게 보내는 말, bot.py에 보내는 말 — None이면 bot.py는 못 함)
COMMANDS = [
    ("수업 메모 저장", "12/1 박지후 문법 현재완료 경험. 단어 20개 중 14개",
     "12/1 박지후 문법 현재완료 경험. 단어 20개 중 14개"),
    ("학생 등록 (학년은 빼도 됨)", "김민수 중1 학생 등록해줘", "등록 김민수 중1"),
    ("학생 명단 보기", "학생 명단 보여줘", "명단"),
    ("명단에서 빼기 (메모 기록은 남음)", "김민수 명단에서 빼줘", "삭제 김민수"),
    ("이번 달 평가서 초안 + 검토 메모", "박지후 평가서", "박지후 평가서"),
    ("지난달 평가서", "박지후 11월 평가서", "박지후 11월 평가서"),
    ("학부모용 리포트 파일 (진도표·점수 그래프)", "박지후 리포트 파일", None),
    ("선생님용 리포트 파일 (메모 원문 포함)", "박지후 선생님용 리포트 파일", None),
    ("이 도움말", "도움말", "도움말"),
]

TIPS = [
    "메모 여러 줄을 한 번에 보내도 돼요. 날짜가 없으면 오늘 날짜로 저장해요.",
    "이름이 없거나 명단에 없는 학생의 메모는 저장하지 않고 되물어요. 새 학생은 먼저 등록해 주세요.",
    "평가서는 학부모에게 자동으로 보내지 않아요. 고친 뒤 카카오톡으로 직접 보내 주세요.",
]


def roster_lines() -> list[str]:
    st = store.roster()["students"]
    if not st:
        return ["(아직 없음. \"김민수 중1 학생 등록해줘\"처럼 등록해 주세요)"]
    return [f"{i}. {s['name']}" + (f" ({s['grade']})" if s.get("grade") else "") for i, s in enumerate(st, 1)]


def as_dict() -> dict:
    return {"commands": [{"what": w, "say": h} for w, h, _ in COMMANDS], "tips": TIPS,
            "students": store.roster()["students"]}


def text(bot: bool = False) -> str:
    out = ["📘 월간평가 도움말", "", "■ 이렇게 보내 주세요"]
    for what, hermes_say, bot_say in COMMANDS:
        say = bot_say if bot else hermes_say
        if say:
            out.append(f"• {what}\n  예) {say}")
    out += ["", "■ 알아 두기", *[f"• {t}" for t in TIPS]]
    if bot:
        out.append("• 문장 고치기·확정, 리포트 파일은 웹 화면(또는 Hermes)에서 해 주세요.")
    st = roster_lines()
    out += ["", f"■ 지금 학생 명단 ({len(store.roster()['students'])}명)", *st]
    return "\n".join(out)


UNKNOWN = "무슨 말인지 잘 모르겠어요. 아래 예시처럼 보내 주세요."
WELCOME = "처음 오셨네요! 이렇게 쓰시면 돼요. (다시 보려면 언제든 \"도움말\")"


def looks_like_memo(text: str) -> bool:
    """숫자(날짜·점수)나 수업 낱말이 있으면 메모로 봅니다. 아니면 모르는 말."""
    return any(c.isdigit() for c in text) or any(w in text for w in ("문법", "단어", "독해", "숙제", "상담", "수업", "시험"))
