from pathlib import Path
import json,shutil,hashlib
P=Path(__file__).parent.resolve()
O=P.parent
V=O.with_name(O.name[:-2]+'13')
def read(f):return json.loads(f.read_text('utf8'))
def sha(f):
 with f.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
(O/'校样').mkdir(exist_ok=True)
prior=read(V/'过程'/'总核验.json')
for k in ('001','104'):
 src=next(V.glob(k+' *V13.blend'))
 assert sha(src)==prior['models'][k]['new']==read(V/'过程'/(k+'回读.json'))['sha']
 assert sha(V/'过程'/'拍摄.py')==sha(P/'拍摄.py')
 assert sha(V/'过程'/'补间机位.py')==sha(P/'补间机位.py')
 for label in ('弧口','斜面','斗栱','檐下','补间','接点','回落')+(('端头','侧影') if k=='104' else ()):
  name=k+'_'+label
  photo=V/'校样'/(name+'_V13.png')
  rec=photo.with_suffix('.json')
  j=read(rec)
  assert j==(prior['macros'][k][1] if label=='接点' else prior['targets'][name][-1] if name in prior['targets'] else prior['views'][name]['images'][-1]) and j['image']==sha(photo) and j['source']==prior['models'][k]['new']
  assert j['script']==sha(V/'过程'/('侧影.py' if label=='侧影' else '接点近拍.py' if label in ('接点','端头','回落') else '侧拍.py' if label=='补间' else '组拍.py'))
  for f in (photo,rec):
   dst=O/'校样'/f.name
   if dst.exists():assert sha(dst)==sha(f)
   else:shutil.copyfile(f,dst)
   assert sha(dst)==sha(f)
  print('READY',name,j['config']['lens'],j.get('env',{}).get('meshes',1),flush=True)
