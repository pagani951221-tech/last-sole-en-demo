# Builds the boot: every leather panel, the sole layers, heel lifts, stitches, holes, eyelets, laces.
# python src/boot.py  ->  src/_boot.npz   (then: blender -b -P src/ao.py, python src/pack.py)
# 1 unit = 1 cm. +x toe, +y up, +z the outer side. The ground is y=0.
import numpy as np,contourpy,os
from scipy.interpolate import CubicSpline,PchipInterpolator
from scipy.spatial import cKDTree
HERE=os.path.dirname(os.path.abspath(__file__));rng=np.random.default_rng(4)
P={}   # name -> dict(v,n,d,f)  d: 4 extra numbers per vertex for the shader
# ---------- outline of the insole seen from below
OX=np.array([15.25,15.05,14.55,13.7,12.5,11,9,6.8,4.5,2,-.6,-3,-5.5,-8,-10.2,-11.8,-12.9,-13.5,-13.75])
OW=np.array([0,.82,1.68,2.5,3.24,3.92,4.5,4.8,4.72,4.3,3.72,3.3,3.12,3.15,3.18,2.92,2.2,1.25,0])
_t=np.r_[0,np.cumsum(np.hypot(np.diff(OX),np.diff(OW)))];_sx,_sw=CubicSpline(_t,OX),CubicSpline(_t,OW);_u=np.linspace(0,_t[-1],3000);_x,_w=_sx(_u),np.maximum(0,_sw(_u))
half=lambda x:np.interp(-np.asarray(x,float),-_x,_w,left=0,right=0)
cen=lambda x:-.95*(np.clip(np.asarray(x,float),0,16)/15.3)**1.8
BY=PchipInterpolator([-14.5,-13.7,-10,-6.5,-3,0,3,6,10,13,15.3,16.5],[3.12,3.1,2.95,2.62,1.92,1.27,.95,.88,1.05,1.45,1.93,2.25])  # feather line height
# ---------- cross sections from toe to top: T front/top point, B bottom/back point, widest half width, where it is widest, roundness
K=np.array([[15.28,2.9,15.25,1.95,0,.42,2.2],[15.2,3.5,15.07,1.93,.95,.42,2.2],[14.7,4.15,14.5,1.8,1.95,.4,2.2],[13.5,4.72,13.3,1.52,2.98,.38,2.2],[11.7,5.2,11.4,1.18,3.98,.36,2.15],[9.6,5.82,9,1.0,4.7,.34,2.05],[7.6,6.72,6.4,.87,5.0,.33,1.92],[5.6,8.0,3.6,.92,4.86,.34,1.82],[3.8,9.55,.5,1.24,4.42,.36,1.78],[2.3,11.2,-3,2.12,4.02,.38,1.78],[1.15,12.85,-6.5,3.0,3.82,.40,1.83],[.4,14.15,-10,3.42,3.70,.41,1.93],[-.02,15.05,-12.6,3.59,3.62,.42,2.0],[-.2,15.6,-13.95,3.14,3.58,.43,2.02],[-.42,16.35,-14.3,5.1,3.58,.44,2.05],[-.68,17.3,-13.95,7.7,3.62,.45,2.08],[-.92,18.3,-12.92,10.4,3.72,.46,2.1],[-1.12,19.25,-12.32,13.3,3.92,.48,2.12],[-1.35,20.25,-12.3,16.7,4.14,.49,2.12],[-1.62,21.3,-12.66,20.6,4.36,.5,2.12],[-1.95,22.6,-13.05,22.9,4.5,.5,2.12]])
q=np.arange(len(K),dtype=float);SP=[PchipInterpolator(q,K[:,i]) if i in(4,) else CubicSpline(q,K[:,i]) for i in range(7)]
def section(s,n=700):
    Tx,Ty,Bx,By,W,tm,p=[float(f(s)) for f in SP]
    bottom=s<13;wb=float(half(Bx)) if bottom else 0.
    if s<2:W=max(0,float(half(Bx))+.12*min(1,s))
    if bottom:By=float(BY(Bx))
    W=max(W,wb+.02);a=np.linspace(0,1,n)
    # side curve from the bottom edge (a=0) to the top centre (a=1), denser at both ends
    t=.5-.5*np.cos(np.pi*a);lo=t<tm;h=np.empty(n)
    h[lo]=wb+(W-wb)*np.sqrt(np.clip(1-(1-t[lo]/tm)**2,0,1));r=(t[~lo]-tm)/(1-tm);h[~lo]=W*np.clip(1-r**p,0,1)**(1/p)
    X=Bx+(Tx-Bx)*t;Y=By+(Ty-By)*t
    if wb>0:m=60;k=np.linspace(0,1,m,endpoint=False);X=np.r_[np.full(m,Bx),X];Y=np.r_[np.full(m,By),Y];h=np.r_[wb*k,h]
    return X,Y,h
