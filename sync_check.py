"""Claude/Codex 지침·스킬 동기화 점검 (읽기 전용, 아무것도 고치지 않음).

사용: python sync_check.py [--projects "<프로젝트 폴더>"]
종료 코드: 0 = 차이 없음, 1 = 확인할 차이 있음.
점검:
  1. 전역 지침 ## 섹션 제목 차이 (CLAUDE.md vs AGENTS.md)
  2. 한쪽에만 있는 스킬, .md 크기 차이 20% 초과 스킬
  3. Codex 쪽 문서(AGENTS.md, ~/.agents/skills, 프로젝트 AGENTS.md)가 가리키는 없는 경로
  4. 프로젝트: CLAUDE.md만 있고 AGENTS.md 없음
의도된 차이는 IGNORE_SECTIONS / IGNORE_SKILLS에 적는다.
"""
import re, sys
from pathlib import Path

H = Path.home()
CLAUDE_MD, AGENTS_MD = H / '.claude/CLAUDE.md', H / '.codex/AGENTS.md'
CS, AS = H / '.claude/skills', H / '.agents/skills'
IGNORE_SECTIONS = set()   # 예: {'코덱스 모드'}
IGNORE_SKILLS = set()
# 크기 차이가 의도된 스킬: 이유
IGNORE_SIZE = {'phm-delegate': 'Claude 쪽에만 Codex 작업자 엔진(10장)과 실행 스크립트가 있음'}
PATH_RE = re.compile(r'`((?:~|\.Codex|\.claude|\.codex|\.agents|Desktop)/[^`\s*<>]+)`')
issues = []

def sections(p):
    return {re.sub(r'\s*\(.*\)\s*$', '', l[3:]).strip()
            for l in p.read_text(encoding='utf-8').splitlines() if l.startswith('## ')}

def md_size(d):
    return sum(f.stat().st_size for f in d.rglob('*.md'))

def resolve(ref, base):
    if ref.startswith('~/'): return H / ref[2:]
    if ref.startswith('Desktop/'): return H / ref
    return base / ref

def check_paths(doc, base, project=False):
    try: text = doc.read_text(encoding='utf-8')
    except Exception: return
    if re.search(r'\.Codex[/\\]', text) and not (project and (base / '.Codex').exists()):
        issues.append(f'[잘못된 이름] {doc}: `.Codex` (실제 폴더는 .claude 또는 .codex)')
    for ref in sorted(set(PATH_RE.findall(text))):
        ref = ref.rstrip('.,);:')
        if '{' in ref or '$' in ref or '...' in ref or '…' in ref: continue
        if not project and not ref.startswith(('~/', 'Desktop/')): continue  # 전역 문서의 프로젝트 상대 경로는 일반 규칙이라 건너뜀
        if not resolve(ref, base).exists():
            issues.append(f'[없는 경로] {doc}: `{ref}`')

# 1
a, b = sections(CLAUDE_MD), sections(AGENTS_MD)
for s in sorted((a - b) - IGNORE_SECTIONS): issues.append(f'[섹션] AGENTS.md에 없음: {s}')
for s in sorted((b - a) - IGNORE_SECTIONS): issues.append(f'[섹션] CLAUDE.md에 없음: {s}')
# 2
cn = {d.name for d in CS.iterdir() if d.is_dir()}; an = {d.name for d in AS.iterdir() if d.is_dir()}
for s in sorted((cn - an) - IGNORE_SKILLS): issues.append(f'[스킬] Codex에 없음: {s}')
for s in sorted((an - cn) - IGNORE_SKILLS): issues.append(f'[스킬] Claude에 없음: {s}')
for s in sorted((cn & an) - IGNORE_SKILLS):
    x, y = md_size(CS / s), md_size(AS / s)
    if s in IGNORE_SIZE: continue
    if max(x, y) and abs(x - y) / max(x, y) > 0.2:
        issues.append(f'[스킬 크기] {s}: Claude {x}B / Codex {y}B')
# 3
check_paths(AGENTS_MD, H)
for f in AS.rglob('*.md'): check_paths(f, H)
# 4 + 프로젝트 AGENTS.md 경로
root = Path(sys.argv[sys.argv.index('--projects') + 1]) if '--projects' in sys.argv else H / 'Desktop/Claude code'
for d in sorted(p for p in root.iterdir() if p.is_dir()):
    if (d / 'CLAUDE.md').exists() and not (d / 'AGENTS.md').exists():
        issues.append(f'[프로젝트] AGENTS.md 없음: {d.name}')
    if (d / 'AGENTS.md').exists(): check_paths(d / 'AGENTS.md', d, project=True)

print('\n'.join(issues) if issues else '차이 없음')
print(f'\n총 {len(issues)}건')
sys.exit(1 if issues else 0)
