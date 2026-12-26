"""V14: coupled tangential fairing. Work in mm. Never split the mesh.
Each iteration uses the actual strand ordering and verifies the rounded
float32 candidate against the untouched V13 geometry, never just a linear fit.
"""
from 导数 import *
def improve(data,rr,prior,setting=0):
    flat,six,nine,twelve,v,f,e,sharp=data
    r6,r9,r12,r13=rr
    desc=frame(flat,six,v,f,e,sharp,r6,r9)
    arms,ax,t,nbr,ed,band=desc
    before=stats(v,f,desc)
    sel=np.ptp(v[f,1-ax],axis=1)!=0.
    fixed=abs(joints(v,desc))
    use=np.flatnonzero(t[:,2])
    profiles=[];mid=[]
    q0=v.astype(float)*1000.
    for sign,parts in arms:
        for side in (-1,1):
            ids=lipids(v,ax,parts,side)
            ix=np.r_[ids[:,:-1].ravel(),ids[-1,-1]]
            J,z=rail(q0,ix,sign,ax)
            profiles.append((ix,sign,abs(z).max(),min(0.,z.min())))
        J,z=center(q0,sign,ax,parts)
        steps=np.arange(0,len(z),parts[0].shape[1]-1)
        mid.append((sign,parts,steps,abs(z[steps]),abs(z).max()))
    default=(1.,1.,.012,8.,6,.49)
    wm,wl,wb,reg,iters,factor=[default,(3.,.8,.008,10.,8,.35),(1.,1.4,.007,14.,8,.21),(6.,1.4,.035,3.,20,.32),(1.2,1.3,.012,1.2,30,.8)][setting]
    I=sp.eye(len(use),format='csr')*reg
    upper=dict(before)
    ylim=before['lipPeak']
    clim=before['peakTurn']
    def allowed(y):
        if not (np.array_equal(v.min(0),y.min(0)) and np.array_equal(v.max(0),y.max(0))):return None
        if (abs(joints(y,desc))>fixed+1.e-9).any():return None
        a,c=quality(v,y,f)
        if a<.731 or c<.966:return None
        a,c=quality(nine,y,f)
        if a<.332 or c<.888 or quality(nine,y,f[sel])[0]<.516:return None
        b=stats(y,f,desc)
        if b['over']<min(-.0001,before['over']):return None
        if any(b[key]>before[key]+1.e-9 for key in ('lipPeak','peakTurn','bevelRms','lipDiffRms','turnDiffRms')):return None
        if np.max(np.linalg.norm(y.astype(float)-v,axis=1))>.00148:return None
        return b
    best=[0.,v,before]
    focus1=min(r13['turnDiffRmsBeforeDeg'],before['turnDiffRms'])
    focus2=min(r13['lipDiffRmsBeforeDeg'],before['lipDiffRms'])
    def trial(y):
        b=allowed(y)
        if b is None:return
        loss=sum(w*(b[key]/before[key]-1.) for key,w in [('turnDiffRms',1.45),('lipDiffRms',1.25),('peakTurn',.48),('lipPeak',.95),('bevelRms',1.)])
        for key,cap in [('turnDiffRms',focus1),('lipDiffRms',focus2)]:
            if cap<before[key]-.000001:loss-=5.*min(1.,(before[key]-b[key])/(before[key]-cap+.000002))
        if loss<best[0]:best[:]=loss,y,b
    trial(prior)
    # Minimise the measured oscillation directly. First and last tangents
    # at coarse joints and both visible outer contours are fixed here.
    use=t[:,2]>0
    outer='outer' in sys.argv
    if not outer:
        for ix,sg,p,n0 in profiles:use[ix]=False
    for sign,parts,steps,g,peak in mid:
        for p in parts:use[p[:,[0,1,-2,-1]]]=False
    a,b=band.T
    def move(y,stiffness):
        q=y.astype(float)*1000.
        n,der=plane(q,t,f)
        edge=unit(np.cross(n[a],n[b]))
        phi=np.degrees(np.arccos(np.clip(dot(n[a],n[b]),-1.,1.)))
        def slope(a):
            u=np.cross(edge,n[a])
            e=np.einsum('ijk,ik->ij',der[a],u)*phi[:,None]
            return np.bincount(f[a].ravel(),weights=e.ravel(),minlength=len(q))
        ng=slope(b)-slope(a)
        # constrain the largest steps and leave bevel normals smoother, too.
        row=np.zeros(len(q));r=[];h=[]
        for sign,parts,steps,g,peak in mid:
            J,z=center(q,sign,ax,parts)
            if not outer:row+=J.T@(-np.diff(np.r_[0.,np.diff(z),0.]))
            choose=abs(z)>before['peakTurn']-.008
            if choose.any():
                for x in J[choose].toarray():r.append(x)
        if outer:
            for ix,sg,m,neg in profiles:
                J,z=rail(q,ix,sg,ax)
                row+=J.T@(-np.diff(np.r_[0.,np.diff(z),0.]))
                high=(z>before['lipPeak']-.008)|(z<.001)
                r.extend(J[high].toarray())
        uu=use.copy()
        for ref,area,cos in [(nine,.53,.9),(v,.75,.976)]:
            x=normal(ref,f);w=normal(y,f);p=dot(x,w);h=dot(x,x)
            uu[f[(p<area*h)|(p<cos*np.sqrt(h*dot(w,w)))]]=False
        row*=uu;ng*=uu
        nr=np.linalg.norm(row)
        if nr<1e-12:return np.zeros_like(q)
        row/=nr;ng/=max(np.linalg.norm(ng),1.e-10)
        d=-row-stiffness*ng
        if r:
            R=np.vstack(r)*uu
            d-=R.T@np.linalg.lstsq(R@R.T,R@d,rcond=1e-9)[0]
        if d@ng>-.04:d-=ng*(d@ng+.04)
        if it%3==0:
            # suppress the steepest raw gradient when the median switches strands
            d=np.sign(d)*abs(d)**.57
            if r:d-=R.T@np.linalg.lstsq(R@R.T,R@d,rcond=1e-9)[0]
        if len(d) and (it%3)==1:
            d[abs(d)>abs(d).max()*.67]=0
        return d[:,None]*t*.001/max(np.max(abs(d)),1.e-14)
    for it in range(60):
        y=best[1];old=best[0]
        d=move(y,(.085,.25,.02,.4)[it%4])
        for step in [.0018,.00066,.00027,.000105,.000045,.000021]:
            trial((y.astype(float)+d*step).astype('f4'))
            if best[0]<old:break
        if (best[2]['turnDiffRms']<focus1-.00004 if not outer else best[2]['lipDiffRms']<focus2-.00002):break
        if it%4==0:origin=old
        if it%4==3 and origin==best[0]:break
    return best
if __name__=='__main__':
 for k in ('001','104'):
    log={};start=time.time()
    for name,data,rr in sources(k):
        old=rr[-1]
        r=D/'work'/k/(name+'-C.npy')
        if not r.exists():continue
        y=np.load(r)
        flat,six,nine,twelve,v,f,e,sharp=data
        desc=frame(flat,six,v,f,e,sharp,*rr[:2])
        prev=stats(y,f,desc)
        key='lipDiffRms' if 'outer' in sys.argv else 'turnDiffRms'
        if 'debug' not in sys.argv and round(prev[key],6)<=old[key+'BeforeDeg']:continue
        score,z,b=improve(data,rr,y)
        if score:np.save(r,z)
        log[name]=(round(score,4),int(round(b[key],6)>old[key+'BeforeDeg']),round(b['turnDiffRms'],6),round(b['lipDiffRms'],6))
        if k=='001' or len(log)%20==1: print(k,name,'old',old['turnDiffRmsBeforeDeg'],old['turnDiffRmsAfterDeg'],'result',log[name],flush=True)
    if log:print(k,len(log),'changed',sum(r[0]<0 for r in log.values()),'missed',sum(r[1] for r in log.values()),time.time()-start,flush=True)
