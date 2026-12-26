"""对照两栋来源与 12 个分栋文件并出具离线检查表。"""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
P=R/'过程'
def rd(f):return json.loads(f.read_text('utf-8-sig'))
def digest(f):
    with open(f,'rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
gallery=rd(R/'清单.json')
assert digest(R/'复审.html')==gallery['html'] and gallery['views']==24
for k in ('104','001'):
    ref=rd(P/(k+'构件.json'))
    src=R.parent/'天剑殿与藏经阁_写实精修_V14'
    assert ref['source']==rd(src/'过程'/(k+'回读.json'))['sha']==digest(next(src.glob(k+' *.blend')))
    index=rd(R/'构件库'/(k+'.json'))
    assert len(index)==ref['objects'] and all('狮' not in n and '獅' not in n for n in index)
intro=['# 主要建筑重构 R01 · 逐栋复审','',
'[看整栋与正面](复审.html)　[十二栋总览](十二栋总览.png)　[八栋放样说明](八栋放样说明.md)　[两塔与两坊](双塔两坊放样说明.md)','',
'每栋可在 Blender 5.2.5 中独立打开。搬动时请连同本目录的「构件库」一起复制，保留相对位置。正面朝负 Y，单位为米。相册按单栋取景，各栋在图上的大小不代表实际比例。','',
'八栋重新放样开间、柱网、斗栱、门窗、台基和内陈。双塔保留原台座，重建七层塔身和屋面。朱木坊沿用原题额及彩绘。石坊保留原石雕中的檐部、题刻等 606 件，以原柱位重做承重石作和铺地。017 为全石构造，石狮来自原石坊。构件库排除了藏经阁的镇守石狮。','',
'| 编号与模型 | 外包宽 × 深 × 高（米） | 檐数 | 网格实例 | 去重网格 | 展开面数 | 原图 |',
'|---|---:|---:|---:|---:|---:|---|']
rows=[]
for b in gallery['buildings']:
    k=b['code']
    m=rd(P/(k+'回读.json'))
    a=m['audit']
    assert m['reopened'] and m['code']==k and m['sha']==b['sha'] and m['deps']==b['deps']
    assert sorted(a['stock'])==sorted(b['deps'])
    assert all(abs(hi-lo-y)<.0002 for lo,hi,y in zip(a['bounds'][:3],a['bounds'][3:],a['size']))
    assert 8<a['size'][0]<35 and 3<a['size'][1]<35 and 7<a['size'][2]<65
    if k<'015':
        assert a['max_joint_mm']<=.02 and a['max_offset_mm']<.1
        assert a['roles']['门环']*3==a['roles']['格扇']
        assert a['leaf_min_width_m']>.21 and a['leaf_height_m']>1.95
    for v in b['views'].values():assert v['source']==m['sha'] and v['config']['exposure']==0
    size=' × '.join('%.2f'%v for v in a['size'])
    intro.append(f"| [{k} {b['title']}](<{m['file']}>) | {size} | {a['eaves']} | {a['objects']:,} | {a['meshes']:,} | {a['faces']:,} | [整栋](校样/{k}_整栋.png) · [正面](校样/{k}_正面.png) |")
    rows.append(a)
assert len(rows)==12
intro+=['','## 核验范围','',
'读回每个模型，核对网格、题额、材质依赖和柱位。殿堂院阁另外检查门扇、衔环、踏步与柱脚柱头。整栋与正面均为重新打开成品后拍摄，测试光、地面和相机只在出图进程中存在。各项参数与文件指纹见[清单](清单.json)。','',
 '整栋图只用于判断比例、构造和整体材色。校样纹理上限为 1024，017 石牌坊的校样上限为 2048。大件校样按原图在 D 盘生成临时纹理层级，核对坐标后复用形状完全一致的构件。原始贴图仍在交付文件中。要判断木口和窄棱，请另看 [V14 同机位近景](../天剑殿与藏经阁_写实精修_V14/复审.html)。','',
'表中的展开面数按每次网格实例计数，单位为 Blender 原生多边形。重复构件共用网格。这批属于近看和造型评审用的高精度源文件，尚未做游戏端分级、碰撞、性能或场地复核。未改动原件，未加老化、批量烘焙、导入 Unity 或发布。字体与贴图商用权待核。']
(R/'逐栋核验.md').write_text('\n'.join(intro)+'\n',encoding='utf8')
print('Validated',len(rows),'instances',sum(x['objects'] for x in rows))
