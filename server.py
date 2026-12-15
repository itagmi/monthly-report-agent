"""월간평가 웹 서버 (파이썬 표준 라이브러리만으로 실행됩니다).

    python server.py          # http://localhost:8000

Claude로 문장을 다듬으려면 .env에 ANTHROPIC_API_KEY를 넣고 `pip install -r requirements.txt`.
키가 없으면 규칙 기반으로 평가서 초안을 만듭니다.
"""
from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent


def load_env() -> None:
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


load_env()
sys.path.insert(0, str(ROOT))
from agent import memo_parser, report, store  # noqa: E402


class Handler(BaseHTTPRequestHandler):
    def _json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def log_message(self, fmt, *args):
        sys.stderr.write("[월간평가] " + fmt % args + "\n")

    def do_GET(self):
        path = unquote(urlparse(self.path).path)
        if path in ("/", "/index.html"):
            body = (ROOT / "static" / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path == "/api/students":
            r = store.roster()
            self._json({"academy": r["academy"], "students": store.summary(),
                        "mode": "claude" if report.llm_available() else "rules"})
        elif path.startswith("/api/students/"):
            name = path.split("/")[3]
            try:
                self._json(store.load(name))
            except KeyError:
                self._json({"error": "등록되지 않은 학생입니다."}, 404)
        elif path == "/api/sample":
            self._json({"text": (ROOT / "samples" / "memos-2026-12.txt").read_text(encoding="utf-8")})
        else:
            self._json({"error": "없는 주소입니다."}, 404)

    def do_POST(self):
        path = unquote(urlparse(self.path).path)
        data = self._body()
        if path == "/api/students":
            r = store.add_student(data.get("name", ""), data.get("grade", ""))
            if r["status"] == "invalid":
                return self._json({**r, "error": r["reply"]}, 400)
            self._json(r)
        elif path.startswith("/api/students/") and path.endswith("/remove"):
            r = store.remove_student(path.split("/")[3])
            self._json(r if r["status"] == "removed" else {**r, "error": r["reply"]},
                       200 if r["status"] == "removed" else 404)
        elif path == "/api/memos":
            results = memo_parser.parse_text(data.get("text", ""), store.roster_names())
            for r in results:
                if r["status"] == "saved_ready":
                    added = store.add_memo(r["memo"])
                    r["status"] = "saved" if added else "duplicate"
                    if not added:
                        r["reply"] = "이미 저장된 메모예요."
            self._json({"results": results})
        elif path.startswith("/api/students/") and path.endswith("/report"):
            name = path.split("/")[3]
            month = data.get("month")
            try:
                doc = store.load(name)
            except KeyError:
                return self._json({"error": "등록되지 않은 학생입니다."}, 404)
            memos = store.memos_for(name, month)
            if not memos:
                return self._json({"error": f"{month} 메모가 없어요. 메모를 먼저 저장해 주세요."}, 400)
            r = report.make_report(doc, month, memos, store.prev_report(name, month))
            r["parent_text"] = report.parent_text(r)
            r["memos"] = memos
            self._json(r)
        elif path.startswith("/api/students/") and path.endswith("/confirm"):
            name = path.split("/")[3]
            rep = data["report"]
            rep.pop("memos", None)
            rep["parent_text"] = report.parent_text(rep)
            store.confirm_report(name, rep)
            self._json({"ok": True, "parent_text": rep["parent_text"]})
        elif path == "/api/parent-text":
            self._json({"parent_text": report.parent_text(data["report"])})
        else:
            self._json({"error": "없는 주소입니다."}, 404)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    mode = "Claude" if report.llm_available() else "규칙 기반(API 키 없음)"
    print(f"월간평가 실행 중: http://localhost:{port}  · 평가서 모드: {mode}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
