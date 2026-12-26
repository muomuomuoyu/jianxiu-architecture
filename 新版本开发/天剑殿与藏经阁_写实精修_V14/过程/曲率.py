"""V14. Track original stations and measure both flanks of the painted bevel."""
from pathlib import Path
import numpy as np
if __name__=='__main__':
    import sys,json
    P=Path(__file__).parent
    sys.path.insert(0,str(P.parent.with_name(P.parent.name[:-2]+'09')/'过程'))
from 弧面算法 import stations,refined_paths,normal,dot,measures

def recover(flat,v6,e,r6,r9):
    # Recover V09 split parents from the *linear* pre-V06 key. Element order
    # retains each edge's samples in one block. The two coarse neighbours
    # lie at the extrapolated endpoints of that line.
    n=r9['sourceVerts'];cuts=r9['cuts']
    k=cuts-1
    ids=np.arange(n,len(flat),dtype='i4').reshape(-1,k)
    a,b=np.sort(e,axis=1).T
    sel=(a<n)&(b>=n)
    a,b=a[sel],b[sel]
    group=(b-n)//k
    if k>1:
        src=[]
        for i,j in [(0,1),(-1,-2)]:
            want=2.*flat[ids[:,i]]-flat[ids[:,j]]
            match=(ids[group,i]==b)&(abs(want[group]-flat[a]).max(1)<2e-6)
            assert np.all(np.bincount(group[match],minlength=len(ids))==1)
            src.append(a[match][np.argsort(group[match])])
        edges=np.column_stack(src)
    else:
        perm=np.argsort(group)
        count=np.bincount(group,minlength=len(ids))
        total=np.cumsum(count)-count
        i,j=np.where(np.arange(count.max())[None,:]<count[:,None])
        j=perm[total[i]+j]
        x=np.repeat(j,count[i])
        y=perm[np.repeat(total[i],count[i])+np.arange(len(x))-np.repeat(np.cumsum(count[i])-count[i],count[i])]
        select=(a[x]<a[y])&(abs(flat[a[x]]+flat[a[y]]-2*flat[b[x]]).max(1)<2e-6)
        g=group[x[select]]
        assert np.array_equal(g,np.arange(len(ids))),(len(g),len(ids))
        edges=np.column_stack((a[x[select]],a[y[select]]))
    arms,ax,level,sorted_edges=stations(flat[:n],v6[:n],edges,r6)
    assert len(edges)==len(sorted_edges)
    return refined_paths(arms,sorted_edges,n,cuts),ax,sorted_edges,ids,level
def lipids(v,ax,parts,side):
    rails=[]
    for p in parts:
        d=side*v[p[:,[0,-1]],1-ax]
        ix=np.argmin((d.max(0)-d).sum(1));rail=p[ix]
        rails.append(rail)
    return np.vstack(rails)

def lipstats(v,ax,arms):
    turns=[]
    for sign,parts in arms:
        for side in (-1,1):
            ids=lipids(v,ax,parts,side)
            d=np.diff(v[ids].astype(float),axis=1).reshape(-1,3)
            a=np.degrees(np.arctan2(d[:,2],-sign*d[:,ax]))
            turns.append(np.diff(np.r_[-90.,a,0.]))
    cat=np.concatenate(turns)
    return dict(lipPeak=float(abs(cat).max()),lipDiffRms=float(np.mean(np.concatenate([np.diff(t)**2 for t in turns]))**.5),over=min(0.,float(cat.min())))
def vectors(v,p,ax,sign):
    return np.diff(v[p].astype(float)[:,:,[ax,2]],axis=1)*[-sign*1000.,1000.]


def frame(flat,v6,v,f,e,sharp,r6,r9):
    arms,ax,edges,ids,level=recover(flat,v6,e,r6,r9)
    cuts=r9['cuts']
    lev=np.r_[level*cuts,(level[edges[:,0],None]*cuts+np.arange(1,cuts)).ravel()]
    direction=np.zeros((len(v),3))
    for sign,parts in arms:
        a=lev[parts[0][0,0]];b=lev[parts[-1][0,-1]]
        use=(lev>a)&(lev<b)
        direction[use,ax]=-sign
        direction[use,2]=1.
    # Exclude plane/chamfer seams and designed shoulders. All incident
    # triangles still participate in the area and rotation checks.
    code=lambda a,b: np.minimum(a,b)*len(v)+np.maximum(a,b)
    pairs=code(f,np.roll(f,-1,axis=1)).ravel()
    order=np.argsort(pairs).reshape(-1,2)
    assert np.array_equal(pairs[order[:,0]],pairs[order[:,1]])
    ind=np.searchsorted(pairs[order[:,0]],code(e[:,0],e[:,1]))
    assert np.array_equal(pairs[order[ind,0]],code(e[:,0],e[:,1]))
    nbr=order[ind]//3
    normal0=normal(v,f)
    ny=abs(normal0[:,1-ax])/np.linalg.norm(normal0,axis=1)
    use=(~sharp)&(direction[e,2]>0).all(1)&(ny[nbr]<.9998).all(1)
    bevel=use&(ny[nbr]>.015).all(1)
    return arms,ax,direction,nbr[use],e[use],nbr[bevel]

