# Does anybody see the change from the first picture to the live boot? The same screen before and after, and what differs.  python src/swap5.py <sheet.jpg> [1440x900@1 ...]
import sys,os,io,http.server,threading,functools
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
D=os.path.abspath(os.path.dirname(__file__)+'/..')
http.server.ThreadingHTTPServer.request_queue_size=128
class Q(http.server.SimpleHTTPRequestHandler):
  def log_message(s,*a):pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=D));threading.Thread(target=s.serve_forever,daemon=True).start();rows=[]
with sync_playwright() as p:
  b=p.chromium.launch(channel='chrome',args=['--use-angle=d3d11','--enable-gpu','--ignore-gpu-blocklist'])
  for z in sys.argv[2:] or ['1440x900@1','1920x1080@1','1440x900@2','1100x800@1','390x844@3','390x664@3','360x640@3','768x1024@2']:
    a,d=z.split('@');w,h=map(int,a.split('x'));m=w<800;c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=float(d),is_mobile=m,has_touch=m);g=c.new_page();held=[];g.route('**/scene.js*',lambda r:held.append(r))
    g.goto(f'http://127.0.0.1:{s.server_port}/index.html?still',wait_until='commit');g.wait_for_function('document.querySelector(".still img")?.complete&&document.fonts.status=="loaded"');g.wait_for_timeout(700);A=Image.open(io.BytesIO(g.screenshot())).convert('RGB');held[0].continue_();g.wait_for_selector('html.live',state='attached',timeout=60000);g.wait_for_timeout(1500);B=Image.open(io.BytesIO(g.screenshot())).convert('RGB');c.close()
    x,y=[np.asarray(i.resize((w,h),1)).astype(np.float32) for i in(A,B)];e=np.abs(x-y).mean(2);boot=np.ptp(y,axis=2)>22;l=lambda q:q@np.array([.299,.587,.114],np.float32);X,Y=l(x),l(y)
    best=min((float(np.abs(np.roll(X,(j,i),(0,1))-Y)[8:-8,8:-8].mean()),i,j) for i in range(-3,4) for j in range(-3,4));gr=lambda q:float(np.abs(np.diff(q,axis=1))[:,:-1][boot[:,1:-1]].mean())
    print(f'{z}: difference on the boot {e[boot].mean():.1f} of 255, elsewhere {e[~boot].mean():.2f}, shift {best[1]},{best[2]} px, fine detail picture/live {gr(X)/gr(Y):.2f}',flush=True)
    k=360/h;rows.append([i.resize((round(w*k),360),1) for i in(A,B)]+[Image.fromarray(np.clip(e*4,0,255).astype(np.uint8)).convert('RGB').resize((round(w*k),360),1)])
  b.close()
W=max(sum(i.width+4 for i in r) for r in rows);o=Image.new('RGB',(W,364*len(rows)),'white')
for j,r in enumerate(rows):
  q=0
  for i in r:o.paste(i,(q,j*364));q+=i.width+4
o.save(sys.argv[1],quality=86);sys.stdout.flush();os._exit(0)
