"""학생 한 명의 한 달 리포트를 외부 파일 없이 열리는 HTML 한 장으로 만듭니다.

- 기본(학부모용): 문법 진도표, 단어 점수 그래프, 학부모용 평가서 카드. 메모 원문과 검토 메모는 넣지 않습니다.
- with_memos=True(선생님용): 위 내용에 이번 달 메모 원문을 덧붙이고 "학부모에게 보내지 마세요" 띠를 붙입니다.
- 검토 메모(제외한 말, 확인 필요, 경고)는 어느 쪽에도 넣지 않습니다.
카드 내용은 그 달에 확정한 평가서가 있으면 그것을, 없으면 규칙 기반 초안을 씁니다.
"""
from __future__ import annotations

from html import escape

from . import report

CSS = """
:root{--bg:#f6f5f1;--ink:#1d2321;--muted:#5d6763;--line:#e2e0d8;--accent:#1f6b52;--accent-soft:#e3f0ea;--warn:#9a5b00;--warn-soft:#fdf1dc}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 -apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Pretendard","Noto Sans KR","Malgun Gothic",sans-serif}
.wrap{max-width:760px;margin:0 auto;padding:20px 16px;display:flex;flex-direction:column;gap:16px}
.panel{background:#fff;border:1px solid var(--line);border-radius:12px;padding:16px}
h1{font-size:20px;margin:0}h2{font-size:15px;margin:0 0 10px}.sub{color:var(--muted);font-size:13px}
.banner{background:var(--warn-soft);color:var(--warn);border-radius:8px;padding:10px 12px;font-weight:600;font-size:14px}
table{border-collapse:collapse;width:100%;font-size:14px}th,td{border-bottom:1px solid var(--line);padding:7px 8px;text-align:left}th{color:var(--muted);font-size:13px}
.hint{color:var(--muted);font-size:13px;margin:0}
.chart{width:100%;height:auto;display:block}
.memo-list{list-style:none;margin:0;padding:0;font-size:13px;display:flex;flex-direction:column;gap:6px}
.memo-list li{padding:6px 8px;border-left:3px solid var(--line);background:#fafaf7}.memo-list b{color:var(--accent);margin-right:4px}
.card{width:100%;max-width:380px;margin:0 auto;background:#fff;border:1px solid var(--line);border-radius:18px;overflow:hidden;box-shadow:0 2px 10px rgba(0,0,0,.06)}
.card .top{background:var(--accent);color:#fff;padding:18px 18px 14px}.card .ttl{font-size:20px;font-weight:700;margin:0}
.card .who{font-size:14px;opacity:.92;margin-top:2px}.card .acad{font-size:12px;opacity:.8;margin-top:6px}
.card section{padding:12px 18px;border-top:1px solid var(--line)}.card h3{font-size:14px;margin:0 0 6px;color:var(--accent)}
.card ul{margin:0;padding-left:18px;font-size:13.5px}.card .muted{color:var(--muted);font-size:13px}
.bar{display:flex;align-items:center;gap:8px;font-size:13px;margin:4px 0 8px}.bar .seg{flex:1;height:8px;border-radius:4px;background:linear-gradient(90deg,var(--accent-soft),var(--accent))}.bar .end{font-weight:600}
@media print{body{background:#fff}.panel{border:none}}
"""


def chart_svg(points: list[dict]) -> str:
    """web 화면(static/index.html)의 chart()와 같은 꺾은선 그래프."""
    if not points:
        return '<p class="hint">이번 달 단어 점수 기록 없음</p>'
    W, H, P = 320, 140, 28
    mx = max(p["total"] for p in points) or 1
    x = (lambda i: W / 2) if len(points) == 1 else (lambda i: P + i * (W - 2 * P) / (len(points) - 1))
    y = lambda v: H - P - (v / mx) * (H - 2 * P)  # noqa: E731
    path = " ".join(f"{'L' if i else 'M'}{x(i):.1f},{y(p['correct']):.1f}" for i, p in enumerate(points))
    label = ", ".join(f"{p['date']} {p['correct']}/{p['total']}" for p in points)
    dots = "".join(
        f'<circle cx="{x(i):.1f}" cy="{y(p["correct"]):.1f}" r="4" fill="#1f6b52"/>'
        f'<text x="{x(i):.1f}" y="{y(p["correct"]) - 9:.1f}" font-size="11" text-anchor="middle" fill="#1d2321" font-weight="600">{p["correct"]}</text>'
        f'<text x="{x(i):.1f}" y="{H - P + 15}" font-size="10" text-anchor="middle" fill="#5d6763">{escape(p["date"])}</text>'
        for i, p in enumerate(points))
    return (f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="단어 시험 점수: {escape(label)}">'
            f'<line x1="{P}" y1="{H - P}" x2="{W - P}" y2="{H - P}" stroke="#e2e0d8"/>'
            f'<line x1="{P}" y1="{y(mx):.1f}" x2="{W - P}" y2="{y(mx):.1f}" stroke="#e2e0d8" stroke-dasharray="3 3"/>'
            f'<text x="4" y="{y(mx) + 4:.1f}" font-size="10" fill="#5d6763">{mx}</text>'
            f'<path d="{path}" fill="none" stroke="#1f6b52" stroke-width="2.5"/>{dots}</svg>')


