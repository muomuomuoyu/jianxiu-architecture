"""在打开的 R02 工作副本中保留台明和首檐，按两套不同的营造剖面重作上身。"""
from math import cos, sin, pi, ceil
from pathlib import Path
import json
import bpy
import 门塔 as h
import 塔坊深化 as d

T = h.T
DESIGN = {
    '015': '镇山剑塔改为八角九檐密檐式。副阶以上立高赭壁券窗，灰石叠涩逐层收分，上八檐压低，九轮铜刹承剑首。',
    '016': '凌云塔改为五层八角楼阁、六道檐。白壁退进、朱柱出廊，四道悬挑圆光平座逐级收腰，顶阁加一重透棂暗层，攒尖上立双珠宝顶。',
}
# 密檐的腰线与可登临楼面分开放样。最后两道腰线是收顶，内部不分楼层。
BRICK = (
    # 砖身下沿、外壁半径、出檐半径、檐中高度、翼角举高、瓦距
    (6.45, 4.60, 6.78, 12.52, .47, .273),
    (14.16,4.35, 6.31, 16.09, .44, .274),
    (17.61,4.07, 5.84, 19.35, .41, .275),
    (20.76,3.77, 5.40, 22.30, .39, .270),
    (23.62,3.45, 4.96, 24.97, .35, .264),
    (26.16,3.11, 4.51, 27.38, .32, .257),
    (28.48,2.77, 4.04, 29.56, .30, .251),
    (30.55,2.42, 3.60, 31.52, .28, .245),
)
LIGHT = (
    # 楼面、芯筒、檐柱、檐口、檐中高、翼角举高、柱径系数
    (6.45, 3.63, 5.1596, 6.97,10.96,1.10,.96),
    (13.58,2.99, 4.34,   5.99,17.65,1.01,.86),
    (20.08,2.47, 3.70,   5.26,23.72, .94,.77),
    (25.91,2.09, 3.23,   4.78,29.03, .86,.70),
)

def _stock(code, obs):
    """直接沿用当前场景已链接网格和实际材质槽，不重新导入其他源文件。"""
    data = {o.data.name:o.data for o in obs if o.data.library and
            Path(bpy.path.abspath(o.data.library.filepath)).name == '104.blend'}
    library = Path(__file__).resolve().parent.parent/'主要建筑重构_R02'/'构件库'
    raw = json.loads((library/'104.json').read_text('utf8'))
    h.STOCK = {name:dict(row, data=data[row['mesh']]) for name,row in raw.items()
               if h.stock_keys('104',name) and row['mesh'] in data}
    for k in ('ridge','drop','post','shoe','drum','cloud','reverse','bloom'):
        assert h.PARTS[k] in h.STOCK, (k, raw[h.PARTS[k]]['mesh'])
    assert h.DOU+'lu' in h.STOCK
    h.MAT = d._mats(code)
    m = h.MAT
    tiles = next(o for o in obs if o.get('R01_门塔')=='屋面')
    end = next(o for o in obs if '垂脊与檐铎' in o.name)
    m.update(post=m['wood'],purlin=m['teal'],eave=m['beam'],
             tile=tiles.material_slots[0].material,tube=tiles.material_slots[1].material,
             trim=end.material_slots[0].material,
             wall=next(mat for mat in bpy.data.materials if '石灰砂浆' in mat.name and mat.users))

def _ring(w,r,z,d,H,key):
    # 放样到八边形真实角平分线，接缝两侧各止于斜切口。
    assert r>d/2 and H>0
    w.loft([[(s*a*T,-a,Z) for s,a in ((-1,r+d/2),(1,r+d/2),(1,r-d/2),(-1,r-d/2))]
            for Z in (z-H/2,z+H/2)],key)

