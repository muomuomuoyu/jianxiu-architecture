"""只读核对 Blender 的回读记录、三版机位与原件指纹，写交付目录与清单。"""
from pathlib import Path
import hashlib, json, os, sys
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from functools import lru_cache
from PIL import Image
root=Path(__file__).resolve().parent
p=root/'过程'
r1=root.parent/'主要建筑重构_R01'
v14=root.parent/'天剑殿与藏经阁_写实精修_V14'
codes='002 003 005 006 009 010 013 014 015 016 017 018'.split()
labels='文渊斋 问道院悬殿 炼丹堂 传功堂 朝阳院 落霞院 百兵阁 东崖栖霞阁 镇山剑塔 凌云塔 天剑宗全石雕牌坊 山门朱木坊'.split()
versions=['原件','R01','R02']
angles=('整栋','近景')
def read(f):return json.loads(f.read_text('utf-8-sig'))
@lru_cache(maxsize=256)
def sha(f):
    with open(f,'rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def match(f,digest):
    assert f.is_file() and sha(f)==digest,str(f)
    return digest
def pagecheck(f,dim):
    with Image.open(f) as im:
        assert im.format=='PNG' and im.size==dim,(f,im.size,dim)
        im.verify()
    return sha(f)
def compare(board,path,offset):
    with Image.open(path) as im:
        w,h=im.size
        assert im.mode==board.mode=='RGB'
        for j in range(0,h,64):
            j1=min(j+64,h)
            if im.crop((0,j,w,j1)).tobytes()!=board.crop((offset,122+j,offset+w,122+j1)).tobytes():
                raise AssertionError((str(path),'原图与并排图像素不符',j))
def entry(k,name):
    src=read(p/(k+'_inspect.json'))
    r=read(p/(k+'_回读.json'))
    before=read(p/(k+'_制作.json'))
    mid=read(r1/'过程'/(k+'回读.json'))
    assert r['reopened'] and r['sha']==before['sha']
    assert mid['sha']==r['sourceSha'] and mid['file']==r['source']
    assert mid['deps']==r['deps']
    for dep,ref in r['deps'].items():
        match(root/'构件库'/dep,ref)
        match(r1/'构件库'/dep,ref)
    match(root/'成品.py',r['driver'])
    match(root/'材作深化.py',r['craft'])
    match(root/('院阁深化.py' if k<'015' else '塔坊深化.py'),r['script'])
    a=r['audit'];b=r['baseline']
    for field in ('objects','meshes','faces','posts','eaves','plaque','geometrySlots','overrides'):
        assert a[field]==before['audit'][field],(k,field)
    for field in ('posts','eaves','plaque'):
        assert a[field]==b[field]==mid['audit'][field],(k,field)
    assert a['overrides']==sum(r['changes']['materials']['swaps'].values())>0
    assert a['faces']>b['faces'] and a['objects']>b['objects']
    sources=[(Path(src['source']),src['sha']),(r1/mid['file'],mid['sha']),(root/r['file'],r['sha'])]
    for f,ref in sources:match(f,ref)
    configs=read(p/(k+'_镜位.json'))
    packs={}
    for view in angles:
        prefix=k+'_'+view
        photos={}
        config=None
        for ver,(f,ref) in zip(versions,sources):
            if '--pair' in sys.argv and ver=='R01':continue
            tag=prefix+'_'+ver
            shot=read(p/(tag+'.json'))
            assert Path(shot['source']).resolve()==f.resolve() and shot['sha']==ref,(k,view,ver)
            assert all(shot['config'][key]==val for key,val in configs[view].items()),tag
            if config is None:config=shot['config']
            assert config==shot['config'],tag
            assert config['samples']==14 and config['exposure']==0 and config['sensor']==36 and config['world']==.69 and config['sun']==2.2
            assert shot['texture_limit']==('2048' if k=='017' else '1024')
            if view=='整栋':assert .1<shot['frame']<.999,(tag,shot['frame'])
            assert shot['offset'][2]==0 and (ver=='原件' or not any(shot['offset']))
            pic=Path('校样')/(tag+'.png')
            assert pagecheck(root/pic,(config['w'],config['h']))==shot['image'],tag
            with Image.open(root/pic) as png:
                assert png.mode=='RGB'
                pixels=np.asarray(png,dtype=np.int16)
                red,green,blue=pixels.transpose((2,0,1))
                flagged=int(np.count_nonzero((np.minimum(red,blue)>green+68)&(red>140)&(blue>140)))
                assert flagged<100,(tag,'请检查疑似缺图颜色',flagged)
                assert np.ptp(green)>55,(tag,'画面缺少层次')
                del pixels,red,green,blue
            photos[ver]=dict(pic=pic.as_posix(),sha=shot['image'],device=shot['device'],offset=shot['offset'],frame=shot['frame'],texture_limit=shot['texture_limit'],magentaCandidates=flagged)
        assert len(set(img['sha'] for img in photos.values()))==(2 if '--pair' in sys.argv else 3)
        pair=Path('对照')/(prefix+'.png')
        w,h=config['w'],config['h']
        digest=pagecheck(root/pair,(2*w+76,h+154))
        with Image.open(root/pair) as board:
            compare(board,root/photos['原件']['pic'],32)
            compare(board,root/photos['R02']['pic'],w+44)
        packs[view]=dict(config=config,versions=photos,pair=pair.as_posix(),sha=digest)
    return dict(code=k,name=name,file=r['file'],sha=r['sha'],deps=r['deps'],sourceOriginal=src['source'],shaOriginal=src['sha'],shaR01=mid['sha'],design=r['changes']['design'],baselineFaces=b['faces'],audit=a,pairs=packs)
def main():
    references={}
    for code in ('001','104'):
        meta=read(r1/'过程'/(code+'构件.json'))
        f=next(v14.glob(code+'*.blend'))
        references[code]=dict(v14=f.name,sourceSha=match(f,meta['source']),libSha=match(root/'构件库'/(code+'.blend'),meta['sha']))
    key=(v14/'清单.js').read_text('utf8').strip().split('=',1)[1].strip().rstrip(';')
    assert len(json.loads(key)['shots'])==17
    print('V14 x 2 verified')
    values=[]
    for k,name in zip(codes,labels):
        if len(sys.argv)>1 and k not in sys.argv[1:]:continue
        row=entry(k,name)
        values.append(row)
        print(k,'OK',row['file'],row['audit']['objects'],flush=True)
    if len(values)<len(codes) or '--pair' in sys.argv:return
    assert len(list(root.glob('*.blend')))==12
    assert len(list((root/'校样').glob('*.png')))==72
    groups=['01_书斋与堂殿.png','02_庭院与楼阁.png','03_双塔与牌坊.png']
    sheets={f:pagecheck(root/'对照'/f,dim) for f,dim in zip(groups,((2600,1114),(2600,1317),(2600,1387)))}
    total=sum(x['audit']['faces'] for x in values)
    base=sum(x['baselineFaces'] for x in values)
    joints=max(x['audit'].get('max_joint_mm',0) for x in values)
    offsets=max(x['audit'].get('max_offset_mm',0) for x in values)
    manifest=dict(versions=versions,calibration=references,buildings=values,sheets=sheets,faces=total,baseFaces=base,maxJointMm=joints,maxOffsetMm=offsets)
    (root/'清单.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
    md=['# 天剑宗主要建筑重构 R02','',
        '[逐栋滑动与并排复审](复审.html)　[书斋与堂殿](对照/01_书斋与堂殿.png)　[庭院与楼阁](对照/02_庭院与楼阁.png)　[双塔与牌坊](对照/03_双塔与牌坊.png)','',
        '以双匾天剑殿和迎泽式藏经阁的 [V14](../天剑殿与藏经阁_写实精修_V14/复审.html) 为材作与样式参照。已核对两栋母本及分离构件库的 SHA-256。R01 已重放柱网和屋盖，本次从 R01 的独立文件继续深化。十二栋均待视觉验收。','',
        '在 Blender 5.2.5 LTS 中打开本级的模型。搬动模型时一起复制同级「构件库」并保持相对路径。017 全石雕牌坊使用本坊的石雕和守狮。构件库不含 104 镇守石狮。','',
        '院阁用材分为两组。东崖栖霞阁保留藏经阁的绿琉璃 B 和蜜釉剪边，另七栋参照天剑殿的烟青瓦色，在副本的对象槽上换用独立瓦材。朱漆 A、素榉 B 与绿琉璃 B 的母材均保留。','',
        '| 模型 | 宽 × 深 × 高（米） | 展开面数 | R02 调整 | 左原件、右 R02 |','|---|---:|---:|---|---|']
    for row in values:
        a=row['audit'];k=row['code']
        size=' × '.join(f'{v:.2f}' for v in a['size'])
        md.append(f"| [{k} {row['name']}](<{row['file']}>) | {size} | {a['faces']:,} | {row['design'].rstrip('。')} | [整栋](对照/{k}_整栋.png) · [近景](对照/{k}_近景.png) |")
    md+=['','## 核验范围','',
        '逐栋重新打开保存后的模型，核对构件库链接、网格与材质槽、题额、檐数、柱位及外包尺寸。原件、R01 和 R02 分别依据开工记录、R01 回读和 R02 制作记录复核 SHA-256。每张 PNG 也已核对尺寸与文件指纹。24 张并排图的两边逐像素对应原始出图。','',
        f'有木构接点记录的十一栋中，最大接点误差为 {joints:.3f} 毫米，最大偏移为 {offsets:.3f} 毫米。石坊单独核对四柱三间、五楼和石额。展开面数按实例累计 Blender 多边形，R01 共 {base:,} 面，R02 共 {total:,} 面，增加 {(total/base-1):.2%}。这不代表游戏端的三角形预算。','',
        '每栋整栋和近景各设一台相机，三版共用位置、旋转、焦距、画幅、采样、随机种子、中性测试光、曝光和显示设置。原件按柱网与檐口中线仅作水平平移，未缩放，017 使用全石雕校正版。不同建筑各自取景，不要跨栋按画面大小比较尺度。','',
        '相机、地面和临时光只在出图进程中存在。Cycles 14 采样，AgX 默认显示，曝光 0，测试纹理上限 1024，017 为 2048。成品保留原始贴图。细小木纹、窄棱和高光请结合源文件复核。','',
        '本批交付高精度外观模型和静态开扇。未做全场地拼装、动态碰撞、门扇交互、运行时分级或性能验收。未做岁候、烘焙、Unity 导入或发布。字体与贴图商用权待核。','',
        '[院阁工艺说明](院阁说明.md)　[塔坊工艺说明](塔坊说明.md)　[核验数据与机位参数](清单.json)']
    (root/'核验.md').write_text('\n'.join(md)+'\n',encoding='utf8')
    print('VERIFIED',len(values),'models, 72 views, 24 pixel pairs, 3 sheets',base,total,joints,offsets)
if __name__=='__main__':main()
