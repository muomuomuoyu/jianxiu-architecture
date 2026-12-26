"""只在校样进程搭建临时中性测试台。物体不随镜头切换。"""
import bpy, math, shutil, json
from mathutils import Vector
def streams(D,sha):
    # Mount byte-identical copies of the packed sources from the scratch drive.
    # Cycles can open those via OIIO without simultaneous Blender float decodes.
    # In-memory reassignment for this render only. No datablocks are saved.
    from pathlib import Path
    import hashlib
    root=D/'cache'/'packed'
    root.mkdir(exist_ok=True)
    stats={}
    pool={}
    # Localise the already-audited links in the disposable photo process.
    # ID.user_remap cannot update texture nodes owned by a linked material.
    bpy.context.view_layer.objects.active=next(o for o in bpy.context.scene.objects if o.type=='MESH')
    assert 'FINISHED' in bpy.ops.object.make_local(type='ALL')
    bpy.context.view_layer.update()
    for im in list(bpy.data.images):
        if not (im.users and im.source=='FILE' and im.packed_file):continue
        data=im.packed_file.data
        h=hashlib.sha256(data).hexdigest()
        ext=Path(im.filepath).suffix.lower()
        if ext not in ('.png','.jpg','.jpeg','.exr','.tga','.tif','.tiff','.bmp','.webp'):continue
        file=root/(h+ext)
        if not file.exists() or sha(file)!=h:file.write_bytes(data)
        del data
        assert sha(file)==h
        pool[im]=(file,h)
    if pool:
        import subprocess
        subprocess.run(['pwsh','-NoProfile','-File',str(Path(__file__).with_name('预览缓存.ps1'))],
                       creationflags=subprocess.CREATE_NO_WINDOW,check=True)
    for im,(file,h) in pool.items():
        mip=D/'cache'/'mip1024'/(h+'.png')
        if mip.exists():file=mip
        other=bpy.data.images.load(str(file),check_existing=False)
        other.colorspace_settings.name=im.colorspace_settings.name
        other.alpha_mode=im.alpha_mode
        im.user_remap(other)
        assert not other.packed_file
        stats[im.name_full]=[h,other.colorspace_settings.name,other.alpha_mode,sha(file)]
        if im.has_data:im.buffers_free()
        if other.has_data:other.buffers_free()
    leftovers=[n.image for m in bpy.data.materials if m.node_tree for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and n.image.packed_file]
    print('Packed images on D',len(stats),'still packed',len(leftovers),flush=True)
    assert not leftovers,[im.name for im in leftovers[:5]]
    for im in pool:
        if not im.library:im.use_fake_user=False
    bpy.data.orphans_purge(do_recursive=True)
    return stats
def shared_bevels(s):
    # Evaluate repeated local-space modifiers once per shared mesh. The
    # bevel and weighted normal modifiers are independent of object pose.
    deps=bpy.context.evaluated_depsgraph_get()
    pool={}
    for o in s.objects:
        if o.type!='MESH' or [m.type for m in o.modifiers]!=['BEVEL','WEIGHTED_NORMAL']:continue
        b,n=o.modifiers
        if b.name!='收棱' or b.segments!=2 or b.limit_method!='ANGLE' or not n.keep_sharp:continue
        key=(o.data,b.width,b.segments,b.angle_limit,b.harden_normals,n.weight,n.keep_sharp)
        pool.setdefault(key,[]).append(o)
    baked=[]
    for _,objects in pool.items():
        if len(objects)<2:continue
        result=bpy.data.meshes.new_from_object(objects[0].evaluated_get(deps),depsgraph=deps,preserve_all_data_layers=True)
        assert all(len(o.evaluated_get(deps).data.polygons)==len(result.polygons) for o in objects)
        baked.append((objects,result))
    for objects,result in baked:
        for o in objects:
            o.modifiers.clear()
            o.data=result
    bpy.context.view_layer.update()
    bpy.data.orphans_purge(do_recursive=True)
    print('Evaluated bevel sets',len(baked),flush=True)
def shared_keys(s):
    # Avoid expanding a deformed mesh per instance in Cycles. Group only
    # identical evaluated coordinates of an unmodified shared shape key.
    import numpy as np,hashlib
    deps=bpy.context.evaluated_depsgraph_get()
    pool={}
    for o in s.objects:
        if o.type!='MESH' or not o.data.shape_keys or o.modifiers:continue
        ev=o.evaluated_get(deps)
        m=ev.data
        assert len(o.data.vertices)==len(m.vertices)
        v=np.empty(3*len(m.vertices),'f4')
        m.vertices.foreach_get('co',v)
        key=o.data,hashlib.sha256(v).digest()
        if key not in pool:
            copy=bpy.data.meshes.new_from_object(ev,depsgraph=deps,preserve_all_data_layers=True)
            w=np.empty_like(v)
            copy.vertices.foreach_get('co',w)
            assert not copy.shape_keys and np.array_equal(v,w)
            assert list(copy.materials)==list(o.data.materials) and all(t.name in copy.attributes for t in o.data.attributes if not t.name.startswith('.'))
            pool[key]=copy,[]
        pool[key][1].append(o)
    for copy,objects in pool.values():
        for o in objects:o.data=copy
    bpy.context.view_layer.update()
    bpy.data.orphans_purge(do_recursive=True)
    print('Evaluated shapes',len(pool),sum(len(oo) for m,oo in pool.values()),flush=True)
