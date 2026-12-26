from pathlib import Path
import bpy,math,os,shutil,json,sys,subprocess
from mathutils import Vector,Matrix,Euler
# 首檐两坡相交的中线。仅在原件校样进程平移到同一个柱网原点，不改变实物比例。
yc={'002':-172.86029,'003':-108.4009,'005':-96.10999,'006':-166.9297,'009':-160.84109,'010':-155.44878,'013':-96.33639,'014':-86.05515,'015':-11.41003,'016':2.79077,'017':0,'018':-187.75168}
# 近拍以真实米数定横向视野，固定三版的瞄准点、轴向、焦长及光照。
# x y z 横向视野 方位 俯角
focus={'002':(-2.2,-4.05,3.54,10.2,-14,0),'003':(0,-5,4.52,14.7,12,4),
 '005':(1.38,-4.75,2.95,10.7,16,2),'006':(0,-4,3.15,10.9,-12,1),
 '009':(2,-3.55,3.05,9.3,18,1),'010':(-2.25,-3.65,3.1,9.2,-19,0),
 '013':(0,-4.07,5.25,10,14,-4),'014':(0,-4.07,7,13.4,-12,1),
 '015':(0,-7.95,7.44,17,19,-2),'016':(0,-6.85,7.,14.1,-19,-3),
 '017':(1.9,-.15,14.93,15.1,21,-4),'018':(-1.7,-.05,6.27,10.4,-18,-3)}
