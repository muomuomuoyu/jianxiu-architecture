"""Seed a new working folder for selected buildings only. Creates no artistic changes."""
from pathlib import Path
import argparse, json, shutil, sys, re
from verify import BASE,sha,at,check
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('version',help='new revision, e.g. R04')
p.add_argument('codes',nargs='+',help='e.g. 015 016')
args=p.parse_args()
if not re.fullmatch(r'R[0-9]{2,3}',args.version) or int(args.version[1:])<4:sys.exit('Expected R04 or later.')
r=BASE/'新版本开发'/'主要建筑重构_R03'
target=r.parent/('主要建筑重构_'+args.version)
if target.exists() or not target.resolve().is_relative_to(BASE):sys.exit('Refusing to overwrite an existing folder.')
m=json.loads((BASE/'manifest.json').read_text(encoding='utf-8'))
rows={at(e['path']):e for e in m['files']}
plan={}
for code in sorted(set(args.codes)):
    if not re.fullmatch('[0-9]{3}',code):sys.exit('Expected a three-digit code.')
    meta=r/'过程'/(code+'_回读.json')
    if meta not in rows or not check(rows[meta]):sys.exit('Unknown or invalid record: '+code)
    data=json.loads(meta.read_text(encoding='utf-8'))
    plan[r/data['file']]=target/data['file'].replace('R03.blend',args.version+'.blend')
    for lib in data['deps']:plan[r/'构件库'/lib]=target/'构件库'/lib
    for name in (code+'_镜位.json',code+'_回读.json'):plan[r/'过程'/name]=target/'R03对照'/name
    for view in ('整栋','近景'):
        name=code+'_'+view+'_R03.png'
        plan[r/'校样'/name]=target/'R03对照'/name
for src,dst in plan.items():
    if src not in rows or not check(rows[src]):sys.exit('Missing or changed input: '+str(src))
    if not dst.resolve().is_relative_to(target.resolve()):sys.exit('Invalid output path.')
size=sum(src.stat().st_size for src in plan)
if shutil.disk_usage(r.parent).free<size+512*1024**2:sys.exit('Not enough workspace space.')
target.mkdir()
for src,dst in plan.items():
    dst.parent.mkdir(exist_ok=True,parents=True)
    with src.open('rb') as i,dst.open('xb') as o:shutil.copyfileobj(i,o,2**20)
    if sha(dst)!=rows[src]['sha256']:sys.exit('Copy mismatch: '+str(dst))
print('SEEDED',target,'copied inputs only; scene metadata still identifies R03. Update it after real edits.')
