"""天剑宗 · 七重楼阁式双塔、石木两坊。只在已清空的独立 R01 场景使用。"""
import math
from math import sin, cos, tan, pi
from pathlib import Path


DOU = '104 4檐1面2·补X'
BASE = '104 1层1面·柱-8.66·'
PARTS = dict(
    post=BASE+'微卷杀柱身', shoe=BASE+'方础', drum=BASE+'鼓镜覆盆',
    wood='104 平座·朱阑横木', stone='104 1面·台明1皮1', slab='104 阶面·石板1.1',
    silk='104 槛窗·褐绢', left='104 第四檐歇山 · 吻身',right='104 第四檐歇山 · 吻身.001',
    beam='104 1面·第1间大额枋', bloom='104 额枋·团花卷枝', gold='104 额枋·沥粉金线',
    tile='104 第1檐 · 1面 · 板瓦', tube='104 第1檐 · 1面 · 筒瓦',
    eave='104 第1檐 · 1面 · 连檐', trim='104 围脊·靠壁披水',
    ridge='104 1檐1面·瓦当40', drop='104 1檐1面·滴水40',
    cloud='104 1面·枋下云头0.1', reverse='104 1面·枋下云头0.-1', line='104 雀替·卷草浅线',
    rail='104 平座·栏下短柱', purlin='104 1檐1面·外二枋1', plank='104 第1檐 · 1面 · 望板',
)

GREY={'tile':'001 旧彩 / 收瓦泛水与压条','tube':'001 旧彩 / 正脊 · 叠涩脊座与压顶','trim':'001 正脊 · 压顶筒瓦 03'}

def stock_keys(code, name):
    if str(code)=='001': return name in GREY.values()
    return str(code)=='104' and (name in PARTS.values() or name.startswith(DOU))

AAA = Path(__file__).resolve().parents[2] / 'TianJianZong_AAA'
REVIEW = AAA/'reviews/全宗逐栋新旧并置/逐栋审核'
STONE = AAA/'建筑模板库/017_全石雕校正'
T = tan(pi/8)
LEVEL = (0, 6.45, 11.85, 16.75, 21.20, 25.20, 28.85)
EAVE = (3.90, 9.52, 14.72, 19.30, 23.48, 27.37, 30.94)
BODY = (4.64, 4.09, 3.69, 3.30, 2.96, 2.64, 2.35)
EDGE = (7.52, 6.83, 6.16, 5.57, 4.94, 4.45, 4.03)
NAMES = {'015':'镇山剑塔','016':'凌云塔','017':'天剑宗全石雕牌坊','018':'山门朱木坊'}

def imports():
    global bpy, M, V, np
    import bpy
    import numpy as np
    from mathutils import Matrix as M, Vector as V

def tr(x=0,y=0,z=0): return M.Translation((x,y,z))
def rz(a): return M.Rotation(a,4,'Z')
def sc(x,y=None,z=None): return M.Diagonal((x,y if y!=None else x,z if z!=None else x,1))
def distribute(a,b,n): return [a+(b-a)*i/max(1,n-1) for i in range(n)]
def span(o): return [o.matrix_world @ V(p) for p in o.bound_box]
def bounds(obs):
    axes=list(zip(*(p for o in obs for p in span(o))))
    return [min(c) for c in axes]+[max(c) for c in axes]
def obj(data, name, matrix, kind='实作'):
    o=bpy.data.objects.new(name, data)
    o['R01_门塔']=kind
    GROUP.objects.link(o)
    o.matrix_world=matrix
    return o

ASSEMBLY=[]
def group(name):
    global GROUP
    GROUP=bpy.data.collections.new(name)
    if name.startswith(('首层','原匾','原石雕实件')):
        bpy.context.scene.collection.children.link(GROUP)
    else:
        ASSEMBLY.append(GROUP)

def reuse(path,accept):
    """原器件只读抽取，断开旧场景父子层级，保留其装配世界矩阵。"""
    with bpy.data.libraries.load(str(path), link=False) as (src,dst):
        dst.objects=[n for n in src.objects if accept(n)]
    parts=[o for o in dst.objects if o and o.type=='MESH']
    for o in parts: GROUP.objects.link(o)
    bpy.context.view_layer.update()
    poses={o:o.matrix_world.copy() for o in parts}
    for o in parts:
        o.parent=None
        o.matrix_world=poses[o]
        o.hide_render=False
        o.hide_viewport=False
        o['R01_门塔']='移装'
    bpy.context.view_layer.update()
    return parts

def title_parts(code):
    path=AAA/'建筑模板库/宗门题匾'/(code+'.blend')
    with bpy.data.libraries.load(str(path), link=False) as (src,dst):
        dst.collections=[n for n in src.collections if '现装题匾' in n]
    assert dst.collections,code
    scene=bpy.context.scene
    for collection in dst.collections: scene.collection.children.link(collection)
    bpy.context.view_layer.update()
    signs=[]
    for coll in dst.collections:
        for old in coll.all_objects:
            if old.type!='MESH' or '匾后承木' in old.name: continue
            o=obj(old.data,old.name,old.matrix_world.copy(),'原题匾')
            for k in ('题字','题款','原文','书体','字序','阅读位次','构造分工'):
                if k in old: o[k]=old[k]
            signs.append(o)
        scene.collection.children.unlink(coll)
    bpy.context.view_layer.update()
    assert any(o.get('题字') for o in signs),code
    return signs

def plaque(parts,target,width):
    if not parts: raise ValueError('没有匹配到原字和匾框')
    x,y,z,X,Y,Z=bounds(parts)
    move=tr(*target)@sc(width/(X-x))@tr(-(x+X)/2,-Y,-(z+Z)/2)
    for o in parts: o.matrix_world=move@o.matrix_world

def library():
    global STOCK, MAT
    import 重构
    STOCK=重构.library('104',lambda n,d:stock_keys('104',n))
    MAT={}
    for k,n in PARTS.items():
        if n in STOCK:
            mats=[m for m in STOCK[n]['data'].materials if m]
            if mats: MAT[k]=next((m for m in mats if '绿琉璃' in m.name),mats[0]) if k in ('tile','tube') else mats[0]
    for k,f in dict(plank='wood',wood='beam',purlin='beam',bloom='line',stone='shoe').items():
        if k not in MAT and f in MAT: MAT[k]=MAT[f]
    for k,f in dict(beam='purlin',gold='bloom',trim='tube',eave='wood',slab='stone').items():
        if k not in MAT: MAT[k]=MAT[f]
    glazes=重构.library('001',lambda n,d:stock_keys('001',n))
    for k,n in GREY.items():
        choices=[m for m in glazes[n]['data'].materials if m]
        MAT[k]=next((m for m in choices if any(s in m.name for s in ('烟青烧陶','脊瓦深黛','脊瓦窑灰'))),choices[0])
    MAT['bronze']=MAT['gold'].copy()
    m=MAT['bronze']
    m.name='R01 · 风铎和铁索 · 熟铜'
    if m.node_tree:
        for node in m.node_tree.nodes:
            if node.type=='BSDF_PRINCIPLED':
                for key,val in {'Metallic':.79,'Roughness':.39,'Base Color':(.30,.135,.046,1)}.items():
                    s=node.inputs.get(key)
                    if s and not s.is_linked: s.default_value=val
                if node.inputs['Base Color'].is_linked:
                    s=node.inputs['Base Color']
                    c=m.node_tree.nodes.new('ShaderNodeMixRGB')
                    c.blend_type='MULTIPLY'
                    c.inputs[0].default_value=1
                    c.inputs[2].default_value=(.42,.34,.28,1)
                    m.node_tree.links.new(s.links[0].from_socket,c.inputs[1])
                    m.node_tree.links.new(c.outputs[0],s)

