// 브라우저 데모용: agent/memo_parser.py, agent/report.py(규칙 기반), agent/store.py를 그대로 옮긴 것.
// 서버 없이 돌아가며, 기록은 이 브라우저의 localStorage에만 저장됩니다.
const ROSTER = {
  academy: "새싹 영어 공부방",
  students: [
    {name:"박지후",grade:"중2"},{name:"김도윤",grade:"초6"},{name:"이서연",grade:"중1"},{name:"최하준",grade:"중2"},
    {name:"정유나",grade:"초5"},{name:"강민재",grade:"중3"},{name:"윤채원",grade:"초6"},{name:"한시우",grade:"중1"}],
};
const CURRICULUM = ["be동사","일반동사","의문문","부정문","현재진행","과거시제","미래시제","조동사","비교급","최상급","to부정사","동명사","현재완료","과거완료","수동태","관계대명사","가정법"];
const SAMPLE = `12/1 박지후 문법 현재완료 경험. have p.p 형태는 됨. 단어 20개 중 14개
12/3 박지후 문법 현재완료 계속. for/since 구분 못함. 독해 지문 주제 찾기 맞음
12/5 박지후 단어 20개 중 15개. 피곤해 보였음. 게임 얘기 꺼냄
12/5 박지후 상담 어머니 하원 때. 학교 수행평가 겹쳐서 숙제 많다고. 목요 숙제는 단어만 하기로
12/10 박지후 문법 현재완료 복습. for/since 10문장 중 8개. 단어 20개 중 16개
12/17 박지후 문법 현재완료 마무리. 독해 긴 지문 세부내용 실수. 단어 20개 중 17개
12/24 박지후 문법 과거완료 시작. 다음달 과거완료 계속, 단어 매주 20개
12/9 김도윤 문법 be동사 의문문. 단어 20개 중 12개
12/12 김도윤 문법 일반동사 의문문. do/does 헷갈림
12/19 김도윤 단어 20개 중 15개. 독해 짧은 지문 잘 읽음
12/11 단어 20개 중 18개. 3인칭 단수 s 빠뜨림
12/15 이서연 최하준 문법 비교급. 둘 다 단어 20개 중 16개`;

const NAMES = ROSTER.students.map(s => s.name);
const pad = n => String(n).padStart(2, "0");
const iso = d => `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}`;
const mdOf = s => { const [, m, d] = s.split("-"); return `${+m}/${+d}`; };

// ---------- memo_parser ----------
function parseLine(line, today = new Date()) {
  const text = line.trim();
  if (!text) return {status:"empty", raw:line, reply:"학생 이름과 수업 내용을 보내 주세요."};
  const names = NAMES.filter(n => text.includes(n));
  const m = text.match(/^\s*(\d{1,2})\s*\/\s*(\d{1,2})/);
  let d = today, body = text;
  if (m) {
    const mo = +m[1], dy = +m[2];
    const year = mo <= today.getMonth() + 2 ? today.getFullYear() : today.getFullYear() - 1;
    const cand = new Date(year, mo - 1, dy);
    if (cand.getMonth() === mo - 1) d = cand;
    body = text.slice(m[0].length).trim();
  }
  names.forEach(n => body = body.split(n).join(" "));
  body = body.replace(/\s+/g, " ").replace(/^[\s.]+|[\s.]+$/g, "");
  if (!names.length) {
    if (body.length < 4) return {status:"empty", raw:text, reply:"학생 이름과 수업 내용을 보내 주세요."};
    return {status:"need_name", raw:text, reply:"누구 메모인가요? 학생 이름을 넣어 다시 보내 주세요."};
  }
  if (names.length > 1) return {status:"need_split", raw:text, reply:`${names.join(", ")} 학생이 한 메모에 섞여 있어요. 학생별로 나눠서 보내 주세요.`};
  if (!body) return {status:"empty", raw:text, reply:"학생 이름과 수업 내용을 보내 주세요."};
  const memo = {date:iso(d), student:names[0], raw:text, body, kind: body.startsWith("상담") ? "상담" : "수업",
                grammar_unit:null, vocab:null, sentence_score:null};
  let g = body.match(/문법\s+([^.\n]+)/); if (g) memo.grammar_unit = g[1].trim();
  let v = body.match(/단어\s*(\d+)\s*개?\s*중\s*(\d+)\s*개?/); if (v) memo.vocab = {total:+v[1], correct:+v[2]};
  let s = body.match(/(\d+)\s*문장\s*중\s*(\d+)\s*개?/); if (s) memo.sentence_score = {total:+s[1], correct:+s[2]};
  return {status:"saved_ready", memo, reply:`${names[0]} · ${d.getMonth()+1}/${d.getDate()} ${memo.kind} 메모 저장했어요.`};
}

