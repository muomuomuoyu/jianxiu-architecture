"""五座殿阁的 R03 放样。檐柱以实物米制坐标控制，细木按每根料的长轴设纹理。"""
import bpy,math
from math import sin,cos,pi,sqrt
from mathutils import Vector as V,Matrix as M
import 门塔 as h
import 重构 as old
T=M.Translation
S=(-1,1)
def interval(a,b,n):return [a+i*(b-a)/n for i in range(n+1)]
def make(name,w,bevel=.004,poses=None):
    if not w.faces:return
    m=w.mesh(code+' · '+name)
    if poses is None:poses=[M.Identity(4)]
    for p in poses:
        o=h.obj(m,'R03 · '+name,p,'分件')
        o.parent=root;o['R03形制']=code
        if bevel:
            b=o.modifiers.new('木石收棱','BEVEL');b.width=bevel;b.segments=2
            b.harden_normals=True;b.limit_method='ANGLE';b.angle_limit=.50
            n=o.modifiers.new('正面法线','WEIGHTED_NORMAL');n.keep_sharp=True
def section(title):
    global group
    group=h.GROUP=bpy.data.collections.new(code+' · '+title)
    bpy.context.scene.collection.children.link(group)
def post(w,x,y,z,head,d,ring=True):
    r=d/2
    w.box(x,y,z+.10,d*1.52,d*1.52,.20,'stone')
    w.lathe(x,y,[(z+t,r*a) for t,a in [(.197,1.42),(.234,1.43),(.257,1.17),(.282,1.23),(.335,1.35),(.392,1.22),(.431,1.07)]],'slab',32)
    w.lathe(x,y,[(z+.427,r),(head-.49,r*.97),(head-.21,r*.936),(head,r*.921)],'wood',32)
    if ring:
        for zz,rad in ((z+.50,r),(head-.21,.95*r)):
            w.lathe(x,y,[(zz-.046,rad+.013),(zz+.046,rad+.013)],'bronze',32)
            w.lathe(x,y,[(zz-.008,rad+.016),(zz+.008,rad+.016)],'gold',32)
def lattice(w,a,b,z,n,stone=False,openwork=False,skip=False):
    a=V((*a,z));b=V((*b,z))
    vert=V((0,0,1));span=(b-a)/n;unit=span.normalized()
    timber='stone' if stone else 'wood'
    base='slab' if stone else 'teal'
    for i in range(n+1):
        p=a+i*span
        x,y,_=p
        if i or not skip:
            w.box(x,y,z+.51,.151,.151,1.06,timber)
            w.box(x,y,z+.122,.19,.19,.225,base)
            w.box(x,y,z+.971,.183,.183,.118,base)
            w.lathe(x,y,[(z+1.018,.081),(z+1.048,.081),(z+1.102,.058),(z+1.132,.012)],'slab' if stone else 'bronze',16)
        if i==n:continue
        for dz,ht,m in ((.19,.114,base),(.818,.087,timber),(.934,.071,timber)):
            w.beam(p+vert*dz,p+span+vert*dz,.106,ht,m)
        if openwork:
            for j in range(1,9):
                q=p+span*j/9
                w.beam(q+vert*.24,q+vert*.784,.042,.044,timber)
        else:
            for j in range(2):
                c=p+span*(.25+.5*j)+vert*.511
                w.beam(c+vert*.265,c+vert*(-.265),.067,.067,timber)
                for side in S:
                    for lr in S:
                        w.beam(c+unit*(lr*(span.length*.24-.021)),c+vert*(side*.267),.044,.05,timber)
                w.box(*c,.108,.108,.124,base)
def align(name,delta):
    for o in src:
        if name(o):o.matrix_world=T(delta)@o.matrix_world
def tileend(key,pose,center,size,title=None):
    o=ends[key]
    b=old.bbox(o);d=old.size(b)
    item=o.copy();group.objects.link(item)
    item.name='R03 · '+title
    item.parent=root
    item.matrix_world=pose@T(center)@h.sc(*[a/v for a,v in zip(size,d)])@T(-old.mid(b))@o.matrix_world
    return item
