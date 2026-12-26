"""R02 塔坊深化。输入为已打开的 R01 单体，输出由生产脚本负责。"""
from math import cos,sin,pi,hypot,ceil
import bpy
import 门塔 as h

def _mats(code):
    if code=='017':
        return {k:next(m for m in bpy.data.materials if m.name.startswith('017石_'+k)) for k in ('dark','body','relief','paving')}
    active=[m for m in bpy.data.materials if m.users]
    def pick(*words):
        for t in words:
            for m in active:
                if t in m.name:return m
        raise RuntimeError(('原件缺材质',words))
    return dict(wood=pick('旧朱柱漆','朱柱','柱漆','退朱'),beam=pick('退朱顺纹','退朱','栗壳木'),
        teal=pick('青黛栱木','青黛'),slab=pick('方石地衣','磨石线脚','覆盆'),
        stone=pick('磨石线脚','方石地衣','覆盆'),bronze=pick('熟铜','旧金包边'),
        gold=pick('旧金包边','沥粉','熟铜'),plank=pick('栗壳木','退朱顺纹'))

def _emit(w,name,poses,bevel=.004):
    """相同构件共享一个网格。原轴没有偏移，所有新增件随整栋移动。"""
    if not w.faces:return
    m=w.mesh(name)
    for p in poses:
        o=h.obj(m,name,p,'塔坊深化 · '+name.split(' · ')[0])
        o.parent=_root
        o['R02_塔坊']=name
        if bevel:
            b=o.modifiers.new('收棱','BEVEL')
            b.width=bevel; b.segments=2; b.limit_method='ANGLE'
            b.angle_limit=.49; b.harden_normals=True
            o.modifiers.new('保留面法线','WEIGHTED_NORMAL').keep_sharp=True

def _curve(w,xz,y,d,t,key,closed=False):
    """沿 XZ 曲线扫掠，斜接处共用断面。首尾可封闭成环。"""
    pts=[]
    for i,(x,z) in enumerate(xz):
        prev=xz[i-1] if i or closed else (x,z)
        nxt=xz[(i+1)%len(xz)] if i+1<len(xz) or closed else (x,z)
        v=h.V((x-prev[0],z-prev[1])).normalized() if prev!=(x,z) else None
        u=h.V((nxt[0]-x,nxt[1]-z)).normalized() if nxt!=(x,z) else v
        if v is None:v=u
        a=(v+u).normalized()
        r=t*.5/max(.60,max(a.dot(v),a.dot(u)))
        pts.extend([(x-a.y*r*s,y+d*.5*q,z+a.x*r*s) for q,s in ((-1,-1),(1,-1),(1,1),(-1,1))])
    end=len(pts)
    faces=[]
    for j in range(0,end if closed else end-4,4):
        for k in range(4):
            a=j+k;b=j+(k+1)%4
            faces.append((a,b,(b+4)%end,(a+4)%end))
    if not closed:faces.extend([(3,2,1,0),tuple(range(end-4,end))])
    w.add(pts,faces,key)

def _ring(w,x,y,z,rx,rz,d,t,key,n=24):
    _curve(w,[(x+rx*cos(a*2*pi/n),z+rz*sin(a*2*pi/n)) for a in range(n)],y,d,t,key,True)

def _pearl(w,x,y,z,r,depth,key):
    w.beam((x,y-.5*depth,z),(x,y+.5*depth,z),2*r,2*r,key,12)

def _stone_post(w,x,y,u):
    body,relief=('body','relief') if 'body' in h.MAT else ('stone','slab')
    for z,b,t in ((.086,.335,.172),(.203,.284,.068),(.59,.208,.72),(.934,.246,.065),(.996,.272,.059)):
        w.box(x,y,z*u,b*u,b*u,t*u,body)
    w.lathe(x,y,[(a*u,r*u) for a,r in [(1.025,.113),(1.057,.128),(1.091,.084),(1.138,.108),(1.191,.094),(1.223,.049),(1.272,.013)]],relief,12)

