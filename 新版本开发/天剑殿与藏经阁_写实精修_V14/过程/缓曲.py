"""V14: coupled tangential fairing. Work in mm. Never split the mesh.
Each iteration uses the actual strand ordering and verifies the rounded
float32 candidate against the untouched V13 geometry, never just a linear fit.
"""
from 导数 import *
def polish(data,rr,setting=0):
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
        if 'debug' in sys.argv:
            z=stats(y,f,desc)
            print('DIAG',it,*[round(x,4) for x in [max(abs(joints(y,desc))-fixed),*quality(v,y,f),*quality(nine,y,f),quality(nine,y,f[sel])[0]]],*[round(z[m]-before[m],5) for m in ['lipPeak','peakTurn','bevelRms','lipDiffRms','turnDiffRms','over']])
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
    q=q0.copy()
    for it in range(iters):
        a,b=nbr.T;edge=unit(q[ed[:,0]]-q[ed[:,1]])
        n,der=plane(q,t,f)
        angle=np.degrees(np.arctan2(dot(edge,np.cross(n[a],n[b])),dot(n[a],n[b])))
        def slope(a):
            u=np.cross(edge,n[a])
            return sparse(np.degrees(np.einsum('ijk,ik->ij',der[a],u)),f[a],len(q))
        G=slope(b)-slope(a)
        A=[I];B=[np.zeros(len(use))]
        def term(M,b,w):
            A.append(M[:,use]*w);B.append(b*w)
        term(G,-angle*.030,wb)
        for j in range(3):
            u=np.eye(3)[j]-n*n[:,j,None]
            term(sparse(np.degrees(np.einsum('ijk,ik->ij',der,u)),f,len(q)),np.zeros(len(f)),wb*1.72)
        for ix,sign,peak,neg in profiles:
            J,z=rail(q,ix,sign,ax)
            term(diff(len(z))@J,-np.diff(z),wl)
            term(J,np.zeros(len(z)),wl*.29)
            cap=max(.1,peak-(.022 if peak<2 else .086))
            term(J,-np.maximum(z-cap,0.),wl*.83)
            high=(z>peak-.094)|(z<.001)
            if high.any():term(J[high],(np.clip(z,.001,peak-.019)-z)[high],wl*55.)
        for sign,parts,steps,g,peak in mid:
            J,z=center(q,sign,ax,parts)
            term(diff(len(z))@J,-np.diff(z),wm)
            term(J,np.zeros(len(z)),wm*.41)
            cap=np.maximum(g-.004,g*.993)
            term(J[steps],np.sign(z[steps])*cap-z[steps],wm*100.)
            high=abs(z)>peak-.009
            if high.any():term(J[high],np.sign(z[high])*(peak-.015-abs(z[high])),wm*11.)
        for m,rhs,w in jac_guard(v,nine,f,t,q):term(m,rhs,w)
        R=sp.vstack(A,format='csr')
        d=spsolve((R.T@R).tocsc(),R.T@np.concatenate(B))
        q[use]+=t[use]*np.clip(d,-.28,.28)[:,None]*factor
        y=(q*.001).astype('f4')
        trial(y)
        if best[0]<-.08 and best[2]['turnDiffRms']<focus1-.000003 and best[2]['lipDiffRms']<focus2-.000003 and it>=2:break
        if it in (0,iters//2,iters-1):
            for frac in (.6,.25,.08,.026):trial((v.astype(float)+(y-v)*frac).astype('f4'))
    return best
if __name__=='__main__':
 for k in ('001','104'):
    log={};start=time.time()
    for name,data,rr in sources(k):
        old=rr[-1]
        rising=old['turnDiffRmsAfterDeg']>old['turnDiffRmsBeforeDeg'] or old['lipDiffRmsAfterDeg']>old['lipDiffRmsBeforeDeg']
        def miss(b):return b['turnDiffRms']>old['turnDiffRmsBeforeDeg']+.00000045 or b['lipDiffRms']>old['lipDiffRmsBeforeDeg']+.00000045
        score,y,b=polish(data,rr)
        if (not score or miss(b)) and (rising or old["lipPeakAfterDeg"]>3.1):
            alt=polish(data,rr,1 if old['turnDiffRmsAfterDeg']>old['turnDiffRmsBeforeDeg'] else 2)
            if alt[0]<score:score,y,b=alt
        np.save(D/'work'/k/(name+'-C.npy'),y)
        log[name]=(round(score,4),int(miss(b)),round(b['turnDiffRms'],6),round(b['lipDiffRms'],6))
        if len(log)%20==1 or (k=='001' and rising):print(k,name,'old',old['turnDiffRmsBeforeDeg'],old['turnDiffRmsAfterDeg'],'result',log[name],flush=True)
    if log:print(k,len(log),'changed',sum(r[0]<0 for r in log.values()),'missed',sum(r[1] for r in log.values()),time.time()-start,flush=True)
    if log:(D/'work'/(k+'测试.json')).write_text(json.dumps(log),encoding='utf8')