def mount():
    # 斜柱与栈梁的承托线直接落在岩座；首层不放悬空装饰。
    dz=2.31
    align(lambda o: o.parent==root,(0,0,dz))
    section('崖前栈架 · 双排支撑与檐下挑梁')
    f=h.Work()
    # 台芯留在后半部；短边以石垛承台，前沿露出悬梁、叉手与支柱。
    for z,b,t in ((.13,15.92,.26),(1.,15.55,1.48),(1.83,15.78,.18),(2.085,16.0,.33)):
        f.box(0,1.935,z,b,8.35,t,'stone')
    for s in S:
        for j in range(6):
            f.box(s*7.82,1.935,.225+.332*j,.41,8.37,.319,'slab' if j%3==0 else 'stone')
    for x in (-8.45,-5.535,-2.028,2.028,5.535,8.45):
        for y in (-7.02,-4.95,-2.35,.8,4.7):
            if y<-6 and abs(x)>8:continue
            if y>-.2 and abs(x)<8:continue
            post(f,x,y,0,1.959,.442)
            for s in S:
                if abs(x+s*.87)<9.17:
                    f.beam((x+s*.093,y,1.01),(x+s*1.00,y,1.914),.205,.204,'beam')
        f.box(x,0,2.056,.292,12.5,.223,'beam')
        if abs(x)<8:f.box(x,-7.653,2.067,.286,3.55,.254,'beam')
    for y in (-5.11,-2.34,.83,4.80):
        f.box(0,y,1.875,18.48,.364,.194,'wood')
        for s in S:
            f.beam((s*7.92,y,.29),(s*9.36,y,2.16),.243,.245,'beam')
    for x in (-8.46,8.46):
        for y in (-5.04,-2.24,.56,3.36):
            f.box(x,y,.72,.44,.58,.187,'teal')
            f.beam((x,y,.67),(x,min(y+2.86,6.1),1.96),.148,.18,'beam')
    f.box(0,0,2.231,19.1,12.54,.158,'beam')
    f.box(0,-7.942,2.232,16.8,3.52,.156,'beam')
    for sign in S:
        f.box(sign*9.503,0,2.213,.145,12.63,.222,'teal')
        f.box(sign*8.351,-7.948,2.184,.174,3.51,.252,'teal')
    make('临崖排架、八字斜撑与悬挑梁',f,.008)
    section('山门前月台 · 正中长阶登临')
    # 下段经长阶登临，上段保留原来的三路踏步。
    w=h.Work()
    for x in (-7.72,-5.44,-2.08,2.08,5.44,7.72):
        post(w,x,-9.6,0,1.968,.418)
        for s in S:
            if abs(x+s*.93)<8.05:w.beam((x,-9.613,1.19),(x+s*.94,-9.613,1.993),.174,.202,'wood')
        w.box(x,-9.801,2.085,.251,2.44,.242,'beam')
        w.box(x,-11.08,2.091,.273,.185,.239,'teal')
    w.box(0,-9.60,1.946,16.78,.322,.24,'wood')
    w.box(0,-10.318,2.202,16.81,1.49,.12,'plank')
    for j in range(10):w.box(0,-8.948-j*.218,2.284,16.78,.215,.052,'beam')
    w.box(0,-11.067,2.192,16.88,.159,.217,'teal')
    w.box(0,-11.158,2.155,16.88,.022,.03,'gold')
    for s in S:
        lattice(w,(s*2.39,-11.015),(s*8.30,-11.015),dz,4)
        lattice(w,(s*8.30,-11.015),(s*8.30,-6.20),dz,3)
    make('月台楼楞、绦环栏和抱柱',w,.004)
    w=h.Work();count=15;step=.319
    for j in range(count):
        z=dz*(j+1)/count;y=-11.135-(count-j-.5)*step
        for n in range(4):w.box((n-1.5)*1.153,y,z*.5,1.149,.318,z,'slab')
        for s in S:w.box(s*2.416,y,z*.5+.047,.222,.319,z+.094,'stone')
    for s in S:
        x=2.416*s
        for j in (0,7,14):
            z=dz*(j+1)/count;y=-11.135-(count-j-.5)*step
            w.box(x,y,z+.524,.232,.235,1.063,'stone')
            w.box(x,y,z+1.018,.259,.259,.119,'slab')
            w.lathe(x,y,[(z+1.067,.12),(z+1.17,.085),(z+1.211,.022)],'stone',16)
        for hgt in (.344,.908):
            w.beam((x,-11.135-14.5*step,dz/15+hgt),(x,-11.135-step/2,dz+hgt),.155,.145,'stone')
        for j in range(1,14,2):
            w.box(x,-11.135-(count-j-.5)*step,dz*(j+1)/count+.61,.09,.11,.52,'stone')
    make('十五级前踏道与斜石栏',w,.005)
    return dict(design='重檐悬殿抬高 2.31 米，崖下收进石芯，木排架和八字斜撑挑出月台。十五级中阶在月台分向三路。',lift=dz,rise=dz/15,steps=15)

