"""기획안 섹션 5의 테스트 5세트.  실행: python -m unittest discover tests"""
import sys, tempfile, unittest, os
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ["DATA_DIR"] = tempfile.mkdtemp()

from agent import memo_parser, report, store  # noqa: E402

TODAY = date(2026, 12, 31)
NAMES = store.roster_names()
SAMPLE = (ROOT / "samples" / "memos-2026-12.txt").read_text(encoding="utf-8")


def saved_memos(name):
    return [r["memo"] for r in memo_parser.parse_text(SAMPLE, NAMES, TODAY)
            if r["status"] == "saved_ready" and r["memo"]["student"] == name]


def all_text(r):
    s = r["sections"]
    return " ".join([s["grammar"]["progress"], *s["grammar"]["notes"], *s["vocab_reading"]["notes"],
                     *s["practice"], *s["counsel"], *s["next_plan"]])


class FiveSets(unittest.TestCase):
    def test_1_full_month(self):
        memos = saved_memos("박지후")
        r = report.rule_report({"name": "박지후", "grade": "중2"}, "2026-12", memos)
        # 점수 추이는 날짜순, 숫자는 메모 그대로
        self.assertEqual([(v["date"], v["correct"]) for v in r["facts"]["vocab_scores"]],
                         [("12/1", 14), ("12/5", 15), ("12/10", 16), ("12/17", 17)])
        self.assertEqual(r["sections"]["grammar"]["progress"], "현재완료 경험 → 과거완료 시작")
        # 게임 이야기는 평가서에 없고 제외 목록에 있음
        self.assertNotIn("게임", all_text(r))
        self.assertTrue(any("게임" in e["text"] for e in r["review"]["excluded"]))
        # 피곤함은 확인 필요로
        self.assertTrue(any("피곤" in c["text"] for c in r["review"]["check"]))
        self.assertTrue(any("과거완료" in p for p in r["sections"]["next_plan"]))
        self.assertTrue(any("상담" in c for c in r["sections"]["counsel"]))
        # 섹션 순서와 구성 고정
        self.assertEqual(list(r["sections"]), ["grammar", "vocab_reading", "practice", "counsel", "next_plan"])

    def test_2_no_plan(self):
        r = report.rule_report({"name": "김도윤", "grade": "초6"}, "2026-12", saved_memos("김도윤"))
        self.assertEqual(r["sections"]["next_plan"], [report.EMPTY_PLAN])
        self.assertEqual(r["sections"]["counsel"], [report.EMPTY])

    def test_3_no_name(self):
        res = memo_parser.parse_line("12/11 단어 20개 중 18개. 3인칭 단수 s 빠뜨림", NAMES, TODAY)
        self.assertEqual(res["status"], "need_name")
        self.assertIn("누구 메모", res["reply"])

    def test_4_two_students(self):
        res = memo_parser.parse_line("12/15 이서연 최하준 문법 비교급", NAMES, TODAY)
        self.assertEqual(res["status"], "need_split")

    def test_5_progress_went_back(self):
        prev = {"month": "2026-11", "facts": {"progress": {"start": "현재완료", "end": "과거완료 시작"}}}
        memos = [memo_parser.parse_line("12/2 이서연 문법 현재완료 복습. 단어 20개 중 15개", NAMES, TODAY)["memo"]]
        r = report.rule_report({"name": "이서연", "grade": "중1"}, "2026-12", memos, prev)
        self.assertTrue(any("지난 평가서와 다름" in w for w in r["review"]["warnings"]))
        self.assertTrue(any("기록이 적음" in w for w in r["review"]["warnings"]))

    def test_empty_input(self):
        self.assertEqual(memo_parser.parse_line("ㅎㅎ", NAMES, TODAY)["status"], "empty")


if __name__ == "__main__":
    unittest.main()
