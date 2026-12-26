"""Blender read-only check after relocation. No rendering, saving or dependency remapping."""
from pathlib import Path
import bpy, sys, json, os, math
BASE=Path(__file__).resolve().parent
version,code=sys.argv[sys.argv.index('--')+1:]
if version not in ('R02','R03','V14') or len(code)!=3 or not code.isdigit():raise ValueError((version,code))
d=BASE/'新版本开发'/('天剑殿与藏经阁_写实精修_V14' if version=='V14' else '主要建筑重构_'+version)
f,=d.glob(code+' *.blend')
assert not f.is_symlink() and f.resolve().is_relative_to(BASE)
bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
bpy.context.preferences.filepaths.use_auto_save_temporary_files=False
bpy.context.view_layer.update()
objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
libs=set()
for lib in bpy.data.libraries:
    path=Path(bpy.path.abspath(lib.filepath)).resolve()
    assert lib.filepath.startswith('//') and path.is_file() and path.parent==(d/'构件库').resolve() and not lib.is_missing,lib.filepath
    libs.add(path.name)
missing=[]
for items in (bpy.data.meshes,bpy.data.materials,bpy.data.images,bpy.data.node_groups):
    missing.extend(i.name for i in items if i.users and i.is_missing)
external=[]
for im in bpy.data.images:
    if im.users and im.source=='FILE' and im.filepath and not im.packed_file:
        path=Path(bpy.path.abspath(im.filepath,library=im.library)).resolve()
        if not path.is_file() or not path.is_relative_to(BASE):external.append(im.name)
assert not missing and not external,(missing[:8],external[:8])
assert objects and all(o.data and not o.data.is_missing for o in objects)
if version!='V14':
    meta=json.loads((d/'过程'/(code+'_回读.json')).read_text(encoding='utf-8-sig'))
    assert libs==set(meta['deps']),libs
    assert len(objects)==meta['audit']['objects'],(code,len(objects))
    assert sum(len(o.data.polygons) for o in objects)==meta['audit']['faces']
    if version=='R03':
        assert not any(o.type in ('LIGHT','CAMERA') for o in bpy.context.scene.objects)
        assert not any(o.hide_render for o in objects)
print('JX_PROBE_OK',version,code,len(objects),'meshes in scene',sorted(libs),bpy.app.version_string,flush=True)
