"""기록 목록·메시지 위치 색인. 사용: python index_records.py <실행폴더>
결과: <실행폴더>/indexes/NNNN.json, inventory.json. coverage.md·findings.md·report.md는 건드리지 않는다."""
import sys,json,datetime,collections,hashlib
from pathlib import Path
from common import run_dir
if len(sys.argv)<2: sys.exit(__doc__)
out=run_dir(sys.argv[1])
roots=[('claude',Path.home()/'.claude/projects'),('codex',Path.home()/'.codex/sessions'),('codex-archive',Path.home()/'.codex/archived_sessions')]
cutoff=datetime.datetime.now(datetime.timezone.utc).isoformat()
items=[];errors=[]
(out/'indexes').mkdir(exist_ok=True)
for platform,root in roots:
 for p in sorted(root.rglob('*.jsonl')):
  stat=p.stat();item=dict(platform=platform,path=str(p),size=stat.st_size,mtime=stat.st_mtime,session_id=None,cwd=None,first=None,last=None,lines=0,messages=[],types={},status='unreviewed',reviewed_messages=0,subagent=('subagents' in p.parts))
  types=collections.Counter();seen=set()
  with p.open('rb') as f:
   while f.tell()<stat.st_size:
    offset=f.tell();line=f.readline(512*1024);item['lines']+=1
    if not line.endswith(b'\n') and len(line)==512*1024:
     skipped=len(line)
     while not line.endswith(b'\n'):
      line=f.readline(512*1024);skipped+=len(line)
      if not line:break
     errors.append(dict(path=str(p),line=item['lines'],offset=offset,length=skipped,error='oversized record; pending streaming inspection'))
     continue
    if not line:break
    try:d=json.loads(line)
    except Exception as e:errors.append(dict(path=str(p),line=item['lines'],error=type(e).__name__));continue
    typ=d.get('type','');types[typ]+=1
    ts=d.get('timestamp');item['first']=item['first'] or ts
    if ts:item['last']=ts
    item['cwd']=item['cwd'] or d.get('cwd');item['session_id']=item['session_id'] or d.get('sessionId')
    role=None;content=None;mid=None;channel=None
    if platform=='claude' and typ in ('user','assistant'):
     m=d.get('message',{});role=m.get('role',typ);content=m.get('content',[]);mid=d.get('uuid')
    if platform.startswith('codex'):
     pl=d.get('payload',{})
     if typ=='session_meta':
      item['session_id']=pl.get('session_id') or pl.get('id');item['cwd']=pl.get('cwd');item['source']=pl.get('source');item['thread_source']=pl.get('thread_source')
     if typ=='response_item' and pl.get('type')=='message' and pl.get('role') in ('user','assistant'):
      role=pl['role'];content=pl.get('content',[]);mid=pl.get('id');channel=pl.get('channel')
    if role:
     text=content if isinstance(content,str) else '\n'.join(x.get('text','') for x in content if isinstance(x,dict) and x.get('type') in ('text','input_text','output_text'))
     if not text:continue
     if mid and mid in seen:continue
     if mid:seen.add(mid)
     item['messages'].append(dict(line=item['lines'],offset=offset,length=len(line),role=role,chars=len(text),timestamp=ts,channel=channel,hash=hashlib.sha256(text.encode()).hexdigest()))
  item['types']=dict(types)
  item['message_count']=len(item['messages']);item['char_count']=sum(m['chars'] for m in item['messages'])
  item['index_file']=str(out/'indexes'/f'{len(items):04d}.json')
  Path(item['index_file']).write_text(json.dumps(item,ensure_ascii=False),encoding='utf-8')
  del item['messages']
  items.append(item)
  print('indexed',len(items),p.name,item['message_count'],flush=True)
summary={}
for platform,_ in roots:
 rows=[x for x in items if x['platform']==platform]
 summary[platform]=dict(files=len(rows),bytes=sum(x['size'] for x in rows),messages=sum(x['message_count'] for x in rows),chars=sum(x['char_count'] for x in rows),subagent_files=sum(x['subagent'] for x in rows))
(out/'inventory.json').write_text(json.dumps(dict(cutoff=cutoff,summary=summary,errors=errors,files=items),ensure_ascii=False,indent=2),encoding='utf-8')
print('files',len(items),'errors',len(errors),'->',out)
