from 分件 import *
import bpy,time,shutil
import 精修,取材,木光
def logtree(sc):

 out={}
 for m in users(sc):
  if not m.get('V04木作'):continue
  assert m.get('V05木作')
  t=m.node_tree
  active=[n for n in t.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output]
  assert active and all(n.inputs['Surface'].links[0].from_node.label=='V05 · 整材木胎' for n in active)
  seen=set();stack=active[:]
  while stack:
   n=stack.pop()
   if n in seen:continue
   seen.add(n)
   stack.extend(link.from_node for s in n.inputs for link in s.links)
  assert sorted(n.attribute_name for n in seen if n.type=='ATTRIBUTE')==sorted(取材.NAMES)
  assert not any(n.type in ('UVMAP','NORMAL_MAP','TANGENT') for n in seen)
  assert all(n.parent and n.parent.label.startswith(('V05','V07','V08','V09','V10','V11','V13','V14')) for n in seen if n not in active)
  photo=[n for n in seen if n.type=='TEX_IMAGE']
  assert len(photo)==1 and photo[0].image.packed_file and photo[0].label=='封装木材取样' and m.get('V07木理')
  assert photo[0].inputs['Vector'].links[0].from_node.label=='圆材截取'
  assert len([n for n in seen if n.type=='BUMP'])==(3 if m.get('V08髹饰') else 2)
  bs=next(n for n in seen if n.type=='BSDF_PRINCIPLED')
  assert all(bs.inputs[key].is_linked for key in ('Base Color','Roughness','Normal','Coat Normal','Coat Roughness','Coat Weight'))
  if m.get('V10髹木'):
   assert bs.inputs['Tangent'].is_linked and bs.inputs['Anisotropic'].is_linked
   assert not any(n.type in ('AMBIENT_OCCLUSION','LIGHT_PATH','CAMERA','EMISSION') for n in seen)
  def value(s):
   if s.links:return [s.links[0].from_node.label,s.links[0].from_socket.identifier]
   x=getattr(s,'default_value',None)
   return list(x) if hasattr(x,'__iter__') and not isinstance(x,str) else x
  attrs=('operation','blend_type','vector_type','convert_from','convert_to','interpolation_type','clamp','samples','noise_dimensions','voronoi_dimensions','attribute_name','normalize','invert','projection','extension','interpolation')
  rows=sorted([[n.type,n.label,{a:getattr(n,a) for a in attrs if hasattr(n,a)},[value(s) for s in n.inputs if s.enabled]] for n in seen],key=lambda q:q[1])
  out[m.name]=dict(nodes=len(seen),image=photo[0].image.name,graph=hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest())
 return out
def algorithms():return {f:sha(P/f) for f in ('匀弧.py','曲率.py','木光.py','导数.py','接点基准.py','缓曲.py','内弧.py','匀内.py','接续.py','定形.py','缓始.py','次弧.py','稳弧.py','整理.py')}
def old_shapes(sc):
 h=hashlib.sha256();seen=set()
 for o in sorted(sc.objects,key=lambda a:a.name):
  if o.type!='MESH' or o.data in seen:continue
  m=o.data;seen.add(m)
  if m.shape_keys:
   for sk in list(m.shape_keys.key_blocks)[1:]:
    if sk.name==匀弧.NAME:continue
    assert sk.value==1.
    h.update(arr(sk.data,'co',3).tobytes());h.update(sk.name.encode())
 return h.hexdigest()
def build():
 sc=op(src)
 assert not sc.world and not bpy.data.libraries
 assert logtree(sc)==ref['graphs']
 r=dict(source=str(src),sourceHash=ref['sha'],target=str(dst),scripts=algorithms(),sourceNative=invariants(sc))
 assert r['sourceNative']==ref['native']
 r['arc']=匀弧.apply(sc,ref6,ref)
 r['audit']=匀弧.audit(sc,ref6,ref,r['arc'])
 print('ARC',r['audit'],flush=True)
 assert r['audit']['pieces']==r['audit']['attempted'] and set(r['arc']['meshes'])==set(ref6['log'])
 r['native']=invariants(sc)
 assert r['native']==r['sourceNative'] and r['audit']['added']==r['audit']['addedFaces']==0
 assert r['native']['counts']['unique_faces']-r['sourceNative']['counts']['unique_faces']==r['audit']['addedFaces']
 r['material']=木光.apply(sc,k,ref)
 r['graphs']=logtree(sc)
 assert set(r['graphs'])==set(ref['graphs'])==set(r['material'])
 for n,g in r['graphs'].items():
  assert g!=ref['graphs'][n]
  assert r['material'][n]['instances']==ref['material'][n]['instances']
 assert all(r['graphs'][n]['image']==r['material'][n]['sample'] for n in r['graphs'])
 print('MATERIALS',len(r['graphs']),flush=True)
 sc['材作版本']='写实精修 V14 · 完好态 · 待复审'
 sc['V14依据']=str(src);sc['V14依据指纹']=r['sourceHash']
 sc['V14说明']='朱漆 A / 素榉 B / 绿琉璃 B。保留 V11 端面封漆。修整窄棱的短折线与内侧波动，按材体切向调整木纤维、漆面与蜡面反射，无新增顶点或面。保留双匾与各旧版形态键。无正式灯光与老化。'
 bpy.context.preferences.filepaths.save_version=0
 assert tmp.parent==D/'work'
 assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(tmp),compress=True,relative_remap=False)
 r['sha']=sha(tmp);r['size']=tmp.stat().st_size;save(D/'work'/(k+'构建.json'),r)
 print('SAVED',tmp,r['size'],flush=True)
def verify():
 r=get(D/'work'/(k+'构建.json'))
 assert r['sha']==sha(tmp) and r['sourceHash']==ref['sha'] and r['scripts']==algorithms()
 sc=op(tmp)
 assert not sc.world and not bpy.data.libraries
 assert images()==rd(k+'回读')['images']
 expected=rd(k+'回读')['checks']
 for n,g in r['graphs'].items():
  expected['imageNodes']+=1
  expected['bindings'][n]['textures'].append(g['image'])
 assert check(sc,k)==expected
 assert logtree(sc)==r['graphs'] and 木光.audit(sc,k,ref)==r['material']
 assert invariants(sc)==r['native']
 assert r['native']==ref['native']
 stats=精修.audit(sc)
 assert stats['digest']==ref['stats']['digest'] and old_shapes(sc)==ref['stats']['shapeDigest']
 for i,v in ref['stats']['counts'].items():
  assert stats['counts'][i]==v+(r['audit']['changedPieces'] if i=='previousOther' else 0)
 assert 匀弧.audit(sc,ref6,ref,r['arc'])==r['audit']
 frame=取材.frame(sc,get(F/'过程'/(k+'回读.json')),False)
 assert frame==ref['frame']
 r.update(stats=stats,frame=frame,packed=len(images()))
 assert dst.parent==O and not dst.is_symlink() and (not dst.exists() or (P/(k+'回读.json')).is_file() and sha(dst)==get(P/(k+'回读.json'))['sha'])
 shutil.copyfile(tmp,dst)
 assert sha(dst)==r['sha']
 r['reopened']=True;save(P/(k+'回读.json'),r)
 print('CHECKED',dst,r['audit'],flush=True)
def run(ctx):
 globals().update({q:ctx[q] for q in 'O V F D P k args src dst tmp ref ref6 old get save action view'.split()})
 global 匀弧
 import 匀弧
 if action=='make':build()
 elif action=='verify':verify()
 else:raise ValueError(action)
