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
B=R.parent/'主要建筑重构_R02'
sys.path[:0]=[str(R),str(B),str(OLD)]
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
action,k,mode=sys.argv[sys.argv.index('--')+1:]
setup()
source=next(B.glob(k+' *.blend'))
dest=R/source.name.replace('R02','R03')
spec=get(B/'过程'/(k+'_回读.json'))
assert spec['reopened'] and sha(source)==spec['sha']
def library_check(path,h):
    stat=path.stat()
    stamp=[str(path),h,stat.st_size,stat.st_mtime_ns]
    tag=D/'cache'/('v_'+hashlib.sha256(str(path).encode()).hexdigest()+'.json')
    if not tag.exists() or get(tag)!=stamp:
        assert sha(path)==h
        save(tag,stamp)
for name,h in spec['deps'].items():
    for parent in (R,B):library_check(parent/'构件库'/name,h)
if action=='inspect':
    s=read(source)
    def row(o):
        return [o.name,box([o]),o.get('构造',o.get('R01_门塔','')),o.get('母件',''),[m.name for m in o.material_slots],o.users_collection[0].name,o.get('檐序',0),len(o.data.polygons)]
    items=[row(o) for o in visible(s)]
    save(P/(k+'_测量.json'),items)
    print('MEASURE',k,len(items),flush=True)
else:
    import 工序
    工序.execute(globals())
