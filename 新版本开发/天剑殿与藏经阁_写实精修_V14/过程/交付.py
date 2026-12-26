from pathlib import Path
import json,sys,hashlib
from PIL import Image,ImageChops,ImageStat
P=Path(__file__).parent.resolve()
O=P.parent
V=O.with_name(O.name[:-2]+'13')
U=O.with_name(O.name[:-2]+'03')
def rd(p):return json.loads(Path(p).read_text('utf8'))
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
gallery=dict(models={},shots=[],inner={})
checks={};models={};records={};history={};trends={}
labels={
 "001_斜面": "看朱漆木口的横纹怎样转入斜面，再看亮边内侧是否还有成片的孔眼黑点。",
 "001_弧口": "沿青黛栱木右端的亮边往下看，观察直段转入弧段时的折线。小台肩保留。",
 "001_斗栱": "看中景里青黛栱底的弧线、斜棱亮线以及相邻素榉斗块的接触。",
 "001_檐下": "退到檐下对照整排栱臂，检查是否改变了形制和原有配色。",
 "001_补间": "看青黛栱木左端弧线和窄倒角的亮边。按 E 定位，按住空格查看 V13。",
 "104_斜面": "看朱漆栱头沿窄棱向下转入弧面的位置。保留 V11 的端面封漆，检查年轮有没有重新显得突兀。",
 "104_弧口": "沿左端青黛栱木的斜棱看高光接续，再看背光面的弧底轮廓。",
 "104_斗栱": "留意中景里青黛栱臂端部与弧底交界处，检查木口和上方斗块有没有错位。",
 "104_檐下": "对照牌匾两旁的斗栱，观察整排木口的质感与明暗关系。",
 "104_补间": "看第三层檐下青黛栱木的左侧。按 E 定位，查看斜棱在直段和圆弧间的过渡。"
}
previous=rd(V/'过程'/'总核验.json')
for k in ('001','104'):
 r=rd(P/(k+'回读.json'))
 assert r['reopened'] and sha(r['source'])==r['sourceHash']==previous['models'][k]['new'] and sha(r['target'])==r['sha']
 assert r['scripts'] and all(Path(f).name==f and sha(P/f)==digest for f,digest in r['scripts'].items())
 assert Path(r['target']).parent.resolve()==O and Path(r['source']).parent.resolve()==V
 records[k]=r
 ref=rd(V/'过程'/(k+'回读.json'))
 history[k]=ref
 a=r['audit'];old=ref['audit']
 assert a['pieces']==a['attempted']==(924 if k=='001' else 927)
 assert a['joins']==(9562 if k=='001' else 9188)
 assert a['risenMeshes']==a['restoredMeshes']==(11 if k=='001' else 6)
 assert a['risen']==a['restored'] and a['lipPeakUpMeshes']==a['peakTurnUpMeshes']==a['bevelRmsUpMeshes']==0
 a['worse13']=sum(row['worse13']*row['objects'] for row in r['arc']['meshes'].values())
 assert a['worse13']==a['worse12']==a['worse11']==a['aboveV10']==a['excessExact']==0
 assert a['meanJoinAfterDeg']<=a['meanJoinBeforeDeg']<a['meanJoinV10Deg']
 assert a['peakMM']<=1.6 and a['minCosine']>=.962 and a['minAreaRatio']>=.708 and a['slopedMin']>=.51
 assert set(r['arc']['meshes'])==set(ref['arc']['meshes'])
 assert a['meshes']==len(r['arc']['meshes'])
 counted=better=0
 for key,item in r['arc']['meshes'].items():
  origin=ref['arc']['meshes'][key]
  assert item['source']==origin['sha'] and item['objects']==origin['objects'] and item['finish']==origin['finish']
  assert (item['source']!=item['sha'])==bool(item['moved'])
  for m in ['lipPeak','turnDiffRms','lipDiffRms']:
   assert item[m+'V12Deg']==origin[m+'BeforeDeg']
  assert item['lipPeakV11Deg']==origin['lipPeakV11Deg']
  assert item['cumulativeArea']>=.330 and item['cumulativeCosine']>=.885
  assert item['risen']==origin['risen'] and item['restored']==origin['restored']
  for m in ['lipPeak','peakTurn','turnDiffRms','lipDiffRms','bevelRms']:
   if m!='bevelRms':
    assert abs(item[m+'BeforeDeg']-origin[m+'AfterDeg'])<=1e-6,(key,m)
   assert item[m+'AfterDeg']<=item[m+'BeforeDeg'],(key,m)
  assert item['lipPeakAfterDeg']<=min(item['lipPeakV12Deg'],item['lipPeakV11Deg'])
  assert item['joins']==len(item['joinV14'])
  for tag in ('10','11','12','13'):
   assert item['joinV'+tag]==origin['joinV'+tag] and len(item['joinV'+tag])==item['joins']
   assert all(v<=u for u,v in zip(item['joinV'+tag],item['joinV14'])),(key,tag)
  counted+=item['objects']*item['joins']
  better+=item['objects']*item['better13']
 assert counted==a['joins'] and better==a['better13']
 assert a['changedMeshes']==sum(bool(row['moved']) for row in r['arc']['meshes'].values())
 assert a['peakMM']==max(row['peakMM'] for row in r['arc']['meshes'].values())
 trends[k]={}
 for metric in ('turnDiffRms','lipDiffRms','lipPeak'):
  rows=r['arc']['meshes']
  high=[n for n,x in rows.items() if x[metric+'BeforeDeg']>x[metric+'V12Deg']]
  recovered=[n for n in high if rows[n][metric+'AfterDeg']<=rows[n][metric+'V12Deg']]
  trends[k][metric]=dict(priorUp=high,backToV12=recovered,stillAboveV12=[n for n in high if n not in recovered],
    improved=sum(x[metric+'AfterDeg']<x[metric+'BeforeDeg'] for x in rows.values()))
  assert len(high)==old[metric+'UpMeshes']
 assert abs(a['turnDiffRmsBeforeDeg']-old['turnDiffRmsAfterDeg'])<=1e-5
 gallery['inner'][k]=[old['turnDiffRmsBeforeDeg'],old['turnDiffRmsAfterDeg'],a['turnDiffRmsAfterDeg']]
 assert r['sourceNative']==ref['native']==r['native'] and r['audit']['added']==r['audit']['addedFaces']==0
 assert r['native']['counts']['unique_faces']==ref['native']['counts']['unique_faces']+r['audit']['addedFaces']
 assert r['stats']['digest']==ref['stats']['digest']
 assert sorted(set(x['role'] for x in r['material'].values()))==sorted(['退朱','柱漆','青黛','素榉'])
 assert r['frame']==previous['models'][k]['frame']
 assert ('TJ06_76cbcefa72367ad' if k=='001' else 'TJ06_c88a8f1507c957b.037') in r['arc']['meshes']
 for n,g in r['graphs'].items():
  assert g['graph']!=ref['graphs'][n]['graph'] and g['image']==ref['graphs'][n]['image'] and r['material'][n]['changed']
  assert r['material'][n]['endSeal']==(k=='104' and r['material'][n]['role']=='退朱')
 assert a['peakTurnBeforeDeg']>=a['peakTurnAfterDeg'] and a['bevelRmsBeforeDeg']>=a['bevelRmsAfterDeg']
 models[k]=dict(material=r['material'],old=r['sourceHash'],new=r['sha'],checks=r['audit'],frame=r['frame'],packed=r['packed'],graphs=r['graphs'])
 for measure in ['lipPeak','lipDiffRms','turnDiffRms']:
  assert r['audit'][measure+'AfterDeg']<=r['audit'][measure+'BeforeDeg']
 gallery.setdefault('faces',{})[k]=[ref['native']['counts']['unique_faces'],r['native']['counts']['unique_faces']]
 gallery['models'][k]=Path(r['target']).name
 print('MODEL',k,a['changedMeshes'],a['joins'],a['restoredMeshes'],a['lipPeakAfterDeg'],flush=True)
