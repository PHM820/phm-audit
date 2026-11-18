"""문제 지점 주변 원문 보기. 사용: python context.py <실행폴더> <index번호> <line> [--before 3] [--after 3] [--cap 700]
index번호: 배치에 적힌 [0674] 같은 4자리. line: L 뒤 숫자."""
import json,argparse,re
from pathlib import Path
from common import red,text_of,human
ap=argparse.ArgumentParser();ap.add_argument('run');ap.add_argument('idx');ap.add_argument('line',type=int)
ap.add_argument('--before',type=int,default=3);ap.add_argument('--after',type=int,default=3);ap.add_argument('--cap',type=int,default=700)
a=ap.parse_args();HERE=Path(a.run)
x=json.loads((HERE/'indexes'/f'{int(a.idx):04d}.json').read_text(encoding='utf-8'))
ms=x['messages'];pos=min(range(len(ms)),key=lambda i:abs(ms[i]['line']-a.line))
with open(x['path'],'rb') as f:
    for i in range(max(0,pos-a.before),min(len(ms),pos+a.after+1)):
        m=ms[i];f.seek(m['offset']);d=json.loads(f.read(m['length']))
        t=text_of(d,x['platform']);t=human(t) if m['role']=='user' else t
        if not t:continue
        mark='>>>' if i==pos else '   '
        print(f"{mark}[{m['role']} L{m['line']} {(m['timestamp'] or '')[:16]}] {red(t[:a.cap])}{' …' if len(t)>a.cap else ''}\n")
