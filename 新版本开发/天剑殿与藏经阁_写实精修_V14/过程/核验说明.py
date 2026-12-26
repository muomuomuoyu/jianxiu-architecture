"""Assemble the V14 review note exclusively from the saved model and image checks."""
from pathlib import Path
import math
import json

P=Path(__file__).parent.resolve()
O=P.parent
V=O.with_name(O.name[:-2]+'13')/'过程'

def get(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

houses={'001':'天剑殿','104':'藏经阁'}
verified=get(P/'总核验.json')
trends=verified['trend']
readbacks={k:get(P/(k+'回读.json')) for k in houses}
a={k:r['audit'] for k,r in readbacks.items()}
before={k:get(V/(k+'回读.json'))['audit'] for k in houses}
meshes={k:r['arc']['meshes'] for k,r in readbacks.items()}
profiles=get(P/'窄棱剖线.json')
inner=get(P/'内侧剖线.json')
measurements=get(P/'局部对比.json')
assert len(verified['views'])==10 and len(verified['macros'])==2 and len(verified['targets'])==5
assert len(verified['plates'])==13 and len(measurements)==18
assert sum(r['joins'] for r in a.values())==18750
assert sum(r['risen'] for r in a.values())==117
assert all(not any(x['worse13'] for x in meshes[k].values()) and not r['added'] and not r['addedFaces'] for k,r in a.items())

def prior(k,key):
    return trends[k][key]['priorUp']

def recovered(k,key):
    return len(trends[k][key]['backToV12'])

def falling(k,key):
    return sum(meshes[k][n][key+'AfterDeg']<meshes[k][n][key+'BeforeDeg'] for n in prior(k,key))

def change(d):
    return '下降' if d<0 else '升高' if d>0 else '持平'

tj='001'
key='turnDiffRms'
sample=inner['angles']
selected=sorted(prior(tj,key),key=lambda n:meshes[tj][n]['turnDiffRmsV12Deg']-meshes[tj][n]['turnDiffRmsBeforeDeg'])
assert len(selected)==19 and selected[0]==inner['mesh']
e_total=sum(len(prior(k,'lipDiffRms')) for k in houses)
e_back=sum(recovered(k,'lipDiffRms') for k in houses)
assert e_total==38
outline=profiles['104']
endpoint=verified['targets']['104_端头'][1]['sample']
assert endpoint['mesh']==outline['mesh'] and endpoint['vertex']==outline['referenceVertex']['vertex']
move=outline['referenceVertex']['distanceMM']
assert math.isclose(math.hypot(*outline['referenceVertex']['deltaMM']),move,abs_tol=1e-8)
count=sum(r['better13'] for r in a.values())
hits=[r for group in meshes.values() for r in group.values() if r['lipPeakV12Deg']>r['lipPeakV11Deg']]
assert len(hits)==17 and sum(r['objects'] for r in hits)==117
fell=sum(r['lipPeakAfterDeg']<r['lipPeakBeforeDeg'] for r in hits)
assert all(r['lipPeakAfterDeg']<=min(r['lipPeakBeforeDeg'],r['lipPeakV11Deg']) for r in hits)
text=[
'# 天剑殿与藏经阁 · 写实精修 V14','',
'[打开 17 组同机位对比](复审.html)　'+'　'.join(f"[{houses[k]}模型](<{Path(r['target']).name}>)" for k,r in readbacks.items()),'',
'本版待视觉复审。左为 V13，右为 V14。先看[藏经阁侧影](端头侧影_同机位.png)左边缘转弯的地方，再看[天剑殿内侧弧线](内侧波动实测.png)。切回[朱漆与素榉](藏经阁木口_同机位.png)和[背光木纹](背光_同机位.png)，最后退到整排斗栱，检查局部的亮斑与木丝在正常视距下是否自然。','',
'复审页默认打开藏经阁侧影。切到天剑殿可查看新增的内侧近拍。按 E 定位窄棱，D 定位木纹，R 定位反光，按住空格临时查看 V13。按 0 复位，按 I 查看对比图、实测数据和面数。','',
'## 内侧曲线和外棱波动','',
f"天剑殿有 19 个网格在 V13 的内侧波动高于 V12。这次其中 {falling(tj,key)} 个较 V13 下降，{recovered(tj,key)} 个回到 V12 或更低。上轮增幅最大的青黛栱臂从 V12 的 {sample[0]:.6f}° 变为 V13 的 {sample[1]:.6f}°，本版为 {sample[2]:.6f}°。两栋上轮外棱波动升高的 {e_total} 个网格中，{e_back} 个回到 V12 或更低。",'',
 '天剑殿还剩两处内侧波动略高于 V12。8dd28ac5f52c6a6.001 从 V13 的 0.288908° 降至 0.283188°，比 V12 高 0.000364°。86d0ea39fef6abc.001 从 0.217235° 降至 0.214757°，比 V12 高 0.000600°。这两件仍沿用原分段。','',
'沿原有分段逐点复测相邻转角之差，取均方根。数值越低，表示各段转折越均匀。内侧取横截面各条线段方向的中位数，外棱分别跟踪两侧窄边。全栋数值按采样段和构件实例加权，右边三列只统计上轮波动加大的独立网格。','',
'| 建筑与位置 | V12 | V13 | V14 | V13 曾升高 | 较 V13 下降 | 仍高于 V12 |',
'|---|---:|---:|---:|---:|---:|---:|']
for k,h in houses.items():
    for m,label in [('turnDiffRms','内侧'),('lipDiffRms','外棱')]:
        v12,v13,v14=before[k][m+'BeforeDeg'],before[k][m+'AfterDeg'],a[k][m+'AfterDeg']
        text.append(f"| {h} · {label} | {v12:.5f}° | {v13:.5f}° | {v14:.5f}° | {len(prior(k,m))} | {falling(k,m)} | {len(trends[k][m]['stillAboveV12'])} |")
text+=['',
'## 极近距离的短折线','',
f"两栋共检查 {sum(r['pieces'] for r in a.values()):,} 个构件实例。沿用原有分段调整顶点，未增加顶点或面。18,750 处原接点中，{count:,} 处角度减小，其余持平。藏经阁[端头](窄边_同机位.png)的起点 {endpoint['vertex']} 本轮位移为 {move:.4f} 毫米。两版端头共用拍摄坐标。",'',
'| 建筑 | 改动 / 检查网格 | 双侧窄棱峰值 | 内侧峰值 | 原接点减小 / 检查 | 最大位移 | 整栋独立网格面数 |',
'|---|---:|---:|---:|---:|---:|---:|']
for k,h in houses.items():
    r=a[k]
    text.append(f"| {h} | {r['changedMeshes']} / {r['meshes']} | {r['lipPeakBeforeDeg']:.4f}° → {r['lipPeakAfterDeg']:.4f}° | {r['peakTurnBeforeDeg']:.4f}° → {r['peakTurnAfterDeg']:.4f}° | {r['better13']:,} / {r['joins']:,} | {r['peakMM']:.4f} mm | {readbacks[k]['native']['counts']['unique_faces']:,}，未变 |")
text+=['',
f"[17 项复测](17处窄棱实测.png)跟踪 V12 较 V11 窄棱峰值升高的网格，共涉及 117 个构件实例。本版其中 {fell} 项较 V13 下降，{17-fell} 项持平，均未超过 V11。[同一组顶点的剖线](窄棱实测.png)固定在 V13 各栋转角最大的窄棱。全栋最尖的位置可能随修整转移，剖线图只显示同一条棱。",'',
'[原接点近拍](原接点_同机位.png)对准原有分段的交界位置。表中原接点按构件实例计数，共用网格会重复计算。网格峰值和整体波动下降时，单个小段仍可能有起伏。保留了原有台肩和有限分段，在极近距离或掠射光下仍可能看见短折线。','',
'## 木构反光和纹理','',
'长纹、斜切和木口使用同一组随构件走向延伸的纤维。沿弦切面减弱拉伸的纹理，叠加细木丝，接近端面时逐渐收弱。顺纹反光和漆层粗糙度分别调整，让青黛、退朱、柱漆与素榉有不同的反光宽度。保留藏经阁朱漆端面的封漆，沿用内嵌木纹贴图，每种材质新增一次程序纹理采样。','',
'[柱漆与横枋](柱漆_同机位.png)　[天剑殿木构](001木构_同机位.png)　[藏经阁木构](104木构_同机位.png)　[补间铺作](补间_同机位.png)　[两栋朱漆木口](木口_同机位.png)','',
'## 天剑殿 19 个内侧网格复测','',
'按 V13 相对 V12 的增幅排序。每行对应一个独立网格，最后一列显示 V14 相对 V12 的差值。','',
'| 网格 | V12 | V13 | V14 | 较 V13 | 较 V12 |',
'|---|---:|---:|---:|---:|---:|']
for name in selected:
    r=meshes[tj][name]
    x,y,z=r['turnDiffRmsV12Deg'],r['turnDiffRmsBeforeDeg'],r['turnDiffRmsAfterDeg']
    text.append(f"| {name} | {x:.6f}° | {y:.6f}° | {z:.6f}° | {change(z-y)} | {z-x:+.6f}° |")
text+=['',
'## 同机位局部取样','',
'下表在两版原图取相同范围，比较亮度的第 90 百分位和每块 8 × 8 像素亮度标准差的均方根。前者反映较亮区域的明暗，后者反映局部对比。取值为画面亮度 0 至 255，轮廓、纹理和光照都会影响结果，无法据此单独判断材料反射率或真实感。','',
'| 取样区域 | 较亮区域 V13 → V14 | 局部对比 V13 → V14 | 对比变化 |','|---|---:|---:|---:|']
for row in measurements:
    x,y=row['old'],row['new']
    text.append(f"| {row['shot']} · {row['role']} | {x['p90Y']:.2f} → {y['p90Y']:.2f} | {x['rms']:.2f} → {y['rms']:.2f} | {row['rmsChangePct']:+.1f}% |")
text+=['',
'## 校样依据与使用范围','',
'只处理双匾天剑殿和迎泽式藏经阁的独立副本。完好态沿用朱漆 A、素榉 B、绿琉璃 B，未改屋瓦和题字，未加老化或岁候。重新打开两栋完整文件，核对原有几何、形态键、内嵌贴图、材质连接与拍摄参数。','',
'10 组建筑画面和 7 组单件近拍共 34 张校样。原有 16 个机位的 V13 图和拍摄记录与上版逐一核对后沿用，天剑殿内侧补拍了两版。每组固定相机、构件、曝光、色彩设置与采样种子。近拍使用独立中性测试台，受光与实际檐下有差别。拼版未单独改动任一侧的颜色、亮度或锐度。','',
'正式灯光、氛围、曝光与调色留给用户。未批量烘焙、导入 Unity 或发布。104 镇守石狮受 CC BY-NC 4.0 限制，不可商用。贴图与字体仍需独立核权。','',
'[整栋和机位核验记录](过程/总核验.json)　[天剑殿回读](过程/001回读.json)　[藏经阁回读](过程/104回读.json)　[局部取样记录](过程/局部对比.json)']
(O/'复审说明.md').write_text('\n'.join(text)+'\n',encoding='utf8')
print('NOTE',len(text),'lines')
