"""Trace each building's steepest V13 narrow edge in both verified meshes.
Use V13 as the common origin so that genuine endpoint motion stays visible.
"""
from pathlib import Path
import hashlib
import json
import sys

P = Path(__file__).resolve().parent
O = P.parent
D = Path(sys.argv[1]).resolve()
sys.path.extend([str(D / 'lib'), str(O.with_name(O.name[:-2] + '09') / '过程')])
import numpy as np
from 曲率 import recover, lipids


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def coords(v, ix, ax, sign, origin):
    xy = (v[ix][:, [ax, 2]].astype(float) - origin) * [-sign * 1000, -1000]
    d = np.diff(xy, axis=0)
    phi = np.degrees(np.arctan2(-d[:, 1], d[:, 0]))
    turn = np.diff(np.r_[-90., phi, 0.])
    if not np.all(np.isfinite(turn)) or np.any(np.linalg.norm(d, axis=1) < 1e-8):
        raise ValueError('Invalid narrow-edge profile')
    return xy, turn


def sha(vertices):
    return hashlib.sha256(vertices.tobytes()).hexdigest()


report = {}
for k, title in [('001', '天剑殿'), ('104', '藏经阁')]:
    def meta(ver):
        return read(O.with_name(O.name[:-2] + ver) / '过程' / (k + '回读.json'))

    verified = meta('14')
    meshes = verified['arc']['meshes']
    name = max(meshes, key=lambda n: meshes[n]['lipPeakBeforeDeg'])
    record = meshes[name]
    root = D / 'work' / k
    with np.load(root / (name + '.npz'), allow_pickle=False) as cache:
        a, b, v, e = (cache[w] for w in ('flat', 'v6', 'v13', 'edges'))
    n = np.load(root / (name + '-C.npy'), allow_pickle=False)
    if not (sha(v) == record['source'] == meta('13')['arc']['meshes'][name]['sha']
            and sha(n) == record['sha'] and v.shape == n.shape):
        raise ValueError(f'{k}/{name} profile source or topology mismatch')
    arms, ax, *_ = recover(a, b, e, meta('06')['log'][name], meta('09')['arc']['meshes'][name])
    samples = []
    for sign, parts in arms:
        for side in (-1, 1):
            ids = lipids(v, ax, parts, side)
            if not np.array_equal(ids, lipids(n, ax, parts, side)):
                raise ValueError(f'{k}/{name} vertex correspondence changed')
            ix = np.r_[ids[:, :-1].ravel(), ids[-1, -1]]
            origin = v[ix[0], [ax, 2]].astype(float)
            p, t = coords(v, ix, ax, sign, origin)
            q, u = coords(n, ix, ax, sign, origin)
            samples.append((abs(t).max(), ix, p, t, q, u, sign, side))

    peak, ix, p, t, q, u, sign, side = max(samples, key=lambda sample: sample[0])
    if abs(peak - verified['audit']['lipPeakBeforeDeg']) > 1e-5:
        raise ValueError(f'{k}/{name} does not contain the V13 peak')
    if abs(max(abs(s[5]).max() for s in samples) - record['lipPeakAfterDeg']) > 1e-5:
        raise ValueError(f'{k}/{name} does not reproduce the V14 peak')
    ends = ix[[0, -1]]
    delta = (n[ends].astype(float) - v[ends]) * 1000
    end_moves = [dict(vertex=int(index), deltaMM=xyz.round(6).tolist())
                 for index, xyz in zip(ends, delta) if np.max(abs(xyz)) > 1e-5]
    report[k] = dict(title=title, mesh=name, side=int(side), sign=int(sign), indices=ix.tolist(),
                     V13=p.round(6).tolist(), V14=q.round(6).tolist(),
                     angle13=t.round(6).tolist(), angle14=u.round(6).tolist(),
                     peak=int(abs(t).argmax()), endMoves=end_moves,
                     fingerprints=[record['source'], record['sha']])
    # The original 104 photo tracks one specific corner. Its twin can later
    # become the steeper of the two, so measure the photographed point directly.
    if k=='104':
        chosen=read(O.with_name(O.name[:-2]+'13')/'过程'/'问题点.json')['104_端头']
        assert chosen['mesh']==name and chosen['new']==record['source']
        pt=chosen['vertex']
        assert any(pt in (s[1][0], s[1][-1]) for s in samples)
        offset=(n[pt].astype(float)-v[pt])*1000
        report[k]['referenceVertex']=dict(vertex=int(pt), deltaMM=offset.tolist(), distanceMM=float(np.linalg.norm(offset)))
    print(k, name, len(ix), 'V13', abs(t).argmax(), peak, 'V14', abs(u).argmax(), abs(u).max(),
          'ends', ends.tolist(), 'displacement (mm)', delta.round(5).tolist())
(P / '窄棱剖线.json').write_text(json.dumps(report, ensure_ascii=False), encoding='utf8')

# Fix the 001 control by its V13 relative to V12 increase, never by the V14 outcome.
def inner_profile():
    V = O.with_name(O.name[:-2] + '13') / '过程'
    prior = read(V / '001回读.json')['arc']['meshes']
    name = max(prior, key=lambda n: prior[n]['turnDiffRmsAfterDeg']-prior[n]['turnDiffRmsBeforeDeg'])
    row = read(P / '001回读.json')['arc']['meshes'][name]
    root = D / 'work' / '001'
    with np.load(root / (name+'.npz'), allow_pickle=False) as cache:
        flat, six, a, b, e = (cache[w] for w in ('flat', 'v6', 'v12', 'v13', 'edges'))
    c = np.load(root / (name+'-C.npy'), allow_pickle=False)
    assert a.shape == b.shape == c.shape
    assert sha(a) == prior[name]['source'] and sha(b) == prior[name]['sha'] == row['source'] and sha(c)==row['sha']
    def r(ver):
        return read(O.with_name(O.name[:-2]+ver) / '过程' / '001回读.json')
    arms, ax, *_ = recover(flat, six, e, r('06')['log'][name], r('09')['arc']['meshes'][name])
    def jumps(v):
        traces = {}
        for sign, parts in arms:
            angles = []
            for part in parts:
                d = np.diff(v[part].astype(float), axis=1)
                angles.extend(np.median(np.degrees(np.arctan2(d[:,:,2], -sign*d[:,:,ax])),axis=0))
            traces[int(sign)] = np.diff(np.r_[-90., angles, 0.])
        return traces
    curves = [jumps(v) for v in [a,b,c]]
    rms = [float(np.mean(np.concatenate([np.diff(t)**2 for t in j.values()]))**.5) for j in curves]
    wanted = [prior[name]['turnDiffRmsBeforeDeg'], row['turnDiffRmsBeforeDeg'], row['turnDiffRmsAfterDeg']]
    assert np.allclose(rms, wanted, atol=1e-6, rtol=0), (rms,wanted)
    s = max(curves[1],key=lambda sign:np.max(abs(np.diff(curves[1][sign]))))
    point = P/'内侧点.json'
    if point.exists():
        pick = read(point)
        assert pick['mesh']==name and pick['old']==row['source'] and pick['new']==row['sha']
        if pick.get('sign') in curves[1]:
            s = int(pick['sign'])
    data = dict(mesh=name,sign=s, fingerprints=[sha(a),sha(b),sha(c)], angles=wanted,
                jumps={v:abs(np.diff(t[s])).round(7).tolist() for v,t in zip(['V12','V13','V14'],curves)})
    print('001',name,'inner',s,'V12/V13/V14',wanted,'max position in V13',np.argmax(data['jumps']['V13']))
    (P/'内侧剖线.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
inner_profile()
