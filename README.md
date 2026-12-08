# 월간평가: 1인 영어 공부방 월간 학습 평가서 에이전트

노마드코더 "Put AI to Work" 챌린지 과제로 만든, **남을 위한** 업무 에이전트입니다.

![평가서 화면](docs/report.png)

## 누구를 위한 에이전트인가요?

초등~중학생 8명에게 영어를 가르치는 **1인 영어 공부방 선생님**을 위한 에이전트입니다.
직원 없이 수업, 상담, 학부모 연락을 혼자 하는 선생님이 매달 가장 미루게 되는 일이
**월간 학부모 학습 평가서 작성**입니다. (주변에서 본 1인 과외 업무를 바탕으로 잡은 가상 클라이언트입니다.)

## 어떤 업무를 대신하나요?

| 지금 (선생님이 직접) | 월간평가가 하는 일 |
|---|---|
| 수업 직후 휴대폰 메모에 문법 진도·단어 점수·태도를 적음 | 웹 화면에 메모를 붙여 넣으면 학생 이름과 날짜를 알아보고 학생별로 저장 |
| 월말에 흩어진 한 달치 메모를 다시 찾음 | 학생을 누르면 한 달 메모가 날짜순으로 모여 있음 |
| 문법 진도와 단어 점수 변화를 손으로 정리 | 문법 단원표(시작 → 끝)와 단어 시험(20문항) 점수 그래프를 자동으로 그림 |
| 보호자용 문장으로 다시 씀 (1명당 약 40분) | 고정 양식 평가서 초안 + 검토 메모(제외한 말, 확인 필요, 진도 이상)를 만듦 |
| 카카오톡에 붙여 넣어 보냄 | **보내지 않습니다.** 선생님이 고치고 확정한 뒤 "카톡용 텍스트 복사"로 직접 보냅니다 |

목표: 1명당 40분 → 15분 (8명 기준 약 5시간 30분 → 2시간).

### 평가서 양식 (순서 고정)

1. **문법**: 이번 달 진도(시작 단원 → 끝 단원), 수업 기록
2. **단어·독해**: 날짜별 단어 시험 점수 그래프, 독해 기록
3. **더 연습할 점**: 메모에 적힌 실수·어려워한 유형
4. **상담·다음 달 계획**

### 지키는 규칙 ([agent/skill.md](agent/skill.md))

- 메모에 없는 점수·상담·칭찬·다음 달 계획은 지어내지 않고 "이번 달 기록 없음"으로 둡니다.
- 그래프와 점수는 메모에서 뽑은 숫자만 씁니다. 평균이나 등급은 만들지 않습니다.
- 게임 이야기처럼 학습과 무관한 메모는 평가서에서 빼고 검토 메모의 **제외** 목록에 남깁니다.
- "피곤해 보였음" 같은 컨디션 메모는 "지쳐 보였습니다"로만 적고 **확인 필요**로 표시합니다.
- 이름이 없는 메모는 저장하지 않고 "누구 메모인가요?"라고 되묻습니다. 두 학생이 섞이면 나눠 달라고 합니다.
- 지난달 확정한 평가서보다 앞 단원이 나오면 "지난 평가서와 다름"을 띄웁니다.

## 구조

```
선생님 ──메모 붙여넣기──▶ 웹 화면 ──▶ server.py ──┐
선생님 ──메모 보내기────▶ 텔레그램 ──▶ bot.py ─────┴──▶ agent/memo_parser.py ──▶ data/students/<이름>.json
                                         │
              "평가서 만들기" ───────────┴──▶ agent/report.py ──▶ 평가서 카드 + 검토 메모
                                                 ├ 규칙 기반 (기본, API 키 없이 동작)
                                                 └ Claude (선택, .env에 키가 있을 때 skill.md 규칙으로 문장 다듬기)
```

