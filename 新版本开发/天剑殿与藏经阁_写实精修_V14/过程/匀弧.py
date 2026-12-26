"""Apply fairing to V13 lower rails as one reversible shape key.
No topology changes, no normal replacement or modification of earlier keys.
"""
from 分件 import arr,bpy
import hashlib,json,numpy as np
import 整栱,细弧,曲率

from pathlib import Path
P=Path(__file__).parent
D=Path(r'D:\AppCaches\JianXiu\Architecture\V14-local')/'work'
TEN='V10 · 栱底与双侧窄棱匀弧'
ELEVEN='V11 · 栱臂两侧窄棱与倒角连续'
TWELVE='V12 · 原接点与窄棱连续修整'
PREV='V13 · 窄棱与侧板联动修整'
NAME='V14 · 极近景短折线与内弧整修'
def previous(keys):return keys.get(PREV) or keys[TWELVE]
def v9(code):
    return json.loads((P.parent.with_name(P.parent.name[:-2]+'09')/'过程'/(code+'回读.json')).read_text('utf8'))['arc']['meshes']

def digest(v):
    return hashlib.sha256(v.tobytes()).hexdigest()

def prior(m):
    # Rebuild the V09 fingerprint from the stored mesh, excluding the new key.
    h=hashlib.sha256()
    f=arr(m.loops,'vertex_index',1,'i4').reshape(-1,3)
    h.update(f.tobytes());h.update(arr(m.polygons,'material_index',1,'i4').tobytes())
    for k in m.shape_keys.key_blocks:
        if k.name not in (TEN,ELEVEN,TWELVE,PREV,NAME):h.update(arr(k.data,'co',3).tobytes())
    h.update(arr(m.edges,'use_edge_sharp',1,'?').tobytes())
    assert not m.has_custom_normals
    h.update(arr(m.vertices,'co',3).tobytes())
    for layer in m.uv_layers:
        h.update(layer.name.encode());h.update(arr(layer.uv,'vector',2).tobytes())
    for a in sorted(m.attributes,key=lambda q:q.name):
        if a.name.startswith('.') or a.name in ('custom_normal','material_index','position'):continue
        if a.data_type in ('FLOAT','FLOAT_VECTOR'):
            h.update(a.name.encode())
            h.update((arr(a.data,'value') if a.data_type=='FLOAT' else arr(a.data,'vector',3)).tobytes())
    return h.hexdigest()

def data(m):
    keys=m.shape_keys.key_blocks
    six=keys[整栱.NAME]
    nine=keys[细弧.NAME]
    thirteen=previous(keys)
    return (arr(six.relative_key.data,'co',3),arr(six.data,'co',3),arr(thirteen.data,'co',3),
            arr(m.loops,'vertex_index',1,'i4').reshape(-1,3),arr(m.edges,'vertices',2,'i4'),arr(m.edges,'use_edge_sharp',1,'?'),arr(nine.data,'co',3),arr(keys[TWELVE].data,'co',3))

def targets(sc,ref6,ref13):
    code=Path(ref13['target']).name[:3]
    source=v9(code)
    assert set(ref13['arc']['meshes'])==set(source)
    assert set(source)==set(ref6['log'])
    groups=整栱.candidates(sc)
    assert {m.name for m in groups if m.get('V09弧口')}==set(source)
    for m,obs in groups.items():
        if m.name not in source:continue
        ref=source[m.name]
        assert len(obs)==ref['objects']
        assert len(m.vertices)==ref['sourceVerts']+ref['added']
        assert len(m.polygons)==ref['originFaces']+ref['addedFaces']
        assert prior(m)==ref['sha'],m.name
        assert digest(arr(previous(m.shape_keys.key_blocks).data,'co',3))==ref13['arc']['meshes'][m.name]['sha']
        assert np.all(arr(m.polygons,'use_smooth',1,'?'))
        assert digest(arr(m.shape_keys.key_blocks[TWELVE].data,'co',3))==ref13['arc']['meshes'][m.name]['source']
        yield m,obs,ref6['log'][m.name],ref

def apply(sc,ref6,ref13):
    code=Path(ref13['target']).name[:3]
    candidates=json.loads((D/(code+'解.json')).read_text('utf8'))
    record=dict(meshes={},attempted=0,attemptedMeshes=0,pieces=0,retained=[])
    for m,obs,r6,r9 in targets(sc,ref6,ref13):
        name=m.name
        assert m.name==Path(name).name
        keys=m.shape_keys.key_blocks
        assert keys[-1]==previous(keys) and NAME not in keys
        coords=np.load(D/code/(name+'-C.npy'),allow_pickle=False)
        item=candidates[name]
        assert item['sha']==digest(coords) and item['source']==ref13['arc']['meshes'][name]['sha']
        if item['moved']:
            x=obs[0].shape_key_add(name=NAME,from_mix=False)
            x.relative_key=previous(keys);x.data.foreach_set('co',coords.ravel())
            x.value=1.;m.update()
        assert coords.shape==(len(m.vertices),3)
        record['meshes'][name]=item
        record['attempted']+=len(obs);record['attemptedMeshes']+=1;record['pieces']+=len(obs)
        if record['attemptedMeshes']%40==1 or name in ('TJ06_76cbcefa72367ad','TJ06_c88a8f1507c957b.037'):
            print('V14 RAIL',record['attemptedMeshes'],name,item['lipPeakBeforeDeg'],item['lipPeakAfterDeg'],flush=True)
    bpy.context.view_layer.update()
    return record