def fit(key, pose, center, size, title=None):
    row=STOCK[PARTS[key]]
    b=row['box']
    mid=[(b[i]+b[i+3])*.5 for i in range(3)]
    factors=[size[i]/max(.00001,b[i+3]-b[i]) for i in range(3)]
    return obj(row['data'],title or PARTS[key][4:],pose@tr(*center)@sc(*factors)@tr(*(-v for v in mid))@M(row['matrix']),'V14原构件')

def dou(pose,x,y,z,factor,depth=None):
    base=STOCK[DOU+'lu']['box']
    mount=pose@tr(x,y,z)@sc(factor,depth or factor,factor)@tr(-(base[0]+base[3])/2,-(base[1]+base[4])/2,-base[2])
    for n,r in STOCK.items():
        if n.startswith(DOU): obj(r['data'],'铺作 · '+n[len(DOU):],mount@M(r['matrix']),'V14铺作')

def post(pose,x,y,z,top,dia):
    shoe=.19*dia
    drum=.34*dia
    foot=z+shoe+drum
    pieces=[
        fit('shoe',pose,(x,y,z+shoe/2),(dia*1.65,dia*1.65,shoe)),
        fit('drum',pose,(x,y,z+shoe+drum/2),(dia*1.56,dia*1.56,drum)),
        fit('post',pose,(x,y,(foot+top)/2),(dia,dia,top-foot),'微卷杀 · 檐柱')]
    point=pose@V((x,y,z))
    for k,o in enumerate(pieces):
        o['柱位']=','.join(str(round(t,3)) for t in point)
        o['柱段']=k
    return pieces[-1]

class Work:
    """按料件写入 V05 料心、顺纹及横纹。石、瓦用米制分面展开。"""
    def __init__(self):
        self.v=[]; self.faces=[]; self.tags=[]; self.wood=[]; self.smooth=[]
    def add(self,verts,faces,key,smooth=False,grain=None):
        j=len(self.v)
        self.v.extend(verts)
        for i,face in enumerate(faces):
            self.faces.append(tuple(k+j for k in face))
            self.tags.append(key)
            self.smooth.append(bool(smooth is True or (smooth and i<len(faces)-2)))
        if grain is not None or MAT[key].get('V04木作'):
            if grain is None: grain=(1,0,0)
            a=V(grain).normalized()
            b=a.cross(V((0,0,1)) if abs(a.z)<.8 else V((0,1,0))).normalized()
            self.wood.append((j,len(self.v),sum((V(p) for p in verts),V())/len(verts),a,b))
    def loft(self,rings,key,smooth=False,grain=None):
        n=len(rings[0]); end=(len(rings)-1)*n
        f=[(j+i,j+(i+1)%n,j+(i+1)%n+n,j+i+n) for j in range(0,end,n) for i in range(n)]
        f.extend([tuple(reversed(range(n))),tuple(range(end,end+n))])
        self.add([p for ring in rings for p in ring],f,key,smooth,grain)
    def box(self,x,y,z,w,d,h,key,grain=None):
        if grain is None: grain=(1,0,0) if w>=max(d,h) else (0,1,0) if d>=h else (0,0,1)
        self.loft([[(x+i*w/2,y+j*d/2,Z) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))] for Z in (z-h/2,z+h/2)],key,grain=grain)
    def cut(self,xz,y0,y1,key):
        p=list(xz)
        if sum(u*Z-U*z for (u,z),(U,Z) in zip(p,p[1:]+p[:1]))<0: p.reverse()
        self.loft([[(x,y,z) for x,z in p] for y in (y1,y0)],key)
    def lathe(self,x,y,profile,key,n=24):
        self.loft([[(x+r*cos(a*2*pi/n),y+r*sin(a*2*pi/n),z) for a in range(n)] for z,r in profile],key,'sides',(0,0,1))
    def beam(self,p,q,width,depth,key,rounds=0):
        a,b=V(p),V(q)
        g=(b-a).normalized()
        u=g.cross(V((0,0,1)) if abs(g.z)<.9 else V((0,1,0))).normalized()
        v=g.cross(u)
        ring=([(cos(i*2*pi/rounds),sin(i*2*pi/rounds)) for i in range(rounds)] if rounds else [(-1,-1),(1,-1),(1,1),(-1,1)])
        self.loft([[t+u*(width*x/2)+v*(depth*y/2) for x,y in ring] for t in (a,b)],key,'sides' if rounds else False,g)
    def mesh(self, name):
        m=bpy.data.meshes.new(name)
        m.from_pydata(self.v,[],self.faces);m.update()
        keys=list(dict.fromkeys(self.tags))
        for k in keys: m.materials.append(MAT[k])
        m.polygons.foreach_set('material_index',np.array([keys.index(k) for k in self.tags],dtype=np.int32))
        m.polygons.foreach_set('use_smooth',np.asarray(self.smooth,dtype=bool))
        if self.wood:
            for t,n in enumerate(('V05_料心','V05_纵轴','V05_横轴')):
                arr=np.zeros((len(self.v),3),dtype='f4')
                for i,j,*ax in self.wood: arr[i:j]=ax[t]
                m.attributes.new(n,'FLOAT_VECTOR','POINT').data.foreach_set('vector',arr.ravel())
        normals=np.empty((len(m.polygons),3),'f4')
        m.polygons.foreach_get('normal',normals.ravel())
        loops=np.empty(len(m.loops),'i4')
        m.loops.foreach_get('vertex_index',loops)
        v=np.asarray([tuple(p) for p in self.v],dtype='f4')[loops]
        k=np.repeat(abs(normals).argmax(1),[len(f) for f in self.faces])
        tex=np.column_stack([np.where(k==0,v[:,1],v[:,0]),np.where(k==2,v[:,1],v[:,2])]).astype('f4')
        m.uv_layers.new(name='天剑殿 · 等尺纹理').data.foreach_set('uv',tex.ravel())
        m.update()
        return m
    def emit(self,name,transforms,bevel=0,kind='实作'):
        m=self.mesh(name)
        for pose in transforms:
            o=obj(m,name,pose,kind)
            if bevel:
                mod=o.modifiers.new('收棱','BEVEL')
                mod.width=bevel;mod.segments=2;mod.limit_method='ANGLE';mod.angle_limit=.49
                mod.harden_normals=True
                o.modifiers.new('保留面法线','WEIGHTED_NORMAL').keep_sharp=True
        return m

