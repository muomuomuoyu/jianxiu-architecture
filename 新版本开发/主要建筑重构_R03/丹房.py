"""炉座以东山原垂带为准，檐下铜罩挂于穿枋，多孔外缘通气。"""
import 殿阁 as base
from math import sin,cos,pi
import bpy
import hashlib
from pathlib import Path
from mathutils import Matrix as M
import 重构 as old

def refine(code):
    assert code=='005'
    data=base.refine(code)
    bpy.context.view_layer.update()
    east=[o for o in base.group.objects if old.bbox(o)[0]>0]
    assert len(east)==2
    for o in east:o.matrix_world=M.Translation((.112,.881,0))@o.matrix_world
    bpy.context.view_layer.update()
    front=min(old.bbox(o)[1] for o in east)
    bound=max(old.bbox(o)[4] for o in base.src if o.get('构造') in ('垂带石','踏步') and old.bbox(o)[3]>7.7)
    assert front-bound>.18
    base.section('药作 · 铜罩提梁与透气叶窗')
    h=base.h
    w=h.Work()
    for s in (-1,1):
        x=s*2.99825;y=-5.166
        # 敞口空腹的铜皮，内沿收至喉口，顶部一圈气窗。四根吊杆落在同一对担梁。
        def point(r,a,z):return (x+r*cos(a),y+r*sin(a),z)
        outer=[(.545,2.503),(.55,2.56),(.487,2.619),(.384,2.669),(.298,2.742),(.207,2.879),(.197,2.99)]
        def shell(seq,n,key):
            for i in range(n):
                rings=[[point(r,a,z) for a in (2*pi*i/n,2*pi*(i+1)/n)]+[point(r-.018,a,z) for a in (2*pi*(i+1)/n,2*pi*i/n)] for r,z in seq]
                w.loft(rings,key)
        shell(outer,16,'bronze')
        shell([(.56,2.51),(.56,2.539)],16,'gold')
        shell([(.211,2.935),(.213,2.964)],16,'gold')
        for i in range(8):
            a=pi*i/4
            for (r,z),(R,Z) in zip(outer,outer[1:]):
                w.beam(point(r,a,z),point(R,a,Z),.023,.024,'gold',8)
        for i in range(16):
            a=pi*i/8
            w.beam(point(.181,a,2.975),point(.181,a,3.193),.026,.028,'bronze')
            w.beam(point(.184,a,2.982),point(.184,a+pi/8,3.182),.013,.018,'bronze')
        w.lathe(x,y,[(3.162,.19),(3.18,.261),(3.21,.233),(3.241,.191),(3.331,.069),(3.387,.074),(3.429,.019)],'bronze',24)
        w.lathe(x,y,[(3.177,.261),(3.192,.254)],'gold',24)
        for j in (-1,1):
            u=x+j*.342
            w.box(u,-5.084,4.177,.11,1.103,.139,'beam')
            w.box(u,-4.78,4.294,.134,.198,.164,'bronze')
            w.beam((u,-4.821,4.098),(u,-5.453,4.11),.089,.099,'bronze')
            for v in (-1,1):
                yy=y+v*.339
                w.beam((u,yy,2.597),(u,yy,4.121),.022,.023,'iron',10)
                for z in (2.647,3.93,4.084):
                    w.lathe(u,yy,[(z-.041,.014),(z-.027,.028),(z+.026,.028),(z+.043,.015)],'bronze',12)
    base.make('鼎上悬罩、弦纹、叶窗与提杆',w,.001)
    data['design']='东高西低两座八角炉楼，券石炉门和八脊雨罩。东炉退让侧阶，正面双鼎上方增设铜皮悬罩与透气叶窗。'
    data['clearance']=round(front-bound,4)
    data['baseScript']=hashlib.sha256(Path(base.__file__).read_bytes()).hexdigest()
    return data
