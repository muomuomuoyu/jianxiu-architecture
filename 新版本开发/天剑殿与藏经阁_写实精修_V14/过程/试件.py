"""Neutral matched close-ups of two actual parts, independent from the 10 building views.
Load the identified geometry from each full .blend. Keep all original shape
weights and assign identical object name, world transform and test stage to both.
"""
import bpy,json,hashlib,shutil,time
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from 分件 import arr,sha
def capture(ctx):
    k,src,dst,args,P,D,O,save,get,view=[ctx[q] for q in 'k src dst args P D O save get view'.split()]
    ver='V13'
    P=ctx['V']/'过程'
    target=get(P/'重点接点.json')[k]
    ref=get(P/(k+'回读.json'))
    file=src
    digest=ref['sourceHash' if ver=='V11' else 'sha']
    assert sha(file)==digest
    mesh=target['mesh'];focus=ref['arc']['meshes'][mesh]
    assert focus['sha']==target['new'] and focus['source']==target['old']
    bpy.data.batch_remove(ids=list(bpy.data.objects))
    bpy.data.orphans_purge(do_recursive=True)
    prefs=bpy.context.preferences.filepaths
    prefs.temporary_directory=str(D/'temp')
    prefs.render_cache_directory=str(D/'render')
    prefs.texture_cache_directory=str(D/'cache')
    prefs.use_auto_save_temporary_files=False
    assert Path(bpy.app.tempdir).is_relative_to(D)
    sc=bpy.context.scene
    sc.name=k+' 测试台'
    with bpy.data.libraries.load(str(file),link=False) as (source,local):
        assert mesh in source.meshes
        local.meshes=[mesh]
    part=local.meshes[0]
    assert part.name==mesh and part.materials and all(m for m in part.materials)
    sk=part.shape_keys.key_blocks[-1]
    h=hashlib.sha256(arr(sk.data,'co',3).tobytes()).hexdigest()
    assert h==target['old' if ver=='V11' else 'new']
    assert sk.name.startswith(ver) and sk.value==1 and not sk.mute
    obj=bpy.data.objects.new(k+' 窄棱试件',part);sc.collection.objects.link(obj)
    center=Vector((-124.59,-129.71,5.5) if k=='001' else (174.24,-51.28,5.5))
    rot=Matrix(target['rotation'])
    obj.matrix_world=Matrix.Translation(center-rot@Vector(target['origin']))@rot.to_4x4()
    import 木光,中性台
    for m in part.materials:
        木光.Surface(m).finish(ref['material'][m.name]['role'])
    中性台.configure(view)
    cam=view.stage(sc)
    sc.cycles.device='CPU';sc.cycles.denoiser='OPENIMAGEDENOISE';sc.cycles.denoising_use_gpu=False
    sc.cycles.use_auto_tile=True;sc.cycles.tile_size=512;sc.cycles.samples=10
    sc.render.threads_mode='FIXED';sc.render.threads=18
    aim=center+Vector((.004,.035,-.002))
    cam.location=aim+Vector((-.420,-.365,-.238))
    view.aim(cam,aim)
    cam.data.lens=125
    sc.render.resolution_x=864;sc.render.resolution_y=552
    bpy.context.view_layer.update()
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    assert len(ev.vertices)==len(part.vertices) and len(ev.polygons)==len(part.polygons)
    assert np.allclose(arr(ev.vertices,'co',3),arr(sk.data,'co',3),atol=.000001,rtol=0)
    cfg=dict(object=obj.name,world=[list(x) for x in obj.matrix_world],pos=list(cam.location),rot=list(cam.rotation_euler),tar=list(aim),lens=cam.data.lens,
        light=sha(view.__file__),w=sc.render.resolution_x,h=sc.render.resolution_y,samples=sc.cycles.samples,seed=sc.cycles.seed,
        engine=sc.cycles.device,denoise=sc.cycles.denoiser,materials=[m.name for m in part.materials],
        faces=len(part.polygons),exposure=sc.view_settings.exposure,view=sc.view_settings.view_transform,look=sc.view_settings.look)
    name=k+'_试件.png'
    dest=D/'render'/name
    sc.render.filepath=str(dest)
    print('MACRO',name,mesh,sk.name,cfg,flush=True)
    assert 'FINISHED' in bpy.ops.render.render(write_still=True)
