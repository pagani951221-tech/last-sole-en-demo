# What the live page needs besides the boot itself: the shadow on the ground, the light on small things, the brush.
# blender -b -P src/extra5.py -- <boot5.npz> <out folder/>
import sys,os
argv=sys.argv[sys.argv.index('--')+1:];HI,OUT=argv[:2]
sys.argv=['x','--',HI,'none','n','1','1','first'];HERE=os.path.dirname(os.path.abspath(__file__));exec(compile(open(HERE+'/shot5.py',encoding='utf8').read().split('# ---------------------------------------------------------------- camera and render')[0],'shot5','exec'))
P=bpy.context.preferences.addons['cycles'].preferences;P.compute_device_type='OPTIX';P.get_devices();[setattr(d_,'use',d_.type=='OPTIX') for d_ in P.devices];S.render.engine='CYCLES';C=S.cycles;C.device='GPU';C.max_bounces=6;C.diffuse_bounces=3;C.glossy_bounces=2;C.sample_clamp_indirect=6;C.use_adaptive_sampling=False;S.cycles_curves.shape='RIBBONS'
BOOT=[o for o in co.objects if o.type=='MESH' and o.name!='paper'];res={}
def img(w,h):
    im=bpy.data.images.new('b',w,h,alpha=True,float_buffer=True);im.colorspace_settings.name='Non-Color';return im
def bake(o,im,kind,spp,flt=None):
    for q in bpy.context.selected_objects:q.select_set(False)
    o.select_set(True);bpy.context.view_layer.objects.active=o;t=o.data.materials[0].node_tree;x=t.nodes.get('BK') or t.nodes.new('ShaderNodeTexImage');x.name='BK';x.image=im;t.nodes.active=x;C.samples=spp
    bpy.ops.object.bake(type=kind,margin=0,use_clear=True,target='IMAGE_TEXTURES',save_mode='INTERNAL',**(dict(pass_filter=flt) if flt else {}));a=np.empty(im.size[0]*im.size[1]*4,np.float32);im.pixels.foreach_get(a);return a.reshape(im.size[1],im.size[0],4)[::-1].copy()
LI={'DIRECT','INDIRECT'};fr={}
# ---- the ground: how much of its light is left, seen from above. Columns run along x, rows from far (-z) to near (+z)
def ground(cx,cz,w,d,n):
    v=np.array([[cx-w/2,.004,cz-d/2],[cx+w/2,.004,cz-d/2],[cx+w/2,.004,cz+d/2],[cx-w/2,.004,cz+d/2]]);m=M('gr');m.set(Base_Color=(.318,.327,.332),Roughness=.75,Specular_IOR_Level=.2);o=mesh('ground',v,np.array([[0,3,2,1]]),m);u=o.data.uv_layers.new(name='UVMap');q=np.array([[0,1],[0,0],[1,0],[1,1]],np.float32);u.data.foreach_set('uv',q.ravel());return o,img(n,round(n*d/w))
def pair(objs,at,n,spp):
    o,im=ground(*at,n);a=bake(o,im,'DIFFUSE',spp,LI)
    for x in objs:x.hide_render=True
    b=bake(o,im,'DIFFUSE',spp,LI)
    for x in objs:x.hide_render=False
    bpy.data.objects.remove(o);return a[...,:3]/np.maximum(b[...,:3],1e-4)
fl=(0.,-14.,76.,80.);res['floor']=pair(BOOT,fl,512,700);res['floor.at']=np.array(fl);print(f'ground {time.time()-T0:.0f}s',flush=True)
for x in BOOT:x.hide_render=True
before=set(co.objects)
for tag,at,dr in(('d',(-10.4,0,9.2),(.97,0,-.24)),('m',(8.0,0,10.9),(.70,0,-.71))):
    brush(at,dr);new=[o for o in co.objects if o not in before];res['brush.'+tag]=pair(new,(at[0],at[2]-2.,22.,22.),200,500)
    for o in new:bpy.data.objects.remove(o)
print(f'brush shadow {time.time()-T0:.0f}s',flush=True)
# ---- the light on a small ball, at home and floating: enough for laces, thread, metal and the brush
def ball(tag):
    n=48;t=np.linspace(0,np.pi,n+1);p=np.linspace(0,2*np.pi,2*n+1);Th,Ph=np.meshgrid(t,p,indexing='ij');N=np.stack([np.sin(Th)*np.cos(Ph),np.cos(Th),np.sin(Th)*np.sin(Ph)],-1);v=np.array([3.,13.,9.])+N.reshape(-1,3)*.6;I=np.arange(n)[:,None]*(2*n+1)+np.arange(2*n);f=np.stack([I,I+1,I+2*n+2,I+2*n+1],-1).reshape(-1,4);m=M('ball'+tag);m.set(Base_Color=(.5,.5,.5));o=mesh('ball',v,f,m);u=o.data.uv_layers.new(name='UVMap');uv=np.stack([np.broadcast_to(np.arange(2*n+1)/(2*n),(n+1,2*n+1)),np.broadcast_to(1-np.arange(n+1)[:,None]/n,(n+1,2*n+1))],-1).reshape(-1,2);u.data.foreach_set('uv',uv[f.ravel()].astype(np.float32).ravel())
    a=bake(o,img(96,48),'DIFFUSE',600,LI)[...,:3];th=(np.arange(48)+.5)/48*np.pi;ph=(np.arange(96)+.5)/96*2*np.pi;Th,Ph=np.meshgrid(th,ph,indexing='ij');x,y,z=np.sin(Th)*np.cos(Ph),np.cos(Th),np.sin(Th)*np.sin(Ph);B_=np.stack([x*0+1,x,y,z,x*y,y*z,x*z,3*y*y-1,x*x-z*z],-1).reshape(-1,9);w=np.sqrt(np.sin(Th)).ravel()[:,None];k,r_,_,_=np.linalg.lstsq(B_*w,a.reshape(-1,3)*w,rcond=None);res['sh.'+tag]=k;print('light',tag,'mean',a.mean((0,1)).round(3),'max',a.max().round(3),'fit off by',float(np.abs(B_@k-a.reshape(-1,3)).mean().round(4)),flush=True);bpy.data.objects.remove(o)