def school():
    section('传功 · 前出讲席与抱厦')
    align(lambda o:o.get('构造') in ('踏步','垂带石'),(0,-3.30,0))
    align(lambda o:'04 题匾' in o.users_collection[0].name or '匾座' in o.name,(0,-3.70,0))
    w=h.Work()
    for j in range(3):
        for i in range(8):
            w.box((i-3.5)*1.084,-7.093,.138+j*.248,1.08,3.271,.244,'stone' if j!=1 else 'slab')
    for j in range(14):w.box(0,-5.572-j*.235,.785,8.75,.232,.09,'plank')
    w.box(0,-8.746,.745,8.81,.086,.139,'beam')
    for s in S:
        x=3.925*s
        for y in (-8.06,-5.77):
            post(w,x,y,.83,4.84,.441)
            for i in range(3):
                w.box(x,y,4.605+i*.126,.513+i*.233,.45+i*.213,.12,'teal' if i!=1 else 'wood')
            w.beam((x,y,3.84),(s*2.965,y,4.648),.181,.194,'beam')
            w.cut([(s*a,b) for a,b in [(3.97,3.999),(3.1,4.57),(2.769,4.615),(2.624,4.745),(3.97,4.745)]],y-.131,y+.131,'teal')
        w.beam((x,-8.06,3.789),(x,-7.11,4.758),.167,.191,'wood')
        w.box(x,-7.10,4.802,.252,3.94,.286,'beam')
        lattice(w,(x,-7.81),(x,-6.034),.83,1)
    for y in (-8.054,-6.967,-5.77):
        w.box(0,y,4.758,8.607,.25,.316,'beam')
        w.box(0,y-.136,4.64,8.437,.034,.037,'gold')
        w.box(0,y,5.474,.234,.207,1.18,'wood')
        for s in S:
            w.beam((s*2.791,y,4.859),(s*.188,y,5.853),.171,.166,'wood')
    w.box(0,-8.698,4.985,8.995,.207,.19,'teal')
    w.box(0,-8.806,4.924,8.917,.017,.024,'gold')
    for j in range(-13,14):
        x=j*.268;z=5.162+1.23*(1-abs(x)/4.59)**1.55-.201
        if z>5.04:w.box(x,-8.676,(z+5.046)/2,.057,.063,z-5.04,'beam')
    make('双柱廊下讲席、穿枋与雀替',w,.004)
    # 前后各排弯曲封山，瓦垄按坡面分片；抱厦收进主檐下。
    w=h.Work();t=h.Work()
    for s in S:
        def curve(i,y,z=0):return V((s*4.604*i,y,5.117+1.233*(1-i)**1.55+z))
        for i in range(7):
            x,y,z=curve(i/7,-7.038)
            if s==1 or i:w.beam((x,-8.958,z-.204),(x,-5.154,z-.204),.152,.152,'beam',16)
        for i in range(16):
            u,v=i/16,(i+1)/16
            for y,th,key,Z in ((-8.889,.177,'beam',-.113),(-8.989,.021,'gold',-.081)):
                w.beam(curve(u,y,Z),curve(v,y,Z),th,.156 if th>.1 else .018,key)
            for y in interval(-8.67,-5.26,9):
                w.beam(curve(u,y,-.101),curve(v,y,-.101),.08,.105,'plank',10)
            w.beam(curve(u,-7.044,-.029),curve(v,-7.044,-.029),3.833,.054,'plank')
            t.beam(curve(u,-8.917,.092),curve(v,-8.917,.092),.218,.243,'trim',14)
            for j,y in enumerate(interval(-8.787,-5.18,17)):
                p,q=curve(u,y,.041),curve(v,y,.041)
                t.beam(p,q,.128,.126,'tube',14)
                t.beam(p,p.lerp(q,.093),.142,.141,'tube',14)
                if j<17:t.beam(curve(u,y+.106,.006),curve(v,y+.106,.006),.211,.045,'tile')
        pose=h.rz(s*pi/2)
        for j,y in enumerate(interval(-8.787,-5.18,17)):
            tileend('ridge',pose,(s*y,-4.631,5.145),(.134,.127,.144),'抱厦花心瓦当')
            if j<17:tileend('drop',pose,(s*(y+.106),-4.609,5.035),(.211,.112,.128),'抱厦如意滴水')
    t.box(0,-7.032,6.419,.363,4.02,.224,'trim')
    t.beam((0,-9.173,6.58),(0,-5.018,6.58),.307,.275,'tube',24)
    for j in range(14):t.beam((0,-9.113+j*.294,6.588),(0,-9.079+j*.294,6.588),.333,.291,'trim',24)
    for x in (-.371,.371):
        t.beam((0,-8.926,6.41),(x,-8.926,6.73),.15,.145,'trim',12)
        t.lathe(x,-8.926,[(6.695,.081),(6.76,.109),(6.91,.039)],'trim',16)
    make('抱厦椽架与拨水博风',w,.003)
    make('筒瓦分垄、端头和正脊',t,0)
    return dict(design='传功堂前出带披檐的露明讲席，踏道随讲席外移，卷起的双坡抱厦在主檐下收口。原匾与两盏廊灯移至新檐柱间。',apron=3.3,lintel=-8.06)

