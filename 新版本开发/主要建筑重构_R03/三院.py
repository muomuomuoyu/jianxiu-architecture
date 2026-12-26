"""R03 三院。当前打开 R02，依照柱网和台明放样。"""
import bpy
import math
from math import sin,cos,pi,sqrt
from mathutils import Matrix as M, Vector as V
import 重构 as h
import 院阁深化 as w
S=(-1,1)
T=M.Translation
UP=V((0,0,1))
I=M.Identity(4)
DESIGN={
'002':'重做青瓦双坡硬山顶，三阶封火墙夹脊，挑檐压顶，山面八角书窗',
'009':'西月门、东敞廊的半围朝院，月门、花墙和敞廊以方石院心连成一体，正阶直达堂心',
'010':'西偏临空六角攒尖观霞亭，架木挑台，曲栏与西廊贯通'}
class Batch:
    """截面扫掠。每一排瓦和每块砌石都封两头。"""
    def __init__(self):
        self.v=[]; self.f=[]; self.smooth=[]
    def sweep(self,rows,soft=()):
        start=len(self.v);n=len(rows[0]); end=start+(len(rows)-1)*n
        self.v.extend(v for row in rows for v in row)
        self.f.append(tuple(range(start+n-1,start-1,-1)))
        for k in range(start,end,n):
            for i in range(n):
                a=k+i;b=k+(i+1)%n
                if i in soft:self.smooth.append(len(self.f))
                self.f.append((a,b,b+n,a+n))
        self.f.append(tuple(range(end,end+n)))
    def slab(self,outline,z0,z1):
        self.sweep([[(x,y,z) for x,y in outline] for z in (z0,z1)])
    def tube(self,a,b,r,n=10):
        a,b=V(a),V(b);u=(b-a).normalized()
        v=u.cross(UP if abs(u.z)<.92 else V((0,1,0))).normalized()
        w=u.cross(v)
        rim=[(v*cos(i*2*pi/n)+w*sin(i*2*pi/n))*r for i in range(n)]
        self.sweep([[p+t for t in rim] for p in (a,b)],range(n))
    def lathe(self,x,y,pairs,n=28):
        self.sweep([[(x+r*cos(i*2*pi/n),y+r*sin(i*2*pi/n),z) for i in range(n)] for z,r in pairs],range(n))