NU,NV=80,212   # points round one side, rows
# rows spaced evenly by distance on the surface (mean of front and back), closer at the toe
ss=np.r_[np.linspace(0,2,400)**2/2,np.linspace(2,len(K)-1,2600)[1:]];ss[:400]=np.linspace(0,1.414,400)**2
f=np.stack([g(ss) for g in SP[:4]],1);st=np.r_[0,np.cumsum(.45*np.hypot(*np.diff(f[:,:2],axis=0).T)+.45*np.hypot(*np.diff(f[:,2:],axis=0).T)+.9*np.abs(np.diff([half(b) if s<4 else half(12) for s,b in zip(ss,f[:,2])])))]
rows=np.interp(np.linspace(0,st[-1],NV),st,ss)
def surf(rows,nu):
    G=np.empty((len(rows),2*nu-1,3))
    for i,s in enumerate(rows):
        X,Y,h=section(s);L=np.r_[0,np.cumsum(np.sqrt(np.diff(X)**2+np.diff(Y)**2+np.diff(h)**2))];e=np.linspace(0,L[-1] if L[-1]>0 else 1,nu)
        x,y,z=np.interp(e,L,X),np.interp(e,L,Y),np.interp(e,L,h);c=cen(x)
        G[i,:nu]=np.stack([x,y,c-z],1);G[i,nu-1:]=np.stack([x,y,c+z],1)[::-1]      # column 0 = bottom centre on the inner side, nu-1 = top centre
    return G
G=surf(rows,NU);NC=2*NU-1;G[0,:,2]=cen(G[0,:,0])   # both sides meet at the very tip of the toe
def normals(G):
    a=np.gradient(G,axis=0);b=np.gradient(G,axis=1);n=np.cross(b,a);l=np.linalg.norm(n,axis=2,keepdims=True);n=n/np.maximum(l,1e-9)
    n[0]=[1,0,0];return n
from scipy.ndimage import gaussian_filter1d as gf
# take out the kink where the bottom turns up into the heel, then add the folds of a boot that has been worn a little
w=np.clip(np.minimum((rows-9.6)/1.6,(17.2-rows)/1.6),0,1)[:,None,None]
G0=G.copy();G=G*(1-w)+gf(G,2.6,axis=0,mode='nearest')*w;G=gf(G,.8,axis=0,mode='nearest')
k=np.clip(np.arange(len(G))/5,0,1)[:,None,None];G=G0*(1-k)+G*k   # the toe tip stays closed
def fold(G):
    n=normals(G);
    if np.mean(np.sum(n[60:]*(G[60:]-np.array([-5,12,0])),2))<0:n=-n
    x,y,z=G[...,0],G[...,1],G[...,2]-cen(G[...,0]);e=np.zeros_like(x);az=np.abs(z)
    for c,a,wd,sk in((7.0,.050,.20,.10),(6.15,.075,.26,-.12),(5.2,.060,.24,.16),(4.35,.035,.22,-.1)):
        d=(x+.30*az+sk*z*.5+.12*np.sin(z*1.7+c)-c)/wd;e+=a*(-np.exp(-d*d)+.55*np.exp(-((d-2.1)/1.5)**2)+.45*np.exp(-((d+2.1)/1.5)**2))*np.clip((y-3.0)/2.2,0,1)*np.clip((az+.6)/1.2,.35,1)
    for c,a,wd,sl in((12.6,.075,.42,.42),(11.2,.060,.38,.40),(14.2,.05,.45,.38)):
        d=(y+sl*(x+5)+.18*np.sin(x*.9+c)-c)/wd;e+=a*(-np.exp(-d*d)+.6*np.exp(-((d-2.2)/1.5)**2)+.6*np.exp(-((d+2.2)/1.5)**2))*np.clip((x+10.5)/3,0,1)*np.clip((3.2-x)/3,0,1)*np.clip(az/2,0,1)
    e+=.035*np.sin(x*.55+y*.32+1.2*np.sign(z))*np.clip((y-9)/4,0,1)*np.clip(az/2,0,1)
    return G+n*e[...,None]
G=fold(G);print('toe',np.round(G[:4,[0,8,16,30,50],:],3).tolist())
Nn=normals(G)
if np.mean(np.sum(Nn[60:]*(G[60:]-np.array([-5,12,0])),2))<0:Nn=-Nn
Nn[0]=[1,0,0];Nn[1]=Nn[1]*.6+Nn[0]*.4;Nn[1]/=np.linalg.norm(Nn[1],axis=1,keepdims=True)
X,Y,Z=G[...,0],G[...,1],G[...,2]-cen(G[...,0])
# ---------- pattern lines, drawn in side view
def curve(pts,n=60):
    p=np.array(pts,float);t=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T)**.5)];return np.stack([CubicSpline(t,p[:,i],bc_type='natural')(np.linspace(0,t[-1],n*len(p))) for i in(0,1)],1)
def inside(poly,x,y):
    r=np.zeros(x.shape,bool);a=poly;b=np.roll(poly,-1,0)
    for(x0,y0),(x1,y1) in zip(a,b):
        if y0==y1:continue
        c=(y0>y)!=(y1>y);r^=c&(x<(x1-x0)*(y-y0)/(y1-y0)+x0)
    return r
def sd2(line,poly):
    d=np.full(X.size,1e9);p=np.stack([X.ravel(),Y.ravel()],1);tr=cKDTree(line);d,_=tr.query(p);return np.where(inside(poly,X,Y).ravel(),d,-d).reshape(X.shape)