def _stone_bay(w,l,r,y,u,style):
    # 望柱的上、下枋与栏板分件，比例随台基调整。
    body,relief=('body','relief') if 'body' in h.MAT else ('stone','slab')
    center=(l+r)/2;gap=r-l
    for z,d,t,key in ((.075,.231,.15,body),(.18,.16,.087,relief),(.764,.147,.089,body),(.874,.182,.129,body),(.95,.191,.035,relief)):
        w.box(center,y,z*u,gap-.142*u,d*u,t*u,key)
    count=max(1,round(gap/(.68*u)))
    bay=(gap-.207*u)/count
    for j in range(count):
        x=center+bay*(j+.5-.5*count)
        if j: w.box(x-bay*.5,y,.47*u,.091*u,.124*u,.534*u,body)
        if style=='方':
            a=bay*.34
            _curve(w,[(x-a,.473*u),(x,.715*u),(x+a,.473*u),(x,.224*u)],y,.098*u,.069*u,relief,True)
            w.box(x,y,.468*u,.057*u,.072*u,.514*u,body)
        else:
            _ring(w,x,y,.47*u,.331*bay,.238*u,.104*u,.065*u,relief,20)
            w.box(x,y,.47*u,.056*u,.074*u,.505*u,body)
        if style=='玉':
            for s in (-1,1):
                w.box(x+bay*.32*s,y,.47*u,.051*u,.075*u,.512*u,body)

def _tower_base(poses,s,grand):
    pieces=[o for o in bpy.context.scene.objects if o.get('R01_门塔')=='移装']
    b=h.bounds([o for o in pieces if '踏道' not in o.name])
    # 原台八角包络，退 0.30 米。首层保留南北两段通口和东、西侧登临余地。
    radius=(min(-b[0],b[3],-b[1],b[4])-.30)/s
    if not 6.45<radius<8.1:radius=7.20
    step=[o for o in pieces if '踏道' in o.name]
    approach=1.38
    if step:
        bb=h.bounds(step)
        approach=max(approach,min(2.0,max(abs(bb[0]),bb[3])/s+.17))
    end=radius*h.T
    u=(.99 if grand else .9)/s
    for idx,closed in enumerate((True,False)):
        w=h.Work()
        if closed:
            n=4 if grand else 5
            points=h.distribute(-end,end,n+1)
            for x in points[:-1]:_stone_post(w,x,-radius,u)
            for l,r in zip(points,points[1:]):_stone_bay(w,l,r,-radius,u,'方' if grand else '圆')
        else:
            _stone_post(w,-end,-radius,u)
            for sign in (-1,1):
                _stone_post(w,sign*approach,-radius,u)
                l,r=sorted((sign*approach,sign*end))
                _stone_bay(w,l,r,-radius,u,'方' if grand else '圆')
        _emit(w,'台明 · '+('斜面石勾栏' if closed else '四向分口与收头'),poses[1-idx::2],.006)
    _root['台边进出净宽_m']=round(s*(2*approach-.335*u),3)