assert len(trends['001']['turnDiffRms']['priorUp'])==19
assert sum(len(t['lipDiffRms']['priorUp']) for t in trends.values())==38
for k in records:
 print('CONTROLS',k,*[(key,len(t['backToV12']),len(t['priorUp'])) for key,t in trends[k].items()])
if '--models' in sys.argv:sys.exit(0)
for name,note in labels.items():
 k,label=name.split('_')
 rows=[];pics=[]
 for ver,model in [('V13','old'),('V14','new')]:
  f=O/'校样'/f'{name}_{ver}.png'
  j=rd(f.with_suffix('.json'))
  proc=V/'过程' if ver=='V13' else P
  assert j['source']==models[k][model] and j['image']==sha(f) and j['light']==sha(U/'过程'/'取景.py') and j['script']==sha(proc/('侧拍.py' if label=='补间' else '组拍.py')) and j['params']==sha(proc/('补间机位.py' if label=='补间' else '拍摄.py')),name
  assert j['config']['device']=='CPU' and j['config']['denoise']=='OPENIMAGEDENOISE'
  c=j['config']
  assert c['lighting']=='neutral' and c['exposure']==0 and c['seed']==104
  assert name in previous['views']
  if name in previous['views']:
   prior=previous['views'][name]['images'][-1]
   assert c==prior['config'] and j['env']==prior['env'] and prior['light']==j['light']
   if ver=='V13':assert j==prior
  with Image.open(f) as im:
   im.load()
   assert (c['w'],c['h'])==im.size and im.mode=='RGB'
   assert all(b-a>26 for a,b in im.getextrema())
   pics.append(im.copy())
  rows.append(j)
 assert rows[0]['config']==rows[1]['config'] and rows[0]['env']==rows[1]['env'] and rows[0]['image']!=rows[1]['image'],name
 diff=ImageChops.difference(*pics)
 change=round(sum(ImageStat.Stat(diff).mean)/3,3)
 assert change>.001
 print('PAIR',name,c['w'],c['h'],change,flush=True)
 checks[name]=dict(images=rows,meanDelta=change)
 gallery['shots'].append(dict(id=k,label=label,lens=c['lens'],w=c['w'],h=c['h'],note=note))