def roof(name,poses,w,r,topw,topr,eave,rise,lift,step=.23,gabled=False,ornate=False):
    """单坡。固定瓦距，至斜脊处裁断末节。板瓦槽、筒瓦脊、接缝、檐头各自成形。"""
    frame=Work();tiles=Work();turn=Work()
    courses=max(6,round(2*w/step))
    step=2*w/courses
    length=r-topr
    f=step/.235
    def point(u,v):
        # 横向三阶起翘，坡向连续举折，檐中保留轻微泄水坡。
        half=w+(topw-w)*v
        x=half*u
        z=eave+rise*(.235*v+.765*v*v)+lift*abs(u)**3.65*(1-v)**1.72
        return V((x,-r+length*v,z))
    def section(x,v):
        t=min(1.,(w-abs(x))/max(.0001,w-topw))*v
        return point(x/max(.0001,w+(topw-w)*t),t)
    # 封檐、望板、飞椽、出挑斜梁。
    n=2*courses
    for j in range(n):
        u,v=j*2/n-1,(j+1)*2/n-1
        a,b=point(u,0),point(v,0)
        frame.beam(a+V((0,.068*f,-.110*f)),b+V((0,.068*f,-.110*f)),.118*f,.174*f,'eave')
        frame.beam(a+V((0,.005*f,-.143*f)),b+V((0,.005*f,-.143*f)),.020*f,.026*f,'gold' if ornate else 'beam')
    for j in range(courses):
        # 顺坡铺望板，沿相邻板收缝，椽上不裸露瓦背。
        q=(j+.5)*2/courses-1
        pl=[]
        for t in distribute(1,0,13):
            ring=[]
            for shift,drop in ((-.997,-.103),(.997,-.103),(.997,-.046),(-.997,-.046)):
                p=point(q+shift/courses,t)
                p.z+=drop*f
                ring.append(p)
            pl.append(ring)
        frame.loft(pl,'plank',False,pl[-1][0]-pl[0][0])
        x=-w+(j+.5)*step
        vs=distribute(0,1,7)
        for t,h in zip(vs,vs[1:]):
            a,b=(section(x,v)+V((0,.055*f,-.13*f)) for v in (t,h))
            frame.beam(a,b,.092*f,.085*f,'plank',10)
    def profile(mat,xx,pp,steps):
        rings=[]
        for t,drip in reversed(steps):
            ring=[]
            for x,z in zip(xx,pp):
                p=section(x,t)
                p.z+=f*z+drip
                ring.append(p)
            rings.append(ring)
        tiles.loft(rings,mat,'sides')
    # 望板用跨坡闭合板，实心断面，逐条平行直瓦垄按坡程切断。
    for j in range(courses):
        a,b=-w+j*step,-w+(j+1)*step
        x=(a+b)/2
        q=min(1,(w-abs(x))/max(.0001,w-topw))
        count=max(1,round(math.hypot(length,rise)*q/.355))
        steps=[(0,0)]
        for k in range(count):
            steps.extend([((k+.49)/count,.002),((k+.96)/count,.0025)])
            steps.append(((k+1)/count,.009*f if k+1<count else .001))
        a=max(a,-w+.001);b=min(b,w-.001)
        # 俯瓦，搭口随宽度略有浮动。
        rng=[a,b,b,x+.31*step,x+.15*step,x,x-.15*step,x-.31*step,a]
        profile('tile',rng,[-.052,-.052,.034,.011,-.001,-.004,-.001,.011,.034],steps)
        if j:
            rad=step*(.236+.004*sin(j*6.124))
            xx=[a-rad,a+rad]+[a+rad*cos(t) for t in distribute(0,pi,9)]
            z=[.012,.012]+[.042+rad/f*sin(t) for t in distribute(0,pi,9)]
            profile('tube',xx,z,steps)
        for pose in poses:
            if j:
                p=point(a/w,0)+V((0,-.013*f,.043*f))
                fit('ridge',pose,p,(step*.555,step*.722,step*.56),'花心瓦当')
            p=point(x/w,0)+V((0,-.023*f,-.024*f))
            fit('drop',pose,p,(step*1.012,step*.68,step*.56),'叶瓣滴水')
    # 正视右缘为唯一一根垂脊，邻坡复用，末端由缓转急。
    path=[point(1,t)+V((0,0,.115*f)) for t in distribute(1,0,20)]
    x,y,z=path[-1]
    spread=min(.22*f,w*.045)
    path.extend([V((x+spread*t,y-spread*t,z+.38*f*t**1.95)) for t in distribute(.12,1,9)])
    for i,(p,q) in enumerate(zip(path,path[1:])):
        rate=max(.08,1.-max(0,i-18)/9)
        turn.beam(p,q,.205*f*rate,.23*f*rate,'trim',14)
        turn.beam(p+V((0,0,-.135*f*rate)),q+V((0,0,-.135*f*rate)),.205*f*rate,.112*f*rate,'tube')
        frame.beam(p+V((0,0,-.244*f*rate)),q+V((0,0,-.244*f*rate)),.160*f*rate,.164*f*rate,'wood')
    if not gabled or ornate:
        # 出檐风铎，实物悬索、翻唇、铜舌及叶片。
        x,y,z=point(1,.045)
        turn.lathe(x,y,[(z+t*f,u*f) for t,u in [(-.51,.115),(-.49,.118),(-.46,.096),(-.38,.074),(-.345,.071),(-.305,.028),(-.294,.014),(-.1,.014)]],'bronze',18)
        turn.lathe(x,y,[(z-.68*f,.013*f),(z-.50*f,.013*f)],'bronze',10)
        turn.cut([(x+u*f,z+t*f) for u,t in [(0,-.805),(-.064,-.657),(0,-.604),(.064,-.657)]],y-.008,y+.008,'gold')
    tiles.emit(name+' · 分垄筒板瓦',poses,kind='屋面')
    frame.emit(name+' · 封檐角梁与飞椽',poses)
    turn.emit(name+' · 垂脊与檐铎',poses)

def gallery_deck(radius,level,transforms,f):
    w=Work()
    for r,top,h,k in ((radius,level,.105*f,'slab'),(radius-.02*f,level-.105*f,.094*f,'wood'),(radius-.073*f,level-.199*f,.095*f,'beam'),(radius-.15*f,level-.294*f,.083*f,'plank')):
        w.loft([[(-r*T,-r,z),(r*T,-r,z),(1.24*T,-1.24,z),(-1.24*T,-1.24,z)] for z in (top-h,top)],k)
    w.emit('平座 · 叠涩承盘',transforms,.009)

def parapet(radius,level,f,transforms,grand):
    w=Work()
    half=radius*T
    y=-radius
    h=(.96 if grand else .89)*(.69+.31*f)
    for z,b,t,k in ((.11,.1,.085,'wood'),(.76,.086,.055,'purlin'),(1,.11,.08,'wood')):
        w.box(0,y,level+h*z,2*half,b*f,t*f,k)
    for i in range(3):
        length=2*half/3
        x=-half+length*i
        w.box(x,y,level+h*.55,.116*f,.116*f,h*1.1,'post')
        w.lathe(x,y,[(level+h*t,u*f) for t,u in [(1.08,.084),(1.105,.085),(1.14,.055),(1.195,.017)]],'bronze',12)
        for p in ([-.33,-.16,.16,.33] if grand else [-.4,-.23,-.1,.1,.23,.4]):
            w.box(x+length*(.5+p),y,level+.435*h,.046*f,.055*f,h*.65,'wood')
        xm=x+.5*length
        if grand:
            for sign in (-1,1):
                X=xm+sign*.16*length
                w.beam((xm,y,level+h*.20),(X,y,level+h*.45),.049*f,.05*f,'purlin')
                w.beam((xm,y,level+h*.70),(X,y,level+h*.45),.049*f,.05*f,'purlin')
            w.box(xm,y-.012,level+.45*h,.085*f,.07*f,.085*f,'gold')
        else:
            w.box(xm,y,level+.59*h,.91*length,.05*f,.049*f,'beam')
    w.emit('寻杖 · 棂心与望柱',transforms,.005)