def _balcony(i,poses,a,z,f,grand):
    # 替换 R01 直线栏，不与旧栏重叠。上层寻杖和望柱用交接料，避免各面转角叠柱。
    rows=[o for o in bpy.context.scene.objects if o.name.startswith('寻杖 · 棂心与望柱') and any(c.name.startswith('第%d层'%i) for c in o.users_collection)]
    if not rows:
        rows=[o for o in bpy.context.scene.objects if o.name.startswith('寻杖 · 棂心与望柱') and abs(min(v.co.z for v in o.data.vertices)-z)<.008]
    if len(rows)!=8:raise ValueError(('平座栏段复核',i,len(rows)))
    w=h.Work()
    u=a+.17*f; y=-u;half=u*h.T
    H=(.93 if grand else .89)*(.69+.31*f)
    for z0,d,t,k in [( .063,.16,.126,'beam'),(.161,.131,.079,'teal'),(.723,.109,.066,'teal'),(.79,.114,.064,'wood'),(.984,.137,.103,'wood')]:
        w.box(0,y,z+z0*H,2*half,d*f,t*f,k)
    if grand:
        w.box(0,y-.062*f,z+.159*H,2*half,.015*f,.022*f,'gold')
    count=3 if grand else 4
    L=2*half/count
    for j in range(count):
        x=-half+L*j; c=x+L*.5
        w.box(x,y,z+.545*H,.126*f,.126*f,H*1.09,'wood')
        for q,b,m,k in [(.102,.171,.09,'beam'),(.765,.164,.083,'teal'),(1.055,.16,.071,'beam')]:
            w.box(x,y,z+q*H,b*f,b*f,m*f,k)
        w.lathe(x,y,[(z+t*H,r*f) for t,r in [(1.08,.071),(1.115,.078),(1.15,.048),(1.18,.052),(1.24,.012)]],'bronze' if grand else 'wood',10)
        for t in (-1,1):
            w.box(c+L*.321*t,y,z+.455*H,.049*f,.064*f,.527*H,'wood')
            w.box(c+L*.25*t,y,z+.875*H,.057*f,.077*f,.156*H,'wood')
        if grand:
            _curve(w,[(c-L*.316,z+.45*H),(c,z+.70*H),(c+L*.316,z+.45*H),(c,z+.197*H)],y,.066*f,.052*f,'beam',True)
            w.box(c,y,z+.45*H,.047*f,.062*f,.49*H,'teal')
            _ring(w,c,y-.011*f,z+.45*H,.104*L,.118*H,.057*f,.031*f,'gold',12)
            _pearl(w,c,y-.034*f,z+.45*H,.046*f,.034*f,'gold')
        else:
            for q in (-.175,.175):w.box(c+L*q,y,z+.45*H,.034*f,.043*f,.51*H,'beam')
            _ring(w,c,y,z+.45*H,.168*L,.243*H,.058*f,.036*f,'teal',16)
    name='第%d层 · '%i+('菱心抱璧朱栏' if grand else '圆光细棂阑槛')
    data=w.mesh(name)
    for o in rows:
        o.data=data;o.name=name;o['R02_塔坊']=name
    # 封边望板和外挑木托头咬进平座出沿。
    rim=h.Work()
    r=a+.32*f
    for drop,dep,ht,key in ((.118,.076,.073,'teal'),(.153,.088,.018,'gold' if grand else 'beam'),(.234,.061,.101,'wood')):
        rim.box(0,-r+.003*f,z-drop*f,2*r*h.T,dep*f,ht*f,key)
    for x in h.distribute(-.86*r*h.T,.86*r*h.T,7 if grand else 5):
        rim.box(x,-r+.078*f,z-.216*f,.111*f,.294*f,.168*f,'beam')
        rim.box(x,-r-.07*f,z-.205*f,.155*f,.063*f,.12*f,'teal')
    _emit(rim,'平座 · 第%d层挑檐方与托头'%i,poses,.004)

