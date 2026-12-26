"""R02 统一收口。每次只处理一栋已打开的独立模型。"""
import bpy,math,sys,os,re
from pathlib import Path
from mathutils import Vector,Matrix
from collections import Counter
import 重构 as h, 门塔 as t
def wedges(k):
    if k in ('003','014') or k not in h.PLAN:return {}
    t.imports()
    s=bpy.context.scene
    p,=[o for o in s.objects if o.get('R01')==k]
    older=[o for o in s.objects if '垂带 · 收口石' in o.name]
    src=older[0];mat=src.material_slots[0].material
    parent=src.users_collection[0]
    t.MAT={'edge':mat}
    _,hx,hy,base,_,_,_,_,width,apron,_=h.PLAN[k]
    ax,ay=hx+apron,hy+apron
    groups=[(0,0,width,ay)]
    if k in ('009','010','005'):
        side=-1 if k=='010' else 1
        groups.append((side*.15,side*math.pi/2,2.14,ax))
    n=round(base/.153)
    assert len(older)==len(groups)*2*(n-1)
    w=t.Work()
    run=.327*(n-1);rise=base/n
    # 内侧留 3.5 毫米灰缝，微凸的带盖与拖泥石分件切斜。
    def slope(a,b,z0,z1,h0,h1,width):
        w.loft([[(-width/2,y,Z), (width/2,y,Z), (width/2,y,z),(-width/2,y,z)] for y,z,Z in ((a,z0,h0),(b,z1,h1))],'edge')
    hi=rise+.057
    slope(-.043,run+.026,.002,.002,hi-.089,base-.032,.217)
    slope(-.052,run+.028,hi-.087,base-.030,hi,base+.061,.225)
    slope(.085,run-.05,hi+.057*rise/.327,base+.021,hi+.057*rise/.327+.017,base+.038,.155)
    w.box(0,-.106,hi*.5,.254,.112,hi,'edge')
    me=w.mesh(k+' · 踏道斜带石')
    for idx,(center,yaw,span,edge) in enumerate(groups):
        for sign in (-1,1):
            o=bpy.data.objects.new(k+' · 长坡垂带与脚石',me);parent.objects.link(o)
            o.parent=p;o['构造']='垂带石';o['R02']='依分级高度和坡度切石'
            o.matrix_basis=Matrix.Rotation(yaw,4,'Z')@Matrix.Translation((center+sign*(span/2+.116),-edge-.045-run,0))
            b=o.modifiers.new('石棱','BEVEL');b.width=.006;b.segments=3;b.limit_method='ANGLE';b.harden_normals=True
            o.modifiers.new('整面石法线','WEIGHTED_NORMAL').keep_sharp=True
    for o in older:bpy.data.objects.remove(o,do_unlink=True)
    return dict(count=2*len(groups),removed=len(older),run=run,rise=base-rise)
