from 接点基准 import *
V=P.parent.with_name(P.parent.name[:-2]+'13')/'过程'
def rd(f):return json.loads(f.read_text('utf8'))
def save(f,data):f.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
rows={k:rd(P/(k+'回读.json'))['arc']['meshes'] for k in ('001','104')}
for f in ('重点接点.json','问题点.json'):
    picks=rd(V/f)
    for key,pick in picks.items():
        name=pick['mesh'];k=key[:3]
        row=rows[k][name]
        assert row['source']==pick['new']
        pick.update(old=row['source'],new=row['sha'])
        if f.startswith('重点'):
            pick['angles']=[row['joinV'+tag][pick['station']] for tag in ('12','13','14')]
        else:
            pick['angles']=[row[j] for j in ('lipPeakV12Deg','lipPeakBeforeDeg','lipPeakAfterDeg')]
            y=np.load(D/'work'/k/(name+'-C.npy'))
            sys.argv[2:]=[name]
            _,data,rr=next(sources(k))
            flat,six,nine,twelve,v,tri,e,sharp=data
            arms,ax=frame(flat,six,v,tri,e,sharp,*rr[:2])[:2]
            for sign,parts in arms:
                for side in (-1,1):
                    ids=lipids(v,ax,parts,side)
                    ix=np.r_[ids[:,:-1].ravel(),ids[-1,-1]]
                    if pick['vertex'] not in ix:continue
                    d=np.diff(y[ids].astype(float),axis=1).reshape(-1,3)
                    a=np.degrees(np.arctan2(d[:,2],-sign*d[:,ax]))
                    pick['atSameIndex']=float(abs(np.diff(np.r_[-90.,a,0.])[np.where(ix==pick['vertex'])[0][0]]))
        print(key,pick['angles'])
    save(P/f,picks)
k='001'
name=max(rows[k],key=lambda n:rows[k][n]['turnDiffRmsBeforeDeg']-rows[k][n]['turnDiffRmsV12Deg'])
row=rows[k][name]
sys.argv[2:]=[name]
_,data,rr=next(sources(k))
flat,six,nine,twelve,v,tri,e,sharp=data
arms,ax=frame(flat,six,v,tri,e,sharp,*rr[:2])[:2]
rank=[]
for s,parts in arms:
    diff=abs(np.diff(np.diff(np.r_[-90.,stations_of(v,s,parts,ax),0.])))
    rank.append((float(diff.max()),int(diff.argmax())+1,int(s),parts))
_,station,sign,parts=max(rank,key=lambda x:x[0])
rot=np.zeros((3,3));rot[0,ax]=-sign;rot[1,1-ax]=sign*(2*ax-1);rot[2,2]=1.
assert np.linalg.det(rot)>0
ids=lipids(v,ax,parts,-rot[1,1-ax])
ix=np.r_[ids[:,:-1].ravel(),ids[-1,-1]]
hit=int(ix[station])
pick=dict(mesh=name,title='天剑殿',finish=row['finish'],station=station,sign=sign,vertex=hit,rotation=rot.tolist(),origin=v[hit].tolist(),angles=[row['turnDiffRms'+j+'Deg'] for j in ('V12','Before','After')],old=row['source'],new=row['sha'])
save(P/'内侧点.json',pick)
print(name,pick['angles'])