def _tower_details(grand):
    s=1.48 if grand else 1.20
    ground=1.28 if grand else 1.04
    frame=h.tr(0,0,ground)@h.sc(s)
    poses=[frame@h.rz(j*pi/4) for j in range(8)]
    _tower_base(poses,s,grand)
    for i,(z,e,r,c,dist) in enumerate(zip(h.LEVEL,h.EAVE,h.EDGE,h.BODY,(1.30,1.12,1.08,1.03,.98,.92,.86))):
        f=1-.065*i; a=c+dist*(1 if grand else .955)
        loft=(.84 if grand else .72)*f
        seat=e-.26*f-loft*1.014; rail=seat-.165*f; half=a*h.T
        lift=(.77-.033*i)*(1 if grand else 1.24)
        if i:_balcony(i+1,poses,a,z,f,grand)
        w=h.Work()
        # 每攒沿角柱向上挑至翼角下皮，座头距垂脊中心约半檩宽。
        A=a/cos(pi/8);R=r/cos(pi/8)
        out=A+.57*loft
        end=R-.121*f
        z1=e-.30*f
        z2=e+lift-.23*f
        w.beam((0,-out,z1),(0,-end,z2),.155*f,.165*f,'beam')
        w.beam((0,-out,z1-.069*f),(0,-end,z2-.069*f),.185*f,.049*f,'teal')
        w.beam((0,-A,seat+.16*f),(0,-(out*.44+end*.56),.44*z1+.56*z2),.141*f,.129*f,'wood')
        w.box(0,-out,z1-.015*f,.18*f,.168*f,.208*f,'teal')
        _emit(w,'翼角 · 第%d层托木与斜挑'% (i+1),[p@h.rz(pi/8) for p in poses],.005)
        # 额边嵌线。明面首层给原题额让位，梁底透空撑随檐柱收分。
        w=h.Work()
        for q in (-1,1):
            for d,t,b in ((.162,.019,.016),(.148,.032,.029)):
                w.box(0,q*d*f,rail-.128*f,2*half,b*f,t*f,'gold' if d>.15 else 'teal')
            X=q*(half-.133*f)
            w.box(X,0,seat-.462*f,.17*f,.222*f,.43*f,'wood')
            w.box(X,0,seat-.687*f,.222*f,.238*f,.088*f,'teal')
            path=[(.165,.701),(.273,.686),(.308,.591),(.465,.542),(.53,.441),(.714,.426),(.781,.349),(.977,.314)]
            _curve(w,[(q*(half-u*f),seat-v*f) for u,v in path],-.102*f,.088*f,.065*f,'teal')
            _pearl(w,q*(half-.34*f),-.104*f,seat-.470*f,.05*f,.074*f,'bronze')
            if i==0 and q>0:
                # 每一对相邻立面共用角柱，只在顺时针一侧安装柱箍。
                x=q*half
                for d0 in (.236,.495,seat-.746):
                    w.lathe(x,0,[(d0+u,v) for u,v in ((0,.156),(.014,.179),(.065,.179),(.081,.156))],'bronze',24)
        _emit(w,'廊柱 · 第%d层柱头披肩与雀替线脚'%(i+1),[p@h.tr(0,-a) for p in poses],.003)
        # 下三层用券砖外圈与窗槛压条，二层以上外券随净空收短。
        for opened in (True,False):
            w=h.Work()
            width=(.77 if opened else .63)*(.50+.50*f)
            top=h.LEVEL[i+1]-.31*(f-.065) if i<6 else 31.28
            head=min(top-.32*f,z+2.6*(.45+.55*f))
            spring=head-(.87*width if opened else 0)
            for sign in (-1,1):
                x=sign*(width+.117*f)
                if opened:
                    w.box(x,-c-.045*f,(z+spring)/2,.083*f,.098*f,spring-z,'slab')
                    w.box(x,-c-.053*f,spring-.03*f,.19*f,.144*f,.078*f,'stone')
                else:
                    w.box(x,-c-.039*f,(z+head)/2,.093*f,.108*f,head-z,'beam')
                    w.box(sign*(width+.039*f),-c-.072*f,(z+head)/2,.078*f,.108*f,head-z,'teal')
                if i<3:
                    endx=c*h.T-.04*f
                    start=width+.021*f
                    for y0,z0,b,d,k in ((.035,.199,.085,.081,'stone'),(.018,.335,.209,.073,'slab'),(.047,.473,.073,.131,'stone')):
                        w.box(sign*(start+endx)*.5,-c-y0*f,z+z0*f,endx-start,d*f,b*f,k)
            if opened:
                # 四个方向均保留原门扇、门槛和净开口。
                arc=[((width+.117*f)*sin(t),spring+(width+.124*f)*(.70*cos(t)+.17*(1-abs(sin(t)))**3)) for t in h.distribute(-pi/2,pi/2,33)]
                _curve(w,arc,-c-.044*f,.098*f,.081*f,'slab')
            else:
                for t in (.034,.961):w.box(0,-c-.061*f,z+t*(head-z),width*2+.28*f,.165*f,.092*f,'beam')
                for t in (.31,.77):w.box(0,-c-.047*f,z+t*(head-z),width*2+.16*f,.038*f,.045*f,'teal')
                if grand:
                    for side in (-1,1):
                        x=side*width*.414
                        mid=z+.546*(head-z)
                        _curve(w,[(x-width*.344,mid),(x,z+.754*(head-z)),(x+width*.344,mid),(x,z+.335*(head-z))],-c+.004*f,.067*f,.040*f,'teal',True)
                else:
                    _ring(w,0,-c+.002*f,z+.544*(head-z),width*.651,.217*(head-z),.067*f,.044*f,'teal')
            _emit(w,'塔身 · 第%d层'% (i+1)+('券脸与石脚' if opened else '龛套与槛心'),poses[(i+int(not opened))%2::2],.003)

