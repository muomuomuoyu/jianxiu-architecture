"""R03 各栋独立放样、回读与固定投影对照。摄影状态从不写回文件。"""
from pathlib import Path
import math,bpy,sys,os,json,shutil,hashlib,subprocess,importlib,collections
from mathutils import Vector,Matrix,Euler
def catalog(s):
    objs=[o for o in s.objects if o.type=='MESH']
    assert objs and all(not o.hide_render and not o.data.is_missing for o in objs)
    assert not any(o.type in ('CAMERA','LIGHT') for o in s.objects)
    assert not any(i.is_missing for i in list(bpy.data.materials)+list(bpy.data.images) if i.users)
    meshes={o.data for o in objs}
    used=set()
    counts=collections.Counter()
    for o in objs:
        assert all(math.isfinite(x) for v in o.matrix_world for x in v) and abs(o.matrix_world.to_3x3().determinant())>1e-12,o.name
        counts[o.users_collection[0].name]+=1
        used.update(a.material for a in o.material_slots if a.material)
    assert all(o.data.polygons for o in objs)
    digest=hashlib.sha256()
    for o in sorted(objs,key=lambda o:o.name):
        digest.update(str([o.name,len(o.data.vertices),len(o.data.polygons),[j.name for j in o.material_slots]]).encode())
    txt=sorted([(o.get('阅读位次',0),o.get('题字','')) for o in objs if o.get('题字')])
    bad=[]
    for m in meshes:
        if any(mat and mat.get('V04木作') for mat in m.materials):
            if not all(m.attributes.get(attr) for attr in ('V05_料心','V05_纵轴','V05_横轴')):bad.append(m.name)
    bounds=box(objs)
    assert bounds[2]>=-.06,(k,bounds)
    return dict(objects=len(objs),meshes=len(meshes),faces=sum(len(o.data.polygons) for o in objs),
         uniqueFaces=sum(len(m.polygons) for m in meshes),materials=len(used),text=txt,bounds=bounds,
         size=[round(bounds[i+3]-bounds[i],4) for i in range(3)],missingAxes=sorted(bad),groups=dict(counts),signature=digest.hexdigest())
def cover(s,cfg):
    inv=Euler(cfg['rot']).to_matrix().transposed()
    camera=Vector(cfg['pos'])
    coeff=cfg['lens']/18.0
    lx=ly=0.
    for o in visible(s):
        for p in o.bound_box:
            q=inv@(o.matrix_world@Vector(p)-camera)
            assert q.z<-.1
            lx=max(lx,abs(q.x)*coeff/-q.z)
            ly=max(ly,abs(q.y)*coeff*cfg['w']/(-q.z*cfg['h']))
    return round(max(lx,ly),6)
def scriptfile():
    if k=='005':return '丹房'
    return '三院' if k in ('002','009','010') else '双塔异构' if k in ('015','016') else '双坊' if k in ('017','018') else '殿阁'
def build():
    s=read(source)
    base=catalog(s)
    assert base['objects']==spec['audit']['objects']
    mod=importlib.import_module(scriptfile())
    delta=mod.refine(k)
    bpy.context.view_layer.update()
    s=bpy.context.scene
    record=catalog(s)
    assert record['signature']!=base['signature'],k
    assert set(record['missingAxes']).issubset(base['missingAxes']),record['missingAxes'][:12]
    assert record['text']==base['text'] or k in ('015','016'),(record['text'],base['text'])
    assert delta.get('design')
    print('DESIGN',k,delta['design'],flush=True)
    actual=set()
    for lib in bpy.data.libraries:
        n=Path(bpy.path.abspath(lib.filepath)).name
        assert n in spec['deps'],n
        lib.filepath='//构件库/'+n
        actual.add(n)
    assert actual==set(spec['deps']),actual
    for collection in bpy.data.collections:
        if not collection.library:collection.name=collection.name.replace(' · R02',' · R03')
    s['制作版本']='R03 · 单体形制复审'
    s['来源']=source.name
    s['放样深化']=delta['design']
    cfg=get(B/'过程'/(k+'_镜位.json'))
    full=cfg['整栋']
    span=cover(s,full)
    # 只放宽画幅，不改位置、镜头或建筑比例。相同画幅用于两版。
    if span>.958:
        full['sensor']=36*math.ceil(100*span/.93)/100
    else:full['sensor']=36
    cfg['近景']['sensor']=36
    print('PROJECT',k,span,'sensor',full['sensor'],record['bounds'],flush=True)
    for screen in bpy.data.screens:
        for a in screen.areas:
            if a.type=='VIEW_3D':
                sp=a.spaces.active
                sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
                sp.overlay.show_overlays=False
                sp.region_3d.view_distance=max(record['size'])*1.6
                sp.region_3d.view_rotation=Vector((-.38,.88,-.25)).to_track_quat('-Z','Y')
                sp.region_3d.view_location=(Vector(record['bounds'][:3])+Vector(record['bounds'][3:]))*.5
    setup()
    tmp=D/'work'/dest.name
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(tmp),compress=True,relative_remap=False)
    assert dest.parent==R and dest.stem.endswith('R03')
    if dest.exists():assert sha(dest)==get(P/(k+'_制作.json'))['sha']
    shutil.copyfile(tmp,dest)
    fhash=sha(tmp);assert fhash==sha(dest)
    save(P/(k+'_镜位.json'),cfg)
    save(P/(k+'_制作.json'),dict(code=k,file=dest.name,sourceSha=spec['sha'],source=source.name,sha=fhash,script=scriptfile(),scriptSha=sha(mod.__file__),deps=spec['deps'],baseline=base,audit=record,changes=delta,coverage=span))
    print('SAVED',k,fhash,record['faces'],flush=True)
