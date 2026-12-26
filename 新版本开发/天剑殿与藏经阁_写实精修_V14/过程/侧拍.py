"""Camera sets share one subject and use the exact same object visibility across editions."""
from 补间机位 import *
def capture(ctx):
 k,src,dst,args,P,D,O,save,get,old=[ctx[q] for q in 'k src dst args P D O save get old'.split()]
 ver,group,*wanted=args
 f=src if ver=='V13' else dst
 digest=old['models'][k] if ver=='V13' else get(P/(k+'回读.json'))['sha']
 assert sha(f)==digest and ver in ('V13','V14')
 assert group=='补间'
 wood=group=='木'
 labels=['补间']
 if wanted:
  assert set(wanted)<=set(labels)
  labels=wanted
 name=k+'_'+group+'_'+ver
 temp=D/'work'/(name+'.blend')
 meta=temp.with_suffix('.json')
 script=sha(__file__)
 light=sha(view.__file__)
 params=sha(P/'补间机位.py')
 if ctx['action']=='准备':
  if temp.exists() and meta.exists():
   x=get(meta)
   if x['script']==script and x['source']==digest and x['env']['center']==list(view.cams[k]['补间'][1]) and x['sha']==sha(temp):return
  sc=op(f);skip=[];keep=[]
  center=np.array(view.cams[k]['补间'][1])
  limit=5.5 if k=='001' else 4.65
  for o in sc.objects:
   if o.type!='MESH':continue
   lo,hi=np.array(bounds(o))
   dist=np.linalg.norm(np.maximum(0,np.maximum(lo-center,center-hi)))
   reject=dist>limit
   reject|=hi[2]<center[2]-2.45 or lo[2]>center[2]+3.0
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
 # Re-centre the same fixed neutral test panels for this remote bay.
 # Exposures, flux, size and sun are unchanged. Identical for both editions.
 center=np.array(view.cams[k]['补间'][1])
 orig=np.array((-124.59,-129.71,5.5) if k=='001' else (174.24,-51.28,5.5))
 for o in sc.objects:
  if o.type!='LIGHT' or o.data.type!='AREA':continue
  x,y,z=np.array(o.location)-orig
  o.location=center+np.array((x,y,z) if k=='001' else (-y,x,z))
  view.aim(o,center)
 sc.cycles.device='CPU';sc.cycles.denoiser='OPENIMAGEDENOISE';sc.cycles.denoising_use_gpu=False
 sc.cycles.use_auto_tile=True;sc.cycles.tile_size=512
 target=heroes[k]
 assert target in keep
 obj=sc.objects[target]
 print('FOCUS',target,obj.data.name,flush=True)
 if ver=='V14':
  record=get(P/(k+'回读.json'))['arc']['meshes'][obj.data.name]
  key=obj.data.shape_keys.key_blocks[-1]
  assert hashlib.sha256(arr(key.data,'co',3).tobytes()).hexdigest()==record['sha']
  save(P/(k+'补间.json'),dict(name=target,mesh=obj.data.name,shape=key.name,sha=record['sha'],model=digest))
 print('CYCLES',sc.cycles.device,sc.cycles.denoiser,sc.cycles.tile_size,flush=True)
 for label in labels:
  seat=k+'_'+label+'_'+ver
  img=O/'校样'/(seat+'.png');meta=img.with_suffix('.json')
  cfg=settings(k,label)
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