def _stone_gate():
    I=h.tr()
    # 台缘仅在左右边界作短转角，前后不伸到抱鼓以内。
    side=h.Work();ret=h.Work()
    u=1.186
    points=h.distribute(-3.17,4.01,5)
    for x in points:_stone_post(side,x,0,u)
    for a,b in zip(points,points[1:]):_stone_bay(side,a,b,0,u,'玉')
    _emit(side,'石坊 · 两翼平栏与望柱',[h.tr(x,0,.8)@h.rz(pi/2) for x in (-15.704,15.704)],.009)
    _stone_post(ret,0,0,u)
    _stone_bay(ret,0,1.928,0,u,'玉')
    _emit(ret,'石坊 · 台缘转角矮栏',[h.tr(s*13.776,y,.8)@h.rz(pi if s<0 else 0) for s in (-1,1) for y in (-3.17,4.01)],.009)
    # 方柱转角保持原抹角，柱联范围 5.075～9.605 不叠金或覆雕。
    w=h.Work()
    for x in (-12.316,-5.90,5.90,12.316):
        major=abs(x)<7
        for line in (2.628,4.855,9.78,12.51 if major else 11.238,16.449 if major else 13.966):
            def ring(z,k):
                xx=.445+k;yy=.795+k
                return [(x+dx,-.2236+dy,line+z) for dx,dy in ((-xx+.112,-yy),(xx-.112,-yy),(xx,-yy+.112),(xx,yy-.112),(xx-.112,yy),(-xx+.112,yy),(-xx,yy-.112),(-xx,-yy+.112))]
            w.loft([ring(z,k) for z,k in ((-.070,.038),(-.035,.068),(-.015,.068),(.016,.038),(.062,.066),(.088,.063))],'relief')
        if not major:
            # 梢柱的素面设两层窄边和镂雕中心，内侧两根原题联维持原貌。
            for y in (-1.006,.559):
                h.cartouche(w,x,y,7.316,.506,4.05,'dark',.073,.055)
                for z in (5.692,7.316,8.94):
                    _ring(w,x,y,z,.192,.261,.124,.047,'relief')
                    _curve(w,[(x-.13,z),(x,z+.207),(x+.13,z),(x,z-.207)],y,.114,.046,'relief',True)
                    _pearl(w,x,y,z,.072,.126,'relief')
                for sign in (-1,1):
                    for z in (6.504,8.128):
                        _curve(w,[(x,z-.576),(x+.144*sign,z-.346),(x+.144*sign,z+.346),(x,z+.576)],y,.109,.043,'relief')
        else:
            h.cartouche(w,x,-1.088,7.34,.614,4.539,'relief',.061,.042)
    _emit(w,'石坊 · 抹角叠涩和柱联压边',[I],.007)
    # 原石檐下未闭合的两格过阶、前后四组。两道回折材收进雕枋横档。
    fret=h.Work()
    for left,right,z0,z1 in ((3.9535,5.4535,13.803,15.4355),(6.34554,8.2595,14.5485,16.5755)):
        for s in (-1,1):
            x=s*(left+right)*.5
            z=(z0+z1)/2; a=(right-left)*.5; b=(z1-z0)/2; y=-.484
            for sign in (-1,1):
                fret.box(x,y,z+sign*(b-.055),2*a,.247,.111,'body')
                fret.box(x+sign*(a-.04),y,z,.093,.233,2*b-.21,'relief')
            _ring(fret,x,y,z,.54*a,.54*b,.190,.114,'relief',32)
            _ring(fret,x,y,z,.275*a,.275*b,.145,.076,'body',24)
            for sx in (-1,1):
                for sz in (-1,1):
                    def pt(u,v):return x+sx*a*u,z+sz*b*v
                    _curve(fret,[pt(.91,.25),pt(.64,.25),pt(.64,.64),pt(.26,.64),pt(.26,.87)],y,.187,.09,'relief')
                    _curve(fret,[pt(.64,.64),pt(.18,.18)],y,.148,.085,'body')
    _emit(fret,'石坊 · 过阶方胜连璧透雕',[I],.009)
    # 雀替下双面托腮，以雕石咬入立柱与额底，保持中轴全开。
    cr=h.Work()
    for ax,sgn,z in ((5.291,-1,12.663),(6.51,1,11.404),(11.703,-1,11.404)):
        k=.94 if ax<6 else .79
        for sy in (-1,1):
            x=ax*sy
            for side in (-1,1):
                y=-.422+side*.298
                def point(u,v):return x+u*k*sgn*sy,z-v*k
                arc=[point(.009+1.732*(1-cos(t)),.016+1.322*(1-sin(t))) for t in h.distribute(0,pi/2,25)]
                _curve(cr,arc,y,.204,.137,'body')
                _curve(cr,[point(.006,.98),point(.132,.98),point(.132,.812),point(.416,.812),point(.416,.529),point(.773,.529),point(.773,.268),point(1.233,.268),point(1.233,.03)],y,.224,.081,'relief')
                cx,cz=point(.267,.346)
                _ring(cr,cx,y,cz,.159*k,.183*k,.242,.062,'relief')
                _pearl(cr,cx,y,cz,.083*k,.234,'dark')
    _emit(cr,'石坊 · 石额下双面回纹托腮',[I],.008)
    # 明间正背榜石两侧的石雕压角，正面题字完整露出。
    sign=h.Work()
    for y in (-.87,-.135):
        for s in (-1,1):
            for j in (-1,1):
                x=s*3.272;z=18.064+j*.774
                _curve(sign,[(x,z-j*.36),(x,z),(x-s*.47,z)],y,.132,.093,'relief')
                _curve(sign,[(x-s*.073,z-j*.296),(x-s*.187,z-j*.296),(x-s*.187,z-j*.138),(x-s*.384,z-j*.138),(x-s*.384,z)],y,.124,.045,'relief')
    _emit(sign,'石坊 · 榜石四隅抱角',[I],.005)

