"""감사 도구 공용 함수. 실행 폴더(run)는 workflow-audit-reports/<실행이름>/, 장부는 그 부모의 ledger.json."""
import re, sys
from pathlib import Path
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
INJ = re.compile(r'<(system-reminder|command-message|command-name|command-args|local-command-stdout|local-command-caveat|task-notification|user-prompt-submit-hook|environment_context|user_instructions|permissions instructions|turn_aborted)[^>]*>.*?</\1>', re.S)
SKIP_START = ('This session is being continued', 'Base directory for this skill', '# AGENTS.md', '<INSTRUCTIONS>', 'Caveat:',
              # Codex: 사람 발화가 아닌 것 (관리자 지시서, 자동 승인 검토, 앱 이벤트)
              'The following is the Codex agent history', '[이어서 작업 #', '<external_codex_apps')
def human(text):
    """주입 블록을 빼고 사람이 쓴 부분만. 사람 발화가 아니면 ''."""
    t = INJ.sub('', text).strip()
    if t.startswith(SKIP_START): return ''
    if t.startswith('너는 ') and len(t) > 1000: return ''   # 워커 지시서 첫 줄 "너는 '<프로젝트>' ..."
    return t
SECRET = [(re.compile(r'(?i)(?:sk-[a-z0-9_-]{15,}|AIza[a-z0-9_-]{25,}|gh[pousr]_[a-z0-9]{20,}|Bearer\s+[a-z0-9_.-]{15,})'), '[SECRET]'),
          (re.compile(r'(?im)((?:api[_-]?key|access[_-]?token|password|secret)\s*[=:]\s*)[^\s,;]+'), r'\1[REDACTED]')]
def red(t):
    for r, s in SECRET: t = r.sub(s, t)
    return t
def text_of(d, plat):
    pl = d.get('message') if plat == 'claude' else d.get('payload')
    c = (pl or {}).get('content', [])
    return c if isinstance(c, str) else '\n'.join(b.get('text', '') for b in c if isinstance(b, dict) and b.get('type') in ('text', 'input_text', 'output_text'))
def run_dir(arg):
    p = Path(arg).resolve(); p.mkdir(parents=True, exist_ok=True); return p
