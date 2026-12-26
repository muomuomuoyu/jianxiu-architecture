from 接点基准 import *
for k in ('104','001'):
 out={}
 for name,data,rr in sources(k):
    flat,six,nine,twelve,v,f,e,sharp=data
    r6,r9,r12,r13=rr
    y=np.load(D/'work'/k/(name+'-C.npy'))
    desc=frame(flat,six,v,f,e,sharp,r6,r9)
    try:report=inspect(v,y,f,nine,twelve,desc,r9,r13)
    except Exception:
        print('FAILED',name,stats(v,f,desc),stats(y,f,desc),flush=True);raise
    report.update(source=r13['sha'],sha=hashlib.sha256(y.tobytes()).hexdigest())
    out[name]=report
 if not out:continue
 assert len(out)==(203 if k=='104' else 121)
 (D/'work'/(k+'解.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
 for m in ['lipPeak','peakTurn','turnDiffRms','lipDiffRms']:
    a=lambda tag:sum(r['steps']*r['objects']*r[m+tag+'Deg']**2 for r in out.values())/sum(r['steps']*r['objects'] for r in out.values())
    print(k,m,round(a('Before')**.5,6),round(a('After')**.5,6),'max',*[max(r[m+tag+'Deg'] for r in out.values()) for tag in ['Before','After']],'rest',sum(r[m+'AfterDeg']>r.get(m+'V12Deg',99) for r in out.values()),flush=True)
 print(k,'changed',sum(r['moved']>0 for r in out.values()),'improved',sum(r['lipPeakAfterDeg']<r['lipPeakBeforeDeg'] for r in out.values()),'worse joints',sum(r['worse13'] for r in out.values()))
 for name in ('TJ06_13f262e14d8f6a7.001','TJ06_7535a8ccccccb69.007','TJ06_2ab23ccf9c1161b','TJ06_21d45e08a0f5d01.022','TJ06_5d7cc8390aef321.015','TJ06_8dd28ac5f52c6a6'):
    if name in out:print(k,name,out[name]['moved'],out[name]['peakMM'])
