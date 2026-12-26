"""V14. Rebalance sawn and tangential cuts in the existing metric stock field.
One additional 3-D fibre sample per material. No new bitmap, UV, bake, edge
classification, face mask, camera dependency or mesh attribute is required.
"""
from 分件 import users,bpy
from 整材 import Timber

KEY='V14木光'
# Calibrated to the existing swatches. Per row:
# resolved long-grain photo gain, new narrow-band tint, roughness spread,
# fractional film weight range, directional gloss spread, fibre relief.
PROFILES={
    '素榉':(.846,.125,.032,.24,.046,.079),
    '青黛':(.534,.128,.045,.30,.055,.064),
    '退朱':(.597,.115,.041,.27,.051,.056),
    '柱漆':(.375,.072,.036,.21,.046,.038),
}
ACTIVE=('V05','V07','V08','V09','V10','V11','V13')

def feed(socket):
    assert socket.is_linked and len(socket.links)==1, socket.name
    return socket.links[0].from_socket

class Surface(Timber):
    def finish(self,role):
        gain,tint,spread,weight,gloss,relief=PROFILES[role]
        wax=role=='素榉'
        column=role=='柱漆'
        assert self.m.get('V13木光') and not self.m.get(KEY)
        by={n.label:n for n in self.t.nodes if n.parent and n.parent.label.startswith(ACTIVE)}
        old=by['封护木色'].parent
        assert old.label==self.m['V13木光']
        self.base.label='V14 / '+role+' · 弦切木丝与髹层厚薄'
        self.base.label_size=30
        self.base.location=(old.location.x+250,old.location.y-7100)
        bs=by['V05 · 整材木胎']

        def val(key):return by[key].outputs[0]
        def assign(key,port,value):
            socket=by[key].inputs[port]
            assert socket.enabled and not socket.is_linked,(key,port)
            socket.default_value=value
        def madd(a,b,c,name):
            return self.node('Math',name,{0:a,1:b,2:c},'MULTIPLY_ADD').outputs[0]
        def bounded(a,lo,hi,name):return self.ramp(a,lo,hi,lo,hi,name)

        # A change in the surface tangent should never shear the photo.
        # Its radial coordinate loses resolution on tangential cuts. Ease its
        # contribution there, conserving the original banding on the end cut.
        # Use the stable geometry normal before bump, not the sampled bevel.
        normal=by['刨面法线'].outputs['Normal']
        radial=self.dot(val('单位径向'),normal,'木面与年层法向')
        amount=self.mul(radial,radial,'年层贴面程度')
        flat=self.ramp(amount,.27,.945,0.,1.,'弦切压缩区',True)
        along=val('木胎顺材占比')
        tangent=self.mul(flat,along,'弦切顺纹')
        source=by['薄髹透底'].inputs[1]
        assert feed(source).node==by['沿纹透底量']
        assign('沿纹透底量',4,gain)
        self.put(source,self.mul(feed(source),madd(tangent,-.32,1.,'弦切实拍留量'),'取样透底'))

        # The same fibres run through long, slanted and cross cuts. A
        # metre-space volume supplies the missing small striations between
        # growth bands, with a shorter longitudinal extent than the V10 pores.
        # No projection switches at corners. The new field almost vanishes at
        # exposed end grain, especially the sealed vermilion end of 104.
        q=val('同源纤维位置')
        spacing=(622.,667.,38.) if column else (751.,704.,64.)
        coords=self.vm(q,spacing,'木丝间距')
        fibres=self.noise(coords,1.,1.24,'细长纤束')['Fac']
        thread=self.ramp(fibres,.296,.704,-1.,1.,'纤束净密度',True)
        fraction=madd(along,.92,.08,'纵剖保留量')
        body=self.mul(thread,fraction,'连续纤维纹')
        figure=self.mul(body,madd(tangent,.42,.90,'弦切补纹量'),'木材长丝')
        rgb=bs.inputs['Base Color']
        self.put(rgb,self.vs(feed(rgb),madd(figure,tint,1.,'丝束透色'),'木丝本色'))

        # Residual relief in the wood is only a few microns. Use the same
        # existing bump stage, without embossing the pigment or the clear coat.
        height=by['顺纹管孔'].inputs['Height']
        self.put(height,madd(body,relief,feed(height),'留孔微高差'))
        # Modulate actual groove depth and colour separately. Restore the
        # intermediate grain band in shadow without darkening pore centres.
        if not wax:
            assign('漆中木丝',1,{'青黛':.171,'退朱':.140,'柱漆':.089}[role])
            assign('漆底暗丝',1,{'青黛':-.122,'退朱':-.092,'柱漆':-.065}[role])
        # Normalize the strength of the scraped or brushed passes around
        # the local ground. A thicker overlap gives a narrower lobe with
        # more film. The substrate remains porous underneath it.
        pass_field=val('刨刀进退' if wax else '搭头')
        ground=val('春材聚散' if wax else '底漆渗入')
        stroke=self.ramp(pass_field,.28,.72,-1.,1.,'局部抛光行程',True)
        soak=self.ramp(ground,.25,.75,.32,-.32,'木胎吸附差',True)
        profile=madd(stroke,.68,soak,'抛光与吸收')
        # In a broad tangential cut the light streak follows the bundle.
        # The outer layer gets only the slower component of the variation.
        medium=self.ramp(val('细纤维'),.26,.74,-1.,1.,'纵纹散射差',True)
        run=self.mul(along,medium,'侧面纤维光差')
        lobe=madd(run,.40,self.mul(profile,.60,'刨磨光泽量'),'顺丝与刨磨')
        rough=bs.inputs['Roughness']
        diff=madd(lobe,-spread,feed(rough),'木面粗糙度偏移')
        self.put(rough,bounded(diff,.352 if wax else .303,.72,'纤维面粗糙度'))
        top=bs.inputs['Coat Weight']
        film=self.mul(feed(top),madd(profile,weight,1.,'罩面余量'),'局部留膜')
        self.put(top,bounded(film,.017,.50,'透光膜层'))
        clear=bs.inputs['Coat Roughness']
        # The polished ridges have less effect where the wood is cut across.
        polish=self.mul(profile,madd(along,.71,.29,'端面收刷减弱'),'髹层局部抛光')
        final=madd(polish,-gloss,feed(clear),'清面光差')
        self.put(clear,bounded(final,.295 if wax else .228,.548,'收光粗糙度'))
        aniso=bs.inputs['Anisotropic']
        self.put(aniso,self.mul(feed(aniso),madd(lobe,-.21,1.,'纤维方向散射'),'顺纹各向异性'))
        self.m[KEY]=self.base.label

