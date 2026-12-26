// Load the local review code against a minimal, offline DOM and the actual PNG headers.
const fs=require("node:fs"),vm=require("node:vm"),path=require("node:path"),assert=require("node:assert/strict")
const root=path.dirname(__dirname),read=f=>fs.readFileSync(path.join(root,f),'utf8')
const page=read('复审.html'),script=page.split('<script>').pop().split('</script>')[0]
class Element{
 constructor(){this.style={setProperty:(name,value)=>this.style[name]=value};this.children=[];this.dataset={};this.events={};this.attr={};this.hidden=false}
 append(e){this.children.push(e)}
 replaceChildren(...es){this.children=es}
 setAttribute(k,v){this.attr[k]=v}
 removeAttribute(k){delete this.attr[k];delete this[k]}
 addEventListener(name,fn){this.events[name]=fn}
 querySelector(key){if(key==='[aria-current=true]')return this.children.find(e=>e.attr['aria-current']==='true');return this[key]??=new Element()}
 getBoundingClientRect(){return {left:0,top:0,right:this.clientWidth||800,bottom:this.clientHeight||720}}
 focus(){}
 showModal(){this.open=true}
 close(){this.open=false}
 setPointerCapture(){}
}
class Photo {
 set src(url){
  this.path=decodeURIComponent(url)
  const buf=Buffer.alloc(24),fd=fs.openSync(path.join(root,this.path),'r')
  try{fs.readSync(fd,buf,0,24,0)}finally{fs.closeSync(fd)}
  assert.equal(buf.toString('ascii',1,4),'PNG')
  this.naturalWidth=buf.readUInt32BE(16);this.naturalHeight=buf.readUInt32BE(20)
  this.onload()
 }
 cloneNode(){return this}
}
const ids=[...page.matchAll(/ id="([^"]+)"/g)].map(m=>m[1])
assert.equal(new Set(ids).size,ids.length)
for(const f of ['内侧波动实测','柱漆_同机位','端头侧影_同机位','窄边_同机位','原接点_同机位','17处窄棱实测','窄棱实测','补间_同机位','背光_同机位','藏经阁木口_同机位','木口_同机位','001木构_同机位','104木构_同机位']){
 assert.ok(page.includes('href="'+f+'.png"'),f)
}
for(const [,file] of page.matchAll(/<a href="([^"]+)"/g)){
 const p=decodeURIComponent(file)
 assert.ok(!p.includes('..')&&!path.isAbsolute(p))
 assert.ok(fs.statSync(path.join(root,p)).size>0,p)
}
const settle=()=>new Promise(res=>setImmediate(res))
async function check(w,h,dpr){
 const doc=new Element(),win=new Element(),loc={hash:''}
 const elements=Object.fromEntries(ids.map(s=>[s,new Element()]))
 doc.getElementById=k=>{assert.ok(k in elements,k);return elements[k]}
 doc.createElement=()=>new Element()
 const stage=elements.stage
 stage.clientWidth=w;stage.clientHeight=h
 win.innerWidth=w;win.devicePixelRatio=dpr
 const ctx=vm.createContext({window:win,document:doc,Image:Photo,history:{replaceState:(x,y,url)=>loc.hash=url},location:loc,getComputedStyle:()=>({getPropertyValue:()=>6})})
 const run=s=>vm.runInContext(s,ctx)
 run(read('清单.js'));run(script);await settle()
 assert.equal(run('mode'),w<900&&h<w*1.16?'wipe':'pair')
 assert.equal(run('shot'),'侧影')
 assert.equal(run('house'),'104')
 elements['001'].onclick();await settle()
 assert.equal(run('house+"_"+shot'),'001_内侧')
 assert.equal(run('ready'),true)
 elements['104'].onclick();await settle()
 assert.equal(run('house+"_"+shot'),'104_侧影')
 loc.hash='#104/'+encodeURIComponent('接点')+'/'+run('mode')
 win.events.hashchange();await settle()
 assert.equal(run('shot'),'接点')
 const controls=elements,visited=new Set()
 const key=k=>win.events.keydown({key:k,preventDefault(){},target:controls.detail})
 assert.equal(run("house"),'104')
 assert.equal(run("ready"),true,controls.status.textContent)
 assert.equal(controls.detailName.textContent,'定位弧面纹理')
 assert.equal(controls.edgeName.textContent,'定位接点窄棱')
 assert.equal(controls['104'].attr['aria-pressed'],'true')
 key('e')
 assert.equal(run('selected'),1)
 assert.equal(decodeURIComponent(loc.hash).split('/').at(-1),'E')
 assert.ok(run('Math.abs(cx*width-547)<1&&Math.abs(cy*height-261)<1&&zoom===2.65'))
 const frame=run('[zoom,cx,cy,mode,cut].join()')
 key(' ')
 assert.equal(controls.hold.attr['aria-pressed'],'true')
 if(run('mode')==='pair'){
  assert.equal(controls.mirror.hidden,false)
  assert.equal(controls.tagB.dataset.ver,'V13')
 }else assert.equal(controls.canvas.dataset.mode,'V13')
 win.events.keyup({key:' '})
 assert.equal(controls.hold.attr['aria-pressed'],'false')
 assert.equal(controls.canvas.dataset.mode,run('mode'))
 assert.equal(controls.tagB.dataset.ver,'V14')
 assert.equal(run('[zoom,cx,cy,mode,cut].join()'),frame)
 controls['001'].onclick()
 await settle()
 assert.equal(run('selected'),1)
 assert.ok(run('Math.abs(cx*width-563)<1&&Math.abs(cy*height-272)<1'))
 controls['104'].onclick()
 await settle()
 assert.equal(run('[zoom,cx,cy,mode,cut].join()'),frame)
 key('d')
 assert.equal(run('selected'),0)
 assert.equal(decodeURIComponent(loc.hash).split('/').at(-1),'D')
 assert.ok(run('Math.abs(cx*width-325)<1&&Math.abs(cy*height-261)<1&&zoom===2.2'))
 key('0')
 assert.equal(run('selected'),-1)
 const faces=run("source.faces")
 assert.ok(faces)
 if(faces){
  for(const k of ['001','104']){
   const check=JSON.parse(read('过程/'+k+'回读.json'))
   const after=check.native.counts.unique_faces
   const refPath=path.join(root.replace(/V14$/,'V13'),'过程',k+'回读.json')
   const before=check.sourceNative?.counts?.unique_faces ??
      (fs.existsSync(refPath)?JSON.parse(fs.readFileSync(refPath,'utf8')).native.counts.unique_faces:null)
   assert.ok(Number.isSafeInteger(after)&&after>0)
   assert.equal(faces[k][1],after)
   if(before!=null)assert.equal(faces[k][0],before)
  }
  assert.equal(controls.faceRows.children.length,2)
  assert.equal(controls.inner.hidden,false)
  assert.equal(controls.innerRows.children.length,2)
  for(const [k,i] of [['001',0],['104',1]]){
   const oldRoot=root.replace(/V14$/,'V13')
   const before=JSON.parse(fs.readFileSync(path.join(oldRoot,'过程',k+'回读.json'),'utf8')).audit
   const after=JSON.parse(read('过程/'+k+'回读.json')).audit
   assert.deepEqual(controls.innerRows.children[i].children.slice(1).map(c=>c.textContent),
       [before.turnDiffRmsBeforeDeg,before.turnDiffRmsAfterDeg,after.turnDiffRmsAfterDeg].map(n=>n.toFixed(5)+'°'))
  }
  assert.equal(controls.counts.hidden,false)
  assert.equal(controls.faceSummary.hidden,false)
  controls.faceSummary.onclick()
  assert.equal(controls.proof.open,true)
  key('ArrowRight');await settle()
  assert.equal(run('shot'),'接点')
  controls.proofClose.onclick()
  assert.equal(controls.proof.open,false)
  assert.equal(controls.faceRows.children[1].dataset.active,'yes')
  for(const [k,n] of [['001',0],['104',1]]){
   const row=controls.faceRows.children[n]
   assert.equal(row.children[0].textContent,k==='001'?'天剑殿':'藏经阁')
   assert.equal(row.children[1].textContent,faces[k][0].toLocaleString('zh-CN'))
   assert.equal(row.children[2].textContent,faces[k][1].toLocaleString('zh-CN'))
   assert.equal(Number(row.children[3].textContent.replaceAll(',','')),faces[k][1]-faces[k][0])
  }
 }
 key('i');assert.equal(controls.proof.open,true);controls.proofClose.onclick()
 for(const k of ['001','104']){
  controls[k].onclick();await settle()
  const labels=['接点','斜面','补间','弧口','斗栱','檐下','回落']
  if(k==='104')labels.push('端头','侧影')
  else labels.push('内侧')
  assert.deepEqual(controls.views.children.map(b=>b.textContent),labels)
  for(const label of labels){
   assert.equal(run('house'),k)
   assert.equal(run('shot'),label)
   assert.equal(run('ready'),true,controls.status.textContent)
   assert.equal(controls.canvas.hidden,false)
   assert.equal(controls.status.hidden,true)
   const model=decodeURIComponent(controls.model.href)
   assert.ok(model.startsWith(k+' ')&&model.endsWith('V14.blend'),model)
   assert.ok(fs.statSync(path.join(root,model)).size>100000000)
   assert.equal(controls['model'+k].hidden,false)
   assert.equal(controls['model'+k].href,controls.model.href)
   for(const [side,v] of [['old','V13'],['new','V14']]){
    const f='校样/'+k+'_'+label+'_'+v+'.png'
    assert.equal(controls[side].children[0].path,f)
    assert.equal(decodeURIComponent(controls['raw'+Number(v.slice(1))].href),f)
    visited.add(f)
   }
   for(const m of ['V13','V14','pair','wipe']){
    run('$("'+m+'").onclick()')
    assert.equal(controls.canvas.dataset.mode,m)
    assert.equal(decodeURIComponent(loc.hash),'#'+k+'/'+label+'/'+m)
   }
   assert.equal(controls.detail.disabled,false)
   assert.ok(controls.detailName.textContent.startsWith('定位'))
   controls.detail.onclick()
   assert.ok(run('zoom>=2&&cut===.29&&cx>0&&cx<1&&cy>0&&cy<1'))
   assert.ok(run('detailPoints[house][shot].length===3'))
   assert.equal(controls.detail.attr['aria-pressed'],'true')
   assert.equal(controls.edge.disabled,false)
   assert.ok(controls.edgeName.textContent.startsWith('定位'))
   assert.ok(run('detailPoints[house][shot].every(([,,x,y])=>x>0&&y>0&&x<width&&y<height)'))
   const z=run('zoom')
   controls.reset.onclick()
   win.events.keydown({key:'D',preventDefault(){},target:controls.detail})
   assert.equal(run('zoom'),z)
   assert.equal(controls.glint.disabled,false)
   controls.glint.onclick()
   assert.equal(run('selected'),2)
   assert.equal(decodeURIComponent(loc.hash),'#'+k+'/'+label+'/wipe/R')
   assert.ok(controls.glintName.textContent.includes('反光'))
   assert.equal(controls.glint.attr['aria-pressed'],'true')
   assert.equal(controls.detail.attr['aria-pressed'],'false')
   const glint=run('[zoom,cx,cy].join()')
   key('R');assert.equal(run('zoom'),1)
   key('r');assert.equal(run('[zoom,cx,cy].join()'),glint)
   controls.edge.onclick()
   assert.equal(controls.glint.attr['aria-pressed'],'false')
   assert.ok(run('selected===1&&zoom>=2'))
   assert.equal(decodeURIComponent(loc.hash),'#'+k+'/'+label+'/wipe/E')
   assert.ok(controls.edgeName.textContent.includes('窄棱'))
   assert.equal(controls.detail.attr['aria-pressed'],'false')
   assert.equal(controls.edge.attr['aria-pressed'],'true')
   const position=run('[zoom,cx,cy].join()')
   key('e');assert.equal(run('zoom'),1)
   key('E');assert.equal(run('[zoom,cx,cy].join()'),position)
   controls.pixel.onclick()
   for(const name of ['pair','wipe']){
    controls[name].onclick()
    assert.equal(controls.pixel.attr['aria-pressed'],'true')
    assert.ok(Math.abs(run('pw*zoom*window.devicePixelRatio-width'))<1e-4)
    const style=controls.canvas.style
    for(const [css,expected] of [['--zoom',run('width')],['--zoom-h',run('height')]]){
     assert.ok(style[css].endsWith('px'))
     assert.ok(Math.abs(parseFloat(style[css])*dpr-expected)<1e-5)
    }
    for(const css of ['left','top','--dx','--dy','--slot-gap','--pw','--ph']){
     const val=parseFloat(style[css])*dpr
     assert.ok(Math.abs(val-Math.round(val))<1e-5,css)
    }
   }
   controls.pixel.onclick()
   assert.equal(run('pixels'),false)
   assert.equal(run('[zoom,cx,cy].join()'),position)
   assert.equal(controls.edge.attr['aria-pressed'],'true')
   controls.reset.onclick()
   assert.equal(run('zoom'),1)
   assert.equal(decodeURIComponent(loc.hash),'#'+k+'/'+label+'/wipe')
   run('setCut(.26);hold(true)')
   assert.equal(controls.canvas.dataset.mode,'V13')
   run('hold(false)')
   assert.equal(controls.divider.attr['aria-valuenow'],'26')
   controls.next.onclick();await settle()
  }
 }
 assert.equal(visited.size,34)
 loc.hash='#104/'+encodeURIComponent('斜面')+'/pair/D'
 win.events.hashchange()
 await settle()
 assert.equal(run('house+"_"+shot+"_"+mode+"_"+selected'),'104_斜面_pair_0')
 assert.equal(controls.canvas.dataset.mode,'pair')
 key(' ')
 assert.equal(controls.mirror.hidden,false)
 assert.equal(controls.tagB.dataset.ver,'V13')
 win.events.keyup({key:' '})
 assert.equal(controls.mirror.hidden,true)
 assert.equal(controls.tagB.dataset.ver,'V14')
 loc.hash='#104/'+encodeURIComponent('斜面')+'/wipe/E'
 win.events.hashchange()
 await settle()
 assert.equal(run('house+"_"+shot+"_"+mode+"_"+selected'),'104_斜面_wipe_1')
 assert.equal(controls.divider.attr['aria-valuenow'],'29')
 loc.hash='#001/'+encodeURIComponent('补间')+'/pair'
 win.events.hashchange()
 await settle()
 assert.equal(run('house+"_"+shot+"_"+mode'),'001_补间_pair')
 key('e')
 assert.equal(run('selected'),1)
 controls['104'].onclick()
 await settle()
 assert.equal(run('selected'),1)
 if(faces)assert.equal(controls.faceRows.children[1].dataset.active,'yes')
 assert.equal(run('house+"_"+shot+"_"+mode'),'104_补间_pair')
 controls.prev.onclick()
 await settle()
 assert.equal(run('shot'),'斜面')
 assert.equal(run('selected'),1)
 assert.equal(decodeURIComponent(loc.hash),'#104/斜面/pair/E')
 controls.views.children[3].onclick()
 await settle()
 assert.equal(run('shot'),'弧口')
 assert.equal(run('selected'),1)
 assert.equal(decodeURIComponent(loc.hash),'#104/弧口/pair/E')
 loc.hash='#001/'+encodeURIComponent('补间')+'/pair/E'
 win.events.hashchange()
 await settle()
 assert.equal(run('house+"_"+shot+"_"+mode+"_"+selected'),'001_补间_pair_1')
 assert.ok(run('Math.abs(cx*width-399)<1&&Math.abs(cy*height-363)<1&&zoom===3.65'))
 controls.hold.events.pointerdown({button:0,currentTarget:controls.hold,pointerId:1})
 assert.equal(controls.tagB.dataset.ver,'V13')
 controls.hold.events.pointercancel()
 assert.equal(controls.tagB.dataset.ver,'V14')
 assert.equal(run('selected'),1)
 loc.hash='#104/'+encodeURIComponent('接点')+'/pair/R'
 win.events.hashchange();await settle()
 assert.equal(run('house+"_"+shot+"_"+mode+"_"+selected'),'104_接点_pair_2')
 assert.ok(run('Math.abs(cx*width-488)<1&&Math.abs(cy*height-115)<1&&zoom===3.15'))
 controls.next.onclick();await settle()
 assert.equal(decodeURIComponent(loc.hash),'#104/斜面/pair/R')
 controls['001'].onclick();await settle()
 assert.equal(decodeURIComponent(loc.hash),'#001/斜面/pair/R')
 key('0');assert.equal(run('selected'),-1)
 console.log('PASS',w,h,dpr,'104 joint, timber highlights, narrow edges, angle plots, 17 views, 34 images, modes, links, deep focus, native pixels, face counts, wipe, hold, hash, next')
}
;(async()=>{await check(1680,860,1);await check(375,500,2);await check(320,306,3);await check(675,193,2);await check(960,560,1.5);await check(1511,847,1.25)})().catch(err=>{console.error(err);process.exitCode=1})