def _gate_paving():
    floor=h.Work()
    # 台面、抱石、前戗杆石脚沿用原标高。外侧石板错开正中缝。
    for side in (-1,1):
        for l,r in ((-7.808,-6.49),(-4.06,-2.74),(2.74,4.06),(6.49,7.808)):
            # 抱柱方石外缘与斜撑脚石之间留出止口。
            floor.box((l+r)/2,side*.822,.048,r-l-.006,.289,.096,'stone')
        for l,r,n in ((-6.778,-3.77,4),(-3.03,3.03,8),(3.77,6.778,4)):
            unit=(r-l)/n
            for j in range(n):
                xx=l+unit*(j+.5)
                for t in (0,1):
                    floor.box(xx,side*(1.2205+t*.504),.048,unit-.006,.499,.096,'slab' if t==0 else 'stone')
        for x in (-7.15,-3.4,3.4,7.15):floor.box(x,side*1.086,.047,.721,.233,.094,'slab')
        for x in (-6.931,6.931):
            sg=1 if x>0 else -1
            floor.box(x+sg*.70,side*1.509,.048,.215,1.075,.096,'stone')
    _emit(floor,'木坊 · 戗杆外脚与三间通铺',[h.tr()],.009)

def _gate():
    I=h.tr()
    _gate_paving()
    w=h.Work()
    # 木斜撑原来仅靠柱箍。改用随杆倾角的铜靴、方头销和承托小栿。
    for x in (-7.15,-3.40,3.40,7.15):
        main=abs(x)<5
        end=4.31 if main else 3.46
        rad=.615*.5 if main else .508*.5
        for s in (-1,1):
            p=h.V((x,s*1.635,.32)); q=h.V((x,s*.146,end))
            n=(q-p).normalized()
            for u in (.086,.271,.832,.919):
                pc=p.lerp(q,u)
                w.beam(pc-.068*n,pc+.068*n,.246,.256,'bronze')
                for j in (-1,1):
                    w.beam(pc+(.049*j-.007)*n,pc+(.049*j+.007)*n,.249,.259,'gold')
                w.beam((x-.139,pc.y,pc.z),(x+.139,pc.y,pc.z),.067,.067,'bronze',12)
                for sign in (-1,1):
                    w.beam((x+sign*.136,pc.y,pc.z),(x+sign*.149,pc.y,pc.z),.078,.078,'gold',8)
            # 短卧梁承木戗，上下铜钉压板。横向仍然完全让出明、次间通道。
            a=p.lerp(q,.271)
            w.beam((x,s*(rad-.044),a.z),a,.116,.159,'beam')
            w.beam((x,s*(rad-.022),a.z-.529),(x,s*.902,a.z-.031),.09,.106,'teal')
            w.box(x,s*(rad-.011),a.z,.179,.17,.272,'bronze')
            w.box(x,s*(rad+.079),a.z,.194,.04,.204,'gold')
            w.box(x,s*(rad+.011),end-.305,.294,.233,.272,'bronze')
    _emit(w,'木坊 · 戗脚穿栓、抱膝与铜靴',[I],.004)
    drop=h.Work()
    for x,half,bottom,f,count,seat in ((0,3.4,5.42,1.,10,7.014),(-5.275,1.875,4.215,.757,7,5.185),(5.275,1.875,4.215,.757,7,5.185)):
        main=x==0
        # 上口原菱眼中心有点金浮块，补上角心与斜棂间的四向榫件。
        lo=bottom+.343*f;hi=seat-.39*f
        l=(2*half-.331)/count
        if main:
            for j in range(count):
                pos=x+l*(j-(count-1)/2)
                for s in (-1,1):
                    drop.box(pos+s*l*.214,0,(lo+hi)/2,.429*l,.082,.049,'teal')
                _ring(drop,pos,0,(lo+hi)/2,.211*l,.116,.082,.046,'beam',16)
        # 额底三段雕木挂落。中间保留灯的吊点，转角斜撑内退压在花板背后。
        for s in (-1,1):
            ax=x+s*half
            def pt(q,r):return ax-s*q*f,bottom-r*f
            curve=[(.134,.938),(.254,.931),(.374,.837),(.442,.703),(.518,.651),(.781,.606),(.891,.549),(1.022,.412),(1.133,.382),(1.43,.376),(1.494,.321),(1.593,.158),(1.695,.115),(1.946,.098),(2.087,.008)]
            for side in (-1,1):
                Y=side*.128*f
                _curve(drop,[pt(u,v) for u,v in curve],Y,.102*f,.09*f,'beam')
                _curve(drop,[pt(u,v-.017) for u,v in curve],side*.182*f,.021*f,.026*f,'gold')
                _curve(drop,[pt(.21,.777),pt(.38,.777),pt(.38,.536),pt(.669,.536),pt(.669,.34),pt(.96,.34),pt(.96,.197),pt(1.304,.197),pt(1.304,.01)],Y,.126*f,.059*f,'teal')
                for q,r,rad in ((.50,.366,.137),(1.166,.259,.095)):
                    xx,zz=pt(q,r)
                    _ring(drop,xx,Y,zz,rad*f,rad*f,.114*f,.044*f,'teal',16)
                    _pearl(drop,xx,side*.169*f,zz,.049*f,.081*f,'gold')
                    drop.box(xx,Y,bottom-r*f*.486,.033*f,.077*f,r*f,'beam')
            for q,v in ((.41,.77),(1.51,.273)):
                xx,zz=pt(q,v)
                drop.lathe(xx,0,[(zz+k*f,l0*f) for k,l0 in ((-.248,.011),(-.209,.057),(-.151,.084),(-.12,.085),(-.07,.049),(-.039,.078),(.007,.088),(.073,.055),(.107,.054))],'wood',12)
                drop.lathe(xx,0,[(zz-.134*f,.089*f),(zz-.11*f,.089*f)],'bronze',12)
                drop.box(xx,0,zz+.046*f,.109*f,.284*f,.131*f,'beam')
    _emit(drop,'木坊 · 曲牙挂落、垂莲与菱花榫心',[I],.004)
    # 明楼两侧补木栱以支撑挑檩，梢楼剑脊两侧补额下通梁。
    under=h.Work()
    for x,span,top,f,bearing in ((0,3.4,7.014,1.,1.833),(-5.275,1.875,5.185,.757,1.28),(5.275,1.875,5.185,.757,1.28)):
        for sx in (-1,1):
            X=x+sx*(span-(0 if x==0 else .445))
            for sy in (-1,1):
                Y=sy*bearing*.657
                under.beam((X,sy*.149,top-.247*f),(X,Y,top+.901*f),.151*f,.158*f,'beam')
                under.box(X,Y,top+.867*f,.34*f,.254*f,.136*f,'teal')
                under.box(X,Y,top+.812*f,.181*f,.19*f,.106*f,'wood')
                under.box(X,Y,top+.859*f,.352*f,.269*f,.026*f,'gold')
    _emit(under,'木坊 · 铺作下斜撑和挑檩斗垫',[I],.005)