def summarize(rows):
    rows=list(rows)
    def total(k):return sum(r[k]*r['objects'] for r in rows)
    def average(k,rms=False):
        w='steps' if rms else 'joins'
        t=sum(r[w]*r['objects']*(r[k]**2 if rms else r[k]) for r in rows)/total(w)
        return round(float(t**.5 if rms else t),5)
    pieces=sum(r['objects'] for r in rows)
    out=dict(meshes=len(rows),attempted=pieces,pieces=pieces,retained=0,arms=total('arms'),
             added=0,addedFaces=0,moved=sum(r['moved'] for r in rows),
             peakMM=max(r['peakMM'] for r in rows),minAreaRatio=min(r['minAreaRatio'] for r in rows),
             minCosine=min(r['minCosine'] for r in rows))
    for suffix in ('BeforeDeg','AfterDeg'):
        for k in ('lipPeak','peakTurn'):out[k+suffix]=max(r[k+suffix] for r in rows)
        for k in ('turnDiffRms','lipDiffRms'):out[k+suffix]=average(k+suffix,True)
        out['meanJoin'+suffix]=average('meanJoin'+suffix)
        out['over'+suffix]=min(r['over'+suffix] for r in rows)
        out['bevelRms'+suffix]=round(float((sum(r['bandEdges']*r['objects']*r['bevelRms'+suffix]**2 for r in rows)/total('bandEdges'))**.5),6)
    out['changedMeshes']=sum(r['moved']>0 for r in rows)
    out['changedPieces']=sum(r['objects'] for r in rows if r['moved'])
    out['risenMeshes']=sum(r['risen'] for r in rows)
    out['restoredMeshes']=sum(r['restored'] for r in rows)
    out['lipDownMeshes']=sum(r['lipPeakBeforeDeg']>r['lipPeakAfterDeg'] for r in rows)
    out['bandEdges']=total('bandEdges')
    out['allImproved']=sum(r['bevelRmsAfterDeg']<r['bevelRmsBeforeDeg'] and r['lipPeakAfterDeg']<r['lipPeakBeforeDeg'] for r in rows)
    for k in ('joins','risen','restored','aboveV10','worse11','worse12','better13','excessExact'):out[k]=total(k)
    out['meanJoinV10Deg']=average('meanJoinV10Deg')
    out['maxExcessDeg']=max(r['maxExcessDeg'] for r in rows)
    out['slopedMin']=min(r['slopedMin'] for r in rows)
    for k in ('peakTurn','lipPeak','bevelRms','lipDiffRms','turnDiffRms'):
        out[k+'UpMeshes']=sum(r[k+'AfterDeg']>r[k+'BeforeDeg'] for r in rows)
    return out

def audit(sc,ref6,ref13,record):
    graph=bpy.context.evaluated_depsgraph_get()
    log=record['meshes'];seen=set()
    for m,obs,r6,r9 in targets(sc,ref6,ref13):
        seen.add(m.name)
        r=log[m.name]
        r13=ref13['arc']['meshes'][m.name]
        assert r['source']==r13['sha'] and r['objects']==len(obs)
        keys=m.shape_keys.key_blocks
        k=keys[-1]
        if r['moved']:assert k.name==NAME and k.relative_key==keys[-2] and keys[-2]==previous(keys)
        else:assert k==previous(keys) and r['sha']==r['source']
        assert k.value==1. and not k.mute
        pts=arr(k.data,'co',3)
        assert digest(pts)==r['sha']
        flat,six,thirteen,faces,edges,sharp,nine,twelve=data(m)
        desc=曲率.frame(flat,six,thirteen,faces,edges,sharp,r6,r9)
        checks=曲率.inspect(thirteen,pts,faces,nine,twelve,desc,r9,r13)
        assert all(r[key]==value for key,value in checks.items()),m.name
        ev=obs[0].evaluated_get(graph).data
        assert len(ev.polygons)==len(m.polygons) and len(ev.vertices)==len(m.vertices)
        assert np.allclose(arr(ev.vertices,'co',3),pts,atol=.000001,rtol=0)
        normals=arr(ev.corner_normals,'vector',3)
        assert np.isfinite(normals).all() and np.min(np.linalg.norm(normals,axis=1))>.90,m.name
    assert set(log)==seen==set(ref6['log'])
    out=summarize(log.values())
    assert out['pieces']==record['attempted']==record['pieces'] and out['meshes']==record['attemptedMeshes']
    return out
