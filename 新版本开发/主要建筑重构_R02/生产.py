from pathlib import Path
import bpy,sys,os,math,json,shutil,tempfile,hashlib,time,collections
from mathutils import Vector,Matrix
D=Path(os.environ['JX_D'])
R=Path(os.environ['JX_ART_ROOT'])
OLD=R.parent/'主要建筑重构_R01'
AAA=R.parents[1]/'TianJianZong_AAA'
REF=AAA/'reviews'/'全宗逐栋新旧并置'/'逐栋审核'
P=R/'过程'
Q=R/'校样'
sys.dont_write_bytecode=True
sys.pycache_prefix=str(D/'pycache')
sys.path[:0]=[str(R),str(OLD)]
assert bpy.app.version[:3]==(5,2,5)
assert Path.cwd()==D and Path(tempfile.gettempdir()).is_relative_to(D)
def setup():
    prefs=bpy.context.preferences.filepaths
    prefs.temporary_directory=str(D/'temp')
    prefs.render_cache_directory=str(D/'render')
    prefs.texture_cache_directory=str(D/'cache')
    prefs.use_auto_save_temporary_files=False
    prefs.save_version=0
    bpy.context.preferences.edit.use_global_undo=False
    assert Path(bpy.app.tempdir).is_relative_to(D)
def sha(f):
    with open(f,'rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def save(f,r):f.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')
def get(f):return json.loads(f.read_text('utf8'))
def read(f):
    bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    setup()
    bpy.context.view_layer.update()
    return bpy.context.scene
def visible(sc):
    return [o for o in sc.objects if o.type=='MESH' and not o.hide_render and o.name in bpy.context.view_layer.objects]
def box(objects):
    xyz=list(zip(*(o.matrix_world@Vector(p) for o in objects for p in o.bound_box)))
    return [round(func(c),5) for func in (min,max) for c in xyz]
def info(sc):
    v=visible(sc)
    return dict(bounds=box(v),objs=len(v),mesh=len(set(o.data for o in v)),polys=sum(len(m.polygons) for m in set(o.data for o in v)),faces=sum(len(o.data.polygons) for o in v),types=dict(collections.Counter(o.type for o in sc.objects)),libs=[str(i.filepath) for i in bpy.data.libraries],sourceimgs=dict(collections.Counter('pack' if im.packed_file else 'ext' for im in bpy.data.images if im.source=='FILE' and im.users)),roots=[(o.name,tuple(round(t,3) for t in o.location),[round(math.degrees(t),3) for t in o.rotation_euler]) for o in sc.objects if not o.parent][:8],plaque=[(o.name,box([o])) for o in v if '匾' in o.name or '额心' in o.name][:10],mats=list(collections.Counter(sl.material.name for o in v for sl in o.material_slots if sl.material).most_common(36)),cols=[(cl.name,cl.hide_render,len(cl.objects)) for cl in bpy.data.collections][:12],dim=[(o.name,box([o])) for o in sorted(v,key=lambda x:-max(x.dimensions))[:8]])
action,k,mode=sys.argv[sys.argv.index('--')+1:]
setup()
source=next(REF.glob(k+'*.blend')) if k!='017' else AAA/'建筑模板库'/'017_全石雕校正'/'天剑宗_017全石雕牌坊.blend'
old=next(OLD.glob(k+'*.blend'))
dest=R/old.name.replace('R01','R02')
if action in ('inspect','look'):
    f=source if action=='inspect' else old
    sc=read(f)
    stat=info(sc)
    stat.update(source=str(f),sha=sha(f))
    save(P/(k+'_'+action+'.json'),stat)
    print(k,stat['bounds'],stat['objs'],stat['polys'],flush=True)
else:
    import 工序
    工序.execute(globals())

