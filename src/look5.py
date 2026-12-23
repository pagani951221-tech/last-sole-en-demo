# puts new pictures into the page's own first screen, old left, new right.   python src/look5.py <new d .npy> <new m .npy> <old d .jpg> <old m .jpg>
import sys,os,io,base64,http.server,threading,functools
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from film5 import pic
from PIL import Image
from playwright.sync_api import sync_playwright
D=os.path.abspath(os.path.dirname(os.path.abspath(__file__))+'/..');a=sys.argv[1:]
http.server.ThreadingHTTPServer.request_queue_size=128
class Q(http.server.SimpleHTTPRequestHandler):
  def log_message(s,*a):pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=D));threading.Thread(target=s.serve_forever,daemon=True).start()
with sync_playwright() as p:
  b=p.chromium.launch(channel='chrome',args=['--use-angle=d3d11','--enable-gpu','--ignore-gpu-blocklist'])
  for f,w,h,new,old in(('d',1440,900,a[0],a[2]),('m',390,844,a[1],a[3])):
    m=f=='m';g=b.new_context(viewport={'width':w,'height':h},is_mobile=m,has_touch=m,device_scale_factor=2 if m else 1).new_page();o=io.BytesIO();pic(new).save(o,'PNG')
    g.goto(f'http://127.0.0.1:{s.server_port}/index.html?still');g.wait_for_selector('#boot[data-ready]',state='attached',timeout=20000);g.wait_for_timeout(1500)
    g.evaluate("u=>new Promise(r=>{const c=document.querySelector('#boot'),i=new Image();i.style.cssText='position:absolute;inset:0;width:100%;height:100%;object-fit:cover';i.onload=()=>{c.style.visibility='hidden';setTimeout(r,400)};c.after(i);i.src=u})",'data:image/png;base64,'+base64.b64encode(o.getvalue()).decode())
    I=[Image.open(old).convert('RGB'),Image.open(io.BytesIO(g.screenshot())).convert('RGB')];O=Image.new('RGB',(I[0].width*2+8,I[0].height),'#fff');O.paste(I[0],(0,0));O.paste(I[1],(I[0].width+8,0));O.save(f'{D}/shots/r5-look-{f}.jpg',quality=92);print(f,O.size,flush=True);g.close()
os._exit(0)