def wall(core,base,top,f,opened,poses,grand):
    r=core
    thick=.42*f
    a=core*T
    g=Work(); casing=Work()

    half=(.77 if opened else .63)*(.50+.50*f)
    head=min(top-.32*f,base+2.6*(.45+.55*f))
    spring=head-(.87*half if opened else 0)
    # 双面斜裁砖芯，芯内留出开洞和真实拱腹。
    for sign in (-1,1):
        poly=[(half,-r),(a,-r),((r-thick)*T,-r+thick),(half,-r+thick)]
        if sign==-1:poly.reverse()
        g.loft([[(sign*x,y,z) for x,y in poly] for z in (base,top)],'wall')
    if opened:
        pts=[]
        for i in range(25):
            t=(i-12)/12
            pts.append((half*sin(t*pi/2),spring+half*(.70*cos(t*pi/2)+.17*(1-abs(sin(t*pi/2)))**3)))
        arch=[*pts,(half,top),(-half,top)]
        for i,((x,z),(X,Z)) in enumerate(zip(pts,pts[1:])):
            u=V((z-spring+.015,-x)).normalized()
            v=V((Z-spring+.015,-X)).normalized()
            dd=(.11 if i not in (11,12) else .16)*f
            casing.cut([(x,z),(X,Z),(X+dd*v.y,Z+dd*v.x),(x+dd*u.y,z+dd*u.x)],-r-.054*f,-r+.03,'stone')
        for s in (-1,1):
            casing.box(s*(half+.054*f),-r-.014,base+(spring-base)*.5,.108*f,.09*f,spring-base,'stone')
            casing.box(s*(half+.063*f),-r-.043,spring,.19*f,.13*f,.10*f,'slab')
            casing.box(s*(half+.06*f),-r+thick-.015,(spring+base)/2,.145*f,.146*f,spring-base,'wood')
            if base==0:
                # 四个入口均留真门洞，门扇在内壁之后旋至开位，门鼻朝向通道。
                X=s*(half-.055);Y=-r+thick+.035
                h=spring-.024
                for j in range(5): casing.box(X,Y+(j+.5)*.148,.051+h*.5,.062,.146,h,'wood')
                for t in (.037,.703):
                    casing.box(X,Y+t,.051+h*.5,.094,.069,h+.021,'post')
                for z in (.164,h*.38,h*.74,h-.05):
                    casing.box(X,Y+.37,z,.091,.614,.097,'beam')
                    for j in range(4):
                        yy=Y+.132+j*.16
                        casing.beam((X-s*.044,yy,z),(X-s*.058,yy,z),.027,.027,'gold',10)
                for z in (.314,h-.16):
                    casing.lathe(X,Y+.026,[(z,.069),(z+.097,.069)],'bronze',14)
                casing.box(X-s*.047,Y+.606,1.015,.026,.094,.123,'bronze')
                arc=[(X-s*.085,Y+.606+.055*cos(t),.98+.055*sin(t)) for t in distribute(0,2*pi,15)]
                for p,q in zip(arc,arc[1:]):casing.beam(p,q,.012,.012,'gold',8)
                casing.beam((X-s*.048,Y+.606,1.036),(X-s*.086,Y+.606,1.036),.022,.022,'bronze',10)
    else:
        arch=[(-half,spring),(half,spring),(half,top),(-half,top)]
        casing.box(0,-r+.24*f,(base+head)/2,half*2+.01,.097*f,head-base,'plank')
        for s in (-1,1):
            casing.box(s*(half-.04*f),-r+.03,(base+head)/2,.10*f,.15*f,head-base,'wood')
        for h in (.06,.32,.78,.96):
            casing.box(0,-r+.03,base+h*(head-base),2*half,.146*f,.09*f,'purlin')
        for x in distribute(-.79*half,.79*half,7 if grand else 9):
            casing.box(x,-r+.07,(base+head)/2,.039*f,.076*f,.89*(head-base),'wood')
    g.cut(arch,-r,-r+thick,'wall')
    for z,h in [(base+.084*f,.168*f),(top-.103*f,.206*f)]:
        for s in (-1,1):
            casing.box(s*(a+half)/2,-r-.022,z,a-half,.076*f,h,'stone' if z<base+.1 else 'beam')
    g.emit('砖芯 · 壶门洞券' if opened else '砖芯 · 深窗龛',poses,.007,kind='壶门' if opened else '窗龛')
    casing.emit('石券与护框' if opened else '退堂直棂格扇',poses,.006)

def lime(grand):
    # 石灰砂浆，表层只保留矿物料的细粒和浅起伏，无色斑或岁候。
    m=MAT['wall']=bpy.data.materials.new('石灰砂浆 · '+('土黄' if grand else '灰白'))
    m.use_nodes=True
    t=m.node_tree
    bs=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Roughness'].default_value=.82
    tex=t.nodes.new('ShaderNodeTexCoord')
    noise=t.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value=31
    noise.inputs['Detail'].default_value=4.5
    noise.inputs['Roughness'].default_value=.68
    t.links.new(tex.outputs['Object'],noise.inputs['Vector'])
    c=t.nodes.new('ShaderNodeMixRGB')
    c.inputs[1].default_value=(.32,.161,.071,1) if grand else (.36,.297,.22,1)
    c.inputs[2].default_value=(.61,.39,.188,1) if grand else (.67,.578,.44,1)
    t.links.new(noise.outputs['Fac'],c.inputs[0]); t.links.new(c.outputs[0],bs.inputs['Base Color'])
    bump=t.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.33
    bump.inputs['Distance'].default_value=.002
    t.links.new(noise.outputs['Fac'],bump.inputs['Height'])
    t.links.new(bump.outputs['Normal'],bs.inputs['Normal'])

def spiral(pose,s):
    t=Work()
    t.lathe(0,0,[(0,.212),(LEVEL[-1]+1.53,.174)],'wood',28)
    for i,(lo,hi) in enumerate(zip(LEVEL,LEVEL[1:])):
        count=math.ceil((hi-lo)*s/.178)
        start=i*pi/4
        rise=(hi-lo)/count
        angle=2.25*pi/count
        for j in range(count):
            z=lo+rise*(j+1)
            a=start+angle*j
            def polar(radius,h,shift=0):
                return (radius*sin(a+shift),-radius*cos(a+shift),h)
            outer=1.255 if j==count-1 else 1.218
            sect=[[polar(.205,H),polar(outer,H),polar(outer,H,angle),polar(.205,H,angle)] for H in (z-.082,z)]
            t.loft(sect,'plank',False,V(sect[0][1])-V(sect[0][0]))
            t.beam(polar(1.13,z-.13),polar(1.13,z+rise-.13,angle),.085,.134,'wood')
            t.beam(polar(.32,z+.67),polar(.32,z+rise+.67,angle),.05,.05,'wood',10)
            if j%3==0: t.beam(polar(.32,z),polar(.32,z+.67),.053,.053,'post')
    t.emit('内梯 · 六段回转梯与扶手',[pose],.004,kind='内梯')

def spire(pose,grand,lift):
    w=Work()
    w.lathe(0,0,[(33.80,.36),(34.04,.45),(34.12,.51),(34.18,.52),(34.23,.43),(34.26,.39),(34.33,.33),
                 (34.44,.41),(34.57,.44),(34.69,.39),(34.76,.29),(34.83,.24),(35.05,.235),
                 (36.22,.297),(37.38,.215),(37.81,.16),(38.55,.106),(39.69,.057)],'bronze',36)
    for j in range(9):
        z=34.81+j*.328
        r=(.36+.24*sin((j+1)*pi/10)-j*.013)*(1.07 if grand else .9)
        w.lathe(0,0,[(z,r*.6),(z+.091,r*.91),(z+.114,r),(z+.151,r),(z+.176,r*.84),(z+.194,r*.57)],'bronze',36)
        if j in (0,4,8):w.lathe(0,0,[(z+.116,r+.01),(z+.153,r+.01)],'gold',36)
    for z,b in [(37.65,.18),(38.32,.165),(38.52,.17)]:
        w.lathe(0,0,[(z,b*.81),(z+.02,b),(z+.085,b),(z+.115,b*.81)],'gold',24)
    w.lathe(0,0,[(38.66,.102),(38.76,.17),(38.89,.217),(38.99,.209),(39.12,.12),(39.16,.085)],'gold',32)
    if grand:
        w.cut([(-.049,39.13),(-.135,39.33),(-.072,39.69),(0,40.64),(.072,39.69),(.135,39.33),(.049,39.13)],-.041,.041,'gold')
        w.cut([(-.27,39.3),(-.253,39.21),(0,39.25),(.253,39.21),(.27,39.3),(0,39.345)],-.073,.073,'bronze')
    else:
        w.lathe(0,0,[(39.13,.065),(39.33,.145),(39.47,.182),(39.61,.151),(39.75,.074),(40.64,.005)],'gold',28)
    for j in range(4):
        a=pi/8+j*pi/2
        pts=[]
        for t in distribute(0,1,24):
            r=.141+(EDGE[-1]/cos(pi/8)-.141)*t
            z=37.73+(EAVE[-1]+lift+.17-37.73)*t-.53*t*(1-t)
            pts.append((r*sin(a),-r*cos(a),z))
        for p,q in zip(pts,pts[1:]): w.beam(p,q,.021,.021,'bronze',8)
    w.emit('铁刹 · 覆钵、相轮与四方系索',[pose],kind='塔刹')

