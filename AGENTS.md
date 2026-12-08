# 월간평가 저장소 (Hermes Agent용 안내)

이 폴더는 1인 영어 공부방 선생님의 월간 학습 평가서 에이전트입니다.
텔레그램으로 오는 수업 메모와 "○○○ 평가서" 요청은 `monthly-report` 스킬
(`hermes/skills/monthly-report/SKILL.md`)의 절차를 따릅니다.

- 학생 기록 `data/students/*.json`은 직접 고치지 말고 `python3 hermes/report_tool.py`로만 저장·조회합니다.
- 다른 파일(코드, 설정)은 선생님이 부탁하지 않는 한 바꾸지 않습니다.
- 평가서는 학부모에게 보내지 않습니다. 선생님에게만 답합니다.
