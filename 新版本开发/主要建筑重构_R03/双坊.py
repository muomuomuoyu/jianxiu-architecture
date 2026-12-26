"""双坊 R03。输入为打开的 R02 单体，不读写 blend，不创建灯光和相机。"""
from math import sin, cos, pi
import bpy
import 塔坊深化 as t
import 门塔 as h


def _arch(x, spring, inner, outer, stop, count):
    """分块券石跨到两侧叠砌的拱脚。券首线脚正背各一套。"""
    y = -.32
    w = h.Work()
    def p(a,r):
        return x+r*cos(a),spring+r*sin(a)
    for i in range(count):
        key = i == count//2
        a,b = pi*i/count+.004/inner,pi*(i+1)/count-.004/inner
        angle = h.distribute(a,b,6)
        face = [p(j,inner-(.08 if key else 0)) for j in angle]
        face += [p(j,outer) for j in reversed(angle)]
        d = .585 if key else .499+.005*cos(i*4)
        w.cut(face,y-d,y+d,'relief' if key else 'body')
        for s in (-1,1):
            for r,k in [(inner+.058,'relief'),(outer-.061,'relief')]:
                t._curve(w,[p(j,r) for j in angle],y+s*(d+.009),.065,.077,k)
            if key:
                z=spring+(inner+outer)/2-.024
                t._ring(w,x,y+s*(d+.03),z,.134,.139,.092,.041,'dark')
                t._pearl(w,x,y+s*(d+.053),z,.075,.103,'body')
    for s in (-1,1):
        cx=x+s*(inner+stop)/2
        width=stop-inner
        # 左右贴柱避开原柱联，短础落在台面上。
        for top,bot,b,d,k in [(1.26,.8,.153,1.51,'dark'),(1.38,1.26,.11,1.44,'relief'),
                              (1.67,1.38,.053,1.23,'body'),(1.76,1.67,.074,1.32,'relief'),
                              (spring-.25,spring-.47,.04,1.21,'body'),
                              (spring-.163,spring-.25,.109,1.36,'relief'),
                              (spring,spring-.163,.163,1.48,'body')]:
            w.box(cx,y,(bot+top)/2,width+b,d,top-bot,k)
        n=round((spring-2.23)/.78)
        dz=(spring-2.23)/n
        for i in range(n):
            w.box(cx,y,1.76+(i+.5)*dz,width,1.102,dz-.007,'body')
        for sy in (-1,1):
            h.cartouche(w,cx,y+sy*.551,(spring+1.29)/2,width-.19,spring-2.53,'relief',.077,.058)
        # 透雕拱肩用相切的石环衔接券背与原石额，保留中央透空。
        for f in (.32,.468,.674):
            r=outer*f*f/4
            t._ring(w,x+s*outer*f,y,spring+outer-r,r,r,.403,.072 if inner>3 else .05,'relief',32)
            if f>.6:
                t._ring(w,x+s*outer*f,y,spring+outer-r,r*.48,r*.48,.341,.063,'body')
                w.box(x+s*outer*f,y,spring+outer-r,.073,.291,2*r,'body')
    return w


