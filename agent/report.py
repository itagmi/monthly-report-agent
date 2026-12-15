"""워크플로 B: 한 달치 메모로 월간 평가서 초안과 검토 메모를 만듭니다.

두 가지 방법이 있습니다.
- 규칙 기반(기본): API 키 없이 돌아갑니다. 문장을 고정 규칙으로 나눠 담고 말투만 바꿉니다.
- Claude(선택): .env에 ANTHROPIC_API_KEY가 있으면 skill.md 규칙으로 문장을 다듬습니다.
어느 쪽이든 점수 숫자는 메모에서 뽑은 값으로 덮어써서, 그래프에 메모에 없는 숫자가 들어가지 않게 합니다.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = (Path(__file__).parent / "skill.md").read_text(encoding="utf-8")
CURRICULUM = json.loads((ROOT / "data" / "curriculum.json").read_text(encoding="utf-8"))["units"]

EMPTY = "이번 달 기록 없음."
EMPTY_PLAN = "이번 달 기록 없음. 선생님이 적어 주세요."

PERSONAL = ["게임", "유튜브", "연애", "남친", "여친", "친구랑", "놀러", "핸드폰", "폰 ", "웹툰", "아이돌"]
CONDITION = ["피곤", "졸려", "졸음", "아파", "아픔", "지쳐", "기운 없"]
WEAK = ["못함", "못 함", "실수", "헷갈", "어려워", "틀림", "부족", "안 됨", "안됨", "모름"]
PLAN = ["다음달", "다음 달", "예정", "1월은", "다음 주부터"]

# 메모체 → 보호자용 존댓말. 뜻은 바꾸지 않고 끝맺음만 바꿉니다.
ENDINGS = [
    ("구분 못함", "구분을 어려워했습니다"),
    ("못함", "하지 못했습니다"),
    ("헷갈림", "헷갈려 했습니다"),
    ("헷갈려함", "헷갈려 했습니다"),
    ("실수 많음", "실수가 많았습니다"),
    ("실수", "실수가 있었습니다"),
    ("잘 읽음", "잘 읽었습니다"),
    ("맞음", "맞혔습니다"),
    ("틀림", "틀렸습니다"),
    ("좋아짐", "좋아졌습니다"),
    ("됨", "됩니다"),
    ("시작함", "시작했습니다"),
    ("시작", "시작했습니다"),
    ("마무리", "마무리했습니다"),
    ("복습", "복습했습니다"),
    ("들어감", "들어갔습니다"),
    ("하기로", "하기로 했습니다"),
    ("많다고", "많다고 말씀하셨습니다"),
]


def politely(s: str) -> str:
    s = s.strip().rstrip(".")
    if re.search(r"중\s*\d+\s*개$", s):
        return s + " 맞혔습니다."
    for old, new in ENDINGS:
        if s.endswith(old):
            return s[: -len(old)] + new + "."
    return s + "."


def unit_index(unit: str | None) -> int | None:
    if not unit:
        return None
    hits = [i for i, u in enumerate(CURRICULUM) if u in unit.replace(" ", "")]
    return min(hits) if hits else None


def md(iso: str) -> str:
    _, m, d = iso.split("-")
    return f"{int(m)}/{int(d)}"


def _fragments(body: str) -> list[str]:
    # "have p.p." 같은 약어가 쪼개지지 않도록 마침표 뒤에 공백이 있을 때만 나눕니다.
    return [f.strip().rstrip(".") for f in re.split(r"\.\s+|\.$|\n", body) if f.strip().rstrip(".")]


def facts(memos: list[dict]) -> dict:
    """메모에서 숫자와 진도만 뽑습니다. 그래프와 진도 막대는 이 값만 씁니다."""
    memos = sorted(memos, key=lambda m: m["date"])
    units = [(m["date"], m["grammar_unit"]) for m in memos if m.get("grammar_unit")]
    vocab = [{"date": md(m["date"]), **m["vocab"]} for m in memos if m.get("vocab")]
    sentences = [{"date": md(m["date"]), **m["sentence_score"]} for m in memos if m.get("sentence_score")]
    return {
        "units": [{"date": md(d), "unit": u} for d, u in units],
        "progress": {"start": units[0][1] if units else None, "end": units[-1][1] if units else None},
        "vocab_scores": vocab,
        "sentence_scores": sentences,
    }


def rule_report(student: dict, month: str, memos: list[dict], prev_report: dict | None = None) -> dict:
    memos = sorted(memos, key=lambda m: m["date"])
    f = facts(memos)
    grammar, reading, practice, counsel, plan = [], [], [], [], []
    excluded, check = [], []

    for m in memos:
        day = md(m["date"])
        if m["kind"] == "상담":
            text = m["body"].removeprefix("상담").strip()
            parts = [politely(x) for x in _fragments(text)]
            counsel.append(f"{day} 상담: " + " ".join(parts))
            continue
        for frag in _fragments(m["body"]):
            if any(k in frag for k in PERSONAL):
                excluded.append({"date": day, "text": frag, "reason": "학습 내용이 아니라 평가서에 넣지 않음"})
            elif any(k in frag for k in CONDITION):
                counsel.append(f"{day} 수업에서 평소보다 지쳐 보였습니다.")
                check.append({"date": day, "text": frag, "note": "\"지쳐 보였습니다\"로만 적음. 넣을지는 선생님이 결정"})
            elif any(k in frag for k in PLAN):
                p = re.sub(r"^(다음\s?달은?|1월은)\s*", "", frag).rstrip(".")
                plan.append(p.removesuffix("예정").rstrip() + " 예정입니다.")
            elif frag.startswith("문법"):
                unit = frag.removeprefix("문법").strip()
                if any(unit.endswith(old) for old, _ in ENDINGS):
                    grammar.append(f"{day} {politely(unit)}")
                else:
                    grammar.append(f"{day} {unit} 수업을 했습니다.")
            elif frag.startswith("단어") and re.search(r"\d+\s*개?\s*중", frag):
                continue  # 점수는 facts()에서 따로 표시
            elif "독해" in frag:
                (practice if any(k in frag for k in WEAK) else reading).append(f"{day} {politely(frag)}")
            elif any(k in frag for k in WEAK):
                practice.append(f"{day} {politely(frag)}")
            else:
                grammar.append(f"{day} {politely(frag)}")

    warnings = []
    if len(memos) < 3:
        warnings.append(f"기록이 적음: 이번 달 메모가 {len(memos)}개뿐입니다.")
    warnings += progress_warnings(f, prev_report)

    return assemble(student, month, f, {
        "grammar_notes": grammar,
        "reading_notes": reading,
        "practice": practice,
        "counsel": counsel,
        "next_plan": plan,
    }, {"excluded": excluded, "check": check, "warnings": warnings}, source="rules")


def progress_warnings(f: dict, prev_report: dict | None) -> list[str]:
    if not prev_report or not f["units"]:
        return []
    prev_end = prev_report.get("facts", {}).get("progress", {}).get("end")
    prev_i = unit_index(prev_end)
    first = f["units"][0]
    cur_i = unit_index(first["unit"])
    if prev_i is not None and cur_i is not None and cur_i < prev_i:
        return [f"지난 평가서와 다름: 지난달은 '{prev_end}'까지였는데 이번 달 {first['date']}에 앞 단원 '{first['unit']}'이 적혀 있습니다. 복습인지 확인해 주세요."]
    return []


def assemble(student: dict, month: str, f: dict, s: dict, review: dict, source: str) -> dict:
    y, mo = month.split("-")
    p = f["progress"]
    if p["start"] and p["end"] and p["start"] != p["end"]:
        progress = f"{p['start']} → {p['end']}"
    else:
        progress = p["start"] or EMPTY
    review = {**review, "evidence": f"그래프·점수 숫자 {len(f['vocab_scores']) + len(f['sentence_scores'])}개는 모두 메모 날짜에서 가져왔습니다. 메모에 없는 점수·상담·칭찬은 넣지 않았습니다."}
    return {
        "title": f"{int(mo)}월 학습 평가서",
        "student": student["name"],
        "grade": student.get("grade", ""),
        "period": f"{y}년 {int(mo)}월",
        "month": month,
        "facts": f,
        "sections": {
            "grammar": {"progress": progress, "notes": s["grammar_notes"] or [EMPTY]},
            "vocab_reading": {"notes": s["reading_notes"] or ([] if f["vocab_scores"] else [EMPTY])},
            "practice": s["practice"] or [EMPTY],
            "counsel": s["counsel"] or [EMPTY],
            "next_plan": s["next_plan"] or [EMPTY_PLAN],
        },
        "review": review,
        "source": source,
    }


# ---------- Claude로 문장 다듬기 (선택) ----------

LLM_SCHEMA = {
    "type": "object",
    "properties": {
        "grammar_notes": {"type": "array", "items": {"type": "string"}},
        "reading_notes": {"type": "array", "items": {"type": "string"}},
        "practice": {"type": "array", "items": {"type": "string"}},
        "counsel": {"type": "array", "items": {"type": "string"}},
        "next_plan": {"type": "array", "items": {"type": "string"}},
        "excluded": {"type": "array", "items": {
            "type": "object",
            "properties": {"date": {"type": "string"}, "text": {"type": "string"}, "reason": {"type": "string"}},
            "required": ["date", "text", "reason"], "additionalProperties": False}},
        "check": {"type": "array", "items": {
            "type": "object",
            "properties": {"date": {"type": "string"}, "text": {"type": "string"}, "note": {"type": "string"}},
            "required": ["date", "text", "note"], "additionalProperties": False}},
    },
    "required": ["grammar_notes", "reading_notes", "practice", "counsel", "next_plan", "excluded", "check"],
    "additionalProperties": False,
}


def llm_available() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def llm_report(student: dict, month: str, memos: list[dict], prev_report: dict | None = None) -> dict:
    import anthropic  # requirements.txt

    memos = sorted(memos, key=lambda m: m["date"])
    f = facts(memos)
    lines = "\n".join(f"{md(m['date'])} {m['body']}" for m in memos)
    prompt = (
        f"학생: {student['name']} ({student.get('grade', '')}), 기간: {month}\n"
        f"이번 달 메모 {len(memos)}개:\n{lines}\n\n"
        "빈 칸은 빈 배열로 두세요(서버가 '이번 달 기록 없음'을 넣습니다). "
        "단어 점수 숫자는 서버가 따로 표시하므로 reading_notes에 다시 쓰지 않아도 됩니다."
    )
    client = anthropic.Anthropic()
    resp = client.beta.messages.create(
        model=os.environ.get("CLAUDE_MODEL", "claude-opus-5-5"),
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=SKILL,
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": LLM_SCHEMA}},
        messages=[{"role": "user", "content": prompt}],
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError("모델이 요청을 거절했습니다")
    text = next(b.text for b in resp.content if b.type == "text")
    out = json.loads(text)

    warnings = []
    if len(memos) < 3:
        warnings.append(f"기록이 적음: 이번 달 메모가 {len(memos)}개뿐입니다.")
    warnings += progress_warnings(f, prev_report)
    return assemble(student, month, f, out,
                    {"excluded": out["excluded"], "check": out["check"], "warnings": warnings},
                    source="claude")


def make_report(student: dict, month: str, memos: list[dict], prev_report: dict | None = None) -> dict:
    if llm_available():
        try:
            return llm_report(student, month, memos, prev_report)
        except Exception as e:  # 키 오류·네트워크 오류여도 선생님 화면은 멈추지 않게
            r = rule_report(student, month, memos, prev_report)
            r["review"]["warnings"].insert(0, f"Claude 호출 실패로 규칙 기반 초안을 보여 드립니다 ({type(e).__name__}).")
            return r
    return rule_report(student, month, memos, prev_report)


def parent_text(r: dict) -> str:
    """카카오톡에 붙여 넣을 학부모용 텍스트. 검토 메모는 넣지 않습니다."""
    s, f = r["sections"], r["facts"]
    who = f"{r['student']} ({r['grade']})" if r.get("grade") else r["student"]
    out = [f"[{r['title']}]", f"{who} · {r['period']}", ""]
    out += ["■ 문법", f"진도: {s['grammar']['progress']}", *[f"- {x}" for x in s["grammar"]["notes"]], ""]
    out.append("■ 단어·독해")
    if f["vocab_scores"]:
        out.append("단어 시험: " + " → ".join(f"{v['correct']}/{v['total']}({v['date']})" for v in f["vocab_scores"]))
    out += [f"- {x}" for x in s["vocab_reading"]["notes"]]
    out += ["", "■ 더 연습할 점", *[f"- {x}" for x in s["practice"]], ""]
    out += ["■ 상담·다음 달 계획", *[f"- {x}" for x in s["counsel"]], *[f"- 다음 달: {x}" for x in s["next_plan"]]]
    return "\n".join(out)