wing=curve([(-4.75,.6),(-4.35,2.7),(-3.5,3.95),(-2.1,4.62),(0,4.62),(2.4,4.12),(4.7,3.86),(6.3,4.08),(7.35,4.8),(7.6,5.75),(7.2,6.6),(6.55,7.3),(5.9,8.1),(5.5,9)]);WING=np.r_[wing,[(22,9),(22,-2),(-4.75,-2)]]
quar=curve([(3.4,12.2),(2.55,10.6),(1.55,8.9),(.55,7.3),(-.1,6.42),(-.85,6.15),(-2,6.45),(-3.7,7.05),(-5.6,7.35),(-7.3,7.0),(-8.5,6.05),(-9.15,4.75),(-9.4,3.2),(-9.45,2)]);QUAR=np.r_[quar,[(-9.45,-2),(-18,-2),(-18,30),(3.4,30)]]
coun=curve([(-18,12.6),(-13.2,12.45),(-12.2,12.0),(-11.55,10.6),(-11.05,8.6),(-10.75,6.4),(-10.65,4),(-10.7,2)]);COUN=np.r_[coun,[(-10.7,-2),(-18,-2)]]
band=curve([(-18,17.9),(-12.5,17.9),(-7.6,17.85),(-5.5,17.35),(-4.45,16.1),(-4.05,14.3),(-3.65,12.3),(-2.75,10.7),(-2.1,9.5),(-2.25,8.2),(-3.1,6.7),(-3.6,5.4)]);BAND=np.r_[band,[(8,5.4),(8,30),(-18,30)]]
topY=lambda x:20.75+.35*((x+7)/5.5)**2*np.where(x<-7,.9,.35)
def lines(F,lev=0.):
    # contour lines of a field on the surface -> list of (row,col) polylines
    return [l[:,::-1] for l in contourpy.contour_generator(z=F).lines(lev) if len(l)>3]
def at(A,rc):
    r,c=np.clip(rc[:,0],0,NV-1.001),np.clip(rc[:,1],0,NC-1.001);i,j=r.astype(int),c.astype(int);u,v=(r-i)[:,None],(c-j)[:,None];A=A if A.ndim==3 else A[...,None];return A[i,j]*(1-u)*(1-v)+A[i+1,j]*u*(1-v)+A[i,j+1]*(1-u)*v+A[i+1,j+1]*u*v
def dense(rc,h=.06):
    p=at(G,rc);L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];n=max(3,int(L[-1]/h));e=np.linspace(0,L[-1],n);return np.stack([np.interp(e,L,rc[:,0]),np.interp(e,L,rc[:,1])],1)
def field(F):
    # signed distance on the surface to the line F=0, measured in 3D so that seams stay parallel
    pts=np.concatenate([at(G,dense(l)) for l in lines(F)]);d,_=cKDTree(pts).query(G.reshape(-1,3));return np.where(F.ravel()>0,d,-d).reshape(F.shape)
gap=np.interp(Y,[9.6,10.6,21],[.12,.42,.86]);front=(X>-6)&(Y>9.7)
DW=field(sd2(wing,WING));DQ=field(sd2(quar,QUAR));DC=field(sd2(coun,COUN));DB=field(sd2(band,BAND))
DG=field(np.where(front,np.abs(Z)-gap,5.))
DT=field(topY(X)-Y)
# ---------- cut the surface along the lines, so every edge is clean, then lift each panel off the one below
base_tri=[];idx=np.arange(NV*NC).reshape(NV,NC)
a,b,c,d=idx[:-1,:-1],idx[1:,:-1],idx[1:,1:],idx[:-1,1:]
flip=((np.arange(NV-1)[:,None]+np.arange(NC-1)[None])%2).astype(bool)
T1=np.where(flip[...,None],np.stack([a,b,c],2),np.stack([a,b,d],2)).reshape(-1,3);T2=np.where(flip[...,None],np.stack([a,c,d],2),np.stack([b,c,d],2)).reshape(-1,3);TRI=np.r_[T1,T2]
_i=idx[::3,::2];a,b,c,d=_i[:-1,:-1],_i[1:,:-1],_i[1:,1:],_i[:-1,1:];TRI2=np.r_[np.stack([a,b,c],2).reshape(-1,3),np.stack([a,c,d],2).reshape(-1,3)]
GR,GC=np.meshgrid(np.arange(NV)/(NV-1),np.arange(NC)/(NC-1),indexing='ij')
def split(V,F,k,lev):
    # V: vertices x attributes, column k is the distance. Cut triangles where it crosses lev.
    s=V[:,k]-lev;s=np.where(np.abs(s)<1e-5,1e-5,s);pos=s>0;m=pos[F].sum(1);keep=F[(m==0)|(m==3)];out=[keep];Vn=[V];n=len(V);cache={}
    def cut(i,j):
        nonlocal n
        e=np.sort(np.stack([i,j],1),1);u,inv=np.unique(e,axis=0,return_inverse=True);t=(s[u[:,0]]/(s[u[:,0]]-s[u[:,1]]))[:,None];v=V[u[:,0]]*(1-t)+V[u[:,1]]*t;v[:,k]=lev;Vn.append(v);r=n+inv.ravel();n+=len(u);return r
    f=F[(m==1)|(m==2)];p=pos[f];lone=np.where(p.sum(1)==1,p.argmax(1),(~p).argmax(1));r=np.arange(len(f));A,B,C=f[r,lone],f[r,(lone+1)%3],f[r,(lone+2)%3]
    e=np.r_[np.stack([A,B],1),np.stack([A,C],1)];w=cut(e[:,0],e[:,1]);ab,ac=w[:len(A)],w[len(A):];out+=[np.stack([A,ab,ac],1),np.stack([ab,B,C],1),np.stack([ab,C,ac],1)]
    return np.concatenate(Vn),np.concatenate(out)
