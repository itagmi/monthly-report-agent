"""Hermes Agent가 터미널 도구로 부르는 작은 명령줄 도구.

Hermes(LLM)가 학생 JSON을 직접 고치지 않고, 이 스크립트를 거쳐서만 저장·조회합니다.
그래서 이름 인식, 중복 방지, 점수 추출 규칙은 웹 화면·bot.py와 똑같습니다.

    python hermes/report_tool.py help        # 한글 도움말 + 지금 학생 명단
    python hermes/report_tool.py roster
    python hermes/report_tool.py register 김민수 [중1]
    python hermes/report_tool.py remove 김민수
    python hermes/report_tool.py save "12/1 박지후 문법 현재완료 경험. 단어 20개 중 14개"
    python hermes/report_tool.py month 박지후 [2026-12]
    python hermes/report_tool.py html 박지후 [2026-12] [--with-memos]

출력은 모두 JSON 한 개입니다 (Hermes가 읽기 쉽게).
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agent import help as help_text, html_report, memo_parser, report, store  # noqa: E402


def cmd_roster() -> dict:
    return {"students": store.roster()["students"]}


def cmd_help() -> dict:
    """도움말. `text`는 텔레그램에 그대로 보낼 수 있는 한글 문장입니다."""
    return {**help_text.as_dict(), "text": help_text.text()}


def cmd_register(name: str, grade: str = "") -> dict:
    return store.add_student(name, grade)


def cmd_remove(name: str) -> dict:
    return store.remove_student(name)


def cmd_save(text: str, today: date | None = None) -> dict:
    today = today or date.today()
    results = []
    for r in memo_parser.parse_text(text, store.roster_names(), today):
        if r["status"] == "saved_ready":
            m = r["memo"]
            added = store.add_memo(m)
            results.append({"status": "saved" if added else "duplicate",
                            "student": m["student"], "date": m["date"]})
        else:
            results.append({"status": "ask_teacher", "reply": r["reply"]})
    return {"results": results}


def cmd_month(name: str, month: str | None = None) -> dict:
    if name not in store.roster_names():
        return {"error": f"'{name}' 학생은 명단에 없습니다.", "roster": store.roster_names()}
    month = month or date.today().strftime("%Y-%m")
    memos = sorted(store.memos_for(name, month), key=lambda m: m["date"])
    doc = store.load(name)
    prev = store.prev_report(name, month)
    out = {"student": name, "grade": doc["grade"], "month": month, "memo_count": len(memos),
           "memos": [{"date": report.md(m["date"]), "body": m["body"]} for m in memos]}
    if not memos:
        out["note"] = "이 달 메모가 없습니다. 평가서를 만들지 말고 선생님께 메모를 먼저 요청하세요."
        return out
    # API 키와 상관없이 규칙 기반 초안만 씁니다. 문장 다듬기는 Hermes가 SKILL.md 규칙으로 합니다.
    draft = report.rule_report(doc, month, memos, prev)
    out["facts"] = draft["facts"]
    out["review"] = draft["review"]
    out["rule_draft"] = report.parent_text(draft)
    out["prev_report_month"] = prev["month"] if prev else None
    return out


def cmd_html(name: str, month: str | None = None, with_memos: bool = False) -> dict:
    """학생 리포트 HTML 파일을 만들고 절대경로를 돌려줍니다. 검토 메모는 넣지 않습니다."""
    if name not in store.roster_names():
        return {"error": f"'{name}' 학생은 명단에 없습니다.", "roster": store.roster_names()}
    month = month or date.today().strftime("%Y-%m")
    memos = sorted(store.memos_for(name, month), key=lambda m: m["date"])
    if not memos:
        return {"student": name, "month": month,
                "note": "이 달 메모가 없습니다. 파일을 만들지 말고 선생님께 메모를 먼저 요청하세요."}
    doc = store.load(name)
    confirmed = next((r for r in doc["reports"] if r["month"] == month), None)
    r = confirmed or report.rule_report(doc, month, memos, store.prev_report(name, month))
    html = html_report.render(r, memos, store.roster().get("academy", ""), with_memos)
    out_dir = store.DATA / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = (out_dir / f"{name}-{month}{'-teacher' if with_memos else ''}.html").resolve()
    path.write_text(html, encoding="utf-8")
    return {"student": name, "month": month, "path": str(path),
            "for": "teacher" if with_memos else "parent",
            "card": "confirmed" if confirmed else "draft"}


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("help", "roster", "register", "remove", "save", "month", "html"):
        print(__doc__)
        return 2
    cmd, rest = argv[0], argv[1:]
    if cmd == "help":
        out = cmd_help()
    elif cmd == "roster":
        out = cmd_roster()
    elif cmd in ("register", "remove"):
        if not rest:
            print(f"사용법: {cmd} <학생 이름>" + (" [학년]" if cmd == "register" else ""))
            return 2
        out = cmd_register(rest[0], rest[1] if len(rest) > 1 else "") if cmd == "register" \
            else cmd_remove(rest[0])
    elif cmd == "save":
        out = cmd_save(" ".join(rest) if len(rest) != 1 else rest[0])
    elif cmd == "html":
        flags = [a for a in rest if a.startswith("--")]
        args = [a for a in rest if not a.startswith("--")]
        if not args:
            print("사용법: html <학생 이름> [YYYY-MM] [--with-memos]")
            return 2
        out = cmd_html(args[0], args[1] if len(args) > 1 else None, "--with-memos" in flags)
    else:
        if not rest:
            print("사용법: month <학생 이름> [YYYY-MM]")
            return 2
        out = cmd_month(rest[0], rest[1] if len(rest) > 1 else None)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