def _porch(poses,grand):
    """入口沿原墙皮、门洞和匾背放样，不移动原件。"""
    a=5.94 if grand else 5.8815
    c=4.64
    e=3.90
    loft=.84 if grand else .72
    seat=e-.26-1.014*loft
    rail=seat-.165
    if grand:
        # 通券两边用逐层错缝的条石护壁。券脸从 R02 的外券再退一掌。
        g=h.Work()
        start=.948
        end=c*T-.12
        spring=2.6-.87*.77
        for s in (-1,1):
            for j in range(7):
                dz=(spring-.486)/7
                z=.486+dz*(j+.5)
                seam=start+(end-start)*(.355 if j%2 else .657)
                for l,r in ((start,seam),(seam,end)):
                    g.box(s*(l+r)/2,-c-.032,z,r-l-.006,.138,dz-.008,'stone')
            for z,h0,b in ((spring,.12,.199),(spring+.122,.113,.154)):
                g.box(s*(start+end)/2,-c-.055,z,end-start+.069,b,h0,'slab')
        outer=h.distribute(-pi/2,pi/2,23)
        def point(t,r):
            return (r*sin(t),spring+r*(.70*cos(t)+.17*(1-abs(sin(t)))**3))
        for j,(t,u) in enumerate(zip(outer,outer[1:])):
            b=1.177 if j in (10,11) else 1.106
            g.cut([point(t,.93),point(u,.93),point(u,b),point(t,b)],-c-.103,-c+.019,'stone')
        g.emit('剑塔 · 四向券门护壁与楔石',poses[::2],.006)
        g=h.Work()
        X=c*T-.114
        for s in (-1,1):
            for j in range(9):
                g.box(s*X,-c-.034,.59+j*.251,.185,.157,.246,'slab')
        g.emit('剑塔 · 收角包石',poses,.005)
        # 额上斗间仿古拱眼壁。色带只收在各攒间，不遮挡题额与金线。
        g=h.Work()
        for q in (-.68,0,.68):
            x=q*a*T
            b=.73 if q else .99
            g.box(x,-a+.091,seat+.354,b,.083,.709,'teal')
            for s in (-1,1):
                g.box(x,-a+.036,seat+.35+s*.284,b,.041,.046,'beam')
                d._curve(g,[(x+s*b*.418,seat+.35),(x+s*b*.269,seat+.494),
                            (x+s*b*.105,seat+.35),(x+s*b*.269,seat+.206)],-a+.044,.035,.021,'gold',True)
            d._ring(g,x,-a+.032,seat+.35,.115,.115,.041,.028,'gold',16)
        g.emit('剑塔 · 攒间抱璧拱眼壁',poses,.003)
    else:
        # 山门两侧挂落绕出中间的题匾，留出门洞净宽。挂榫进额枋。
        g=h.Work()
        for s in (-1,1):
            X=s*1.287
            g.box(X,-a,rail-.339,.108,.123,.456,'wood')
            g.lathe(X,-a,[(rail-z,r) for z,r in
                    ((.785,.009),(.742,.054),(.69,.083),(.644,.092),(.583,.063),(.559,.099),(.504,.099),(.478,.062))],'bronze',18)
            for t in (0,1):
                points=[]
                for j in range(13):
                    u=j/12
                    points.append((s*(1.284+.99*u),rail-.451-.212*u+.096*sin(pi*u)-t*.083))
                d._curve(g,points,-a-.104,.079,.049,'teal' if t==0 else 'beam')
            for x in (1.41,1.56,1.71,1.86,2.01,2.16):
                u=(x-1.284)/.99
                z=rail-.451-.212*u+.096*sin(pi*u)
                g.box(s*x,-a-.104,(rail-.131+z)/2,.043,.061,rail-.131-z,'wood')
        g.emit('凌云 · 曲线透棂挂落与垂莲',poses,.004)
        g=h.Work()
        for s in (-1,1):
            x=s*1.412
            g.box(x,-c-.011,1.439,.831,.077,1.816,'plank')
            for z in (.561,1.427,2.313):
                g.box(x,-c-.056,z,.903,.106,.091,'wood')
            for dx in h.distribute(-.39,.39,7):
                g.box(x+dx,-c-.069,1.439,.047,.075,1.752,'wood')
            for z in (1.004,1.872):
                d._ring(g,x,-c-.107,z,.343,.343,.067,.042,'teal')
        g.emit('凌云 · 四向入口圆光槛心',poses[::2],.004)

