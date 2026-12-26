"""按各院的柱距、开间与檐高重新放样，网格和材质取自 V14 原生构件。"""
from pathlib import Path
import bpy
import json
import re
import math
from mathutils import Matrix as M, Vector as V

ROOT = Path(__file__).resolve().parent
STOCK = ROOT / '构件库'
V14 = ROOT.parent / '天剑殿与藏经阁_写实精修_V14'
TITLES = {'002':'文淵齋','003':'問道院','005':'煉丹堂','006':'傳功堂','009':'朝陽院','010':'落霞院','013':'百兵閣','014':'棲霞閣'}
def bounds(points):
    xyz = list(zip(*points))
    return [min(p) for p in xyz] + [max(p) for p in xyz]

def bbox(o):
    return bounds(o.matrix_world @ V(p) for p in o.bound_box)

def stock(code):
    """单次从 V14 提取实物，写出仅含 mesh 及其依赖的库，禁止场景复制。"""
    code = str(code).zfill(3)
    path, = V14.glob(code+'*.blend')
    STOCK.mkdir(exist_ok=True)
    import 门塔
    other = getattr(门塔, 'stock_keys', lambda *_:False)
    def wanted(n):
        if not n.startswith(code+' ') or '狮' in n or '獅' in n: return False
        if other(code,n): return True
        if code=='104': return not re.search('题字|藏经阁 [123]F|款印|匾作',n)
        return bool(re.search('旧彩 / .*(格扇门|门钹与衔环|素覆盆|朱柱|直棂槛窗|廊灯灯身|扁铁抱箍|链节|箍下吊环|灯帽提环|槛墙与下槛|台明|平栏|梢窗|四瓣海棠|踏道|压脚石|阶条|前西 · |前东 · |门枕与门槛|额枋|角柱|束腰砌体|石雕|瓣础|门心|砖墙)',n))
    if bpy.context.scene.objects:
        raise RuntimeError('构件提取必须在入口初始化的空场景中执行')
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        names = [n for n in src.objects if wanted(n)]
        dst.objects = names.copy()
    scene=bpy.context.scene
    sample=bpy.data.collections.new('取样')
    for o in dst.objects:
        if o: sample.objects.link(o)
    scene.collection.children.link(sample)
    bpy.context.view_layer.update()
    records = {}
    meshes = set()
    for n,o in zip(names,dst.objects):
        if not o or o.type!='MESH' or not len(o.data.polygons): continue
        me = o.data
        slots = [slot.material for slot in o.material_slots]
        if slots != list(me.materials):
            me=me.copy()
            me.materials.clear()
            for mat in slots: me.materials.append(mat)
        meshes.add(me)
        records[n]=dict(mesh=me.name,mat=[m.name if m else '' for m in slots],
                        box=bbox(o),matrix=[list(row) for row in o.matrix_world])
    assert len(records)>32 and meshes, (code,len(records))
    target=STOCK/(code+'.blend')
    for im in bpy.data.images:
        if im.source=='FILE' and im.filepath and not im.packed_file and im.users:
            im.pack()
    bpy.data.libraries.write(str(target),meshes,compress=True,fake_user=True,path_remap='RELATIVE_ALL')
    target.with_suffix('.json').write_text(json.dumps(records,ensure_ascii=False),encoding='utf-8')
    return dict(code=code,objects=len(records),meshes=len(meshes),bytes=target.stat().st_size)

def library(code,predicate=None):
    """读取按原件物体名索引的坐标、包围盒、材质名及原生链接网格。"""
    code=str(code).zfill(3)
    path=STOCK/(code+'.blend')
    rows=json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
    if predicate is not None: rows={n:d for n,d in rows.items() if predicate(n,d)}
    keys=sorted({d['mesh'] for d in rows.values()})
    with bpy.data.libraries.load(str(path), link=True,relative=True) as (src,dst):
        dst.meshes=keys.copy()
    data=dict(zip(keys,dst.meshes))
    for n,d in rows.items():
        d['data']=data[d['mesh']]
        if d['data'] is None: raise KeyError(n)
    return rows

# 一座楼的外圈柱半距、台明、柱高、退廊、举折、柱径、正阶宽、前台出沿。
# 柱头位置跟斗栱逐件实测对齐。实物柱础、地栿、窗、门按榫面单独下料。
PLAN = {
'002':('文淵齋',    8.00,4.30,1.05,3.83,1.48, .94,.46,4.60,.90,'明间六扇，两次间藏书，廊下设阅案、横披与通风棂'),
'003':('问道院悬殿',8.45,5.15,1.36,4.05,1.88,1.08,.51,8.90,1.05,'高台重檐，五开间三路登堂，内设两级讲坛'),
'005':('炼丹堂',    6.70,4.78, .73,3.63,1.53, .96,.43,4.80,.81,'五间药作，双药橱、上层排热百叶，重檐通风楼'),
'006':('傳功堂',    7.82,4.36, .83,4.10,1.65, .88,.47,7.30,1.03,'前出三门，通阶，正中演示席与东西观课长凳'),
'009':('朝陽院',    6.45,3.68, .84,3.47,1.44, .80,.40,4.28,.92,'正阶入院，东山开次门作陪阶，西侧槛窗与靠坐'),
'010':('落霞院',    6.49,3.72, .84,3.40,1.68, .91,.40,4.48,1.15,'西偏阶转入观霞廊，两翼设美人靠与挂落'),
'013':('百兵閣',    4.38,4.38, .81,3.32, .87, .92,.36,3.46,.80,'逐层收分，三层三檐，双排兵架与临外巡廊'),
'014':('东崖栖霞阁',7.20,4.22,1.42,3.94,1.65,1.04,.46,5.62,1.24,'两层复檐，下层五间，上层退进眺廊，前沿通栏'),
}
SEAT = {1:4.557,3:10.503,4:13.283}
TU = M.Translation
def scale(a,b,c):
    return M.Diagonal((a,b,c,1))
def rot(t):
    return M.Rotation(t,4,'Z')
def mid(bb):
    return (V(bb[:3])+V(bb[3:]))*.5
def size(bb):
    return V(bb[3:])-V(bb[:3])
def suffix(i):
    return '' if i==0 else f'.{i:03d}'

