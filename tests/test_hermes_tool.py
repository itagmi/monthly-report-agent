import os
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


class HermesToolTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        from agent import store
        self.store = store
        self._old = store.STUDENTS
        self._old_data = store.DATA
        store.STUDENTS = Path(self.tmp.name) / "students"
        sys.path.insert(0, str(ROOT / "hermes"))
        import report_tool
        self.tool = report_tool

    def tearDown(self):
        self.store.STUDENTS = self._old
        self.store.DATA = self._old_data
        self.tmp.cleanup()

    def test_save_month_and_ask(self):
        today = date(2026, 12, 20)
        r = self.tool.cmd_save("12/1 박지후 문법 현재완료 경험. 단어 20개 중 14개\n12/11 단어 20개 중 18개", today)
        self.assertEqual([x["status"] for x in r["results"]], ["saved", "ask_teacher"])
        again = self.tool.cmd_save("12/1 박지후 문법 현재완료 경험. 단어 20개 중 14개", today)
        self.assertEqual(again["results"][0]["status"], "duplicate")
        m = self.tool.cmd_month("박지후", "2026-12")
        self.assertEqual(m["memo_count"], 1)
        self.assertEqual(m["facts"]["vocab_scores"][0]["correct"], 14)
        self.assertIn("■ 문법", m["rule_draft"])

    def test_html_parent_file_has_no_private_memo_or_review(self):
        self.store.DATA = Path(self.tmp.name)
        today = date(2026, 12, 20)
        self.tool.cmd_save("12/1 박지후 문법 현재완료 경험. 단어 20개 중 14개\n"
                           "12/5 박지후 단어 20개 중 15개. 피곤해 보였음. 게임 얘기 꺼냄", today)
        r = self.tool.cmd_html("박지후", "2026-12")
        html = Path(r["path"]).read_text(encoding="utf-8")
        self.assertTrue(html.startswith("<!DOCTYPE html>"))
        self.assertIn("<svg", html)                      # 단어 점수 그래프
        self.assertIn("현재완료 경험", html)              # 문법 진도표
        self.assertIn("학부모용 평가서 카드", html)
        self.assertNotIn("게임", html)                    # 사적인 메모 원문 없음
        self.assertNotIn("검토 메모", html)
        self.assertNotIn("<script", html)                # 외부·스크립트 없이 열림
        self.assertNotIn("http", html)
        t = self.tool.cmd_html("박지후", "2026-12", with_memos=True)
        thtml = Path(t["path"]).read_text(encoding="utf-8")
        self.assertIn("학부모에게 보내지 마세요", thtml)
        self.assertIn("게임", thtml)
        self.assertNotIn("검토 메모", thtml)
        self.assertIn("note", self.tool.cmd_html("김도윤", "2026-12"))

    def test_empty_and_unknown(self):
        self.assertIn("note", self.tool.cmd_month("김도윤", "2026-12"))
        self.assertIn("error", self.tool.cmd_month("홍길동", "2026-12"))

    def test_help_lists_commands_and_roster(self):
        h = self.tool.cmd_help()
        for say in ("도움말", "학생 등록해줘", "학생 명단 보여줘", "명단에서 빼줘", "평가서", "리포트 파일"):
            self.assertIn(say, h["text"])
        self.assertIn("박지후 (중2)", h["text"])
        self.assertEqual(len(h["students"]), 8)

    def test_register_remove_and_save(self):
        self.store.DATA = Path(self.tmp.name)   # 명단 변경은 roster.local.json(임시 폴더)에만
        today = date(2026, 12, 20)
        self.assertEqual(self.tool.cmd_save("12/3 김민수 단어 20개 중 12개", today)["results"][0]["status"],
                         "ask_teacher")
        r = self.tool.cmd_register("김민수", "중1")
        self.assertEqual(r["status"], "added")
        self.assertEqual(self.tool.cmd_register("김민수")["status"], "exists")
        self.assertEqual(self.tool.cmd_register("x1/../")["status"], "invalid")
        self.assertIn("warning", self.tool.cmd_register("민수"))
        self.assertIn("김민수", [s["name"] for s in self.tool.cmd_roster()["students"]])
        self.assertEqual(self.tool.cmd_save("12/3 김민수 단어 20개 중 12개", today)["results"][0]["status"],
                         "ask_teacher")  # '민수'도 명단에 있어 두 이름이 겹침 → 되묻기
        self.tool.cmd_remove("민수")
        self.assertEqual(self.tool.cmd_save("12/3 김민수 단어 20개 중 12개", today)["results"][0]["status"],
                         "saved")
        self.assertIn("(중1)", self.tool.cmd_month("김민수", "2026-12")["rule_draft"])
        self.assertEqual(self.tool.cmd_remove("김민수")["status"], "removed")
        self.assertEqual(self.tool.cmd_remove("김민수")["status"], "not_found")
        self.tool.cmd_register("김민수")         # 다시 등록하면 메모가 돌아옴
        self.assertEqual(self.tool.cmd_month("김민수", "2026-12")["memo_count"], 1)
        # 예시 명단 파일은 그대로
        base = (ROOT / "data" / "roster.json").read_text(encoding="utf-8")
        self.assertNotIn("김민수", base)


if __name__ == "__main__":
    unittest.main()
