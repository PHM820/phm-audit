"""사람 발화 추출 → 세션 단위 배치. 공용 장부(ledger)로 이미 본 메시지는 뺀다.
사용: python extract.py <실행폴더> [--all] [--exclude <경로 일부> ...]   -> <실행폴더>/batches/batch_NN.md + plan.json
      python extract.py <실행폴더> mark NN                               -> batch NN을 읽음 처리로 장부에 기록
  --all      장부 무시하고 전체 다시 추출(전체 재검토용)
  --exclude  빼고 싶은 세션(경로 일부, 예: 진단 세션 자신의 id)
배치 규칙: 세션은 자르지 않는다(BUDGET 초과 세션만 부분으로 나누고 plan.json에 chain으로 표시).
같은 프로젝트(cwd) 세션은 시간 순서로 이어 붙인다. 모든 사람 발화에 직전 AI 답 끝 CTX자와 시간 간격을 붙인다.
장부: <실행폴더>/../ledger.json (실행 폴더들이 공유). 다른 실행 폴더는 건드리지 않는다.
"""
import json, glob, re, sys, collections, datetime
from pathlib import Path
from common import human, red, text_of, run_dir
if len(sys.argv) < 2: sys.exit(__doc__)
HERE = run_dir(sys.argv[1])
LEDGER = HERE.parent / 'ledger.json'
RUN = HERE.name
CAP = 800; CTX = 300; BUDGET = 100000
SIG = re.compile(r'다시|아니|왜|안 ?돼|안 ?되|틀렸|잘못|말고|여전히|아직도|또 |버그|에러|오류|실패|이상해|멈|중복|헷갈|어려|길어|짧게|쉽게|하지 ?마|말했|했잖|이미|그대로|안 ?보|안 ?나|못 ?하|되돌|취소|원래|됐어|맞아\?|확인했')

def load_ledger():
    return json.loads(LEDGER.read_text(encoding='utf-8')) if LEDGER.exists() else {'version': 1, 'reviewed': {}, 'excluded_paths': []}

def ts_of(s):
    try: return datetime.datetime.fromisoformat((s or '').replace('Z', '+00:00'))
    except Exception: return None