def compact(V,F):
    u,inv=np.unique(F,return_inverse=True);return V[u],inv.reshape(-1,3)
def vnorm(v,f,weld=False):
    n=np.zeros_like(v);c=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    for i in range(3):np.add.at(n,f[:,i],c)
    if weld:
        _,k=np.unique(np.round(v/.004).astype(np.int64),axis=0,return_inverse=True);k=k.ravel();m=np.zeros((k.max()+1,3));np.add.at(m,k,n);n=m[k]
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
smooth=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
def panel(name,D,low,high,extra,edge=True,levels=(.025,.075,.16),under=0.,tri=None):
    # D>0 is the panel. low: height at the very edge, high: height of its face (numbers or fields)
    lo=np.broadcast_to(low,X.shape);hi=np.broadcast_to(high,X.shape)
    V=np.concatenate([G.reshape(-1,3),Nn.reshape(-1,3),D.reshape(-1,1),lo.reshape(-1,1),hi.reshape(-1,1)]+[e.reshape(-1,1) for e in list(extra)+[GR,GC]],1);F=TRI if tri is None else tri
    F=F[(D.ravel()[F]>-.6).any(1)];V,F=compact(V,F);V,F=split(V,F,6,-under);F=F[(V[F,6].min(1)>=-under-1e-4)];V,F=compact(V,F)
    if edge:
        for l in levels:V,F=split(V,F,6,l)
    # drop crumbs left over by the cutting
    import scipy.sparse as sp;from scipy.sparse.csgraph import connected_components as cc
    V,F=compact(V,F);_,k=np.unique(np.round(V[:,:3]/.003).astype(np.int64),axis=0,return_inverse=True);k=k.ravel();e=np.r_[k[F[:,:2]],k[F[:,1:]]];_,lb=cc(sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(k.max()+1,)*2),directed=False);lf=lb[k[F[:,0]]];F=F[np.bincount(lf)[lf]>len(F)*.02];V,F=compact(V,F)
    n=V[:,3:6]/np.linalg.norm(V[:,3:6],axis=1,keepdims=True);t=np.interp(V[:,6],[0,.025,.075,.16],[0,.62,.93,1.]) if edge else 1.
    h=V[:,7]+(V[:,8]-V[:,7])*t;v=V[:,:3]+n*h[:,None]
    area=np.linalg.norm(np.cross(v[F[:,1]]-v[F[:,0]],v[F[:,2]]-v[F[:,0]]),axis=1);F=F[area>1e-7]
    nn=vnorm(v,F,True)
    if np.mean(np.sum(nn*n,1))<0:F=F[:,::-1];nn=-nn
    bad=np.sum(nn*n,1)<-.2;nn[bad]=n[bad]
    P[name]=dict(v=v,n=nn,d=np.concatenate([np.clip(V[:,6:7],-1,6),V[:,9:]],1),f=F);print(name,len(v),len(F))
TH=.13;mn=np.minimum.reduce
zero=np.zeros_like(X)
feather=Y-BY(np.clip(X,-14.4,16))          # height above the bottom edge
inQ=mn([DQ,DG,DT])
FAC=np.where(DB>0,1.,0.)
# d columns: distance to own edge, height above the welt, special
flat=np.abs(Y-BY(np.clip(X,-14.4,16)))<.02
_du=cKDTree(np.c_[_x,_w]).query(np.c_[X.ravel(),np.abs(Z).ravel()])[0].reshape(X.shape)   # how far in from the edge of the insole
under_=np.where(flat|((Nn[...,1]<-.55)&(Y-BY(np.clip(X,-14.4,16))<.5)),.78-_du,5.)
vampD=mn([under_,-DQ+1.0,-DW+1.0,np.where(Y>9,(10.0-Y),5)])
panel('vamp',vampD,0.,0.,[feather,DW],edge=False)
panel('wing',mn([DW,under_]),0.,TH,[feather,zero])
panel('quarter',mn([inQ,under_,-DB+1.0,-DC+1.0]),0.,TH,[feather,DG])
hb=TH+TH*.9
panel('band',mn([DB,inQ]),np.where(inQ<DB,np.where(DT<np.minimum(DG,DQ),0.,.0),TH),hb,[feather,DT])
panel('counter',mn([DC,DT,under_]),TH,hb,[feather,zero])
panel('lining',mn([DT,np.where((X>-6)&(Y>8),np.abs(Z)-.9*gap,5),(Y-(4.6+3.9*np.clip((X+5)/4.5,0,1)))]),-.05,-.16,[feather,DT],edge=True,levels=(.16,),tri=TRI2)
tongue=mn([1.95+.02*(Y-10)-np.abs(Z),np.where(X>-6,5,-5),Y-8.4,22.1-.10*Z*Z-Y]);panel('tongue',field(tongue),-.24,-.14,[feather,zero],levels=(.05,.16))
# ---------- stitches and punched holes follow the same lines
ST=[];HO=[]
def follow(D,lev,pitch,height,ok,phase=0.):
    o=[]
    for l in lines(D,lev):
        rc=dense(l,.03);p=at(G,rc);n=at(Nn,rc);n/=np.linalg.norm(n,axis=1,keepdims=True);h=at(np.broadcast_to(height,X.shape),rc);p=p+n*h;L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];k=int(L[-1]/pitch)
        if k<2:continue
        e=(np.arange(k)+.5+phase)*L[-1]/k;e=e[e<L[-1]];I=lambda A:np.stack([np.interp(e,L,A[:,i]) for i in range(A.shape[1])],1);pp,nn,r=I(p),I(n),I(rc);tt=np.stack([np.interp(np.clip(e+.05,0,L[-1]),L,p[:,i])-np.interp(np.clip(e-.05,0,L[-1]),L,p[:,i]) for i in range(3)],1);tt/=np.linalg.norm(tt,axis=1,keepdims=True)
        good=at(np.where(ok,1.,0.),r)[:,0]>.98;o.append((pp[good],tt[good],nn[good]))
    return o
