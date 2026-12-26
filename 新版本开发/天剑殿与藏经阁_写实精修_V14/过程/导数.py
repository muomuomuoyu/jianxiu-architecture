"""Sparse correction in local millimetres. Keep all sharp edges and triangles.
Use the V13 reference to fix the two side rails throughout each solve.
"""
from 接点基准 import *
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve
from 曲率 import *

def sparse(a,i,n):
    r,c=i.shape
    return sp.csr_matrix((a.ravel(),i.ravel(),np.arange(0,r*c+1,c)),shape=(r,n))
def unit(z):return z/np.maximum(np.linalg.norm(z,axis=1)[:,None],1e-14)
def plane(q,t,f):
    # Derivative of the triangle normal toward a displacement of each
    # incident vertex along the same fixed vector. Three parallel shifts
    # make the unnormalised normal affine in those shifts.
    tri=q[f]
    n=normal(q,f);l=np.linalg.norm(n,axis=1)
    return n/l[:,None],np.cross(t[f],tri[:,[1,2,0]]-tri[:,[2,0,1]])/l[:,None,None]
def diff(n):
    return sp.diags([-1.,1.],[0,1],shape=(n-1,n),format='csr')
def rail(q,ix,s,ax):
    d=np.diff(q[ix][:,[ax,2]],axis=0)*[-s,1.]
    angles=np.degrees(np.arctan2(d[:,1],d[:,0]))
    grad=np.degrees((d[:,0]-d[:,1])/np.sum(d*d,axis=1))
    slopes=sparse(np.column_stack((-grad,grad)),np.column_stack((ix[:-1],ix[1:])),len(q))
    mat=-diff(len(ix)).T@slopes
    return mat,np.diff(np.r_[-90.,angles,0.])



def center(q,sign,ax,parts):
    # Derivative of the actual median heading at a fixed ordering.
    sl=[];angle=[]
    for p in parts:
        d=np.diff(q[p][:,:,[ax,2]],axis=1)*[-sign,1.]
        a=np.degrees(np.arctan2(d[:,:,1],d[:,:,0]))
        i=np.argsort(a,axis=0)[[(len(p)-1)//2,len(p)//2]]
        c=np.arange(a.shape[1])
        grad=np.degrees((d[:,:,0]-d[:,:,1])/np.sum(d*d,axis=2))
        angle.extend(a[i,c].mean(0))
        g=grad[i,c].T*.5
        sl.append(sparse(np.hstack([-g,g]),np.hstack([p[i,c].T,p[i,c+1].T]),len(q)))
    return -diff(len(angle)+1).T@sp.vstack(sl),np.diff(np.r_[-90.,angle,0.])

def jac_guard(v,nine,f,t,q):
    # Safety halfspaces are generated only for active violations.
    p=q[f]
    grad=np.cross(t[f],p[:,[1,2,0]]-p[:,[2,0,1]])
    raw=normal(q,f)
    lens=np.linalg.norm(raw,axis=1)
    ret=[]
    ax=np.flatnonzero(np.any(t!=0,axis=0))[0]
    planar=np.ptp(v[f,1-ax],axis=1)==0.
    for src,area,cos in [(nine,np.where(planar,.341,.524),.894),(v,.79,.976)]:
        nm=normal(src.astype(float)*1000.,f)
        dim=np.linalg.norm(nm,axis=1)
        nr=nm/dim[:,None]
        proj=dot(nr,raw)
        need=area*dim-proj
        gap=cos*lens-proj
        ids=np.flatnonzero((need>0)|(gap>0))
        if not len(ids):continue
        slope=nr[ids].copy()
        corn=gap[ids]>need[ids]
        g=ids[corn]
        slope[corn]-=cos*raw[g]/np.maximum(lens[g,None],1e-14)
        k=np.einsum('ijk,ik->ij',grad[ids],slope)
        scale=1./np.maximum(np.linalg.norm(k,axis=1),1.e-10)
        ret.append((sparse(k*scale[:,None],f[ids],len(v)),np.maximum(need,gap)[ids]*scale,900.))
    return ret
