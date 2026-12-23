# Bakes the Cycles look onto the maps of the live boot: light and colour together for the worn and the cared-for state, the fine relief, and how much the neighbours shade.
# blender -b -P src/bake5.py -- <boot5.npz> <low5.npz> <out folder/> <A|B> <size> <samples> [only these pieces]
# The whole way, one job at a time: boot5.py, low5.py, front5.py, then this with 2048 32 for A wing | A vamp | A quarter,band | A counter,tongue,lining,tab | A together |
# B welt,outsole | B rubber,lift1,lift2,lift3 | B insole,cork,shank,rib | B together, then A 2048 2 mask, then extra5.py, brush5.py, pack5.py ... all, build.sh, stills5.py land / port / end.
import sys,os
argv=sys.argv[sys.argv.index('--')+1:];HI,LO,OUT,AT,SZ,SP=argv[:6];ONLY=argv[6].split(',') if len(argv)>6 else None;SZ,SP=int(SZ),int(SP)
sys.argv=['x','--',HI,'none','n','1','1','bake'];HERE=os.path.dirname(os.path.abspath(__file__));exec(compile(open(HERE+'/shot5.py',encoding='utf8').read().split('# ---------------------------------------------------------------- camera and render')[0],'shot5','exec'))
P=bpy.context.preferences.addons['cycles'].preferences;P.compute_device_type='OPTIX';P.get_devices();[setattr(d_,'use',d_.type=='OPTIX') for d_ in P.devices];S.render.engine='CYCLES';C=S.cycles;C.device='GPU';C.max_bounces=6;C.diffuse_bounces=3;C.glossy_bounces=2;C.sample_clamp_indirect=6;C.use_denoising=False;C.use_adaptive_sampling=False
print(f'scene {time.time()-T0:.0f}s',flush=True);LD=np.load(LO);NM=[str(k) for k in LD[AT]];PN=[str(k) for k in D['PN']]
# ---- thread and hole walls, split by the piece they are sewn to
own={k:[parts[k]] for k in NM}
for g in('thread','walls'):
    o=parts[g];v,f,p=D[g+'.v'],D[g+'.f'],D[g+'.part'].astype(int);mt=o.data.materials[0]
    for i,k in enumerate(PN):
        if k not in own or not(p==i).any():continue
        m_=np.nonzero(p==i)[0];mp=np.full(len(v),-1);mp[m_]=np.arange(len(m_));ff=mp[f[p[f[:,0]]==i]][:,::-1];q=mesh(g+'.'+k,v[m_],ff,type('x',(),{'m':mt}),{'rnd':D['thread.rnd'][m_]} if g=='thread' else {});own[k].append(q)
    bpy.data.objects.remove(o);parts.pop(g)
extra=dict(band=[bpy.data.objects['eyelets']],welt=[parts['wthread']])
if AT=='B':   # the sewn thread of the uppers only shades here
    pass
if 'lining' in parts and AT=='A':parts['lining'].data.flip_normals()   # one thin sheet: light is worked out for the side its faces look to, and one sees it from inside
ALL=[o for o in co.objects if o.type=='MESH' and o.name!='paper']
# ---- the live pieces
low={}
for k in NM:
    v,f,uv=LD[k+'.v'],LD[k+'.f'],LD[k+'.uv'];fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);n=np.stack([sum(np.bincount(f[:,i],fn[:,c],len(v)) for i in range(3)) for c in range(3)],1);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
    if k=='rubber':wa=np.clip((-v[:,0]-7.6+.40*v[:,2])/7.2,0,1);v=v.copy();v[:,1]=np.maximum(v[:,1],wa*wa*.50)    # the page wears it down by the same rule
    mt=M('low_'+k);tx=mt.t.nodes.new('ShaderNodeTexImage');o=mesh('low_'+k,v,f,mt);u=o.data.uv_layers.new(name='UVMap');u.data.foreach_set('uv',uv[f.ravel()].astype(np.float32).ravel());o.data.attributes.new('N','FLOAT_VECTOR','POINT').data.foreach_set('vector',np.stack([n[:,0],-n[:,2],n[:,1]],1).astype(np.float32).ravel());low[k]=o