def stats(v,f,desc):
    arms,ax,direction,nbr,ed,band=desc
    norm=normal(v,f)
    n=norm/np.linalg.norm(norm,axis=1)[:,None]
    def variation(pairs):
        return np.degrees(np.arccos(np.clip(dot(n[pairs[:,0]],n[pairs[:,1]]),-1.,1.)))
    j=variation(band)
    return measures(v,arms,ax)|lipstats(v,ax,arms)|dict(bevel95=float(np.percentile(j,95)),bevelRms=float(np.mean(j*j)**.5))

def quality(v0,new,f):
    src=normal(v0,f);sq=dot(src,src)
    z=normal(new,f);area=dot(z,src)/sq;cs=dot(z,src)/np.sqrt(dot(z,z)*sq)
    return area.min(),cs.min()


def stations_of(v,s,parts,ax):
    d=[vectors(v,p,ax,s) for p in parts]
    return np.concatenate([np.median(np.degrees(np.arctan2(t[:,:,1],t[:,:,0])),axis=0) for t in d])
def joints(v,desc):
    arms,ax=desc[:2]
    return np.concatenate([np.diff(np.r_[-90.,stations_of(v,s,parts,ax),0.])[::parts[0].shape[1]-1] for s,parts in arms])
def levels(v6,r9,level,edges):
    cuts=r9['cuts']
    return np.r_[level*cuts,(level[edges[:,0],None]*cuts+np.arange(1,cuts)).ravel()]

def inspect(v,new,f,nine,twelve,desc,r9,r13):
    arms,ax,direction,nbr,ed,band=desc
    assert np.isfinite(new).all()
    assert np.array_equal(new.min(0),v.min(0)) and np.array_equal(new.max(0),v.max(0))
    assert np.array_equal(new[direction==0],v[direction==0])
    area,cs=quality(v,new,f);baseArea,baseCs=quality(nine,new,f)
    assert area>.708 and cs>.962 and baseArea>.330 and baseCs>.885,(area,cs,baseArea,baseCs)
    sloped=quality(nine,new,f[np.ptp(v[f,1-ax],axis=1)!=0.])[0]
    assert sloped>.51
    before=stats(v,f,desc);after=stats(new,f,desc)
    for k in ('lipPeak','lipDiffRms','peakTurn','turnDiffRms'):assert abs(before[k]-r13[k+'AfterDeg'])<.0001
    a,b=[np.array(r13['joinV'+tag]) for tag in ('10','11')]
    c,d,h=[abs(joints(x,desc)) for x in (twelve,v,new)]
    assert np.all(h<=d+1.e-8) and np.all(h<=c+1.e-8) and np.all(h<=np.minimum(a,b)+1e-7)
    assert len(h)==r13['joins'] and abs(h.mean()-after['meanJoin'])<1.e-6
    for m in ['lipPeak','peakTurn','bevelRms','lipDiffRms','turnDiffRms']:
        assert after[m]<=before[m]+1e-8,(m,after[m],before[m])
    r=lambda val:round(float(val),6)
    peak=1000*np.max(np.linalg.norm(new.astype(float)-v,axis=1))
    assert peak<1.6
    report=dict(peakMM=r(peak),minAreaRatio=r(area),minCosine=r(cs),cumulativeArea=r(baseArea),cumulativeCosine=r(baseCs),
        arms=len(arms),steps=r13['steps'],segments=r13['segments'],joins=r13['joins'],objects=r13['objects'],added=0,addedFaces=0,
        moved=int(np.sum((v!=new).any(1))),bandEdges=len(band),finish=r13['finish'])
    for k in before:report[k+'BeforeDeg']=r(before[k]);report[k+'AfterDeg']=r(after[k])
    report.update(joinV10=a.tolist(),joinV11=b.tolist(),joinV12=c.round(7).tolist(),joinV13=d.round(7).tolist(),joinV14=h.round(7).tolist(),
        risen=r13['risen'],restored=r13['restored'],lipPeakV11Deg=r13['lipPeakV11Deg'],lipPeakV12Deg=r13['lipPeakBeforeDeg'],
        turnDiffRmsV12Deg=r13['turnDiffRmsBeforeDeg'],lipDiffRmsV12Deg=r13['lipDiffRmsBeforeDeg'],aboveV10=0,worse11=0,worse12=0,worse13=int((h>d).sum()),better13=int((h<d).sum()),better12=int((h<c).sum()),
        excessExact=0,maxExcessDeg=0.,meanJoinV10Deg=r(a.mean()),slopedMin=r(sloped))
    return report
