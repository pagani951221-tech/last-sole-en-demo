# The pictures for the moment before the live boot is there, cut out, taken from the live boot itself.  python src/stills5.py land|port|end [stops, e.g. 0,3]
import sys,os,io,base64,http.server,threading,functools
import numpy as np
from scipy.ndimage import gaussian_filter,binary_dilation
from PIL import Image,ImageFilter
from playwright.sync_api import sync_playwright
D=os.path.abspath(os.path.dirname(__file__)+'/..');A=sys.argv[1];P=A=='port';E=A=='end';w,h=(900,1200) if P else (1000,900) if E else (1980,900);KS=[int(k) for k in sys.argv[2].split(',')] if len(sys.argv)>2 else [0] if E else range(7);DOWN=1 if P or E else 1.16   # wide: some more ground below, for windows that are not that wide
http.server.ThreadingHTTPServer.request_queue_size=128
class Q(http.server.SimpleHTTPRequestHandler):
  def log_message(s,*a):pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=D));threading.Thread(target=s.serve_forever,daemon=True).start()
with sync_playwright() as p:
  b=p.chromium.launch(channel='chrome',args=['--use-angle=d3d11','--enable-gpu','--ignore-gpu-blocklist']);g=b.new_context(viewport={'width':w,'height':h},device_scale_factor=1).new_page()
  g.goto(f'http://127.0.0.1:{s.server_port}/index.html?still'+('&end' if E else ''));g.wait_for_selector('html.live',state='attached',timeout=60000);g.wait_for_selector('html[data-sharp]',state='attached',timeout=60000)
  for k in KS:
    g.evaluate("k=>{const r=document.querySelector('.show');scrollTo({top:k?r.offsetTop+(r.offsetHeight-innerHeight)*(k+.17)/6.5:0,behavior:'instant'})}",k);g.wait_for_timeout(2200)
    u=g.evaluate("([z,d])=>{const{S,G,R}=BOOT,v=S.cam.view;let o=G.vamp;while(o.parent)o=o.parent;const n=document.createElement('canvas');R.setPixelRatio(2);R.setSize(S.W,S.H*d,false);S.cam.setViewOffset(v.fullWidth,v.fullHeight,v.offsetX,v.offsetY,v.width,v.height*d);R.render(o,S.cam);n.width=S.W*z;n.height=Math.round(S.H*d*z);const c=n.getContext('2d');c.imageSmoothingQuality='high';c.drawImage(R.domElement,0,0,n.width,n.height);R.setSize(S.W,S.H,false);S.jump();return n.toDataURL()}",[1 if k or E else 1.5 if P else 1.2,DOWN])   # the first one is looked at longest: sharp on a good screen too
    i=Image.open(io.BytesIO(base64.b64decode(u.split(',')[1]))).convert('RGBA');f='end' if E else f's{k}'+('-m' if P else '')
    if E:x,y,X,Y=i.getchannel('A').point(lambda v:255*(v>10)).getbbox();i=i.crop((max(0,x-45),y,min(i.width,X+45),min(i.height,Y+45)))
    if k==0 and not P and not E:a=i.getchannel('A');i=i.convert('RGB').filter(ImageFilter.UnsharpMask(1.2,40,1));i.putalpha(a)   # it is shown smaller than it is, which softens it
    a=np.asarray(i).copy();A=a[...,3].astype(np.float32);b=binary_dilation(A>200,iterations=3);w=(~b).astype(np.float32);a[...,3]=np.where(b,A,np.round(gaussian_filter(A*w,3)/np.maximum(gaussian_filter(w,3),1e-3)))
    if E:   # stands free on the page: its shade runs out before the edge
      h,l=A.shape;r=np.clip(np.minimum(np.minimum(np.arange(l),l-1-np.arange(l))[None],(h-1-np.arange(h))[:,None])/60,0,1);a[...,3]=np.where(b,A,a[...,3]*r*r*(3-2*r))
    i=Image.fromarray(a)   # an even shade on the ground costs a third less
    i.save(f'{D}/img/{f}.webp',quality=80,alpha_quality=100,method=6);print(f,i.size,os.path.getsize(f'{D}/img/{f}.webp')//1024,'KB',flush=True)
sys.stdout.flush();os._exit(0)
