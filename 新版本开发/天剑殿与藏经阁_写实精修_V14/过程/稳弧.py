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
    a,b=band.T
    # Active angular constraints. Maintain a small clearance instead of
    # damping all changes at old stations. Rows of angles are in degrees.
    def optimize(y,rg,ratio,loops):
        q=y.astype(float)*1000.
        for it in range(loops):
            n,der=plane(q,t,f)
            edge=unit(np.cross(n[a],n[b]))
            phi=np.degrees(np.arccos(np.clip(dot(n[a],n[b]),-1.,1.)))
            def slope(a):
                u=np.cross(edge,n[a])
                return sparse(np.degrees(np.einsum('ijk,ik->ij',der[a],u)),f[a],len(q))
            G=slope(b)-slope(a)
            A=[G*.027];B=[-phi*.027*.007]
            # Do one incremental smoothing step. Do not iterate over surfaces
            # that are already at either of the triangle safety limits.
            for j in range(3):
                u=np.eye(3)[j]-n*n[:,j,None]
                A.append(sparse(np.degrees(np.einsum('ijk,ik->ij',der,u)),f,len(q))*.024)
                B.append(np.zeros(len(f)))
            inequalities=[]
            for sign,parts,steps,g,peak in mid:
                J,z=center(q,sign,ax,parts)
                A.extend([diff(len(z))@J,J*.37])
                B.extend([-np.diff(z)*.31,np.zeros(len(z))])
                if k=='001':
                    # Spread the turn that immediately follows the fixed end.
                    slope=stations_of(v,sign,parts,ax)
                    base=np.diff(np.r_[-90.,slope,0.])
                    force=.083 if '8dd' in name else .140
                    if sign>0 or '8dd' not in name:
                        A.append(J[1:2]*5.)
                        B.append((base[1:2]-force-z[1:2])*5.)
                # Keep the original joint turn within the historical envelope.
                cap=np.maximum(g-.0008,g*.9988)
                A.append(J[steps]*115.)
                B.append((np.sign(z[steps])*cap-z[steps])*115.)
                inequalities.append((J,z,max(.1,clim-.0014),-.02))
            for ix,sign,peak,neg in profiles:
                J,z=rail(q,ix,sign,ax)
                A.extend([diff(len(z))@J*ratio,J*.25*ratio])
                B.extend([-np.diff(z)*.23*ratio,np.zeros(len(z))])
                inequalities.append((J,z,max(.10,ylim-.002),min(.0006,neg+.0008)))
            for mat,rhs,w in jac_guard(v,nine,f,t,q):
                A.append(mat*w);B.append(rhs*w)
            R=sp.vstack(A,format='csr')[:,use]
            M=R.T@R+sp.eye(len(use))*rg**2
            g=R.T@np.concatenate(B)
            active=[]
            for i in range(13):
                step=spsolve(M.tocsc(),g)
                nd=0
                for J,z,cap,lo in inequalities:
                    j=J[:,use]
                    h=z+j@step
                    hit=(h>cap+.00008)|(h<lo-.00008)
                    if not hit.any():continue
                    nd+=1
                    mat=j[hit]*110.
                    M+=mat.T@mat
                    g+=mat.T@((np.clip(h[hit],lo,cap)-z[hit])*110.)
                if not nd:break
            q[use]+=t[use]*np.clip(step,-.035,.035)[:,None]*.38
            temp=(q*.001).astype('f4')
            trial(temp)
            if it in (2,9,13,21) and 'debug' in sys.argv:
                c=stats(temp,f,desc);print('D',it,*[round(x,5) for x in [c['turnDiffRms'],c['lipDiffRms'],c['peakTurn']-clim,c['lipPeak']-ylim,c['bevelRms']-before['bevelRms'],max(abs(joints(temp,desc))-fixed),*quality(v,temp,f),*quality(nine,temp,f)]])
            if True:
                for frac in (.84,.6,.4,.21,.095,.051):
                    trial((y.astype(float)+frac*(temp-y)).astype('f4'))
            if best[2]['turnDiffRms']<focus1-.00005 and best[2]['lipDiffRms']<focus2-.00002 and it>=2:break
    for reg,fac,count in [(12.,1.4,8),(9.,.8,8),(14.,.48,9),(5.,1.15,10),(18.,1.8,7)]:
        optimize(best[1],reg,fac,count)
        if best[2]['turnDiffRms']<focus1-.000003 and best[2]['lipDiffRms']<focus2-.000002:break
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
        if 'force' not in sys.argv and round(prev['turnDiffRms'],6)<=old['turnDiffRmsBeforeDeg'] and round(prev['lipDiffRms'],6)<=old['lipDiffRmsBeforeDeg']:continue
        score,z,b=improve(data,rr,y)
        if score:np.save(r,z)
        log[name]=(round(score,4),int(b['turnDiffRms']>old['turnDiffRmsBeforeDeg']+.00000049),round(b['turnDiffRms'],6),round(b['lipDiffRms'],6))
        if k=='001' or len(log)%20==1: print(k,name,'old',old['turnDiffRmsBeforeDeg'],old['turnDiffRmsAfterDeg'],'result',log[name],flush=True)
    if log:print(k,len(log),'changed',sum(r[0]<0 for r in log.values()),'missed',sum(r[1] for r in log.values()),time.time()-start,flush=True)
