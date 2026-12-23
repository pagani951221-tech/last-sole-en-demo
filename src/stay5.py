# Rub a dull patch by mouse and by finger, scroll away and come back: is it still polished?  Then the button: how long until the whole boot shines.  python src/stay5.py
import os,io,time,http.server,threading,functools
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
D=os.path.abspath(os.path.dirname(__file__)+'/..');bad=0
http.server.ThreadingHTTPServer.request_queue_size=128
class Q(http.server.SimpleHTTPRequestHandler):
  def log_message(s,*a):pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=D));threading.Thread(target=s.serve_forever,daemon=True).start()
with sync_playwright() as p:
  for w,h,x,y in((1440,900,790,330),(390,844,120,470)):
    b=p.chromium.launch(channel='chrome',args=['--use-angle=d3d11','--enable-gpu','--ignore-gpu-blocklist']);m=w<800;g=b.new_context(viewport={'width':w,'height':h},is_mobile=m,has_touch=m,device_scale_factor=1).new_page();E=[];g.on('pageerror',lambda e:E.append(str(e)[:200]))
    g.goto(f'http://127.0.0.1:{s.server_port}/index.html?still');g.wait_for_selector('html[data-sharp]',state='attached',timeout=60000);g.wait_for_timeout(1500);c=g.context.new_cdp_session(g)
    see=lambda:np.asarray(Image.open(io.BytesIO(g.screenshot())).convert('RGB')).astype(np.float32)
    at=lambda I:I[y-22:y+22,x-22:x+22].mean((0,1)).round(1);A=see()
    if m:c.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x-25,'y':y}]})
    for i in range(90):
      q={'x':x+30*np.sin(i*.5),'y':y+20*np.sin(i*.17)}
      c.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[q]}) if m else g.mouse.move(q['x'],q['y']);g.wait_for_timeout(12)
    if m:c.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
    else:g.mouse.move(60,700)
    g.wait_for_timeout(2500);B=see();go=lambda t:(g.evaluate(f"scrollTo({{top:document.querySelector('.show').offsetHeight*{t},behavior:'instant'}})"),g.wait_for_timeout(2000));go(.45);go(0);g.wait_for_timeout(1200);C=see()
    changed=float(np.abs(at(B)-at(A)).max());lost=float(np.abs(at(C)-at(B)).max());ok=changed>8 and lost<4;bad|=not ok
    print(f'{w}x{h} rubbed patch: before {at(A)}, after {at(B)}, after scrolling away and back {at(C)}:','stays' if ok else 'LOOK AT THIS',flush=True)
    g.evaluate("document.querySelector('#polish').click()");t=time.time();L=[]
    while time.time()-t<7:L.append((time.time()-t,see()[int(h*.2):int(h*.9)]));g.wait_for_timeout(60)
    Z=L[-1][1];S=C[int(h*.2):int(h*.9)];new=np.abs(Z-S).max(2)>14;d=[(a,float((np.abs(f-Z).max(2)[new]<9).mean())) for a,f in L];print(f'   button: polished after',' '.join(f'{a:.1f}s {v*100:.0f}%' for a,v in d[::max(1,len(d)//14)]),f'| over 95 % at {next(a for a,v in d if v>.95):.1f} s; errors {E}',flush=True);b.close()
print('LOOK AT THESE' if bad else 'ALL FINE',flush=True);os._exit(0)