def armory():
    section('兵藏 · 四阿攒尖和剑刹')
    remove=[o for o in src if '30 歇山' in o.users_collection[0].name or ('31 斗栱' in o.users_collection[0].name and any(a in o.name for a in ('顶层·脊瓜柱','直立山花','上架·脊槫','逐节戗脊','卷叶戗头','里檩·斜承梁')))]
    for o in remove:bpy.data.objects.remove(o,do_unlink=True)
    prev=h.fit;h.fit=tileend
    try:h.roof('百兵攒尖',[h.rz(j*pi/2) for j in range(4)],4.85,4.85,.075,.075,15.23,3.55,.755,.219,False,True)
    finally:h.fit=prev
    for o in group.objects:o.parent=root
    w=h.Work()
    w.box(0,0,16.688,.383,.383,4.05,'wood')
    for s in S:
        for t in S:
            w.beam((3.83*s,3.83*t,15.29),(s*1.35,t*1.35,16.743),.224,.232,'beam')
            w.beam((1.35*s,1.35*t,16.743),(.03*s,.03*t,18.403),.213,.199,'beam')
    w.lathe(0,0,[(18.18,.565),(18.39,.628),(18.47,.611),(18.67,.432),(18.711,.409),(18.74,.462),(18.836,.45),(18.975,.29),(19.03,.319),(19.21,.286),(19.347,.13)],'bronze',32)
    for z,r in ((18.95,.329),(18.698,.452),(19.245,.271)):
        w.lathe(0,0,[(z,r),(z+.026,r+.007),(z+.055,r-.029)],'gold',32)
    w.cut([(-.587,19.524),(-.39,19.29),(-.116,19.381),(.116,19.381),(.39,19.29),(.587,19.524),(.446,19.486),(0,19.64),(-.446,19.486)],-.109,.109,'bronze')
    w.loft([[(0,-d,z),(r,0,z),(0,d,z),(-r,0,z)] for z,r,d in ((19.463,.193,.109),(20.427,.14,.083),(20.917,.006,.003))],'bronze')
    for s in S:
        w.beam((0,s*.108,19.54),(0,s*.079,20.426),.036,.022,'gold')
    for j in range(4):
        a=pi*.25+j*pi/2
        pts=[(cos(a)*v,sin(a)*v,19.14-.986*v+.069*v**2) for v in interval(.204,4.8,24)]
        for p,q in zip(pts,pts[1:]):w.beam(p,q,.032,.032,'bronze',8)
        x,y,z=pts[-1]
        w.lathe(x,y,[(15.206,.108),(15.65,.093),(z,.059),(z+.061,.012)],'bronze',12)
    make('雷公柱、角梁、四条铜索与剑形宝顶',w,.003)
    section('翼台 · 石垛与兵仗架')
    for lr in S:
        w=h.Work()
        for i in range(4):
            x=lr*(2.36+i*.816);y=-5.972+.259*i
            for j in range(3+i):
                w.box(x,y,.13+.261*j,.813,1.48,.256,'stone' if j%2 else 'slab')
            w.box(x,y,.862+.261*i,.842,1.497,.146,'stone')
            w.box(x,y,.975+.261*i,.847,1.516,.08,'slab')
            if i in (0,3):
                w.box(x,y,1.62+.261*i,.183,.217,1.25,'wood')
                w.lathe(x,y,[(2.13+i*.261,.128),(2.28+i*.261,.13),(2.35+i*.261,.011)],'bronze',16)
        for z in (1.424,2.025):
            w.beam((lr*2.186,-6.158,z),(lr*4.988,-5.27,z+.896),.137,.142,'beam')
        for j in range(7):
            x=lr*(2.536+.304*j);y=-6.082+j*.096;z=1.03+.104*j;u=z+1.814+.135*(j%3)
            w.beam((x,y,z),(x,y,u),.062,.062,'plank',12)
            w.lathe(x,y,[(u-.128,.046),(u-.027,.047),(u,.075),(u+.058,.075),(u+.089,.039)],'bronze',16)
            w.lathe(x,y,[(u+.058,.049),(u+.182,.109),(u+.557,.002)],'iron',6)
            w.lathe(x,y,[(u-.105,.048),(u-.072,.048)],'gold',16)
        make('阶前错落的插架与石级',w,.004)
    return dict(design='百兵阁上层改为四坡汇脊，以雷公柱承剑形铜刹，台前按坡垒石，安放两翼列戟架。',removed=len(remove),spire=20.917)

