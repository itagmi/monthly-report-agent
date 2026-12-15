"""텔레그램 봇: 가짜 업데이트로 네트워크 없이 시험합니다.  실행: python -m unittest discover tests"""
import os, sys, tempfile, unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ.pop("TELEGRAM_ALLOWED_CHAT_IDS", None)

import bot  # noqa: E402
from agent import store  # noqa: E402

TODAY = date(2026, 12, 31)
SAMPLE = (ROOT / "samples" / "memos-2026-12.txt").read_text(encoding="utf-8")


def upd(uid, text, chat_id=111):
    return {"update_id": uid, "message": {"message_id": uid, "chat": {"id": chat_id, "type": "private"},
                                         "date": 0, "text": text}}


class FakeAPI:
    """getUpdates는 미리 넣어 둔 업데이트를 돌려주고, sendMessage는 기록만 합니다."""
    def __init__(self, updates):
        self.updates, self.sent, self.params = updates, [], []

    def call(self, method, params, timeout=40):
        if method == "getUpdates":
            self.params.append(params)
            off = params.get("offset", 0)
            return [u for u in self.updates if u["update_id"] >= off]
        if method == "sendMessage":
            self.sent.append((params["chat_id"], params["text"]))
            return {}
        raise AssertionError(method)


class BotTests(unittest.TestCase):
    def setUp(self):
        # 테스트마다 빈 저장소
        store.STUDENTS = Path(tempfile.mkdtemp()) / "students"
        self._data = store.DATA
        store.DATA = Path(tempfile.mkdtemp())      # 명단·처음 온 사람 기록도 임시 폴더에
        store.first_visit(111)                     # 기존 테스트의 chat 111은 이미 안내받은 사람

    def tearDown(self):
        store.DATA = self._data

    def test_first_message_gets_guide_then_result(self):
        _, reply = bot.handle_update(upd(1, "12/1 박지후 단어 20개 중 14개", chat_id=222), TODAY)
        self.assertTrue(reply.startswith("처음 오셨네요"))
        self.assertIn("월간평가 도움말", reply)
        self.assertTrue(reply.endswith("박지후 · 12/1 저장했어요."))
        _, again = bot.handle_update(upd(2, "12/2 박지후 단어 20개 중 15개", chat_id=222), TODAY)
        self.assertEqual(again, "박지후 · 12/2 저장했어요.")      # 두 번째부터는 안내 없음
        _, hi = bot.handle_update(upd(3, "안녕", chat_id=333), TODAY)
        self.assertEqual(hi.count("월간평가 도움말"), 1)          # 인사는 안내 한 번만

    def test_unknown_message_gets_guide(self):
        r = bot.handle_text("오늘 날씨 어때", TODAY)
        self.assertTrue(r.startswith("무슨 말인지 잘 모르겠어요"))
        self.assertIn("월간평가 도움말", r)
        self.assertIn("누구 메모", bot.handle_text("12/11 단어 20개 중 18개", TODAY))   # 메모 같은 말은 여전히 되묻기

    def test_save_memo_reply(self):
        self.assertEqual(bot.handle_text("12/1 박지후 문법 현재완료 경험. 단어 20개 중 14개", TODAY),
                         "박지후 · 12/1 저장했어요.")
        self.assertEqual(len(store.load("박지후")["memos"]), 1)

    def test_duplicate(self):
        bot.handle_text("12/1 박지후 문법 현재완료 경험", TODAY)
        self.assertIn("이미 저장된", bot.handle_text("12/1 박지후 문법 현재완료 경험", TODAY))
        self.assertEqual(len(store.load("박지후")["memos"]), 1)

    def test_multi_line_and_ask_name(self):
        reply = bot.handle_text("12/2 이서연 문법 비교급\n12/11 단어 20개 중 18개", TODAY)
        lines = reply.split("\n")
        self.assertEqual(lines[0], "이서연 · 12/2 저장했어요.")
        self.assertIn("누구 메모", lines[1])

    def test_report_this_month(self):
        bot.handle_text(SAMPLE, TODAY)
        reply = bot.handle_text("박지후 평가서", TODAY)
        self.assertIn("[12월 학습 평가서]", reply)
        self.assertIn("14/20(12/1)", reply)
        self.assertIn("검토 메모", reply)
        # 게임 이야기는 학부모용 본문에 없어야 함
        body = reply.split("— 선생님만 보는")[0]
        self.assertNotIn("게임", body)

    def test_report_no_memos_and_unknown_name(self):
        self.assertIn("11월 메모가 아직 없어요", bot.handle_text("박지후 11월 평가서", TODAY))
        self.assertIn("명단에 없어요", bot.handle_text("홍길동 평가서", TODAY))

    def test_month_parsing(self):
        self.assertEqual(bot._month(None, None, TODAY), "2026-12")
        self.assertEqual(bot._month(None, "11", TODAY), "2026-11")
        self.assertEqual(bot._month(None, "12", date(2027, 1, 3)), "2026-12")
        self.assertEqual(bot._month("2025", "3", TODAY), "2025-03")

    def test_help(self):
        self.assertIn("평가서", bot.handle_text("/start"))
        self.assertIn("평가서", bot.handle_text("/help@my_bot"))
        h = bot.handle_text("도움말")
        self.assertIn("등록 김민수 중1", h)
        self.assertIn("1. 박지후 (중2)", h)                # 지금 학생 명단도 같이
        self.assertNotIn("박지후 리포트 파일", h)          # bot.py가 못 하는 건 예시로 안내하지 않음
        self.assertIn("박지후", bot.handle_text("명단"))
        self.assertIn("박지후", bot.handle_text("/list"))
        self.assertEqual(bot.handle_text("안녕하세요"), h)         # 첫 인사도 도움말
        self.assertEqual(bot.handle_text("/start"), h)            # 텔레그램 "시작" 버튼

    def test_register_flow_end_to_end(self):
        old_data = store.DATA
        store.DATA = Path(tempfile.mkdtemp())   # 명단 변경은 임시 폴더에만
        try:
            self.assertIn("누구 메모", bot.handle_text("12/3 김민수 문법 be동사. 단어 20개 중 12개", TODAY))
            self.assertIn("등록했어요", bot.handle_text("등록 김민수 중1"))
            self.assertIn("9. 김민수 (중1)", bot.handle_text("명단"))
            self.assertEqual(bot.handle_text("12/3 김민수 문법 be동사. 단어 20개 중 12개", TODAY),
                             "김민수 · 12/3 저장했어요.")
            self.assertIn("김민수 (중1)", bot.handle_text("김민수 평가서", TODAY))
            self.assertIn("명단에서 뺐어요", bot.handle_text("삭제 김민수"))
            self.assertIn("명단에 없어요", bot.handle_text("김민수 평가서", TODAY))
        finally:
            store.DATA = old_data

    def test_poll_once_with_fake_updates(self):
        api = FakeAPI([upd(5, "12/1 박지후 단어 20개 중 14개"), upd(6, "박지후 평가서"),
                       {"update_id": 7, "message": {"chat": {"id": 111}, "sticker": {}}}])
        offset = bot.poll_once(api, None, TODAY, wait=0)
        self.assertEqual(offset, 8)
        self.assertEqual(api.sent[0], (111, "박지후 · 12/1 저장했어요."))
        self.assertIn("12월 학습 평가서", api.sent[1][1])
        self.assertIn("글자로 된", api.sent[2][1])
        # 다음 호출은 offset 8부터 → 새 업데이트 없음
        self.assertEqual(bot.poll_once(api, offset, TODAY, wait=0), 8)
        self.assertEqual(api.params[-1]["offset"], 8)
        self.assertEqual(len(api.sent), 3)

    def test_allowed_chats(self):
        os.environ["TELEGRAM_ALLOWED_CHAT_IDS"] = "111, -222"
        try:
            self.assertIsNone(bot.handle_update(upd(1, "박지후 평가서", chat_id=999), TODAY))
            self.assertIsNotNone(bot.handle_update(upd(2, "/help", chat_id=-222), TODAY))
        finally:
            os.environ.pop("TELEGRAM_ALLOWED_CHAT_IDS")

    def test_split_long_message(self):
        parts = bot.split_message("가" * 3000 + "\n" + "나" * 3000 + "\n" + "다" * 9000)
        self.assertTrue(all(len(p) <= bot.MAX_LEN for p in parts))
        self.assertEqual("".join(parts).replace("\n", ""), "가" * 3000 + "나" * 3000 + "다" * 9000)


if __name__ == "__main__":
    unittest.main()