def stitch(part,D,lev,height,ok,pitch=.27,size=1.):
    for p,t,n in follow(D,lev,pitch,height,ok):ST.append((part,p,t,n,np.full(len(p),pitch*.80),np.full(len(p),size)))
def holes(part,D,lev,height,ok,pitch=.56,r=.125):
    for p,t,n in follow(D,lev,pitch/2,height,ok):HO.append((part,p,n,np.where(np.arange(len(p))%2==0,r,r*.45)))
up=feather>.12
for l in(.14,.27,1.02):stitch('wing',DW,l,TH,up)
holes('wing',DW,.64,TH,up)
okB=up&(DQ>.3)&(DG>.3)&(DT>.3)
for l in(.14,.27,1.02):stitch('band',DB,l,hb,okB)
holes('band',DB,.64,hb,okB)
for l in(.14,.27,.92):stitch('counter',DC,l,hb,up)
holes('counter',DC,.59,hb,up,r=.11)
stitch('band',mn([DT,DG]),.2,hb,(DB>.1)&up&(DQ>.18));stitch('band',DQ,.18,hb,(DB>.1)&(DG>.2)&up);stitch('quarter',DQ,.18,TH,(DB<-.05)&(DC<-.05)&up);stitch('quarter',DQ,.34,TH,(DB<-.05)&(DC<-.05)&up)
# toe medallion, drawn from above
med=[(0,0,.15)]+[(.42*np.cos(a),.42*np.sin(a),.075) for a in np.arange(6)*np.pi/3]+[(.86*np.cos(a),.86*np.sin(a),.12 if i%2==0 else .065) for i,a in enumerate(np.arange(16)*np.pi/8)]
for s in(1,-1):
    for i in range(9):
        t=i/8;med.append((-1.15-1.55*t+.55*np.sin(t*np.pi),s*(.35+1.75*t**.8),.105 if i%2==0 else .06))
        if i<7:med.append((1.15+.75*np.sin(t*1.2)-.95*t*t,s*(.2+1.62*t),.085 if i%2 else .055))
top=G[:,NU-26:NU+25].reshape(-1,3);topn=Nn[:,NU-26:NU+25].reshape(-1,3);tr=cKDTree(top[:,[0,2]]);mp,mr=[],[]
p=np.array(med);w=np.stack([11.35+p[:,0]*1.2,cen(11.35+p[:,0]*1.2)+p[:,1]*1.2],1);dd,ii=tr.query(w,k=4);wt=1/(dd+1e-4);wt/=wt.sum(1,keepdims=True);mp=(top[ii]*wt[...,None]).sum(1);mn_=(topn[ii]*wt[...,None]).sum(1);mn_/=np.linalg.norm(mn_,axis=1,keepdims=True);HO.append(('wing',mp+mn_*TH,mn_,p[:,2]))
# ---------- eyelets and laces
EY=[];LA=[];ys=np.linspace(11.0,20.0,7)
def on(cond,score):
    s=np.where(cond,score,1e9);i=np.unravel_index(np.argmin(s),s.shape);return G[i]+Nn[i]*hb,Nn[i]
rows_e=[]
for y in ys:
    r=[]
    for s in(1,-1):
        pt,n=on((np.sign(Z)==s)&(X>-6),(DG-.92)**2+((Y-y)*.6)**2);r.append((pt,n));EY.append(np.r_[pt,n])
    rows_e.append(r)
for i,(r,l) in enumerate(rows_e):
    a,na=r;b,nb=l;m=(a+b)/2;j=np.argmin(np.abs(Y[:,NU-1]-m[1])+10*(X[:,NU-1]<-6));top_=G[j,NU-1]+Nn[j,NU-1]*.24;sag=.10*(1 if i%2 else -1)
    da=(b-a)/np.linalg.norm(b-a);LA.append(np.array([a-na*.18-da*.02,a+na*.05+da*.05,a+na*.17+da*.24,top_*.7+(a*.72+b*.28)*.3+np.array([0,sag*.4,0]),top_+np.array([.03,sag,0]),top_*.7+(a*.28+b*.72)*.3+np.array([0,sag*.4,0]),b+nb*.17-da*.24,b+nb*.05-da*.05,b-nb*.18+da*.02]))