IMS={q:bpy.data.images.new(f'bake{q}',SZ*q,SZ*q,alpha=True,float_buffer=True) for q in(1,2)};IM=IMS[1]
for q in IMS.values():q.colorspace_settings.name='Non-Color'
for o in low.values():
    t=o.data.materials[0].t if hasattr(o.data.materials[0],'t') else o.data.materials[0].node_tree
    for q in t.nodes:
        if q.type=='TEX_IMAGE':q.image=IM;t.nodes.active=q
def px(q):   # first row on top; the double-size ones are averaged down, only over what was hit
    im=IMS[q];n=SZ*q;a=np.empty(n*n*4,np.float32);im.pixels.foreach_get(a);a=a.reshape(n,n,4)[::-1]
    if q==1:return a.copy()
    w=(a[...,3:]>.5).astype(np.float32);b=a[...,:3]*w;o=np.zeros((SZ,SZ,4),np.float32)
    for i in(0,1):
        for j in(0,1):o[...,:3]+=b[i::2,j::2];o[...,3]+=w[i::2,j::2,0]
    o[...,:3]/=np.maximum(o[...,3:],1.);o[...,3]/=4;return o
def care(v):
    for m in bpy.data.materials:
        for q in m.node_tree.nodes if m.node_tree else ():
            if q.name.startswith('CARE'):q.outputs[0].default_value=v
# every material can show one of its own values instead of being lit
SHOW={}
for m in bpy.data.materials:
    b=m.node_tree.nodes.get('Principled BSDF') if m.node_tree else None
    if not b or m.name.startswith(('low_','first_')) or m.name=='paper':continue
    t=m.node_tree;N=t.nodes.new;K=t.links.new;q=lambda n:b.inputs[n].links[0].from_socket if b.inputs[n].is_linked else None;nr=q('Coat Normal') or q('Normal')
    if nr is None:nr=N('ShaderNodeNewGeometry').outputs['Normal']
    ma=N('ShaderNodeVectorMath');ma.operation='MULTIPLY_ADD';K(nr,ma.inputs[0]);ma.inputs[1].default_value=(.5,)*3;ma.inputs[2].default_value=(.5,)*3
    cb=N('ShaderNodeCombineXYZ');w=q('Coat Weight')
    if w:K(w,cb.inputs[0])
    else:cb.inputs[0].default_value=b.inputs['Coat Weight'].default_value
    w=q('Roughness')
    if w:K(w,cb.inputs[1])
    else:cb.inputs[1].default_value=b.inputs['Roughness'].default_value
    w=q('Metallic')
    if w:K(w,cb.inputs[2])
    else:cb.inputs[2].default_value=b.inputs['Metallic'].default_value
    e1=N('ShaderNodeEmission');K(ma.outputs[0],e1.inputs[0]);e2=N('ShaderNodeEmission');K(cb.outputs[0],e2.inputs[0]);e3=N('ShaderNodeEmission');bc=q('Base Color')
    if bc:K(bc,e3.inputs[0])
    else:e3.inputs[0].default_value=b.inputs['Base Color'].default_value
    SHOW[m]=dict(lit=b.outputs[0],nrm=e1.outputs[0],coat=e2.outputs[0],col=e3.outputs[0],out=t.nodes['Material Output'].inputs[0])
def show(k):
    for m,s in SHOW.items():m.node_tree.links.new(s[k],s['out'])
def only(vis):
    for o in ALL:o.hide_render=o not in vis
def bake(target,src,kind,spp,flt=None,q=2):
    for m in target.data.materials:
        for t in m.node_tree.nodes:
            if t.type=='TEX_IMAGE':t.image=IMS[q];m.node_tree.nodes.active=t
    for o in bpy.context.selected_objects:o.select_set(False)
    for o in src:o.hide_render=False;o.select_set(True)
    target.hide_render=False;target.select_set(True);bpy.context.view_layer.objects.active=target;C.samples=spp;kw=dict(pass_filter=flt) if flt else {}
    bpy.ops.object.bake(type=kind,use_selected_to_active=bool(src),cage_extrusion=.09,max_ray_distance=.24,margin=0,use_clear=True,target='IMAGE_TEXTURES',save_mode='INTERNAL',**kw);target.hide_render=True;return px(q)