def tower(code):
    grand=code=='015'
    s=1.48 if grand else 1.2
    group('首层 · 原台明、原题额')
    source,=REVIEW.glob(code+'*.blend')
    foot=('台明','台基','踏道')
    base=reuse(source,lambda n:n.removeprefix(code+' ').startswith(foot))
    signs=title_parts(code)
    if not base: raise ValueError('塔座未匹配')
    box=bounds(base)
    platform=bounds([o for o in base if '踏道' not in o.name])
    shift=tr(-(platform[0]+platform[3])/2,-(platform[1]+platform[4])/2,-box[2])
    for o in base: o.matrix_world=shift@o.matrix_world
    ground=box[5]-box[2]
    frame=tr(0,0,ground)@sc(s)
    lime(grand)
    gallery=[c+d*(1 if grand else .955) for c,d in zip(BODY,(1.30,1.12,1.08,1.03,.98,.92,.86))]
    for i,(z,e,r,a,c) in enumerate(zip(LEVEL,EAVE,EDGE,gallery,BODY)):
        group(f'第{i+1}层 · 砖芯、廊架与平座')
        poses=[frame@rz(j*pi/4) for j in range(8)]
        f=1-.065*i
        upright=(.319 if grand else .285)*f
        loft=(.84 if grand else .72)*f
        lift=(.77-.033*i)*(1 if grand else 1.24)
        if i:
            gallery_deck(a+.32*f,z,poses,f)
            parapet(a+.17*f,z,f,poses,grand)
        top=LEVEL[i+1]-.31*(f-.065) if i<6 else 31.28
        for j in range(2):
            wall(c,z,top,f,j==0,poses[(j+i)%2::2],grand)
        seat=e-.26*f-loft*1.014
        rail=seat-.165*f
        if not i:
            plaque(signs,(0,-s*(a+.154*f),ground+s*(seat-.161*f)),2.18*s)
        # 额枋、大斗两跳，柱头斜转 22.5°。梁头按柱距和出檐重排。
        walltie=Work()
        for radius,Z,thick,H,key in ((a,rail,.312*f,.320*f,'beam'),(a,seat-.023*f,.36*f,.072*f,'purlin'),
                                    (a+.665*loft,e-.304*f,.144*f,.145*f,'purlin'),(a-.63*loft,e-.27*f,.15*f,.154*f,'wood')):

            walltie.loft([[(u*R*T,-R,h) for u,R in ((-1,radius+thick/2),(1,radius+thick/2),(1,radius-thick/2),(-1,radius-thick/2))] for h in (Z-H/2,Z+H/2)],key)
        for y in (a-.035*f,a+.644*loft):
            walltie.beam((y*T,-y,e-.25*f),(c*T,-c,e-.24*f),.176*f,.142*f,'wood')
        for x in distribute(-.81*a*T,.81*a*T,4 if i<3 else 3):
            walltie.beam((x,-a,e-.22*f),(x,-c,e-.17*f),.105*f,.127*f,'plank')
        for x in (-a*T,a*T):
            inward=1 if x<0 else -1
            walltie.beam((x,-a,rail-.45*f),(x+inward*.69*f,-a,rail-.11*f),.121*f,.12*f,'beam')
        # 举架随坡面重算。两层挑檩之间设置短瓜柱、驼峰和顺坡承板木。
        inn=gallery[i+1]+.28*(f-.065) if i<6 else .225
        high=LEVEL[i+1]-.29*(f-.065) if i<6 else 34.026
        support=a+.665*loft
        def under(u,rho):
            v=min(1.,(r-rho)/(r-inn))
            zroof=e+(high-e)*(.235*v+.765*v*v)+lift*abs(u)**3.65*(1-v)**1.72
            return V((rho*T*u,-rho,zroof-.207*f))
        links=distribute(-1,1,7)
        for u,v in zip(links,links[1:]):
            walltie.beam(under(u,support),under(v,support),.129*f,.132*f,'wood')
        for u in links[1:]:
            p=under(u,support)
            walltie.beam((p.x,p.y,e-.255*f),p,.128*f,.137*f,'post')
            walltie.box(p.x,p.y,p.z-.079*f,.252*f,.172*f,.112*f,'purlin')
            vv=[under(u,t) for t in distribute(r-.069*f,inn,7)]
            for p,q in zip(vv,vv[1:]):
                walltie.beam(p,q,.098*f,.120*f,'plank')
        walltie.emit('阑额、普拍枋与内外承檩',poses,.006)
        for j,pose in enumerate(poses):
            post(pose,a*T,-a,z,seat-.018*f,upright)
            dou(pose@rz(pi/8),0,-a/cos(pi/8),seat,loft,loft*1.12)
            for x in ((-.37*a*T,.37*a*T) if i<3 else (0,)):
                dou(pose,x,-a,seat,loft,loft)
            if i or j:
                fit('bloom',pose,(0,-a-.159*f,rail),(2*a*T-.52*f,.009,.204*f),'阑额团花')
            for sign in (-1,1):
                fit('cloud' if sign==-1 else 'reverse',pose,(sign*(a*T-.45*f),-a,seat-.438*f),(.74*f,.16*f,.255*f),'透雕雀替')
        group(f'第{i+1}檐 · 八坡分垄')
        roof(f'第{i+1}檐',poses,r*T,r,inn*T,inn,e,high-e,lift,(.255 if grand else .244)*(.86+.14*f),ornate=grand)
    group('塔内及塔刹')
    spiral(frame,s)
    spire(frame,grand,lift)

def kiosk(x,w,d,e,h,major):
    k='明楼' if major else ('西梢楼' if x<0 else '东梢楼')
    group(k+' · 封檐、戗脊与吻兽')
    rise=.473 if major else .32
    pitch=.211 if major else .195
    mount=tr(x)
    slope=[mount,mount@rz(pi)]
    flank=[mount@rz(j*pi/2)@tr(0,d-w) for j in (1,3)]
    roof(k,slope,w,d,w-d,0,e,h,rise,pitch,True,major)
    roof(k+'山面',flank,d,d,.002,0,e,h,rise,pitch,True,major)
    core=Work()
    f=1 if major else .78
    z=e+h
    l=w-d
    # 朱木坊三楼。托脊木压在椽头之下，脊底另砌卧砖，避免在瓦面露木。
    for dz,depth,height,key in ((-.278,.165,.225,'wood'),(-.089,.265,.194,'trim'),
                                (.068,.268,.150,'trim'),(.160,.293,.051,'tube'),(.204,.184,.070,'trim')):
        core.box(0,0,z+f*dz,2*l,depth*f,height*f,key)
    for s in (-1,1):
        # 吻身和双鳍共用原雕件的切分面。按同一组原坐标变换，严禁分件居中缩放。
        body=STOCK[PARTS['left' if s==-1 else 'right']]
        crown=STOCK['104 第四檐歇山 · 双鳍'+('' if s==-1 else '.001')]
        bb=body['box']
        assert abs(bb[5]-crown['box'][2])<.001
        scale_z=.765*f/(crown['box'][5]-bb[2])
        assembly=(mount@tr(s*l,0,z+.035*f)@sc(.935*f,.935*f,scale_z)
                  @tr(-(bb[0]+bb[3])*.5,-(bb[1]+bb[4])*.5,-bb[2]))
        for n,row in (('鱼吻 · 吻身',body),('鱼吻 · 双鳍',crown)):
            obj(row['data'],n,assembly@M(row['matrix']),'V14原构件')
    def roofline(t):
        return e+h*(.235*t+.765*t*t)
    for j in range(3):
        q=(j+1)/4
        r=d*(1-q)
        zp=roofline(q)-.292*f
        for sign in (-1,1): core.box(0,sign*r,zp,(w-r*.13-q*d)*2-.31,.165*f,.167*f,'plank')
    for X in distribute(-l*.86,l*.86,3 if major else 2):
        core.box(X,0,e-.16*f,d*.16,1.77*d,.22*f,'beam')
        core.box(X,0,e+h*.5-.213*f,.196*f,.156*f,h-.106*f,'wood')
        for s in (-1,1):
            # 分段抬梁，在每道金檩下承托。单根直斜撑的弦高中部会越出凹瓦坡。
            joints=[(X,s*d*.83,e-.243*f)]
            joints.extend((X,s*d*(1-t),roofline(t)-.444*f) for t in (.25,.5,.75,1.))
            for p,q in zip(joints,joints[1:]):
                core.beam(p,q,.157*f,.158*f,'plank')
    core.emit(k+' · 脊座、金檩和脊瓜柱',[mount],.009)

