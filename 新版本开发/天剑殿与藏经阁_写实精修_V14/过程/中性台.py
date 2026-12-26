"""Blender background on CPU. The V03 neutral stage is byte-checked up
to the device selection. Do not initialize OptiX on CPU-only sessions.
"""
import bpy,math,inspect
from 取景 import aim
def stage(sc):
 for o in sc.objects:
  if o.type=='LIGHT':o.hide_render=True
 sc.world=bpy.data.worlds.new('临时中性检测');sc.world.use_nodes=True
 bg=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND')
 bg.inputs[0].default_value=(.82,.82,.82,1);bg.inputs[1].default_value=.82
 sun=bpy.data.lights.new('中性面光','SUN');sun.energy=1.65;sun.angle=math.radians(14)
 light=bpy.data.objects.new('中性检测',sun);sc.collection.objects.link(light)
 light.location=(-.72,-.8,.85);aim(light,(0,0,0))
 x,y=(-124.59,-129.71) if '001' in sc.name else (174.24,-51.28)
 # In-memory neutral white reference panels for the deep eaves. Fixed per building.
 for dx,dy,z,area,power in [(-9,-11,6.8,10,1490),(12,-9,4.0,9,640)]:
  a=bpy.data.lights.new('中性检测板','AREA');a.energy=power;a.shape='DISK';a.size=area
  obj=bpy.data.objects.new(a.name,a);sc.collection.objects.link(obj)
  obj.location=(x+dx,y+dy,z);aim(obj,(x,y,5.5))
 bpy.ops.mesh.primitive_plane_add(size=1600,location=(0,0,-.004))
 floor=bpy.context.object;mat=bpy.data.materials.new('灰卡');mat.use_nodes=True
 bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bs.inputs['Base Color'].default_value=(.32,.32,.32,1);bs.inputs['Roughness'].default_value=.92
 floor.data.materials.append(mat)
 c=bpy.data.cameras.new('固定机位');cam=bpy.data.objects.new('固定机位',c);sc.collection.objects.link(cam);sc.camera=cam;c.clip_end=2200;c.clip_start=.04
 sc.render.engine='CYCLES';sc.render.resolution_percentage=100
 sc.render.use_border=False;sc.render.film_transparent=False;sc.render.use_compositing=False;sc.render.use_sequencer=False
 sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=0;sc.view_settings.gamma=1
 sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.image_settings.color_depth='8';sc.render.image_settings.compression=22
 sc.render.use_persistent_data=True;sc.render.use_simplify=True;sc.cycles.texture_limit_render='2048'
 sc.cycles.use_denoising=True;sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.027
 sc.cycles.max_bounces=5;sc.cycles.diffuse_bounces=3;sc.cycles.glossy_bounces=3;sc.cycles.seed=104;sc.cycles.use_animated_seed=False
 sc.render.use_persistent_data=False
 sc.cycles.device='CPU'
 sc.cycles.denoiser='OPENIMAGEDENOISE'
 return cam

def configure(view):
    assert inspect.getsource(view.stage).split(' prefs=bpy.context.preferences')[0]==inspect.getsource(stage).split(' sc.render.use_persistent_data=False')[0]
    view.stage=stage
    @bpy.app.handlers.persistent
    def release_cache(scene,*args):
        scene.render.use_persistent_data=False
    bpy.app.handlers.render_init.append(release_cache)
    print('V03 neutral stage checked. CPU only. No persistent render caches.',flush=True)
