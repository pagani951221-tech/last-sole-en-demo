# The brush of the live page, measured in Cycles where it stands on the first screen: wood unrolled, hair all the way round in one strip, its shadow on the ground.
# blender -b -P src/brush5.py -- <boot5.npz> <bake folder/>   writes brush.npz; then python src/pack5.py ... brush
import sys,os
argv=sys.argv[sys.argv.index('--')+1:];HI,OUT=argv[:2];HERE=os.path.dirname(os.path.abspath(__file__));sys.argv=['x','--',HI,OUT]
src=open(HERE+'/extra5.py',encoding='utf8').read();exec(compile(src.split("fl=(0.,-14.,76.,80.)")[0],'extra5','exec'))   # room, light, bake() and pair() as in extra5.py
for x in BOOT:x.hide_render=True
base=set(co.objects);kill=lambda:[bpy.data.objects.remove(o) for o in [o for o in co.objects if o not in base]]
for tag,at,dr in(('d',(-10.4,0,9.2),(.97,0,-.24)),('m',(8.0,0,10.9),(.70,0,-.71))):brush(at,dr);res['brush.'+tag]=pair([o for o in co.objects if o not in base],(at[0],at[2]-2.,22.,22.),400,400);kill()
print(f'shadow {time.time()-T0:.0f}s',flush=True)
a,b=src.index("at,dr=(-10.4"),src.index("e=bl.data.materials[0]");exec(compile(src[a:b].replace('1024,160','2048,320').replace(',400,{',',260,{').replace('before=set(co.objects);',''),'wood','exec'));print(f'wood {time.time()-T0:.0f}s',flush=True)
# the outline the live bristles stand on (the same formula as in scene.js), evenly spaced, and which way each point looks
W,PX,H=2048,78.,2.4;t=np.linspace(0,2*np.pi,7201);c,s=np.cos(t),np.sin(t);O=np.stack([np.sign(c)*np.abs(c)**.55*4.98,np.sign(s)*np.abs(s)**.62*1.46],1);L=np.r_[0,np.cumsum(np.hypot(*np.diff(O,axis=0).T))];e=(np.arange(W)+.5)/W*L[-1];O=np.stack([np.interp(e,L,O[:,i]) for i in(0,1)],1)
q=np.roll(O,-9,0)-np.roll(O,9,0);an=np.unwrap(np.arctan2(-q[:,0],q[:,1]));k_=np.ones(61)/61;an=np.convolve(np.r_[an[-30:]-2*np.pi*np.sign(an[-1]-an[0]),an,an[:30]+2*np.pi*np.sign(an[-1]-an[0])],k_,'valid')   # the direction turns a little before the corner does
dv=np.array(dr,float);dv/=np.linalg.norm(dv);sd=np.cross(dv,[0,1.,0]);bl.visible_camera=False;pap.visible_camera=False;S.render.film_transparent=True;C.use_denoising=True;C.denoiser='OPENIMAGEDENOISE';C.samples=160
N_=36;w=round(11.8*PX);h=round(H*PX);cam=bpy.data.cameras.new('o');cam.type='ORTHO';cam.ortho_scale=w/PX;cam.clip_end=2000;o=bpy.data.objects.new('o',cam);co.objects.link(o);S.camera=o;S.render.resolution_x,S.render.resolution_y=w,h;S.render.resolution_percentage=100;f_=S.render.image_settings;f_.file_format='OPEN_EXR';f_.color_depth='16';f_.color_mode='RGBA';S.view_settings.view_transform='Standard';S.render.filepath=OUT+'hair.exr'
strip=np.zeros((h,W,4),np.float32);mid=np.array(at)+np.array([0,H/2-.2,0])
for i in range(N_):
    g=i/N_*2*np.pi;d=(an-g+np.pi)%(2*np.pi)-np.pi;wt=np.clip(1-np.abs(d)/(2*np.pi/N_),0,1)
    if wt.max()<=0:continue
    lk=np.cos(g)*dv+np.sin(g)*sd;o.location=B(mid+lk*60);o.rotation_euler=(B(mid)-B(mid+lk*60)).to_track_quat('-Z','Y').to_euler();bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(OUT+'hair.exr',check_existing=False);im.colorspace_settings.name='Non-Color';a=np.empty(w*h*4,np.float32);im.pixels.foreach_get(a);a=a.reshape(h,w,4)[::-1];bpy.data.images.remove(im)
    rt=np.cross([0,1.,0],lk);x=O@np.array([rt@dv,rt@sd]);u=np.clip(x*PX+w/2-.5,0,w-1.001);j=u.astype(int);fr_=(u-j)[None,:,None];strip+=(a[:,j]*(1-fr_)+a[:,j+1]*fr_)*wt[None,:,None]
res['strip']=strip;np.savez(OUT+'brush.npz',**{k:np.asarray(v,np.float32) for k,v in res.items()});print(f'done {time.time()-T0:.0f}s',flush=True)
