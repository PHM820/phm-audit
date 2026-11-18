# phm-audit

Claude Code·Codex 대화 기록과 설정을 근거로 반복되는 불편을 찾아 지침·스킬·훅 개선안을 만드는 진단 스킬입니다.

- `SKILL.md`: 스킬 본문(시작 시 범위·작업자 질문, 목표·지표, 절차)
- `tools/`: 기록 색인·추출·지표 계산 스크립트(Python 3)
- `references/`: 작업자 지시서·보고서 규격·호환성 안내

설치: 폴더를 `~/.claude/skills/phm-audit`(Claude Code) 또는 `~/.agents/skills/phm-audit`(Codex)에 둡니다. 진단 결과 폴더(`workflow-audit-reports/`)에는 대화 인용이 들어가므로 저장소에 올리지 마세요.
