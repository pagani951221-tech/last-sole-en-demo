# Somebody who scrolls at once: open, wait 1.5 s, scroll at normal speed to the third stop, one picture every half second.  python src/early5.py [slow]
# Words and picture must belong together in every one of them. "slow" = a line of 4 Mbit/s, so the pictures are really needed. Sheets: shots/r5-early-d.jpg, r5-early-m.jpg
import os,io,http.server,threading,functools,sys
from PIL import Image
from playwright.sync_api import sync_playwright
D=os.path.abspath(os.path.dirname(__file__)+'/..');bad=0;SLOW='slow' in sys.argv
http.server.ThreadingHTTPServer.request_queue_size=128
class Q(http.server.SimpleHTTPRequestHandler):
  def log_message(s,*a):pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=D));threading.Thread(target=s.serve_forever,daemon=True).start()
WATCH="""window.LONG=[];window.WHEN={};new PerformanceObserver(l=>l.getEntries().forEach(e=>LONG.push([Math.round(e.startTime),Math.round(e.duration)]))).observe({entryTypes:['longtask']});
new MutationObserver(()=>{const e=document.documentElement;if(!e)return;if(!WHEN.live&&e.classList.contains('live'))WHEN.live=Math.round(performance.now());if(!WHEN.sharp&&e.dataset.sharp)WHEN.sharp=Math.round(performance.now())}).observe(document,{subtree:true,attributes:true})"""
NOW="""()=>{const c=[...document.querySelectorAll('.caps>li')].map(e=>e.classList.contains('on')),r=document.querySelector('.show').getBoundingClientRect(),i=document.querySelector('.still img');return {t:Math.round(performance.now()),at:+(-r.top/(r.height-innerHeight)*6.5).toFixed(2),step:c.indexOf(true),many:c.filter(Boolean).length,still:+document.querySelector('.still').className.slice(-1),pic:i.complete&&i.naturalWidth>0,live:document.documentElement.classList.contains('live')}}"""
with sync_playwright() as p:
  for w,h,n in((1440,900,'d'),(390,844,'m')):
    b=p.chromium.launch(channel='chrome',args=['--use-angle=d3d11','--enable-gpu','--ignore-gpu-blocklist']) # a new browser every time: nothing kept from an earlier visit
    m=w<800;g=b.new_context(viewport={'width':w,'height':h},is_mobile=m,has_touch=m,device_scale_factor=1).new_page();g.add_init_script(WATCH);c=g.context.new_cdp_session(g)
    if SLOW:c.send('Network.enable');c.send('Network.emulateNetworkConditions',{'offline':False,'latency':60,'downloadThroughput':5e5,'uploadThroughput':2e5})
    g.on('pageerror',lambda x:print('PAGE',str(x)[:300],flush=True));g.on('console',lambda x:print(x.type,x.text[:400],flush=True) if x.type in('error','warning') else None)
    g.goto(f'http://127.0.0.1:{s.server_port}/index.html',wait_until='commit');g.wait_for_timeout(1500);I=[];R=[]
    for i in range(24):
      y,z=g.evaluate("()=>{const r=document.querySelector('.show');return [scrollY,r.offsetTop+(r.offsetHeight-innerHeight)*3.15/6.5]}");d=min(h/2,z-y)
      if d>4 and m:
        F=lambda k,y=None:c.send('Input.dispatchTouchEvent',{'type':k,'touchPoints':[] if y is None else [{'x':w*.3,'y':y}]});F('touchStart',h*.8)
        for q in range(1,31):F('touchMove',h*.8-(d+12)*q/30);g.wait_for_timeout(14)
        F('touchEnd')
      elif d>4:c.send('Input.synthesizeScrollGesture',{'x':w*.3,'y':h*.8,'yDistance':-round(d),'speed':h,'gestureSourceType':'mouse','preventFling':True})
      else:g.wait_for_timeout(500)
      a=g.evaluate(NOW);R.append(a);ok=a['many']<=1 and (a['live'] or (a['many']==1 and a['pic'] and a['still']==a['step']));bad+=not ok;I.append(Image.open(io.BytesIO(g.screenshot(type='jpeg',quality=85))).convert('RGB'))
      if not ok:print('WRONG',a,flush=True)
      if a['live'] and a['at']>3.1 and sum(x['live'] and x['at']>3.1 for x in R)>3:break
    W=g.evaluate('WHEN');print(w,'live / sharp after ms:',W,'| stop:words',' '.join(f"{a['at']}:{a['step'] if a['step']>=0 else '-'}{'' if a['live'] else 'p'}" for a in R),'| over 50 ms after live',[x for x in g.evaluate('LONG') if x[0]>W.get('live',1e9)],'before',[x for x in g.evaluate('LONG') if x[0]<=W.get('live',1e9)],flush=True)
    k=8 if m else 4;cw=230 if m else 480;ch=cw*h//w;o=Image.new('RGB',(k*(cw+4),-(-len(I)//k)*(ch+4)))
    for i,x in enumerate(I):o.paste(x.resize((cw,ch),1),(i%k*(cw+4),i//k*(ch+4)))
    o.save(f'{D}/shots/r5-early-{n}{"-slow" if SLOW else ""}.jpg',quality=86);b.close()
print('ALL FINE' if not bad else f'{bad} WRONG');sys.stdout.flush();os._exit(bad>0)
