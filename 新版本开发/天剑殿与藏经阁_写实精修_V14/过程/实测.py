"""Measure local contrast on fixed parts of the unedited review renders. No outputs other than JSON."""
from pathlib import Path
import math, json, statistics, sys
from PIL import Image
P=Path(__file__).parent.resolve()
O=P.parent
BOXES=[
 ('001_内侧','青黛内侧',(300,135,572,415)),
 ('001_斗栱','柱漆亮带',(576,610,712,786)),
 ('104_檐下','柱漆亮带',(1072,638,1144,814)),
 ('104_端头','青黛端角',(296,132,536,396)),
 ('104_回落','青黛转折',(332,132,572,396)),
 ('001_回落','退朱转折',(332,132,572,396)),
 ('104_接点','青黛接点',(240,144,640,384)),
 ('001_接点','退朱接点',(240,144,640,384)),
 ('001_补间','天剑殿窄棱',(240,143,560,463)),
 ('104_补间','藏经阁窄棱',(180,137,500,457)),
 ('104_斜面','朱漆端面上段',(625,526,777,622)),
 ('104_斜面','朱漆端面下段',(611,664,763,760)),
 ('104_斜面','朱漆端面整段',(616,520,768,760)),
 ('104_斜面','相邻顺纹',(500,580,564,692)),
 ('104_斜面','素榉斗块',(658,373,794,461)),
 ('001_斜面','天剑殿朱漆木口',(325,102,453,230)),
 ('104_弧口','青黛栱头',(620,250,1060,410)),
 ('001_弧口','青黛栱头',(421,236,725,372))]
def measure(path,box):
 with Image.open(path) as im:
  w,h=im.size
  data=im.load()
  x,y,r,b=box
  assert 0<=x<r<=w and 0<=y<b<=h
  def luma(x,y):
   red,green,blue=data[x,y]
   return .2126*red+.7152*green+.0722*blue
  # The same 8 px neighbourhoods in both editions. Use display luma only.
  blocks=[[luma(i+a,j+b) for a in range(8) for b in range(8)]
   for i in range(x,r-7,8) for j in range(y,b-7,8)]
  mu=[statistics.fmean(tile) for tile in blocks]
  rms=math.sqrt(statistics.fmean(statistics.pvariance(tile) for tile in blocks))
  q90=statistics.quantiles((v for tile in blocks for v in tile),n=10)[8]
  return dict(p90Y=round(q90,3),meanY=round(statistics.fmean(mu),4),rms=round(rms,4),blockCount=len(blocks))
report=[]
for name,role,box in BOXES:
 a=O/'校样'/(name+'_V13.png')
 b=O/'校样'/(name+'_V14.png')
 if len(sys.argv)>1 and sys.argv[1]=='--available':
  if not (a.exists() and b.exists()):continue

 old,new=measure(a,box),measure(b,box)
 delta=round((new['rms']/old['rms']-1)*100,2)
 item=dict(shot=name,role=role,region=box,old=old,new=new,rmsChangePct=delta)
 report.append(item);print(name,role,old,new,delta)
if len(sys.argv)==1:
 assert len(report)==18
 (P/'局部对比.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