def gap(a, b):
    ta, tb = ts_of(a), ts_of(b)
    if not ta or not tb: return ''
    m = int((tb - ta).total_seconds() // 60)
    return '' if m < 10 else (f' ⏱+{m}분' if m < 120 else f' ⏱+{m // 60}시간')

def build():
    args = sys.argv[2:]
    L = load_ledger(); done = {} if '--all' in args else L['reviewed']
    excl = set(L.get('excluded_paths', [])) | {args[i + 1] for i, a in enumerate(args) if a == '--exclude'}
    seen = set(); sessions = []
    big = collections.defaultdict(list)
    bp = HERE / 'big_user_texts.json'
    if bp.exists():
        for b in json.loads(bp.read_text(encoding='utf-8')): big[b['path']].append(b)
    for p in sorted(glob.glob(str(HERE / 'indexes' / '*.json'))):
        x = json.loads(Path(p).read_text(encoding='utf-8'))
        if x.get('subagent') or any(e in x['path'] for e in excl) or not Path(x['path']).exists(): continue
        rows = []; last_asst = ''; last_ts = None
        with open(x['path'], 'rb') as f:
            for m in x['messages']:
                f.seek(m['offset']); d = json.loads(f.read(m['length']))
                if m['role'] == 'assistant':
                    last_asst = text_of(d, x['platform']); last_ts = m['timestamp']; continue
                if m['hash'] in seen or m['hash'] in done or d.get('isMeta') or d.get('isCompactSummary'): continue
                seen.add(m['hash'])
                h = human(text_of(d, x['platform']))
                if not h: continue
                g = gap(last_ts, m['timestamp']); last_ts = m['timestamp']
                rows.append(dict(h=m['hash'], ts=(m['timestamp'] or '')[:16], line=m['line'], gap=g,
                                 flag=bool(SIG.search(h[:CAP])),
                                 text=red(h[:CAP]) + (' …(+%d자)' % (len(h) - CAP) if len(h) > CAP else ''),
                                 ctx=red(last_asst[-CTX:].replace('\n', ' ')) if last_asst else ''))
                last_asst = ''
        for b in big.get(x['path'], []):
            hh = 'big:%s:%s' % (x['session_id'], b['line'])
            if hh in done: continue
            rows.append(dict(h=hh, ts=(b['ts'] or '')[:16], line=b['line'], gap='', flag=bool(SIG.search(b['text'][:CAP])),
                             text=red(b['text'][:CAP]) + ' [이미지 첨부]', ctx=''))
        if rows:
            rows.sort(key=lambda r: r['ts'])
            sessions.append(dict(idx=Path(p).stem, plat=x['platform'], sid=x['session_id'], cwd=x['cwd'] or '', first=rows[0]['ts'], rows=rows))
    sessions.sort(key=lambda s: (s['cwd'].lower(), s['first']))   # 같은 프로젝트 이야기를 이어서
    out = HERE / 'batches'; out.mkdir(exist_ok=True)
    if list(out.glob('batch_*.findings.md')): sys.exit('이 실행 폴더에 이미 1차 선별 결과가 있음. 새 실행 폴더를 쓸 것.')
    for old in out.glob('batch_*'): old.unlink()

    def render(r):
        blk = f"- ({r['_idx']}:L{r['line']} {r['ts']}{r['gap']}){' ⚑' if r['flag'] else ''} {r['text']}"
        if r['ctx']: blk = f"  ↳ 직전 AI 끝: {r['ctx']}\n" + blk
        return blk
    plan = []; n = 0; buf = []; hashes = []; size = 0; meta = []

    def flush(chain=None):
        nonlocal n, buf, hashes, size, meta
        if not buf: return
        (out / f'batch_{n:02d}.md').write_text('\n'.join(buf), encoding='utf-8')
        (out / f'batch_{n:02d}.hashes.json').write_text(json.dumps(hashes), encoding='utf-8')
        plan.append(dict(batch=n, chars=size, messages=len(hashes), sessions=meta, chain=chain))
        n += 1; buf = []; hashes = []; size = 0; meta = []
    total = 0
    for s in sessions:
        for r in s['rows']: r['_idx'] = s['idx']
        blocks = [render(r) for r in s['rows']]
        ssize = sum(len(b) for b in blocks)
        head = f"\n## [{s['idx']}] {s['plat']} {s['sid']} | {s['cwd']} | 시작 {s['first']}\n"
        if ssize > BUDGET:            # 큰 세션: 앞 배치를 닫고 부분으로 나눠 사슬로 처리
            flush()
            parts = []; cur = []; cs = 0
            for r, b in zip(s['rows'], blocks):
                if cs + len(b) > BUDGET and cur: parts.append(cur); cur = []; cs = 0
                cur.append((r, b)); cs += len(b)
            parts.append(cur)
            for i, part in enumerate(parts, 1):
                buf.append(head.rstrip() + f' (부분 {i}/{len(parts)})\n'); size += len(head)
                for r, b in part:
                    buf.append(b); hashes.append(dict(h=r['h'], s=s['sid'])); size += len(b); total += 1
                meta = [dict(idx=s['idx'], cwd=s['cwd'], first=s['first'])]
                flush(chain=dict(session=s['idx'], part=i, of=len(parts)))
            continue
        if size + ssize > BUDGET: flush()
        buf.append(head); size += len(head); meta.append(dict(idx=s['idx'], cwd=s['cwd'], first=s['first']))
        for r, b in zip(s['rows'], blocks):
            buf.append(b); hashes.append(dict(h=r['h'], s=s['sid'])); size += len(b); total += 1
    flush()
    (out / 'plan.json').write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding='utf-8')
    print('messages', total, 'sessions', len(sessions), 'batches', n, 'chains', sum(1 for p in plan if p['chain']), 'ledger_reviewed', len(L['reviewed']))

def mark(nn):
    L = load_ledger(); hs = json.loads((HERE / 'batches' / f'batch_{int(nn):02d}.hashes.json').read_text(encoding='utf-8'))
    for r in hs: L['reviewed'][r['h']] = dict(run=RUN, s=r['s'])
    LEDGER.write_text(json.dumps(L, ensure_ascii=False), encoding='utf-8'); print('marked', len(hs), 'total', len(L['reviewed']))

if __name__ == '__main__':
    mark(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[2] == 'mark' else build()