assert len(checks)==10
plates={}
for title in ('17处窄棱实测','窄棱实测'):
 f=O/(title+'.png')
 with Image.open(f) as im:im.verify()
 plates[title]=sha(f)
f=O/'柱漆_同机位.png'
with Image.open(f) as im:
 assert im.size==(1256,944)
 for name,top,x,y in [('001_斗栱',102,386,416),('104_檐下',540,686,444)]:
  for ver,left in [('V13',20),('V14',636)]:
   with Image.open(O/'校样'/f'{name}_{ver}.png') as raw:
    assert ImageChops.difference(raw.crop((x,y,x+600,y+384)).convert('RGB'),im.crop((left,top,left+600,top+384)).convert('RGB')).getbbox() is None
 plates['柱漆']=sha(f)
 print('COLUMN','native pixels match')
f=O/'藏经阁木口_同机位.png'
with Image.open(f) as im:
 assert im.size==(1256,944)
 for label,top,x,y in [('斜面',102,337,425),('斗栱',540,330,218)]:
  for ver,left in [('V13',20),('V14',636)]:
   with Image.open(O/'校样'/f'104_{label}_{ver}.png') as raw:
    assert ImageChops.difference(raw.crop((x,y,x+600,y+384)).convert('RGB'),im.crop((left,top,left+600,top+384)).convert('RGB')).getbbox() is None
 plates['藏经阁木口']=sha(f)
 print('104 END GRAIN','native pixels match')