def rig(s):
    s.render.engine='CYCLES';s.render.use_persistent_data=not mode.startswith('缓存')
    c=s.cycles
    c.device='CPU'; c.denoiser='OPENIMAGEDENOISE';c.denoising_use_gpu=False
    c.samples=14;c.seed=104;c.use_denoising=True;c.use_adaptive_sampling=False
    if hasattr(c,'use_bvh_compact'):c.use_bvh_compact=True
    if hasattr(c,'use_bvh_spatial_split'):c.use_bvh_spatial_split=False
    c.max_bounces=4;c.diffuse_bounces=2;c.glossy_bounces=2;c.transmission_bounces=3;c.transparent_max_bounces=6
    c.use_auto_tile=True;c.tile_size=512
    s.render.use_simplify=True;s.render.simplify_subdivision_render=4
    c.texture_limit_render='1024' if k!='017' else '2048'
    free=int(subprocess.check_output(['nvidia-smi','--query-gpu=memory.free','--format=csv,noheader,nounits'],creationflags=subprocess.CREATE_NO_WINDOW).decode().strip())
    if free>4860 and not os.getenv('JX_CPU_ONLY'):
        prefs=bpy.context.preferences.addons['cycles'].preferences
        backend=os.getenv('JX_RENDER_BACKEND','OPTIX')
        assert backend in ('OPTIX','CUDA')
        prefs.compute_device_type=backend;prefs.refresh_devices()
        for dev in prefs.devices:dev.use=(dev.type==backend)
        if any(d.use for d in prefs.devices):c.device='GPU'
        print('Backend',backend,flush=True)
    print('GPU MiB',free,'render device',c.device,flush=True)
    s.render.resolution_percentage=100;s.render.pixel_aspect_x=1;s.render.pixel_aspect_y=1
    s.render.film_transparent=False;s.render.use_compositing=False;s.render.use_sequencer=False;s.render.use_border=False
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8';s.render.image_settings.compression=28
    s.display_settings.display_device='sRGB'
    s.view_settings.view_transform='AgX';s.view_settings.exposure=0;s.view_settings.gamma=1;s.view_settings.look='None';s.view_settings.use_curve_mapping=False
    s.world=bpy.data.worlds.new('白色环境 · 临时')
    s.world.color=(.69,.69,.69)
    if s.world.node_tree:
        bg=next(x for x in s.world.node_tree.nodes if x.type=='BACKGROUND')
        bg.inputs[0].default_value=(.69,.69,.69,1.)
    sun=bpy.data.lights.new('中性测光','SUN')
    sun.energy=2.2;sun.angle=.18
    lamp=bpy.data.objects.new('中性测光',sun)
    s.collection.objects.link(lamp)
    lamp.rotation_euler=Vector((.62,.73,-1.)).to_track_quat('-Z','Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=2200,location=(0,0,-.004))
    g=bpy.context.object;g.name='投影测试板'
    mat=bpy.data.materials.new('中灰测试板');mat.diffuse_color=(.42,.42,.42,1)
    g.data.materials.append(mat)
    cam=bpy.data.objects.new('临时校样',bpy.data.cameras.new('临时校样'))
    s.collection.objects.link(cam);s.camera=cam
    cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=36.;cam.data.clip_end=1600
    return cam
def shoot(label,f):
    import 测试台 as studio
    os.environ['JX_TEX']='2048' if k=='017' else '1024'
    staged=D/'work'/(k+'_'+label+'_photo.blend')
    record=staged.with_suffix('.json')
    def signature(sc):
        objs=visible(sc)
        return {'bounds':box(objs),'objects':len(objs),'faces':sum(len(o.data.polygons) for o in objs),
         'mats':sorted([m.name for o in objs for m in o.material_slots if m.material]),
         'textures':sorted([sha(Path(bpy.path.abspath(im.filepath,library=im.library))) for im in bpy.data.images
            if im.source=='FILE' and im.filepath and im.users and not im.packed_file and not im.use_fake_user])}
    if mode.startswith('缓存'):
        ticket=get(record)
        assert label=='R01' and ticket['source']==sha(f) and ticket['hash']==sha(staged)
        for lib,h in ticket['deps'].items():assert sha(f.parent/'构件库'/lib)==h
        s=read(staged)
        assert not any(lib.is_missing for lib in bpy.data.libraries)
        observed=signature(s)
        for key in observed:assert ticket['signature'][key]==observed[key],(key,str(observed[key])[:120],str(ticket['signature'][key])[:120])
        return camera_render(label,f,s,Vector((0,0,0)),ticket['sources'])
    s=read(f)
    for o in list(s.objects):
        if o.type in ('CAMERA','LIGHT') or o.name=='摄影地面':bpy.data.objects.remove(o,do_unlink=True)
    bpy.context.view_layer.update()
    offset=Vector((0,0,0))
    if label=='原件':
        record=get(P/(k+'_inspect.json'))
        assert record['sha']==sha(f)
        b=record['bounds'];offset=Vector((-(b[0]+b[3])*.5,-yc[k],0))
        for o in s.objects:
            if not o.parent:o.matrix_world=Matrix.Translation(offset)@o.matrix_world
        bpy.context.view_layer.update()
    elif label=='R02':
        import 成品
        成品.verify(globals(),s)
    elif label=='R01':assert sha(f)==get(OLD/'过程'/(k+'回读.json'))['sha']
    print('Preparing',label,k,box(visible(s)),flush=True)
    if label=='R01' and os.getenv('JX_METADATA'):
        from collections import Counter
        def meta(m):
            nodes=m.node_tree.nodes if m.node_tree else []
            return dict(name=m.name,users=m.users,library=m.library.name if m.library else '',keys=list(m.keys()),attributes=[n.attribute_name for n in nodes if n.type=='ATTRIBUTE'],images=[n.image.name for n in nodes if n.type=='TEX_IMAGE' and n.image],bsdf=[{i.name:(i.links[0].from_node.name if i.is_linked else str(i.default_value)) for i in n.inputs if i.name in ('Base Color','Normal','Roughness','Metallic')} for n in nodes if n.type=='BSDF_PRINCIPLED'])
        save(P/(k+'_材作.json'),dict(mats=[meta(m) for m in bpy.data.materials if m.users],items=[(o.name,box([o]),o.get('构造',o.get('R01_门塔','')),o.get('母件',''),[a.name for a in o.data.attributes],[i.material.name if i.material else '' for i in o.material_slots]) for o in visible(s) if (any(i in o.name for i in ('屋','瓦','吻身','山花','山面','脊','雕','门','正阶','直棂','经架','廊灯','灯身','壁','书','匾','正面','朝阳','檐口')) and not ('柱头' in o.name and '门' not in o.name))][:460]))
    if bpy.data.libraries or any(im.packed_file for im in bpy.data.images):
        sources=studio.streams(D,sha)
    else:
        sources={}
        for im in bpy.data.images:
            if im.source=='FILE' and im.users and im.filepath:
                fp=Path(bpy.path.abspath(im.filepath))
                assert fp.is_file(),fp
                sources[im.name]=sha(fp)
    if label=='R02':studio.local_slots(s)
    studio.shared_keys(s)
    if k in ('015','016'):studio.shared_bevels(s)
    if mode=='准备':
        assert label=='R01' and not any(o.library or o.data.library for o in visible(s))
        check=signature(s)
        print('Standalone photo',k, label, len(bpy.data.meshes),sum(len(m.polygons) for m in bpy.data.meshes),flush=True)
        setup()
        assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(staged),compress=True,relative_remap=True,copy=True)
        save(record,dict(source=sha(f),hash=sha(staged),signature=check,sources=sources,deps=get(OLD/'过程'/(k+'回读.json'))['deps']))
        return
    return camera_render(label,f,s,offset,sources)
