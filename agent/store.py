"""학생별 JSON 저장소: data/students/<이름>.json

{ "name", "grade", "memos": [ {date, raw, body, kind, grammar_unit, vocab, sentence_score} ],
  "reports": [ {month, ..., confirmed_at} ] }
실제 학생 데이터는 .gitignore로 저장소에 올라가지 않습니다.
"""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("DATA_DIR", ROOT / "data"))
STUDENTS = DATA / "students"


def roster() -> dict:
    return json.loads((ROOT / "data" / "roster.json").read_text(encoding="utf-8"))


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
    grade = next(s["grade"] for s in roster()["students"] if s["name"] == name)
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


def summary() -> list[dict]:
    out = []
    for s in roster()["students"]:
        doc = load(s["name"])
        out.append({**s, "memo_count": len(doc["memos"]),
                    "last_memo": doc["memos"][-1]["date"] if doc["memos"] else None,
                    "report_months": [r["month"] for r in doc["reports"]]})
    return out
