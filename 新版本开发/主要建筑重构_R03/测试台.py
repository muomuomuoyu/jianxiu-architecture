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
        if data.startswith(b'\x89PNG'):ext='.png'
        if data.startswith(b'\xff\xd8'):ext='.jpg'
        if ext not in ('.png','.jpg','.jpeg','.exr','.tga','.tif','.tiff','.bmp','.webp'):
            ext={'JPEG':'.jpg','PNG':'.png','TARGA':'.tga','TIFF':'.tif','WEBP':'.webp','OPEN_EXR':'.exr'}.get(im.file_format,'.bin')
            print('Source type',im.name,im.file_format,ext,flush=True)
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
        mip=D/'cache'/('mip'+__import__('os').getenv('JX_TEX','1024'))/(h+'.png')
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
def local_slots(s):
    # 临时出图时，把同一网格且所有实例均相同的覆盖槽搬回该网格，避免逐对象复制网格。
    # 源模型始终保留独立可调材质。每个实例按引用比对全部槽。
    pool={}
    for o in s.objects:
        if o.type=='MESH':pool.setdefault(o.data,[]).append(o)
    count=0
    for m,ob in pool.items():
        table=[tuple(i.material for i in o.material_slots) for o in ob]
        if len(set(table))!=1 or m.library or not any(i.link=='OBJECT' for o in ob for i in o.material_slots):continue
        for i,mat in enumerate(table[0]):
            if m.materials[i]!=mat:m.materials[i]=mat
        for o,check in zip(ob,table):
            for i in o.material_slots:
                if i.link=='OBJECT':i.link='DATA'
            assert tuple(i.material for i in o.material_slots)==check
        count+=len(ob)
    print('Shared material slots',count,flush=True)
    bpy.context.view_layer.update()
    bpy.data.orphans_purge(do_recursive=True)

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


