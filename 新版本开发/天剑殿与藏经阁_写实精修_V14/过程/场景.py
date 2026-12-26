from pathlib import Path
import sys,os,math,json,tempfile,bpy,numpy as np,time,shutil
P=Path(__file__).resolve().parent
O=P.parent
V=O.with_name(O.name[:-2]+'13')
B12=O.with_name(O.name[:-2]+'12')
B11=O.with_name(O.name[:-2]+'11')
B10=O.with_name(O.name[:-2]+'10')
B9=O.with_name(O.name[:-2]+'09')
B8=O.with_name(O.name[:-2]+'08')
B7=O.with_name(O.name[:-2]+'07')
B6=O.with_name(O.name[:-2]+'06')
H=O.with_name(O.name[:-2]+'05')
F=O.with_name(O.name[:-2]+'04')
U=O.with_name(O.name[:-2]+'03')
D=Path(r'D:\AppCaches\JianXiu\Architecture\V14-local')
sys.dont_write_bytecode=True
sys.pycache_prefix=str(D/'pycache')
def paths():sys.path[:0]=[str(P),str(V/'过程'),str(B12/'过程'),str(B11/'过程'),str(B10/'过程'),str(B9/'过程'),str(B8/'过程'),str(B7/'过程'),str(B6/'过程'),str(H/'过程'),str(F/'过程'),str(U/'过程')]
paths()
from 分件 import *
import 取景 as view
paths()
assert bpy.app.version[:3]==(5,2,5)
assert Path(bpy.app.tempdir).is_relative_to(D) and Path(tempfile.gettempdir()).is_relative_to(D)
prefs=bpy.context.preferences.filepaths
prefs.temporary_directory=str(D/'temp')
prefs.render_cache_directory=str(D/'render')
prefs.texture_cache_directory=str(D/'cache')
prefs.use_auto_save_temporary_files=False
bpy.context.preferences.edit.use_global_undo=False
def get(path):return json.loads(path.read_text('utf8'))
def save(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
action,k,*args=sys.argv[sys.argv.index('--')+1:]
assert k in ('001','104')
if action in ('组拍','trial'):
 import ctypes as c
 kernel=c.WinDLL('kernel32',use_last_error=True)
 current=c.c_void_p(-1)
 a,b,flags=c.c_size_t(),c.c_size_t(),c.c_uint()
 assert kernel.GetProcessWorkingSetSizeEx(current,c.byref(a),c.byref(b),c.byref(flags))
 # Leave physical headroom for OpenImageDenoise and applications outside this job.
 # More resident texture pages only when physical and commit space both allow it.
 mem=(c.c_ulonglong*8)();mem[0]=64
 assert kernel.GlobalMemoryStatusEx(c.byref(mem))
 room=mem[2]>5*2**30 and mem[4]>13*2**30
 limit=min(b.value,(2280 if room else 1640)*2**20)
 assert kernel.SetProcessWorkingSetSizeEx(current,c.c_size_t(32*2**20),c.c_size_t(limit),4)
 print('Cycles working set in MiB',limit//2**20,flush=True)
ref6=get(B6/'过程'/(k+'回读.json'))
ref=get(V/'过程'/(k+'回读.json'))
src=next(V.glob(k+' *V13.blend'))
assert sha(src)==ref['sha']==get(V/'过程'/'总核验.json')['models'][k]['new']
old={'models':{k:ref['sha']}}
dst=O/src.name.replace('V13','V14')
tmp=D/'work'/dst.name
print('TEMP',bpy.app.tempdir,'RENDER',prefs.render_cache_directory,'SOURCE',src,flush=True)
if action=='sample':
 import 整栱,细弧
 keep=set(ref6['log'])
 with bpy.data.libraries.load(str(src),link=False) as (source,local):
  local.meshes=[m for m in source.meshes if m in keep]
 result=D/'work'/k
 result.mkdir(exist_ok=True)
 assert len(local.meshes)==len(keep)
 for m in local.meshes:
  six=m.shape_keys.key_blocks[整栱.NAME]
  tip=m.shape_keys.key_blocks[-1]
  assert tip.name.startswith(('V12 ·','V13 ·'))
  latest=tip;tip=m.shape_keys.key_blocks['V12 · 原接点与窄棱连续修整']
  np.savez(result/(m.name+'.npz'),v6=arr(six.data,'co',3),flat=arr(six.relative_key.data,'co',3),v13=arr(latest.data,'co',3),v12=arr(tip.data,'co',3),v9=arr(m.shape_keys.key_blocks[细弧.NAME].data,'co',3),tri=arr(m.loops,'vertex_index',1,'i4').reshape(-1,3),edges=arr(m.edges,'vertices',2,'i4'),sharp=arr(m.edges,'use_edge_sharp',1,'?'))
 print('MESHES',len(keep),flush=True)
elif action=='调查':
 import 调查
 调查.capture(globals())
elif action in ('试件','材检'):
 import 试件
 试件.capture(globals())
elif action=='近拍' and len(args)>1 and args[1]=='内侧':
 import 内侧
 内侧.capture(globals())
elif action=='近拍' and len(args)>1 and args[1]=='侧影':
 import 侧影
 侧影.capture(globals())
elif action=='近拍':
 import 接点近拍
 接点近拍.capture(globals())
elif action=='arc':
 import 匀弧
 sc=op(src)
 r=匀弧.apply(sc,ref6,ref)
 print('ARC',匀弧.audit(sc,ref6,ref,r),flush=True)
 save(D/'work'/(k+'样弧.json'),r)
elif action in ('准备','组拍'):
 if action=='组拍':
  import 中性台
  中性台.configure(view)
 if args[1]=='补间':import 侧拍 as 组拍
 else:import 组拍
 assert Path(组拍.__file__).parent==P
 组拍.capture(globals())
else:
 import 制作
 assert Path(制作.__file__).parent==P
 制作.run(globals())