f=O/'木口_同机位.png'
with Image.open(f) as im:
 assert im.size==(1072,848)
 for k,top,box in [('001',102,(207,0,719,336)),('104',492,(378,471,890,807))]:
  for ver,left in [('V13',20),('V14',540)]:
   with Image.open(O/'校样'/f'{k}_斜面_{ver}.png') as raw:
    assert ImageChops.difference(raw.crop(box).convert('RGB'),im.crop((left,top,left+512,top+336)).convert('RGB')).getbbox() is None
 plates['木口']=sha(f)
 print('END GRAIN','native pixels match')
f=O/'背光_同机位.png'
with Image.open(f) as im:
 assert im.size==(1072,848)
 for k,top,box in [('001',102,(354,233,866,569)),('104',492,(414,219,926,555))]:
  for ver,left in [('V13',20),('V14',540)]:
   with Image.open(O/'校样'/f'{k}_弧口_{ver}.png') as raw:
    assert ImageChops.difference(raw.crop(box).convert('RGB'),im.crop((left,top,left+512,top+336)).convert('RGB')).getbbox() is None
 plates['背光']=sha(f)
 print('GRAIN','native pixels match')
for k in ('001','104'):
 f=O/(k+'木构_同机位.png')
 with Image.open(f) as im:
  assert im.size==(1680,1204)
  for ver,left in [('V13',24),('V14',848)]:
   with Image.open(O/'校样'/f'{k}_弧口_{ver}.png') as raw:
    delta=ImageChops.difference(raw.crop((148,134,956,624) if k=='001' else (376,140,1184,630)).convert('RGB'),im.crop((left,128,left+808,618)).convert('RGB'))
    assert delta.getbbox() is None,(k,ver,'detail',delta.getbbox(),delta.getextrema())
  plates[k]=sha(f)
 print('PLATE',k,'native pixels match')
f=O/'补间_同机位.png'
with Image.open(f) as im:
 assert im.size==(1680,1478)
 for k,top in [('001',128),('104',822)]:
  for ver,left in [('V13',24),('V14',848)]:
   with Image.open(O/'校样'/f'{k}_补间_{ver}.png') as raw:
    diff=ImageChops.difference(raw.crop((124,130,932,762)).convert('RGB'),im.crop((left,top,left+808,top+632)).convert('RGB'))
    assert diff.getbbox() is None
 plates['补间']=sha(f)
 print('BRACKETS','native pixels match')

def close_pair(plate,top,k,tag,pick,script,prior=None):
 pair=[]
 target=records[k]['arc']['meshes'][pick['mesh']]
 assert pick['old']==target['source'] and pick['new']==target['sha']
 assert pick['finish']==target['finish']
 for ver,x,key in [('V13',24,'old'),('V14',912,'new')]:
  raw=O/'校样'/f'{k}_{tag}_{ver}.png'
  a=rd(raw.with_suffix('.json'))
  assert sha(raw)==a['image'] and a['part']==pick[key] and a['version']==ver
  proc=P
  if ver=='V13' and prior is not None:
   proc=V/'过程'
   assert a==prior
   assert all(a['sample'][v]==pick[v] for v in ('mesh','vertex','origin','rotation','station','finish'))
  else:
   assert a['sample']==pick
  assert a['source']==models[k][key] and a['script']==sha(proc/script)
  c=a['config']
  assert c['exposure']==0 and c['light']==sha(U/'过程'/'取景.py') and c['seed']==104
  assert c['samples']==32 and c['lens']==125 and c['engine']=='CPU' and c['denoise']=='OPENIMAGEDENOISE'
  with Image.open(raw) as img:
   assert img.size==(c['w'],c['h'])==(864,552)
   assert ImageChops.difference(img.convert('RGB'),plate.crop((x,top,x+864,top+552)).convert('RGB')).getbbox() is None
   assert all(b-a>26 for a,b in img.getextrema())
  pair.append(a)
 assert pair[0]['config']==pair[1]['config'] and pair[0]['image']!=pair[1]['image'],(k,tag)
 return pair

def add_detail(k,label,note):
 gallery['shots'].append(dict(id=k,label=label,lens=125,w=864,h=552,note=note))
