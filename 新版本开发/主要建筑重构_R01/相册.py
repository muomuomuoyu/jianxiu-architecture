"""R01 校样审计和纯本地图录。先运行拼版.ps1，清单会一并登记总览。"""
from pathlib import Path
from hashlib import file_digest
import json
import math
import re
from PIL import Image

ROOT = Path(__file__).resolve().parent
CODES = '002 003 005 006 009 010 013 014 015 016 017 018'.split()
ANGLES = ('整栋', '正面')


def verify(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(path):
    with path.open('rb') as f:
        return file_digest(f, 'sha256').hexdigest()


def read(path):
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    verify(isinstance(data, dict), f'记录不是对象 {path.name}')
    return data


def png(path):
    with Image.open(path) as im:
        verify(im.format == 'PNG', f'校样格式错误 {path.name}')
        im.verify()
    with Image.open(path) as im:
        im.load()
        verify(im.mode in ('RGB', 'RGBA'), f'校样缺少 RGB 颜色 {path.name}')
        verify(any(hi > lo for lo, hi in im.getextrema()[:3]), f'校样没有可见层次 {path.name}')
        if im.mode == 'RGBA':
            verify(im.getextrema()[3][1] > 0, f'校样完全透明 {path.name}')
        return im.size


def building(code, library_hashes):
    report_path = ROOT / '过程' / f'{code}回读.json'
    r = read(report_path)
    verify(str(r['code']).zfill(3) == code, f'编号不匹配 {code}')
    title = r['title']
    verify(isinstance(title, str) and title.strip(), f'缺少名称 {code}')
    design = r['design']
    verify(isinstance(design, str), f'缺少设计说明 {code}')
    name = r['file']
    model = ROOT / name
    verify(Path(name).name == name and model.suffix.lower() == '.blend'
           and model.resolve().parent == ROOT and model.stat().st_size > 0,
           f'模型不在本版目录中或为空 {code}')
    digest = sha(model)
    verify(digest == r['sha'].lower(), f'模型与回读指纹不匹配 {code}')
    verify(r.get('reopened', True) is True, f'缺少完整模型回读 {code}')
    dependencies = r.get('deps', {})
    for lib, signature in dependencies.items():
        verify(library_hashes.get(lib) == signature, f'构件与模型回读指纹不匹配 {code}/{lib}')
    audit = r['audit']
    size = audit['size']
    verify(isinstance(size, list) and len(size) == 3 and
           all(type(x) in (float, int) and math.isfinite(x) and x > 0 for x in size),
           f'模型外包尺寸不正确 {code}')
    obj = audit.get('objects')
    count = obj if type(obj) is int and obj > 0 else None
    views = {}
    for angle in ANGLES:
        pic = ROOT / '校样' / f'{code}_{angle}.png'
        meta = pic.with_suffix('.json')
        row = read(meta)
        verify(row['source'].lower() == digest, f'校样没有对应当前模型 {pic.name}')
        verify(re.fullmatch('[a-f0-9]{64}', row['image']) and sha(pic) == row['image'],
               f'校样与出图指纹不匹配 {pic.name}')
        w, h = png(pic)
        cfg = row['config']
        verify(isinstance(cfg, dict) and cfg, f'缺少成图配置 {pic.name}')
        for k, wanted in [('w', w), ('h', h)]:
            if k in cfg:
                verify(cfg[k] == wanted, f'出图记录与实际分辨率不匹配 {pic.name}')
        verify(cfg.get('lighting', 'neutral') == 'neutral' and cfg.get('exposure', 0) == 0,
               f'请核对中性光和曝光 {pic.name}')
        views[angle] = dict(script=row.get('script'), path=pic.relative_to(ROOT).as_posix(), w=w, h=h,
                            image=row['image'], source=digest, config=cfg, record=sha(meta))
    verify(views['整栋']['image'] != views['正面']['image'], f'两个机位使用了同一张图 {code}')
    first, second = [views[k]['config'] for k in ANGLES]
    for key in ('lighting', 'world', 'sun', 'dir', 'view', 'exposure', 'seed'):
        verify(first.get(key) == second.get(key), f'同栋两视角设置不一致 {code}/{key}')
    if 'pos' in first and 'pos' in second:
        verify(first['pos'] != second['pos'], f'两个视角相机位置相同 {code}')
    print('OK', code, title, ' / '.join(f"{angle} {v['w']}×{v['h']}" for angle, v in views.items()), flush=True)
    return dict(code=code, title=title.strip(), file=name, sha=digest, design=design.strip(),
                size=size, objects=count, views=views, readback=sha(report_path),
                deps=dependencies, builder=r.get('builder'))


def inventory():
    parts = sorted((ROOT / '构件库').glob('*.blend'))
    verify(parts and all(p.stat().st_size for p in parts), '请检查同级构件库中的 Blender 依赖')
    libraries = [dict(path=p.relative_to(ROOT).as_posix(), sha=sha(p)) for p in parts]
    library_hashes = {Path(p['path']).name: p['sha'] for p in libraries}
    for path in parts:
        source = ROOT / '过程' / (path.stem + '构件.json')
        if source.is_file():
            ref = read(source)
            verify(library_hashes[path.name] == ref['sha'], f'构件库校验失败 {path.name}')
            if 'index' in ref:
                verify(sha(path.with_suffix('.json')) == ref['index'], f'构件索引校验失败 {path.name}')
    buildings = [building(code, library_hashes) for code in CODES]
    verify(len({b['sha'] for b in buildings}) == len(CODES), '多个建筑记录指向相同模型')
    verify(len({v['image'] for b in buildings for v in b['views'].values()}) == 24, '存在重复校样')
    board = ROOT / '十二栋总览.png'
    overview = None
    if board.is_file():
        w, h = png(board)
        verify((w, h) == (3600, 2420), '总览尺寸与 R01 拼版不符')
        overview = dict(path=board.name, sha=sha(board), w=w, h=h)
    else:
        print('尚无总览。完成拼版后再次运行相册.py 可将总览加入图录。')
    return dict(version='R01', buildings=buildings, views=24, libraries=libraries, overview=overview)


HTML = r'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>天剑宗建筑图录 · 主要建筑重构 R01</title>
<style>
:root{color-scheme:dark;--bg:#0e1516;--surface:#182123;--border:#344143;--main:#f2eee3;--dim:#a9bcb7;--gold:#e5c58f;--green:#94d1c1;--mono:Consolas,ui-monospace,monospace;font:15px/1.6 "Microsoft YaHei UI","PingFang SC","Microsoft YaHei",sans-serif}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--main)}
body.open{overflow:hidden}
body,button,a{-webkit-tap-highlight-color:transparent}
button,a{font:inherit;color:inherit;cursor:pointer;text-decoration:none}
button{border:0;background:none;padding:0}
button:disabled{opacity:.42;cursor:default}
:focus-visible{outline:2px solid var(--gold);outline-offset:3px}
[hidden]{display:none!important}
a:hover,button:not(:disabled):hover{color:var(--gold)}
h1,h2,p{margin:0}
svg{display:block;flex-shrink:0}
main{width:min(1850px,94%);margin:0 auto}
.top,.row,.menu,.cluster,.switch,.previewHead,.stats,.title,.tools,.files,.hint,.stepper{display:flex;align-items:center}
.row,.top,.previewHead,.menu,.hint{justify-content:space-between}
.top{border-bottom:1px solid var(--border);padding:30px 0 25px;gap:14px;position:relative}
.top:after{content:"";position:absolute;bottom:-1px;left:0;width:78px;height:2px;background:var(--gold)}
.cluster{gap:16px}
.mark{color:var(--gold);width:35px;height:60px}
h1{font-size:clamp(25px,2.1vw,38px);letter-spacing:.08em;line-height:1.28;font-weight:600}
.kicker{font-size:13px;letter-spacing:.16em;color:var(--dim);margin-top:5px}
.rev{font:600 19px var(--mono);letter-spacing:.08em;color:var(--gold);border-left:1px solid var(--border);padding:6px 0 6px 20px}
.status{color:var(--green);font-size:14px;letter-spacing:.04em}
.status:before{display:inline-block;width:6px;height:6px;background:currentColor;content:"";border-radius:100%;margin:0 10px 2px 0}
.menu{padding:21px 0;gap:13px;flex-wrap:wrap}
.switch{border:1px solid var(--border);border-radius:5px;padding:3px;gap:3px}
.switch button{color:var(--dim);padding:6px 19px;white-space:nowrap;border-radius:3px;font-size:14px}
.switch button[aria-pressed=true]{color:var(--bg);background:var(--gold);font-weight:600}
.switch button[aria-pressed=true]:hover{color:var(--bg)}
.meta,.hint,.help{font-size:13px;color:var(--dim)}
.files{gap:20px;font-size:14px}
.files>a{display:inline-flex;align-items:center;gap:8px}
.out{font:normal 16px/1.25 var(--mono);color:var(--gold)}
#tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:clamp(12px,1.3vw,23px)}
.tile{display:block;background:var(--surface);border:1px solid var(--border);border-radius:5px;padding:6px;min-width:0;transition:border-color .15s,background-color .15s}
.tile:hover,.tile:focus-visible{border-color:var(--gold);background:#212d2e}
.shot{display:grid;place-items:center;overflow:hidden;background:#101819;position:relative;aspect-ratio:1.55;border-radius:2px}
.shot img{display:block;position:absolute;inset:0;width:100%;height:100%;object-fit:contain}
.shot span{color:var(--dim);font-size:13px}
.tile .row{padding:13px 10px 9px;gap:12px}
.title{gap:13px;font-size:clamp(16px,1.2vw,21px);line-height:1.45;font-weight:600;letter-spacing:.025em;min-width:0}
.code{font:500 16px/1.3 var(--mono);color:var(--gold);border-right:1px solid #475554;padding-right:13px;flex-shrink:0;letter-spacing:.025em}
.height{color:var(--dim);font:14px var(--mono);white-space:nowrap;font-variant-numeric:tabular-nums}
.hint{gap:16px;flex-wrap:wrap;margin:25px 0 34px;border-top:1px solid var(--border);padding-top:18px}
.hint b,.help b{color:var(--gold);font-weight:500}
dialog{background:var(--bg);color:var(--main);padding:0;position:fixed;inset:0;max-width:none;max-height:none;width:100%;height:100%;height:100dvh;border:0;margin:0}
dialog::backdrop{background:var(--bg)}
dialog[open]{display:grid;grid-template-rows:auto minmax(0,1fr) auto}
.previewHead{padding:13px 2.5%;gap:16px;border-bottom:1px solid var(--border)}
.previewHead .title{flex:1}
h2{font-size:clamp(18px,1.7vw,25px);font-weight:600}
.previewHead>.cluster{flex:1;justify-content:flex-end}
.ico{display:inline-grid;place-items:center;color:var(--main);min-width:38px;height:38px;border:1px solid #3f4e4f;border-radius:4px;padding:0 8px;line-height:1;font-size:17px}
.ico:hover,.ico[aria-pressed=true]{color:var(--gold);border-color:var(--gold)}
.ico svg{width:18px;height:18px}
#close{border:0}
.stepper{gap:8px}
#index{color:var(--dim);font:15px var(--mono);white-space:nowrap}
.viewer{position:relative;overflow:hidden;background:#0a1011;display:grid;place-items:center;isolation:isolate;outline-offset:-3px}
#stage{position:absolute;inset:0;touch-action:none;user-select:none;overflow:hidden}
#stage.zoom{cursor:grab}#stage.drag{cursor:grabbing}
#photo{display:block;position:absolute;max-width:none;max-height:none;pointer-events:none}
#message{font-size:15px;color:var(--dim)}
.previewFoot{padding:14px 2.5% 16px;border-top:1px solid var(--border)}
.previewFoot>.row{gap:15px;flex-wrap:wrap}
#design{color:var(--main);font-size:16px}
#stats{font-size:13px;color:var(--dim);margin-top:5px;font-variant-numeric:tabular-nums}
.tools{gap:6px}
.tools .ico{font-size:14px;height:34px;min-width:35px}
#scale{font:14px var(--mono);min-width:61px;text-align:center;color:var(--dim)}
.tools .files{gap:16px;margin-left:12px;padding-left:17px;border-left:1px solid var(--border)}
.help{display:flex;justify-content:space-between;align-items:center;gap:13px;flex-wrap:wrap;font-size:12px;margin-top:12px}
@media(min-width:1450px) and (min-height:930px){
 .shot{aspect-ratio:auto;height:clamp(177px,calc((100svh - 435px) / 3),302px)}
 .top{padding:21px 0 18px}.menu{padding:16px 0}.hint{margin:18px 0 22px;padding-top:13px}
 #tiles{gap:15px}
}
@media(max-width:1180px){
 #tiles{grid-template-columns:repeat(3,minmax(0,1fr))}.tile .row{padding:10px 7px 8px}.height{font-size:13px}.menu .meta{display:none}
}
@media(max-width:870px){
 #tiles{grid-template-columns:repeat(2,minmax(0,1fr))}
 .top{padding:22px 0 19px}.status{display:none}
 .previewHead{display:grid;grid-template-columns:1fr auto;gap:10px;padding:9px 3%}
 .previewHead>.switch{grid-row:2;grid-column:1/3;justify-self:center}
 .previewHead>.cluster{gap:8px}
 .previewFoot{padding:10px 3% 12px}#design{font-size:14px}.help span:first-child{display:none}
 .tools{flex:1;flex-wrap:wrap}.tools .files{margin-left:auto;border:0;padding:0}
}
@media(max-width:620px){
 .mark{width:23px;height:42px}.cluster{gap:9px}.rev{font-size:16px;padding-left:12px}.kicker{font-size:12px;letter-spacing:.06em}
 #tiles{gap:10px}.tile{padding:4px}.tile .row{padding:9px 4px 6px}
 .height{display:none}.code{font-size:13px;padding-right:7px}.title{gap:7px;font-size:15px}
 .shot{aspect-ratio:1.3}.menu{padding:15px 0}.switch button{padding:6px 12px}
 .files{gap:12px;font-size:13px}.files>a{gap:4px}.out{font-size:14px}
 .hint{font-size:12px;gap:7px}.previewHead{grid-template-columns:minmax(0,1fr) auto}
 .stepper{gap:5px}.ico{height:34px;min-width:34px;padding:0 6px}
 #index{font-size:12px}.tools .files{font-size:13px;gap:14px}
 #stats{font-size:12px}.previewFoot>.row{gap:8px}.help{font-size:11px;margin-top:8px}
}
@media(max-width:470px){
 .menu .files a:last-child{display:none}.toolbar{gap:6px}
 .previewFoot .tools .files{width:100%;justify-content:space-between;margin-top:4px}
 .previewHead .title{gap:6px}h2{font-size:16px}.help{line-height:1.35}
}
@media(max-height:520px) and (orientation:landscape){
 .previewHead{display:flex;padding:5px 12px;gap:7px}.previewHead>.cluster{gap:4px}.previewHead h2{font-size:15px}
 .previewHead .switch button{padding:3px 8px;font-size:13px}
 .previewFoot{padding:5px 12px}.previewFoot>.row{gap:4px}#stats,.help{display:none}
 .tools{flex:none}.tools .files{margin-left:4px;gap:10px}
 #design{font-size:12px}.ico{height:30px;min-width:30px}
}
</style>
</head>
<body>
<main>
<header class="top">
 <div class="cluster">
  <svg class="mark" viewBox="0 0 70 122" fill="none" stroke="currentColor" stroke-width="3.5" aria-hidden="true"><path d="M27 89 21 38 35 3 49 38 43 89M35 21V118M2 84 35 97 68 84M26 118H44"/></svg>
  <div><h1>天剑宗建筑图录</h1><p class="kicker">主要建筑重构　/　十二栋校样</p></div>
 </div>
 <div class="cluster"><span class="status">待视觉复审</span><span class="rev">R01</span></div>
</header>
<nav class="menu" aria-label="图录视角和文件">
 <div class="cluster">
  <div class="switch" id="allAngles" role="group" aria-label="全部建筑的视角"><button aria-pressed="true">整栋</button><button aria-pressed="false">正面</button></div>
  <span class="meta">12 栋　·　24 张原图　·　临时中性测试光</span>
 </div>
 <div class="files"><a id="sheet" href="十二栋总览.png" target="_blank" rel="noopener">十二栋总览 <span class="out">↗</span></a><a href="清单.json" target="_blank" rel="noopener">核验清单 <span class="out">↗</span></a></div>
</nav>
<div id="tiles"></div>
<noscript>请启用本地 JavaScript 查看各栋校样，也可直接从校样目录打开原图。</noscript>
<footer class="hint"><span>各栋按画幅单独适配，图中比例不同。高度取模型外包尺寸。</span><span>移动模型时请保留同级的 <b>构件库/</b> 及其相对位置。</span></footer>
</main>
<dialog id="viewer" aria-labelledby="name">
 <header class="previewHead">
  <div class="title"><span class="code" id="code"></span><h2 id="name"></h2></div>
  <div class="switch" id="oneAngle" role="group" aria-label="当前建筑的视角"><button aria-pressed="true">整栋</button><button aria-pressed="false">正面</button></div>
  <div class="cluster">
   <nav class="stepper" aria-label="切换建筑">
    <button class="ico" id="prev" title="上一栋（←）" aria-label="上一栋"><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M13 3 6 10l7 7"/></svg></button>
    <span id="index"></span>
    <button class="ico" id="next" title="下一栋（→）" aria-label="下一栋"><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7"><path d="m7 3 7 7-7 7"/></svg></button>
   </nav>
   <button class="ico" id="close" title="返回图录（Esc）" aria-label="返回图录"><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7"><path d="m4 4 12 12M4 16 16 4"/></svg></button>
  </div>
 </header>
 <section class="viewer">
  <span id="message" aria-live="polite"></span>
  <div id="stage" tabindex="0" aria-label="滚轮缩放，拖动平移，双击放大或复位"><img id="photo" hidden alt="" draggable="false"></div>
 </section>
 <footer class="previewFoot">
  <div class="row">
   <div><p id="design"></p><p id="stats"></p></div>
   <div class="tools">
    <button class="ico" id="minus" aria-label="缩小">−</button><span id="scale"></span><button class="ico" id="plus" aria-label="放大">＋</button>
    <button class="ico" id="pixels" title="按屏幕物理像素显示（1）" aria-pressed="false">1∶1</button>
    <button class="ico" id="reset" title="完整显示（0）">复位</button>
    <div class="files"><a id="raw" target="_blank" rel="noopener">打开原图<span class="out">↗</span></a><a id="model">模型文件<span class="out">↗</span></a></div>
   </div>
  </div>
  <div class="help"><span>← → 切换建筑　　↑ ↓ 切换视角　　滚轮缩放　　拖动平移　　双击放大或复位</span><span>模型依赖同级的 <b>构件库/</b>，请整目录保留。</span></div>
 </footer>
</dialog>
<script type="application/json" id="data">__CATALOG__</script>
<script>
'use strict';
const $=s=>document.getElementById(s);
const source=JSON.parse($('data').textContent), items=source.buildings;
const angles=['整栋','正面'], dlg=$('viewer'), stage=$('stage'), tiles=$('tiles');
const clamp=(v,lo,hi)=>Math.max(lo,Math.min(hi,v));
const path=f=>f.split('/').map(encodeURIComponent).join('/');
let index=0, angle=angles[0], ticket=0, photo=$('photo'), ready=false;
let factor=1, native=false, sx=0, sy=0, scale=1, lastGesture=null;
const touches=new Map();
const px=()=>window.devicePixelRatio || 1;
const current=()=>items[index].views[angle];
$('sheet').hidden=!source.overview;
function element(type,cls,text){
 const el=document.createElement(type);
 if(cls)el.className=cls;
 if(text!=null)el.textContent=text;
 return el;
}
function switchState(id,label){
 for(const b of $(id).children)b.setAttribute('aria-pressed',String(b.textContent===label));
}
function updateHash(value){
 const target=value?'#'+value:location.href.split('#')[0];
 try{history.replaceState(null,'',target)}catch{
  if(location.hash!==(value?'#'+value:''))location.hash=value;
 }
}
const cards=items.map((b,i)=>{
 const link=element('a','tile'),frame=element('div','shot'),status=element('span','','正在读取…');
 const row=element('div','row'),heading=element('div','title');
 heading.append(element('span','code',b.code),element('span','',b.title));
 row.append(heading,element('span','height','高 '+b.size[2].toFixed(2)+' m'));
 link.append(frame,row);tiles.append(link);
 link.onclick=e=>{
  if(e.ctrlKey||e.shiftKey||e.metaKey||e.altKey)return;
  e.preventDefault();show(i,angle);
 };
 return {link,frame,status};
});
function overview(label){
 angle=label;switchState('allAngles',angle);
 items.forEach((b,i)=>{
  const {link,frame,status}=cards[i],view=b.views[angle];
  link.href='#'+b.code+'/'+encodeURIComponent(angle);
  link.setAttribute('aria-label','查看 '+b.code+' '+b.title+' 的'+angle+'校样');
  status.textContent='正在读取…';status.hidden=false;
  const img=new Image();
  img.alt=b.title+' · '+angle;img.decoding='async';
  img.onload=()=>{if(frame.contains(img))status.hidden=true};
  img.onerror=()=>{if(frame.contains(img)){status.hidden=false;status.textContent='校样无法读取';img.hidden=true}};
  frame.replaceChildren(status,img);
  img.src=path(view.path);
 });
}
for(const btn of $('allAngles').children)btn.onclick=()=>overview(btn.textContent);
for(const btn of $('oneAngle').children)btn.onclick=()=>{if(btn.textContent!==angle)show(index,btn.textContent)};
function actionButtons(){
 for(const id of ['plus','minus','pixels','reset'])$(id).disabled=!ready;
 $('minus').disabled=!ready||(!native&&factor<=1);
 $('plus').disabled=!ready||(!native&&factor>=10);
 $('pixels').setAttribute('aria-pressed',String(native));
}
function fit(){
 const v=current();
 return Math.min(stage.clientWidth/v.w,stage.clientHeight/v.h);
}
function layout(){
 if(!ready||!stage.clientWidth||!stage.clientHeight)return;
 const W=stage.clientWidth,H=stage.clientHeight,v=current();
 scale=native?1/px():fit()*factor;
 const w=v.w*scale,h=v.h*scale,dx=Math.max(0,(w-W)/2),dy=Math.max(0,(h-H)/2);
 sx=clamp(sx,-dx,dx);sy=clamp(sy,-dy,dy);
 const box=stage.getBoundingClientRect();
 const pos=(x,edge)=>native?Math.round((x+edge)*px())/px()-edge:x;
 Object.assign(photo.style,{width:w+'px',height:h+'px',left:pos((W-w)/2+sx,box.left)+'px',top:pos((H-h)/2+sy,box.top)+'px'});
 stage.classList.toggle('zoom',dx>0||dy>0);
 $('scale').textContent=native?'1∶1':factor.toFixed(2).replace(/0+$/,'').replace(/\.$/,'')+'×';
 actionButtons();
}
function reset(){
 native=false;factor=1;sx=sy=0;layout();
}
function at(e){
 const box=stage.getBoundingClientRect();
 return {x:e.clientX-box.left-box.width/2,y:e.clientY-box.top-box.height/2};
}
function zoom(step,point={x:0,y:0}){
 if(!ready||!fit())return;
 const prev=scale;
 factor=clamp(prev*step/fit(),1,10);
 native=false;
 const ratio=fit()*factor/prev;
 sx=point.x+(sx-point.x)*ratio;sy=point.y+(sy-point.y)*ratio;
 layout();
}
function pixels(){
 if(!ready)return;
 native=!native;
 const ratio=(native?1/px():fit()*factor)/scale;
 sx*=ratio;sy*=ratio;layout();
}
function clearTouch(){touches.clear();lastGesture=null;stage.classList.remove('drag')}
function show(i,label){
 index=(i+items.length)%items.length;angle=label;
 const b=items[index],v=current(),token=++ticket;
 ready=false;clearTouch();reset();actionButtons();
 if(!dlg.open){dlg.showModal();document.body.classList.add('open')}
 switchState('oneAngle',angle);
 $('code').textContent=b.code;
 $('name').textContent=b.title+' · '+angle;
 $('design').textContent=b.design;
 $('index').textContent=String(index+1).padStart(2,'0')+' / '+items.length;
 const info=['外包尺寸 '+b.size.map(x=>x.toFixed(2)).join(' × ')+' m'];
 if(b.objects)info.push(b.objects.toLocaleString('zh-CN')+' 个物体');
 info.push(v.w+' × '+v.h+' px');
 if(Number.isFinite(v.lens))info.push(v.lens+' mm');
 $('stats').textContent=info.join('　/　');
 $('raw').href=path(v.path);$('model').href=path(b.file);
 $('model').title=b.file+'，请保留同级构件库';
 $('message').textContent='正在读取原图…';$('scale').textContent='';
 document.title=b.code+' '+b.title+' · '+angle+' / R01';
 updateHash(b.code+'/'+encodeURIComponent(angle));
 const img=new Image();
 img.id='photo';img.draggable=false;img.alt=b.title+' · '+angle;img.hidden=true;
 photo.replaceWith(img);photo=img;
 const fail=()=>{if(ticket===token)$('message').textContent='图片读取失败或尺寸不符，请检查校样目录。'};
 img.onload=()=>{
  if(ticket!==token)return;
  if(img.naturalWidth!==v.w||img.naturalHeight!==v.h){fail();return}
  $('message').textContent='';img.hidden=false;ready=true;reset();
 };
 img.onerror=fail;img.src=path(v.path);
}
function leave(){
 if(!dlg.open)return;
 ticket++;ready=false;clearTouch();
 dlg.close();document.body.classList.remove('open');
 document.title='天剑宗建筑图录 · 主要建筑重构 R01';
 if($('allAngles').querySelector('[aria-pressed=true]').textContent!==angle)overview(angle);
 updateHash('');
 cards[index].link.focus({preventScroll:true});
 cards[index].link.scrollIntoView({block:'nearest'});
}
function readHash(){
 let h=[];
 try{h=decodeURIComponent(location.hash.slice(1)).split('/')}catch{}
 const i=items.findIndex(b=>b.code===h[0]);
 if(i<0){if(dlg.open)leave();return}
 const a=angles.includes(h[1])?h[1]:angle;
 if(!dlg.open||index!==i||a!==angle)show(i,a);
}
$('close').onclick=leave;
dlg.addEventListener('cancel',e=>{e.preventDefault();leave()});
$('prev').onclick=()=>show(index-1,angle);$('next').onclick=()=>show(index+1,angle);
$('plus').onclick=()=>zoom(1.33);$('minus').onclick=()=>zoom(1/1.33);
$('reset').onclick=reset;$('pixels').onclick=pixels;
stage.ondblclick=e=>{if(native||factor>1)reset();else zoom(2.4,at(e))};
stage.addEventListener('wheel',e=>{
 if(e.ctrlKey||e.metaKey)return;
 e.preventDefault();zoom(Math.exp(-clamp(e.deltaY,-150,150)*.0028),at(e));
},{passive:false});
function gesture(){
 const [a,b]=Array.from(touches.values());
 if(!b)return a?{x:a.x,y:a.y,d:0}:null;
 return {x:(a.x+b.x)/2,y:(a.y+b.y)/2,d:Math.hypot(a.x-b.x,a.y-b.y)};
}
stage.addEventListener('pointerdown',e=>{
 if(!ready||e.button!==0||touches.size>=2)return;
 stage.setPointerCapture(e.pointerId);
 touches.set(e.pointerId,at(e));lastGesture=gesture();
 if(stage.classList.contains('zoom'))stage.classList.add('drag');
});
stage.addEventListener('pointermove',e=>{
 if(!touches.has(e.pointerId))return;
 touches.set(e.pointerId,at(e));
 const a=gesture(),b=lastGesture;
 if(a.d>0&&b.d>0)zoom(a.d/b.d,b);
 sx+=a.x-b.x;sy+=a.y-b.y;lastGesture=a;layout();
});
for(const evt of ['pointerup','pointercancel','lostpointercapture'])stage.addEventListener(evt,e=>{
 touches.delete(e.pointerId);lastGesture=gesture();
 if(!touches.size)stage.classList.remove('drag');
});
window.addEventListener('keydown',e=>{
 if(!dlg.open||e.altKey||e.ctrlKey||e.metaKey)return;
 const key=e.key;
 if(key==='ArrowLeft'||key==='ArrowRight')show(index+(key==='ArrowRight'?1:-1),angle);
 else if(key==='ArrowUp'||key==='ArrowDown')show(index,angle===angles[0]?angles[1]:angles[0]);
 else if(key==='0')reset();
 else if(key==='1')pixels();
 else if(key==='+'||key==='=')zoom(1.33);
 else if(key==='-')zoom(1/1.33);
 else return;
 e.preventDefault();
});
window.addEventListener('resize',layout);
window.addEventListener('hashchange',readHash);
if(window.ResizeObserver)new ResizeObserver(layout).observe(stage);
overview(angle);readHash();
</script>
</body>
</html>
'''


def main():
    report = inventory()
    cards = []
    for item in report['buildings']:
        card = {k: item[k] for k in ('code', 'title', 'file', 'design', 'size', 'objects')}
        card['views'] = {name: dict(path=v['path'], w=v['w'], h=v['h'], lens=v['config'].get('lens'))
                         for name, v in item['views'].items()}
        cards.append(card)
    compact = json.dumps(dict(buildings=cards, overview=bool(report['overview'])),
                         ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    safe = compact.replace('&', '\\u0026').replace('<', '\\u003c').replace('>', '\\u003e')
    html = HTML.replace('__CATALOG__', safe)
    verify(json.loads(html.split('id="data">', 1)[1].split('</script>', 1)[0])['buildings'] == cards,
           '相册数据与清单不一致')
    page = ROOT / '复审.html'
    page.write_text(html, encoding='utf-8')
    report['html'] = sha(page)
    report['generator'] = sha(Path(__file__))
    (ROOT / '清单.json').write_text(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2)+'\n', encoding='utf-8')
    print('PASS', len(cards), '栋', report['views'], '张原图', len(report['libraries']), '个构件库', page)


if __name__ == '__main__':
    main()
