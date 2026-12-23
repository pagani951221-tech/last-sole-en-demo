# presses the real buttons: tags, turning, rubbing with a finger, keyboard, shoe type
import os,http.server,threading,functools
import sys;sys.stdout.reconfigure(encoding="utf8")
from playwright.sync_api import sync_playwright
D=os.path.abspath(os.path.dirname(__file__)+'/..')
http.server.ThreadingHTTPServer.request_queue_size=128
class Q(http.server.SimpleHTTPRequestHandler):
  def log_message(s,*a):pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=D));threading.Thread(target=s.serve_forever,daemon=True).start()
go="f=>{const r=document.querySelector('.show');scrollTo({top:r.offsetTop+(r.offsetHeight-innerHeight)*(f+.12*(f>0))/6.5,behavior:'instant'})}"
with sync_playwright() as p:
  b=p.chromium.launch(channel='chrome',args=['--use-angle=d3d11','--enable-gpu','--ignore-gpu-blocklist'])
  for w,h in((1440,900),(390,780)):
    m=w<800;g=b.new_context(viewport={'width':w,'height':h},is_mobile=m,has_touch=m,device_scale_factor=2 if m else 1).new_page();E=[];g.on('pageerror',lambda x:E.append(str(x)))
    g.goto(f'http://127.0.0.1:{s.server_port}/');g.wait_for_selector('#boot[data-ready]',state='attached');g.wait_for_timeout(3500)
    g.evaluate(go,5);g.wait_for_timeout(1800);out=[]
    for k in 'tabs laces lining colour clean seams toe welt sole heel'.split():
      r=g.evaluate(f"(()=>{{const r=document.querySelector('#tags [value={k}]').parentNode.querySelector('i').getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2,t=document.elementFromPoint(x,y);return[x,y,!!t?.closest('label')?.querySelector('[value={k}]')]}})()")
      (g.touchscreen.tap if m else g.mouse.click)(r[0],r[1]);g.wait_for_timeout(60);out.append((k,r[2],g.inner_text('#q-name'),g.inner_text('#q-cost')))
    g.wait_for_timeout(300);g.screenshot(path=f'{D}/shots/h{w}-tag.jpg',type='jpeg',quality=88);print(w,out,g.inner_text('#q-ready'))
    g.evaluate(go,6);g.wait_for_timeout(1600)
    if not m:
      g.mouse.move(900,500);g.mouse.down();g.mouse.move(500,500,steps=12);g.screenshot(path=f'{D}/shots/h{w}-turn.jpg',type='jpeg',quality=88);g.mouse.up()
    print('turn',g.evaluate('BOOT.drag.a.toFixed(2)'));g.evaluate("document.getElementById('prices').scrollIntoView({behavior:'instant'})");g.wait_for_timeout(300)
    if m:g.click('#kind label:nth-of-type(3)');print(g.inner_text('#job-sole'),'|',g.inner_text('#job-heel'))
    if m:
      g.evaluate("scrollTo({top:0,behavior:'instant'})");g.wait_for_timeout(1200);c=g.context.new_cdp_session(g)
      T=lambda t,x,y:c.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[] if t=='touchEnd' else [{'x':x,'y':y}]})
      T('touchStart',80,420)
      for i in range(24):T('touchMove',80+i*9,420+(i%6)*4);g.wait_for_timeout(16)
      g.screenshot(path=f'{D}/shots/h{w}-rub.jpg',type='jpeg',quality=88);T('touchEnd',0,0);print('page stayed',g.evaluate('scrollY'))
      T('touchStart',200,600)
      for i in range(20):T('touchMove',200,600-i*20);g.wait_for_timeout(12)
      T('touchEnd',0,0);g.wait_for_timeout(300);print('swipe up scrolls',g.evaluate('scrollY'))
    print('errors',E,flush=True)
os._exit(0)
