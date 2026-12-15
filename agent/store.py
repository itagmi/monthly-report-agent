"""학생별 JSON 저장소: data/students/<이름>.json

{ "name", "grade", "memos": [ {date, raw, body, kind, grammar_unit, vocab, sentence_score} ],
  "reports": [ {month, ..., confirmed_at} ] }
실제 학생 데이터는 .gitignore로 저장소에 올라가지 않습니다.
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("DATA_DIR", ROOT / "data"))
STUDENTS = DATA / "students"


def _local_roster() -> Path:
    # 선생님이 등록·삭제한 명단. git에 올라가지 않아서 `git pull`과 부딪히지 않습니다.
    return DATA / "roster.local.json"


def roster() -> dict:
    """명단. 등록·삭제를 한 번이라도 했으면 data/roster.local.json, 아니면 예시 명단 data/roster.json."""
    local = _local_roster()
    src = local if local.exists() else ROOT / "data" / "roster.json"
    return json.loads(src.read_text(encoding="utf-8"))


def _save_roster(r: dict) -> None:
    local = _local_roster()
    local.parent.mkdir(parents=True, exist_ok=True)
    local.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")


NAME_RE = re.compile(r"^[가-힣A-Za-z][가-힣A-Za-z ]{0,18}[가-힣A-Za-z]$")


def add_student(name: str, grade: str = "") -> dict:
    """학생 등록. status: added | exists | invalid. 이름이 다른 학생 이름에 포함되면 warning을 붙입니다."""
    name = re.sub(r"\s+", " ", (name or "").strip())
    grade = (grade or "").strip()[:10]
    if not NAME_RE.match(name):
        return {"status": "invalid", "name": name,
                "reply": "이름은 한글이나 영문 2~20자로 적어 주세요. (숫자·기호 X)"}
    r = roster()
    for s in r["students"]:
        if s["name"] == name:
            return {"status": "exists", "student": s, "reply": f"{name} 학생은 이미 명단에 있어요."}
    r = {**r, "students": r["students"] + [{"name": name, "grade": grade}]}
    _save_roster(r)
    out = {"status": "added", "student": {"name": name, "grade": grade},
           "reply": f"{name}{f' ({grade})' if grade else ''} 학생을 등록했어요."}
    clash = [s["name"] for s in r["students"] if s["name"] != name and (s["name"] in name or name in s["name"])]
    if clash:
        out["warning"] = (f"'{name}'와 '{clash[0]}'처럼 한 이름이 다른 이름 안에 들어 있으면 "
                          "메모에서 학생을 헷갈릴 수 있어요. 성까지 붙인 이름을 쓰세요.")
    return out


def remove_student(name: str) -> dict:
    """명단에서만 뺍니다. 메모 파일(data/students/<이름>.json)은 지우지 않아서 다시 등록하면 돌아옵니다."""
    name = (name or "").strip()
    r = roster()
    if name not in [s["name"] for s in r["students"]]:
        return {"status": "not_found", "reply": f"'{name}' 학생은 명단에 없어요."}
    _save_roster({**r, "students": [s for s in r["students"] if s["name"] != name]})
    return {"status": "removed", "name": name,
            "reply": f"{name} 학생을 명단에서 뺐어요. 메모 기록은 남겨 두었고, 다시 등록하면 돌아옵니다."}


def roster_names() -> list[str]:
    return [s["name"] for s in roster()["students"]]


def _path(name: str) -> Path:
    if name not in roster_names():
        raise KeyError(name)
    return STUDENTS / f"{name}.json"


def load(name: str) -> dict:
    p = _path(name)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    grade = next(s.get("grade", "") for s in roster()["students"] if s["name"] == name)
    return {"name": name, "grade": grade, "memos": [], "reports": []}


def save(doc: dict) -> None:
    STUDENTS.mkdir(parents=True, exist_ok=True)
    _path(doc["name"]).write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")


def add_memo(memo: dict) -> bool:
    """같은 원문이 이미 있으면 다시 넣지 않습니다. 새로 넣었으면 True."""
    doc = load(memo["student"])
    if any(m["raw"] == memo["raw"] for m in doc["memos"]):
        return False
    doc["memos"].append({k: v for k, v in memo.items() if k != "student"})
    doc["memos"].sort(key=lambda m: m["date"])
    save(doc)
    return True


def memos_for(name: str, month: str) -> list[dict]:
    return [m for m in load(name)["memos"] if m["date"].startswith(month)]


def prev_report(name: str, month: str) -> dict | None:
    earlier = [r for r in load(name)["reports"] if r["month"] < month]
    return max(earlier, key=lambda r: r["month"]) if earlier else None


def confirm_report(name: str, report: dict) -> None:
    doc = load(name)
    report = {**report, "confirmed_at": datetime.now().isoformat(timespec="seconds")}
    doc["reports"] = [r for r in doc["reports"] if r["month"] != report["month"]] + [report]
    doc["reports"].sort(key=lambda r: r["month"])
    save(doc)


def first_visit(key) -> bool:
    """이 사람(텔레그램 chat id 등)이 처음 왔으면 기록하고 True. data/welcomed.json (커밋 안 됨)."""
    path = DATA / "welcomed.json"
    seen = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    key = str(key)
    if key in seen:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(seen + [key], ensure_ascii=False), encoding="utf-8")
    return True


def summary() -> list[dict]:
    out = []
    for s in roster()["students"]:
        doc = load(s["name"])
        out.append({**s, "memo_count": len(doc["memos"]),
                    "last_memo": doc["memos"][-1]["date"] if doc["memos"] else None,
                    "report_months": [r["month"] for r in doc["reports"]]})
    return out
