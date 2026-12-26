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
    # A small derivative is solved only along the current median rails and
    # their neighbours. Do not shift the knot tangents or either silhouette.
    def fair(y,stiffness,blend,cycles):
        free=(t[:,2]>0)
        for ix,sg,p,n0 in profiles:free[ix]=False
        for sign,parts,steps,g,peak in mid:
            for p in parts:free[p[:,[0,1,-2,-1]]]=False
        U=np.flatnonzero(free)
        if not len(U):return
        q=y.astype(float)*1000.
        # Minimise the squared second difference of the median direction.
        # The derivative is recomputed at each change of the active strand.
        for it in range(cycles):
            mats=[];rhs=[]
            for sign,parts,steps,g,peak in mid:
                J,z=center(q,sign,ax,parts)
                E=J[:,U]
                mats.extend((diff(len(z))@E,E*.32))
                rhs.extend((-np.diff(z),np.zeros(len(z))))
                high=(abs(z)>peak-.04)
                if high.any():
                    mats.append(E[high]*22)
                    rhs.append((np.clip(z,-peak+.035,peak-.035)-z)[high]*22)
            R=sp.vstack(mats,format='csr')
            use=np.unique(R.indices)
            R=R[:,use]
            d=spsolve((R.T@R+sp.eye(len(use))*stiffness**2).tocsc(),R.T@np.concatenate(rhs))
            q[U[use]]+=t[U[use]]*np.clip(d,-.026,.026)[:,None]*blend
            z=(q*.001).astype('f4')
            if it in (0,1,3,7,cycles-1) or it%4==0:
                if 'debug' in sys.argv and it in (0,cycles-1):
                    a=stats(z,f,desc)
                    print('test',it,*[round(x,5) for x in (a['turnDiffRms'],a['peakTurn']-before['peakTurn'],a['bevelRms']-before['bevelRms'],max(abs(joints(z,desc))-fixed),*quality(v,z,f),*quality(nine,z,f))])
                trial(z)
                if best[2]['turnDiffRms']<focus1-.002 and best[2]['lipDiffRms']<=focus2:break
        for frac in (.67,.28,.10,.045):trial((y.astype(float)+frac*(z-y)).astype('f4'))
    for reg,fac,count in [(18.,.38,12),(12.,.25,15),(34.,.21,17),(5.,.32,12)]:
        fair(best[1],reg,fac,count)
        if best[2]['turnDiffRms']<focus1-.000003:break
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
        if 'debug' not in sys.argv and prev['turnDiffRms']<=old['turnDiffRmsBeforeDeg']+.00000049:continue
        score,z,b=improve(data,rr,y)
        if score:np.save(r,z)
        log[name]=(round(score,4),int(b['turnDiffRms']>old['turnDiffRmsBeforeDeg']+.00000049),round(b['turnDiffRms'],6),round(b['lipDiffRms'],6))
        if k=='001' or len(log)%20==1: print(k,name,'old',old['turnDiffRmsBeforeDeg'],old['turnDiffRmsAfterDeg'],'result',log[name],flush=True)
    if log:print(k,len(log),'changed',sum(r[0]<0 for r in log.values()),'missed',sum(r[1] for r in log.values()),time.time()-start,flush=True)