def _stone():
    # 既有上额底标高 12.663 / 11.404。小券做成一件，东西共用。
    _arch(0,7.408,4.59,5.255,5.50,31).emit('石门 · 明间分券与锁口石',[h.tr()],.009)
    _arch(0,8.837,2.067,2.567,2.786,21).emit('石门 · 梢间分券与锁口石',[h.tr(x) for x in (-9.108,9.108)],.008)
    # 台缘原栏位置随台面外移，原狮、抱鼓、题额和柱联均不改动。
    moved=0
    for o in bpy.context.scene.objects:
        if o.get('R02_塔坊') in ('石坊 · 两翼平栏与望柱','石坊 · 台缘转角矮栏'):
            o.location.x += 2.56 if o.location.x>0 else -2.56
            moved+=1
    assert moved==6,moved
    deck=h.Work()
    deck.box(17.33,.42,.324,2.56,7.88,.648,'body')
    deck.box(17.36,.42,.683,2.56,7.88,.083,'relief')
    for i in range(4):
        for j in range(2):
            deck.box(16.69+1.28*j,-2.535+i*1.97,.76,1.269,1.959,.08,'paving')
    for i in range(5):
        d=.16*(i+1)
        for j in range(2):
            deck.box(16.69+1.28*j,-5.05+i*.34,d/2,1.272,.337,d,'paving')
    deck.v += [(-x,y,z) for x,y,z in deck.v]
    offset=len(deck.v)//2
    deck.faces += [tuple(offset+i for i in reversed(f)) for f in deck.faces]
    deck.smooth*=2
    deck.tags*=2
    deck.emit('石门 · 两翼续台与五踏',[h.tr()],.008)
    # 翼墙掏圆洞，面片在圆洞外围放射拼接。叠涩压顶随墙身收分。
    w=h.Work()
    y=-.2236
    x,z,a=14.661,4.206,1.776
    for height,mid,length,d,k in [(.41,1.005,3.98,1.71,'dark'),(.15,1.285,3.98,1.60,'relief'),
                                  (.927,1.825,3.933,1.28,'body'),(.163,2.367,3.984,1.53,'relief')]:
        w.box(x,y,mid,length,d,height,k)
    n=48
    for l,r in [(12.699,x-a),(x+a,16.58)]:
        w.box((l+r)/2,y,z,r-l,1.022,2*a,'body')
    for i in range(n):
        def arc(j,r):
            u,v=cos(j*pi*2/n),sin(j*pi*2/n)
            R=r or a/max(abs(u),abs(v))
            return x+R*u,z+R*v
        w.cut([arc(i,1.23),arc(i+1,1.23),arc(i+1,0),arc(i,0)],y-.511,y+.511,'body')
    for side in (-1,1):
        for r,d,key in [(1.243,.135,'relief'),(1.437,.098,'dark'),(1.534,.066,'relief')]:
            t._ring(w,x,y+.51*side,z,r,r,.179,d,key,n)
    for r in (.887,.201):t._ring(w,x,y,z,r,r,.271,.118,'relief',40)
    for i in range(8):
        u=i*pi/4
        def spoke(r,k=0):return x+r*cos(u+k),z+r*sin(u+k)
        t._curve(w,[spoke(.19),spoke(.608,-.28),spoke(.89),spoke(.608,.28)],y,.185,.073,'relief',True)
        t._curve(w,[spoke(.86),spoke(1.23)],y,.247,.09,'relief')
    outline=[(12.692,8.83),(13.26,8.30),(14.16,7.65),(15.07,7.18),(15.9,6.913),(16.65,6.824)]
    w.cut([(12.692,z+a),(16.65,z+a)]+outline[::-1],y-.508,y+.508,'body')
    for dy,d,th,key in [(.023,1.299,.18,'relief'),(.204,1.52,.194,'body'),(.338,1.61,.083,'dark')]:
        t._curve(w,[(xx,q+dy) for xx,q in outline],y,d,th,key)
    for side in (-1,1):
        yy=y+.51*side
        t._curve(w,[(xx,q-.284) for xx,q in outline],yy,.163,.093,'relief')
        w.box(x,yy,6.07,3.56,.156,.127,'relief')
    # 端阙束腰、出檐石、宝珠。
    px=17.058
    for lo,hi,b,d,key in [(.80,1.37,1.56,2.06,'dark'),(1.37,1.54,1.48,1.92,'relief'),
                         (1.54,1.95,1.24,1.60,'body'),(1.95,2.11,1.36,1.82,'relief'),
                         (2.11,7.09,1.04,1.47,'body'),(7.09,7.25,1.26,1.665,'relief'),
                         (7.25,7.42,1.48,1.84,'body'),(7.42,7.53,1.67,1.98,'dark')]:
        w.box(px,y,(lo+hi)/2,b,d,hi-lo,key)
    for side in (-1,1):
        yy=y+side*.738
        h.cartouche(w,px,yy,4.56,.712,4.383,'relief',.084,.07)
        for q in (3.17,4.56,5.95):
            t._curve(w,[(px-.264,q),(px,q+.577),(px+.264,q),(px,q-.577)],yy,.113,.065,'relief',True)
            t._pearl(w,px,yy,q,.114,.174,'relief')
    w.lathe(px,y,[(7.53,.61),(7.68,.5),(7.81,.33),(7.88,.382),(8.03,.473),(8.168,.446),
                   (8.34,.308),(8.42,.156),(8.606,.061),(8.682,.022)],'relief',24)
    w.emit('石门 · 圆光翼墙与双阙',[h.tr(),h.tr(0,2*y)@h.rz(pi)],.009)
    return dict(movedRails=moved,archWidths=[4.134,9.18,4.134],archStones=[21,31,21])


