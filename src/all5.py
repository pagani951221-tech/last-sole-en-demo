# One sheet of the LIVE page: every stop on the phone, first screen next to its Cycles picture, a close-up at 100 %, the boot polished all over.
# python src/all5.py <Cycles picture already laid into the page, 1440x900> <out.jpg>
import sys,os,io,http.server,threading,functools
from PIL import Image
from playwright.sync_api import sync_playwright
D=os.path.abspath(os.path.dirname(__file__)+'/..')
http.server.ThreadingHTTPServer.request_queue_size=128
class Q(http.server.SimpleHTTPRequestHandler):
  def log_message(s,*a):pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=D));threading.Thread(target=s.serve_forever,daemon=True).start()
with sync_playwright() as p:
  b=p.chromium.launch(channel='chrome',args=['--use-angle=d3d11','--enable-gpu','--ignore-gpu-blocklist'])
  def page(w,h,d):
    m=w<800;g=b.new_context(viewport={'width':w,'height':h},is_mobile=m,has_touch=m,device_scale_factor=d).new_page();g.on('pageerror',lambda x:print('PAGE',str(x)[:300]));g.goto(f'http://127.0.0.1:{s.server_port}/index.html?still');g.wait_for_selector('html.live',state='attached',timeout=60000);g.wait_for_selector('html[data-sharp]',state='attached',timeout=60000);return g
  go=lambda g,k:(g.evaluate("k=>{const r=document.querySelector('.show');scrollTo({top:k?r.offsetTop+(r.offsetHeight-innerHeight)*(k+.17)/6.5:0,behavior:'instant'})}",k),g.wait_for_timeout(2000));shot=lambda g:Image.open(io.BytesIO(g.screenshot())).convert('RGB')
  g=page(390,844,2);M=[]
  for k in range(7):go(g,k);M.append(shot(g))
  g=page(1440,900,1);go(g,0);A=shot(g);go(g,3);Z=shot(g).crop((150,110,1146,732));go(g,0);g.click('#polish');g.wait_for_timeout(6500);F=shot(g);b.close()
G=8;W=2000;pw=(W-6*G)//7;ph=round(pw*844/390);dw=(W-G)//2;dh=round(dw*900/1440);o=Image.new('RGB',(W,ph+2*dh+2*G),'white')
for i,x in enumerate(M):o.paste(x.resize((pw,ph),1),(i*(pw+G),0))
C=Image.open(sys.argv[1]).convert('RGB')
for i,x in enumerate((A,C)):o.paste(x.resize((dw,dh),1),(i*(dw+G),ph+G))
o.paste(Z.crop((0,0,dw,dh)),(0,ph+dh+2*G));o.paste(F.resize((dw,dh),1),(dw+G,ph+dh+2*G));o.save(sys.argv[2],quality=90);print(o.size);sys.stdout.flush();os._exit(0)