def roof_id(n,b):
    if not n.startswith('104 '): return 0
    k=n[4:]
    if k.startswith(('第四檐歇山','山面·','东山·直立山花','西山·直立山花','博风·脊下','顶层·','上架·脊槫')): return 4
    m=re.match(r'(?:第)?([134])檐',k)
    if m: return int(m[1])
    if re.search(r'顶嵌蝴蝶楔|里檩·斜承梁|额枋·|间大额枋|枋下云头|面·退晕边心|雀替·卷草',k):
        for i,z in SEAT.items():
            if z-.59 < b[2] < z+1.50: return i
    return 0

def source_key(n):
    if n.startswith('@'): return '001 旧彩 / '+n[1:]
    if n.startswith(('104 ','001 ')): return n
    return '104 '+n

def collect(rows, code):
    include = {4}
    if code in ('003','005','014'): include.add(1)
    if code=='013': include.add(3)
    p = re.compile('层[12]面·柱|1层[34]面·柱|1面·台明|阶面·石板|正阶第|夯筑台芯|南·|平座·|槛窗·|横披·|书院·双间经架|下南扇|第1间大额枋|额枋·|上层收壁顶|固定梯|梯段·|围脊·|1面·枋下云头|1面·退晕边心|里一枋1$')
    rows.update(library('104',lambda n,d: bool(p.search(n)) or roof_id(n,d['box']) in include))
    p = re.compile('格扇门|门钹与衔环|素覆盆|直棂槛窗|廊灯灯身|扁铁抱箍|链节|箍下吊环|灯帽提环|槛墙与下槛|台明 · 望柱|平栏 · |门枕与门槛')
    rows.update(library('001',lambda n,d: bool(p.search(n))))