def refine(code):
    global _root
    code=str(code).zfill(3)
    if code not in ('015','016','017','018'):raise ValueError(code)
    h.imports()
    _root,=[o for o in bpy.context.scene.objects if o.get('R01')==code]
    if _root.get('塔坊深化版本'):raise RuntimeError('本栋已经深化')
    h.MAT=_mats(code)
    h.GROUP=bpy.data.collections.new(code+' · R02 塔坊深化')
    bpy.context.scene.collection.children.link(h.GROUP)
    if code=='017':_stone_gate()
    elif code=='018':_gate()
    else:_tower_details(code=='015')
    _root['塔坊深化版本']='R02'
    labels={'015':'朱栏菱心抱璧与青黛线脚，台缘方胜石栏，廊柱披肩与斜挑翼角。',
            '016':'四间轻栏圆光配细棂，台缘圆心勾栏，塔面窗龛嵌月轮。',
            '017':'五楼全石坊，悬空过阶补连璧透雕，柱枋托腮和台翼回栏。',
            '018':'前后戗杆补铜靴与穿销，额底补双层挂落、垂莲与支承。'}
    _root['设计']=h.DESIGN[code]+labels[code]
    bpy.context.view_layer.update()
    things=list(h.GROUP.objects)
    return dict(design=labels[code],instances=len(things),unique=len({o.data for o in things}),
                newFaces=sum(len(o.data.polygons) for o in things),
                newUniqueFaces=sum(len(m.polygons) for m in {o.data for o in things}))