def lay(y,z,lift):
    s=np.where(X>-6,(Y-y)**2+(Z-z)**2,1e9);i=np.unravel_index(np.argsort(s,axis=None)[:4],s.shape);w=1/(np.sqrt(s[i])+1e-3);w/=w.sum();return (G[i]*w[:,None]).sum(0)+(Nn[i]*w[:,None]).sum(0)*(hb+lift)
kn=(20.15,0.)
BOW=[[lay(*kn,.30),lay(20.55,.8,.62),lay(20.7,1.9,1.05),lay(20.0,3.0,.95),lay(18.9,3.35,.55),lay(18.35,2.75,.34),lay(18.9,1.7,.36),lay(19.7,.7,.36),lay(*kn,.34)],
     [lay(*kn,.30),lay(20.5,-.8,.66),lay(20.75,-1.8,1.15),lay(20.3,-2.9,1.1),lay(19.2,-3.4,.65),lay(18.55,-2.9,.36),lay(19.0,-1.8,.38),lay(19.75,-.7,.36),lay(*kn,.34)],
     [lay(*kn,.30),lay(19.4,.55,.50),lay(18.0,1.15,.42),lay(16.4,1.55,.30),lay(14.9,1.45,.24),lay(13.6,1.75,.22)],
     [lay(*kn,.30),lay(19.3,-.6,.50),lay(17.7,-1.0,.44),lay(16.2,-1.6,.30),lay(15.0,-1.7,.22),lay(14.1,-1.35,.20)],
     [lay(20.62,.12,.16),lay(20.45,.30,.42),lay(20.1,.34,.58),lay(19.75,.16,.46),lay(19.62,-.06,.18)]]
# ---------- pull loop at the back
j=int(np.argmin(np.abs(G[:,0,1]-0)));back=[]
for y in(16.6,17.6,18.6,19.6,20.6):
    i=np.argmin(np.abs(Y[105:,0]-y))+105;back.append(G[i,0]+np.array([-.30,0,0]))
back=np.array(back);tp=back[-1];path=np.r_[back,[tp+[-.22,1.0,0],tp+[-.18,1.95,0],tp+[.22,2.62,0],tp+[.78,2.55,0],tp+[1.02,1.75,0],tp+[.92,.8,0],tp+[.72,-.2,0],tp+[.62,-1.2,0],tp+[.60,-2.2,0]]]
t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))];cs=CubicSpline(t,path);u=np.linspace(0,t[-1],72);c0=cs(u);tg=cs(u,1);tg/=np.linalg.norm(tg,axis=1,keepdims=True);nr=np.stack([-tg[:,1],tg[:,0],0*u],1)
wd,ht=1.12,.085;sec=[]
for a in np.linspace(0,2*np.pi,28,endpoint=False):
    k=lambda v,e:np.sign(v)*abs(v)**e
    sec.append((k(np.cos(a),.28),k(np.sin(a),.5)))
curveback=lambda z:-.12*(z/wd)**2
R=np.stack([c0+nr*(b*ht)+np.array([0,0,1])*(aa*wd)+np.stack([(u<t[4])*(.16*(aa)**2),0*u,0*u],1) for aa,b in sec],1);nv,nc=R.shape[:2];I=np.arange(nv*nc).reshape(nv,nc);J=np.roll(I,-1,1);F=np.concatenate([np.stack([I[:-1],J[:-1],J[1:]],2).reshape(-1,3),np.stack([I[:-1],J[1:],I[1:]],2).reshape(-1,3)]);v=R.reshape(-1,3);n=vnorm(v,F)
if np.mean(np.sum(n*(v-np.repeat(c0,nc,0)),1))<0:F=F[:,::-1];n=-n
P['tab']=dict(v=v,n=n,d=np.concatenate([np.tile(np.array([wd*(1-abs(a)) for a,_ in sec]),nv)[:,None],np.full((nv*nc,1),9.),np.zeros((nv*nc,1))],1),f=F)
for zz in(.82,-.82):
    L=t[-1];e=np.arange(.4,L-.3,.27);p=cs(e);g=cs(e,1);g/=np.linalg.norm(g,axis=1,keepdims=True);n=np.stack([-g[:,1],g[:,0],0*e],1);p=p+n*(ht)+np.array([0,0,1])*zz+np.stack([(e<t[4])*(.16*(zz/wd)**2),0*e,0*e],1);ST.append(('tab',p,g,n,np.full(len(p),.21),np.ones(len(p))))
