"""Camera sets share one subject and use the exact same object visibility across editions."""
from 拍摄 import *
def capture(ctx):
 k,src,dst,args,P,D,O,save,get,old=[ctx[q] for q in 'k src dst args P D O save get old'.split()]
 ver,group,*wanted=args
 f=src if ver=='V13' else dst
 digest=old['models'][k] if ver=='V13' else get(P/(k+'回读.json'))['sha']
 assert sha(f)==digest and ver in ('V13','V14')
 assert group=='木'
 wood=group=='木'
 labels=['弧口','斜面','斗栱','檐下']
 if wanted:
  assert set(wanted)<=set(labels)
  labels=wanted
 name=k+'_'+group+'_'+ver
 temp=D/'work'/(name+'.blend')
 meta=temp.with_suffix('.json')
 script=sha(__file__)
 light=sha(view.__file__)
 params=sha(P/'拍摄.py')
 if ctx['action']=='准备':
  if temp.exists() and meta.exists():
   x=get(meta)
   if x['script']==script and x['source']==digest and x['sha']==sha(temp):return
  sc=op(f);skip=[];keep=[]
  center=np.array(view.cams[k]['斗栱' if wood else '脊侧'][1])
  limit=(8.5 if k=='001' else 5.85) if wood else 8.0
  for o in sc.objects:
   if o.type!='MESH':continue
   lo,hi=np.array(bounds(o))
   dist=np.linalg.norm(np.maximum(0,np.maximum(lo-center,center-hi)))
   reject=dist>limit
   if wood:
    reject|=hi[2]<3.20 or lo[2]>(11.8 if k=='001' else 9.4)
   else:reject|=hi[2]<5.9
   if reject:skip.append(o)
   else:keep.append(o.name)
  bpy.data.batch_remove(ids=skip)
  bpy.data.orphans_purge(do_recursive=True);bpy.context.view_layer.update()
  env=dict(radius=limit,center=list(center),meshes=len(keep),setHash=hashlib.sha256(json.dumps(sorted(keep)).encode()).hexdigest())
  print('GROUP',name,env,flush=True)
  bpy.context.preferences.filepaths.save_version=0
  assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(temp),compress=True,relative_remap=False)
  save(meta,dict(source=digest,env=env,sha=sha(temp),script=script))
  return
 r=get(meta);assert r['source']==digest and r['sha']==sha(temp) and r['script']==script
 sc=op(temp)
 env=r['env']
 keep=[o.name for o in sc.objects if o.type=='MESH']
 assert env['setHash']==hashlib.sha256(json.dumps(sorted(keep)).encode()).hexdigest()
 print('GROUP',name,env,flush=True)
 cam=view.stage(sc);sc.render.use_persistent_data=True
 sc.cycles.device='CPU';sc.cycles.denoiser='OPENIMAGEDENOISE';sc.cycles.denoising_use_gpu=False
 sc.cycles.use_auto_tile=True;sc.cycles.tile_size=512
 print('CYCLES',sc.cycles.device,sc.cycles.denoiser,sc.cycles.tile_size,flush=True)
 for label in labels:
  seat=k+'_'+label+'_'+ver
  img=O/'校样'/(seat+'.png');meta=img.with_suffix('.json')
  cfg=settings(k,label)
  if ver=='V13':
   orig=ctx['V']/'校样'/img.name
   j=get(orig.with_suffix('.json'))
   assert j==get(ctx['V']/'过程'/'总核验.json')['views'][k+'_'+label]['images'][1]
   assert j['source']==digest and j['env']==env and j['config']==cfg and j['light']==light and sha(orig)==j['image']
   shutil.copyfile(orig,img);save(meta,j);continue
  assert cfg['device']==sc.cycles.device and cfg['denoise']==sc.cycles.denoiser and cfg['tile']==sc.cycles.tile_size
  if img.exists() and meta.exists():
   j=get(meta)
   if j['source']==digest and j['config']==cfg and j['image']==sha(img) and j['script']==script and j['env']==env and j['params']==params and j['light']==light:continue
  cam.location=cfg['pos'];view.aim(cam,cfg['tar']);cam.data.lens=cfg['lens'];cam.data.shift_y=cfg['shift']
  sc.cycles.samples=cfg['samples'];sc.cycles.texture_limit_render=str(cfg['texLimit'])
  sc.render.resolution_x=cfg['w'];sc.render.resolution_y=cfg['h']
  dest=D/'render'/(seat+'.png')
  sc.render.filepath=str(dest)
  assert Path(bpy.app.tempdir).is_relative_to(D)
  bpy.context.view_layer.update()
  started=time.monotonic()
  assert 'FINISHED' in bpy.ops.render.render(write_still=True)
  data=dict(config=cfg,source=digest,env=env,script=script,params=params,light=light,image=sha(dest),seconds=round(time.monotonic()-started,2))
  shutil.copyfile(dest,img);assert sha(img)==data['image'];save(meta,data)
  print('FINISHED',seat,data['seconds'],flush=True)