// ---------- report (규칙 기반) ----------
const EMPTY = "이번 달 기록 없음.", EMPTY_PLAN = "이번 달 기록 없음. 선생님이 적어 주세요.";
const PERSONAL = ["게임","유튜브","연애","남친","여친","친구랑","놀러","핸드폰","폰 ","웹툰","아이돌"];
const CONDITION = ["피곤","졸려","졸음","아파","아픔","지쳐","기운 없"];
const WEAK = ["못함","못 함","실수","헷갈","어려워","틀림","부족","안 됨","안됨","모름"];
const PLAN = ["다음달","다음 달","예정","1월은","다음 주부터"];
const ENDINGS = [["구분 못함","구분을 어려워했습니다"],["못함","하지 못했습니다"],["헷갈림","헷갈려 했습니다"],["헷갈려함","헷갈려 했습니다"],
  ["실수 많음","실수가 많았습니다"],["실수","실수가 있었습니다"],["잘 읽음","잘 읽었습니다"],["맞음","맞혔습니다"],["틀림","틀렸습니다"],
  ["좋아짐","좋아졌습니다"],["됨","됩니다"],["시작함","시작했습니다"],["시작","시작했습니다"],["마무리","마무리했습니다"],["복습","복습했습니다"],
  ["들어감","들어갔습니다"],["하기로","하기로 했습니다"],["많다고","많다고 말씀하셨습니다"]];
const has = (s, arr) => arr.some(k => s.includes(k));

function politely(s) {
  s = s.trim().replace(/\.+$/, "");
  if (/중\s*\d+\s*개$/.test(s)) return s + " 맞혔습니다.";
  for (const [o, n] of ENDINGS) if (s.endsWith(o)) return s.slice(0, -o.length) + n + ".";
  return s + ".";
}
const fragments = body => body.split(/\.\s+|\.$|\n/).map(f => f.trim().replace(/\.+$/, "")).filter(Boolean);
function unitIndex(u) { if (!u) return null; const hits = CURRICULUM.map((c,i) => u.replace(/ /g,"").includes(c) ? i : -1).filter(i => i >= 0); return hits.length ? Math.min(...hits) : null; }

function facts(memos) {
  const units = memos.filter(m => m.grammar_unit);
  return {
    units: units.map(m => ({date:mdOf(m.date), unit:m.grammar_unit})),
    progress: {start: units[0]?.grammar_unit ?? null, end: units.at(-1)?.grammar_unit ?? null},
    vocab_scores: memos.filter(m => m.vocab).map(m => ({date:mdOf(m.date), ...m.vocab})),
    sentence_scores: memos.filter(m => m.sentence_score).map(m => ({date:mdOf(m.date), ...m.sentence_score})),
  };
}

function ruleReport(student, month, memos, prev) {
  memos = [...memos].sort((a,b) => a.date.localeCompare(b.date));
  const f = facts(memos);
  const grammar=[], reading=[], practice=[], counsel=[], plan=[], excluded=[], check=[];
  for (const m of memos) {
    const day = mdOf(m.date);
    if (m.kind === "상담") { counsel.push(`${day} 상담: ` + fragments(m.body.replace(/^상담/, "").trim()).map(politely).join(" ")); continue; }
    for (const fr of fragments(m.body)) {
      if (has(fr, PERSONAL)) excluded.push({date:day, text:fr, reason:"학습 내용이 아니라 평가서에 넣지 않음"});
      else if (has(fr, CONDITION)) { counsel.push(`${day} 수업에서 평소보다 지쳐 보였습니다.`); check.push({date:day, text:fr, note:"\"지쳐 보였습니다\"로만 적음. 넣을지는 선생님이 결정"}); }
      else if (has(fr, PLAN)) { const p = fr.replace(/^(다음\s?달은?|1월은)\s*/, "").replace(/\.+$/, ""); plan.push(p.replace(/예정$/, "").trim() + " 예정입니다."); }
      else if (fr.startsWith("문법")) { const u = fr.replace(/^문법/, "").trim(); grammar.push(ENDINGS.some(([o]) => u.endsWith(o)) ? `${day} ${politely(u)}` : `${day} ${u} 수업을 했습니다.`); }
      else if (fr.startsWith("단어") && /\d+\s*개?\s*중/.test(fr)) continue;
      else if (fr.includes("독해")) (has(fr, WEAK) ? practice : reading).push(`${day} ${politely(fr)}`);
      else if (has(fr, WEAK)) practice.push(`${day} ${politely(fr)}`);
      else grammar.push(`${day} ${politely(fr)}`);
    }
  }
  const warnings = [];
  if (memos.length < 3) warnings.push(`기록이 적음: 이번 달 메모가 ${memos.length}개뿐입니다.`);
  if (prev && f.units.length) {
    const pe = prev.facts?.progress?.end, pi = unitIndex(pe), first = f.units[0], ci = unitIndex(first.unit);
    if (pi !== null && ci !== null && ci < pi) warnings.push(`지난 평가서와 다름: 지난달은 '${pe}'까지였는데 이번 달 ${first.date}에 앞 단원 '${first.unit}'이 적혀 있습니다. 복습인지 확인해 주세요.`);
  }
  const [y, mo] = month.split("-"), p = f.progress;
  return {
    title:`${+mo}월 학습 평가서`, student:student.name, grade:student.grade, period:`${y}년 ${+mo}월`, month, facts:f,
    sections:{
      grammar:{progress: p.start && p.end && p.start !== p.end ? `${p.start} → ${p.end}` : (p.start || EMPTY), notes: grammar.length ? grammar : [EMPTY]},
      vocab_reading:{notes: reading.length ? reading : (f.vocab_scores.length ? [] : [EMPTY])},
      practice: practice.length ? practice : [EMPTY], counsel: counsel.length ? counsel : [EMPTY], next_plan: plan.length ? plan : [EMPTY_PLAN]},
    review:{excluded, check, warnings, evidence:`그래프·점수 숫자 ${f.vocab_scores.length + f.sentence_scores.length}개는 모두 메모 날짜에서 가져왔습니다. 메모에 없는 점수·상담·칭찬은 넣지 않았습니다.`},
    source:"rules",
  };
}