# ---------- sole: slabs built between two height functions, following the insole outline
def outline(off,n=150,x0=-99.,x1=99.):
    # one side of the outline pushed out by off, evenly spaced; returns x, half width measured from the centre line
    d=np.gradient(np.stack([_x,_w],1),axis=0);l=np.hypot(*d.T);nx,nw=-d[:,1]/l*-1,-d[:,0]/l;nx,nw=d[:,1]/l*1,-d[:,0]/l
    x,w=_x+nx*off,_w+nw*off;x[0]=_x[0]+off;w[0]=0;x[-1]=_x[-1]-off;w[-1]=0;w=np.maximum(w,0);L=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(w)))];e=L[-1]*(.5-.5*np.cos(np.pi*np.linspace(0,1,n)))*.35+.65*np.linspace(0,L[-1],n);return np.interp(e,L,x),np.interp(e,L,w)
def slab(name,ring,extra=0.,xmin=-99.,xmax=99.,n=150,cap=(1,1),nz=9,breast=0.):
    # ring: list of (offset, height function of x and |z|) from the top inner edge round to the bottom inner edge
    V,F,D=[],[],[];rows_=[]
    for off,hf in ring:
        x,w=outline(off,1200);k=(x<=xmax)&(x>=xmin);x,w=x[k],w[k];L=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(w)))];e=np.linspace(0,L[-1],n);x,w=np.interp(e,L,x),np.interp(e,L,w)
        if xmax<90:x=x-breast*(1-(w/ w[0])**2)*np.exp(-(np.arange(n)/n)*40) if False else x
        c=cen(x);A=np.stack([x,hf(x,w),c+w],1);B=np.stack([x,hf(x,w),c-w],1);rows_.append(np.r_[A,B[::-1][1:] if w[-1]<1e-6 else B[::-1]])
    R=np.array(rows_);m=R.shape[1];closed=xmax>90 
    I=np.arange(R.shape[0]*m).reshape(-1,m);J=np.roll(I,-1,1);sl=slice(None) if not closed else slice(0,m-1);F=[np.stack([I[:-1,sl],J[:-1,sl],J[1:,sl]],2).reshape(-1,3),np.stack([I[:-1,sl],J[1:,sl],I[1:,sl]],2).reshape(-1,3)];V=[R.reshape(-1,3)]
    # the vertical wall gets its own vertices so the edge stays crisp
    k=len(V[0]);h=(m+1)//2 if m%2 else m//2
    for r,sg,do in((0,1,cap[0]),(R.shape[0]-1,-1,cap[1])):
        if not do:continue
        off,hf=ring[r];A=R[r,:h];B=R[r,::-1][:h];z=np.linspace(0,1,nz);cap_=A[:,None]*(1-z[None,:,None])+B[:,None]*z[None,:,None];cap_[...,1]=hf(cap_[...,0],np.abs(cap_[...,2]-cen(cap_[...,0])))
        I=k+np.arange(h*nz).reshape(h,nz);f1=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:]],2).reshape(-1,3);f2=np.stack([I[:-1,:-1],I[1:,1:],I[:-1,1:]],2).reshape(-1,3);V.append(cap_.reshape(-1,3));F+=[f1,f2] if sg<0 else [f1[:,::-1],f2[:,::-1]];k+=h*nz
    V,F=np.concatenate(V),np.concatenate(F);n0=len(R.reshape(-1,3));ar=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1);F=F[ar>1e-8];nn=vnorm(V,F)
    c=np.array([V[:,0].mean(),V[:,1].mean(),0]);wall=F[:4000]
    side=np.where(np.arange(len(V))<n0,1.,0.);edge=np.repeat(np.arange(len(ring))/(len(ring)-1),m);edge=np.r_[edge,np.zeros(len(V)-n0)]
    if np.mean((nn[:n0]*(V[:n0]-c))[:,[0,2]].sum(1))<0:fw=F.max(1)<n0;F[fw]=F[fw][:,::-1];nn=vnorm(V,F)
    if closed:   # no seam in the shine where the ring starts and ends
        q_=nn[:n0].reshape(-1,m,3);s_=q_[:,0]+q_[:,-1];s_/=np.maximum(np.linalg.norm(s_,axis=1,keepdims=True),1e-9);q_[:,0]=q_[:,-1]=s_;nn[:n0]=q_.reshape(-1,3)
    P[name]=dict(v=V,n=nn,d=np.stack([side,edge,np.full(len(V),extra)],1),f=F);print(name,len(V),len(F))
B0=lambda x,w=0:BY(np.clip(x,-14.4,16.4))
wt,ot=.36,.52
h=lambda k:(lambda x,w:B0(x)-k)
slab('insole',[(-.52,h(-.26)),(-.44,h(-.24)),(-.40,h(-.20)),(-.40,h(-.07)),(-.44,h(-.02)),(-.52,h(0.))])
slab('welt',[(-.79,h(.04)),(.50,h(.03)),(.585,h(.05)),(.62,h(.11)),(.62,h(wt-.07)),(.58,h(wt-.015)),(-.79,h(wt)),(-.79,h(.04))],cap=(0,0))
sb=wt+ot
slab('outsole',[(.56,h(wt)),(.63,h(wt+.02)),(.665,h(wt+.08)),(.675,h(wt+.26)),(.665,h(sb-.09)),(.62,h(sb-.02)),(.50,h(sb))])
# heel: leather lifts, then rubber. The top lift takes up the slope of the sole
HX=-6.35;plane=lambda y:(lambda x,w:np.full_like(np.asarray(x,float),y));hb_=lambda x,w:B0(x)-sb
def between(lo,hi,off,name,ex):
    f=lambda k:(lambda x,w:lo(x,w)*(1-k)+hi(x,w)*k)
    g=lambda a:(lambda x,w:hi(x,w)-a);l=lambda a:(lambda x,w:lo(x,w)+a)
    slab(name,[(off-.05,g(.004)),(off,g(.022)),(off+.008,g(.05)),(off+.008,l(.05)),(off,l(.022)),(off-.05,l(.004))],extra=ex,xmax=HX,n=110,nz=11)