def _stair(frame,scale,levels):
    # 依各层净高分配转数。每级不高于 178 毫米，半径 0.9 处踏宽接近 280 毫米。
    w=h.Work()
    w.lathe(0,0,[(0,.214),(levels[-1]+1.54,.19)],'wood',28)
    a=0
    for lo,hi in zip(levels,levels[1:]):
        count=ceil((hi-lo)*scale/.178)
        rise=(hi-lo)/count
        turn=pi/4*max(8,round(count*.28/(.90*scale*pi/4)))
        step=turn/count
        for j in range(count):
            z=lo+rise*(j+1)
            def polar(r,H,t=0):
                return (r*sin(a+t),-r*cos(a+t),H)
            R=1.27 if j==count-1 else 1.209
            sec=[[polar(.181,H),polar(R,H),polar(R,H,step),polar(.181,H,step)] for H in (z-.088,z)]
            w.loft(sec,'plank',False,h.V(sec[0][1])-h.V(sec[0][0]))
            w.beam(polar(1.133,z-.119),polar(1.133,z+rise-.119,step),.097,.153,'beam')
            w.beam(polar(.331,z+.697),polar(.331,z+rise+.697,step),.055,.055,'wood',10)
            if j%3==0:w.beam(polar(.331,z),polar(.331,z+.698),.059,.059,'post')
            a+=step
    w.emit('内梯 · 独柱旋梯与顺势扶手',[frame],.004,kind='内梯')

def _roof(name,poses,r,inn,e,top,lift,step,a,heavy):
    """八坡裁垄法沿用首檐。每面承檩随举折走，转角向挑头斜撑。"""
    h.roof(name,poses,r*T,r,inn*T,inn,e,top-e,lift,step,ornate=heavy)
    w=h.Work()
    b=a+(r-a)*(.47 if heavy else .33)
    def bearing(u,R):
        t=max(0.,min(1.,(r-R)/(r-inn)))
        z=e+(top-e)*(.235*t+.765*t*t)+lift*abs(u)**3.65*(1-t)**1.72
        return h.V((u*R*T,-R,z-.205*step/.235))
    for u in h.distribute(-1,1,7)[1:]:
        p=bearing(u,b)
        w.beam((p.x,p.y,e-.31),p,.128,.145,'wood')
        w.box(p.x,p.y,p.z-.054,.226,.183,.105,'teal')
        w.beam(bearing(u-1/3,b),p,.151,.137,'beam')
        # 斜撑与挑枋分别从承圈和墙内起头。
        w.beam((u*a*T,-a,e-.65),p,.12,.143,'beam')
        pts=[bearing(u,v) for v in h.distribute(r-.051,inn,7)]
        for p,q in zip(pts,pts[1:]):
            w.beam(p,q,.153 if u==1 else .086,.126,'plank')
    _ring(w,b,e-.309,.166,.155,'teal')
    w.emit(name+' · 转角斜撑与随坡承檩',poses,.004)