def terrace():
    # 只卸去正面旧栏。两山短栏的榫位与新平台侧栏相接。
    rm=[o for o in src if '楼上巡廊' in o.users_collection[0].name and old.bbox(o)[2]>7.35 and old.bbox(o)[4]<-4.28]
    for o in rm:bpy.data.objects.remove(o,do_unlink=True)
    section('东崖 · 折角凭栏和观霞前台')
    deck=7.36378;back=-4.628
    w=h.Work()
    def bow(x):return -7.975+.753*max(0,abs(x)-3.87)
    for x in interval(-6.363,6.363,60)[:-1]:
        a=x+.00135;b=x+12.726/60-.00135
        w.loft([[(a,bow(a),z),(b,bow(b),z),(b,back,z),(a,back,z)] for z in (deck-.089,deck)],'beam',False,(0,1,0))
    for x in interval(-6.24,6.24,24):
        w.beam((x,-4.593,7.199),(x,bow(x),7.199),.114,.189,'plank')
    w.box(0,-5.61,6.938,12.443,.28,.362,'wood')
    w.box(0,-7.487,6.931,8.925,.31,.369,'wood')
    for s in S:
        for i,(ax,y) in enumerate(((3.822,-7.479),(5.884,-5.738),(3.822,-5.612))):
            x=s*ax
            post(w,x,y,0,6.795,.49 if i==0 else .44)
            for j in range(3):
                w.box(x,y,6.42+.135*j,.59+j*.241,.506+j*.191,.139,'teal' if j!=1 else 'beam')
            if i==0:
                w.beam((x,y,5.388),(s*2.445,y,6.779),.208,.19,'beam')
                w.beam((x,y,5.58),(x,-6.018,6.817),.224,.23,'beam')
                w.cut([(s*p,z) for p,z in [(3.94,5.591),(3.394,6.279),(2.847,6.639),(2.25,6.697),(2.065,6.762),(3.94,6.762)]],y-.131,y+.131,'teal')
            if i in (0,1):
                w.beam((x,y,5.577),(s*4.86,-6.607,6.776),.158,.205,'beam')
        w.beam((s*3.822,-7.48,6.91),(s*5.884,-5.738,6.91),.286,.355,'wood')
        w.box(s*3.822,-6.509,6.954,.239,2.38,.29,'beam')
    make('双排落地柱、承梁和折线拼板',w,.005)
    w=h.Work()
    plan=[(-6.302,-4.479),(-6.302,-6.061),(-3.854,-7.904),(3.854,-7.904),(6.302,-6.061),(6.302,-4.479)]
    for j,(a,b) in enumerate(zip(plan,plan[1:])):
        for z,d,t,key in ((7.229,.171,.23,'beam'),(7.10,.172,.074,'teal'),(7.06,.186,.027,'gold'),(7.015,.169,.067,'teal')):
            w.beam((*a,z),(*b,z),d,t,key)
        lattice(w,a,b,deck,(1,2,5,2,1)[j],openwork=(j!=2),skip=(j>0))
    for x in interval(-3.625,3.625,16):
        w.box(x,-7.853,6.928,.157,.394,.174,'plank')
        w.box(x,-8.059,6.924,.124,.024,.131,'teal')
        w.lathe(x,-8.003,[(6.807,.051),(6.832,.047),(6.861,.037)],'bronze',16)
    make('折角绦环栏、挑头和分色线脚',w,.003)
    return dict(design='东崖栖霞阁向外挑出折角观景台，以两排通柱跨在石阶两边。台面与二层内廊接平，正面疏栏，两翼密格。',removed=len(rm),deck_z=deck,added_depth=3.347)

