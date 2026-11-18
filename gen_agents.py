import re
from pathlib import Path
H=Path.home()
src=(H/'.claude/CLAUDE.md').read_text(encoding='utf-8')
old=(H/'.codex/AGENTS.md').read_text(encoding='utf-8')
def section(text,title):
    m=re.search(r'^## '+re.escape(title)+r'.*?(?=^#{1,2} |\Z)',text,re.S|re.M);return m.group(0) if m else None
t=src
# 1) Codex 전용 내용 유지: 보안 도구 섹션은 기존 AGENTS.md 것을 쓴다
t=t.replace(section(src,'설치된 보안 도구'),section(old,'설치된 보안 도구'))
# 2) Codex 사본이 있는 스킬은 ~/.agents/skills 경로
for s in ['phm-harness','phm-delegate','phm-yt-analyze']:
    t=t.replace(f'~/.claude/skills/{s}/',f'~/.agents/skills/{s}/')
t=t.replace('짧은 프로젝트 CLAUDE.md','짧은 프로젝트 AGENTS.md(같은 뜻의 CLAUDE.md도 함께)')
# 3) Codex에 없는 도구 표현 보완
t=t.replace('처음부터 `run_in_background`로 띄우고','처음부터 `run_in_background`로 띄우고(Codex처럼 그 기능이 없으면 셸을 막지 않는 별도 프로세스로 띄우거나 포그라운드로 기다리고)')
t=t.replace('## 터널 (2026-11-13)\n\n「터널 열어」「링크 달라」 등 외부 공개 요청은 **먼저 Skill 도구로 `phm-tunnel` 스킬을 불러**',
            '## 터널 (2026-11-13)\n\n「터널 열어」「링크 달라」 등 외부 공개 요청은 **먼저 `phm-tunnel` 스킬(`~/.agents/skills/phm-tunnel/SKILL.md`)을 읽고**')
t=re.sub(r'먼저 Skill 도구로 `(phm-[a-z-]+)` 스킬을 불러',lambda m:f'먼저 `{m.group(1)}` 스킬(`~/.agents/skills/{m.group(1)}/SKILL.md`)을 읽어',t)
hdr='<!-- 이 파일은 ~/.claude/CLAUDE.md를 원본으로 Codex용 경로만 바꾼 사본이다(2026-11-17). 고칠 때는 양쪽을 함께 고치고 sync_check.py로 확인. -->\n'
(H/'.codex/AGENTS.md').write_text(hdr+t,encoding='utf-8')
print(len(t))
