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
        store.STUDENTS = Path(self.tmp.name) / "students"
        sys.path.insert(0, str(ROOT / "hermes"))
        import report_tool
        self.tool = report_tool

    def tearDown(self):
        self.store.STUDENTS = self._old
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

    def test_empty_and_unknown(self):
        self.assertIn("note", self.tool.cmd_month("김도윤", "2026-12"))
        self.assertIn("error", self.tool.cmd_month("홍길동", "2026-12"))


if __name__ == "__main__":
    unittest.main()