for o in low.values():o.hide_render=True
# ---- worlds: at home on the paper; the pieces of the sole float free, with light from below as well
w2=bpy.data.worlds.new('float');w2.use_nodes=True;t=w2.node_tree;N=t.nodes.new;K=t.links.new;g=N('ShaderNodeTexCoord');s_=N('ShaderNodeSeparateXYZ');K(g.outputs['Generated'],s_.inputs[0]);r_=N('ShaderNodeMapRange');r_.interpolation_type='SMOOTHSTEP';K(s_.outputs[2],r_.inputs[0])
for i,v in enumerate((-.75,.25,.78,.15)):r_.inputs[i+1].default_value=v
K(r_.outputs[0],t.nodes['Background'].inputs[1]);t.nodes['Background'].inputs[0].default_value=(.97,.97,.96,1)
acc={}
def add(key,a,m):
    if key not in acc:acc[key]=np.zeros((SZ,SZ,3),np.float32)
    if m is None:np.maximum(acc[key],a[...,:3],out=acc[key])   # baked without a source: alpha says nothing, the rest is black
    else:acc[key][m]=a[...,:3][m]
DI,LI={'DIRECT','INDIRECT','COLOR'},{'DIRECT','INDIRECT'};cov,hit=np.zeros((SZ,SZ),bool),np.zeros((SZ,SZ),np.float32)
if AT=='B':S.world=w2;pap.hide_render=True
if ONLY==['mask']:   # where the polish starts, for all pieces of the upper
    for k in NM:
        state='first';mm=M('first_'+k);g=cared(mm);state='bake';e=mm.t.nodes.new('ShaderNodeEmission');mm.t.links.new(g.o,e.inputs[0]);mm.t.links.new(e.outputs[0],mm.t.nodes['Material Output'].inputs[0]);tx=mm.t.nodes.new('ShaderNodeTexImage');tx.image=IM;mm.t.nodes.active=tx;low[k].data.materials[0]=mm.m;add('M',bake(low[k],[],'EMIT',2),None)
    np.savez(OUT+'A-mask.npz',M=acc['M'].astype(np.float16));print(f'done {time.time()-T0:.0f}s',flush=True);sys.exit()
for k in NM if (ONLY or [''])[0]!='together' else ():
    if ONLY and k not in ONLY:continue
    if os.environ.get('NEW'):only(set(own[k])|set(extra.get(k,[])));show('lit');care(1.);a=bake(low[k],own[k],'DIFFUSE',SP,DI);m=a[...,3]>.1;add('C',a,m);print(k,'new',flush=True);continue
    t1=time.time();src_=own[k];only(set(src_)|set(extra.get(k,[])));show('lit');lt=low[k].data.materials[0]
    care(0.);a=bake(low[k],src_,'DIFFUSE',SP,DI);m=a[...,3]>.1;hit[m]=a[...,3][m];cov|=m;add('W',a,m)
    care(1.);(add('C',bake(low[k],src_,'DIFFUSE',SP,DI),m) if k not in('insole','cork','shank','rib') else None);a=bake(low[k],src_,'DIFFUSE',SP*4,LI,1);add('LA',a,a[...,3]>.5)
    show('nrm');care(0. if k=='outsole' else 1.);add('N',bake(low[k],src_,'EMIT',4),m);show('coat');add('K',bake(low[k],src_,'EMIT',4),m)
    print(f'{k} {time.time()-t1:.0f}s, map {m.mean()*100:.1f}%',flush=True)
if os.environ.get('NEW'):np.savez(OUT+AT+'-'+ONLY[0]+'-new.npz',C=acc['C'].astype(np.float16));print(f'done {time.time()-T0:.0f}s',flush=True);sys.exit()
if (ONLY or [''])[0]!='together':np.savez(OUT+AT+'-'+(ONLY[0] if ONLY else 'all')+'.npz',cov=cov,hit=hit.astype(np.float16),**{k:v.astype(np.float16) for k,v in acc.items()});print(f'done {time.time()-T0:.0f}s',flush=True);sys.exit()
# ---- everything in its place: how much light is left
# piece by piece: joined into one, the rays of the lining stopped at the leather behind it
S.world=wd;pap.hide_render=False;show('lit');care(.5);only(set(ALL))
for k in [q for q in NM if len(ONLY or ())<2 or q in ONLY]:t1=time.time();a=bake(low[k],own[k],'DIFFUSE',SP*4,LI,1);add('LT',a,a[...,3]>.5);print(f'together {k} {time.time()-t1:.0f}s',flush=True)
np.savez(OUT+AT+'-together'+('-'+ONLY[1] if len(ONLY or ())>1 else '')+'.npz',LT=acc['LT'].astype(np.float16));print(f'done {time.time()-T0:.0f}s',flush=True)
