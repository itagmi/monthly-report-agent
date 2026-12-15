"""월간평가 텔레그램 봇 (파이썬 표준 라이브러리만, Bot API long polling).

    TELEGRAM_BOT_TOKEN=... python bot.py      # 또는 .env에 넣고 python bot.py

선생님이 봇에게 보내는 말
- 수업 메모: "12/1 박지후 문법 현재완료 경험. 단어 20개 중 14개" → 학생별 기록에 저장
  (여러 줄을 한 번에 보내도 줄마다 따로 저장합니다)
- 평가서: "박지후 평가서" 또는 "박지후 11월 평가서" → 그 달 평가서 초안 텍스트
- "/start"(텔레그램 "시작" 버튼), "/help", "도움말", "안녕" → 한글 도움말 + 학생 명단
- "명단" → 학생 명단

웹 화면(server.py)과 같은 data/students/ 저장소를 씁니다.
토큰은 환경변수 TELEGRAM_BOT_TOKEN으로만 받습니다. 저장소에 넣지 마세요.
TELEGRAM_ALLOWED_CHAT_IDS(쉼표 구분)를 넣으면 그 대화에서 온 메시지만 받습니다.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from agent import help as help_text, memo_parser, report, store  # noqa: E402

MAX_LEN = 4000  # 텔레그램 메시지 한 개 한도 4096자보다 조금 작게
ADD_RE = re.compile(r"^\s*(?:학생\s*)?(?:등록|추가)\s+([가-힣A-Za-z]+)(?:\s+(\S+))?\s*$")
REMOVE_RE = re.compile(r"^\s*(?:학생\s*)?(?:삭제|빼기)\s+([가-힣A-Za-z]+)\s*$")
REPORT_RE = re.compile(r"^\s*(\S+)\s*(?:(\d{4})\s*[-./년]\s*)?(?:(\d{1,2})\s*월?)?\s*평가서\s*$")



def load_env() -> None:
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


# ---------- 메시지 처리 (네트워크 없이 테스트 가능) ----------

def _month(year: str | None, mon: str | None, today: date) -> str:
    if not mon:
        return f"{today.year}-{today.month:02d}"
    m = int(mon)
    y = int(year) if year else (today.year if m <= today.month else today.year - 1)
    return f"{y}-{m:02d}"


def report_reply(name: str, month: str) -> str:
    doc = store.load(name)
    memos = store.memos_for(name, month)
    if not memos:
        y, m = month.split("-")
        return f"{name} 학생의 {int(y)}년 {int(m)}월 메모가 아직 없어요. 메모를 먼저 보내 주세요."
    r = report.make_report(doc, month, memos, store.prev_report(name, month))
    out = [report.parent_text(r)]
    rv = r["review"]
    notes = [*rv.get("warnings", []),
             *[f"확인 필요 ({c['date']}): {c['text']}" for c in rv.get("check", [])],
             *[f"제외함 ({e['date']}): {e['text']}" for e in rv.get("excluded", [])]]
    if notes:
        out += ["", "— 선생님만 보는 검토 메모 (학부모 전달 X) —", *[f"· {n}" for n in notes]]
    out += ["", f"메모 {len(memos)}개로 만든 초안이에요. 문장 고치기·확정은 웹 화면에서 해 주세요."]
    return "\n".join(out)


def handle_text(text: str, today: date | None = None) -> str:
    """선생님이 보낸 글 하나에 대한 봇의 답장."""
    today = today or date.today()
    text = (text or "").strip()
    if not text or text.split()[0].split("@")[0] in ("/start", "/help") \
            or text.strip(" ?!.~") in ("도움말", "도움", "사용법", "명령어", "help", "시작", "안녕", "안녕하세요", "처음"):
        return help_text.text(bot=True)
    if text.strip(" ?!.") in ("명단", "학생 명단", "학생명단", "/list"):
        return "\n".join(["지금 학생 명단", *help_text.roster_lines()])

    m = ADD_RE.match(text)
    if m:
        r = store.add_student(m.group(1), m.group(2) or "")
        return r["reply"] + (f"\n{r['warning']}" if r.get("warning") else "")
    m = REMOVE_RE.match(text)
    if m:
        return store.remove_student(m.group(1))["reply"]

    m = REPORT_RE.match(text)
    if m:
        name = m.group(1)
        if name not in store.roster_names():
            return f"'{name}' 학생은 명단에 없어요. 명단: {', '.join(store.roster_names())}"
        return report_reply(name, _month(m.group(2), m.group(3), today))

    results = memo_parser.parse_text(text, store.roster_names(), today)
    if all(r["status"] in ("need_name", "empty") for r in results) and not help_text.looks_like_memo(text):
        return help_text.UNKNOWN + "\n\n" + help_text.text(bot=True)

    replies = []
    for r in results:
        if r["status"] == "saved_ready":
            memo = r["memo"]
            d = date.fromisoformat(memo["date"])
            if store.add_memo(memo):
                replies.append(f"{memo['student']} · {d.month}/{d.day} 저장했어요.")
            else:
                replies.append(f"{memo['student']} · {d.month}/{d.day} 이미 저장된 메모예요.")
        else:
            replies.append(r["reply"])
    return "\n".join(replies) or help_text.text(bot=True)


def allowed_chats() -> set[int]:
    raw = os.environ.get("TELEGRAM_ALLOWED_CHAT_IDS", "")
    return {int(x) for x in re.split(r"[,\s]+", raw) if x.strip().lstrip("-").isdigit()}


def handle_update(update: dict, today: date | None = None) -> tuple[int, str] | None:
    """텔레그램 업데이트 하나 → (chat_id, 답장) 또는 무시할 때 None."""
    msg = update.get("message") or update.get("edited_message")
    if not msg or "chat" not in msg:
        return None
    chat_id = msg["chat"]["id"]
    allow = allowed_chats()
    if allow and chat_id not in allow:
        return None
    if "text" not in msg:
        return chat_id, "글자로 된 메모만 받을 수 있어요."
    try:
        reply = handle_text(msg["text"], today)
        if store.first_visit(chat_id) and "월간평가 도움말" not in reply:
            # 처음 온 사람은 무엇을 보내든 안내를 먼저 받습니다.
            reply = help_text.WELCOME + "\n\n" + help_text.text(bot=True) + "\n\n――――――\n" + reply
        return chat_id, reply
    except Exception as e:  # 한 메시지 오류로 봇이 멈추지 않게
        print(f"[봇] 처리 오류: {e!r}", file=sys.stderr)
        return chat_id, "처리 중 오류가 났어요. 잠시 뒤 다시 보내 주세요."


def split_message(text: str, limit: int = MAX_LEN) -> list[str]:
    parts, cur = [], ""
    for line in text.split("\n"):
        while len(line) > limit:
            if cur:
                parts.append(cur)
                cur = ""
            parts.append(line[:limit])
            line = line[limit:]
        if cur and len(cur) + 1 + len(line) > limit:
            parts.append(cur)
            cur = line
        else:
            cur = f"{cur}\n{line}" if cur else line
    if cur:
        parts.append(cur)
    return parts or [""]


# ---------- Bot API ----------

class TelegramAPI:
    def __init__(self, token: str):
        self.base = f"https://api.telegram.org/bot{token}/"

    def call(self, method: str, params: dict, timeout: float = 40) -> dict:
        req = urllib.request.Request(self.base + method, data=json.dumps(params).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if not data.get("ok"):
            raise RuntimeError(data.get("description", "Telegram API 오류"))
        return data["result"]


def poll_once(api, offset: int | None, today: date | None = None, wait: int = 30) -> int | None:
    """getUpdates 한 번 → 답장 보내기. 다음 offset을 돌려줍니다."""
    params = {"timeout": wait, "allowed_updates": ["message", "edited_message"]}
    if offset is not None:
        params["offset"] = offset
    for upd in api.call("getUpdates", params, timeout=wait + 10):
        offset = upd["update_id"] + 1
        chat = (upd.get("message") or upd.get("edited_message") or {}).get("chat", {})
        if chat:
            print(f"[봇] 메시지 받음 · chat id {chat.get('id')}", file=sys.stderr)
        res = handle_update(upd, today)
        if res:
            chat_id, reply = res
            for part in split_message(reply):
                api.call("sendMessage", {"chat_id": chat_id, "text": part})
    return offset


def main() -> None:
    load_env()
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        sys.exit("TELEGRAM_BOT_TOKEN이 없어요. .env에 넣거나 환경변수로 주세요 (.env.example 참고).")
    api = TelegramAPI(token)
    me = api.call("getMe", {})
    mode = "Claude" if report.llm_available() else "규칙 기반"
    print(f"월간평가 봇 실행 중: @{me.get('username')} · 평가서 모드: {mode}")
    if not allowed_chats():
        print("주의: TELEGRAM_ALLOWED_CHAT_IDS가 비어 있어 누구의 메시지든 받습니다. "
              "선생님 chat id를 넣어 두세요 (봇 로그의 chat id 참고).")
    offset, backoff = None, 1
    while True:
        try:
            offset = poll_once(api, offset)
            backoff = 1
        except KeyboardInterrupt:
            break
        except (urllib.error.URLError, TimeoutError, RuntimeError, OSError) as e:
            print(f"[봇] 연결 오류, {backoff}초 뒤 다시 시도: {e}", file=sys.stderr)
            time.sleep(backoff)
            backoff = min(backoff * 2, 60)


if __name__ == "__main__":
    main()