extras={}
f=O/'原接点_同机位.png'
with Image.open(f) as im:
 assert im.size==(1800,1396)
 for k,y in [('001',132),('104',776)]:
  pick=rd(P/'重点接点.json')[k]
  target=records[k]['arc']['meshes'][pick['mesh']]
  assert pick['angles']==[target['joinV'+tag][pick['station']] for tag in ('12','13','14')]
  extras[k]=close_pair(im,y,k,'接点',pick,'接点近拍.py',previous['macros'][k][1])
  first,second,third=pick['angles']
  add_detail(k,'接点',f"单件近拍 · 同一原接点的转角。V12 {first:.4f}°，V13 {second:.4f}°，V14 {third:.4f}°。按 E 看窄棱，按住空格看 V13。")
plates['原接点']=sha(f)
picks=rd(P/'问题点.json')
specific={}
f=O/'窄边_同机位.png'
with Image.open(f) as im:
 assert im.size==(1800,2040)
 for idx,name in enumerate(('104_端头','104_回落','001_回落')):
  k,label=name.split('_')
  pick=picks[name]
  items=history[k]['arc']['meshes']
  assert pick['mesh']==max(items,key=lambda n:items[n]['lipPeakBeforeDeg']-(0 if label=='端头' else items[n]['lipPeakV11Deg']))
  row=records[k]['arc']['meshes'][pick['mesh']]
  assert pick['angles']==[row['lipPeakV12Deg'],row['lipPeakBeforeDeg'],row['lipPeakAfterDeg']]
  specific[name]=close_pair(im,132+644*idx,k,label,pick,'接点近拍.py',previous['targets'][name][1])
  first,second,third=pick['angles']
  labelinfo='沿用藏经阁端头试件，观察直段接入弧面时的亮边。' if label=='端头' else f"{pick['title']} V12 增幅最大的窄棱。"
  add_detail(k,label,f"单件近拍 · {labelinfo}网格窄棱峰值 V13 {second:.4f}°，V14 {third:.4f}°。按住空格查看 V13。")
plates['窄边']=sha(f)
f=O/'端头侧影_同机位.png'
with Image.open(f) as im:
 assert im.size==(1800,750)
 pair=close_pair(im,132,'104','侧影',picks['104_端头'],'侧影.py',previous['targets']['104_侧影'][1])
 assert pair[0]['config']['world']==specific['104_端头'][0]['config']['world']
 specific['104_侧影']=pair
 add_detail('104','侧影',"与“端头”同一根栱臂。按 E 定位台肩下方，看左侧轮廓由直转弯的过渡。按住空格看 V13。")
plates['端头侧影']=sha(f)
f=O/'内侧波动实测.png'
with Image.open(f) as im:
 assert im.size==(1800,1200)
 pick=rd(P/'内侧点.json')
 profile=rd(P/'内侧剖线.json')
 old=history['001']['arc']['meshes']
 assert pick['mesh']==profile['mesh']==max(old,key=lambda n:old[n]['turnDiffRmsAfterDeg']-old[n]['turnDiffRmsBeforeDeg'])
 assert all(abs(a-b)<=1e-6 for a,b in zip(pick['angles'],profile['angles'],strict=True))
 specific['001_内侧']=close_pair(im,132,'001','内侧',pick,'内侧.py')
 first,second,third=pick['angles']
 add_detail('001','内侧',f"天剑殿上轮内侧波动增幅最大的栱臂。网格波动 V12 {first:.5f}°，V13 {second:.5f}°，V14 {third:.5f}°。按 I 看实测图。")
plates['内侧波动实测']=sha(f)
assert len(gallery['shots'])==17 and len(plates)==13
(O/'清单.js').write_text('window.V14 = '+json.dumps(gallery,ensure_ascii=False,indent=2)+';\n',encoding='utf8')
(P/'总核验.json').write_text(json.dumps(dict(models=models,views=checks,macros=extras,targets=specific,plates=plates,trend=trends,html=sha(O/'复审.html'),manifest=sha(O/'清单.js')),ensure_ascii=False,indent=2),encoding='utf8')
print('PASS',len(gallery['shots']),'pairs',flush=True)
