"""只读核对 Blender 的回读记录、两版机位与原件指纹，写交付目录与清单。"""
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
versions=['R02','R03']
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
r2=root.parent/'主要建筑重构_R02'
def entry(k,name):
    r=read(p/(k+'_回读.json'))
    before=read(p/(k+'_制作.json'))
    mid=read(r2/'过程'/(k+'_回读.json'))
    assert r['reopened'] and r['sha']==before['sha']
    assert mid['sha']==r['sourceSha'] and mid['file']==r['source']
    assert mid['deps']==r['deps']
    for dep,ref in r['deps'].items():
        match(root/'构件库'/dep,ref)
        match(r2/'构件库'/dep,ref)
    match(root/(r['script']+'.py'),r['scriptSha'])
    if k=='005':
        match(root/'殿阁.py',r['changes']['baseScript'])
        assert r['changes']['clearance']>.18
    a=r['audit'];b=r['baseline']
    for field in ('objects','meshes','faces','uniqueFaces','materials','signature','text','missingAxes'):
        assert a[field]==before['audit'][field],(k,field)
    assert a['text']==b['text'] and not a['missingAxes'] and a['signature']!=b['signature']
    assert b['objects']==mid['audit']['objects'] and b['faces']==mid['audit']['faces']
    assert all(abs(q-z)<.002 for q,z in zip(a['bounds'],before['audit']['bounds']))
    sources=[(r2/mid['file'],mid['sha']),(root/r['file'],r['sha'])]
    for f,ref in sources:match(f,ref)
    configs=read(p/(k+'_镜位.json'))
    orig=read(r2/'过程'/(k+'_镜位.json'))
    packs={}
    for view in angles:
        assert all(configs[view][label]==orig[view][label] for label in ('pos','rot','lens','w','h'))
        assert configs[view]['sensor']>=36
        if view=='近景':assert configs[view]['sensor']==36
        prefix=k+'_'+view
        photos={}
        config=None
        for ver,(f,ref) in zip(versions,sources):
            tag=prefix+'_'+ver
            shot=read(p/(tag+'.json'))
            assert (root.parents[1]/shot['source']).resolve()==f.resolve() and shot['sha']==ref,(k,view,ver)
            assert all(shot['config'][key]==val for key,val in configs[view].items()),tag
            if config is None:config=shot['config']
            assert config==shot['config'],tag
            assert config['samples']==14 and config['exposure']==0 and config['world']==.69 and config['sun']==2.2
            assert shot['texture_limit']==('2048' if k=='017' else '1024')
            if view=='整栋':assert .1<shot['frame']<.999,(tag,shot['frame'])
            assert not any(shot['offset'])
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
        assert len(set(img['sha'] for img in photos.values()))==2
        pair=Path('对照')/(prefix+'.png')
        w,h=config['w'],config['h']
        digest=pagecheck(root/pair,(2*w+76,h+154))
        with Image.open(root/pair) as board:
            compare(board,root/photos['R02']['pic'],32)
            compare(board,root/photos['R03']['pic'],w+44)
        packs[view]=dict(config=config,versions=photos,pair=pair.as_posix(),sha=digest)
    return dict(code=k,name=name,file=r['file'],sha=r['sha'],deps=r['deps'],source=mid['file'],shaR02=mid['sha'],design=r['changes']['design'],baselineFaces=b['faces'],originalBounds=b['bounds'],audit=a,pairs=packs)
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
    if len(values)<len(codes):return
    assert len(list(root.glob('*.blend')))==12
    assert len(list((root/'校样').glob('*.png')))==48
    groups=['01_书斋与堂殿.png','02_庭院与楼阁.png','03_双塔与牌坊.png']
    sheets={f:pagecheck(root/'对照'/f,dim) for f,dim in zip(groups,((2600,1114),(2600,1317),(2600,1387)))}
    total=sum(x['audit']['faces'] for x in values)
    base=sum(x['baselineFaces'] for x in values)
    for k in codes:
        with Image.open(root/'缩略图'/(k+'.png')) as im:
            assert max(im.size)==432
            im.verify()
    widen={x['code']:x['pairs']['整栋']['config']['sensor'] for x in values if x['pairs']['整栋']['config']['sensor']>36}
    manifest=dict(versions=versions,calibration=references,buildings=values,sheets=sheets,faces=total,baseFaces=base,wholeSensorMm=widen)
    (root/'清单.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
    md=['# 天剑宗主要建筑重构 R03 ｜ 形制复审','',
        '[逐栋滑动与并排复审](复审.html)　[书斋与堂殿](对照/01_书斋与堂殿.png)　[庭院与楼阁](对照/02_庭院与楼阁.png)　[双塔与牌坊](对照/03_双塔与牌坊.png)','',
        '每栋均由 R02 另存建模。天剑殿双匾版与藏经阁 V14 用作木构、瓦作、色彩和比例的参照。移动单体时请一并保留同目录的「构件库」。017 石牌坊为独立石作。','',
        '| 单体与模型 | 外包尺寸，米 | 展开面数 | 本轮改动 | 左 R02，右 R03 |',
        '| --- | --- | ---: | --- | --- |']
    for row in values:
        k=row['code'];a=row['audit']
        size=' × '.join(f'{v:.2f}' for v in a['size'])
        md.append(f"| [{k} {row['name']}](<{row['file']}>) | {size} | {a['faces']:,} | {row['design'].rstrip('。')} | [整栋](对照/{k}_整栋.png) · [近景](对照/{k}_近景.png) |")
    md+=['','## 场地变化','','按原点和朝向比较两版外包框。正数表示向该侧伸出，负数表示收进，单位为米。外包框包括飞檐、台阶和塔刹。','',
        '| 单体 | 西 | 东 | 正面 | 背面 | 顶部 |',
        '| --- | ---: | ---: | ---: | ---: | ---: |']
    for row in values:
        b=row['originalBounds'];a=row['audit']['bounds']
        delta=(b[0]-a[0],a[3]-b[3],b[1]-a[1],a[4]-b[4],a[5]-b[5])
        numbers=' | '.join(f'{v:+.2f}' if abs(v)>=.005 else '—' for v in delta)
        md.append(f"| {row['code']} {row['name']} | {numbers} |")
    md+=['','## 核验范围','',
        '每个文件经 Blender 5.2.5 LTS 独立回读。核对了对象、几何数量、外包尺寸、木纹方向属性、题字、相对依赖及 R02 和两栋母本的 SHA-256。48 张校样均可解码，24 张并排图逐像素对回两侧原图。更多数据见 [清单](清单.json)。','',
        '整栋和近景都沿用 R02 的相机位置、旋转、焦距及分辨率。为避免新增构件出画，以下整栋机位在两版同步扩大感光宽度，其余沿用 36 mm。近景全部沿用 36 mm。','',
        '、'.join(k+' 为 '+format(mm,'.2f')+' mm' for k,mm in widen.items())+'。','',
        '测试图使用 Cycles、14 采样与降噪、中性日光、灰底、AgX 和零曝光。校样纹理上限为 1024，017 为 2048。模型保留源贴图，未保存测试灯光、地面和相机。未新增岁候或移用 104 石狮。','',
        f'按对象展开的基础多边形由 {base:,} 变为 {total:,}，变幅 {(total/base-1)*100:+.1f}%。这里按实例重复计数，未展开修改器。数据仅描述源模型，运行性能另需验证。','',
        '本轮用于形制与材质复审。新增院墙、亭廊、月台、炉楼和牌坊侧翼均需校核场地净空。尚未进行地形落位、角色碰撞、导航、Unity 验证或商业授权清查。未批量烘焙或发布。']
    (root/'核验.md').write_text('\n'.join(md)+'\n',encoding='utf8')
    print('VERIFIED',len(values),'models, 48 views, 24 pixel pairs, 3 sheets',base,total,widen)
if __name__=='__main__':main()
