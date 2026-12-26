"""院阁 R02。只处理当前已打开的工作副本；从本栋 V14 构件取用实际尺寸和木口。"""
import bpy
import math
from mathutils import Matrix as M, Vector as V
import 重构 as h

T = M.Translation
R = h.rot
P = math.pi
S = (-1, 1)
NOTES = {
    '002': '书廊海棠落地罩，双间经架与读书案分层，明间中扇内启',
    '003': '三路登堂，正阶斜栏、分落望柱与卷云托木，两翼绵格窗',
    '005': '通风楼、收口百叶，阶前铜鼎与拣药案上的陶罐',
    '006': '三间前门联开，中堂宽口，廊下弧形撑木与束柱',
    '009': '朝阳圆光棂、槛下牙板、东山次门，圆心朝前院',
    '010': '观霞廊起伏挂落、菱花漏格与两翼垂莲收头',
    '013': '两层巡廊加交叉护栏，山墙横枋、青黛门额与兵器架收口',
    '014': '上层通长出挑观景廊、侧面回栏，下层两级踏道扶手与望柱',
}


class Workshop:
    def __init__(self, code):
        self.code = code
        _, self.x, self.y, self.floor, self.ht, self.rec, self.rise, self.d, self.w, self.apron, _ = h.PLAN[code]
        self.top = self.floor + self.ht
        self.front = -self.y + self.rec
        bpy.context.view_layer.update()
        self.pivot, = [o for o in bpy.context.scene.objects if o.get('R01') == code]
        assert not self.pivot.get('R02院阁'), '请从 R01 工程开始'
        self.src = [o for o in bpy.context.scene.objects if o.parent == self.pivot and o.type == 'MESH']
        self.root = bpy.data.collections.new(code+' · R02 木石细作')
        bpy.context.scene.collection.children.link(self.root)
        self.serial = 30000
        self.counts = {}
        self.retired = set()
        self.openings = []
        self.saved = {}
        self.templates = {}
        # 现有构件的包围盒只用于建立正交原型，其局部旋转、斜切以及原始 UV 保留。
        def source(tag, prefix, exclude=None):
            items = [o for o in self.src if o.get('母件','').startswith(h.source_key(prefix)) and
                     (not exclude or exclude not in o.name)]
            assert items, (code, tag, prefix)
            candidates = [(o, h.bbox(o)) for o in items[:50]]
            obj, box = max(candidates, key=lambda a: h.size(a[1]).x / max(.002, h.size(a[1]).y))
            normalized = h.scale(*(1/f for f in h.size(box))) @ T(-h.mid(box)) @ obj.matrix_world
            self.templates[tag] = (obj, normalized)
        for tag, key in [('frame','下南扇1·大边'), ('red','平座·朱阑横木'), ('wood','南·门楣通枋'),
                         ('plank','南·额内板壁'), ('blue','1面·退晕边心'), ('stone','1面·台明1皮1'),
                         ('edge','额枋·沥粉金线'), ('metal','@门钹与衔环'),('silk','横披·褐绢')]:
            source(tag, key)
        if code in ('003','014'):
            source('post','@台明 · 望柱')
            source('cap','@平栏 · 寻杖')
        self.rows = {}
        for o in self.src:
            if o.get('构造') != '柱身' or not o.get('檐序'): continue
            b = h.bbox(o)
            self.rows.setdefault(o['檐序'], []).append((h.mid(b).x, h.mid(b).y, b[5]))
        self.levels = []
        for lv, cols in sorted(self.rows.items()):
            wall = min(y for x,y,z in cols)
            grid = sorted(x for x,y,z in cols if abs(y-wall)<.015)
            assert len(grid) in (4,6), (code, grid)
            self.levels.append((grid, wall, max(z for x,y,z in cols)))
        self.xs = self.levels[0][0]
        self.bay = self.xs[len(self.xs)//2]

    def section(self, name):
        self.col = bpy.data.collections.new(self.code+' · '+name)
        self.root.children.link(self.col)
        self.section_name = name
        self.counts[name] = 0

    def add(self, name, me, matrix, role='细木作'):
        obj = h.House.make(self, name, me, matrix, role)
        obj['细作'] = self.section_name
        self.counts[self.section_name] += 1
        return obj

    def fit(self, tag, name, p, size, yaw=0, tilt=0):
        obj, local = self.templates[tag]
        assert min(size) > 0, (self.code, name, size)
        matrix = T(p) @ R(yaw) @ M.Rotation(tilt,4,'Y') @ h.scale(*size) @ local
        new = self.add(name, obj.data, matrix, '石细作' if tag in ('stone','post','cap') else '细木作')
        new['取样'] = obj.get('母件','')
        return new

    def bar(self, tag, name, a, b, depth, width):
        # 木纹长轴沿构件，水平、斜向和仰俯均以榫头两端确定。
        v = V(b) - V(a)
        yaw = math.atan2(v.y,v.x)
        angle = -math.atan2(v.z,math.hypot(v.x,v.y))
        return self.fit(tag, name, (V(a)+V(b))*.5, (v.length,depth,width),yaw,angle)

    def mesh(self, tag, name, points, faces, tr, key, bevel=.004, radial=False):
        if key in self.saved:
            me = self.saved[key]
        else:
            me = bpy.data.meshes.new('R02 · '+name)
            me.from_pydata(points,[],faces)
            me.update()
            assert len(me.polygons) == len(faces)
            mat = self.templates[tag][0].data.materials[0]
            me.materials.append(mat)
            # 新裁的曲木与 V14 原材共用三条点域属性，按整根料定向，端面不切换投影。
            if mat.get('V04木作') or any(n.type=='ATTRIBUTE' and n.attribute_name=='V05_纵轴' for n in mat.node_tree.nodes):
                import numpy as np
                v=np.asarray(points,dtype='f8')
                center=(v.min(axis=0)+v.max(axis=0))*.5
                direction=np.eye(3)[2 if radial else int(np.argmax(np.ptp(v,axis=0)))]
                if not radial and key[0]!='edge':
                    c=v-v.mean(axis=0)
                    val,eig=np.linalg.eigh(c.T@c)
                    if val[-1]>5.2*val[-2]:
                        direction=eig[:,-1]
                        if direction[np.argmax(abs(direction))]<0:direction=-direction
                cross=np.eye(3)[int(np.argmin(abs(direction)))]
                cross-=direction*np.dot(cross,direction)
                cross/=np.linalg.norm(cross)
                for field,xyz in zip(('V05_料心','V05_纵轴','V05_横轴'),(center,direction,cross)):
                    arr=np.tile(np.asarray(xyz,dtype='f4'),(len(points),1))
                    me.attributes.new(field,'FLOAT_VECTOR','POINT').data.foreach_set('vector',arr.ravel())
                me.update()
                print('Timber grain',name,mat.name,len(me.vertices),flush=True)
            uv = me.uv_layers.new(name='UVMap')
            # 避免弧线端头贴图折叠。曲面每一道经线展开为连续的 U。
            for face in me.polygons:
                if radial:
                    ang = [math.atan2(points[i][1],points[i][0])/(2*P) for i in face.vertices]
                    wrap = max(ang) - min(ang) > .5
                else:
                    axis = max(range(3),key=lambda j: abs(face.normal[j]))
                for k, idx in enumerate(face.loop_indices):
                    x,y,z = points[me.loops[idx].vertex_index]
                    if radial and abs(face.normal.z)<.96:
                        u,v = ang[k] + (1 if wrap and ang[k]<0 else 0), z
                        face.use_smooth = True
                    elif radial or axis==2: u,v=x,y
                    elif axis==1: u,v=x,z
                    else: u,v=y,z
                    uv.data[idx].uv = (u+.5,v+.5)
            self.saved[key] = me
        obj = self.add(name, me, tr, '铸作' if radial else '曲木')
        if bevel:
            bd=obj.modifiers.new('收棱','BEVEL')
            bd.width=bevel
            bd.limit_method='ANGLE'
            bd.segments=2
            bd.angle_limit=.54
            bd.harden_normals=True
            obj.modifiers.new('整面法线','WEIGHTED_NORMAL').keep_sharp=True
        return obj

    def arc(self, tag, name, p, yaw, line, depth, key, closed=False, bevel=.004):
        # line 各截面给出内外侧点。顶面和切口与正面独立，曲边以切向四边面连续转接。
        pts=[]
        for (x,z),(u,v) in line:
            pts += [(x,-depth/2,z),(u,-depth/2,v),(u,depth/2,v),(x,depth/2,z)]
        faces=[]
        for i in range(len(line) if closed else len(line)-1):
            a=4*i
            b=(a+4)%len(pts)
            for k in range(4): faces.append((a+k,b+k,b+(k+1)%4,a+(k+1)%4))
        if not closed: faces.extend([(0,1,2,3),tuple(range(len(pts)-1,len(pts)-5,-1))])
        # 整体正负由行进方向及剖面确定。
        volume=sum(V(pts[f[0]]).dot(V(pts[f[j]]).cross(V(pts[f[j+1]]))) for f in faces for j in (1,2))
        if volume<0: faces=[tuple(reversed(f)) for f in faces]
        return self.mesh(tag,name,pts,faces,T(p)@R(yaw),(tag,key),bevel)

    def lathe(self, tag, name, p, profile, radius=1., height=1., n=36):
        pts=[(math.cos(j*2*P/n)*r, math.sin(j*2*P/n)*r, z) for r,z in profile for j in range(n)]
        faces=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j)
               for i in range(len(profile)-1) for j in range(n)]
        faces.extend([tuple(reversed(range(n))),tuple(range(len(pts)-n,len(pts)))])
        return self.mesh(tag,name,pts,faces,T(p)@h.scale(radius,radius,height),
                         ('回转',tag,tuple(profile),n),0,True)

    def retire(self, obj):
        self.retired.add(obj)

    def unlock(self):
        # 明间只绕实际扇轴启扇，带动原铜衔环。避开已有开扇、楼梯与通廊坐凳。
        code=self.code
        if code not in ('002','003','006','005','014'): return
        thresholds=[o for o in self.src if o.get('构造')=='门槛']
        for t in thresholds:
            c=h.mid(h.bbox(t))
            if abs(c.z-self.floor-.083)>.01 or abs(c.y-self.front)>.05: continue
            side=abs(c.x)>.1
            if (code=='003' and side) or (code=='006' and not side): continue
            leaves=[o for o in self.src if o.get('构造')=='格扇' and abs(o.get('门向',0))<.01 and
                    abs(h.mid(h.bbox(o)).x-c.x)<.49*h.size(h.bbox(t)).x and
                    abs(h.mid(h.bbox(o)).y-self.front)<.02 and abs(h.bbox(o)[2]-self.floor-.168)<.01]
            leaves.sort(key=lambda o:h.mid(h.bbox(o)).x)
            if len(leaves)!=6: continue
            angle={'002':80, '003':82, '006':82, '005':78, '014':68}[code]
            width=leaves[2]['门净格']
            for side_sign, panel in zip(S,(leaves[2],leaves[3])):
                fold=code!='002'
                pitch=width+.008
                hinge=c.x+side_sign*(pitch*(2 if fold else 1)-.004)
                hinge_pt=V((hinge,self.front+.002,0))
                turn=T(hinge_pt)@R(-side_sign*math.radians(angle))@T(-hinge_pt)
                if fold:
                    fixed=leaves[1 if side_sign<0 else 4]
                    fixed.matrix_parent_inverse=turn@fixed.matrix_parent_inverse
                    fixed['现状开启角']=-side_sign*angle
                    # 联扇绕外表面合页反折，留出铜衔环与两扇错位的空间。
                    joint=V((c.x+side_sign*pitch,self.front-.047,0))
                    turn=turn@T(joint)@R(2*side_sign*math.radians(angle))@T(-joint)
                group=[panel]+[o for o in self.src if o.get('构造')=='门环' and
                    abs(h.mid(h.bbox(o)).x-(c.x+side_sign*.103))<.015 and
                    abs(h.mid(h.bbox(o)).y-(self.front-.063))<.015 and h.mid(h.bbox(o)).z<self.top]
                assert len(group)==2, (code,len(group))
                for o in group:
                    o.matrix_parent_inverse=turn@o.matrix_parent_inverse
                    o['现状开启角']=side_sign*angle if fold else -side_sign*angle
            self.openings.append((round(c.x,3),angle))
        if code=='006':
            for o in self.src:
                if '廊下观课长凳' not in o.name: continue
                sign=-1 if h.mid(h.bbox(o)).x<0 else 1
                shift=T((sign*6.49,-.05,0))@R(sign*P*.5)@T((-sign*5.1,self.y-.74,0))
                o.matrix_parent_inverse=shift@o.matrix_parent_inverse
                o.name=o.name.replace('廊下观课长凳','山侧观课长凳')

    def platform(self):
        self.section('压沿、叠涩与垂带')
        ax=self.x+self.apron
        ay=self.y+self.apron
        f=self.floor
        # 将压沿、勒脚分段铺到山面。正阶及陪阶断开，边缘不越过踏面。
        for j in range(4):
            q,r=(ax,ay) if j%2==0 else (ay,ax)
            cut=[]
            if j==0:
                cut.append((-self.w/2-.224,self.w/2+.224))
                if self.code=='003':
                    for sign in S: cut.append((sign*6.86-1.32,sign*6.86+1.32))
            if (j==1 and self.code in ('009','005')) or (j==3 and self.code=='010'):
                center=.15 if j==1 else -.15
                cut.append((center-1.30,center+1.30))
            lo=-q
            for stop,nxt in sorted(cut)+[(q,q)]:
                if stop-lo>.05:
                    for z,t,proj,label in [(f-.126,.119,.078,'台明压沿'),(.098,.178,.065,'勒脚石')]:
                        count=math.ceil((stop-lo)/1.83)
                        step=(stop-lo)/count
                        for i in range(count):
                            xyz=R(j*P/2)@V((lo+(i+.5)*step,-r-proj*.38,z))
                            self.fit('stone',label,xyz,(step-.004,proj*1.28,t),j*P/2)
                lo=nxt
        if self.code not in ('003','014'): return
        n=round(f/.153)
        for sign in S:
            x=sign*(self.w/2+.116)
            # 底、折中、台口各一道望柱，兰板下口贴踏道垂带。
            steps=(1,1+round((n-1)/2),n)
            pts=[]
            for j in steps:
                y=-ay-(n-j-.5)*.327-.045
                z=f*j/n+(.096 if j<n else 0)
                ht=.905 if j<n else .99
                self.fit('post','踏道 · 望柱',(x,y,z+ht*.5),(.231,.236,ht))
                pts.append((y,z+ht-.107))
            for (a,za),(b,zb) in zip(pts,pts[1:]):
                dy=b-a
                dz=zb-za
                for pitch,tag,hi in [(0,'cap',.093),(-.535,'stone',.104)]:
                    self.bar(tag,'随坡扶栏',(x,a,za+pitch),(x,b,zb+pitch),.148,hi)
                for k in range(1,5):
                    self.fit('stone','随坡细栏',(x,a+dy*k/5,za+dz*k/5-.276),(.108,.106,.481))

    def supports(self):
        self.section('两山穿枋与弧形斜撑')
        # 支撑自柱心起，外侧落于檐枋下。转角两方向各保留一副。
        for level,(xs,y,seat) in enumerate(self.levels,1):
            if level>1 and self.code in ('003','005'): continue
            reach=(.86 if self.code in ('003','006','014') else .61) * (1 if level==1 else .82)
            drop=reach*(.87 if self.code=='006' else .79)
            for side in S:
                self.fit('red','廊侧联络枋',(xs[-1]*side,0,seat-.364),(-2*y,.141,.129),P*.5)
            for x in (xs[0],xs[-1]):
                for sy in S:
                    a=[((-0.15,-drop-.10),(-0.15,-drop+.047))]
                    for k in range(21):
                        t=k/20
                        u=reach*t
                        v=-drop*(1-t)**1.89
                        a.append(((u,v-.105+.045*t),(u,v+.061)))
                    # 外柱向墙的挑撑，空出风窗最外平面。
                    self.arc('red','廊角弯撑',(x,y*sy,seat-.386),P*sy/2,a,.146,('廊撑',level))
            for j,(a,b) in enumerate(zip(xs,xs[1:])):
                if j==len(xs)//2-1 and level==1: continue
                if self.code in ('002','010') and level==1: continue
                for s in S:
                    x=a if s==1 else b
                    free=(b-a)*.30
                    w=min(free,reach)
                    z=seat-.377
                    k1=(drop if self.code in ('003','006') else drop*.78)
                    line=[]
                    for i in range(26):
                        t=i/25
                        v=-k1*(1-t)**1.84
                        line.append(((w*t,v-.074),(w*t,v+.092-.057*t)))
                    self.arc('wood','柱间 · 托木',(x,y,z),0 if s==1 else P,line,.158,('托木',level,w))
                    self.fit('blue','柱端束枋',(x+s*.22,y,z-k1*.51),(.218,.135,.147))

    def flank(self):
        self.section('山墙分心与窗间绦环')
        # 两山和背壁的企口板，按实际所在面判向，竖向压缝外侧加横向锁边和退晕。
        for o in self.src:
            if '背壁 · 企口板' not in o.name: continue
            b=h.bbox(o)
            c=h.mid(b)
            dims=h.size(b)
            yaw=(P/2 if c.x>0 else -P/2) if dims.y>dims.x else P
            width=max(dims.x,dims.y)
            if dims.z<1.88: continue
            def pos(u,v,z):return c+R(yaw)@V((u,v,z))
            for z in (-dims.z*.306,dims.z*.281):
                self.fit('wood','壁间联枋',pos(0,-.116,z),(width+.15,.085,.120),yaw)
                self.fit('blue','枋面退晕',pos(0,-.162,z),(width-.045,.014,.062),yaw)
            n=max(1,round(width/.88))
            step=(width-.10)/n
            for j in range(n):
                u=(j-(n-1)/2)*step
                for s in S:
                    self.fit('frame','壁脚分心',pos(u+s*(step-.085)/2,-.11,-dims.z*.39),
                             (.037,.039,dims.z*.165),yaw)
                self.fit('red','壁脚收口',pos(u,-.108,-dims.z*.465),(step-.068,.051,.056),yaw)
            if self.code in ('013','006'):
                for s in S:
                    self.bar('red','背墙交撑',pos(s*width*.471,-.111,-dims.z*.298),
                             pos(-s*width*.471,-.111,dims.z*.27),.075,.095)
        # 直棂在 R01 的正面只剩大格与绢心，单独复建窄木棂，低腰分段收口。
        if self.code not in ('003','005','009'): return
        for o in self.src:
            if '透光直棂' not in o.name: continue
            b=h.bbox(o)
            c=h.mid(b)
            if abs(c.y-self.front)>.025: continue
            w,dep,ht=h.size(b)
            x,y,z=c
            y-=dep*.5+.012
            if self.code=='009': continue
            for k in (-1,1):
                self.fit('frame','直棂压条',(x+w*k/6,y,z),(.031,.041,ht-.065))
            for k in [-.29,.29]:
                self.fit('wood','直棂横丝',(x,y,z+ht*k),(w-.01,.052,.043))
    def folding_screen(self):
        # 将书架、坐靠与中央通道分开，借两柱形成落地罩。010 只挂上槛，保留开敞坐廊。
        self.section('海棠罩' if self.code=='002' else '观霞挂落')
        study=self.code=='002'
        if not study:
            for o in self.src:
                if '坐廊 · 挂落' in o.name: self.retire(o)
        for side in S:
            c=side*(self.x+self.bay)/2
            y=-self.y-.008
            top=self.top-.301
            w=(self.x-self.bay-self.d)/2+.012
            # 先按柱距压板，再用同一条样条分出绦环板、内外走线。下沿起伏留足灯位。
            self.fit('red','挂落顶枋',(c,y,top),(2*w+.064,.134,.138))
            self.fit('edge','顶枋细线',(c,y-.068,top-.037),(2*w,.012,.014))
            a=w-.125
            def offset(t):
                if study:
                    return -.247-.205*t*t-.39*abs(t)**9-.131*(math.sin(1.75*P*t)**2)
                return -.303-.205*t**4-.097*(math.sin(1.5*P*t)**2)
            line=[((a*t,offset(t)-.05),(a*t,offset(t)+.06)) for t in (i/64 for i in range(-64,65))]
            self.arc('red','海棠内沿' if study else '曲尺下口',(c,y,top),0,line,.127,'挂落')
            lip=[((l[0],l[1]+.029),(l[0],l[1]+.046)) for l,r in line]
            self.arc('edge','卷边勾金',(c,y-.065,top),0,lip,.008,'勾边',False,.0012)
            for s in S:
                x=c+s*(w-.056)
                if study:
                    self.fit('frame','书廊边立梃',(x,y,self.floor+(top-self.floor)/2),(.155,.158,top-self.floor))
                    self.fit('stone','书廊垫础',(x,y,self.floor+.185),(.213,.231,.37))
                    self.fit('blue','架边束腰',(x,y,self.floor+.484),(.179,.173,.172))
                else:
                    self.fit('frame','挑挂梃',(x,y,top-.352),(.141,.143,.776))
                    self.lathe('wood','垂莲柱头',(x,y,top-.967),[(.014,0),(.054,.038),(.086,.096),(.088,.124),(.069,.156),(.064,.204),(.077,.211),(.077,.236)],n=24)
                    self.lathe('edge','莲头铜箍',(x,y,top-.77),[(.079,0),(.079,.022)],n=24)
            # 从中间向外设置长短不同的透空棂条。
            n=16 if study else 12
            for i in range(n):
                xx=a*(-1+2*i/n)
                x2=a*(-1+2*(i+1)/n)
                if study:
                    piece=.5*(xx+x2)
                    z=offset(piece/a)+.047
                    self.fit('frame','落地罩小棂',(c+piece,y,top+z/2),(.035,.06,-z))
                    self.bar('wood','海棠绦环',(c+xx,y,top+offset(xx/a)+.045),
                             (c+piece,y,top-.057),.033,.026)
                else:
                    p=(xx+x2)*.5
                    for x in (xx,x2):
                        self.bar('wood','人字挂落',(c+x,y,top-.062),
                                 (c+p,y,top+offset(p/a)+.033),.049,.048)
            if study:
                # 短臂以额下框及边梃承重，留出经架与读书凳。
                for s in S:
                    a0=c+s*(w-.055)
                    a1=c+s*(w-.49)
                    self.bar('wood','书罩 · 小撑',(a0,y,top-1.153),(a1,y,top+offset((a1-c)/a)-.027),.102,.089)
        # 将原廊灯完整移到挂落背后，不改变链条垂度或灯具轴线组合。
        for o in self.src:
            if o.get('构造')=='廊灯':
                o.matrix_parent_inverse=T((0,.318,0))@o.matrix_parent_inverse
        for sign in S:
            span=self.bay*2
            x=sign*(self.bay+min(.76,span*.176))
            self.fit('wood','廊灯内挑短枋',(x,-self.y+.22,self.top-.03),(.55,.103,.097),P*.5)

    def sunrise(self):
        self.section('圆光槛窗与放射棂')
        floor=self.floor
        y=self.front
        height=self.ht-.068
        sill=max(.68,min(.98,height*.252))+.124
        z1=height-.20-min(.55,max(.27,(height-2.60)*.59))-.11
        zc=floor+(sill+z1)/2
        r=(z1-sill)*.483
        assert r>.62
        for o in self.src:
            if '透光直棂' in o.name and abs(h.mid(h.bbox(o)).y-y)<.02: self.retire(o)
        for side in S:
            xc=side*(self.x+self.bay)/2
            span=self.x-self.bay-.224
            # 侧边各一段疏棂，中心绢心不叠加原直档。
            self.fit('silk','圆窗 · 褐绢',(xc,y+.012,zc),(span,.034,z1-sill+.01))
            for z in (zc+r+.025,zc-r-.025):
                self.fit('red','圆窗 · 压边',(xc,y-.048,z),(span,.106,.066))
            for s in S:
                w=span/2-r-.092
                center=xc+s*(span/2-w/2)
                self.fit('frame','抱月梃',(xc+s*(r+.048),y-.056,zc),(.102,.132,z1-sill))
                for i in range(1,7):
                    self.fit('frame','窗侧直棂',(center+(i-3.5)*w/6,y-.016,zc),(.033,.046,z1-sill-.03))
                for zz in (-.34,.34):
                    self.fit('wood','窗肩窗裙',(center,y-.049,zc+zz*(z1-sill)),(w,.063,.071))
            for rr,w,tag,off,depth in [(r,.090,'red',-.062,.123),(r-.018,.013,'edge',-.126,.008),
                                          (r*.625,.041,'wood',-.056,.076),(.198,.039,'blue',-.054,.09)]:
                line=[]
                for i in range(96):
                    c,s=math.cos(i*P/48),math.sin(i*P/48)
                    line.append((((rr-w)*c,(rr-w)*s),(rr*c,rr*s)))
                self.arc(tag,'圆光 · 套环',(xc,y+off,zc),0,line,depth,('环',rr),True,min(.003,w*.25))
            for i in range(20):
                a=P*i/10
                a0=.186 if i%2==0 else .60*r
                a1=r-.077
                def pt(t):return (xc+math.cos(a)*t,y-.045,zc+math.sin(a)*t)
                self.bar('wood','圆光 · 放射棂',pt(a0),pt(a1),.064,.028)
            for sign in S:
                self.fit('blue','槛下对绦',(xc,y-.08,floor+.37+sign*.214),(span-.028,.079,.081))
                self.fit('frame','槛下分梃',(xc+sign*r,y-.084,floor+.37),(.059,.072,.428))

    def objects_of_furnace(self):
        self.section('双鼎、拣药器与通风檐')
        # 檐柱外台明宽 .81 米，铜鼎立于次间轴线，避开正阶与廊柱。
        for sign in S:
            x=sign*(self.xs[-2]+self.bay)/2
            y=-self.y-.386
            z=self.floor
            self.fit('stone','鼎下隔火石',(x,y,z+.056),(.738,.681,.112))
            z+=.112
            for i in range(3):
                ang=(i*.6666667+.5)*P
                location=(x+.205*math.cos(ang),y+.205*math.sin(ang),z)
                self.lathe('metal','兽足形鼎脚',location,[(.063,0),(.071,.034),(.050,.069),(.039,.185),(.058,.271),(.093,.32)],n=20)
            self.lathe('metal','合范鼎身',(x,y,z),[(.148,.237),(.20,.25),(.286,.304),(.342,.394),(.348,.465),(.337,.557),(.295,.604),(.29,.647),(.334,.659),(.336,.696),(.294,.707)],n=48)
            self.lathe('edge','鼎腹弦纹',(x,y,z),[(.34,.488),(.355,.492),(.354,.513),(.34,.518)],n=48)
            self.lathe('metal','覆钵盖及宝珠钮',(x,y,z),[(.309,.699),(.315,.713),(.288,.73),(.25,.748),(.20,.813),(.134,.84),(.074,.86),(.053,.882),(.073,.93),(.048,.986),(.014,1.017)],n=48)
            for s in S:
                pts=[]
                for i in range(25):
                    a=i*P/24
                    pts.append(((.136*math.cos(a),.173*math.sin(a)),(.175*math.cos(a),.207*math.sin(a))))
                self.arc('metal','鼎耳',(x+s*.237,y,z+.60),P*.5,pts,.047,'鼎耳')
            # 拣药案上分列带盖药罐，口、肩、足为同一剖面。
            for j in range(3):
                x0=sign*(3.28+.249*j)
                y0=-self.y+.677
                z0=self.floor+.81
                self.lathe('blue','药罐',(x0,y0,z0),[(.076,0),(.078,.02),(.099,.051),(.102,.144),(.084,.194),(.058,.215),(.061,.239)],height=1. if j!=1 else 1.24,n=24)
                self.lathe('plank','药罐盖',(x0,y0,z0+.236*(1. if j!=1 else 1.24)),[(.071,0),(.071,.027),(.026,.034),(.023,.055)],n=24)
            # 侧边药橱的盲板与屉脸交界，补上木框。
            w=(self.xs[-1]-self.xs[-2])*.747
            xc=sign*(self.xs[-1]+self.xs[-2])/2
            for s in S:
                self.fit('frame','药橱竖框',(xc+s*(w/2-.012),self.front-.731,self.floor+1.045),(.053,.087,2.1))
        xs,y,seat=self.levels[1]
        for j in range(4):
            yaw=j*P*.5
            width,depth=(xs[-1],-y) if j%2==0 else (-y,xs[-1])
            for oz,mat,sz in [(-.238,'blue',.132),(-.303,'edge',.019),(-.865,'red',.114)]:
                self.fit(mat,'风楼出沿',R(yaw)@V((0,-depth-.186,seat+oz)),(width*2+.425,.212,sz),yaw)

    def galleries(self):
        self.section('楼上巡廊与回栏')
        pavilion=self.code=='014'
        base=self.top+(2.294*.853 if pavilion else 2.797*.695)+.048
        for i,(xs,wall,top) in enumerate(self.levels[1:],2):
            if i==3:base=self.levels[1][2]+2.797*.645+.048
            left=xs[0]
            right=xs[-1]
            # 原楼上立档与柱心重叠。按实际柱间距换成分段扶栏；梯井的栏杆不动。
            for o in self.src:
                if '巡廊' not in o.name: continue
                b=h.bbox(o)
                if abs(h.mid(b).y-(wall+.02))<.055 and base-.015<b[2]<base+.99:
                    self.retire(o)
            extension=.794 if pavilion else .354
            edge=wall-extension
            w=right+.065
            # 由楼内向外通挑，挑头下作双层榫口；前枋留出 9 cm 滴水。
            count=math.ceil(2*w/.76)
            for k in range(count):
                x=-w+(k+.5)*2*w/count
                self.fit('wood','挑廊 · 挑木',(x,wall+.045,base-.157),(2*extension+.38,.108,.154),P*.5)
                self.fit('blue','挑廊 · 套头',(x,edge-.126,base-.159),(.146,.09,.181))
            for k in range(3 if pavilion else 1):
                n=3 if pavilion else 1
                dy=(extension-.002)/n
                self.fit('plank','挑廊 · 望板',(0,wall-.149-(k+.5)*dy,base-.044),
                         (2*w+.07,dy-.003,.086))
            for tag,z,depth,ht in [('red',-.089,.149,.153),('blue',-.202,.112,.092),('edge',-.255,.091,.018)]:
                self.fit(tag,'挑廊 · 大边',(0,edge-.092,base+z),(2*w+.12,depth,ht))
            # 中段与折角分别封边，扶手跨栏不贯柱。
            def fence(start,yaw,length,n):
                def pt(x,z): return V(start)+R(yaw)@V((x,0,z))
                step=length/n
                for j in range(n+1):
                    # 侧回栏起于同一根转角望柱，尾端插入檐柱，不再另立重柱。
                    if yaw: continue
                    u=j*step
                    self.fit('frame','栏柱',pt(u,.488),(.122,.122,.976),yaw)
                    self.fit('blue','栏脚抱箍',pt(u,.131),(.164,.16,.173),yaw)
                    self.fit('red','栏柱冠',pt(u,.953),(.16,.16,.08),yaw)
                    self.lathe('edge','栏头小铜珠',tuple(pt(u,.988)),[(.042,0),(.056,.026),(.049,.058),(.017,.085)],n=20)
                for z,ht,tag in [(.15,.093,'red'),(.738,.082,'red'),(.867,.093,'wood')]:
                    self.fit(tag,'巡廊扶栏',pt(length/2,z),(length,.089,ht),yaw)
                for j in range(n):
                    a,b=j*step+.048,(j+1)*step-.048
                    if yaw and not pavilion:
                        self.fit('frame','回栏短档',pt((a+b)/2,.447),(.039,.058,.517),yaw)
                    elif pavilion:
                        # 双层折线绕出横向菱形，短柱顶在两道横档之间。
                        for side in S:
                            self.fit('frame','子柱',pt((a+b)/2+side*(b-a)*.349,.449),(.049,.065,.515),yaw)
                            self.bar('red','菱形折棂',pt((a+b)/2,.447+.257*side),pt(a+.151*(b-a),.447),.065,.048)
                            self.bar('red','菱形折棂',pt((a+b)/2,.447+.257*side),pt(b-.151*(b-a),.447),.065,.048)
                    else:
                        for side in S:
                            self.bar('wood','剑阁交叉栏',pt(a,.447+.267*side),pt(b,.447-.267*side),.060,.064)
                        self.fit('blue','交栏扣心',pt((a+b)/2,.447),(.145,.097,.145),yaw,P/4)
            fence((-w,edge,base),0,2*w,12 if pavilion else 8)
            for s in S:
                fence((s*w,edge,base),P/2,extension-self.d*.32,1)
        if not pavilion:
            for sign in S:
                for zz in (.213,1.425):
                    self.fit('blue','兵架束条',(sign*2*self.x/3,-self.y+.299,self.floor+zz),(2.035,.13,.117))
                for i in (-1,1):
                    xx=sign*2*self.x/3+i*.928
                    self.lathe('metal','兵架立柱包头',(xx,-self.y+.424,self.floor+1.617),
                               [(.083,0),(.084,.075),(.112,.101),(.102,.132),(.051,.191)],n=24)

    def plaques(self):
        if self.code=='002': return
        self.section('题匾收边与廊柱承托')
        boxes=[h.bbox(o) for o in self.src if o.get('构造') in ('题字','匾作')]
        box=h.bounds(v for b in boxes for v in (b[:3],b[3:]))
        w,t,ht=h.size(box)
        x,y,z=h.mid(box)
        # 只做匾身以外的新边木，所有笔迹、边款、原框保持原位。
        for s in S:
            zz=z+s*(ht/2+.033)
            xx=x+s*(w/2+.031)
            self.fit('red','匾座 · 大边',(x,y,zz),(w+.151,t+.062,.076))
            self.fit('frame','匾座 · 立梃',(xx,y,z),(.068,t+.056,ht-.002))
            self.fit('edge','匾座 · 掐金边',(x,box[1]-.031,zz),(w+.103,.011,.014))
            self.fit('blue','匾座 · 包角',(xx,box[1]-.035,zz),(.144,.024,.085))
            self.fit('edge','匾座 · 包角钉',(xx,box[1]-.045,zz),(.041,.019,.041),0,P/4)
        if self.code not in ('003','006','013'): return
        for sign in S:
            # 额下净空保持大于两米，柱顶束箍与梁下托头均以实测柱间净宽布置。
            x=sign*self.bay
            z=self.top-.425
            for n in range(2):
                r=self.d*(.516 if n else .508)
                self.lathe('metal','柱头箍',(x,-self.y,z-.132*n),[(r-.012,0),(r,.005),(r,.046),(r-.012,.054)],n=52)
            if self.code=='006':
                for s in S:
                    xt=x+s*.99
                    self.bar('wood','承托斜撑',(x,-self.y,self.top-.98),(xt,-self.y,self.top-.294),.135,.145)
                    self.fit('blue','顺枋托头',(xt,-self.y,self.top-.296),(.392,.183,.131))
                    self.fit('edge','托头金线',(xt,-self.y-.093,self.top-.308),(.377,.008,.015))

    def apply(self):
        self.unlock()
        self.platform()
        self.supports()
        self.flank()
        self.plaques()
        if self.code in ('002','010'): self.folding_screen()
        if self.code=='009': self.sunrise()
        if self.code=='005': self.objects_of_furnace()
        if self.code in ('013','014'): self.galleries()
        old=len(self.retired)
        if old: bpy.data.batch_remove(tuple(self.retired))
        self.pivot['R02院阁']=NOTES[self.code]
        self.pivot['设计']=self.pivot['设计']+'。'+NOTES[self.code]
        bpy.context.view_layer.update()
        return dict(design=NOTES[self.code],groups=self.counts,added=sum(self.counts.values()),
                    replaced=old,custom=len(self.saved),opened=self.openings)


def refine(code):
    return Workshop(str(code).zfill(3)).apply()