def verify(s):
    data=get(P/(k+'_制作.json'))
    assert sha(dest)==data['sha']
    record=catalog(s)
    paths={j.filepath.replace(chr(92),'/') for j in bpy.data.libraries}
    assert paths=={'//构件库/'+f for f in data['deps']},(paths,list(data['deps']))
    for f in bpy.data.libraries:
        assert not f.is_missing and Path(bpy.path.abspath(f.filepath)).resolve().parent==(R/'构件库').resolve()
    for key in ('objects','meshes','faces','uniqueFaces','materials','signature','missingAxes'):
        assert record[key]==data['audit'][key],(key,record[key],data['audit'][key])
    assert max(abs(a-b) for a,b in zip(record['bounds'],data['audit']['bounds']))<.002
    data['audit']=record;data['reopened']=True
    save(P/(k+'_回读.json'),data)
    print('VERIFIED',k,record['objects'],record['bounds'],flush=True)
def execute(env):
    globals().update({n:v for n,v in env.items() if not n.startswith('_')})
    if action=='build':return build()
    if action=='look':return verify(read(dest))
    if action=='R02':
        cfg=get(P/(k+'_镜位.json'))
        pending=[]
        for shot,c in cfg.items():
            tag=k+'_'+shot+'_R02'
            m=get(B/'过程'/(tag+'.json'))
            photo=B/'校样'/(tag+'.png')
            assert m['image']==sha(photo) and m['sha']==spec['sha']
            if all(m['config'][j]==v for j,v in c.items()):
                shutil.copyfile(photo,Q/photo.name)
                save(P/(tag+'.json'),m)
            else:pending.append(shot)
        if not pending:
            print('R02 fixed cameras reused',k,flush=True)
            return
        if mode=='full' and len(pending)==1:globals()['mode']=pending[0]
    return shoot(action,{'R03':dest,'R02':source}[action])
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
        assert label in ('R02','R03') and ticket['source']==sha(f) and ticket['hash']==sha(staged)
        for lib,h in ticket['deps'].items():assert sha(f.parent/'构件库'/lib)==h
        s=read(staged)
        assert not any(lib.is_missing for lib in bpy.data.libraries)
        observed=signature(s)
        for key in observed:assert ticket['signature'][key]==observed[key],(key,str(observed[key])[:120],str(ticket['signature'][key])[:120])
        return camera_render(label,f,s,Vector((0,0,0)),ticket['sources'])
    s=read(f)
    if label=='R03':verify(s)
    offset=Vector((0,0,0))
    if bpy.data.libraries or any(im.packed_file for im in bpy.data.images):
        sources=studio.streams(D,sha)
    else:
        sources={}
        for im in bpy.data.images:
            if im.source=='FILE' and im.users and im.filepath:
                fp=Path(bpy.path.abspath(im.filepath))
                assert fp.is_file(),fp
                sources[im.name]=sha(fp)
    if label in ('R02','R03'):studio.local_slots(s)
    studio.shared_keys(s)
    if k in ('015','016'):studio.shared_bevels(s)
    if mode=='准备':
        assert label in ('R02','R03') and not any(o.library or o.data.library for o in visible(s))
        check=signature(s)
        print('Standalone photo',k, label, len(bpy.data.meshes),sum(len(m.polygons) for m in bpy.data.meshes),flush=True)
        setup()
        assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(staged),compress=True,relative_remap=True,copy=True)
        save(record,dict(source=sha(f),hash=sha(staged),signature=check,sources=sources,deps=spec['deps']))
        return
    return camera_render(label,f,s,offset,sources)
def camera_render(label,f,s,offset,sources):
    objs=visible(s)
    points=[o.matrix_world@Vector(p) for o in objs for p in o.bound_box]
    cam=rig(s)
    preset=P/(k+'_镜位.json')
    configs=get(preset)
    fingerprint=sha(f)
    for shot,cfg in configs.items():
        name=k+'_'+shot+'_'+label
        if mode not in ('full',shot,'缓存双景','缓存'+shot):continue
        cam.location=Vector(cfg['pos']);cam.rotation_euler=Euler(cfg['rot']);cam.data.lens=cfg['lens'];cam.data.sensor_width=cfg['sensor']
        s.render.resolution_x=cfg['w'];s.render.resolution_y=cfg['h']
        bpy.context.view_layer.update()
        limit=0.
        if shot=='整栋':
            inv=cam.matrix_world.inverted()
            local=[inv@p for p in points]
            limit=max(max(abs(t.x),abs(t.y)*cfg['w']/cfg['h'])*cfg['lens']/(-cfg['sensor']*.5*t.z) for t in local)
            assert limit<.999,(name,limit)
        cfg.update(world=.69,sun=2.2,dir=[.62,.73,-1],seed=104,exposure=0,display='AgX',look='None',samples=s.cycles.samples,items='m')
        destpic=Q/(name+'.png')
        temp=D/'render'/(name+'.png')
        s.render.filepath=str(temp)
        print('RENDER',name,cfg,'frame coverage',limit,flush=True)
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        shutil.copyfile(temp,destpic)
        assert sha(temp)==sha(destpic)
        save(P/(name+'.json'),dict(source=str(f),sha=fingerprint,frame=limit,offset=list(offset),config=cfg,device=s.cycles.device,texture_limit=s.cycles.texture_limit_render,image=sha(destpic),sources=sources))
        print('SAVED',name,flush=True)