def kiln(k):
    # 保留 V14 母材的微表面、粗糙度、法线和瓦件分片。只在副本的对象槽内切换。
    palette={'002':(.95,1.02,1.07),'003':(.9,1.04,1.06),'005':(.99,.97,.94),'006':(.94,1.,1.02),
             '009':(1.05,1.,.945),'010':(.94,1.,1.055),'013':(.9,.98,1.01),'014':(.93,1.,1.02)}
    assigned=Counter()
    made={}
    def add(mat,what):
        if (mat,what) in made:return made[mat,what]
        m=mat.copy()
        m.name=('017石_' if k=='017' else 'R02 · ')+what+' · '+mat.name.split('·')[-1].strip()
        m['来源材作']=mat.name
        m['R02分材']=what
        made[mat,what]=m
        if not m.node_tree:return m
        nt=m.node_tree;link=nt.links.new
        nodes=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED']
        def node(kind,label,loc):
            x=nt.nodes.new(kind);x.label=label;x.location=loc
            return x
        for sh in nodes:
            x,y=sh.location
            base=sh.inputs['Base Color']
            if base.is_linked:raw=base.links[0].from_socket
            else:
                rgb=node('ShaderNodeRGB','原底色',(x-1050,y+520));rgb.outputs[0].default_value=base.default_value
                raw=rgb.outputs[0]
            isTile=what in ('烟青筒瓦','烟青板瓦','深黛脊件','窑灰剪边')
            stone='石' in what
            kiln=what in ('剑塔窑色','凌云窑色','山门窑色')
            if isTile:
                col=palette[k]
                factor={'烟青筒瓦':.332,'烟青板瓦':.30,'深黛脊件':.145,'窑灰剪边':.165}[what]
                # 半透釉层保留原瓦片内部明暗分布，换用烟青陶泥的中性偏冷反射。
                mono=node('ShaderNodeRGBToBW','瓦胎原始层次',(x-1120,y+600))
                link(raw,mono.inputs[0])
                glaze=node('ShaderNodeMixRGB','窑口 · 胎色',(x-875,y+600))
                glaze.blend_type='MULTIPLY';glaze.inputs[0].default_value=1
                glaze.inputs[2].default_value=(*[v*factor for v in col],1)
                link(mono.outputs[0],glaze.inputs[1]);raw=glaze.outputs[0]
            tex=node('ShaderNodeTexCoord','构件局部尺度',(x-1430,y+1000))
            noise=node('ShaderNodeTexNoise','细熔斑' if not stone else '石英及云母颗粒',(x-1150,y+1000))
            link(tex.outputs['Object'],noise.inputs['Vector'])
            noise.inputs['Scale'].default_value=31.0 if stone else 22.0
            noise.inputs['Detail'].default_value=3.0
            noise.inputs['Roughness'].default_value=.62
            rnd=node('ShaderNodeNewGeometry','按独立瓦块及石料分色',(x-1140,y+1370))
            mix=node('ShaderNodeMixRGB','同窑微差',(x-860,y+1100))
            mix.inputs[0].default_value=.38 if not stone else .64
            link(rnd.outputs['Random Per Island'],mix.inputs[1]);link(noise.outputs['Fac'],mix.inputs[2])
            rand=node('ShaderNodeMapRange','保留底色起伏',(x-600,y+830))
            link(mix.outputs[0],rand.inputs[0])
            amp=.18 if isTile else .14 if stone else .20
            rand.inputs[3].default_value=1-amp;rand.inputs[4].default_value=1+amp
            out=node('ShaderNodeMixRGB','窑烧批次' if not stone else '石质微差',(x-320,y+600));out.blend_type='MULTIPLY';out.inputs[0].default_value=1.
            link(raw,out.inputs[1]);link(rand.outputs[0],out.inputs[2]);link(out.outputs[0],base)
            # 保留法线链，起伏量以米为单位。只在陶瓦和石料添加亚毫米细粒。
            b=node('ShaderNodeBump','胎土细粒' if not stone else '石英细粒',(x-280,y+1050))
            b.inputs['Distance'].default_value=.00046 if stone else .00019
            b.inputs['Strength'].default_value=.33
            link(noise.outputs['Fac'],b.inputs['Height'])
            normal=sh.inputs['Normal']
            if normal.is_linked:link(normal.links[0].from_socket,b.inputs['Normal'])
            link(b.outputs[0],normal)
            if isTile or stone or kiln:
                rough=sh.inputs['Roughness']
                if rough.is_linked:rr=rough.links[0].from_socket
                else:
                    v=node('ShaderNodeValue','原材粗糙度',(x-750,y+1450));v.outputs[0].default_value=rough.default_value;rr=v.outputs[0]
                blend=node('ShaderNodeMixRGB','烧结面反光' if not stone else '细凿面粗糙度',(x-450,y+1450))
                target=.63 if stone else .49 if isTile else .45
                blend.inputs[0].default_value=.28 if not isTile else .5
                blend.inputs[2].default_value=(target,target,target,1)
                link(rr,blend.inputs[1]);link(blend.outputs[0],rough)
        return m
    for o in bpy.context.scene.objects:
        if o.type!='MESH':continue
        parent=o.get('母件','')
        role=o.get('R01_门塔','')
        for slot in o.material_slots:
            mat=slot.material
            if not mat:continue
            n=mat.name;key=None
            if k in palette:
                if '绿琉璃心瓦' in n and k!='014':
                    key='烟青筒瓦' if '筒瓦' in parent else '烟青板瓦'
                elif '蜜釉剪边' in n and k!='014':
                    key='窑灰剪边' if '筒瓦' in parent or '板瓦' in parent else '深黛脊件'
                elif '蜜釉范瓦' in n and k!='014':
                    key='深黛脊件'
                elif any(t in n for t in ['方石地衣','磨石线脚','灰岩石料','石板','石质青灰']) and not ('匾' in o.name or '题' in o.name):key='岩石'
            elif k=='017' and n.startswith(('017石_body','017石_relief','017石_paving','017石_dark')) and '字' not in role:key='錾石'
            elif k in ('015','016','018') and role=='屋面' and any(v in n for v in ('烟青烧陶','脊瓦深黛','脊瓦窑灰')):
                key={'015':'剑塔窑色','016':'凌云窑色','018':'山门窑色'}[k]
            if key:
                m=add(mat,key)
                slot.link='OBJECT';slot.material=m
                assigned[key]+=1
    return dict(swaps=dict(assigned),materialCount=len(made),names=[m.name for m in made.values()])

