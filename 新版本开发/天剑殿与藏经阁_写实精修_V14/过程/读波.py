from 导数 import *
for name,data,rr in sources('001'):
    flat,six,nine,twelve,v,f,e,sharp=data
    d=frame(flat,six,v,f,e,sharp,*rr[:2])
    y=np.load(D/'work'/'001'/(name+'-C.npy'))
    if stats(y,f,d)['turnDiffRms']<rr[-1]['turnDiffRmsBeforeDeg']+.0000005:continue
    print(name,'peak',rr[-1]['peakTurnAfterDeg'],'bevel',stats(y,f,d)['bevelRms']-stats(v,f,d)['bevelRms'],'quality',quality(v,y,f))
    for sign,parts in d[0]:
        n=parts[0].shape[1]-1
        z=lambda p:np.diff(np.r_[-90.,stations_of(p,sign,parts,d[1]),0.])
        a,b,c=z(twelve),z(v),z(y)
        j=np.argmax(np.diff(c)**2-np.diff(a)**2)
        print('arm',sign,'n',n,'J',j,'gap',round(1000*np.mean(np.diff(c)**2-np.diff(a)**2),4),'t',*[np.round(h[max(0,j-2):j+4],3).tolist() for h in (a,b,c)])
