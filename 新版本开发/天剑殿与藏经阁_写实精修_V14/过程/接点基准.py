import numpy as np,json,hashlib,time,sys
from pathlib import Path
P=Path(__file__).parent
D=Path(sys.argv[1])
sys.path.extend([str(D/'lib'),str(P.parent.with_name(P.parent.name[:-2]+'09')/'过程')])
from 曲率 import *
def sources(code):
    meta=lambda ver:json.loads((P.parent.with_name(P.parent.name[:-2]+ver)/'过程'/(code+'回读.json')).read_text('utf8'))
    r6,r9,r12,r13=meta('06')['log'],meta('09')['arc']['meshes'],meta('12')['arc']['meshes'],meta('13')['arc']['meshes']
    opts=sys.argv[2:]
    for name in sorted(r6,key=lambda n:r13[n]['turnDiffRmsBeforeDeg']-r13[n]['turnDiffRmsAfterDeg']):
        if opts and name not in opts and code not in opts:continue
        with np.load(D/'work'/code/(name+'.npz')) as file:
            data=[file[w] for w in ('flat','v6','v9','v12','v13','tri','edges','sharp')]
        for v,r in zip(data[3:5],(r12,r13)):
            assert hashlib.sha256(v.tobytes()).hexdigest()==r[name]['sha']
        yield name, data, [r[name] for r in (r6,r9,r12,r13)]
