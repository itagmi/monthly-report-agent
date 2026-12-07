"""워크플로 A: 선생님 메모 한 줄을 읽어 학생·날짜·문법 진도·단어 점수를 뽑습니다.

규칙
- 학생 이름이 없으면 저장하지 않고 "누구 메모인가요?"라고 되묻습니다.
- 한 줄에 학생이 두 명 이상이면 저장하지 않고 나눠 달라고 합니다.
- 날짜(12/3 형식)가 없으면 보낸 날로 둡니다.
- 원문은 그대로 보관합니다. 뽑은 값은 따로 둡니다.
"""
from __future__ import annotations

import re
from datetime import date

DATE_RE = re.compile(r"^\s*(\d{1,2})\s*/\s*(\d{1,2})")
VOCAB_RE = re.compile(r"단어\s*(\d+)\s*개?\s*중\s*(\d+)\s*개?")
SENTENCE_RE = re.compile(r"(\d+)\s*문장\s*중\s*(\d+)\s*개?")
GRAMMAR_RE = re.compile(r"문법\s+([^.\n]+)")


def parse_line(line: str, roster: list[str], today: date | None = None) -> dict:
    """메모 한 줄을 해석합니다. status: saved_ready | need_name | need_split | empty"""
    today = today or date.today()
    text = line.strip()
    if not text:
        return {"status": "empty", "raw": line, "reply": "학생 이름과 수업 내용을 보내 주세요."}

    names = [n for n in roster if n in text]
    m = DATE_RE.match(text)
    if m:
        month, day = int(m.group(1)), int(m.group(2))
        year = today.year if month <= today.month + 1 else today.year - 1
        try:
            d = date(year, month, day)
        except ValueError:
            d = today
        body = text[m.end():].strip()
    else:
        d = today
        body = text

    for n in names:
        body = body.replace(n, " ")
    body = re.sub(r"\s+", " ", body).strip(" .")

    if not names:
        if not body or len(body) < 4:
            return {"status": "empty", "raw": text, "reply": "학생 이름과 수업 내용을 보내 주세요."}
        return {"status": "need_name", "raw": text, "date": d.isoformat(),
                "reply": "누구 메모인가요? 학생 이름을 넣어 다시 보내 주세요."}
    if len(names) > 1:
        return {"status": "need_split", "raw": text, "names": names,
                "reply": f"{', '.join(names)} 학생이 한 메모에 섞여 있어요. 학생별로 나눠서 보내 주세요."}
    if not body:
        return {"status": "empty", "raw": text, "reply": "학생 이름과 수업 내용을 보내 주세요."}

    memo = {
        "date": d.isoformat(),
        "student": names[0],
        "raw": text,
        "body": body,
        "kind": "상담" if body.startswith("상담") else "수업",
        "grammar_unit": None,
        "vocab": None,
        "sentence_score": None,
    }
    g = GRAMMAR_RE.search(body)
    if g:
        memo["grammar_unit"] = g.group(1).strip()
    v = VOCAB_RE.search(body)
    if v:
        memo["vocab"] = {"total": int(v.group(1)), "correct": int(v.group(2))}
    s = SENTENCE_RE.search(body)
    if s:
        memo["sentence_score"] = {"total": int(s.group(1)), "correct": int(s.group(2))}

    short = f"{d.month}/{d.day}"
    return {"status": "saved_ready", "memo": memo,
            "reply": f"{names[0]} · {short} {memo['kind']} 메모 저장했어요."}


def parse_text(text: str, roster: list[str], today: date | None = None) -> list[dict]:
    """여러 줄을 한 번에 붙여 넣어도 줄마다 따로 처리합니다."""
    return [parse_line(line, roster, today) for line in text.splitlines() if line.strip()]
