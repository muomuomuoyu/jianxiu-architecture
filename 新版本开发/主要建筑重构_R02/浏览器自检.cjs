// 用本机已有的 Chromium Headless Shell 和 D 盘独立配置做离线检查，Node.js 24。
'use strict';
const fs=require('node:fs'),path=require('node:path'),os=require('node:os');
const {spawn}=require('node:child_process'),{pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const root=String.raw`D:\JX_BuildCache\R02_local\webtest`;
const file=path.join(__dirname,'复审.html'),url=pathToFileURL(file).href;
const versions=['原件','R02','R01'],angles=['整栋','近景'];
const codes='002 003 005 006 009 010 013 014 015 016 017 018'.split(' ');
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
function ready(code,v){
  return angles.every(a=>{
    const f=path.join(__dirname,'校样',code+'_'+a+'_'+v+'.png');
    if(!fs.existsSync(f)||fs.statSync(f).size<32)return false;
    const fd=fs.openSync(f,'r'),buf=Buffer.alloc(4);
    try{fs.readSync(fd,buf,0,4,fs.statSync(f).size-8);return buf.toString()==='IEND'}
    finally{fs.closeSync(fd)}
  });
}
async function waitFor(fn,label,limit=15000){
  const until=Date.now()+limit;
  do{const result=await fn();if(result)return result;await sleep(80)}while(Date.now()<until);
  throw new Error('超时 '+label);
}
async function main(){
  assert(ready('002','原件')&&ready('002','R02'),'请先生成 002 两种镜位的原件和 R02');
  assert(os.freemem()>=2048*1024*1024,'可用物理内存不足 2 GiB，暂不启动浏览器');
  const bin=path.join(process.env.LOCALAPPDATA,'ms-playwright');
  const exe=fs.readdirSync(bin).filter(k=>k.startsWith('chromium_headless_shell-')).sort().reverse().map(k=>path.join(bin,k,'chrome-headless-shell-win64','chrome-headless-shell.exe')).find(f=>fs.existsSync(f));
  assert(exe,'没有找到浏览器');
  const done=codes.filter(id=>ready(id,'R02')&&ready(id,'原件'));
  if(process.argv.includes('--all')){
    assert.equal(done.length,12,'等到十二栋四张主图均就绪后再做全测');
    assert(done.every(id=>ready(id,'R01')),'R01 机位图尚未出齐');
    for(const id of done)assert(fs.existsSync(path.join(__dirname,'缩略图',id+'.png')));
  }
  fs.mkdirSync(root,{recursive:true});
  const lock=path.join(root,'active.lock');
  const held=fs.openSync(lock,'wx');
  let child,ws,session,seq=0;
  const pending=new Map(),errors=[];
  function send(method,params={},sid=session){
    return new Promise((resolve,reject)=>{
      const id=++seq,timer=setTimeout(()=>reject(new Error('CDP timeout '+method)),18000);
      pending.set(id,m=>{clearTimeout(timer);m.error?reject(new Error(m.error.message)):resolve(m.result)});
      ws.send(JSON.stringify({id,method,params,sessionId:sid}));
    });
  }
  async function evaluate(expression){
    const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
    if(r.exceptionDetails)throw new Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);
    return r.result.value;
  }
  try{
    const out=fs.mkdtempSync(path.join(root,'review-'));
    const dir=name=>{const target=path.join(out,name);fs.mkdirSync(target,{recursive:true});return target};
    const temp=dir('tmp'),cache=dir('cache'),profile=dir('profile');
    const env={...process.env,TMP:temp,TEMP:temp,TMPDIR:temp,LOCALAPPDATA:dir('local'),APPDATA:dir('roaming'),XDG_CACHE_HOME:cache,USERPROFILE:dir('home')};
    console.log('WEBTEST '+out);
    let startup='';
    child=spawn(exe,[
      '--headless=new','--user-data-dir='+profile,'--disk-cache-dir='+cache,'--crash-dumps-dir='+temp,
      '--enable-automation','--disable-gpu','--disable-extensions','--disable-default-apps','--disable-component-update',
      '--disable-background-networking','--disable-sync','--no-default-browser-check','--no-first-run',
      '--host-resolver-rules=MAP * ~NOTFOUND','--remote-debugging-address=127.0.0.1','--remote-debugging-port=0',
      '--window-size=1440,900','about:blank'
    ],{cwd:out,env,windowsHide:true,stdio:['ignore','ignore','pipe']});
    child.stderr.setEncoding('utf8');
    child.stderr.on('data',msg=>{startup=(startup+msg).slice(-4096)});
    const portFile=path.join(profile,'DevToolsActivePort');
    const endpoint=await waitFor(()=>{
      if(child.exitCode!==null)throw new Error('测试浏览器提前退出 '+startup.slice(-500));
      const announced=startup.match(/DevTools listening on (ws:\/\/127\.0\.0\.1:\d+\/devtools\/browser\/[a-f0-9-]+)/i);
      if(announced)return announced[1];
      if(!fs.existsSync(portFile))return;
      const [port,route]=fs.readFileSync(portFile,'utf8').trim().split(/\r?\n/);
      if(/^\d+$/.test(port)&&route?.startsWith('/devtools/browser/'))return 'ws://127.0.0.1:'+port+route;
    },'独立浏览器连接',30000).catch(e=>{throw new Error(e.message+' '+startup.slice(-700))});
    ws=new WebSocket(endpoint);
    ws.onmessage=e=>{
      const m=JSON.parse(e.data);
      if(m.id){pending.get(m.id)?.(m);pending.delete(m.id)}
      if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails.exception?.description||'runtime');
      if(m.method==='Network.requestWillBeSent'&&/^https?:/.test(m.params.request.url))errors.push('外部资源');
    };
    await waitFor(()=>ws.readyState===1,'连接');
    const {targetInfos}=await send('Target.getTargets');
    const page=targetInfos.find(t=>t.type==='page'&&t.url==='about:blank');
    assert(page);
    session=(await send('Target.attachToTarget',{targetId:page.targetId,flatten:true})).sessionId;
    for(const domain of ['Runtime','Page','Network'])await send(domain+'.enable');
    const viewport=async(width,height,mobile=false)=>{
      await send('Emulation.setDeviceMetricsOverride',{width,height,mobile,deviceScaleFactor:1});
      await sleep(120);
      const overflow=await evaluate("Array.from(document.querySelectorAll('header a,header button,.topbar button,#name,.footlinks a,.footlinks button')).filter(e=>{const r=e.getBoundingClientRect();return r.width && (r.left < -1 || r.right > innerWidth+1 || r.top < -1 || r.bottom > innerHeight+1)}).map(e=>e.id||e.textContent)");
      assert.deepEqual(overflow,[],width+'px 控件越界 '+overflow.join('/'));
    };
    const screen=async name=>{
      await sleep(140);
      const {data}=await send('Page.captureScreenshot',{format:'png'});
      fs.writeFileSync(path.join(out,name+'.png'),Buffer.from(data,'base64'));
    };
    const check=async expression=>assert.ok(await evaluate(expression),expression);
    const settled=async()=>waitFor(()=>evaluate("['left','right'].every(id=>{const img=document.querySelector('#'+id+' img');return img && img.complete && !img.hidden && img.naturalWidth>0})"),'成对原图');
    const mouse=(type,x,y,extra={})=>send('Input.dispatchMouseEvent',{type,x,y,button:'left',...extra});
    const center=sel=>evaluate("(()=>{const b=document.querySelector("+JSON.stringify(sel)+").getBoundingClientRect();return {x:b.x+b.width/2,y:b.y+b.height/2}})()");
    const click=async sel=>{
      const {x,y}=await center(sel);
      await mouse('mousePressed',x,y,{clickCount:1,buttons:1});await mouse('mouseReleased',x,y,{clickCount:1});await sleep(50);
    };
    const drag=async(sel,dx,dy)=>{
      const {x,y}=await center(sel);
      await mouse('mousePressed',x,y,{buttons:1});await mouse('mouseMoved',x+dx,y+dy,{buttons:1});
      await mouse('mouseReleased',x+dx,y+dy);await sleep(60);
    };
    const key=(type,key,code)=>send('Input.dispatchKeyEvent',{type,key,code});
    await viewport(1440,900);
    await send('Page.navigate',{url});
    await settled();
    await check("document.title.startsWith('002') && document.querySelectorAll('#rail .entry').length===12 && !document.getElementById('divider').hidden");
    await waitFor(()=>evaluate("Array.from(document.querySelectorAll('#rail .thumb img')).filter(x=>x.complete&&x.naturalWidth&&!x.hidden).length===12"),'侧栏缩略图');
    await screen('01-desktop');
    await drag('#divider',135,0);
    await check("Number(document.querySelector('#divider').getAttribute('aria-valuenow'))>55");
    await click('#tagB');await check("document.querySelector('#left').hidden");
    await click('#return');await key('keyDown',' ','Space');
    await check("document.querySelector('#right').hidden");
    await key('keyUp',' ','Space');await check("!document.querySelector('#right').hidden");
    await click('#layouts button:last-child');await click('#angles button:last-child');await settled();
    await click('#larger');await drag('#left',-42,18);
    await check("document.querySelector('#left img').style.transform===document.querySelector('#right img').style.transform && document.querySelector('#zoom').innerText==='1.30×'");
    await screen('02-detail');
    await click('#zoom');await click('#versions button:last-child');
    if(ready('002','R01'))await settled();
    else await waitFor(()=>evaluate("document.querySelector('#left .image-status').textContent.includes('暂未找到')"),'缺图提示');
    await click('#versions button:first-child');await settled();
    await click('#indexBtn');await check("document.querySelector('#overview').open && document.querySelectorAll('#cards .card').length===12");
    await waitFor(()=>evaluate("Array.from(document.querySelectorAll('#cards img')).filter(x=>x.complete&&x.naturalWidth&&!x.hidden).length===12"),'总览缩略图');
    await check("document.querySelectorAll('.boards a').length===3");
    await screen('03-overview');await click('#overview [data-close]');
    await click('#angles button:first-child');await settled();await click('#layouts button:first-child');
    for(const [w,h] of [[1280,720],[1024,768],[944,640],[768,1024],[844,390],[390,844],[320,568]]){
      await viewport(w,h,w<940);
      if(w===1280||w===390)await screen('04-'+w);
    }
    await viewport(390,844,true);
    await click('#layouts button:last-child');
    await check("document.querySelector('#right').getBoundingClientRect().y>document.querySelector('#left').getBoundingClientRect().y");
    await screen('05-phone-pair');
    await send('Emulation.setTouchEmulationEnabled',{enabled:true,maxTouchPoints:2});
    const t=await center('#left');
    const touch=(type,d)=>send('Input.dispatchTouchEvent',{type,touchPoints:d?[{x:t.x-d,y:t.y,id:1},{x:t.x+d,y:t.y,id:2}]:[]});
    await touch('touchStart',40);await touch('touchMove',70);await touch('touchEnd',0);await sleep(90);
    await check("parseFloat(document.querySelector('#zoom').textContent)>1.3");
    await send('Emulation.setTouchEmulationEnabled',{enabled:false});
    await viewport(1440,900);
    for(const id of done){
      for(const angle of angles){
        for(const v of (ready(id,'R01')?['原件','R01']:['原件'])){
          const hash=[id,angle,v,'滑动'].join('/');
          await evaluate('location.hash='+JSON.stringify(encodeURI(hash)));
          await waitFor(()=>evaluate("document.querySelector('#serial').textContent==='"+id+"' && decodeURI(document.querySelector('#srcA').href).endsWith('"+id+"_"+angle+"_"+v+".png')"),hash);
          await settled();
          await check("decodeURI(document.querySelector('#left img').src).endsWith('"+id+"_"+angle+"_"+v+".png') && decodeURI(document.querySelector('#right img').src).endsWith('"+id+"_"+angle+"_R02.png')");
          const model=await evaluate("decodeURI(document.getElementById('model').getAttribute('href'))");
          assert(model.startsWith(id+' ') && model.endsWith('R02.blend') && fs.existsSync(path.join(__dirname,model)),model);
          await check("document.querySelector('#left img').naturalWidth===document.querySelector('#right img').naturalWidth&&document.querySelector('#left img').naturalHeight===document.querySelector('#right img').naturalHeight");
        }
      }
      console.log('CHECK '+id+' '+versions.filter(v=>ready(id,v)).join('/'));
    }
    assert.deepEqual(errors,[]);
    console.log('PASS '+done.length+' buildings, '+(done.length*2)+' views, mouse/keyboard/pinch, desktop/mobile, offline, memory free '+Math.floor(os.freemem()/1048576)+' MiB');
  }finally{
    try{
      if(ws?.readyState===1){ws.send(JSON.stringify({id:++seq,method:'Browser.close'}));await sleep(200)}
      ws?.close();
      if(child)for(let i=0;i<60&&child.exitCode===null;i++)await sleep(80);
      if(child?.exitCode===null)child.kill();
    }finally{
      fs.closeSync(held);fs.unlinkSync(lock);
    }
  }
}
main().catch(e=>{console.error(e.message);process.exitCode=1});