function parentText(r) {
  const s = r.sections, f = r.facts;
  const out = [`[${r.title}]`, `${r.student} (${r.grade}) · ${r.period}`, "", "■ 문법", `진도: ${s.grammar.progress}`, ...s.grammar.notes.map(x=>`- ${x}`), "", "■ 단어·독해"];
  if (f.vocab_scores.length) out.push("단어 시험: " + f.vocab_scores.map(v => `${v.correct}/${v.total}(${v.date})`).join(" → "));
  out.push(...s.vocab_reading.notes.map(x=>`- ${x}`), "", "■ 더 연습할 점", ...s.practice.map(x=>`- ${x}`), "", "■ 상담·다음 달 계획", ...s.counsel.map(x=>`- ${x}`), ...s.next_plan.map(x=>`- 다음 달: ${x}`));
  return out.join("\n");
}

// ---------- store (localStorage) ----------
const KEY = "monthly-report-demo";
const db = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } };
const saveDb = d => { try { localStorage.setItem(KEY, JSON.stringify(d)); } catch {} };
let MEM = db();
function load(name) { const g = ROSTER.students.find(s => s.name === name); if (!g) throw new Error("등록되지 않은 학생입니다."); return MEM[name] || {name, grade:g.grade, memos:[], reports:[]}; }
function save(doc) { MEM[doc.name] = doc; saveDb(MEM); }

// ---------- server.py의 API를 흉내 ----------
async function demoApi(path, body) {
  path = decodeURIComponent(path);
  if (path === "/api/students") return {academy:ROSTER.academy, mode:"demo",
    students: ROSTER.students.map(s => { const d = load(s.name); return {...s, memo_count:d.memos.length, report_months:d.reports.map(r=>r.month)}; })};
  if (path === "/api/sample") return {text:SAMPLE};
  if (path === "/api/memos") {
    const results = body.text.split("\n").filter(l => l.trim()).map(l => parseLine(l, new Date(2026, 11, 31)));
    for (const r of results) if (r.status === "saved_ready") {
      const doc = load(r.memo.student);
      if (doc.memos.some(m => m.raw === r.memo.raw)) { r.status = "duplicate"; r.reply = "이미 저장된 메모예요."; continue; }
      const {student, ...memo} = r.memo; doc.memos.push(memo); doc.memos.sort((a,b) => a.date.localeCompare(b.date)); save(doc); r.status = "saved";
    }
    return {results};
  }
  if (path === "/api/parent-text") return {parent_text: parentText(body.report)};
  const m = path.match(/^\/api\/students\/([^/]+)(?:\/(report|confirm))?$/);
  if (m) {
    const doc = load(m[1]);
    if (!m[2]) return doc;
    if (m[2] === "report") {
      const memos = doc.memos.filter(x => x.date.startsWith(body.month));
      if (!memos.length) throw new Error(`${body.month} 메모가 없어요.`);
      const prevs = doc.reports.filter(r => r.month < body.month).sort((a,b) => a.month.localeCompare(b.month));
      const r = ruleReport(doc, body.month, memos, prevs.at(-1));
      return {...r, parent_text: parentText(r), memos};
    }
    const rep = {...body.report, confirmed_at: new Date().toISOString().slice(0,19)}; delete rep.memos;
    doc.reports = doc.reports.filter(r => r.month !== rep.month).concat(rep); save(doc);
    return {ok:true};
  }
  throw new Error("없는 주소입니다.");
}