def lamp(w,x,y,z):
    w.lathe(x,y,[(z+t,r) for t,r in [(0,.019),(.082,.036),(.107,.128),(.154,.194),(.192,.207),(.206,.194)]],'bronze',16)
    body=[(.200,.161),(.249,.216),(.696,.216),(.747,.161)]
    w.lathe(x,y,[(z+t,r) for t,r in body],'silk',8)
    for j in range(8):
        a=j*pi/4
        pts=[(x+r*cos(a),y+r*sin(a),z+t) for t,r in body]
        for p,q in zip(pts,pts[1:]): w.beam(p,q,.021,.021,'wood',8)
    for t in (.253,.283,.66,.69):w.lathe(x,y,[(z+t,.221),(z+t+.011,.221)],'bronze',8)
    w.lathe(x,y,[(z+t,r) for t,r in [(.73,.204),(.759,.269),(.786,.269),(.829,.146),(.867,.048),(.908,.041),(.92,.016),(1.085,.016)]],'bronze',16)

def gate():
    import 重构
    fin='104 第四檐歇山 · 双鳍'
    STOCK.update(重构.library('104',lambda n,d:n in (fin,fin+'.001')))
    source,=REVIEW.glob('018*.blend')
    group('原匾 · 山门')
    lettering=title_parts('018')
    plaque(lettering,(0,-.351,5.885),3.566)
    paintings=reuse(source,lambda n:'木坊 · 彩绘门枋与雀替' in n)
    if paintings:
        x,y,z,X,Y,Z=bounds(paintings)
        mount=tr(0,-.279,6.127)@sc(7.07/(X-x),.126/max(.001,Y-y),1.656/(Z-z))@tr(-(x+X)/2,-(Y+y)/2,-(z+Z)/2)
        for o in paintings: o.matrix_world=mount@o.matrix_world
    group('四柱 · 抱箍、斜撑与夹柱石')
    iron=Work(); floor=Work(); brace=Work()
    m=M.Identity(4)
    for x in (-7.15,-3.40,3.40,7.15):
        main=abs(x)<5
        dia=.615 if main else .508
        top=7.014 if main else 5.185
        floor.box(x,0,.071,1.35,1.35,.142,'stone')
        floor.box(x,0,.193,1.186,1.186,.104,'slab')
        post(m,x,0,.245,top,dia)
        for side in (-1,1):

            foot=side*1.64
            floor.box(x,foot,.133,.724,.857,.266,'stone')
            floor.box(x,foot,.311,.594,.697,.103,'slab')
            tip=4.31 if main else 3.46
            brace.beam((x,side*1.635,.32),(x,side*.146,tip),.219,.224,'wood')
            brace.beam((x,side*1.59,.377),(x,0,.377),.216,.143,'plank')
            iron.box(x,side*1.635,.433,.248,.251,.151,'bronze')
            iron.box(x,side*1.635,.503,.261,.262,.024,'gold')
        for z in (.274+dia*.54,1.023,4.118 if main else 3.285,top-.169):
            r=dia*.492
            iron.lathe(x,0,[(z+h,r+e) for h,e in ((0,.009),(.012,.026),(.024,.022),(.096,.022),(.107,.026),(.12,.009))],'bronze',36)
            for i in range(12):
                a=i*pi/6
                iron.beam((x+r*cos(a),r*sin(a),z+.061),(x+(r+.039)*cos(a),(r+.039)*sin(a),z+.061),.037,.037,'gold',10)
    for first,last,n in ((-6.49,-4.06,3),(-2.74,2.74,7),(4.06,6.49,3)):
        u=(last-first)/n
        for i in range(n):
            floor.box(first+(i+.5)*u,0,.048,u-.008,1.937,.096,'slab')
    iron.emit('柱箍及鼓钉',[m])
    floor.emit('压脚石、过槛与系柱石',[m],.017)
    brace.emit('前后戗杆入柱与地栿',[m],.012)
    group('明间、梢间 · 阑额花板与补间铺作')
    trellis=Work();lights=Work()
    for x,half,seat,bottom,n in ((0,3.40,7.014,5.42,7),(-5.275,1.875,5.185,4.215,4),(5.275,1.875,5.185,4.215,4)):
        main=x==0
        f=1 if main else .757
        length=2*half
        for z,d,t,key in ((bottom+.171*f,.413,.343,'beam'),(seat-.235*f,.415,.314,'purlin'),(seat-.04*f,.445,.087,'beam')):
            trellis.box(x,0,z,length+.22,d*f,t*f,key)
            for s in (-1,1):
                trellis.box(x,s*(d*f/2+.003),z+t*f*.36,length-.252,.015,.013,'gold')
                trellis.box(x,s*(d*f/2+.003),z-t*f*.36,length-.252,.015,.013,'gold')
        for s in (-1,1):
            fit('cloud' if s==-1 else 'reverse',m,(x+s*(half-.79*f),0,bottom-.234*f),(1.39*f,.247*f,.48*f),'额下木雀替')
            X=x+s*(half-.192)
            trellis.beam((X,0,bottom-.687*f),(X-s*1.123*f,0,bottom-.09*f),.18*f,.219*f,'wood')
        for j in (-1,1):
            rot=tr(x)@rz(0 if j==-1 else pi)
            for u in (-1,1):
                fit('bloom',rot,(half*.443*u,-.209*f-.006,seat-.228*f),(half*.79,.01,.208*f),'青地如意花心')
        lo=bottom+.343*f
        hi=seat-.39*f
        bays=10 if main else 7
        clear=(length-.331)/bays
        for j in range(bays):
            mid=x+clear*(j-(bays-1)/2)
            trellis.box(mid-clear/2,0,(lo+hi)/2,.057,.154,hi-lo,'wood')
            for s in (-1,1):
                trellis.beam((mid,0,lo+.021),(mid+s*clear*.43,0,(hi+lo)/2),.069,.065,'purlin')
                trellis.beam((mid,0,hi-.021),(mid+s*clear*.43,0,(hi+lo)/2),.069,.065,'purlin')
            if main: trellis.box(mid,0,(lo+hi)/2,.117,.127,.117,'gold')
        if main:
            for u in (-1,1):
                trellis.box(u*1.27,-.238,5.884,.147,.256,.974,'wood')
                trellis.box(u*1.27,-.271,5.476,.217,.289,.102,'bronze')
        else: lamp(lights,x,0,bottom-1.08)
        # 出跳与两排承檩随明次楼变化，不将门楼整段缩放。
        bearing=(1.833 if main else 1.28)
        xs=distribute(x-half,x+half,n) if main else distribute(x-half+.445,x+half-.445,n)
        for X in xs:
            dou(m,X,0,seat,f,bearing)
        for s in (-1,1):
            trellis.box(x,s*bearing*.657,seat+.991*f,(length+.774 if main else length-.52),.209*f,.196*f,'beam')
            trellis.box(x,s*bearing*.314,seat+.979*f,(length+.634 if main else length-.51),.204*f,.166*f,'wood')
        if not main:
            # 梢间外柱用短梁伸入两跳，内端靠明柱插接。
            trellis.box(x,0,seat-.136,length,.468,.223,'wood')
    trellis.emit('三间 · 檐枋、花格与双托挂',[m],.007)
    lights.emit('梢间 · 八角绢灯，无光源',[m])
    kiosk(0,4.81,1.885,8.205,1.915,True)
    for side in (-1,1): kiosk(side*5.842,2.127,1.236,6.125,1.165,False)