def kiln():
    section('丹房 · 东西炉座与八方火楼')
    # 让开东侧踏步。八棱束腰，下实上虚，八角铜盖下为高侧通风口。
    for lr,x,y,top in ((1,9.457,3.519,12.148),(-1,-9.327,-3.164,9.278)):
        unit=h.Work();w=h.Work()
        for z,r,t,key in ((.109,1.77,.218,'stone'),(.362,1.61,.297,'slab'),(.596,1.68,.17,'stone')):
            w.box(x,y-.399,z,2*r,4.282,t,key)
        w.box(x-lr*1.806,y,.34,.425,2.273,.68,'stone')
        w.box(x,y-1.024,1.782,2.847,2.192,2.238,'slab')
        for s in S:
            w.box(x+s*.938,y-2.161,1.826,.961,.674,2.283,'stone')
            for j in range(7):
                w.box(x+s*1.222,y-2.484,.845+j*.306,.379,.223,.286,'slab')
        # 券脸与暗炉口用实厚的楔块拼合，内部保留进深。
        w.cut([(x-.5,.676),(x+.5,.676),(x+.5,1.82)]+[(x+.502*cos(pi*i/16),1.821+.502*sin(pi*i/16)) for i in range(1,17)],y-2.16,y-2.1,'iron')
        for j in range(13):
            a=pi*j/13+.005;b=pi*(j+1)/13-.005
            w.cut([(x+r*cos(t),1.81+r*sin(t)) for r,t in ((.491,a),(.759,a),(.759,b),(.491,b))],y-2.604,y-2.159,'slab' if j!=6 else 'stone')
        for s in S:
            for j in range(4):w.box(x+s*.619,y-2.464,.82+.282*j,.257,.293,.277,'slab')
        for j in range(-3,4):
            w.box(x+j*.117,y-2.34,1.307,.028,.032,1.209,'iron')
        w.box(x,y-2.311,1.81,.94,.171,.071,'iron')
        w.box(x,y-2.249,2.729,2.916,.73,.302,'stone')
        w.box(x,y-.577,2.962,3.047,4.265,.192,'slab')
        for j in range(15):
            w.beam((x-1.546+.221*j,y-2.733,3.071),(x-1.546+.221*j,y-1.016,3.36),.138,.139,'tube',14)
            if j<14:w.beam((x-1.44+.221*j,y-2.697,3.008),(x-1.44+.221*j,y-1.02,3.307),.215,.071,'tile')
        w.lathe(x,y,[(.25,1.51),(2.96,1.51),(3.246,1.534),(3.392,1.457),(3.557,1.431),(3.624,1.265)],'stone',8)
        def rad(z):return 1.26-.538*(z-3.624)/(top-3.624)
        def arc(r,a,H):return (x+r*cos(a),y+r*sin(a),H)
        count=round((top-3.624)/.206)
        for j in range(count):
            z0=3.624+(top-3.624)*j/count;z1=3.624+(top-3.624)*(j+1)/count
            for i in range(8):
                A=pi/8+i*pi/4;B=A+pi/4
                pts=(0,.333,.667,1) if j%2 else (0,.156,.496,.837,1)
                for k,(u,v) in enumerate(zip(pts,pts[1:])):
                    rings=[]
                    for z in (z0,z1-.005):
                        def p(t,r):return V(arc(r,A,z)).lerp(V(arc(r,B,z)),t)
                        R=rad(z)
                        rings.append([p(u,R),p(v-.006,R),p(v-.006,R-.184),p(u,R-.184)])
                    unit.loft(rings,'slab' if (i+j*3+k)%7 else 'stone')
        for z in (3.695,4.14,(top+3.624)/2,top-.641,top-.16):
            r=rad(z)
            w.lathe(x,y,[(z-.076,r+.006),(z-.054,r+.037),(z+.068,r+.037),(z+.09,r)],'bronze',32)
            w.lathe(x,y,[(z-.015,r+.039),(z+.014,r+.039)],'gold',32)
        w.lathe(x,y,[(top-.136,.783),(top-.04,.884),(top+.062,.889),(top+.114,.782)],'trim',32)
        for i in range(8):
            a=pi/8+pi*i/4
            w.beam(arc(.65,a,top+.036),arc(.65,a,top+.771),.104,.104,'bronze',12)
            w.beam(arc(.65,a,top+.381),arc(1.043,a,top+.642),.071,.079,'bronze')
        w.lathe(x,y,[(top+.579,.746),(top+.65,1.388),(top+.75,1.382),(top+.799,1.08),(top+.97,.62),(top+1.328,.25)],'trim',8)
        for i in range(8):
            a=i*pi/4
            pts=[arc(r,a,top+z) for r,z in [(.14,1.38),(.634,.991),(1.069,.849),(1.358,.824),(1.457,.901)]]
            for p,q in zip(pts,pts[1:]):w.beam(p,q,.076,.081,'bronze',12)
        w.lathe(x,y,[(top+1.224,.248),(top+1.326,.296),(top+1.416,.182),(top+1.52,.194),(top+1.697,.036)],'bronze',24)
        make('券脸、炉栅、托檐与八棱避雨罩',w,.0038)
        make('逐皮收分的八面砌身',unit,.0028)
    return dict(design='炼丹堂两侧加错位的八角炉楼，东高西低。下设券砌火门，上做金属箍、通气层和八脊雨罩，东侧原踏道保留。',hearths=2)