| 파일 | 하는 일 |
|---|---|
| `server.py` | 웹 서버 (파이썬 표준 라이브러리만 사용) |
| `bot.py` | 텔레그램 봇 (표준 라이브러리만, long polling): 메모 저장, "○○○ 평가서"로 초안 받기 |
| `docs/demo.html`, `static/demo-engine.js` | 서버 없이 브라우저에서 도는 데모 (파이썬 규칙을 자바스크립트로 옮김) |
| `static/index.html` | 선생님이 쓰는 화면 한 장: 메모 입력, 학생별 진도, 평가서 카드, 검토 메모, 문장 고치기 |
| `agent/memo_parser.py` | 워크플로 A: 메모에서 학생·날짜·문법 단원·단어 점수 뽑기, 이름 없으면 되묻기 |
| `agent/report.py` | 워크플로 B: 한 달치 메모로 평가서 초안 + 검토 메모 만들기 |
| `agent/skill.md` | 평가서 양식과 금지 규칙 (Claude 시스템 프롬프트로도 씀) |
| `hermes/skills/monthly-report/SKILL.md` | 같은 양식·금지 규칙을 [Hermes Agent](https://hermes-agent.nousresearch.com/docs) 스킬 형식으로 옮긴 것 |
| `hermes/report_tool.py` | Hermes가 터미널로 부르는 저장·조회 명령 (`roster` / `save` / `month` / `html`) |
| `hermes/config.example.yaml`, `hermes/env.example` | `~/.hermes/config.yaml`, `~/.hermes/.env`에 넣을 예시 (실제 키 없음) |
| `AGENTS.md` | Hermes가 이 폴더에서 일할 때 읽는 안내 |
| `agent/html_report.py` | 학생 한 명의 한 달 리포트를 HTML 한 장으로 (문법 진도표, 단어 점수 그래프, 학부모용 카드) |
| `agent/store.py` | 학생별 JSON 저장, 확정한 평가서 보관 |
| `data/roster.json` | 학생 명단 8명 (가상) |
| `samples/memos-2026-12.txt` | 테스트용 12월 메모 (가상) |
| `tests/test_agent.py` | 기획안의 테스트 5세트 |
| `tests/test_bot.py` | 텔레그램 봇: 가짜 업데이트로 네트워크 없이 시험 |
| `tests/test_hermes_tool.py` | Hermes용 명령 도구 시험 |

## 실행 방법

**설치 없이 보기:** [`docs/demo.html`](docs/demo.html)을 내려받아 더블클릭하면 브라우저에서 바로 열립니다. 서버 없이 같은 규칙(규칙 기반)으로 돌아가고, 기록은 그 브라우저에만 저장됩니다.

**서버로 실행:** 파이썬 3.10 이상이면 설치 없이 바로 됩니다.

```bash
git clone <이 저장소 주소>
cd <저장소 폴더>
python server.py
# 브라우저에서 http://localhost:8000
```

1. 왼쪽 "예시 메모 넣기" → "저장"
2. 학생 목록에서 박지후 선택 → 문법 진도표와 단어 점수 그래프 확인
3. "평가서 만들기" → 카드와 검토 메모 확인, 오른쪽에서 문장 고치기
4. "카톡용 텍스트 복사" 또는 "확정"

Claude로 문장을 다듬으려면 (선택):

```bash
pip install -r requirements.txt
cp .env.example .env    # ANTHROPIC_API_KEY를 .env에만 넣습니다. .env는 커밋되지 않습니다.
python server.py
```

텔레그램 봇으로 메모 받기 (선택):

1. 텔레그램에서 @BotFather에게 `/newbot` → 받은 토큰을 `.env`의 `TELEGRAM_BOT_TOKEN=`에 넣습니다 (`.env`는 커밋되지 않습니다).
2. `python bot.py` 실행 (웹 서버와 같은 `data/students/`를 쓰므로 `python server.py`와 함께 켜 두면 웹 화면에도 바로 보입니다).
3. 봇에게 메모를 보냅니다.

```
나: 12/1 박지후 문법 현재완료 경험. 단어 20개 중 14개
봇: 박지후 · 12/1 저장했어요.
나: 12/11 단어 20개 중 18개
봇: 누구 메모인가요? 학생 이름을 넣어 다시 보내 주세요.
나: 박지후 평가서            (지난달은 "박지후 11월 평가서")
봇: [12월 학습 평가서] ... + 선생님만 보는 검토 메모
```

4. 봇 로그에 찍힌 내 chat id를 `.env`의 `TELEGRAM_ALLOWED_CHAT_IDS=`에 넣고 다시 켜면, 다른 사람이 봇을 찾아 보내는 메시지는 무시합니다 (학생 기록 보호).

테스트:

```bash
python -m unittest discover tests
```

## Hermes Agent로 텔레그램 연결하기 (기획안 방식)

직접 짠 `bot.py` 대신, Nous Research의 오픈소스 에이전트 **Hermes Agent**가 텔레그램 메시지를 받고
`monthly-report` 스킬에 따라 메모 저장과 평가서 작성을 하게 하는 방법입니다. 두 방식은 같은 `data/students/`를 씁니다
(같은 텔레그램 봇 토큰으로 `bot.py`와 Hermes를 동시에 켜지는 마세요).

```
선생님 ──텔레그램──▶ Hermes 게이트웨이 ──▶ LLM이 monthly-report 스킬을 읽음
                                              │ 메모 → python3 hermes/report_tool.py save "<원문>"
                                              │ "박지후 평가서" → python3 hermes/report_tool.py month 박지후
                                              ▼
                                   data/students/<이름>.json  (웹 화면과 같은 저장소)
```

- 저장·숫자 추출은 Hermes(LLM)가 아니라 `report_tool.py`가 합니다. LLM이 JSON을 직접 고치다 점수를 바꾸는 일을 막기 위해서입니다.
- 평가서 문장은 Hermes가 `month` 결과(메모 원문, 점수, 검토 메모, 규칙 기반 초안)를 보고 SKILL.md의 양식과 금지 규칙대로 다듬습니다.

### 1. 설치 (macOS / Linux / WSL2)

공식 문서: [설치](https://hermes-agent.nousresearch.com/docs/getting-started/installation), [텔레그램](https://hermes-agent.nousresearch.com/docs/user-guide/messaging/telegram), [스킬](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills)

```bash
curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash
hermes model        # 모델 제공자 고르기 (예: Anthropic, OpenRouter)
hermes doctor       # 설치 확인
```

이 저장소도 받아 둡니다.

```bash
git clone https://github.com/itagmi/monthly-report-agent.git
cd monthly-report-agent && pwd     # 이 절대경로를 아래 설정에 씁니다
```

### 2. 설정 파일

`~/.hermes/config.yaml`에 [`hermes/config.example.yaml`](hermes/config.example.yaml) 내용을 합칩니다 (`/절대경로/...`를 위 `pwd` 값으로).

```yaml
terminal:
  backend: local
  cwd: /절대경로/monthly-report-agent          # 텔레그램 대화의 작업 폴더 = 저장소 루트
skills:
  external_dirs:
    - /절대경로/monthly-report-agent/hermes/skills
```

`~/.hermes/.env`에 [`hermes/env.example`](hermes/env.example)의 키를 넣습니다. **이 파일은 저장소 밖(홈 폴더)에 있으니 커밋될 일이 없습니다.**

```
TELEGRAM_BOT_TOKEN=...        # @BotFather 에서 /newbot
TELEGRAM_ALLOWED_USERS=...    # 내 텔레그램 user ID (숫자, @userinfobot 에게 물어보기)
ANTHROPIC_API_KEY=...         # hermes model 에서 고른 제공자의 키 하나
```

`hermes gateway setup`을 실행해 Telegram을 고르면 토큰과 user ID를 대화형으로 넣을 수도 있습니다.

### 3. 스킬 확인 후 게이트웨이 켜기

```bash
cd /절대경로/monthly-report-agent
hermes              # CLI에서 /monthly-report 를 쳐서 스킬이 보이는지 먼저 확인
hermes gateway      # 텔레그램 연결 시작
```

텔레그램에서 봇에게 보내 봅니다 (스킬이 자동으로 안 잡히면 앞에 `/monthly-report`를 붙입니다).

```
12/1 박지후 문법 현재완료 경험. 단어 20개 중 14개
12/11 단어 20개 중 18개          → "누구 메모인가요?" 가 와야 정상
박지후 평가서                     → 4칸 양식 평가서 + 선생님만 보는 검토 메모
```

### 학생 리포트를 HTML 파일로 받기

텔레그램에서 "박지후 화면" 또는 "박지후 리포트 파일"이라고 보내면 Hermes가
`python3 hermes/report_tool.py html 박지후`를 실행하고, 만든 파일을 텔레그램 첨부파일로 보냅니다
(Hermes는 답장에 `MEDIA:/절대경로/파일.html`이 있으면 그 파일을 첨부로 보냅니다).
휴대폰에서 파일을 누르면 브라우저로 열립니다. 인터넷 연결이나 다른 파일 없이 열리는 HTML 한 장입니다.

| 파일 | 들어 있는 것 | 들어 있지 않은 것 |
|---|---|---|
| `data/reports/박지후-2026-12.html` (학부모용, 기본) | 문법 진도표, 단어 점수 그래프, 평가서 카드 | 메모 원문, 검토 메모 |
| `data/reports/박지후-2026-12-teacher.html` (`--with-memos`, "선생님용") | 위 내용 + 이번 달 메모 원문, "학부모에게 보내지 마세요" 띠 | 검토 메모 |

카드는 그 달에 웹 화면에서 **확정한 평가서가 있으면 그것을**, 없으면 규칙 기반 초안을 씁니다 (파일 위에 "초안 (선생님 확인 전)"이라고 표시).
만든 파일은 `data/reports/`에 쌓이고 `.gitignore`로 저장소에는 올라가지 않습니다. 명령줄에서 바로 만들 수도 있습니다.

```bash
python3 hermes/report_tool.py html 박지후 2026-12
```

![HTML 리포트 (가상 학생)](docs/html-report.png)

### 프로필을 쓸 때 주의할 점 (직접 써 보며 알게 된 것)

- `hermes -p monthly-report ...`처럼 프로필을 쓰면 설정은 `~/.hermes/config.yaml`이 아니라 **`~/.hermes/profiles/monthly-report/config.yaml`과 `~/.hermes/profiles/monthly-report/.env`**에 둡니다.
- **같은 텔레그램 봇 토큰을 default(`~/.hermes/.env`)와 프로필 `.env` 양쪽에 넣으면 중복 오류가 납니다.** 토큰은 한쪽에만 두세요.
- `terminal.cwd`는 **실제로 clone한 폴더의 절대경로**와 정확히 같아야 합니다. 다르면 게이트웨이가 경고를 띄우고 `hermes/report_tool.py`를 찾지 못합니다. 저장소 폴더에서 `pwd`로 나온 값을 그대로 붙여 넣으세요.

### Hermes 연결: 되는 것 / 아직 해 봐야 하는 것

2026-12-08 실제 텔레그램으로 시험한 결과입니다 (프로필 `monthly-report`).

- [x] `hermes gateway`로 텔레그램 메시지를 받아 `monthly-report` 스킬로 처리
- [x] 메모 저장: "12/1 박지후 문법 현재완료 경험. 단어 20개중 14개" → "박지후 · 12/1 저장했어요"
- [x] 이름 없는 메모: 저장하지 않고 "이름을 넣어 다시 보내 주세요"로 안내
- [x] "박지후 평가서" → 양식대로 나눈 평가서 + 선생님만 보는 검토 메모
- [x] `hermes/report_tool.py` 저장·되묻기·중복·월별 조회 테스트 통과 (`tests/test_hermes_tool.py`)
- [x] 학생 리포트 HTML 만들기 (`html` 명령): 테스트 통과, 학부모용 파일에 메모 원문·검토 메모가 빠지는 것 확인
- [ ] 텔레그램에서 "박지후 화면" → HTML 파일 첨부로 오는지는 아직 실제로 시험하지 않음 (Hermes 소스상 `.html`은 첨부 가능 형식)
- [ ] 금지 규칙(지어내지 않기, 점수 그대로)을 여러 학생·여러 달 메모로 더 시험해 봐야 함 (테스트 5세트를 Hermes로 다시 돌리기)
- [ ] 텔레그램에서 평가서 문장 고치기·확정 (지금은 웹 화면에서만)
- [ ] 월말 자동 알림(Hermes cron)은 아직 설정하지 않음

## 학부모에게는 어떻게 전달하나요?

**에이전트는 학부모에게 아무것도 보내지 않습니다.** 자동 발송 기능이 없고, 학부모는 이 봇이나 웹 화면을 쓰지 않습니다.

1. 선생님이 텔레그램(또는 웹 화면)에서 "박지후 평가서"로 초안을 받습니다.
2. 아래쪽 **검토 메모**(제외한 사적인 말, 넣을지 정할 컨디션 메모, 진도 이상, 기록 부족)를 보고 평가서 문장을 고칩니다. 검토 메모는 학부모용이 아니라 선생님만 봅니다.
3. 고친 평가서 부분만 복사해 **선생님이 직접 카카오톡**으로 학부모에게 보냅니다. 웹 화면에서는 "카톡용 텍스트 복사" 버튼이 검토 메모를 뺀 학부모용 텍스트만 복사해 줍니다.

원하면 "박지후 화면"으로 받은 **학부모용 HTML 파일**(진도표, 점수 그래프, 평가서 카드)을 카카오톡에 파일로 같이 보낼 수도 있습니다. 이 파일에는 검토 메모와 메모 원문이 들어가지 않습니다. 단, 웹 화면에서 확정하기 전에는 초안이 들어가므로 확정 후에 만드세요.

학부모가 받는 것은 카카오톡 메시지 한 통(평가서 텍스트, 필요하면 HTML 파일)입니다. 보내기 전에 선생님이 반드시 한 번 읽게 하려고 일부러 자동 발송을 넣지 않았습니다.

## 진행 상황

### 지금 되는 것
- [x] 메모 붙여 넣기 → 학생·날짜 인식 → 학생별 JSON 저장 (같은 메모 중복 저장 안 함)
- [x] 이름 없는 메모는 "누구 메모인가요?", 두 학생이 섞인 메모는 "나눠서 보내 주세요"로 되묻기
- [x] 학생별 화면: 문법 단원표, 단어 시험 점수 그래프, 한 달 메모 날짜순
- [x] 월간 평가서 카드 (문법 / 단어·독해 / 더 연습할 점 / 상담·다음 달 계획), 휴대폰 세로 폭
- [x] 검토 메모: 제외한 말, 확인 필요, 기록이 적음, 지난 평가서와 다른 진도
- [x] 화면에서 문장 고치기 → 카드에 바로 반영 → 확정 저장 (다음 달 진도 비교에 사용)
- [x] 카카오톡에 붙여 넣을 학부모용 텍스트 복사
- [x] 규칙 기반 평가서 (API 키 없이 동작), 테스트 5세트 통과
- [x] 텔레그램 봇: 메모 보내면 학생별 저장 후 "박지후 · 12/1 저장했어요" 답장, 여러 줄 한 번에, 이름 없으면 되묻기, 중복 안내
- [x] 텔레그램 봇: "박지후 평가서" / "박지후 11월 평가서" → 평가서 초안 텍스트 + 검토 메모 답장
- [x] Hermes Agent + 텔레그램: 실제 봇으로 메모 저장, 이름 없는 메모 안내, "박지후 평가서" 초안 받기 확인 (위 "Hermes 연결" 참고)
- [x] 텔레그램 봇: 허용한 chat id만 받기, 긴 답장 나눠 보내기, 가짜 업데이트 테스트 10개 통과

### 아직 안 되는 것
- [ ] Claude로 문장 다듬기: 코드는 넣었지만 실제 API 키로는 아직 시험하지 못했습니다. 실패하면 규칙 기반 초안으로 대신 보여 줍니다.
- [ ] 규칙 기반 문장은 메모체를 그대로 옮긴 느낌이 남습니다 (예: "형태는 됩니다").
- [ ] 텔레그램 봇을 실제 토큰으로 오래 돌려 보지는 못했습니다 (가짜 업데이트 테스트만 통과). 서버에 상주시키는 설정(서비스 등록)도 아직 없습니다.
- [ ] 텔레그램에서 평가서 문장 고치기·확정: 지금은 웹 화면에서만 됩니다.
- [ ] 텔레그램 음성·사진 메모: 글자 메모만 받습니다.
- [ ] 평가서 카드를 PNG 이미지로 저장 (지금은 텍스트 복사만)
- [ ] 카카오톡 자동 발송: 하지 않습니다. 선생님이 직접 보냅니다 (범위 밖).
- [ ] 여러 선생님·로그인, 학생 명단 화면에서 편집

## 개인정보

`samples/`와 `data/roster.json`의 학생은 모두 가상입니다. 실제 학생 기록(`data/students/*.json`)과 `.env`는 `.gitignore`로 저장소에 올라가지 않습니다.