ball('home')
w2=bpy.data.worlds.new('float');w2.use_nodes=True;t=w2.node_tree;N=t.nodes.new;K=t.links.new;g=N('ShaderNodeTexCoord');s_=N('ShaderNodeSeparateXYZ');K(g.outputs['Generated'],s_.inputs[0]);r_=N('ShaderNodeMapRange');r_.interpolation_type='SMOOTHSTEP';K(s_.outputs[2],r_.inputs[0])
for i,v in enumerate((-.75,.25,.78,.15)):r_.inputs[i+1].default_value=v
K(r_.outputs[0],t.nodes['Background'].inputs[1]);t.nodes['Background'].inputs[0].default_value=(.97,.97,.96,1)
S.world=w2;pap.hide_render=True;ball('float');S.world=wd;pap.hide_render=False
# ---- the brush at rest: its wood unrolled (round the edge, then up and over), and its hair seen from the long side and from the end
at,dr=(-10.4,0,9.2),(.97,0,-.24);before=set(co.objects);brush(at,dr);bl=bpy.data.objects['block'];n=len(bl.data.vertices);k=n//400;v=np.empty(n*3,np.float32);bl.data.attributes['loc'].data.foreach_get('vector',v);loc=v.reshape(k,400,3)
prof=np.r_[0,np.cumsum(np.linalg.norm(np.diff(loc[:,100],axis=0),axis=1))];res['block']=loc;res['block.v']=prof/prof[-1];f=np.empty(len(bl.data.loops),np.int32);bl.data.loops.foreach_get('vertex_index',f);r_,c_=f//400,f%400;q=c_.reshape(-1,4);wrap=(q.max(1)-q.min(1)>200)[:,None]&(q<200);uu=np.where(wrap,q+400,q).ravel()/400;u=bl.data.uv_layers.new(name='UVMap');u.data.foreach_set('uv',np.stack([uu,1-res['block.v'][r_]],1).astype(np.float32).ravel())
res['wood']=bake(bl,img(1024,160),'DIFFUSE',400,{'DIRECT','INDIRECT','COLOR'})[...,:3]
e=bl.data.materials[0].node_tree;b=e.nodes['Principled BSDF'];nr=b.inputs['Normal'].links[0].from_socket;ma=e.nodes.new('ShaderNodeVectorMath');ma.operation='MULTIPLY_ADD';e.links.new(nr,ma.inputs[0]);ma.inputs[1].default_value=(.5,)*3;ma.inputs[2].default_value=(.5,)*3;em=e.nodes.new('ShaderNodeEmission');e.links.new(ma.outputs[0],em.inputs[0]);old=e.nodes['Material Output'].inputs[0].links[0].from_socket;e.links.new(em.outputs[0],e.nodes['Material Output'].inputs[0]);res['wood.n']=bake(bl,img(1024,160),'EMIT',1)[...,:3];e.links.new(old,e.nodes['Material Output'].inputs[0]);print(f'wood {time.time()-T0:.0f}s',flush=True)
dv=np.array(dr,float);dv/=np.linalg.norm(dv);sd=np.cross(dv,[0,1.,0]);bl.visible_camera=False;pap.visible_camera=False;S.render.film_transparent=True;C.use_denoising=True;C.denoiser='OPENIMAGEDENOISE';C.samples=300
def side(tag,look,wide,px):
    c=bpy.data.cameras.new('o');c.type='ORTHO';c.ortho_scale=wide;c.clip_end=2000;o=bpy.data.objects.new('o',c);co.objects.link(o);S.camera=o;mid=np.array(at)+np.array([0,1.0,0]);o.location=B(mid+look*60);o.rotation_euler=(B(mid)-B(mid+look*60)).to_track_quat('-Z','Y').to_euler();S.render.resolution_x=px;S.render.resolution_y=round(px*2.4/wide);S.render.resolution_percentage=100;f_=S.render.image_settings;f_.file_format='OPEN_EXR';f_.color_depth='16';f_.color_mode='RGBA';S.view_settings.view_transform='Standard';S.render.filepath=OUT+'hair-'+tag+'.exr';bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(OUT+'hair-'+tag+'.exr');im.colorspace_settings.name='Non-Color';a=np.empty(im.size[0]*im.size[1]*4,np.float32);im.pixels.foreach_get(a);res['hair.'+tag]=a.reshape(im.size[1],im.size[0],4)[::-1].copy()
side('long',sd if sd[2]>0 else -sd,11.6,1160);side('end',dv,4.4,440)
np.savez(OUT+'extra.npz',**{k:np.asarray(v,np.float32) for k,v in res.items()});print(f'done {time.time()-T0:.0f}s',flush=True)
