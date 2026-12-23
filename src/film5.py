# linear light of shot5.py -> the picture on the page.  python src/film5.py <a.npy> [b.npy ...] <out.jpg|png> [width]
import sys,numpy as np
from PIL import Image
EX=float(__import__('os').environ.get('EX','1.'))
def film(x,ex=EX):
    # straight in the middle, a soft shoulder so nothing burns out, a little toe so nothing is quite black
    x=np.asarray(x,np.float32)*ex;k=.60;x=np.where(x<k,x,k+(.985-k)*(1-np.exp(-(x-k)/(.985-k))));x=x+.0016*(1-np.clip(x/.05,0,1));s=np.where(x<=.0031308,x*12.92,1.055*np.clip(x,1e-6,1)**(1/2.4)-.055);return np.clip(s,0,1)
def pic(f):return Image.fromarray((film(np.load(f).astype(np.float32))*255+.5).astype(np.uint8))
if __name__=='__main__':
    a=sys.argv[1:];w=int(a.pop()) if a[-1].isdigit() else 0;o=a.pop();I=[pic(f) for f in a];h=min(i.height for i in I);I=[i.resize((round(i.width*h/i.height),h),Image.LANCZOS) if i.height!=h else i for i in I];O=Image.new('RGB',(sum(i.width for i in I)+8*(len(I)-1),h),'white');x=0
    for i in I:O.paste(i,(x,0));x+=i.width+8
    if w and w<O.width:O=O.resize((w,round(O.height*w/O.width)),Image.LANCZOS)
    O.save(o,quality=92);print(O.size)