def _ul(items: list[str]) -> str:
    return "<ul>" + "".join(f"<li>{escape(str(x))}</li>" for x in items) + "</ul>"


def card_html(r: dict, academy: str) -> str:
    s, f, p = r["sections"], r["facts"], r["facts"]["progress"]
    bar = (f'<div class="bar"><span>{escape(p["start"])}</span><span class="seg" aria-hidden="true"></span>'
           f'<span class="end">{escape(p["end"])}</span></div>') if p.get("start") else ""
    grade_part = f' ({escape(r["grade"])})' if r.get("grade") else ""
    return (f'<article class="card" aria-label="학부모용 평가서 카드"><div class="top"><p class="ttl">{escape(r["title"])}</p>'
            f'<div class="who">{escape(r["student"])}{grade_part} · {escape(r["period"])}</div>'
            f'<div class="acad">{escape(academy)}</div></div>'
            f'<section><h3>1. 문법</h3>{bar}{_ul(s["grammar"]["notes"])}</section>'
            f'<section><h3>2. 단어·독해</h3>{chart_svg(f["vocab_scores"]) if f["vocab_scores"] else ""}{_ul(s["vocab_reading"]["notes"])}</section>'
            f'<section><h3>3. 더 연습할 점</h3>{_ul(s["practice"])}</section>'
            f'<section><h3>4. 상담·다음 달 계획</h3>{_ul(s["counsel"])}<p class="muted" style="margin:6px 0 2px">다음 달</p>{_ul(s["next_plan"])}</section>'
            '</article>')


def render(r: dict, memos: list[dict], academy: str, with_memos: bool = False) -> str:
    """r: report.rule_report() 또는 확정한 평가서. r["review"]는 쓰지 않습니다."""
    f = r["facts"]
    units = ("<table><tr><th>날짜</th><th>단원</th></tr>"
             + "".join(f"<tr><td>{escape(u['date'])}</td><td>{escape(u['unit'])}</td></tr>" for u in f["units"])
             + "</table>") if f["units"] else '<p class="hint">이번 달 문법 단원 기록 없음</p>'
    status = "선생님이 확정한 평가서" if r.get("confirmed_at") else "초안 (선생님 확인 전)"
    parts = [
        '<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{escape(r["student"])} {escape(r["period"])} 학습 리포트</title><style>{CSS}</style></head><body><main class="wrap">',
    ]
    if with_memos:
        parts.append('<div class="banner">선생님용 파일입니다. 메모 원문이 들어 있으니 학부모에게 보내지 마세요.</div>')
    parts.append(f'<div class="panel"><h1>{escape(r["student"])} <span class="sub">{escape(r["grade"])}</span></h1>'
                 f'<p class="sub">{escape(academy)} · {escape(r["period"])} 학습 리포트 · {status}</p></div>')
    parts.append(f'<section class="panel"><h2>문법 진도</h2>{units}</section>')
    parts.append(f'<section class="panel"><h2>단어 시험 점수</h2>{chart_svg(f["vocab_scores"])}</section>')
    parts.append(f'<section class="panel"><h2>월간 학습 평가서</h2>{card_html(r, academy)}</section>')
    if with_memos:
        items = "".join(f"<li><b>{escape(report.md(m['date']))}</b>{escape(m['body'])}</li>" for m in memos)
        parts.append(f'<section class="panel"><h2>이번 달 메모 {len(memos)}개</h2><ul class="memo-list">{items}</ul></section>')
    parts.append("</main></body></html>")
    return "".join(parts)