def materials(sc,k,ref):
    assert k in ('001','104')
    expected=ref['material']
    found=set()
    for m,objects in users(sc).items():
        if not m.get('V07木理'):continue
        row=expected[m.name]
        assert m.name not in found and m.get('V04木作') and m.get('V05木作')
        assert len(objects)==row['instances']
        assert not any(any(s in o.name for s in ('匾','行书','款印','题字','剑气凌霄','篆刻')) for o in objects)
        role=row['role']
        assert role in PROFILES and role in m.name
        assert bool(m.get('V11封端'))==(k=='104' and role=='退朱')
        found.add(m.name)
        yield m,row
    assert found==set(expected)

def audit(sc,k,ref):
    log={}
    for m,row in materials(sc,k,ref):
        frames=[n for n in m.node_tree.nodes if n.type=='FRAME' and n.label.startswith('V14 /')]
        assert len(frames)==1 and frames[0].label==m[KEY]
        frame=frames[0]
        v14=[n for n in m.node_tree.nodes if n.parent==frame]
        assert len({n.label for n in v14})==len(v14)
        outputs=[n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output]
        assert outputs
        bs=feed(outputs[0].inputs['Surface']).node
        assert bs.label=='V05 · 整材木胎'
        for key,label in (('Base Color','木丝本色'),('Roughness','纤维面粗糙度'),('Coat Weight','透光膜层'),('Coat Roughness','收光粗糙度'),('Anisotropic','顺纹各向异性')):
            node=feed(bs.inputs[key]).node
            assert node.parent==frame and node.label==label
        assert bs.inputs['Tangent'].is_linked and bs.inputs['Anisotropic'].is_linked
        active=set();todo=[bs]
        while todo:
            node=todo.pop()
            if node in active:continue
            active.add(node)
            todo.extend(link.from_node for sock in node.inputs for link in sock.links)
        assert sum(n.type=='TEX_NOISE' for n in v14)==1
        assert sum(n.type=='BUMP' for n in active)==(2 if row['role']=='素榉' else 3)
        assert set(v14).issubset(active),[n.label for n in v14 if n not in active]
        samples=[n for n in active if n.type=='TEX_IMAGE']
        assert len(samples)==1 and samples[0].image.packed_file and samples[0].image.name==row['sample']
        assert not any(n.type in ('AMBIENT_OCCLUSION','LIGHT_PATH','CAMERA','EMISSION') for n in active)
        if m.get('V11封端'):
            assert any(n.label=='湿润端纤维' for n in active)
        log[m.name]=dict(row,changed=True,added=1+len(v14),finish=m[KEY],endSeal=bool(m.get('V11封端')))
    return log

def apply(sc,k,ref):
    for m,row in materials(sc,k,ref):
        if not m.get(KEY):
            assert not any(n.type=='FRAME' and n.label.startswith('V14 /') for n in m.node_tree.nodes)
            Surface(m).finish(row['role'])
    bpy.context.view_layer.update()
    return audit(sc,k,ref)