def _brick_wall(poses,index,z,c,e,top):
    w=h.Work()
    first=index==0
    # 逐层收细石脚，首层作高券，以上为递减的实砌小券。洞口贯通内外壁。
    f=1-.052*index
    thick=.54*f
    base=z-.09
    sill=z+(.77 if first else .072)
    head=e-(1.14 if first else .61*f)
    b=.662 if first else min(.36*f,(head-sill)*.42)
    spring=head-b
    assert spring>sill, (index,spring,sill)
    for s in (-1,1):
        footprint=[(b,-c),(c*T,-c),((c-thick)*T,-c+thick),(b,-c+thick)]
        if s<0: footprint.reverse()
        w.loft([[(s*x,y,Z) for x,y in footprint] for Z in (base,top)],'wall')
        w.box(s*(b+.065*f),-c-.031*f,(sill+spring)/2,.13*f,.139*f,spring-sill,'slab')
        w.box(s*(b+.072*f),-c-.055*f,spring,.21*f,.19*f,.083*f,'stone')
        if first:
            for j in range(10):
                dt=(spring-sill)/10
                w.box(s*(b+.106),-c-.078,sill+(j+.5)*dt,.192,.15,dt-.008,'stone')
            # 收在八角包石以内的侧壁，配竖向压线、交接石和地袱。
            X=s*(c*T-.29)
            for j in range(12):
                dh=(e-z-.23)/12
                w.box(X,-c-.032,z+.11+(j+.5)*dh,.301,.197,dh-.007,'stone')
            for Z in (sill-.04,spring+.025):
                w.box(s*(b+c*T)/2,-c-.054,Z,c*T-b,.135,.11,'slab')
            for dx in (.544,.668):
                w.box(s*(b+dx),-c-.021,(spring+sill)/2,.056,.075,spring-sill,'slab')
    w.box(0,-c+thick/2,(sill+base)/2,2*b,thick,sill-base,'wall')
    arc=h.distribute(0,pi,21 if first else 13)
    outer=b+.152*f
    def p(t,r):return r*cos(t),spring+r*sin(t)
    for i,(t,u) in enumerate(zip(arc,arc[1:])):
        x,Z=p(t,b); X,Q=p(u,b)
        w.cut([(x,Z),(X,Q),(X,top),(x,top)],-c,-c+thick,'wall')
        k=outer+(.049*f if i in (len(arc)//2-1,len(arc)//2) else 0)
        w.cut([(x,Z),(X,Q),p(u,k),p(t,k)],-c-.111*f,-c+.018,'stone')
    w.box(0,-c+.015,sill,2*b+.491*f,.33*f,.112*f,'stone')
    y=-c+.18*f
    for x in h.distribute(-.86*b,.86*b,9 if first else 5):
        H=spring+(b*b-x*x)**.5-sill
        w.box(x,y,sill+.5*H,.045*f,.075*f,H+.027,'wood')
    for t in ((.09,.21,.78,.9,1.) if first else (.41,1.)):
        w.box(0,y,sill+t*(spring-sill),2*b+.02,.097*f,.063*f,'beam')
    if first:
        d._ring(w,0,y-.045,sill+.50*(spring-sill),b*.81,b*.81,.067,.067,'teal')
        d._ring(w,0,y-.066,sill+.50*(spring-sill),b*.68,b*.68,.059,.038,'bronze')
        for Z,R,D,H,K in [(z+.055,5.08,.96,.29,'stone'),(z+.23,4.95,.79,.092,'slab'),
                          (z+.37,4.76,.49,.204,'stone'),(z+.513,4.71,.436,.091,'slab')]:
            _ring(w,R,Z,D,H,K)
    else:
        _ring(w,c+.049,z-.014,.282*f,.129*f,'slab')
    # 砖石叠涩向外递挑，承托出跳檩和上部屋面，无悬空腰檐。
    for j in range(4):
        depth=(.235+j*.092)*f
        _ring(w,c+.5*depth-.091,e-(.577-.109*j)*f,depth,.112*f,'stone' if j%2==0 else 'slab')
    for x in h.distribute(-.87*c*T,.87*c*T,9 if first else 7):
        for i,k in enumerate(('beam','teal','wood')):
            w.box(x,-c-(.17+i*.081)*f,e-(.52-i*.096)*f,(.126+i*.049)*f,(.61+i*.25)*f,.106*f,k)
    w.emit('须弥座与大券长窗' if first else '密檐 · 叠涩小券与悬挑砖牙',poses,.005)

def _masonry(poses):
    h.gallery_deck(5.507,6.45,poses,.94)
    for i,(z,c,r,e,lift,step) in enumerate(BRICK):
        if i+1<len(BRICK):
            nz,nc=BRICK[i+1][:2]
            inn=nc+.094
            top=nz-.177
            # 楼板跨至砖心外缘，与上下壁厚搭接。暗层只设承圈。
            if i<5:h.gallery_deck(c-.035,nz,poses,.72)
            w=h.Work()
            _ring(w,(c+nc-.32)/2,nz-.166,c-nc+.48,.19,'stone')
            w.emit('密檐 · 过层承圈',poses,.004)
        else:
            inn=.24;top=34.025
        # 墙止于本层坡底。屋面内侧以退台过渡，避免穿透瓦垄。
        wall_top=e+(top-e)*(.235*((r-c)/(r-inn))+.765*((r-c)/(r-inn))**2)-.179
        _brick_wall(poses,i,z,c,e,wall_top)
        if i+1<len(BRICK):
            # 内圈藏入坡内，内侧高于外墙，嵌进楼面。
            core=h.Work()
            _ring(core,c-.51,(nz-.13+wall_top-.14)/2,.353,nz-.13-wall_top+.14,'stone')
            core.emit('密檐 · 坡内砖芯接座',poses,.004)
        _roof('剑塔 · 第%d檐'%(i+2),poses,r,inn,e,top,lift,step,c,True)

def _gallery(poses):
    for i,(z,c,a,r,e,lift,f) in enumerate(LIGHT):
        if i+1<len(LIGHT):
            nz,_,na,*_=LIGHT[i+1]
            nf=LIGHT[i+1][-1]
            inn=na+.28*nf
            top=nz-.29*nf
        else:
            inn=2.19;top=30.91
        h.gallery_deck(a+.32*f,z,poses,f)
        # R02 圆光栏具备端部收口、双横枋和斜接望柱。
        h.parapet(a+.17*f,z,f,poses,False)
        d._balcony(i+2,poses,a,z,f,False)
        for j in (0,1):
            h.wall(c,z,top,f,j==0,poses[(j+i+1)%2::2],False)
        g=h.Work()
        loft=.756*f
        seat=e-.26*f-1.014*loft
        rail=seat-.165*f
        for R,Z,D,H,K in [(a,rail,.295*f,.328*f,'beam'),(a,seat-.023*f,.36*f,.072*f,'teal'),
                           (a+.635*loft,e-.304*f,.161*f,.145*f,'teal'),(a-.63*loft,e-.27*f,.15*f,.154*f,'wood'),
                           (a,rail-.183*f,.235*f,.072*f,'teal'),(a,rail-.145*f,.306*f,.025*f,'gold')]:
            _ring(g,R,Z,D,H,K)
        # 通长穿枋咬进砖芯，柱顶向墙体及邻柱抱厦，后檐一重短柱顶住平座。
        for u in (-.62,0,.62,1.):
            g.beam((u*a*T,-a,rail),(u*c*T,-c+.08,rail),.151*f,.161*f,'beam')
            if i+1<len(LIGHT):
                g.beam((u*na*T,-na,rail),(u*na*T,-na,top),.144*f,.155*f,'wood')
                g.box(u*na*T,-na,top-.041*f,.29*f,.31*f,.156*f,'teal')
        for s in (-1,1):
            X=s*a*T
            g.beam((X,-a,rail-.811*f),(X-s*1.04*f,-a,rail-.134*f),.122*f,.143*f,'wood')
            g.beam((X,-a,rail-.774*f),(s*(a-.78*f)*T,-a+.78*f,rail),.128*f,.149*f,'beam')
            pts=[(X-s*q*f,rail-v*f) for q,v in
                 ((.13,.91),(.23,.89),(.33,.711),(.49,.69),(.61,.49),(.75,.479),(.86,.318),(1.19,.198))]
            d._curve(g,pts,-a-.056*f,.071*f,.064*f,'teal')
            if s==1:
                for Z in (z+.309*f,rail-.864*f):
                    g.lathe(X,-a,[(Z+v*f,r0*f) for v,r0 in [(0,.143),(.016,.161),(.068,.161),(.083,.143)]],'bronze',18)
        for p in poses:
            h.post(p,a*T,-a,z,seat-.018*f,.305*f)
            h.dou(p@h.rz(pi/8),0,-a/cos(pi/8),seat,loft,loft*1.12)
            for x in (-.37*a*T,.37*a*T):
                h.dou(p,x,-a,seat,loft)
            h.fit('bloom',p,(0,-a-.151*f,rail),(2*a*T-.52*f,.011,.217*f),'凌云 · 额枋团花')
            for s in (-1,1):
                h.fit('cloud' if s<0 else 'reverse',p,(s*(a*T-.45*f),-a,seat-.438*f),(.74*f,.16*f,.255*f),'凌云 · 雀替')
        g.emit('凌云 · 朱柱悬廊与双向穿枋',poses,.004)
        _roof('凌云 · 第%d檐'%(i+2),poses,r,inn,e,top,lift,.242-.005*i,a,False)
    # 暗层只承屋盖。围棂可透光，八角束柱承托一圈出挑小斗。
    w=h.Work()
    a=2.065
    for z,b,t,k in [(30.82,.36,.19,'beam'),(30.982,.441,.134,'teal'),(31.106,.296,.122,'wood'),
                    (32.061,.297,.156,'wood'),(32.155,.393,.092,'teal'),(32.457,.593,.171,'beam')]:
        _ring(w,a,z,b,t,k)
    for x in h.distribute(-a*T,a*T,13)[:-1]:
        w.box(x,-a,31.565,.058,.094,1.015,'wood')
    for x in (-a*T,0):
        w.lathe(x,-a,[(31.002,.097),(31.091,.113),(31.201,.092),(32.122,.086)],'wood',16)
        for z,d0,b in ((32.223,.43,.207),(32.31,.64,.423),(32.399,.995,.209)):
            w.box(x,-a-.062,z,b,d0,.096,'teal')
    for x in (-.5*a*T,.5*a*T):
        d._ring(w,x,-a-.068,31.576,.352,.352,.084,.045,'teal')
    w.emit('凌云 · 透棂暗层与宝顶束柱',poses,.004)
    _roof('凌云 · 第六檐',poses,3.62,.206,32.78,36.03,.83,.225,a,False)

def _pearl(frame):
    w=h.Work()
    w.lathe(0,0,[(35.79,.335),(36.08,.414),(36.131,.51),(36.221,.51),(36.339,.34),
                 (36.53,.284),(36.62,.51),(36.74,.61),(36.82,.45),(36.981,.284),
                 (37.06,.244),(37.36,.27),(38.21,.185),(38.664,.168),(39.228,.114),(40.64,.008)],'bronze',36)
    for z,r in ((37.56,.601),(38.718,.359)):
        w.lathe(0,0,[(z+sin(t)*r*1.113,cos(t)*r) for t in h.distribute(-1.412,1.412,18)],'gold',40)
    for z,r in ((36.21,.523),(36.745,.627),(38.224,.323),(39.124,.203)):
        w.lathe(0,0,[(z+t,r*b) for t,b in ((-.066,.75),(-.029,1),(.029,1),(.081,.67))],'gold',32)
    w.emit('凌云 · 承露盘与双珠宝顶',[frame],kind='塔刹')

def refine(code):
    code=str(code).zfill(3)
    assert code in DESIGN
    h.imports()
    scene=bpy.context.scene
    root,=[o for o in scene.objects if o.get('R01')==code]
    assert root.get('塔坊深化版本')=='R02' and not root.get('双塔异构版本')
    obs=[o for o in scene.objects if o.parent==root and o.type=='MESH']
    _stock(code,obs)
    def keep(o):
        if o.get('R01_门塔') in ('移装','原题匾'):return True
        if o.get('R02_塔坊'):
            return o.get('R02_塔坊').startswith(('台明 · ','廊柱 · 第1层','翼角 · 第1层','塔身 · 第1层'))
        return any(g.name.startswith(('第1层 · ','第1檐 · ')) for g in o.users_collection)
    removed=[o for o in obs if not keep(o)]
    kept=[o for o in obs if keep(o)]
    assert sum(o.get('R01_门塔')=='屋面' for o in kept)==8
    assert sum(o.get('柱段')==2 for o in kept)==8
    assert any(o.get('题字') for o in kept)
    old=[g for g in scene.collection.children if g.name.startswith(('第','塔内及塔刹'))]
    bpy.data.batch_remove(ids=removed)
    for g in old:
        if not len(g.objects) and not len(g.children):bpy.data.collections.remove(g)
    h.GROUP=bpy.data.collections.new(code+' · R03 '+('叠涩密檐' if code=='015' else '悬廊楼阁'))
    scene.collection.children.link(h.GROUP)
    d._root=root
    grand=code=='015'
    ground,s=(1.28,1.48) if grand else (1.04,1.2)
    frame=h.tr(0,0,ground)@h.sc(s)
    poses=[frame@h.rz(j*pi/4) for j in range(8)]
    _porch(poses,grand)
    before=h.LEVEL,h.EAVE,h.EDGE
    try:
        if grand:
            _masonry(poses)
            h.LEVEL=(0,)+tuple(m[0] for m in BRICK[:6])
            h.EAVE=(3.90,)+tuple(m[3] for m in BRICK)
            h.EDGE=(7.52,)+tuple(m[2] for m in BRICK)
            h.spire(frame,True,BRICK[-1][4])
        else:
            _gallery(poses)
            h.LEVEL=(0,)+tuple(m[0] for m in LIGHT)
            _pearl(frame)
        fil=tuple(h.LEVEL)
        _stair(frame,s,fil)
    finally:
        h.LEVEL,h.EAVE,h.EDGE=before
    things=list(h.GROUP.objects)
    for o in things:
        o.parent=root
        o['R03_双塔']=code
        if o.get('R01_门塔')=='内梯':o.name='内梯 · %d段回转梯与扶手'%(len(fil)-1)
    root['设计']=DESIGN[code]
    root['双塔异构版本']='R03'
    bpy.context.view_layer.update()
    roofs=sum(o.get('R01_门塔')=='屋面' for o in things)+8
    assert roofs==(72 if grand else 48),roofs
    return dict(design=DESIGN[code],eaves=roofs//8,faces_per_storey=8,levels_m=[round(ground+s*t,3) for t in fil],
                preserved=len(kept),removed=len(removed),instances=len(things),unique=len({o.data for o in things}),
                newFaces=sum(len(o.data.polygons) for o in things),
                newUniqueFaces=sum(len(m.polygons) for m in {o.data for o in things}))