def _roof_stock():
    """从当前明楼读取既有瓦当、滴水和材质。每次重置缓存，不跨文件沿用 ID。"""
    col,=[c for c in bpy.data.collections if c.name.startswith('明楼 · 封檐、戗脊与吻兽')]
    roof=list(col.objects)
    assert all(o.type=='MESH' for o in roof)
    for name,slots in [('分垄筒板瓦',('tile','tube')),('封檐角梁与飞椽',('eave','gold','plank','wood')),
                       ('垂脊与檐铎',('trim','ridgeTube','bronze','gold'))]:
        src=next(o for o in roof if o.name.startswith('明楼 · '+name))
        assert len(src.data.materials)==len(slots)
        h.MAT.update(zip(slots,src.data.materials))
    h.STOCK={}
    for k,label in [('ridge','花心瓦当'),('drop','叶瓣滴水')]:
        def distance(pair):
            _,b=pair
            return abs(b[0]+b[3])+abs(b[1]+b[4]+3.8)
        o,b=min(((o,h.bounds([o])) for o in roof if o.name.startswith(label)),key=distance)
        assert abs(b[0]+b[3])<.31 and b[4]<-1.7,b
        h.STOCK[h.PARTS[k]]=dict(box=b,data=o.data,matrix=o.matrix_world.copy())
    return roof