class Court(w.Workshop):
    def __init__(self,k):
        bpy.context.view_layer.update()
        self.code=k; self.pivot,=[o for o in bpy.context.scene.objects if o.get('R01')==k]
        self.src=[o for o in bpy.context.scene.objects if o.parent==self.pivot and o.type=='MESH']
        self.root=bpy.data.collections.new(k+' · 三院形制 R03')
        bpy.context.scene.collection.children.link(self.root)
        self.serial=50000;self.counts={};self.retire=[];self.templates={};self.mats={}
        for key,prefix in [('red','平座·朱阑横木'),('wood','南·门楣通枋'),('stone','1面·台明1皮1'),
                           ('blue','1面·退晕边心'),('edge','额枋·沥粉金线'),('plank','南·额内板壁')]:
            items=[o for o in self.src if o.get('母件','').startswith(h.source_key(prefix))]
            def aspect(o):
                size=h.size(h.bbox(o))
                return size.x/max(size.y,.001)
            obj=max(items,key=aspect)
            self.sample(key,obj)
        for key,role in [('pillar','柱身'),('foot','方础'),('base','覆盆')]:
            self.sample(key,next(o for o in self.src if o.get('构造')==role))
        for key,prefix in [('tile','烟青板瓦'),('roll','烟青筒瓦'),('ridge','深黛脊件')]:
            m=next((m for m in bpy.data.materials if prefix in m.name and m.users),None)
            if m is None:
                obj=next(o for o in self.src if o.get('构造')=='瓦作')
                m=obj.material_slots[0].material
            self.mats[key]=m
        for key,tag in [('endcap','瓦当'),('drip','滴水')]:
            self.sample(key,next(o for o in self.src if '1面' in o.name and tag in o.name and o.get('构造')=='屋盖'))
        # 白灰罩面，浮砂凹凸在 0.3 毫米内。
        if k!='010':
            m=bpy.data.materials.new('R03 · '+k+' 石灰抹面')
            m.use_nodes=True;m.diffuse_color=(.65,.605,.524,1)
            n=m.node_tree.nodes; link=m.node_tree.links.new
            bs=next(q for q in n if q.type=='BSDF_PRINCIPLED');bs.inputs['Roughness'].default_value=.88
            g=n.new('ShaderNodeNewGeometry');g.location=(-990,-70)
            f=n.new('ShaderNodeTexNoise');f.location=(-765,-70);f.inputs['Scale'].default_value=4.5;f.inputs['Detail'].default_value=6
            link(g.outputs['Position'],f.inputs['Vector'])
            ramp=n.new('ShaderNodeValToRGB');ramp.location=(-500,150)
            ramp.color_ramp.elements[0].color=(.54,.50,.428,1)
            ramp.color_ramp.elements[1].color=(.77,.736,.656,1)
            link(f.outputs['Fac'],ramp.inputs[0]);link(ramp.outputs[0],bs.inputs['Base Color'])
            f2=n.new('ShaderNodeTexNoise');f2.location=(-760,-382);f2.inputs['Scale'].default_value=248
            link(g.outputs['Position'],f2.inputs['Vector'])
            b=n.new('ShaderNodeBump');b.location=(-430,-280);b.inputs['Strength'].default_value=.27;b.inputs['Distance'].default_value=.00029
            link(f2.outputs['Fac'],b.inputs['Height']);link(b.outputs[0],bs.inputs['Normal']);self.mats['lime']=m
    def sample(self,key,obj):
        b=h.bbox(obj);self.templates[key]=(obj,h.scale(*(1/f for f in h.size(b)))@T(-h.mid(b))@obj.matrix_world)
        self.mats[key]=obj.material_slots[0].material
    def fit(self,tag,name,p,size,yaw=0,tilt=0):
        src=tag if tag in self.templates else 'stone'
        o=super().fit(src,name,p,size,yaw,tilt)
        for slot,raw in zip(o.material_slots,self.templates[src][0].material_slots):
            slot.link='OBJECT';slot.material=raw.material if src==tag else self.mats[tag]
        return o
    def emit(self,b,name,mat,role='院作',bev=0):
        me=bpy.data.meshes.new('R03 · '+name)
        me.from_pydata(b.v,[],b.f);me.update();me.materials.append(self.mats[mat])
        for i in b.smooth:me.polygons[i].use_smooth=True
        uv=me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            x,y,z=map(abs,p.normal)
            axis=(0,1) if z>=max(x,y) else ((0,2) if y>x else (1,2))
            for j in p.loop_indices:
                a=b.v[me.loops[j].vertex_index]
                uv.data[j].uv=(a[axis[0]],a[axis[1]])
        o=self.add(name,me,I,role)
        if bev:
            m=o.modifiers.new('石口','BEVEL');m.width=bev;m.segments=2
            m.harden_normals=True
            o.modifiers.new('平面','WEIGHTED_NORMAL').keep_sharp=True
        return o
    def pillar(self,x,y,z,top,d=.22):
        for tag,l,u,r in [('foot',0,.22,1.71),('base',.22,.58,1.65),('pillar',.58,(top-z)/d,1)]:
            self.fit(tag,'偏廊 · '+tag,(x,y,z+(l+u)*d/2),(d*r,d*r,(u-l)*d))
    def wallcap(self,x,y,z,length,yaw,wide=.65):
        # 两坡筒板瓦按净长排布。分层檐口及每一道滴水均有厚度。
        for dz,t,d,m in [(.024,.054,wide-.16,'stone'),(.087,.077,wide-.085,'ridge'),(.136,.04,wide,'tile')]:
            self.fit(m,'压顶 · 叠涩',(x,y,z+dz),(length,d,t),yaw)
        b=Batch()
        def q(i,j,k):return (x+i*cos(yaw)-j*sin(yaw),y+i*sin(yaw)+j*cos(yaw),z+k)
        b.tube(q(-length/2-.048,0,.255),q(length/2+.048,0,.255),.068,14)
        n=max(2,round(length/.165))
        for side in S:
            for i in range(n+1):
                u=(i/n-.5)*length
                b.tube(q(u,0,.231),q(u,side*wide*.53,.156),.042)
            a=side*wide*.507
            b.sweep([[q(i,j,t) for j,t in [(-abs(a),.143),(0,.143),(0,.234),(-abs(a),.165)]] for i in (-length/2,length/2)] if side<0 else
                    [[q(i,j,t) for j,t in [(0,.143),(a,.143),(a,.165),(0,.234)]] for i in (-length/2,length/2)])
        self.emit(b,'压顶 · 合瓦脊筒','roll')
    def roof(self,x,y,half,reach,z,rise,count,rows,main):
        # 流水方向按二次曲线举折，盖筒错开半行，搭接处形成水平阴缝。
        def ht(v):return z+rise*(.23*(1-v)+.77*(1-v)**2)
        pitch=half*2/count
        for sign in S:
            def at(u,v,d=0):return (x+u,y+sign*reach*v,ht(v)+d)
            self.fit('red','连檐',(x,y+sign*(reach-.04),z-.11),(2*half,.12,.19))
            self.fit('wood','承檐枋',(x,y+sign*reach*.81,ht(.81)-.215),(2*half,.17,.22))
            for i in range(count//2+1):
                u=(i*2/count-.5)*half*2
                for j in range(4):
                    self.bar('wood','椽',at(u,j/4,-.157),at(u,(j+1)/4,-.157),.082,.104)
            for side in S:
                b=Batch();tube=Batch()
                for j in range(rows):
                    t0=j/rows;t1=(j+1.06)/rows
                    for i in range(count//2):
                        u=(i+(0 if side<0 else count//2))*pitch-half
                        sec=[(0,-.093),(pitch,-.093),(pitch,.028),(.76*pitch,.001),(.5*pitch,-.005),(.24*pitch,.001),(0,.028)]
                        if sign==1:sec.reverse()
                        b.sweep([[at(u+dx,t,d+(t-t0)*rows*.017) for dx,d in sec] for t in (t0,t1)],(2,3,4,5))
                        r=.205*pitch
                        t2=max(0,(j-.38)/rows);t3=(j+.68 if j!=rows-1 else rows+.16)/rows
                        tube.tube(at(u,t2,.028),at(u,t3,.04),r*(1+.025*sin(i*19+j*7)),12)
                        if j==rows-1:
                            tube.tube(at(u,t3-.012,.028),at(u,t3+.004,.028),r*1.12,16)
                self.emit(b,'书斋 · 板瓦' if main else '朝廊 · 板瓦','tile','瓦作' if main else '院瓦')
                self.emit(tube,'分垄盖筒与瓦当','roll')
            for i in range(count):
                u=i*pitch-half;yaw=0 if sign<0 else pi
                if i:self.fit('endcap','檐口 · 花心瓦当',at(u,1+.178/rows,.037),(pitch*.483,pitch*.604,pitch*.483),yaw)
                self.fit('drip','檐口 · 如意滴水',at(u+pitch*.5,1+.136/rows,-.037),(.981*pitch,.62*pitch,pitch*.565),yaw)
        self.fit('ridge','正脊 · 云砖',(x,y,z+rise+.09),(2*half,.254,.215))
        b=Batch()
        for i in range(count):
            u=x-half+i*pitch
            b.tube((u,y,z+rise+.216),(u+pitch-.002,y,z+rise+.216),.096,16)
        self.emit(b,'压脊盖筒','roll')

    def library(self):
        self.section('双坡硬山 · 檐椽与筒板瓦')
        for o in self.src:
            role=o.get('构造')
            if role in ('屋盖','瓦作') or '直立山花' in o.name:
                self.retire.append(o)
            elif role=='铺作' and max(abs(h.bbox(o)[0]),abs(h.bbox(o)[3]))>8.83:
                # 转角铺作由歇山出跳改为入墙。只收外端，内端锚定。
                a=h.bbox(o);s=1 if a[3]>8.83 else -1
                u,v=(a[0],a[3]) if s==1 else (-a[3],-a[0])
                if u>=8.56:self.retire.append(o);continue
                t=T((s*u,0,0))@h.scale((8.57-u)/(v-u),1,1)@T((-s*u,0,0))
                o.matrix_parent_inverse=t@o.matrix_parent_inverse
        self.roof(0,0,8.52,5.97,6.105,2.38,70,23,True)
        self.section('马头墙 · 双侧月窗与叠涩封火')
        for sign in S:
            x=sign*8.554;out=x+sign*.214
            def stone(y,z,w,height,depth=.475,tag='lime',dx=0,label='白灰封火山墙'):
                self.fit(tag,label,(x+dx*sign,y,z),(w,depth,height),pi/2)
            stone(0,1.30,10.36,.51,.51,'stone',label='山墙石勒脚')
            stone(0,1.64,10.36,.17,.55,'ridge',label='山墙压边')
            stone(0,2.012,10.36,.576)
            # 下部四边形过渡至八角漏窗，窗口看得见原木作，非贴花。
            zz=3.57;ra=1.27
            stone(0,5.32,10.36,.96)
            for s in S:stone(s*(5.18+ra)/2,zz,5.18-ra,2*ra)
            hole=Batch()
            for u in S:
                for v in S:
                    a=[(u*ra,v*ra),(u*ra*.4142,v*ra),(u*ra,v*ra*.4142)]
                    if u*v<0:a.reverse()
                    hole.sweep([[(xx,y,zz+z) for y,z in a] for xx in (x-.2375,x+.2375)])
            self.emit(hole,'槛窗 · 八角抹灰','lime')
            for i in range(8):
                def pt(j,r,d):return (x+sign*d,r*cos(pi/8+pi*j/4),zz+r*sin(pi/8+pi*j/4))
                self.bar('ridge','八角窗 · 青砖边框',pt(i,1.38,.246),pt(i+1,1.38,.246),.169,.145)
                self.bar('red','八角窗 · 木套',pt(i,1.29,.19),pt(i+1,1.29,.19),.098,.089)
                self.bar('wood','八角窗 · 攒心',pt(i,.57,.17),pt(i+1,.57,.17),.083,.07)
                self.bar('red','八角窗 · 转角棂',pt(i,.55,.17),pt(i,1.3,.17),.075,.064)
            for i in range(-4,5):
                y=i*.23;v=min(1.195,1.69-abs(y))
                self.bar('wood','八角窗 · 长棂',(x,y,zz-v),(x,y,zz+v),.064,.052)
            for y in (-3.82,3.82):
                stone(y,3.62,.39,3.8,.57,'lime',label='护墙墩')
                stone(y,1.95,.49,.5,.61,'stone',label='护墩包脚')
                stone(y,5.545,.61,.144,.67,'ridge',label='墩顶压青砖')
            for i,(l,r,top) in enumerate([(0,1.45,9.23),(1.45,3.36,8.155),(3.36,6.08,7.13)]):
                for v in ((0,) if i==0 else S):
                    y=v*(l+r)/2;length=r-l if i else 2*r
                    stone(y,(5.80+top)/2,length,top-5.8)
                    self.wallcap(x,y,top,length+.26,pi/2,.765)
                    for dy in (S if not v else (v,)):
                        stone(y+dy*(length/2-.117),top-.256,.255,.508,.524,'ridge',label='鹊尾脊座')
                        stone(y+dy*(length/2+.065),top+.299,.154,.253,.391,'ridge',label='鹊尾脊头')
            for v in S:
                for j in range(4):
                    a=5.19+j*.226
                    stone(v*(5.15+a)/2,5.12+j*.2,a-5.15+.22,.199,.49,'stone' if j==0 else 'lime',label='封火墙 · 出挑砖')
                stone(v*5.56,5.793,1.044,.156,.52,'ridge',label='出挑砖顶压边')
                stone(v*4.68,3.57,.087,3.66,.08,'ridge',.234,'山墙框线')
            stone(0,5.775,10.46,.126,.543,'ridge',label='山墙束腰')
            stone(0,4.963,3.04,.103,.33,'wood',.322,'二挑窗楣')
            self.wallcap(x+.355*sign,0,5.02,3.21,pi/2,.61)
    def sun(self):
        self.section('朝院 · 月洞门与西折粉墙')
        cx=-4.853;cy=-7.65;zc=1.20;r=1.46;half=2.156;top=3.32
        a=math.asin(zc/r);b=Batch();trim=Batch()
        # 圆心略低，底部截出净宽 1.66 米的平口。墙两脸砌同心石圈。
        for s in S:
            for i in range(40):
                u=-a+(pi/2+a)*i/40;v=-a+(pi/2+a)*(i+1)/40
                def p(t,rr):return cx+s*rr*cos(t),max(0,zc+rr*sin(t))
                x0,z0=p(u,r);x1,z1=p(v,r)
                if i<39:
                    pts=[(x0,z0),(cx+s*half,z0),(cx+s*half,z1),(x1,z1)]
                else:pts=[(x0,z0),(cx+s*half,z0),(cx+s*half,z1),(cx,z1)]
                if s<0:pts.reverse()
                b.sweep([[(x,y,z) for x,z in pts] for y in (cy+.175,cy-.175)])
                def cut(t,rr):
                    low=math.asin(zc/rr);tt=-low+(t+a)/(pi/2+a)*(pi/2+low)
                    return p(tt,rr)
                pts=[cut(u+.00055,r-.046),cut(u+.00055,r+.142),cut(v-.00055,r+.142),cut(v-.00055,r-.046)]
                if s<0:pts.reverse()
                trim.sweep([[(x,y,z) for x,z in pts] for y in (cy+.228,cy-.228)])
            self.fit('stone','月门 · 止水石脚',(cx+s*(half-.347),cy,.165),(.697,.419,.33))
            self.fit('lime','月门 · 门墩',(cx+s*half,cy,top/2),(.27,.422,top))
            self.fit('stone','月门 · 抱脚',(cx+s*half,cy,.21),(.405,.542,.42))
        self.emit(b,'粉墙 · 圆洞门','lime')
        self.emit(trim,'青石月洞 · 券石','stone',bev=.002)
        self.fit('lime','月门 · 过梁',(cx,cy,(zc+r+top)/2),(2*half,.35,top-zc-r))
        self.fit('ridge','月门 · 压青砖',(cx,cy,top-.12),(2*half+.215,.438,.096))
        self.wallcap(cx,cy,top,2*half+.59,0,.814)
        x=cx-half
        for z,l,depth,m in [(.21,.42,.359,'stone'),(1.208,1.577,.25,'lime'),(2.03,.095,.34,'ridge')]:
            self.fit(m,'月门 · 西折粉墙',(x,-6.027,z),(2.976,depth,l),pi/2)
        self.wallcap(x,-6.095,2.074,2.927,pi/2,.566)
        self.section('朝院 · 雨廊与甬道')
        for i in range(5):
            for j in range(3):
                self.fit('stone','月门 · 甬道',(cx+(j-1)*.551,-8.12+i*.684,.026),(.547,.675,.052))
        for i in range(2):
            self.fit('stone','月门 · 折向正阶',(cx+1.28+i*.899,-5.474,.025),(.896,1.439,.05))
        # 西院与前廊围成一体。门与廊之间留出 约 2.77 米通行宽度。
        self.section('朝院 · 方砖院心和漏窗栏墙')
        for j in range(6):
            for i in range(22):
                self.fit('stone','院地 · 灰石',(-6.928+(i+.5)*.636,-8.492+(j+.5)*.639,.016),(.632,.634,.032))
        for j in range(20):
            self.fit('stone','院沿 · 压边',(-6.928+(j+.5)*.6996,-8.563,.023),(.694,.138,.046))
        for s,(a,b) in enumerate(((-2.609,-1.546),(1.546,3.588))):
            x=(a+b)/2;W=b-a;y=-7.65
            self.fit('stone','花墙 · 底座',(x,y,.185),(W,.324,.318))
            self.fit('lime','花墙 · 粉面',(x,y,.458),(W,.25,.251))
            self.fit('stone','花墙 · 窗台',(x,y,.652),(W,.319,.14))
            self.fit('lime','花墙 · 额',(x,y,1.336),(W,.256,.153))
            for u in (a+.078,b-.078):
                self.fit('lime','花墙 · 边框',(u,y,.949),(.165,.263,.748))
            for i in range(1,6+5*s):
                self.fit('wood','花墙 · 木棂',(a+.151+i*(W-.302)/(6+5*s),y,.994),(.046,.089,.568))
            self.wallcap(x,y,1.419,W+.157,0,.473)
            xx=b if s==0 else a
            self.fit('stone','夹道 · 下枋座',(xx,y,.242),(.324,.437,.441))
            self.fit('stone','夹道 · 门墩',(xx,y,.999),(.238,.311,1.159))
            self.fit('ridge','夹道 · 压顶',(xx,y,1.6),(.332,.412,.12))
            self.fit('stone','夹道 · 墩头',(xx,y,1.717),(.278,.321,.121))
        # 从门槛到台阶之间压两道沿边。
        for s in S:
            self.fit('ridge','中路 · 滴水线',(s*1.218,-7.228,.038),(.083,2.526,.012))
        for i in range(4):
            for j in range(5):
                self.fit('stone','中路 · 长条引石',((i-1.5)*.58,-8.218+.50*j,.044),(.575,.494,.024))
        self.section('朝院 · 东翼敞廊')
        # 东翼低脊，北檐收在主檐的下方，四面开敞，东山陪阶不改。
        x=5.414;y=-6.076;w=1.66;d=1.076
        self.fit('stone','朝廊 · 台基',(x,y,.081),(3.95,2.89,.162))
        for j in range(3):
            for i in range(4):self.fit('stone','朝廊 · 方砖',(x+(i-1.5)*.995,y+(j-1)*.96,.183),(.991,.956,.052))
        for u in S:
            for v in S:self.pillar(x+u*w,y+v*d,.209,2.89,.198)
            self.fit('red','廊额',(x,y+u*d,2.79),(3.573,.209,.231))
            self.fit('blue','廊额 · 青黛心',(x,y+u*(d+.109),2.79),(3.01,.021,.132))
            self.fit('wood','穿梁',(x+u*w,y,2.884),(2*d+.244,.174,.196),pi/2)
            self.fit('red','山面瓜柱',(x+u*w,y,3.206),(.163,.17,.54))
            for v in S:
                self.bar('red','朝廊 · 叉手',(x+u*w,y+v*d,2.928),(x+u*w,y,3.49),.092,.105)
                self.bar('wood','廊额 · 腋撑',(x+u*w,y+v*d,2.243),(x+u*(w-.587),y+v*d,2.706),.125,.12)
        self.fit('wood','朝廊 · 脊檩',(x,y,3.493),(3.932,.148,.165))
        self.roof(x,y,2.025,1.347,3.008,.62,22,6,False)
        for u in S:
            self.fit('red','朝廊 · 坐槛腿',(x+w-.167,y+u*.661,.44),(.288,.163,.47))
        self.fit('wood','朝廊 · 坐槛',(x+w-.167,y,.7),(1.826,.453,.097),pi/2)

    def sunset(self):
        for o in self.src:
            if ('西偏廊坐槛' in o.name or '巡廊 · ' in o.name) and h.mid(h.bbox(o)).x<-.01:self.retire.append(o)
        self.section('观霞 · 六角高架挑台与入廊')
        x=-5.486;y=-7.122;r=2.055;rp=1.782;roof=2.592;seat=.84;head=3.588
        def at(i,radius,z=0):
            return V((x+radius*cos(i*pi/3),y+radius*sin(i*pi/3),z))
        def q(i,t,radius,z=0):
            return at(i,radius,z).lerp(at(i+1,radius,z),t)
        # 逐行裁木板，使木纹平行长轴，板下穿梁搁于六柱与中心短柱。
        for j in range(18):
            yy=(j-8.5)*r*sqrt(3)/18
            span=2*r-2*abs(yy)/sqrt(3)
            self.fit('plank','霞台 · 纵纹铺板',(x,y+yy,.792),(span,r*sqrt(3)/18-.003,.096))
        self.fit('stone','台下 · 顶心墩',(x,y,.28),(.56,.56,.56))
        for i in range(3):self.bar('wood','台下 · 抬梁',at(i,rp,.628),at(i+3,rp,.628),.227,.236)
        edge=y+r*sqrt(3)/2
        long=-4.907-edge
        for i in range(3):
            self.fit('plank','过桥 · 木铺板',(x,edge+long*(i+.5)/3,.792),(r,long/3-.002,.096))
        for s in S:
            self.fit('wood','过桥 · 挑木',(x+s*rp/2,edge+long/2,.648),(long+.463,.16,.199),pi/2)
            self.fit('red','过桥 · 收栏柱',(x+s*rp/2,-4.906,1.336),(.105,.102,1.037))
            for z in (1.01,1.793):
                self.bar('red','过桥 · 寻杖',(x+s*rp/2,-4.906,z),(x+s*rp/2,y+rp*.866,z),.087,.092)
        for i in range(6):
            p=at(i,rp)
            self.pillar(p.x,p.y,0,.68,.283)
            self.pillar(p.x,p.y,.84,head,.224)
            self.bar('red','霞台 · 封边大木',at(i,r,.714),at(i+1,r,.714),.124,.225)
            for s in S:
                self.bar('wood','台下 · 斜撑',at(i,rp,.239),q(i if s==1 else i-1,.33 if s==1 else .67,r,.662),.122,.151)
            if i==1:continue
            for z in (1.018,1.71,1.838):
                self.bar('red' if z!=1.71 else 'wood','霞台 · 凭栏',at(i,rp,z),at(i+1,rp,z),.095,.079)
            for l in range(3):
                for a,d in ((0,.5),(.5,1.0)):
                    for v in S:
                        self.bar('red','霞台 · 菱花栏',q(i,(l+a)/3,rp,1.362+(a-.5)*v*.685),q(i,(l+d)/3,rp,1.362+(d-.5)*v*.685),.045,.047)
            if i in (0,2,3):
                self.bar('wood','霞台 · 坐槛',q(i,.098,rp-.225,1.26),q(i,.902,rp-.225,1.26),.367,.085)
                for t in (.216,.784):
                    self.bar('wood','坐槛 · 腿',q(i,t,rp-.225,.84),q(i,t,rp-.225,1.237),.24,.088)
        self.section('六角攒尖 · 起翘檐角与宝顶')
        tile=Batch();roll=Batch();hip=Batch()
        for i in range(6):
            for z,t,b,d in [(head-.12,'red',.165,.235),(head-.127,'blue',.177,.122),(head+.03,'wood',.271,.105)]:
                self.bar(t,'六角 · 抱头梁',at(i,rp,z),at(i+1,rp,z),b,d)
            for a in (0,1):
                self.bar('red','六角 · 斜撑',q(i,a,rp,head-.672),q(i,.29 if a==0 else .71,rp,head-.2),.098,.124)
            def surf(t,v,d=0):
                return q(i,t,roof*v,3.83+1.708*max(0.,1-v)**1.72+.331*abs(2*t-1)**2.4*v**3+d)
            # 檐下柱顶坐斗，出双向挑拱，斜戗木在此落脚。
            self.fit('red','角斗 · 坐斗',at(i,rp,3.704),(.268,.268,.16),i*pi/3)
            self.bar('wood','角斗 · 横栱',q(i,.203,rp,3.812),q((i-1)%6,.797,rp,3.812),.18,.117)
            self.bar('red','角斗 · 出跳',at(i,rp-.253,3.919),at(i,rp+.377,3.855),.14,.139)
            self.fit('wood','角斗 · 承檐枋',at(i,rp,3.964),(.19,.178,.14),i*pi/3)
            self.bar('wood','偏亭 · 正心檩',at(i,rp,3.908),at(i+1,rp,3.908),.095,.118)
            for j in range(12):
                u=.047+j*.953/12;v=.047+(j+1)*.953/12
                self.bar('wood','亭角 · 戗木',surf(0,u,-.148),surf(0,v,-.148),.133,.178)
                hip.tube(surf(0,u,.056),surf(0,v,.064),.049+.062*v,14)
                for l in range(14):
                    l0=l/14;l1=(l+1)/14
                    # 截面为沿檐从左到右的板瓦，两侧起边，中部承水。
                    def strip(f,d):
                        return [surf(l0,f,-.095),surf(l1,f,-.095),surf(l1,f,.019+d),surf((l0+l1)/2,f,d),surf(l0,f,.019+d)]
                    tile.sweep([strip(u,0),strip(v,.014)])
                    if l and (v>.32 or l%2==0):
                        roll.tube(surf(l0,u,.013),surf(l0,v,.025),.038*min(1,v*2.7),10)
                a=j/12;d=(j+1)/12
                self.bar('red','亭下 · 连檐',surf(a,1,-.101),surf(d,1,-.101),.087,.144)
                self.bar('edge','亭下 · 檐边',surf(a,1.018,-.073),surf(d,1.018,-.073),.017,.015)
            # 戗端内卷并渐收，外侧套铜箍，檐下挂小铎。
            prof=[(1,.058,.103),(1.026,.127,.089),(1.048,.193,.069),(1.06,.269,.054),(1.049,.323,.044),(1.03,.333,.032),(1.023,.302,.018)]
            rings=[]
            for j,(v,Z,r) in enumerate(prof):
                n=surf(0,*prof[min(j+1,len(prof)-1)][:2])-surf(0,*prof[max(j-1,0)][:2])
                U=V((-sin(i*pi/3),cos(i*pi/3),0))
                B=n.normalized().cross(U)
                rings.append([surf(0,v,Z)+r*(U*cos(2*pi*u/16)+B*sin(2*pi*u/16)) for u in range(16)])
            hip.sweep(rings,range(16))
            cl=Batch()
            J=surf(0,1.014,-.132)
            cl.lathe(J.x,J.y,[(J.z+t,R) for t,R in ((-.347,.01),(-.286,.021),(-.265,.01),(-.254,.01),(-.25,.088),(-.22,.087),(-.195,.064),(-.139,.053),(-.121,.017),(.036,.012))],20)
            self.emit(cl,'檐角 · 风铎','edge')
            for j in range(1,14):
                f=j/14
                self.fit('endcap','六角檐 · 瓦当',surf(f,1.018,.021),(.101,.118,.103),(i+2)*pi/3)
            for j in range(14):
                self.fit('drip','六角檐 · 滴水',surf((j+.5)/14,1.014,-.048),(.176,.138,.115),(i+2)*pi/3)
        self.emit(tile,'六角攒尖 · 裁板瓦','tile')
        self.emit(roll,'攒尖 · 筒瓦','roll')
        self.emit(hip,'攒尖 · 戗脊','ridge')
        self.fit('wood','攒尖 · 雷公柱',(x,y,5.25),(.244,.244,.63))
        fin=Batch()
        fin.lathe(x,y,[(5.32,.196),(5.48,.29),(5.54,.284),(5.58,.185),(5.625,.205),(5.693,.193),(5.725,.116),(5.81,.163),(5.895,.157),(5.967,.075),(6.16,.019)])
        self.emit(fin,'攒尖 · 覆钵宝顶','ridge')
        collar=Batch()
        collar.lathe(x,y,[(5.558,.194),(5.583,.211),(5.608,.208)])
        self.emit(collar,'宝顶 · 铜颈','edge')
    def complete(self):
        {'002':self.library,'009':self.sun,'010':self.sunset}[self.code]()
        if self.retire:bpy.data.batch_remove(tuple(self.retire))
        self.pivot['R03三院']=DESIGN[self.code]
        bpy.context.view_layer.update()
        return dict(design=DESIGN[self.code],groups=self.counts,added=sum(self.counts.values()),replaced=len(self.retire))

def refine(code):
    return Court(code).complete()
