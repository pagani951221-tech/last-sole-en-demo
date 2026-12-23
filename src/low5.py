# The boot the page draws: every piece of boot5 thinned out where it is flat, unrolled and packed onto two maps (A upper, B sole).
# blender -b -P src/low5.py -- <boot5.npz> <out.npz>
import bpy,sys,numpy as np,time
src,out=sys.argv[sys.argv.index('--')+1:][:2];D=np.load(src);T0=time.time();bpy.ops.wm.read_factory_settings(use_empty=True);co=bpy.context.scene.collection
# where a piece is cut on the map, and how sharp each part of it is: x,z = middle of a triangle, y_ = how much it looks up
S=np.select
def slab(up,down,side,inner=.5):return lambda x,z,y_:np.where(y_>.6,0,np.where(y_<-.6,2,4+2*(z>0)+(x>1.))),{**{0:up,2:down},**{4+i:side*(inner if i<2 else 1) for i in range(4)}}
P=dict(wing=('A','wing_',9500,(lambda x,z,y_:S([(x<4.6)&(z>0),(x<6.6)&(z<=0)],[1,2],0),{0:1.,1:.72,2:.42})),
 vamp=('A','vamp_',6500,(lambda x,z,y_:S([(x<1.2)&(z>0),(x<2.6)&(z<=0)],[1,2],0),{0:1.,1:.62,2:.34})),
 quarter=('A','quarter_',6000,(lambda x,z,y_:1*(z>0),{0:.34,1:.54})),band=('A','band_',7600,(lambda x,z,y_:1*(z>0),{0:.38,1:.64})),counter=('A','counter_',2600,(lambda x,z,y_:1*(z>.0),{0:.38,1:.62})),
 tongue=('A','tongue_',1800,(lambda x,z,y_:0*x,{0:.46})),lining=('A','lining_',2600,(lambda x,z,y_:0*x,{0:.20})),tab=('A','tab',1100,None),
 welt=('B','welt',4600,(lambda x,z,y_:np.where(y_>.55,S([(z>0)&(x>1.),z>0,x>1.],[0,1,2],3),np.where(y_<-.55,4.+(z>0),6.+2*(z>0)+(x>1.))),{0:1.15,1:.75,2:.55,3:.42,4:.14,5:.14,6:.4,7:.5,8:.75,9:1.15})),
 outsole=('B','outsole',3400,slab(.22,.60,1.)),rubber=('B','rubber_',900,slab(.2,.55,.95)),lift1=('B','lift1',800,slab(.32,.32,.95)),lift2=('B','lift2',800,slab(.32,.32,.95)),lift3=('B','lift3',1000,slab(.32,.32,.95)),
 insole=('B','insole',1300,slab(.36,.46,.5)),cork=('B','cork',1300,slab(.36,.60,.62)),shank=('B','shank',420,(lambda x,z,y_:np.where(y_>.5,0,np.where(y_<-.5,1,2+(z>0))),{0:.6,1:.8,2:.6,3:.6})),rib=('B','rib',1500,(lambda x,z,y_:np.where(y_>.7,0,np.where(y_<-.7,1,2))*2+(z>0),{i:.42 for i in range(6)})))
def obj(name,v,f):
    me=bpy.data.meshes.new(name);n,k=f.shape;me.vertices.add(len(v));me.vertices.foreach_set('co',v.astype(np.float32).ravel());me.loops.add(n*k);me.loops.foreach_set('vertex_index',f.astype(np.int32).ravel());me.polygons.add(n);me.polygons.foreach_set('loop_start',np.arange(n,dtype=np.int32)*k);me.polygons.foreach_set('use_smooth',np.ones(n,bool));me.update(calc_edges=True);o=bpy.data.objects.new(name,me);co.objects.link(o);return o
def tri(o):
    me=o.data;n=len(me.vertices);v=np.empty(n*3,np.float32);me.vertices.foreach_get('co',v);me.calc_loop_triangles();m=len(me.loop_triangles);f=np.empty(m*3,np.int32);l=np.empty(m*3,np.int32);me.loop_triangles.foreach_get('vertices',f);me.loop_triangles.foreach_get('loops',l);return v.reshape(-1,3),f.reshape(-1,3),l.reshape(-1,3)
def pick(o):
    for q in bpy.context.selected_objects:q.select_set(False)
    o.select_set(True);bpy.context.view_layer.objects.active=o