def cartouche(w,x,y,z,width,height,key='relief',depth=.036,rail=.044):
    # 四角折线回交的抹角框，框心让出原稿浮雕。
    a=width/2; b=height/2; d=min(a,b)*.16
    for side in (-1,1):
        w.box(x,y,z+side*b,width-2*d,depth,rail,key)
        w.box(x+side*a,y,z,rail,depth,height-2*d,key)
        for t in (-1,1):
            w.beam((x+side*(a-d),y,z+t*b),(x+side*a,y,z+t*(b-d)),depth,rail,key)

def stone_cloud(w,mid,y,z,scale):
    # 透雕抱璧。中心双环、左右卷云和斜出枝真正咬合。
    for r in (.216,.146):
        arc=[V((mid+scale*r*cos(t),y,z+scale*r*sin(t))) for t in distribute(0,2*pi,29)]
        for p,q in zip(arc,arc[1:]): w.beam(p,q,.128*scale,.061*scale,'relief',10)
    path=[(.201,.004),(.242,.114),(.352,.18),(.477,.169),(.554,.092),(.546,.022),(.498,-.019),(.448,.011),(.445,.055),(.469,.08)]
    tail=[(.547,.08),(.608,.079),(.72,.107),(.84,.186),(1.04,.24),(1.21,.26)]
    for s in (-1,1):
        for profile in (path,tail,[(.202,-.025),(.33,-.151),(.568,-.183),(.737,-.165),(.851,-.087),(.832,-.019),(.751,-.004),(.706,-.048)]):
            pts=[V((mid+s*u*scale,y,z+v*scale)) for u,v in profile]
            for a,b in zip(pts,pts[1:]): w.beam(a,b,.148*scale,.064*scale,'relief',9)
        w.beam((mid+s*.411*scale,y,z+.168*scale),(mid+s*.411*scale,y,z+.32*scale),.103*scale,.079*scale,'body')
        w.beam((mid+s*.552*scale,y,z-.18*scale),(mid+s*.552*scale,y,z-.32*scale),.103*scale,.079*scale,'body')

def stone_gate():
    import csv
    global MAT
    path=STONE/'天剑宗_017全石雕牌坊.blend'
    records=list(csv.DictReader((STONE/'复核/逐件清单.csv').read_text(encoding='utf-8-sig').splitlines()))
    redo={'正身石柱','通间石额枋','石蜀柱与贴柱','次间压枋石','中央上额','通长承檐石帽','台面方石','踏步石'}
    groups={r['可编辑构件']:r['工种'] for r in records}
    keep={n for n,cat in groups.items() if cat not in redo}
    group('原石雕实件 · 五楼石栱檐板、题刻与抱鼓')
    old=reuse(path,lambda n:n in keep)
    diff=keep-{o.name for o in old}
    if diff: raise ValueError(('缺石作',len(diff),sorted(diff)[:8]))
    for o in old: o['R01_门塔']='原石 · '+groups[o.name]
    MAT={k:bpy.data.materials.get('017石_'+k) for k in ('body','dark','relief','paving')}
    if MAT['paving'] is None:
        with bpy.data.libraries.load(str(path), link=False) as (src,dst):
            dst.materials=['017石_paving']
        MAT['paving']=dst.materials[0]
    if not all(MAT.values()):raise ValueError(('缺石料',list(MAT)))
    m=M.Identity(4)
    group('台明 · 台面分缝、过阶及压边')
    # 采用原各石档位，重做双层止口、条石拼缝和柱枋分件。
    for i,r in enumerate(records):
        kind=r['工种']
        if kind not in redo: continue
        a,b,c,A,B,C=(float(r[k]) for k in ('xmin','ymin','zmin','xmax','ymax','zmax'))
        x,y,z=(a+A)/2,(b+B)/2,(c+C)/2
        w,d,h=A-a,B-b,C-c
        stone=Work()
        if kind=='台面方石':
            # 斧凿压口，拼缝按原石材档位交接。
            stone.box(x,y,z,w,d,h,'paving')
        elif kind=='踏步石':
            stone.box(x,y,z-.025,w,d-.018,h-.05,'paving')
            stone.box(x,y,C-.025,w,d,.05,'paving')
        else:continue
        stone.emit(kind+f' · {i:03d}',[m],.006,kind='石作 · 铺地')
    group('四柱与通间额枋 · 青灰麻石细錾')
    for r in records:
        kind=r['工种']
        if kind not in redo or kind in ('台面方石','踏步石'):continue
        a,b,c,A,B,C=(float(r[k]) for k in ('xmin','ymin','zmin','xmax','ymax','zmax'))
        x,y,z=(a+A)/2,(b+B)/2,(c+C)/2
        w,d,h=A-a,B-b,C-c
        st=Work()
        if kind=='正身石柱':
            def post_ring(height,batter):
                X=w/2-batter;Y=d/2-batter;t=.084
                return [(x+u,y+v,height) for u,v in ((-X+t,-Y),(X-t,-Y),(X,-Y+t),(X,Y-t),(X-t,Y),(-X+t,Y),(-X,Y-t),(-X,-Y+t))]
            st.loft([post_ring(q,t) for q,t in ((c,0),(c+.182,0),(c+.242,.019),(C-.38,.027),(C-.29,0),(C,0))],'body')
            for side in (-1,1):
                # 磨边与上下花板避开原柱联。
                q=b+.013 if side<0 else B-.013
                for sx in (-1,1):
                    st.box(x+sx*(w/2-.117),q,z,.048,.057,h-.428,'relief')
                ranges=[(c+.29,4.954),(9.728,C-.395)] if abs(x)<7 and side==-1 else [(c+.29,9.522),(9.72,C-.395)]
                for lo,hi in ranges:
                    cartouche(st,x,q,(lo+hi)/2,w-.306,hi-lo,'relief',.055,.046)
                    for sg in (-1,1):
                        zt=(hi-.233) if sg>0 else (lo+.233)
                        st.beam((x-.15,q,zt),(x,q,zt+.128),.065,.044,'relief')
                        st.beam((x+.15,q,zt),(x,q,zt+.128),.065,.044,'relief')
                        st.beam((x-.15,q,zt),(x,q,zt-.128),.065,.044,'relief')
                        st.beam((x+.15,q,zt),(x,q,zt-.128),.065,.044,'relief')
        elif kind in ('通间石额枋','中央上额'):
            # 主额跨度范围内，枋底取原 12.663。原放样两侧的落肩另做石腿。
            if c<11.401 and w>10:
                for s in (-1,1):
                    st.box(x+s*(w/2-.0845),y,(c+12.663)/2,.169,d,12.663-c,'body')
                c=12.663
                z=(c+C)/2
                h=C-c
            st.box(x,y,z,w,d-.035,h,'body')
            for front in (b+.009,B-.009):
                cartouche(st,x,front,z,w-.293,h-.164,'relief',.05,.053)
                for q in (c+.041,C-.041): st.box(x,front,q,w-.09,.06,.053,'body')
            if h<.90 and c<12:
                # 次间下额通面云璧，小枝藏进抽槽。保留上额原卷山浮雕。
                for sub in (-1,0,1):stone_cloud(st,x+sub*1.632,b+.022,z,.665)
        elif kind=='石蜀柱与贴柱':
            for t,dep,H in ((c+.075,.012,.15),(C-.075,.012,.15),(z,.079,h-.3)):
                st.box(x,y,t,w-(.047 if t==z else 0),d-dep,H,'body')
            if w>.4: cartouche(st,x,b+.022,z,w-.154,h-.474,'relief',.075,.029)
        else:
            rings=[]
            for t,u in ((0,.055),(.12,.014),(.21,.014),(.31,.081),(.59,.081),(.75,.024),(.82,0),(1,0)):
                rings.append([(a,b+u,c+t*h),(A,b+u,c+t*h),(A,B-u,c+t*h),(a,B-u,c+t*h)])
            st.loft(rings,'relief')
        st.emit('新錾 · '+r['可编辑构件'],[m],.009,kind='石作 · '+kind)
    # 不填整片云板。左右对称，石环之间留出真实透空。
    group('明间与次间 · 镂空抱璧花板')
    filigree=Work()
    for x,z,w,h,n in ((0,14.618,6.927,1.63,3),(-9.108,12.709,5.51,.864,3),(9.108,12.709,5.51,.864,3)):
        step=w/n
        f=min(.79*step/2.42,(h-.126)/.64)
        for i in range(n):
            pos=x+(i-(n-1)/2)*step
            stone_cloud(filigree,pos,-.485,z,f)
            for s in (-1,1):
                filigree.box(pos,-.485,z+s*.34*f,step,.234,.088,'body')
                if h>.84:filigree.box(pos,-.485,z+s*(h/4+.17*f),.176,.214,h/2-.34*f,'relief')
                X=pos+s*.463*step
                filigree.beam((pos+s*1.2*f,-.485,z+.254*f),(X,-.485,z+.339*f),.123,.062,'body')
    filigree.emit('透雕云板 · 双卷抱璧',[m])

