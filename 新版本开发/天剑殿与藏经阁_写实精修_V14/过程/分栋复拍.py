from pathlib import Path
import 配额
import os,sys,time,subprocess,shutil,ctypes
D=Path(r'D:\AppCaches\JianXiu\Architecture\V14-local')
P=Path(__file__).parent.resolve()
B=Path(r'D:\MocapStudio_R3\runtime\blender.exe')
assert Path(os.environ["TEMP"])==D/'temp' and all(Path(os.environ[k]).is_relative_to(D) for k in ['LOCALAPPDATA','TMP','APPDATA','CUDA_CACHE_PATH','OPTIX_CACHE_PATH','BLENDER_USER_CONFIG','BLENDER_USER_CACHE'])
def meters():
 m=(ctypes.c_ulonglong*8)()
 m[0]=64
 assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
 return [round(shutil.disk_usage(i+':/').free/2**30,2) for i in 'CDE']+[round(m[i]/2**30,2) for i in [2,4]]
def run(args):
 log=D/'logs'/('_'.join(args)+'.log')
 stable=0
 assert args[0]=='R01拍'
 for _ in range(900):
  start=meters()
  # Wait for a sustained return to normal memory and disk usage.
  # With the system-managed page file already expanded, require ample
  # committed headroom before starting. Never target C for scratch.
  # Guard total memory and disk fluctuations. A single child runs at a time.
  light=args[0] in ('组拍','近拍','准备','R01拍','R01制作','R01复测','R01取样','试件','sample','材检')
  tiny=args[0] in ('sample','近拍','试件','材检','调查')
  lean=start[4]>=(3.1 if tiny else (5.5 if light else 6.25))
  safe=start[0]>=1.75 and start[1]>25 and start[2]>15 and start[3]>=4.45 and start[4]>=7.22
  stable=stable+1 if safe else 0
  if stable>=4:break
  if _%15==0:print('WAIT',args,start,flush=True)
  time.sleep(1)
 else: raise RuntimeError('low headroom before start')
 print('RUN',args,start,flush=True)
 with log.open('wb') as f:
  threads=('16' if start[4]<9. else '22') if args[0] in ('近拍','组拍','arc','试件','R01拍') else '6'
  script=P/'场景.py'
  if args[0].startswith('R01'):script=P.parent.parent/'主要建筑重构_R01'/'入口.py'
  env=dict(os.environ)
  if start[0]<3.65 or start[4]<9. or attempt>0:
   env['JX_CPU_ONLY']='1'
   print('Use CPU to fit physical/commit limits',flush=True)
  job=subprocess.Popen([str(B),'-b','--factory-startup','--disable-autoexec','-t',threads,'--python-exit-code','23','-P',str(script),'--',*args],cwd=D,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS,env=env)
  pressure=0
  low=start
  tick=0
  h=None
  try:
   h=配额.limit(job,min(start[4]-2.12,6.95))
   # Restrict only this child, never the system or a user application.
   # Leave headroom for the OS, even when the file cache has been reclaimed.
   size=int((.58 if args[0]=='sample' else max(.86,min(2.25,start[3]-1.2)))*2**30)
   ceiling=size
   lim=ctypes.WinDLL('kernel32',use_last_error=True).SetProcessWorkingSetSizeEx
   lim.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_size_t,ctypes.c_uint32]
   if not lim(int(job._handle),32*2**20,size,4):
    raise ctypes.WinError(ctypes.get_last_error())
   print('Resident cap MiB',size//2**20,flush=True)
   while job.poll() is None:
    time.sleep(.095)
    v=meters()
    tick+=1
    if tick%80==0:print('FREE',v,flush=True)
    low=list(map(min,zip(v,low)))
    # Trim only the current Blender job as soon as physical headroom
    # begins to fall, before the independent hard stop is reached.
    if tick%4==0 and job.poll() is None:
     lower=min(ceiling,896*2**20)
     if v[3]<1.16:
      limit=max(lower,size-int(max(.16,1.35-v[3])*2**30))
     elif v[3]>2.0:
      limit=min(ceiling,size+96*2**20)
     else:limit=size
     if limit!=size and lim(int(job._handle),32*2**20,limit,4):size=limit
    pressure=pressure+1 if v[3]<.65 else 0
    m=(ctypes.c_ulonglong*8)();m[0]=64;ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    reserve=1.94 if tiny else 2.26
    if pressure>=30 or any(a<b for a,b in zip(v,[max(1.65,start[0]-.09),18,14,.90,2.05])):
     raise RuntimeError(('low headroom',v))
    if tick>=5400:raise RuntimeError(('timeout',args))
  finally:
   if job.poll() is None: job.kill();job.wait()
   配额.close(h)
 print('EXIT',job.returncode,'floor',low,'log',log,flush=True)
 if job.returncode:
  print(log.read_text(encoding='utf-8',errors='replace')[-1250:])
  raise SystemExit(1)
if __name__=="__main__":
 ready=set()
 for a in sys.argv[1:]:
  args=a.split('+')
  prepare={'shot':'stage','组拍':'准备'}.get(args[0])
  if args[0]=='组拍' and len(args)>4:
   group=tuple(args[1:4])
   todo=[]
   if group not in ready:
    todo.append([prepare]+args[1:4]);ready.add(group)
   todo += [args]
  else:todo=[[prepare]+args[1:],args] if prepare else [args]
  for part in todo:
   for attempt in range(8):
    try:
     run(part);break
    except RuntimeError as err:
     if 'low headroom' not in str(err) or attempt==15 or attempt>=6:raise
     print('STOP',part,str(err),flush=True);time.sleep(8)