res={}
for atlas in 'AB':
    obs=[]
    for name,(at,sr,want,cut) in P.items():
        if at!=atlas:continue
        v,f=D[sr+'.v'],D[sr+'.f'];f=f if f.shape[1]==3 else np.r_[f[:,[0,1,2]],f[:,[0,2,3]]]
        _,k,inv=np.unique(np.round(v/.0004).astype(np.int64),axis=0,return_index=True,return_inverse=True);inv=inv.ravel();v=v[k];f=inv[f]    # corners shared, so the thinning keeps the skin closed
        f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,2]!=f[:,0])]
        if name=='lining':f=f[:,::-1]    # seen from inside the shaft
        o=obj(name,v,f);m=o.modifiers.new('d','DECIMATE');m.ratio=want/len(v);m.use_collapse_triangulate=True;pick(o);bpy.ops.object.modifier_apply(modifier='d');v,f,_=tri(o);bpy.data.objects.remove(o)
        lo,hi=v.min(0),v.max(0);c,k=(hi+lo)/2,float((hi-lo).max()/2);v=np.round((v-c)/k*32767)/32767*k+c;ar=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1);f=f[ar>1e-7];fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);A3=np.linalg.norm(fn,axis=1);m=v[f].mean(1);vn=np.stack([sum(np.bincount(f[:,i],fn[:,c_],len(v)) for i in range(3)) for c_ in range(3)],1);vn/=np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-9);e_=np.max([np.linalg.norm(v[f[:,i]]-v[f[:,i-1]],axis=1) for i in range(3)],0);u_=np.where((A3/e_**2<.03)[:,None],vn[f].mean(1),fn/A3[:,None])    # a sliver looks where its corners look
        if cut:rg=np.asarray(cut[0](m[:,0],m[:,2],u_[:,1])).astype(int);dens=cut[1]
        else:nz=u_[:,2];rg=S([nz>.62,nz<-.62],[1,2],0);dens={0:.54,1:.4,2:.4}
        o=obj(name,v,f);o['c'],o['k']=c.tolist(),k;me=o.data;n=len(me.edges);e=np.empty(len(me.loops),np.int32);me.loops.foreach_get('edge_index',e);r3=np.repeat(rg,3);a,b=np.full(n,99),np.full(n,-1);np.minimum.at(a,e,r3);np.maximum.at(b,e,r3);me.attributes.new('uv_seam','BOOLEAN','EDGE').data.foreach_set('value',(a!=b));me.uv_layers.new(name='UVMap');pick(o);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.unwrap(method='MINIMUM_STRETCH',iterations=40,margin=0);bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale();bpy.ops.object.mode_set(mode='OBJECT')
        # same length on the map for the same length on the boot, then sharper or softer by region
        v,f,l=tri(o);uv=np.empty(len(o.data.loops)*2,np.float32);o.data.uv_layers[0].data.foreach_get('uv',uv);uv=uv.reshape(-1,2);w=uv[l];a2=np.abs((w[:,1,0]-w[:,0,0])*(w[:,2,1]-w[:,0,1])-(w[:,2,0]-w[:,0,0])*(w[:,1,1]-w[:,0,1])).sum();uv*=np.sqrt(A3.sum()/a2);uv[l.ravel()]*=np.repeat([dens[x] for x in rg.tolist()],3)[:,None]
        o.data.uv_layers[0].data.foreach_set('uv',(uv/60).astype(np.float32).ravel());obs.append(o);print(f'{time.time()-T0:5.1f}s',name,len(v),len(f),flush=True)
    for q in bpy.context.selected_objects:q.select_set(False)
    for o in obs:o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0];bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.pack_islands(rotate=True,scale=True,shape_method='CONCAVE',margin_method='FRACTION',margin=.0032);bpy.ops.object.mode_set(mode='OBJECT');area=0
    for o in obs:
        v,f,l=tri(o);uv=np.empty(len(o.data.loops)*2,np.float32);o.data.uv_layers[0].data.foreach_get('uv',uv);uv=np.round(uv.reshape(-1,2)[l.ravel()]*65535);k=np.c_[f.ravel(),uv];_,i,inv=np.unique(k,axis=0,return_index=True,return_inverse=True);inv=inv.ravel().reshape(-1,3);v2=v[f.ravel()[i]];u2=uv[i]/65535
        w=u2[inv];a=np.abs((w[:,1,0]-w[:,0,0])*(w[:,2,1]-w[:,0,1])-(w[:,2,0]-w[:,0,0])*(w[:,1,1]-w[:,0,1]))/2;area+=a.sum();a3=np.linalg.norm(np.cross(v2[inv[:,1]]-v2[inv[:,0]],v2[inv[:,2]]-v2[inv[:,0]]),axis=1)/2
        n=o.name;res[n+'.v'],res[n+'.f'],res[n+'.uv'],res[n+'.ck']=v2.astype(np.float32),inv.astype(np.int32),u2.astype(np.float32),np.r_[o['c'],o['k']];q=np.sqrt(a/a3)[a3>1e-4]*2048;print(f'   {n}: {len(v2)} corners, {len(inv)} triangles, px/cm at 2048: {np.percentile(q,5):.0f} {np.median(q):.0f} {np.percentile(q,95):.0f}',flush=True);bpy.data.objects.remove(o)
    print(atlas,f'filled {area*100:.0f}%',flush=True)
np.savez(out,A=np.array([k for k,p in P.items() if p[0]=='A']),B=np.array([k for k,p in P.items() if p[0]=='B']),**res);print('corners',sum(len(res[k]) for k in res if k.endswith('.v')),'triangles',sum(len(res[k]) for k in res if k.endswith('.f')))