def capture(r,shots,D,Q,sha,save):
    k=r['code']
    sources=streams(D,sha)
    s=bpy.context.scene
    shared_keys(s)
    if k in ('015','016'):shared_bevels(s)
    assert s.world is None and s.camera is None
    obj=[o for o in s.objects if o.type=='MESH' and not o.hide_render]
    points=[o.matrix_world@Vector(p) for o in obj for p in o.bound_box]
    def extent(q):return [min(v[j] for v in q) for j in range(3)]+[max(v[j] for v in q) for j in range(3)]
    def mid(t):return Vector([(a+b)/2 for a,b in zip(t,t[3:])])
    b=extent(points)
    pivot=mid(b)
    tower=k in ('015','016')
    s.render.engine='CYCLES'
    s.render.use_persistent_data=True
    c=s.cycles
    if hasattr(c,'use_bvh_compact'):c.use_bvh_compact=True
    if hasattr(c,'use_bvh_spatial_split'):c.use_bvh_spatial_split=False
    data={o.data for o in obj}
    print('Visible',len(obj),len(data),sum(len(me.polygons) for me in data),sorted([(len(me.polygons),me.name) for me in data])[-5:],flush=True)
    c.device='CPU';c.denoiser='OPENIMAGEDENOISE';c.denoising_use_gpu=False
    c.samples=10;c.seed=104;c.use_denoising=True
    s.render.use_simplify=True
    s.render.simplify_subdivision_render=4
    c.texture_limit_render='1024'
    import os,subprocess
    if not os.getenv('JX_CPU_ONLY'):
        free=int(subprocess.check_output(['nvidia-smi','--query-gpu=memory.free','--format=csv,noheader,nounits'],creationflags=subprocess.CREATE_NO_WINDOW).decode().strip())
        if free>=5350:
            prefs=bpy.context.preferences.addons['cycles'].preferences
            prefs.compute_device_type='OPTIX'
            prefs.refresh_devices()
            for dev in prefs.devices:dev.use=(dev.type=='OPTIX')
            if any(d.use for d in prefs.devices):c.device='GPU'
            print('Device',c.device,'available MiB',free,flush=True)
    c.max_bounces=4;c.diffuse_bounces=2;c.glossy_bounces=2;c.transmission_bounces=3;c.transparent_max_bounces=6
    c.use_auto_tile=True;c.tile_size=512
    s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
    s.view_settings.view_transform='AgX';s.view_settings.exposure=0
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
    bpy.ops.mesh.primitive_plane_add(size=900,location=(pivot.x,pivot.y,b[2]-.004))
    g=bpy.context.object;g.name='投影测试板'
    mat=bpy.data.materials.new('中灰测试板');mat.diffuse_color=(.42,.42,.42,1)
    g.data.materials.append(mat)
    cam=bpy.data.objects.new('临时校样',bpy.data.cameras.new('临时校样'))
    s.collection.objects.link(cam);s.camera=cam
    cam.data.sensor_fit='HORIZONTAL';cam.data.sensor_width=36.;cam.data.clip_end=1600
    for shot in shots:
        assert shot in ('整栋','正面')
        whole=shot=='整栋'
        w,h=(900,1350) if tower else ((1200,800) if k not in ('013','014') else (1056,1056))
        s.render.resolution_x=w;s.render.resolution_y=h
        az=math.radians(((-29 if k in ('010','018') else 29) if not tower else (19 if k=='015' else -24)) if whole else 0)
        el=math.radians((9 if tower else 13) if whole else (-4 if tower else 1.8))
        axis=Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))
        q=(-axis).to_track_quat('-Z','Y')
        cam.rotation_euler=q.to_euler()
        cam.data.lens=(44. if tower else 55.) if whole else (56. if tower else 66.)
        lx=18./cam.data.lens;ly=lx*h/w
        ref=pivot.copy()
        local=[q.inverted()@(p-ref) for p in points]
        margin=.906 if whole else .925
        distance=max(t.z+max(abs(t.x)/lx,abs(t.y)/ly)/margin for t in local)
        for rep in range(5):
            proj=[Vector((t.x/(distance-t.z),t.y/(distance-t.z),0)) for t in local]
            shift=mid(extent(proj))*distance
            ref+=q@shift
            local=[t-shift for t in local]
            distance=max(t.z+max(abs(t.x)/lx,abs(t.y)/ly)/margin for t in local)
        cam.location=ref+axis*distance
        bpy.context.view_layer.update()
        assert all(t.z<distance and abs(t.x)/(distance-t.z)<lx*.945 and abs(t.y)/(distance-t.z)<ly*.945 for t in local)
        cfg=dict(device=c.device,texture_limit=c.texture_limit_render,world=list(s.world.color),sun=sun.energy,dir=list(lamp.rotation_euler),pos=list(cam.location),rot=list(cam.rotation_euler),
                 lens=cam.data.lens,sensor=36.,w=w,h=h,seed=c.seed,samples=c.samples,lighting='neutral',exposure=0,view=s.view_settings.view_transform)
        dest=Q/(k+'_'+shot+'.png')
        temp=D/'render'/('R01_'+dest.name)
        if dest.exists() and dest.with_suffix('.json').exists() and temp.exists():
            earlier=json.loads(dest.with_suffix('.json').read_text('utf8'))
            def optical(c):return {key:val for key,val in c.items() if key!='device'}
            if earlier['source']==r['sha'] and optical(earlier['config'])==optical(cfg) and sha(dest)==sha(temp)==earlier['image']:
                print('REUSE',dest,flush=True)
                continue
        s.render.filepath=str(temp)
        print('RENDER',dest,cfg,flush=True)
        assert 'FINISHED' in bpy.ops.render.render(write_still=True)
        shutil.copyfile(temp,dest)
        assert sha(temp)==sha(dest)
        save(dest.with_suffix('.json'),dict(source=r['sha'],image=sha(dest),config=cfg,script=sha(__file__),streams=sources))
        print('SAVED',dest,flush=True)