def _lantern():
    """下檐内侧的围檩、两坡之间的透空花窗及上层短柱和挑栱。"""
    w=h.Work()
    for x in h.distribute(-3.23,3.23,7):
        w.box(x,0,8.205,.211,3.74,.178,'beam')
        for s in (-1,1):
            w.beam((x,s*1.135,7.994),(x,s*1.952,8.112),.116,.132,'teal')
            y=.89*s
            w.lathe(x,y,[(8.17,.126),(8.335,.129),(9.782,.113),(9.871,.124)],'wood',20)
            w.lathe(x,y,[(9.164,.137),(9.203,.138),(9.21,.121)],'bronze',20)
            for z,b,d,a,k in [(9.871,.253,.239,.107,'teal'),(9.947,.423,.286,.093,'beam'),
                              (10.02,.512,.637,.086,'teal'),(10.103,.643,.277,.098,'beam')]:
                w.box(x,y+s*(.134 if z>=10 else 0),z,b,d,a,k)
            for q in (-1,1):
                w.beam((x+q*.087,y,9.875),(x+q*.379,y,10.122),.094,.083,'teal')
        w.box(x,0,10.074,.167,2.658,.147,'beam')
    for s in (-1,1):
        for z,y,b,d,a,k in [(8.082,1.763,7.493,.158,.147,'plank'),(8.908,1.031,6.91,.198,.303,'beam'),
                            (9.119,.969,6.89,.208,.147,'teal'),(9.205,.994,6.693,.176,.047,'gold'),
                            (9.789,.939,6.714,.212,.143,'beam'),(10.192,1.192,7.272,.213,.177,'beam')]:
            w.box(0,s*y,z,b,d,a,k)
        for z,b,d,a,k in [(8.886,.305,2.116,.39,'beam'),(9.135,.24,2.06,.144,'teal'),
                          (9.788,.211,2.088,.143,'beam'),(10.201,.24,2.543,.184,'beam')]:
            w.box(3.276*s,0,z,b,d,a,k)
        w.box(3.94*s,0,8.081,.225,2.718,.145,'beam')
        w.box(3.942*s,0,8.394,.163,2.721,.143,'plank')
        for y in (-1.145,0.,1.145):
            w.box(3.94*s,y,8.257,.155,.174,.293,'wood')
            w.beam((3.302*s,y,8.801),(3.948*s,y,8.375),.145,.147,'plank')
        for y in (-1.145,1.145):
            w.box(3.788*s,y,8.011,.651,.194,.16,'teal')
            w.beam((3.363*s,y,7.924),(4.46*s,y,8.208),.124,.126,'beam')
    w.emit('重楼 · 抬梁、举架与上檐短栱',[h.tr()],.005)
    for n,r,label,poses in [(6,3.23,'南北',[h.tr(0,-.927),h.tr(0,.927)@h.rz(pi)]),
                            (2,.89,'东西',[h.tr(3.243)@h.rz(pi/2),h.tr(-3.243)@h.rz(-pi/2)])]:
        w=h.Work()
        for i in range(n):
            x=-r+(i+.5)*2*r/n
            a=r/n-.082
            for side in (-1,1):
                w.box(x+side*a,0,9.469,.048,.118,.518,'wood')
                w.box(x,0,9.469+side*.226,2*a,.105,.052,'beam')
                w.box(x+side*a*.657,0,9.469,.047,.088,.412,'teal')
            t._curve(w,[(x+a*.64,9.469),(x,9.673),(x-a*.64,9.469),(x,9.265)],0,.084,.041,'teal',True)
            t._ring(w,x,0,9.469,.105,.105,.083,.031,'gold',20)
            w.box(x,0,9.469,.035,.077,.415,'beam')
        w.emit('重楼 · '+label+'透空绦环板',poses,.003)


