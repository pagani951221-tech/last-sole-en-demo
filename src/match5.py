# The live boot next to its Cycles picture, same camera, only where both show the boot.
# python src/match5.py <out.jpg> <view=cycles.npy> ...     view: d m k r (first screen desktop/phone, Colour, Ready). ?w = everything polished
import sys,io,os,base64,http.server,threading,functools,numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
D=os.path.abspath(os.path.dirname(__file__)+'/..')
def film(x):x=np.maximum(np.asarray(x,np.float32),0);y=np.where(x<=.6,x,.6+.385*(1-np.exp(-(x-.6)/.385)));y=y+.0016*(1-np.clip(x/.05,0,1));return np.where(y<=.0031308,y*12.92,1.055*np.maximum(y,1e-9)**(1/2.4)-.055)
http.server.ThreadingHTTPServer.request_queue_size=128
class Q(http.server.SimpleHTTPRequestHandler):
  def log_message(s,*a):pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=D));threading.Thread(target=s.serve_forever,daemon=True).start();rows=[]
with sync_playwright() as p:
  b=p.chromium.launch(channel='chrome',args=['--use-angle=d3d11','--enable-gpu','--ignore-gpu-blocklist'])
  for job in sys.argv[2:]:
    v,f=job.split('=');W,H=(390,844) if v[0]=='m' else (1440,900);k=dict(d=0,m=0,k=4,r=6)[v[0]];c=b.new_context(viewport={'width':W,'height':H},device_scale_factor=2 if v[0]=='m' else 1);g=c.new_page();g.on('console',lambda x:print(x.type,x.text[:900],flush=True) if x.type in('error','warning') else None);g.on('pageerror',lambda x:print('PAGE',str(x)[:600],flush=True))
    g.goto(f'http://127.0.0.1:{s.server_port}/index.html?still');g.wait_for_selector('html.live',state='attached',timeout=60000);g.wait_for_selector('html[data-sharp]',state='attached',timeout=60000)
    if k:g.evaluate("k=>{document.documentElement.style.scrollBehavior='auto';const r=document.querySelector('.show');scrollTo(0,r.offsetTop+(r.offsetHeight-innerHeight)*(k+.17)/6.5)}",k)
    g.wait_for_timeout(1800);g.evaluate(os.environ.get("JS","0"));
    for gain in os.environ.get('SCAN','').split(';'):
     u=g.evaluate("""o=>{if(o.g){BOOT.U.GAIN.value.set(...o.g);if(o.g.length>4)BOOT.U.WIDE.value=o.g[4]}const{S,G,U,R}=BOOT;let sc=G.vamp;while(sc.parent)sc=sc.parent;S.on=false;if(o.w)U.wipe.value=1.2;if(o.n)U.wipe.value=0;const hid=[];sc.traverse(e=>{if(e.renderOrder<0&&e.visible){e.visible=false;hid.push(e)}});R.setPixelRatio(o.d);R.setSize(S.W,S.H,false);R.render(sc,S.cam);return document.querySelector('#boot').toDataURL()}""",dict(g=[float(q) for q in gain.split(',')] if gain else 0,w='w' in v,n=k==4 and 'w' not in v,d=2 if v[0]=='m' else 1))
     L=np.asarray(Image.open(io.BytesIO(base64.b64decode(u.split(',')[1]))).convert('RGBA'),np.float32)/255;C=np.load(f).astype(np.float32);a=np.clip(C[...,3:],0,1);cc=film(C[...,:3]/np.maximum(a,1e-3))
     if L.shape[:2]!=C.shape[:2]:cc=np.asarray(Image.fromarray((np.clip(cc,0,1)*255).astype(np.uint8)).resize((L.shape[1],L.shape[0]),1),np.float32)/255;a=np.asarray(Image.fromarray((a[...,0]*255).astype(np.uint8)).resize((L.shape[1],L.shape[0]),1),np.float32)[...,None]/255
     m=(L[...,3]>.99)&(a[...,0]>.99);la=L[...,:3][m]*255;ca=cc[m]*255;lum=lambda x:x@np.array([.2126,.7152,.0722]);ll,cl=np.sort(lum(la)),np.sort(lum(ca));n=len(ll)//50;both=(L[...,3]>.5);one=(a[...,0]>.5);print(f"{v} {gain}: same outline {100*(both&one).sum()/(both|one).sum():.1f}% | mean cycles {ca.mean(0).round(1)} live {la.mean(0).round(1)} | darkest 2% {cl[:n].mean():.1f} / {ll[:n].mean():.1f} | lightest 2% {cl[-n:].mean():.1f} / {ll[-n:].mean():.1f} | middle {cl[len(cl)//2]:.1f} / {ll[len(ll)//2]:.1f} | typical difference {np.abs(la-ca).mean():.1f}",flush=True)
     bg=np.array([218,221,222.])/255;y,x=np.nonzero(one|both)
     if os.environ.get('Z'):zx,zy,zw,zh=map(int,os.environ['Z'].split(','));y,x=np.array([zy+10,zy+zh-10]),np.array([zx+10,zx+zw-10])
     y0,y1,x0,x1=max(0,y.min()-10),y.max()+10,max(0,x.min()-10),x.max()+10;co=lambda q,al:(q*al+bg*(1-al))[y0:y1,x0:x1];im=np.concatenate([co(cc,a),co(np.where(L[...,3:]>0,L[...,:3],0),L[...,3:])],1);im=Image.fromarray((np.clip(im,0,1)*255).astype(np.uint8));rows.append(im.resize((im.width*2,im.height*2),3) if os.environ.get('Z') else im)
     if gain!=os.environ.get('SCAN','').split(';')[-1]:rows.pop()
    c.close()
  b.close()
w=max(r.width for r in rows);o=Image.new('RGB',(w,sum(r.height+6 for r in rows)),'white');y=0
for r in rows:o.paste(r,(0,y));y+=r.height+6
o.save(sys.argv[1],quality=92);print(o.size);sys.stdout.flush();os._exit(0)