def camera_render(label,f,s,offset,sources):
    objs=visible(s)
    points=[o.matrix_world@Vector(p) for o in objs for p in o.bound_box]
    cam=rig(s)
    base=get(OLD/'校样'/(k+'_整栋.json'))['config']
    preset=P/(k+'_镜位.json')
    if not preset.exists():
        assert label=='原件'
        eye=Vector(base['pos']);rot=Euler(base['rot'])
        v=rot.to_matrix()@Vector((0,0,1))
        lens=base['lens']
        inv=rot.to_matrix().transposed()
        co=[inv@(p-eye) for p in points]
        dist=max(a.z+max(abs(a.x),abs(a.y)*base['w']/base['h'])*lens/(18*.92) for a in co)
        eye+=v*max(.35,dist)
        x,y,z,span,az,el=focus[k]
        az,el=map(math.radians,(az,el))
        axis=Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))
        near=Vector((x,y,z))+axis*(span*64/36.)
        save(preset,{'整栋':dict(pos=list(eye),rot=list(rot),lens=lens,w=round(base['w']*1.25),h=round(base['h']*1.25)),
          '近景':dict(pos=list(near),rot=list((-axis).to_track_quat('-Z','Y').to_euler()),lens=64,w=1536,h=1024)})
    configs=get(preset)
    fingerprint=sha(f)
    for shot,cfg in configs.items():
        name=k+'_'+shot+'_'+label
        if mode not in ('full',shot,'缓存双景','缓存'+shot):continue
        cam.location=Vector(cfg['pos']);cam.rotation_euler=Euler(cfg['rot']);cam.data.lens=cfg['lens']
        s.render.resolution_x=cfg['w'];s.render.resolution_y=cfg['h']
        bpy.context.view_layer.update()
        limit=0.
        if shot=='整栋':
            inv=cam.matrix_world.inverted()
            local=[inv@p for p in points]
            limit=max(max(abs(t.x),abs(t.y)*cfg['w']/cfg['h'])*cfg['lens']/(-18*t.z) for t in local)
            assert limit<.999,(name,limit)
        cfg.update(world=.69,sun=2.2,dir=[.62,.73,-1],seed=104,exposure=0,display='AgX',look='None',samples=s.cycles.samples,items='m',sensor=36)
        destpic=Q/(name+'.png')
        temp=D/'render'/(name+'.png')
        s.render.filepath=str(temp)
        print('RENDER',name,cfg,'frame coverage',limit,flush=True)
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        shutil.copyfile(temp,destpic)
        assert sha(temp)==sha(destpic)
        save(P/(name+'.json'),dict(source=str(f),sha=fingerprint,frame=limit,offset=list(offset),config=cfg,device=s.cycles.device,texture_limit=s.cycles.texture_limit_render,image=sha(destpic),sources=sources))
        print('SAVED',name,flush=True)
def execute(env):
    globals().update({k:v for k,v in env.items() if not k.startswith('_')})
    if action=='build':
        import 成品
        成品.create(globals())
    else:
        if action=='R02' and k in ('002','003','005','006','009','010','013','014'):
            assert get(P/(k+'_制作.json'))['script']==sha(R/'院阁深化.py'), '请先对脚本变动重新放样'
        shoot(action,{'原件':source,'R01':old,'R02':dest}[action])

