"""맥 기본 파이썬(3.9)에서도 import가 되는지 지키는 테스트.

3.12부터 되는 문법(f-string 안에서 같은 따옴표 다시 쓰기)을 쓰면 3.9에서는 import부터 실패합니다.
2026-12-15 Hermes가 "report tool crashed on import"로 멈춘 원인이었습니다.
"""
import io
import shutil
import subprocess
import sys
import tokenize
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = [p for d in ("agent", "hermes") for p in (ROOT / d).rglob("*.py")] + [ROOT / "bot.py", ROOT / "server.py"]


def nested_same_quote_fstrings(path: Path) -> list[int]:
    """f-string 안의 f-string이 바깥과 같은 따옴표를 쓰는 줄 번호 (3.12+ tokenize에서만 확인 가능)."""
    if not hasattr(tokenize, "FSTRING_START"):
        return []
    bad, stack = [], []
    for tok in tokenize.generate_tokens(io.StringIO(path.read_text(encoding="utf-8")).readline):
        if tok.type == tokenize.FSTRING_START:
            q = tok.string.lstrip("rRfFbBuU")
            if any(q[0] == outer[0] for outer in stack):
                bad.append(tok.start[0])
            stack.append(q)
        elif tok.type == tokenize.FSTRING_END and stack:
            stack.pop()
    return bad


class OldPythonTest(unittest.TestCase):
    def test_no_312_only_fstrings(self):
        found = {str(p.relative_to(ROOT)): n for p in FILES if (n := nested_same_quote_fstrings(p))}
        self.assertEqual(found, {}, "f-string 안에서 바깥과 다른 따옴표를 쓰세요 (파이썬 3.9 호환)")

    def test_compiles_with_old_python_if_available(self):
        old = next((shutil.which(v) for v in ("python3.9", "python3.10") if shutil.which(v)), None)
        if not old:
            self.skipTest("python3.9/3.10 없음")
        r = subprocess.run([old, "-m", "py_compile", *map(str, FILES)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
