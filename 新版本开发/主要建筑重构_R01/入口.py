"""R01 分模型构建，单独进程重新打开，临时白色测试光只在拍摄时存在。"""
from pathlib import Path
import bpy,sys,os,math,json,shutil,tempfile,hashlib
from mathutils import Vector
D=Path(r'D:\AppCaches\JianXiu\Architecture\V14-local')
R=Path(__file__).resolve().parent
P=R/'过程'
Q=R/'校样'
sys.dont_write_bytecode=True
sys.pycache_prefix=str(D/'pycache')
sys.path.insert(0,str(R))
assert bpy.app.version[:3]==(5,2,5)
assert Path.cwd()==D and Path(tempfile.gettempdir()).is_relative_to(D)
for p in (P,Q):p.mkdir(exist_ok=True)
import 重构,门塔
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
def identical(a,b):
    if isinstance(a,list) and isinstance(b,list):return len(a)==len(b) and all(identical(x,y) for x,y in zip(a,b))
    if isinstance(a,dict) and isinstance(b,dict):return a.keys()==b.keys() and all(identical(v,b[k]) for k,v in a.items())
    if isinstance(a,(float,int)) and isinstance(b,(float,int)):return abs(a-b)<=.0051
    return a==b
def check():
    sc=bpy.context.scene
    assert not sc.world and not sc.camera and not any(o.type in ('LIGHT','CAMERA') for o in sc.objects)
    assert all(not x.is_missing for x in list(bpy.data.meshes)+list(bpy.data.materials)+list(bpy.data.images))
    for x in bpy.data.images:
        if x.source=='FILE' and x.users and x.filepath:assert x.packed_file,(x.name,x.filepath)
    deps={}
    for lib in bpy.data.libraries:
        src=Path(bpy.path.abspath(lib.filepath)).resolve()
        assert lib.filepath.startswith('//') and src.parent==R/'构件库' and src.name in ('001.blend','104.blend') and not lib.is_missing,lib.filepath
        deps[src.name]=sha(src)
    return deps
action,k,*args=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
setup()
if action=='R01查':
    for code in ('015','016','018'):
        source,=门塔.REVIEW.glob(code+'*.blend')
        with bpy.data.libraries.load(str(source),link=False) as (src,dst):
            names=list(src.objects)
            print(code,len(names),names[:6],[n for n in names if any(t in n for t in ['台基','台明','踏道','塔座','石阶','台座','彩绘门枋'])][:12],flush=True)
            print('CL',src.collections[:14],flush=True)
elif action=='R01取样':
    assert k in ('104','001')
    src=get(重构.V14/'过程'/(k+'回读.json'))
    assert sha(next(重构.V14.glob(k+'*.blend')))==src['sha'] and src['reopened']
    f=重构.STOCK/(k+'.blend')
    assert not f.exists(),f
    r=重构.stock(k)
    j=get(f.with_suffix('.json'))
    assert not any('狮' in n or '獅' in n for n in j)
    r.update(sha=sha(f),source=src['sha'],index=sha(f.with_suffix('.json')))
    save(P/(k+'构件.json'),r)
    print('STOCK',r,flush=True)
else:
    a=重构 if k in 重构.PLAN else 门塔
    title=重构.PLAN[k][0] if a is 重构 else 门塔.NAMES[k]
    dest=R/(k+' '+title+' · 重构 R01.blend')
    tmp=D/'work'/('R01_'+k+'.blend')
    ref=tmp.with_suffix('.json')
    log=P/(k+'回读.json')
    if action=='R01制作':
        first=a.build(k)
        bpy.data.orphans_purge(do_recursive=True)
        sc=bpy.context.scene
        assert sc.world is None
        for lib in bpy.data.libraries:
            name=Path(bpy.path.abspath(lib.filepath)).name
            print('Library',lib.filepath,name,lib.users,flush=True)
            if name not in ('001.blend','104.blend'):
                assert not list(lib.users_id),(lib.filepath, list(lib.users_id)[:2])
                continue
            lib.filepath='//构件库/'+name
        for x in bpy.data.images:
            if x.source=='FILE' and not x.library and x.users and x.filepath and not x.packed_file:x.pack()
        setup()
        assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(tmp),compress=True,relative_remap=False)
        r=dict(code=k,title=title,design=first['design'],file=dest.name,sha=sha(tmp),audit=first,builder=sha(a.__file__))
        save(ref,r)
        print('BUILT',k,first,flush=True)
    elif action=='R01复测':
        r=get(ref)
        assert r['sha']==sha(tmp) and r['builder']==sha(a.__file__)
        assert not dest.exists() or (log.is_file() and sha(dest)==get(log)['sha']) or sha(dest)==r['sha'] or not log.exists() and dest.parent==R and dest.name==r['file']
        shutil.copyfile(tmp,dest)
        assert sha(dest)==r['sha']
        bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=False,use_scripts=False)
        setup()
        bpy.context.view_layer.update()
        r['deps']=check()
        for name,h in r['deps'].items():assert get(P/(Path(name).stem+'构件.json'))['sha']==h
        fresh=a.audit(k)
        for key,x in fresh.items():
            assert identical(json.loads(json.dumps(x)),r['audit'][key]),(key,x,r['audit'][key])
        r.update(audit=fresh,reopened=True)
        save(log,r)
        print('CHECKED',k,fresh,flush=True)
    else:
        assert action=='R01拍'
        r=get(log)
        assert r['reopened'] and r['sha']==sha(dest)
        bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=False,use_scripts=False)
        setup()
        assert check()==r['deps']
        fresh=a.audit(k)
        for key,x in fresh.items():
            if key not in ('bounds','size'):assert identical(json.loads(json.dumps(x)),r['audit'][key]),key
        # Independently project all visible corners, including the last door check.
        xyz=list(zip(*(o.matrix_world@Vector(p) for o in bpy.context.scene.objects if o.type=='MESH' for p in o.bound_box)))
        full=[round(func(c),4) for func in (min,max) for c in xyz]
        assert identical(full,fresh['bounds']) and min(fresh['size'])>3.,(k,full,fresh['bounds'])
        r.update(audit=fresh,measured_by=sha(a.__file__))
        save(log,r)
        import 取景
        取景.capture(r,args or ['整栋','正面'],D,Q,sha,save)