def _walls():
    """两侧门塾短墙向前后伸展。墙身留洞，檐下中段以直棂分隔。"""
    wall=h.Work()
    for z,b,d,a,k in [(.055,5.044,1.138,.11,'slab'),(.213,4.809,.898,.233,'stone'),
                      (.365,4.72,.778,.104,'slab'),(1.014,4.455,.531,1.217,'stone'),
                      (1.686,4.488,.603,.137,'slab'),(3.588,4.461,.534,.51,'stone'),
                      (3.914,4.688,.632,.149,'beam'),(4.022,4.725,.661,.086,'teal')]:
        wall.box(0,0,z,b,d,a,k)
    for s in (-1,1):
        wall.box(s*1.825,0,2.528,.867,.535,1.66,'stone')
        x=s*2.186
        for z,d,a,k in [(.524,.706,.254,'slab'),(2.209,.448,3.177,'wood'),(3.809,.54,.129,'teal'),
                        (3.922,.671,.142,'beam'),(4.067,.772,.167,'teal')]:
            wall.box(x,0,z,d,d,a,k)
        for z in (.735,3.625):wall.box(x,0,z,.473,.473,.064,'bronze')
        wall.box(1.327*s,0,2.546,.167,.374,1.684,'beam')
        wall.box(0,0,2.546+s*.734,2.75,.39,.148,'beam')
        wall.box(0,0,2.546+s*.483,2.597,.139,.081,'teal')
        for sy in (-1,1):
            h.cartouche(wall,x,.232*sy,2.152,.305,2.433,'beam',.053,.035)
            wall.box(0,.303*sy,3.894,4.538,.052,.044,'gold')
    for x in h.distribute(-1.133,1.133,11):
        wall.box(x,0,2.546,.061,.16,1.37,'wood')
    for x in h.distribute(-.9064,.9064,3):
        t._curve(wall,[(x-.38,2.546),(x,2.999),(x+.38,2.546),(x,2.093)],0,.186,.064,'teal',True)
        t._ring(wall,x,0,2.546,.18,.18,.184,.042,'teal')
    mounts=[h.tr(s*8.076)@h.rz(s*pi/2) for s in (-1,1)]
    for s in (-1,1):
        wall.box(0,s*.389,4.122,4.71,.155,.14,'beam')
        for u in (-1,1):
            wall.beam((2.178*u,s*.182,3.651),(2.178*u,s*.445,4.092),.123,.133,'beam')
    wall.box(0,0,4.53,4.301,.142,.263,'plank')
    wall.box(0,0,4.685,4.312,.188,.19,'trim')
    wall.beam((-2.238,0,4.79),(2.238,0,4.79),.158,.158,'tube',14)
    wall.emit('门塾 · 石裙、直棂窗和端柱',mounts,.006)
    h.roof('门塾披檐',[m@h.rz(a) for m in mounts for a in (0,pi)],2.806,.703,2.103,0,4.236,.411,.113,.179,True)
    h.roof('门塾山面',[m@h.rz(a)@h.tr(0,-2.103) for m in mounts for a in (pi/2,-pi/2)],.703,.703,.002,0,4.236,.411,.113,.179,True)
    link=h.Work()
    for s in (-1,1):
        for z in (.184,3.889):
            link.box(7.553*s,0,z,.602,.427,.199,'slab' if z<1 else 'beam')
        link.beam((7.177*s,0,3.404),(7.836*s,0,3.904),.15,.167,'teal')
    link.emit('门塾 · 梢柱入墙联络枋',[h.tr()],.005)


def _wood():
    roof=_roof_stock()
    # 保持各原瓦头、角梁及鱼吻间的装配，只改变顶层整体的高度。
    for o in roof:o.location.z+=1.99
    _lantern()
    poses=[h.rz(0),h.rz(pi)]
    h.roof('明楼下檐',poses,5.076,2.432,3.417,1.038,8.204,.826,.401,.214,True,True)
    h.roof('明楼下檐山面',[h.rz(a) for a in (pi/2,-pi/2)],2.432,5.076,1.038,3.417,8.204,.826,.401,.214,True,True)
    _walls()
    return dict(raisedRoofParts=len(roof),lift=1.99,lowerEave=8.204,upperEave=10.195)


def refine(code):
    code=str(code).zfill(3)
    design={'017':'保留五楼四柱，三跨改用分块券石与叠砌拱脚。两侧续接五级石阶，圆光翼墙顺坡落至双阙。',
            '018':'明楼改作重檐，短柱、抬梁和透空花窗托起上檐，梢间两翼接带直棂窗的短墙与披檐。'}[code]
    h.imports()
    scene=bpy.context.scene
    root,=[o for o in scene.objects if o.get('R01')==code]
    assert root.get('塔坊深化版本')=='R02' and not root.get('双坊深化版本')
    h.MAT=t._mats(code)
    h.GROUP=bpy.data.collections.new(code+' · R03 '+('分券石阙' if code=='017' else '重楼门塾'))
    scene.collection.children.link(h.GROUP)
    changes=(_stone if code=='017' else _wood)()
    obs=list(h.GROUP.objects)
    for o in obs:
        o.parent=root
        o['R03_双坊']=code
        if o.get('R01_门塔')=='屋面':o['R01_门塔']='R03 · 新增披檐'
    root['双坊深化版本']='R03'
    root['设计']=root.get('设计','')+design
    bpy.context.view_layer.update()
    meshes={o.data for o in obs}
    return dict(design=design,instances=len(obs),unique=len(meshes),newFaces=sum(len(o.data.polygons) for o in obs),
                newUniqueFaces=sum(len(m.polygons) for m in meshes),**changes)
