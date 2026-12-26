from pathlib import Path
import bpy,hashlib,math,shutil,json
from mathutils import Vector
import 重构 as h, 门塔 as t
import 材作深化
def audit(k):
    s=bpy.context.scene
    record=(h if k in h.PLAN else t).audit(k)
    assert not s.world and not s.camera
    assert not any(o.type in ('LIGHT','CAMERA') for o in s.objects)
    assert not any(o.hide_render for o in s.objects if o.type=='MESH')
    assert all(not x.is_missing for x in list(bpy.data.meshes)+list(bpy.data.materials)+list(bpy.data.images))
    for im in bpy.data.images:
        if im.source=='FILE' and im.users and im.filepath:
            assert im.packed_file,im.name
    for lib in bpy.data.libraries:
        assert lib.filepath.replace('\\','/') in ('//构件库/001.blend','//构件库/104.blend') and not lib.is_missing,lib.filepath
    def digest():
        stamp=hashlib.sha256()
        for o in sorted(s.objects,key=lambda o:o.name):
            if o.type!='MESH':continue
            assert len(o.data.polygons)>0
            values=[int(round(x*1000)) for row in o.matrix_world for x in row]
            stamp.update(str((o.name,o.data.name,len(o.data.vertices),len(o.data.polygons),[j.material.name if j.material else '' for j in o.material_slots])).encode())
        return stamp.hexdigest()
    record['geometrySlots']=digest()
    record['overrides']=sum(1 for o in s.objects if o.type=='MESH' for slot in o.material_slots if slot.material and slot.material.get('R02分材'))
    return record
def create(env):
    globals().update({n:v for n,v in env.items() if not n.startswith('_')})
    spec=get(OLD/'过程'/(k+'回读.json'))
    assert spec['reopened'] and sha(old)==spec['sha']
    sc=read(old)
    for f,hash0 in spec['deps'].items():assert sha(R/'构件库'/f)==hash0
    before=audit(k)
    assert before['objects']==spec['audit']['objects'] and before['plaque']==spec['audit']['plaque']
    if k in h.PLAN: import 院阁深化 as detail
    else:import 塔坊深化 as detail
    changes=detail.refine(k)
    if k in h.PLAN:
        changes['wedges']=材作深化.wedges(k)
    changes['materials']=材作深化.kiln(k)
    print('ADDED',changes,flush=True)
    pivot,=[o for o in sc.objects if o.get('R01')==k]
    pivot['R02']=k
    sc['制作版本']='R02 · 形制与构造复审'
    sc['来源']=old.name
    sc['放样深化']=changes.get('design','')
    sc['材作基准']='天剑殿双匾 / 迎泽式藏经阁 · V14'
    for cl in bpy.data.collections:
        if not cl.library:cl.name=cl.name.replace(' · R01',' · R02')
    for lib in bpy.data.libraries:
        lib.filepath='//构件库/'+Path(bpy.path.abspath(lib.filepath)).name
    bpy.context.view_layer.update()
    record=audit(k)
    assert all(before[name]==record[name] for name in ('plaque','posts','eaves'))
    assert record['objects']>before['objects'] or record['faces']>before['faces']
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=='VIEW_3D':
                sp=a.spaces.active
                sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
                sp.overlay.show_overlays=False
                sp.region_3d.view_distance=max(record['size'])*1.62
                sp.region_3d.view_rotation=Vector((-.38,.88,-.25)).to_track_quat('-Z','Y')
                sp.region_3d.view_location=(Vector(record['bounds'][:3])+Vector(record['bounds'][3:]))*.5
    tmp=D/'work'/dest.name
    setup()
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(tmp),compress=True,relative_remap=False)
    assert dest.parent==R and dest.stem.endswith('R02')
    if dest.exists():
        r=get(P/(k+'_制作.json'))
        assert r['sha']==sha(dest)
    shutil.copyfile(tmp,dest)
    assert sha(tmp)==sha(dest)
    data=dict(code=k,title=spec['title'],source=spec['file'],sourceSha=spec['sha'],file=dest.name,sha=sha(dest),deps=spec['deps'],baseline=before,audit=record,changes=changes,driver=sha(__file__),craft=sha(材作深化.__file__),script=sha(detail.__file__))
    save(P/(k+'_制作.json'),data)
    print('BUILT',dest,record['objects'],record['faces'],flush=True)
def verify(env,sc):
    globals().update({n:v for n,v in env.items() if not n.startswith('_')})
    data=get(P/(k+'_制作.json'))
    assert data['sha']==sha(dest)
    for f,hash0 in data['deps'].items():assert sha(R/'构件库'/f)==hash0
    for lib in bpy.data.libraries:
        assert Path(bpy.path.abspath(lib.filepath)).resolve().parent==(R/'构件库').resolve()
    now=audit(k)
    for key in ('objects','meshes','faces','posts','eaves','plaque','geometrySlots','overrides'):
        assert data['audit'][key]==now[key],(key,data['audit'][key],now[key])
    assert max(abs(a-b) for a,b in zip(data['audit']['bounds'],now['bounds']))<.002
    data['reopened']=True;data['audit']=now
    save(P/(k+'_回读.json'),data)
    print('VERIFY',k,now['objects'],now['geometrySlots'],flush=True)

