"""실행 지표 계산·이전 실행과 비교. 사용: python metrics.py <실행폴더> [--prev <이전 실행폴더>] [--baseline]
--baseline: 선별 지시서가 바뀌어 이전과 비교할 수 없을 때, 이번 값을 새 기준값으로 삼는다.
입력: <실행폴더>/batches/batch_NN.findings.md 의 '- 종류:' 줄, batch_NN.hashes.json(검토한 사람 발화 수).
출력: <실행폴더>/metrics.json, 화면에 사람 발화 100개당 비율과 이전 실행 대비 변화.
--prev가 없으면 같은 상위 폴더에서 이 실행보다 이름이 앞서는 마지막 metrics.json을 찾는다.
주의: 건수는 1차 선별(Haiku 등) 태그 수(중복 포함)이고 독립 사건 수가 아니다."""
import json, sys, re
from pathlib import Path
from common import run_dir

CATS = ['의도오해', '미검증완료', '반복설명', '인수인계', '재확인', '장황', '범위이탈', '반복실패',
        '보안·개인정보', '중대손실', '사용자손품', '지침·스킬·훅', '환경·도구', '성공사례']
GOAL = ['미검증완료', '범위이탈', '인수인계']   # 목표 1: 기준값 대비 절반

def compute(run):
    b = run / 'batches'
    found = sorted(b.glob('batch_*.findings.md'))
    if not found: sys.exit(f'{b}에 *.findings.md가 없음 (1차 선별 전)')
    counts = dict.fromkeys(CATS, 0); other = 0; humans = 0; subtle = 0
    for f in found:
        hs = f.with_name(f.name.replace('.findings.md', '.hashes.json'))
        if hs.exists(): humans += len(json.loads(hs.read_text(encoding='utf-8')))
        for line in f.read_text(encoding='utf-8').splitlines():
            if line.replace(' ', '').startswith('-미묘:예'): subtle += 1
            if not line.startswith('- 종류:'): continue
            tags = re.sub(r'\([^)]*\)', '', line[len('- 종류:'):])
            hit = False
            for c in CATS:
                if c in tags or (c == '보안·개인정보' and '보안' in tags):
                    counts[c] += 1; hit = True
            if not hit: other += 1
    counts['기타'] = other
    per100 = {k: round(v * 100 / humans, 2) if humans else None for k, v in counts.items()}
    return dict(run=run.name, batches=len(found), human_messages=humans, counts=counts, per100=per100, subtle=subtle,
                note='태그 수(중복 포함), 독립 사건 수 아님')

def find_prev(run):
    cands = sorted(p for p in run.parent.iterdir() if p.is_dir() and p.name < run.name and (p / 'metrics.json').exists())
    return cands[-1] if cands else None

def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    run = run_dir(sys.argv[1])
    m = compute(run)
    prev = Path(sys.argv[sys.argv.index('--prev') + 1]) if '--prev' in sys.argv else find_prev(run)
    if '--baseline' in sys.argv: prev = None   # 판정 기준(지시서)이 바뀐 실행: 이번 값을 새 기준값으로
    if prev:
        p = json.loads((prev / 'metrics.json').read_text(encoding='utf-8'))
        m['prev_run'] = p['run']
        m['change_per100'] = {k: (round(m['per100'][k] - p['per100'][k], 2) if m['per100'].get(k) is not None and p['per100'].get(k) is not None else None) for k in m['per100']}
        base = p.get('baseline_per100', p['per100'])
    else:
        base = m['per100']
    m['baseline_per100'] = base
    m['goal'] = {k: dict(baseline=base.get(k), target=round(base[k] / 2, 2) if base.get(k) else None, now=m['per100'][k],
                         met=(m['per100'][k] <= base[k] / 2) if base.get(k) else None) for k in GOAL}
    (run / 'metrics.json').write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"실행 {m['run']} | 사람 발화 {m['human_messages']} | 배치 {m['batches']}" + (f" | 이전 {m['prev_run']}" if prev else ' | 이전 없음(이번이 기준값)'))
    print('종류            건수  100개당  이전대비')
    for k, v in m['counts'].items():
        ch = m.get('change_per100', {}).get(k)
        print(f"{k:<14}{v:>5}  {m['per100'][k]:>6}  {'' if ch is None else f'{ch:+}'}")
    print('목표(기준값의 절반 이하):', ', '.join(f"{k} {g['now']}/{g['target']} {'달성' if g['met'] else '미달'}" for k, g in m['goal'].items()))

if __name__ == '__main__':
    main()