def refine(k):
    global code,root,src,ends
    code=k;h.imports()
    s=bpy.context.scene
    root,=[o for o in s.objects if o.get('R01')==k]
    src=[o for o in s.objects if o.type=='MESH']
    ends={key:next(o for o in src if name in o.name and '1面' in o.name and o.get('构造')=='屋盖' and '30 歇山' not in o.users_collection[0].name) for key,name in [('drop','滴水'),('ridge','瓦当')]}
    mats=sorted({i.material for o in src for i in o.material_slots if i.material},key=lambda m:(not m.get('V04木作'),m.name))
    def pick(*names):
        for name in names:
            for m in mats:
                if name in m.name:return m
        raise KeyError(names)
    h.MAT=dict(wood=pick('旧朱柱漆'),beam=pick('退朱顺纹'),plank=pick('栗壳木','褐木护壁'),gold=pick('旧金包边','赭金线','暖金箔'),
         bronze=pick('AAA_M_Bronze','烤黑锻铁','旧金包边'),iron=pick('烤黑锻铁','AAA_M_Bronze','旧金包边'),teal=pick('青黛栱木'),
         stone=pick('磨石线脚','青灰石肌'),slab=pick('方石地衣','青灰石肌'),tile=pick('烟青板瓦','绿琉璃心瓦'),
         tube=pick('烟青筒瓦','绿琉璃心瓦'),trim=pick('深黛脊件','蜜釉剪边','烟青烧陶'))
    h.MAT['eave']=h.MAT['beam']
    return {'003':mount,'006':school,'005':kiln,'013':armory,'014':terrace}[k]()