between(plane(0.),plane(.66),.585,'rubber',1.);between(plane(.66),plane(1.10),.60,'lift1',.2);between(plane(1.10),plane(1.54),.615,'lift2',.55);between(plane(1.54),hb_,.63,'lift3',.8)
# cork filling and steel shank between insole and sole
slab('cork',[(-1.05,h(-.02)),(-.98,h(.03)),(-.98,h(.26)),(-1.05,h(.31))],n=130,nz=15)
x=np.linspace(-9.2,1.6,60);w=.62*np.clip(1-np.abs((x+3.8)/5.5)**6,0,1)**.5+.01;V=[];
for off,sc in((.33,.86),(.345,1.),(.395,1.),(.41,.86)):
    y=B0(x)-off;V.append(np.stack([x,y-.05*0,w*sc+cen(x)],1));V.append(np.stack([x,y,-w*sc+cen(x)],1))
r=np.stack([V[0],V[2],V[4],V[6],V[7],V[5],V[3],V[1]],1);I=np.arange(r.shape[0]*8).reshape(-1,8);J=np.roll(I,-1,1);F=np.concatenate([np.stack([I[:-1],J[:-1],J[1:]],2).reshape(-1,3),np.stack([I[:-1],J[1:],I[1:]],2).reshape(-1,3)]);v=r.reshape(-1,3);n=vnorm(v,F);c=np.repeat(r.mean(1),8,0)
if np.mean(np.sum(n*(v-c),1))<0:F=F[:,::-1];n=-n
P['shank']=dict(v=v,n=n,d=np.zeros((len(v),3)),f=F)
# gemming rib under the insole
slab('rib',[(-.92,h(.0)),(-.92,h(.24)),(-.86,h(.26)),(-.80,h(.24)),(-.80,h(.0))],cap=(0,0),n=150)
# welt stitches (thick, waxed) and the channel stitch under the sole, nails in the heel
def ringstitch(part,off,hf,pitch,up,xmin=-99,size=1.7):
    x,w=outline(off,3000)
    for s in(1,-1):
        p=np.stack([x,hf(x,w),cen(x)+s*w],1);L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];k=int(L[-1]/pitch);e=(np.arange(k)+.5)*L[-1]/k;q_=np.stack([np.interp(e,L,p[:,i]) for i in range(3)],1);g=np.stack([np.interp(e+.05,L,p[:,i])-np.interp(e-.05,L,p[:,i]) for i in range(3)],1);g/=np.linalg.norm(g,axis=1,keepdims=True);dy=(hf(q_[:,0]+.05,0)-hf(q_[:,0]-.05,0))/.1;n=np.stack([-dy,np.ones(k),0*dy],1)*up;n/=np.linalg.norm(n,axis=1,keepdims=True);m=q_[:,0]>xmin;ST.append((part,q_[m],g[m],n[m],np.full(m.sum(),pitch*.86),np.full(m.sum(),size)))
ringstitch('welt',.30,h(.028),.36,1);ringstitch('outsole',.14,h(sb+.0),.36,-1,xmin=HX+.3)
NA=[]
xx,ww=outline(.22,60,);k=xx<HX-.6
for x_,w_ in list(zip(xx[k],ww[k]))[::3]:
    for s in(1,-1):NA.append((x_,.0,cen(x_)+s*w_))
# ---------- save
ob={};names=list(P)
for k,p in P.items():
    for a in'vndf':ob[f'{k}.{a}']=p[a]
parts=names
S=np.concatenate([np.c_[np.full(len(p),names.index(k)),p,t,n,l,s] for k,p,t,n,l,s in ST]);H=np.concatenate([np.c_[np.full(len(p),names.index(k)),p,n,r] for k,p,n,r in HO])
sk=np.r_[np.arange(0,NV-1,4),NV-1];sc=np.r_[np.arange(0,NC-1,4),NC-1];skin=G[np.ix_(sk,sc)]+Nn[np.ix_(sk,sc)]*TH
girth=np.stack([np.linalg.norm(np.diff(G,axis=1),axis=2).sum(1)[sk],np.linalg.norm(np.gradient(G,axis=0),axis=2).mean(1)[sk]*(NV-1),sk/(NV-1)],1)
np.savez(HERE+'/_boot.npz',skin=skin,girth=girth,names=np.array(names),stitches=S,holes=H,eyelets=np.array(EY),laces=np.array(LA),**{f'bow{i}':np.array(b) for i,b in enumerate(BOW)},nails=np.array(NA),**ob)
print('verts',sum(len(p['v']) for p in P.values()),'tris',sum(len(p['f']) for p in P.values()),'stitches',len(S),'holes',len(H),'nails',len(NA))
