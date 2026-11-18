# Claude·Codex 호환성과 적용

## 공통 스킬

공통 entrypoint는 name/description YAML과 Markdown으로 유지한다. Claude 전용 Skill 도구, `$ARGUMENTS`, 동적 명령 삽입, Codex 전용 MCP 이름을 필수 조건으로 만들지 않는다. 입력은 사용자의 실제 메시지에서 해석한다. 참조 경로는 이 스킬 폴더 기준이다.

Claude Code에서는 `/phm-audit`, Codex에서는 `$phm-audit` 또는 이름을 언급한 요청으로 사용한다. 로컬 환경에 설치한 스킬과 Claude.ai 계정에 업로드한 스킬은 별개다. 웹/클라우드 환경은 로컬 기록을 자동으로 읽을 수 없으며 제공된 내보내기 자료만 분석한다.

## 제품별 확인

| 대상 | Claude Code | Codex |
| --- | --- | --- |
| 지침 | 적용 중인 CLAUDE.md, rules 및 프로젝트 범위 확인 | 적용 중인 AGENTS.md와 프로젝트 범위 확인 |
| 개인 스킬 | `~/.claude/skills/<name>/SKILL.md` | 현재 설치에서 인식하는 사용자 스킬 경로 확인; 공식 사용자 경로 `~/.agents/skills`, 기존 환경의 `$CODEX_HOME/skills`도 조사 |
| 프로젝트 스킬 | `.claude/skills/<name>/SKILL.md` | `.agents/skills/<name>/SKILL.md` |
| 훅 | 적용 중인 settings의 hooks와 플러그인/스킬 훅 확인 | 활성 config 계층의 hooks.json 또는 config.toml hooks 확인 |
| 기록 읽기 | 로컬 기록 또는 제공된 export | 앱 읽기 도구가 있으면 우선, 없으면 로컬 기록 또는 export |

경로 후보는 모두 검사할 수 있지만 동일 스킬을 여러 검색 경로에 중복 설치하지 않는다. 설치 위치와 원본을 기록하고 복사본 업데이트 시 해시로 동기화를 확인한다. 링크 사용 여부는 실제 OS·권한·로더 지원을 확인한 뒤 선택한다.

## 훅 후보의 필수 확인

제품별로 설치 버전/표면, 이벤트 지원, 입력 필드, matcher, 출력과 종료 코드 의미, timeout, 실행 셸과 cwd, 신뢰/권한 범위를 확인한다. 같은 이름의 이벤트가 같은 차단 능력을 보장하지 않는다. 한 제품에서 지원되지 않으면 스킬 단계·프로젝트 검증 명령·CI 등 가능한 대안을 제시한다.

훅에 대화 전체 분석을 넣지 않는다. 작은 기계적 검사만 맡기고 전체 진단은 사용자가 호출하거나 별도로 요청한 주기 실행으로 수행한다. 훅이 로그를 다시 쓰며 자신을 반복 호출하지 않도록 확인한다. 보안 차단 검사의 실패 허용 여부는 편의성 검사와 구분해 결정한다.

적용 시 기존 설정을 덮어쓰지 말고 해당 키만 병합한다. 백업을 만들고 diff를 검토한다. 구조를 파싱하는 검사뿐 아니라 정상 입력·실제 차단 입력·잘못된 입력에서 종료/출력을 확인한다. 가능한 경우 실제 해당 클라이언트에서 이벤트 실행을 확인하며, 못 했으면 미검증으로 보고한다. 전역 훅은 작은 범위에서 먼저 검증한다.

## 공식 확인 경로

2026-11-16에 확인한 출발점이며 실행 시 바뀔 수 있다. 특정 이벤트·필드를 제안할 때 해당 절을 다시 확인한다. 인터넷을 사용할 수 없으면 로컬 문서/스키마 근거를 밝히고 불명확한 설정은 실행용으로 제시하지 않는다.

- [Claude Code skills](https://code.claude.com/docs/en/skills)
- [Claude Code hooks](https://code.claude.com/docs/en/hooks)
- [Codex skills](https://learn.chatgpt.com/docs/build-skills)
- [Codex advanced configuration](https://learn.chatgpt.com/docs/config-file/config-advanced)

## 완료 판정

스킬 포맷 검증과 파일 동일성 확인은 로딩/실행 검증을 대신하지 않는다. 보고에서는 설치 완료, 포맷 검증, 실제 클라이언트 발동 확인, 진단 실행 여부를 나눠 말한다. 적용되지 않은 초안을 완료된 개선으로 세지 않는다.
