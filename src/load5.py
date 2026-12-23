# What a visitor loads, and how smooth it is while a hand rubs the boot, the button polishes it and the page scrolls.  python src/load5.py
import os,gzip,http.server,threading,functools,statistics as st
from playwright.sync_api import sync_playwright
D=os.path.abspath(os.path.dirname(__file__)+'/..');bad=0
http.server.ThreadingHTTPServer.request_queue_size=128
class Q(http.server.SimpleHTTPRequestHandler):
  def log_message(s,*a):pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=D));threading.Thread(target=s.serve_forever,daemon=True).start()
def kb(u):   # as it travels: text packed, the rest is packed already
  f=D+'/'+(u.split('://',1)[1].split('/',1)[1].split('?')[0] or 'index.html')
  if not os.path.isfile(f):return FAR.get(u,0)/1024
  b=open(f,'rb').read();return (len(gzip.compress(b,6)) if f.endswith(('.js','.css','.html','.svg')) else len(b))/1024
FAR={}   # fonts come from elsewhere: their size as it came in
REC="()=>{window.FR=[];window.LT=[];window.T0=performance.now();window.PO?.disconnect();(window.PO=new PerformanceObserver(l=>l.getEntries().forEach(e=>LT.push([Math.round(e.startTime-T0),Math.round(e.duration)])))).observe({type:'longtask'});let l=performance.now();const f=t=>{FR.push(t-l);l=t;window.RAF=requestAnimationFrame(f)};requestAnimationFrame(t=>{l=t;f(t)})}"
with sync_playwright() as p:
  for w,h in((1440,900),(390,844)):
    b=p.chromium.launch(channel='chrome',args=['--use-angle=d3d11','--enable-gpu','--ignore-gpu-blocklist']);m=w<800;g=b.new_context(viewport={'width':w,'height':h},is_mobile=m,has_touch=m,device_scale_factor=2 if m else 1).new_page();L=[];E=[];O=[]
    g.on('request',lambda r:(L.append(r.url),O.append(r) if '127.0.0.1' not in r.url else None));g.on('pageerror',lambda x:E.append(str(x)[:200]));g.on('console',lambda x:E.append(x.text[:200]) if x.type=='error' else None)
    g.goto(f'http://127.0.0.1:{s.server_port}/index.html?still',wait_until='commit');g.wait_for_selector('#boot[data-ready]',state='attached',timeout=60000);A=[u for u in dict.fromkeys(L) if '-l.webp' not in u and '-p.webp' not in u];g.wait_for_selector('html[data-sharp]',state='attached',timeout=60000);g.wait_for_timeout(500)
    g.evaluate("scrollTo({top:document.body.scrollHeight/2,behavior:'instant'})");g.wait_for_timeout(500);g.evaluate("scrollTo({top:document.body.scrollHeight,behavior:'instant'})");g.wait_for_timeout(1200);B=list(dict.fromkeys(L));FAR.update({r.url:r.sizes()['responseBodySize'] for r in O if r.url.startswith('http')});pic=[u for u in A if '/s0' in u]
    print(f'{w}x{h}: first picture {sum(map(kb,pic)):.0f} KB | before the first live frame {sum(map(kb,A)):.0f} KB in {len(A)} files | everything on the page {sum(map(kb,B)):.0f} KB in {len(B)} files | biggest',sorted(((round(kb(u)),u.split('/')[-1].split('?')[0]) for u in B),reverse=True)[:5],'| early and small',sorted(((round(kb(u)),u.split('/')[-1].split('?')[0]) for u in A if 'b5/' not in u),reverse=True)[:9],flush=True)
    g.evaluate("scrollTo({top:0,behavior:'instant'})");g.wait_for_timeout(1500);c=g.context.new_cdp_session(g);r={}
    def run(k,do):
      g.evaluate(REC);do();F,LT=g.evaluate("()=>{cancelAnimationFrame(RAF);return[FR.slice(3),LT]}");r[k]=f'{st.median(F):.1f} middle, {sorted(F)[int(len(F)*.99)]:.1f} for 99 of 100, {max(F):.1f} longest at {sum(F[:F.index(max(F))]):.0f} ms, over 50: {sum(x>50 for x in F)}, page busy over 50 ms {LT}';return F
    def rub():
      X=lambda i:(w*(.52+.28*((i//24)%2*2-1)*(((i%24)/24)*2-1)*.8),h*(.45+.25*i/300))
      if m:c.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':X(0)[0],'y':X(0)[1]}]})
      for i in range(300):
        x,y=X(i);c.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x,'y':y}]}) if m else c.send('Input.dispatchMouseEvent',{'type':'mouseMoved','x':x,'y':y});g.wait_for_timeout(8)
      if m:c.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
    def wheel():
      for i in range(110):g.evaluate(f"scrollTo({{top:{i}*document.querySelector('.show').offsetHeight/125,behavior:'instant'}})");g.wait_for_timeout(16)
    run('rubbing',rub);run('button',lambda:(g.evaluate("document.querySelector('#polish').click()"),g.wait_for_timeout(4200)));run('scrolling',wheel)
    print('   ',' | '.join(f'{k}: {v}' for k,v in r.items()),'| errors',E,flush=True);b.close()
os._exit(0)