class House:
    def __init__(self,code):
        self.code=code
        self.title,self.hx,self.hy,self.f,self.h,self.recess,self.rise,self.d,self.width,self.apron,self.design=PLAN[code]
        self.data={}
        collect(self.data,code)
        self.root=bpy.data.collections.new(code+' '+self.title+' · R01')
        self.root['放样']=self.design
        self.root['实物构件']='V14 天剑殿双匾、藏经阁；匾心取自宗门题匾'
        self.parts={}
        self.serial=0
        self.post_no=0
        self.pair_no=0
        self.section('00 基准')
        self.pivot=bpy.data.objects.new(code+' · 台明投影中心',None)
        self.pivot.empty_display_size=.22
        self.col.objects.link(self.pivot)
        self.pivot['R01']=code
        self.pivot['设计']=self.design
    def section(self,name):
        if name not in self.parts:
            c=bpy.data.collections.new(self.code+' · '+name)
            self.root.children.link(c)
            self.parts[name]=c
        self.col=self.parts[name]
    def make(self,name,mesh,mat,role=None):
        self.serial+=1
        o=bpy.data.objects.new(f'{self.serial:05d} {name}',mesh)
        self.col.objects.link(o)
        o.parent=self.pivot
        # 用矩阵保存倾斜构件在非等比柱距下的剪切余量，避免分解变换拉开坡缝。
        o.matrix_basis=mat
        basis=o.matrix_basis
        if any(abs(a-b)>2e-6 for row,col in zip(mat,basis) for a,b in zip(row,col)):
            o.matrix_parent_inverse=mat @ basis.inverted_safe()
        if role: o['构造']=role
        return o
    def put(self,n,transform,title='',role=None):
        n=source_key(n)
        d=self.data[n]
        o=self.make(title or n[4:],d['data'],transform@M(d['matrix']),role)
        o['母件']=n
        return o
    def fit(self,n,loc,dims,yaw=0,title='',role=None):
        n=source_key(n)
        b=self.data[n]['box']
        e=size(b)
        if min(e)<=0 or min(dims)<=0: raise ValueError((n,tuple(e),dims))
        return self.put(n,TU(loc)@rot(yaw)@scale(*(x/y for x,y in zip(dims,e)))@TU(-mid(b)),title,role)
    def group(self,ns,loc,dims,yaw=0,title='',role=None):
        names=[source_key(n) for n in ns]
        b=bounds(pt for n in names for pt in (self.data[n]['box'][:3],self.data[n]['box'][3:]))
        T=TU(loc)@rot(yaw)@scale(*(x/y for x,y in zip(dims,size(b))))@TU(-mid(b))
        return [self.put(n,T,title+' · '+n.split(' / ')[-1].removeprefix('104 '),role) for n in names]
    def beam(self,loc,dims,yaw=0,title='素枋',role=None):
        return self.fit('南·门楣通枋',loc,dims,yaw,title,role)
    def red(self,loc,dims,yaw=0,title='朱阑',role=None):
        return self.fit('平座·朱阑横木',loc,dims,yaw,title,role)
    def plank(self,loc,dims,yaw=0,title='板壁',role=None):
        return self.fit('南·额内板壁',loc,dims,yaw,title,role)
    def roof(self,i,hx,hy,seat,rise,ordinal):
        self.section(f'{ordinal}0 {("下檐" if i!=4 else "歇山")} · 望板筒板瓦与脊兽')
        ref={1:'1层1面·柱-8.66·微卷杀柱身',3:'3层1面·柱-7.30',4:'4层1面·柱-6.32'}[i]
        pb=self.data['104 '+ref]['box']
        c=mid(pb)
        axis=mid(self.data['104 夯筑台芯']['box'])
        ax,ay=axis.x-c.x,axis.y-c.y
        coltop=pb[5]
        pos=axis.copy()
        pos.z=coltop
        t=TU((0,0,seat))@scale(hx/ax,hy/ay,rise)@TU(-pos)
        groups=[(n,d) for n,d in self.data.items() if roof_id(n,d['box'])==i]
        for n,d in groups:
            if re.search('板瓦|筒瓦|望板|滴水|瓦当|歇山|山面·|博风|第[13]檐',n):
                self.put(n,t,role='瓦作' if '板瓦' in n else '屋盖')
        self.section(f'{ordinal}1 斗栱 · 蝴蝶楔、彩额、雀替与补间')
        for n,d in groups:
            if not re.search('板瓦|筒瓦|望板|滴水|瓦当|歇山|山面·|博风|第[13]檐',n):
                tx=t
                # 调整角科出跳。固定内榫，把最外两道尖头收回外枋的遮挡线以内。
                if re.search(r'檐\d面\d+·(?:ang|head[XY])$',n):
                    box=d['box']
                    reach=size(box)
                    center=mid(box)
                    anchor=V((box[3] if center.x<axis.x else box[0],
                              box[4] if center.y<axis.y else box[1],0))
                    limit=.808 if n.endswith('·ang') else .548
                    tx=t@TU(anchor)@scale(limit if reach.x>.48 else 1,limit if reach.y>.48 else 1,1)@TU(-anchor)
                o=self.put(n,tx,role='柱头枋' if '柱头枋' in n and '顶嵌' not in n else '铺作')
                if o.get('构造')=='柱头枋': o['檐序']=ordinal
        # 原件的柱网不是均分，分别以柱脚中心投影计算，不把单间机械复制。
        xs,ys=[],[]
        for n,d in self.data.items():
            if re.fullmatch(fr'104 {i}层[12]面·柱-?[0-9.]+'+('·微卷杀柱身' if i==1 else ''),n):
                p=t@mid(d['box'])
                (xs if '层1面' in n else ys).append(p.x if '层1面' in n else p.y)
        xs=sorted(xs+[hx]);ys=sorted(ys+[hy])
        assert (len(xs),len(ys))==((6,5) if i==1 else (4,3)),(i,xs,ys)
        # 斗栱背后的拱眼壁沿四面逐间收口，原楼阁的通天缝不能带入殿堂。
        height={1:1.336,3:1.338,4:1.235}[i]*rise
        xw,yw=hx-.348,hy-.348
        for side in range(4):
            yaw=side*math.pi/2
            width,depth,grid=(xw,yw,xs) if side%2==0 else (yw,xw,ys)
            gaps=[-width]+grid[1:-1]+[width]
            for a,b in zip(gaps,gaps[1:]):
                point=rot(yaw)@V(((a+b)/2,-depth,seat+height*.5))
                self.plank(point,(b-a,.102,height+.036),yaw,'斗后 · 拱眼壁','拱眼壁')
                self.fit('1面·退晕边心',point+rot(yaw)@V((0,-.061,-height*.20)),
                         (b-a-.006,.029,height*.414),yaw,'拱眼壁 · 青绿退晕')
            self.red(rot(yaw)@V((0,-depth-.067,seat+height*.08)),(2*width,.083,.086),yaw,'拱眼壁 · 压脚枋')
        self.plank((0,0,seat+height-.052),(xw*2,yw*2,.082),title='檐下 · 井口回板')
        return xs,ys
    def post(self,x,y,z,top,d,ordinal=0):
        self.post_no+=1
        p=self.post_no
        ref=['-8.66','-5.67','-2.08','2.08','5.67'][p%5]
        name='1层1面·柱'+ref+'·'
        fh=d*.22;sh=d*.36
        for key,z0,z1,w,role in [('方础',z,z+fh,d*1.72,'方础'),('鼓镜覆盆',z+fh,z+fh+sh,d*1.64,'覆盆'),('微卷杀柱身',z+fh+sh,top,d,'柱身')]:
            o=self.fit(name+key,(x,y,(z0+z1)/2),(w,w,z1-z0),0,f'第{p:02d}柱 · {key}',role)
            o['柱号']=p
            o['檐序']=ordinal
    def frame(self,xs,ys,z,seat,d,ordinal):
        self.section(f'{ordinal}2 柱网 · 柱础、鼓镜与微卷杀')
        for x in xs:
            for y in (ys[0],ys[-1]): self.post(x,y,z,seat,d,ordinal)
        for y in ys[1:-1]:
            for x in (xs[0],xs[-1]): self.post(x,y,z,seat,d,ordinal)
        for x in xs[1:-1]:
            self.beam((x,0,seat-.165),(ys[-1]-ys[0],d*.61,.27),math.pi/2,'横向穿枋')
        if self.hatch(ordinal):
            for s in (-1,1):
                self.beam((s*(xs[-1]+1.11)/2,0,seat-.115),(xs[-1]-1.11,d*.55,.21),0,'井侧承梁')
                self.beam((s*1.173,.46,seat-.119),(4.237,.133,.224),math.pi/2,'梯井封头')
        else:
            self.beam((0,0,seat-.115),(xs[-1]-xs[0],d*.55,.21),0,'贯中承梁')
    def hatch(self,ordinal):
        return (self.code=='013' and ordinal<3) or (self.code=='014' and ordinal==1)

    def platform(self):
        self.section('01 夯芯、错缝条石、铺地与踏道')
        f=self.f
        ax=self.hx+self.apron
        ay=self.hy+self.apron
        self.fit('夯筑台芯',(0,0,(f-.08)/2),(2*ax-.24,2*ay-.24,f-.08),title='台明 · 夯芯')
        for side in range(4):
            yaw=math.pi*side/2
            q,r=(ax,ay) if side%2==0 else (ay-.18,ax)
            def xy(x,y,z): return rot(yaw)@V((x,y,z))
            courses=max(3,round((f-.08)/.235))
            dz=(f-.08)/courses
            for j in range(courses):
                count=math.ceil(2*q/1.82)
                step=2*q/count
                edges=[-q]+[-q+step*(l+(.5 if j%2 else 1)) for l in range(count) if j%2 or l<count-1]+[q]
                for k,(a,b) in enumerate(zip(edges,edges[1:])):
                    self.fit('1面·台明1皮'+str(1+k%6),xy((a+b)/2,-r+.09,(j+.5)*dz),(b-a-.003,.18,dz-.002),yaw,'台明 · 错缝条石')
        nx,ny=math.ceil(ax*2/1.82),math.ceil(ay*2/1.12)
        w,h=(ax+.065)*2/nx,(ay+.065)*2/ny
        for i in range(nx):
            for j in range(ny):
                self.fit(f'阶面·石板{1+j%4}.{1+i%9}',((i-(nx-1)/2)*w,(j-(ny-1)/2)*h,f-.04),(w-.003,h-.003,.08),title='阶面 · 青石铺地',role='铺地')
        def stair(x,yaw,width,edge):
            steps=round(f/.153)
            run=.327
            self.pair_no+=1
            for j in range(1,steps):
                depth=edge+(steps-j-.5)*run+.045
                h=f*j/steps
                count=math.ceil(width/1.56)
                step=width/count
                edges=[-width/2]+[-width/2+step*(l+(.5 if j%2 else 1)) for l in range(count) if j%2 or l<count-1]+[width/2]
                for k,(a,b) in enumerate(zip(edges,edges[1:])):
                    o=self.fit('正阶第1踏·条石'+suffix(1+(j+k)%7),rot(yaw)@V((x+(a+b)/2,-depth,h/2)),(b-a-.003,run-.002,h),yaw,'踏道 · 第%d踏'%j,'踏步')
                    o['级']=j;o['梯']=self.pair_no
                for sign in (-1,1):
                    self.fit('1面·台明1皮1',rot(yaw)@V((x+sign*(width/2+.116),-depth,(h+.10)/2)),(.225,run-.002,h+.1),yaw,'垂带 · 收口石')
        stair(0,0,self.width,ay)
        if self.code in ('009','010','005'):
            sign=1 if self.code!='010' else -1
            stair(sign*.15,sign*math.pi/2,2.14,ax)
        if self.code=='003':
            for sign in [-1,1]: stair(sign*6.86,0,2.18,ay)
        if self.code in ('002','013','014','003','006'):
            for sign in (-1,1):
                a=self.width/2+.36
                b=(5.38 if self.code=='003' else ax-.28)
                if b-a>.72:
                    self.rail((sign*(a+b)/2,-ay+.25,f),b-a,0,True)
            if self.code in ('014','003','013'):
                for sign in (-1,1):
                    self.rail((sign*(ax-.25),0,f),2*ay-.58,math.pi/2,True,True)
                self.rail((0,ay-.25,f),2*ax-.58,math.pi,True)
    def rail(self,p,width,yaw,stone=False,skipends=False):
        count=math.ceil(width/(2.29 if stone else 1.65))
        step=width/count
        def at(x,z): return V(p)+rot(yaw)@V((x,0,z))
        for j in range(count+1):
            x=-width/2+step*j
            if (j==0 or j==count) and skipends: continue
            if stone:
                self.fit('@台明 · 望柱',at(x,.455),(.27,.27,.91),yaw,'台明 · 望柱')
            else:
                self.fit('平座·朱漆望柱',at(x,.422),(.135,.135,.844),yaw,'巡廊 · 朱漆望柱')
                self.fit('平座·卷瓣柱头',at(x,.893),(.171,.171,.098),yaw,'巡廊 · 卷瓣柱头')
        for j in range(count):
            x=-width/2+step*(j+.5)
            if stone:
                self.group(['@平栏 · '+k for k in ('透雕栏板','地栿','寻杖','排水墩脚')],at(x,.408),(step-.196,.18,.816),yaw,'透雕石栏')
            else:
                for z in (.18,.77): self.red(at(x,z),(step-.088,.094,.084),yaw,'巡廊 · 寻杖')
                n=math.ceil((step-.1)/.157)
                for k in range(n):
                    self.fit('平座·攒栏直档',at(x+(k-(n-1)/2)*(step-.16)/n,.48),(.043,.052,.548),yaw,'巡廊 · 攒栏直档')
    def bay(self,loc,w,h,yaw,style):
        origin=V(loc)
        def pt(x,y,z): return origin+rot(yaw)@V((x,y,z))
        for sign in (-1,1):
            self.fit('下南扇1·大边',pt(sign*(w/2-.06),0,h/2),(.12,.19,h),yaw,'槛框 · 抱框')
        self.beam(pt(0,0,h-.10),(w,.215,.20),yaw,'楣枋')
        if style=='实壁':
            self.plank(pt(0,.01,h/2),(w-.23,.139,h-.02),yaw,'背壁 · 企口板')
            n=max(1,round(w/.54))
            for j in range(n-1):
                self.fit('南·板壁压缝',pt((-0.5+(j+1)/n)*w,-.075,h/2),(.046,.039,h-.035),yaw,'板壁 · 压缝')
            return
        if style=='讲堂明披':
            self.red(pt(0,0,.098),(w,.18,.196),yaw,'讲堂明披 · 下槛')
            count=max(3,round((w-.24)/.78))
            line=(w-.24)/count
            for k in range(count):
                x=(k-(count-1)/2)*line
                self.group(['横披·褐绢'+suffix(k%3),'横披·棂花'+suffix(k%3)],pt(x,0,h*.5),(line,.097,h-.394),yaw,'讲堂 · 采光明披','明披')
                if k: self.fit('下南扇1·大边',pt(x-line*.5,-.043,h*.5),(.055,.105,h-.36),yaw,'明披 · 短立梃')
            return
        if style=='通风':
            self.red(pt(0,0,.097),(w,.16,.194),yaw,'百叶下槛')
            count=max(3,round((h-.38)/.132))
            for k in range(count):
                c=pt(0,0,.194+(k+.5)*(h-.39)/count)
                o=self.beam(c,(w-.208,.16,.044),yaw,'排热楼 · 透风板','百叶')
                o.matrix_parent_inverse=TU(c)@rot(yaw)@M.Rotation(.392,4,'X')@rot(-yaw)@TU(-c)@o.matrix_parent_inverse
            for sign in (-1,1):
                self.fit('下南扇1·大边',pt(sign*w/6,-.083,h/2),(.075,.085,h-.38),yaw,'排热楼 · 立框')
            return
        head=min(.55,max(.27,(h-2.60)*.59))
        zhead=h-.20-head
        self.red(pt(0,0,zhead-.055),(w,.185,.11),yaw,'横披下枋')
        n=max(2,round((w-.24)/1.01))
        span=(w-.24)/n
        for j in range(n):
            x=(j-(n-1)/2)*span
            self.group(['横披·褐绢'+suffix(j%3),'横披·棂花'+suffix(j%3)],pt(x,0,zhead+head/2),(span,.084,head),yaw,'横披')
        top=zhead-.11
        if style=='门':
            self.fit('@门枕与门槛',pt(0,0,.083),(w-.22,.257,.166),yaw,'通长门槛','门槛')
            # V14 的衔环在扇轴下用局部坐标存储。格扇和衔环分别下料，按门边梃对位。
            leaves=[]
            pitch=(w-.245)/6
            for j in range(6):
                q=self.fit('@格扇门'+suffix(j+6),pt((j-2.5)*pitch,.002,(top+.168)/2),
                           (pitch-.008,.087,top-.168),yaw,'格扇门 · 第%d扇'%(j+1),'格扇')
                q['门净格']=pitch-.008
                q['门向']=yaw
                leaves.append(q)
            for s in (-1,1):
                ring=self.fit('@门钹与衔环'+suffix(2 if s<0 else 3),pt(s*.103,-.063,.168+(top-.168)*.309),
                              (.113,.052,.131),yaw,'门钹与衔环','门环')
                leaves.append(ring)
            # 以实物门梃为轴启扇，连同衔环转入室内。两侧固定扇与门槛保持原位。
            if yaw==0 and abs(loc[0])<.08 and (self.code in ('006','009') or (self.code=='014' and loc[2]>self.f+.25)):
                angle=math.radians({'006':82,'009':42,'014':68}[self.code])
                for s in (-1,1):
                    hinge=pt(s*(pitch-.004),.002,0)
                    transform=TU(hinge)@rot(-s*angle)@TU(-hinge)
                    for o in (leaves[2 if s<0 else 3],leaves[6 if s<0 else 7]):
                        o.matrix_parent_inverse=transform@o.matrix_parent_inverse
                        o['现状开启角']=round(-s*math.degrees(angle))
            return
        sill=max(.68,min(.98,h*.252))
        self.fit('南·槛下壁',pt(0,0,sill/2),(w-.224,.154,sill),yaw,'槛下壁')
        self.red(pt(0,0,sill+.062),(w,.202,.124),yaw,'风窗 · 榻板')
        self.beam(pt(0,0,.074),(w,.186,.148),yaw,'槛下地栿')
        low=sill+.124
        n=max(2,round((w-.24)/(.76 if style=='直棂' else 1.03)))
        span=(w-.24)/n
        for j in range(n):
            x=(j-(n-1)/2)*span
            if style=='直棂':
                self.fit('@直棂槛窗'+suffix(j%4),pt(x,0,(top+low)/2),(span-.004,.12,top-low),yaw,'透光直棂')
            else:
                self.group(['槛窗·褐绢'+suffix(j%4),'槛窗·棂花'+suffix(j%4)],pt(x,0,(top+low)/2),(span-.002,.082,top-low),yaw,'锦格槛窗')
                if j: self.fit('下南扇1·大边',pt(x-span/2,-.015,(top+low)/2),(.056,.123,top-low),yaw,'槛窗 · 边梃')
    def enclose(self,xs,ys,z,seat,depth,ordinal,vent=False,belt=False):
        self.section(f'{ordinal}3 槛窗、格扇、横披与板壁')
        code=self.code
        half=xs[-1]
        y0,y1=ys[0]+depth,ys[-1]
        if belt:
            half-=.23
            y1-=.23
            xs=[half/xs[-1]*x for x in xs]
        centre=(len(xs)-2)//2
        for j,(a,b) in enumerate(zip(xs,xs[1:])):
            front='门' if (j==centre or code in ('003','006') and abs(j-centre)==1 and ordinal==1) else '锦格'
            if front!='门' and code in ('009','005','003'): front='直棂'
            if depth==0: front='锦格'
            back='实壁' if j==centre or code in ('013','005') else '直棂'
            if vent: front=back='讲堂明披' if code=='003' else '通风'
            for y,angle,style in [(y0,0,front),(y1,math.pi,back)]:
                self.bay(((a+b)/2,y,z),b-a,seat-z-.068,angle,style)
        # 侧面槛窗按山面实际进深分档。偏门与山阶同侧。
        for s in (-1,1):
            n=3 if (code in ('009','010','005') and not vent) or y1-y0>6.70 else 2
            yn=[y0+j*(y1-y0)/n for j in range(n+1)]
            for j,(a,b) in enumerate(zip(yn,yn[1:])):
                style='锦格' if j==0 else '实壁'
                if (code in ('009','005') and s==1 or code=='010' and s==-1) and j==1: style='门'
                if vent: style='讲堂明披' if code=='003' else '通风'
                self.bay((s*half,(a+b)/2,z),b-a,seat-z-.068,s*math.pi/2,style)
        if depth>.3:
            for x in xs:
                self.beam((x,ys[0]+depth/2,seat-.19),(depth+.18,.176,.197),math.pi/2,'廊内牵头')
            for x in xs[1:-1]:
                self.post(x,y0,z,seat,.74*self.d)
        ax=xs[-1]-.04;ay=ys[-1]-.04
        if self.hatch(ordinal):
            for s in (-1,1):
                self.plank((s*(ax+1.11)*.5,0,seat-.031),(ax-1.11,2*ay,.074),0,'井侧顶棚')
            for a,b in [(-ay,-1.56),(2.50,ay)]:
                self.plank((0,(a+b)*.5,seat-.031),(2.22,b-a,.074),0,'梯井顶棚')
        else:
            self.plank((0,0,seat-.031),(2*ax,2*ay,.074),0,'檐下顶棚')

    def facade(self,span):
        self.section('04 题匾、抱木与廊灯')
        code=self.code
        title=ROOT.parents[1]/'TianJianZong_AAA'/'建筑模板库'/'宗门题匾'/(code+'.blend')
        with bpy.data.libraries.load(str(title),link=False) as (src,dst):
            dst.collections=[n for n in src.collections if '现装题匾' in n]
        assert dst.collections, (code,'未找到题匾')
        for c in dst.collections: bpy.context.scene.collection.children.link(c)
        bpy.context.view_layer.update()
        parts=[o for c in dst.collections for o in c.all_objects if o.type=='MESH' and '匾后承木' not in o.name]
        glyphs=sorted([o for o in parts if o.get('题字')],key=lambda o:max(o.dimensions),reverse=True)[:len(TITLES[code])]
        # 只取原题匾的书法与实物框，按题字平面转为本栋正立面。后挂件按新进深重装。
        assert glyphs,(title,'题字缺失')
        basis=M.Rotation(math.pi/2,4,'X') @ glyphs[0].matrix_world.to_3x3().normalized().transposed().to_4x4()
        ref=glyphs[0].matrix_world.translation
        basis=basis@TU(-ref)
        b=bounds(basis@o.matrix_world@V(v) for o in parts for v in o.bound_box)
        w=min(3.76,span*.812)
        factor=min(w/size(b).x,.91/size(b).z)
        w=size(b).x*factor
        h=size(b).z*factor
        seat=self.f+self.h
        target=-self.hy-.224
        z=seat-.165-.5*h
        shift=TU((0,target,z))@scale(factor,factor,factor)@TU((-mid(b).x,-b[4],-mid(b).z))@basis
        for o in parts:
            new=self.make(o.name,o.data,shift@o.matrix_world,'题字' if o in glyphs else '匾作')
            for k in ('题字','题款','原文','书体','字序','阅读位次','构造分工'):
                if k in o: new[k]=o[k]
        for c in dst.collections: bpy.context.scene.collection.children.unlink(c)
        if code=='002':
            # 原纸本题字和边款整体入木槽，再加周框与内唇，纸色、章印和原笔画不改。
            front=target-size(b).y*factor
            edge=.087
            for s in (-1,1):
                self.red((0,front+.029,z+s*(h/2+.033)),(w+.152,.164,edge),title='文淵齋 · 朱漆大边')
                self.fit('下南扇1·大边',(s*(w/2+.033),front+.029,z),(.086,.163,h-.018),title='文淵齋 · 抹头')
                self.fit('额枋·沥粉金线',(0,front-.054,z+s*(h/2+.002)),(w+.024,.017,.013),title='匾框 · 沥粉金线')
                self.fit('下南扇1·大边',(s*(w/2+.057),front-.052,z),(.031,.029,h+.116),title='匾框 · 立梃压边')
            self.plank((0,target+.026,z),(w+.11,.062,h+.068),title='题额 · 背衬')
        for side in (-1,1):
            self.red((side*w*.34,target+.105,seat-.111-h*.42),(.101,.221,h*.86+.145),title='匾后直托')
            self.beam((side*w*.34,target+.103,z-h*.41),(.161,.237,.071),title='匾后短挑')
            lantern=['@西 · '+v+'.001' for v in ('廊灯灯身','扁铁抱箍','灯帽提环','箍下吊环','链节01','链节02','链节03','链节04','链节05')]
            x=side*(span*.5+min(.76,span*.176))
            l=min(1.37,self.h*.335)
            self.group(lantern,(x,-self.hy,seat-l/2),(.384,.378,l),0,'檐下廊灯 · 无光源','廊灯')
        for im in bpy.data.images:
            if not im.library and im.source=='FILE' and im.filepath and im.users and not im.packed_file:
                im.pack()
    def upper(self,hx,hy,level,base,seat,opening):
        self.section(f'{level}4 承楼枋、楼楞与廊板')
        ax=hx+.15
        ay=hy+.15
        for sign in (-1,1):
            self.beam((0,sign*hy,base-.228),(ax*2,.232,.267),title='承楼沿面枋')
            self.beam((sign*hx,0,base-.228),(ay*2,.232,.267),math.pi/2,'承楼进深枋')
        nx=max(5,math.ceil(ax*2/.69))
        for i in range(nx):
            x=-ax+(i+.5)*(2*ax/nx)
            ys=[(-ay,-1.56),(2.5,ay)] if opening and abs(x)<1.186 else [(-ay,ay)]
            for a,b in ys: self.beam((x,(a+b)/2,base-.190),(b-a,.135,.205),math.pi/2,'楼楞')
        regions=[(-ay,ay,False)] if not opening else [(-ay,-1.56,False),(-1.56,2.50,True),(2.50,ay,False)]
        for a,b,hole in regions:
            ny=math.ceil((b-a)/.376)
            for j in range(ny):
                y=a+(j+.5)*(b-a)/ny
                ranges=[(-ax,-1.11),(1.11,ax)] if hole else [(-ax,ax)]
                for x0,x1 in ranges:
                    self.fit('平座·1区1板',((x0+x1)/2,y,base-.043),(x1-x0,(b-a)/ny-.002,.086),0,'楼板')
        if opening:
            for y in (-1.63,2.573):
                self.beam((0,y,base-.190),(2.35,.142,.206),title='梯井扶枋')
        # 下檐最内圈与楼板之间封以木裙，转角另加通长束枋。
        dz=base-seat
        if dz>.24:
            for s in (-1,1):
                self.plank((0,s*hy,seat+dz*.5),(2*hx,.146,dz),title='檐间腰壁')
                self.plank((s*hx,0,seat+dz*.5),(2*hy,.146,dz),math.pi/2,'山面腰壁')
                self.red((0,s*hy,base-.36),(2*hx+.18,.211,.104),title='平座腰线')
        if opening:
            self.rail((0,-ay+.13,base),2*hx-.18,0)
    def table(self,x,y,z,w,depth,h,yaw=0,title='坐凳'):
        def at(u,v,d): return V((x,y,z))+rot(yaw)@V((u,v,d))
        self.beam(at(0,0,h-.049),(w,depth,.098),yaw,title+' · 独板面')
        for s in (-1,1):
            self.red(at(0,s*depth*.386,h-.151),(w-.12,.056,.113),yaw,title+' · 牙板')
            for t in (-1,1):
                self.fit('下南扇1·大边',at(s*(w/2-.133),t*depth*.334,(h-.09)/2),(.081,.082,h-.09),yaw,title+' · 直足')
            self.red(at(s*(w/2-.133),0,.14),(depth*.78,.054,.072),yaw+math.pi*.5,title+' · 穿档')
    def prop(self,xs,ys):
        code=self.code
        wall=-self.hy+self.recess
        f=self.f
        self.section('05 '+self.title+' · '+self.design[:12])
        if code=='002':
            for s in (-1,1):
                ns=[n for n in self.data if n.startswith('104 书院·双间经架 · ') and not re.search(r'\.\d\d\d$',n)]
                x=s*.703*self.hx
                self.group(ns,(x,wall-.30,f+1.079),(.49,2.50,2.158),-math.pi/2,'廊下双间经架','经架')
                self.table(x,wall-.975,f,2.75,.54,.88,0,'展卷案')
                self.table(x,-self.hy-.36,f,1.77,.36,.45,0,'读书凳')
        elif code in ('003','006'):
            stages=2 if code=='003' else 1
            for i in range(stages):
                self.fit('平座·1区1板',(0,self.hy-1.62,f+.092+i*.184),(self.hx*1.17-.52*i,2.78-.43*i,.184),title='讲坛 · 逐层收分')
            self.table(0,self.hy-1.9,f+stages*.184,3.54,.87,.82,0,'讲席')
            for i in range(3):
                for s in (-1,1):
                    self.table(s*3.06,wall+1.12+i*1.04,f,4.14,.42,.46,0,'弟子席')
            if code=='006':
                for s in (-1,1):
                    self.table(s*5.1,-self.hy+.74,f,3.16,.52,.52,0,'廊下观课长凳')
        elif code=='005':
            for side in (-1,1):
                x=side*(abs(xs[-2])+abs(xs[-1]))/2
                y=wall-.373
                w=(xs[-1]-xs[-2])*.747
                self.plank((x,y,f+1.045),(w,.63,2.09),title='药橱 · 柜身')
                for i in range(4):
                    for j in range(8):
                        xx=x+(i-1.5)*(w-.078)/4
                        z=f+.18+j*.246
                        self.fit('下南扇1·裙板',(xx,y-.337,z),((w-.078)/4-.012,.066,.234),title='药橱 · 抽屉',role='药屉')
                        self.fit('@门钹与衔环.002',(xx,y-.385,z),(.054,.034,.063),title='药橱 · 铜衔环')
                self.beam((x,y,f+2.142),(w+.11,.747,.106),title='药橱 · 出边盖板')
                self.table(side*3.01,-self.hy+.63,f,1.96,.68,.81,0,'拣药案')
        elif code in ('009','010'):
            sign=1 if code=='009' else -1
            x=-sign*self.hx*2/3
            self.table(x,-self.hy+.49,f,3.34,.5,.5,0,'廊下坐槛')
            self.rail((x,-self.hy+.22,f),3.37,0)
            for s in (-1,1):
                self.table(2.84*s,1.03,f,2.15,.84,.83,math.pi/2,'院内长案')
            if code=='010':
                for s in (-1,1):
                    xc=s*2*self.hx/3
                    for i in range(11):
                        self.fit('平座·攒栏直档',(xc+(i-5)*.291,-self.hy,f+self.h-.545),(.053,.081,.65),title='坐廊 · 挂落直档')
                    self.red((xc,-self.hy,f+self.h-.878),(3.36,.096,.082),title='坐廊 · 挂落横枋')
                self.table(-x,-self.hy+.49,f,3.34,.5,.5,0,'西偏廊坐槛')
                self.rail((-x,-self.hy+.22,f),3.37,0)
            else:
                self.table(-x,-self.hy+.65,f,2.48,.61,.855,0,'临院书案')
        elif code=='013':
            for side in (-1,1):
                x=side*2*self.hx/3
                y=-self.hy+.424
                for s in (-1,1):
                    self.red((x+s*.928,y,f+.83),(.113,.25,1.66),title='兵架 · 立柱')
                    self.beam((x+s*.928,y,f+.093),(.628,.204,.186),math.pi/2,'兵架 · 足')
                for zz in (.237,1.43):
                    self.beam((x,y,f+zz),(2.14,.167,.112),title='兵架 · 擎杆横木')
                for i in range(7):
                    xx=x+(i-3)*.255
                    self.fit('下南扇1·大边',(xx,y-.09,f+1.14),(.049,.05,1.93),title='兵架 · 长兵木柄',role='兵架')
                    self.fit('@门钹与衔环.002',(xx,y-.125,f+1.45),(.094,.068,.114),title='兵架 · 衔环')
                    self.blade(xx,y-.09,f+2.10,.31+(i%2)*.12)
        elif code=='014':
            for side in (-1,1):
                self.table(side*self.hx*.688,-self.hy+.611,f,3.1,.51,.51,0,'望崖廊坐槛')
                self.rail((side*self.hx*.688,-self.hy+.294,f),3.16,0)
    def blade(self,x,y,z,h):
        pts=[(0,0,0),(.059,0,.113), (0,0,h),(-.059,0,.113),(0,-.015,.120),(0,.015,.120)]
        polys=[(i,(i+1)%4,4) for i in range(4)]+[((i+1)%4,i,5) for i in range(4)]
        me=bpy.data.meshes.new('菱脊铜矛头')
        me.from_pydata(pts,[],polys);me.update()
        me.materials.append(self.data[source_key('@门钹与衔环.002')]['data'].materials[0])
        layer=me.uv_layers.new(name='刃面')
        for l in me.loops:
            a,b,c=pts[l.vertex_index]
            layer.data[l.index].uv=(a+.5,c+.3)
        self.make('兵架 · 菱脊铜矛头',me,TU((x,y,z)),'兵架')

    def flights(self,from_z,to_z,level):
        """楼层之间的折返双跑，转台与最后一级相接。净空洞口从顶棚、楼板扣除。"""
        self.section(f'{level}5 双跑木梯、转台与梯井')
        half=(to_z-from_z)/2
        n=math.ceil(half/.189)
        dy=3.12/(n-1)
        dz=half/n
        for sign in (-1,1):
            for i in range(n-1):
                y=sign*(1.56-(i+.5)*dy)
                z=from_z+(0 if sign<0 else half)+(i+1)*dz
                self.fit('梯段·踏板',(sign*.554,y,z-.033),(dy+.017,1.037,.066),math.pi/2,'梯段 · 踏板','木梯')
                self.beam((sign*.554,y+sign*dy*.446,z-dz*.5),(1.003,.048,dz),title='梯段 · 踢板')
                if i%2==0:
                    self.fit('平座·朱漆望柱',(sign*.078,y,z+.382),(.065,.065,.768),title='梯侧 · 望柱')
            angle=math.atan2(-sign*half,3.12)
            for x in (sign*.12,sign*.984):
                for lift,w,h in [(-.152,.107,.194),(.736,.074,.068)]:
                    init=self.beam((0,0,0),(math.hypot(half,3.12)+.15,w,h),title='梯侧 · 斜梁' if lift<0 else '随坡扶手')
                    init.matrix_parent_inverse=TU((x,0,from_z+(1+sign*.5)*half+lift))@rot(math.pi/2)@M.Rotation(-angle,4,'Y')@init.matrix_parent_inverse
                    if lift>0 and abs(x)>.5:
                        for k in range(5):
                            self.fit('平座·朱漆望柱',(x,-1.56+(k+.5)*.624,from_z+(1+sign*.5)*half-sign*((k+.5)/5-.5)*half+.31),(.064,.064,.856),title='边梯望柱')
        self.fit('平座·1区1板',(0,2.025,from_z+half-.082),(2.18,.93,.164),title='木梯 · 折返平台')
        for s in (-1,1):
            self.red((s*1.043,2.404,from_z+half/2),(.119,.116,half),title='转台脚柱')
            self.rail((s*1.153,.45,to_z),4.13,math.pi/2)
        self.rail((0,2.567,to_z),2.29,0)
        self.rail((-.577,-1.593,to_z),1.145,0)
    def assemble(self):
        self.platform()
        code=self.code
        multi=code in ('003','005','013','014')
        first=1 if code in ('003','005','014') else 3 if code=='013' else 4
        seat=self.f+self.h
        slope=self.rise if first==4 else {'013':.695,'003':.906,'005':.791,'014':.853}[code]
        hx,hy=self.hx,self.hy
        xs,ys=self.roof(first,hx,hy,seat,slope,1)
        self.frame(xs,ys,self.f,seat,self.d,1)
        self.enclose(xs,ys,self.f,seat,self.recess,1)
        self.facade(xs[len(xs)//2]-xs[len(xs)//2-1])
        self.prop(xs,ys)
        if multi:
            upx,upy=(.866,.874) if first==1 else (.898,.855)
            hx*=upx
            hy*=upy
            base=seat+({1:2.294,3:2.797}[first])*slope+.048
            if code in ('003','005'):
                self.upper(hx,hy,2,base,seat,False)
                top=base+(.99 if code=='005' else 1.50)
                xs,ys=self.roof(4,hx,hy,top,self.rise,2)
                self.frame(xs,ys,base,top,self.d*.78,2)
                self.enclose(xs,ys,base,top,0,2,True,False)
            elif code=='014':
                self.upper(hx,hy,2,base,seat,True)
                self.flights(self.f,base,2)
                top=base+3.46
                xs,ys=self.roof(4,hx,hy,top,self.rise,2)
                self.frame(xs,ys,base,top,self.d*.82,2)
                self.enclose(xs,ys,base,top,1.38,2,False,True)
                for s in (-1,1): self.table(s*3.90,-hy+.636,base,2.8,.47,.461,0,'观霞长凳')
            else:
                self.upper(hx,hy,2,base,seat,True)
                self.flights(self.f,base,2)
                top=base+3.11
                xs,ys=self.roof(3,hx,hy,top,.645,2)
                self.frame(xs,ys,base,top,self.d*.916,2)
                self.enclose(xs,ys,base,top,1.08,2)
                hx*=.898;hy*=.855
                deck=top+2.797*.645+.048
                self.upper(hx,hy,3,deck,top,True)
                self.flights(base,deck,3)
                peak=deck+3.069
                xs,ys=self.roof(4,hx,hy,peak,.807,3)
                self.frame(xs,ys,deck,peak,self.d*.883,3)
                self.enclose(xs,ys,deck,peak,.97,3)
        bpy.context.scene.collection.children.link(self.root)
        bpy.context.view_layer.update()
        return audit(code)

def build(code):
    code=str(code).zfill(3)
    if bpy.context.scene.objects:
        raise RuntimeError('独栋建模必须在入口初始化的空场景中执行')
    bpy.context.scene.world=None
    return House(code).assemble()

def audit(code):
    """原生场景回读后重新投影每一处柱脚与柱头，统计缝隙、踏步和题字。"""
    code=str(code).zfill(3)
    bpy.context.view_layer.update()
    pivot,=[o for o in bpy.context.scene.objects if o.get('R01')==code]
    obs=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.parent==pivot]
    boxes={o:bbox(o) for o in obs}
    roles={};posts={};beams={};stairs={};plaque=[];cols=[];upper=[]
    for o,b in boxes.items():
        name=o.get('母件','')
        assert not ('狮' in name or '獅' in name)
        assert all(math.isfinite(v) for v in b),o.name
        role=o.get('构造','其他')
        roles[role]=roles.get(role,0)+1
        if '柱号' in o: posts.setdefault(o['柱号'],{})[role]=(o,b)
        if role=='柱头枋': beams.setdefault(o['檐序'],[]).append(b)
        if role=='题字': plaque.append((o.get('阅读位次',0),o.get('题字',''),mid(b).x))
        if role=='踏步': stairs.setdefault(o['梯'],{})[o['级']]=round(b[5],5)
    assert posts and beams and stairs and plaque,(len(posts),len(beams),len(stairs),plaque)
    plaque.sort()
    inscription=''.join(a[1] for a in plaque)
    assert inscription==TITLES[code] and all(a[2]>b[2] for a,b in zip(plaque,plaque[1:])),(code,plaque)
    gap=[]; offset=[]
    for i,parts in sorted(posts.items()):
        (_,a),(_,b),(o,c)=[parts[k] for k in ('方础','覆盆','柱身')]
        gap.extend([abs(a[5]-b[2]),abs(b[5]-c[2])])
        for k in (0,1):
            offset.extend([abs(mid(a)[k]-mid(b)[k]),abs(mid(b)[k]-mid(c)[k])])
        ordinal=o['檐序']
        if ordinal:
            x,y,_=mid(c)
            scores=[math.sqrt(max(d[0]-x,0,x-d[3])**2+max(d[1]-y,0,y-d[4])**2+(c[5]-d[2])**2) for d in beams[ordinal]]
            gap.append(min(scores));cols.append(o)
            upper.append(round(c[5],4))
    f=PLAN[code][3]
    rises=[]
    for nr,steps in sorted(stairs.items()):
        t=[0]+[z for i,z in sorted(steps.items())]+[f]
        rises.extend(b-a for a,b in zip(t,t[1:]))
    b=bounds(pt for box in boxes.values() for pt in (box[:3],box[3:]))
    dat={o.data for o in obs}
    links=sorted({Path(bpy.path.abspath(me.library.filepath)).name for me in dat if me.library})
    assert max(gap)<.0025 and max(offset)<.0025, (code,max(gap),max(offset))
    assert min(rises)>.10 and max(rises)<.199,(code,rises)
    assert roles.get('瓦作')==4*len(beams),(code,roles.get('瓦作'),len(beams))
    assert links==['001.blend','104.blend'],(code,links)
    assert len(beams)=={'003':2,'005':2,'013':3,'014':2}.get(code,1), (code,len(beams))
    open_angles=sorted(set(o['现状开启角'] for o in obs if '现状开启角' in o))
    if code in ('006','009','014'): assert len(open_angles)==2,code
    door_heights=[v[5]-v[2] for o,v in boxes.items() if o.get('构造')=='格扇' and '格扇门' in o.get('母件','')]
    assert min(door_heights)>1.95,(code,door_heights)
    closed=[]
    for o,leaf_box in boxes.items():
        if o.get('构造')!='格扇' or '现状开启角' in o: continue
        width=max(leaf_box[3]-leaf_box[0],leaf_box[4]-leaf_box[1])
        assert abs(width-o['门净格'])<.002 and width>.211,(code,o.name,width,o['门净格'])
        closed.append(width)
    assert len(door_heights)==6*roles['门槛'] and roles['门环']==2*roles['门槛']
    return dict(code=code,title=PLAN[code][0],design=pivot['设计'],objects=len(obs),meshes=len(dat),
        faces=sum(len(o.data.polygons) for o in obs),bounds=[round(v,4) for v in b],size=[round(v,4) for v in size(b)],
        posts=len(posts),bearing_posts=len(cols),eaves=len(beams),beam_z=sorted(set(upper)),
        max_joint_mm=round(max(gap)*1000,3),max_offset_mm=round(max(offset)*1000,3),
        stairs=[len(s)+1 for i,s in sorted(stairs.items())],rise_mm=[round(q*1000,2) for q in (min(rises),max(rises))],
        plaque=inscription,roles=roles,stock=links,linked_meshes=sum(me.library is not None for me in dat),
        leaf_height_m=round(min(door_heights),3),leaf_min_width_m=round(min(closed),3),open_angles=open_angles)