DESIGN={
    '015':'七层八角重檐，赭壁、剑首相轮、菱花阑槛和交替壶门，原镇山剑塔题额。',
    '016':'七层八角攒尖，灰白粉壁、长身宝珠、直棂平座与高起翘，原凌云塔题额。',
    '017':'四柱三间五楼全石雕，重开柱枋、透雕云璧及踏道，依实测安装原五楼石檐、题联与抱鼓。',
    '018':'四柱三间高低三楼，朱木戗杆、格心、八角绢灯、原山门题额和曲面分垄瓦。',
}
def build(code):
    imports()
    code=str(code).zfill(3)
    if code not in DESIGN: raise ValueError(code)
    before=set(bpy.context.scene.objects)
    if code=='017': stone_gate()
    else:
        library()
        if code=='018': gate()
        else: tower(code)
    scene=bpy.context.scene
    for collection in ASSEMBLY:scene.collection.children.link(collection)
    ASSEMBLY.clear()
    bpy.context.view_layer.update()
    things=[o for o in scene.objects if o.type=='MESH' and o not in before]
    pivot=bpy.data.objects.new(code+' · 台明投影中心',None)
    scene.collection.objects.link(pivot)
    pivot.empty_display_size=.22
    pivot['R01']=code
    pivot['设计']=DESIGN[code]
    for o in things:o.parent=pivot
    return audit(code)

def audit(code):
    from collections import Counter
    imports()
    code=str(code).zfill(3)
    bpy.context.view_layer.update()
    pivot,=[o for o in bpy.context.scene.objects if o.get('R01')==code]
    obs=[o for o in bpy.context.scene.objects if o.parent==pivot and o.type=='MESH']
    assert obs
    box=bounds(obs)
    assert all(map(math.isfinite,box)) and box[5]>9,box
    roles=Counter(o['R01_门塔'] for o in obs)
    data={o.data for o in obs}
    assert all(len(me.vertices)>0 and len(me.polygons)>0 for me in data)
    deps={me.library for me in data if me.library}
    deps.update(m.library for me in data for m in me.materials if m and m.library)
    links=sorted({Path(bpy.path.abspath(lib.filepath)).name for lib in deps})
    posts=[o for o in obs if o.name.startswith('微卷杀 · 檐柱') or o['R01_门塔']=='石作 · 正身石柱']
    if code=='017':
        assert all(m.name.startswith('017石_') for me in data for m in me.materials if m)
        assert len(posts)==4 and roles['原石 · 石额字']==3
        assert roles['原石 · 石檐斗栱']==536 and roles['石作 · 铺地']==154,roles
        axes=sorted([round((b[0]+b[3])*.5,3) for b in map(lambda o:bounds([o]),posts)])
        assert all(abs(x-y)<.003 for x,y in zip(axes,(-12.316,-5.9,5.9,12.316))),axes
        extra=dict(eaves=5,passages=3,axes=axes,plaque='天劍宗')
    elif code=='018':
        assert len(posts)==4 and roles['屋面']==12 and roles['原题匾']>=2,roles
        axes=sorted([round((b[0]+b[3])*.5,3) for b in map(lambda o:bounds([o]),posts)])
        assert all(abs(x-y)<.002 for x,y in zip(axes,(-7.15,-3.4,3.4,7.15))),axes
        extra=dict(eaves=3,passages=3,axes=axes,plaque='山門')
    else:
        assert len(posts)==56 and roles['屋面']==56 and roles['壶门']==roles['窗龛']==28,roles
        assert roles['内梯']==roles['塔刹']==1
        eaves=sorted(Counter(round(o.matrix_world.translation.z+min(v.co.z for v in o.data.vertices)*o.matrix_world.to_scale().z,3) for o in obs if o['R01_门塔']=='屋面'))
        assert len(eaves)==7,eaves
        extra=dict(eaves=7,faces_per_storey=8,openings=28,niches=28,roof_min_z=eaves,plaque='鎮山劍塔' if code=='015' else '凌雲塔')
    lettering=[]
    for o in obs:
        text=o.get('题字') if code!='017' else (o.name.rsplit(' ',1)[-1] if o['R01_门塔']=='原石 · 石额字' else '')
        if text:
            b=bounds([o])
            lettering.append((max(b[3]-b[0],b[5]-b[2]),(b[0]+b[3])*.5,text))
    # 题额旁还保留小字款印。只按字面尺寸筛选主字，再独立检查右起字序。
    lettering=[(x,t) for span,x,t in sorted(lettering,reverse=True)[:len(extra['plaque'])]]
    inscription=''.join(v for _,v in sorted(lettering,reverse=True))
    assert inscription==extra['plaque'],(code,inscription,lettering)
    extra['plaque_x']=[round(x,3) for x,t in sorted(lettering,reverse=True)]
    if code!='017':
        joints={}
        for o in obs:
            if '柱位' in o: joints.setdefault(o['柱位'],{})[o['柱段']]=bounds([o])
        gaps=[]; offsets=[]
        for parts in joints.values():
            a,b,c=(parts[j] for j in range(3))
            gaps.extend((abs(a[5]-b[2]),abs(b[5]-c[2])))
            for axis in (0,1):
                centres=[(p[axis]+p[axis+3])*.5 for p in (a,b,c)]
                offsets.append(max(centres)-min(centres))
        assert len(joints)==len(posts) and max(gaps)<.005,(len(joints),len(posts),max(gaps))
        extra.update(max_joint_mm=round(max(gaps)*1000,2),max_offset_mm=round(max(offsets)*1000,2))
    return dict(code=code,title=NAMES[code],design=pivot['设计'],objects=len(obs),meshes=len(data),
        faces=sum(len(o.data.polygons) for o in obs),bounds=[round(v,4) for v in box],
        size=[round(box[i+3]-box[i],4) for i in range(3)],posts=len(posts),roles=dict(sorted(roles.items())),
        stock=links,linked_meshes=sum(me.library is not None for me in data),**extra)
