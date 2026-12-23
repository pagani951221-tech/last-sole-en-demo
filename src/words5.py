# Do all words stand on clear ground? For the picture shown first and for the live boot, at every stop and while scrolling.  python src/words5.py [1440x900 390x844 ...]
# Prints how much of a line of words has the boot, a loose part or the brush behind it, in percent. The soft shade on the ground does not count.
import os,sys,http.server,threading,functools
from playwright.sync_api import sync_playwright
D=os.path.abspath(os.path.dirname(__file__)+'/..');bad=0
http.server.ThreadingHTTPServer.request_queue_size=128
class Q(http.server.SimpleHTTPRequestHandler):
  def log_message(s,*a):pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=D));threading.Thread(target=s.serve_forever,daemon=True).start()
JS='''()=>{const K=3,c=document.createElement('canvas'),x=c.getContext('2d',{willReadFrequently:true});c.width=Math.ceil(innerWidth/K);c.height=Math.ceil(innerHeight/K);
window.BEHIND=el=>{x.clearRect(0,0,c.width,c.height);const b=el.getBoundingClientRect();if(el.tagName=='CANVAS'){const{S,G,R}=BOOT;let o=G.vamp;while(o.parent)o=o.parent;R.render(o,S.cam)}x.drawImage(el,b.left/K,b.top/K,b.width/K,b.height/K);const a=x.getImageData(0,0,c.width,c.height).data,o={},r=document.createRange();
 for(const e of document.querySelectorAll('.caps>li.on,header'))for(const n of e.querySelectorAll('h1,h2,p,button,.brand,nav a')){const s=getComputedStyle(n);if(s.display=='none'||n.className=='go'||n.className=='brand'&&s.backgroundColor!='rgba(0, 0, 0, 0)')continue;r.selectNodeContents(n);for(const q of n.tagName=='BUTTON'?[n.getBoundingClientRect()]:r.getClientRects()){let m=0,t=0;for(let j=Math.max(0,q.top/K|0);j<Math.min(c.height,q.bottom/K);j++)for(let i=Math.max(0,q.left/K|0);i<Math.min(c.width,q.right/K);i++){t++;m+=a[(j*c.width+i)*4+3]>235}const v=t?Math.round(100*m/t):0;if(v>1)o[n.textContent.trim().slice(0,16)]=Math.max(v,o[n.textContent.trim().slice(0,16)]||0)}}return o}}'''
with sync_playwright() as p:
  b=p.chromium.launch(channel='chrome',args=['--use-angle=d3d11','--enable-gpu','--ignore-gpu-blocklist'])
  for z in sys.argv[1:] or ['1440x900','390x844','390x664','360x640']:
    w,h=map(int,z.split('x'));m=w<800;g=b.new_context(viewport={'width':w,'height':h},screen={'width':w,'height':h},is_mobile=m,has_touch=m,device_scale_factor=2 if m else 1).new_page();g.on('pageerror',lambda x:print('PAGE ERROR',str(x)[:300]))
    held=[];g.route('**/scene.js*',lambda r:held.append(r));g.goto(f'http://127.0.0.1:{s.server_port}/index.html?still',wait_until='commit');g.wait_for_function('document.querySelector(".still img")?.complete&&document.fonts.status=="loaded"');g.wait_for_timeout(500);g.evaluate(JS)
    go=lambda f:g.evaluate("f=>{const r=document.querySelector('.show');scrollTo({top:r.offsetTop+(r.offsetHeight-innerHeight)*f/6.5,behavior:'instant'})}",f);A=[]
    for k in range(7):go(k+.17*(k>0));g.wait_for_timeout(500);A.append(g.evaluate("()=>BEHIND(document.querySelector('.still img'))"))
    go(0);g.wait_for_timeout(300);held[0].continue_();g.wait_for_selector('html.live',state='attached',timeout=60000);B=[]
    for k in range(7):go(k+.17*(k>0));g.wait_for_timeout(1900);B.append(g.evaluate("()=>BEHIND(document.querySelector('#boot'))"))
    C={}
    for i in range(0,131):   # and on the way: down at a calm pace, only lines that can be read
      go(i*.05);g.wait_for_timeout(70);r=g.evaluate("()=>{const e=document.querySelector('.caps>li.on');return e&&+getComputedStyle(e).opacity<.4?{}:BEHIND(document.querySelector('#boot'))}")
      for k,v in r.items():C[k]=max(C.get(k,(0,0)),(v,round(i*.05,2)))
    bad+=any(A)+any(B)+bool(C);print(z,'| picture:',A if any(A) else 'clear at all 7 stops','| live:',B if any(B) else 'clear at all 7 stops','| on the way:',C or 'clear',flush=True);g.context.close()
print('ALL FINE' if not bad else 'LOOK AT THESE');sys.stdout.flush();os._exit(0)
