# The finer boot of round 5. Same last, pattern and sole as boot.py; on top of that folds, cut edges, sewn-in thread, punched holes and laces that hang by their own weight.
# python src/boot5.py <out.npz> [times finer than boot.py's grid, 4]
import sys,os,time
import numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter
from scipy.interpolate import RectBivariateSpline
OUT=sys.argv[1];FI=int(sys.argv[2]) if len(sys.argv)>2 else 4;T0=time.time();log=lambda *a:print(f'{time.time()-T0:5.1f}s',*a,flush=True)
HERE=os.path.dirname(os.path.abspath(__file__));SRC=open(HERE+'/boot.py',encoding='utf8').read();g_=globals()
def run(a,b,*sub):   # a piece of boot.py, with a few words changed
    t='#'+SRC.split(a,1)[1].split(b,1)[0] if a else SRC.split(b,1)[0]
    for x,y in sub:assert x in t,x;t=t.replace(x,y)
    exec(compile(t,'boot.py','exec'),g_)
run('','G=fold(G)')
from matplotlib.path import Path
# ---- noise, about -1..1
R_=np.random.default_rng(11);VOL=[R_.random((48,48,48),np.float32)*2-1 for _ in range(4)]
def ns(p,f,k=0):
    q=np.moveaxis(np.asarray(p,np.float32),-1,0)*np.reshape(np.broadcast_to(np.asarray(f,np.float32),(3,)),(3,)+(1,)*(p.ndim-1))+np.array([k*7.3,k*3.1,k*5.7],np.float32).reshape((3,)+(1,)*(p.ndim-1))
    return map_coordinates(VOL[k%4],q,order=3,mode='grid-wrap',prefilter=False)*2.4
def fbm(p,f,n=3,k=0,g=.5):
    s=0;a=1;t=0
    for i in range(n):s=s+a*ns(p,np.asarray(f)*2.03**i,k+i);t+=a;a*=g
    return s/t*1.5
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
# ---- the smooth last, finer
i_,j_=np.arange(NV),np.arange(NC);I_,J_=np.linspace(0,NV-1,(NV-1)*FI+1),np.linspace(0,NC-1,(NC-1)*FI+1)
G=np.stack([RectBivariateSpline(i_,j_,G[...,c])(I_,J_) for c in range(3)],-1);rows=np.interp(I_,i_,rows);NV,NC=G.shape[:2];NU=(NC+1)//2
def outward(G):
    n=normals(G);o=60*FI
    if np.mean(np.sum(n[o:]*(G[o:]-np.array([-5,12,0])),2))<0:n=-n
    n[0]=[1,0,0]
    for i in range(1,FI+1):w=i/(FI+1);n[i]=n[i]*w+n[0]*(1-w);n[i]/=np.linalg.norm(n[i],axis=1,keepdims=True)
    return n
# ---- folds. t = how far along the foot (or up the leg) a point lies, so a fold is a line t = c
def folds(G):
    n=outward(G);x,y,z=G[...,0],G[...,1],G[...,2]-cen(G[...,0]);az=np.abs(z);p=np.stack([x,y,z],-1).astype(np.float32);fe=y-BY(np.clip(x,-14.4,16));w1,w2=fbm(p,.30,2,1),fbm(p,1.0,2,3)
    e=.125*fbm(p,.12,2,5)*ss(6,11,y)+.040*fbm(p,.34,2,7)*ss(15,9,x);flex=np.zeros_like(x)
    def roll(t,C,along,w=.13,q=.40):   # a sharp valley with a soft roll on both sides, deeper here, lost there
        o=0
        for i,(c,a) in enumerate(C):
            t_=t+.32*ns(np.stack([along,0*x+c*2.3,0*x+7*i],-1),.33,i+1);d=np.abs(t_-c);v=.10+1.05*ss(-.45,.50,ns(np.stack([along,0*x+c*3.1,0*x+i],-1),.30,i));o=o+a*v*(-np.exp(-(d/w)**1.15)+.50*np.exp(-((d-q)/(q*.62))**2))
        return o
    def fine(t,a,b,f,k,s=.10):   # small wrinkles that run into each other
        return -np.exp(-np.abs(ns(np.stack([t*f,a*.62,b*.62],-1),1.,k))/s)*ss(-.35,.55,ns(np.stack([t,a,b],-1),.55,k+1))
    # over the toes
    t=x+.34*az-.10*z+.52*w1+.13*w2;m=ss(2.0,4.0,t)*ss(8.5,7.0,t)*ss(2.6,4.6,y)*(1-.75*np.exp(-((x-7.4)/1.5)**2-(z/1.6)**2));al=z*1.0+.25*y
    e+=m*(.084*roll(t,[(4.00,.45),(4.62,.50),(5.22,1.),(5.95,.62),(6.55,.88),(7.22,.30)],al,.060,.23)+.030*fbm(p,.75,2,9)+.021*fine(t+.35*w2,y,z,1.7,2,.065)+.012*fine(t+.6*w2,y,z,3.4,5,.09));flex=np.maximum(flex,m)
    # round the ankle, coming down towards the front
    t=y+.40*(x+5)+.95*w1+.20*w2;m=ss(9.4,10.8,t)*ss(17.6,15.4,t)*ss(-11.6,-6.5,x)*ss(4.4,1.0,x)*ss(.15,1.0,az+.4*ss(-5,-8,x));al=x+.3*z
    e+=m*(.088*roll(t,[(12.15,1.),(13.95,.55)],al,.070,.27)+.034*fbm(p,.55,2,4)+.016*fine(t+.4*w2,x,z,1.25,1,.06)+.009*fine(t+.7*w2,x,z,2.8,6,.09));flex=np.maximum(flex,m*.9)
    # above the heel counter
    t=y+.12*(x+13)+.35*w1;m=ss(12.4,13.2,t)*ss(17.,15.8,t)*ss(-9.2,-11.6,x);e+=m*.036*roll(t,[(13.6,1.),(15.2,.6)],z,.07,.26);flex=np.maximum(flex,m*.6)
    e*=ss(.05,.9,fe);return G+n*e[...,None],e,flex
G,FE,FLEX=folds(G);log('folds',G.shape)
Nn=outward(G);X,Y,Z=G[...,0],G[...,1],G[...,2]-cen(G[...,0])
CV=np.clip((FE-gaussian_filter(FE,2.4*FI))*14,-1,1)          # -1 in a valley, 1 on a ridge
run('# ---------- pattern lines','DG=field(',('gap=np.interp(Y,[9.6,10.6,21],[.12,.42,.86])','gap=np.interp(Y,[9.6,10.6,21],[.14,.44,.90])'),('r=np.zeros(x.shape,bool);a=poly','return Path(poly).contains_points(np.stack([x.ravel(),y.ravel()],1)).reshape(x.shape);a=poly'))
DG=field(np.where(front,np.abs(Z)-gap,5.));DT=field(topY(X)-Y+.08*np.sin(X*.9+2*np.sign(Z))+.04*np.sin(X*2.1+1));log('lines')
run('# ---------- cut the surface','def panel(')
TH=.125;hb=TH*1.9;mn=np.minimum.reduce;zero=np.zeros_like(X);feather=Y-BY(np.clip(X,-14.4,16));inQ=mn([DQ,DG,DT])
flat=np.abs(feather)<.02;_du=cKDTree(np.c_[_x,_w]).query(np.c_[X.ravel(),np.abs(Z).ravel()])[0].reshape(X.shape);under_=np.where(flat|((Nn[...,1]<-.55)&(feather<.5)),.78-_du,5.)
# ---- where the thread and the holes go: points on the bare surface, with the height of the panel they belong to
ST,HO=[],[]
def follow(D,lev,pitch,ok):
    o=[]
    for l in lines(D,lev):
        rc=dense(l,.03);p=at(G,rc);n=at(Nn,rc);n/=np.linalg.norm(n,axis=1,keepdims=True);L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];k=int(L[-1]/pitch)
        if k<2:continue
        e=(np.arange(k)+.5)*L[-1]/k;J=lambda A,e:np.stack([np.interp(e,L,A[:,i]) for i in range(A.shape[1])],1);h=L[-1]/k/2;a,b=J(p,np.clip(e-h,0,L[-1])),J(p,np.clip(e+h,0,L[-1]));good=at(np.where(ok,1.,0.),J(rc,e))[:,0]>.98
        o.append((J(p,e)[good],a[good],b[good],J(n,e)[good]))
    return o
def stitch(part,D,lev,h,ok,pitch=.285):
    for p,a,b,n in follow(D,lev,pitch,ok):ST.append((part,p,a,b,n,h))
def holes(part,D,lev,h,ok,pitch=.56,r=.118):
    for p,a,b,n in follow(D,lev,pitch/2,ok):HO.append((part,p,n,np.where(np.arange(len(p))%2==0,r,r*.45),h))
up=feather>.12
for l in(.15,.29,1.02):stitch('wing',DW,l,TH,up)
holes('wing',DW,.655,TH,up);okB=up&(DQ>.3)&(DG>.3)&(DT>.3)
for l in(.15,.29,1.02):stitch('band',DB,l,hb,okB)
holes('band',DB,.655,hb,okB)
for l in(.15,.29,.92):stitch('counter',DC,l,hb,up)
holes('counter',DC,.605,hb,up,r=.105)
stitch('band',mn([DT,DG]),.2,hb,(DB>.1)&up&(DQ>.18));stitch('band',DQ,.18,hb,(DB>.1)&(DG>.2)&up);stitch('quarter',DQ,.18,TH,(DB<-.05)&(DC<-.05)&up);stitch('quarter',DQ,.33,TH,(DB<-.05)&(DC<-.05)&up)
run('# toe medallion, drawn from above','HO.append((',('NU-26:NU+25','NU-26*FI:NU+25*FI'));HO.append(('wing',mp,mn_,p[:,2]*.95,TH));log('thread',sum(len(s[1]) for s in ST),'holes',sum(len(h[1]) for h in HO))
# ---- panels
def refine(V,F,size):   # halve every edge longer than size says. Neighbours always agree, so there are no cracks
    n=len(V);E=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1);u,inv=np.unique(E[:,0].astype(np.int64)*n+E[:,1],return_inverse=True);a,b=u//n,u%n;m=np.linalg.norm(V[a,:3]-V[b,:3],axis=1)>np.minimum(size[a],size[b])*1.3
    mid=np.full(len(u),-1,np.int64);mid[m]=n+np.arange(m.sum());V=np.concatenate([V,(V[a[m]]+V[b[m]])/2]);M=mid[inv.ravel()].reshape(3,-1).T;c=(M>=0).sum(1);out=[F[c==0]]
    f,q=F[c==3],M[c==3];out+=[np.stack(t,1) for t in((f[:,0],q[:,0],q[:,2]),(f[:,1],q[:,1],q[:,0]),(f[:,2],q[:,2],q[:,1]),(q[:,0],q[:,1],q[:,2]))]
    f,q=F[c==1],M[c==1];i=(q>=0).argmax(1);r=np.arange(len(f));A,B,C,m1=f[r,i],f[r,(i+1)%3],f[r,(i+2)%3],q[r,i];out+=[np.stack([A,m1,C],1),np.stack([m1,B,C],1)]
    f,q=F[c==2],M[c==2];i=(q<0).argmax(1);r=np.arange(len(f));A,B,C,q1,q2=f[r,i],f[r,(i+1)%3],f[r,(i+2)%3],q[r,(i+1)%3],q[r,(i+2)%3];out+=[np.stack([C,q2,q1],1),np.stack([A,B,q1],1),np.stack([A,q1,q2],1)]
    return V,np.concatenate(out)
import scipy.sparse as sp;from scipy.sparse.csgraph import connected_components as cc
Q5={};LEV=(.006,.020,.045,.10)
def panel5(name,D,low,high,edge=True,tri=None,cut=True,plain=False):   # plain: the same piece without holes and seams, the base of the live mesh
    lo,hi=np.broadcast_to(low,X.shape),np.broadcast_to(high,X.shape);F=TRI if tri is None else tri
    F=F[(D.ravel()[F]>-.2).any(1)];u,f=np.unique(F,return_inverse=True);V=np.concatenate([a.reshape(len(D.ravel()),-1)[u] for a in(G,Nn,D,lo,hi,feather,CV,FLEX,GR,GC)],1);F=f.reshape(-1,3)
    V,F=split(V,F,6,0.);F=F[V[F,6].min(1)>=-1e-4];V,F=compact(V,F)
    S=[s for s in ST if s[0]==name and not plain];O=[h for h in HO if h[0]==name and not plain];ln=ht=ho=None
    if S:
        need=np.concatenate([np.r_[s[2],s[3]] for s in S]);seg=np.concatenate([s[2]*(1-w)+s[3]*w for s in S for w in np.linspace(0,1,8)]);ln,ht=cKDTree(seg),cKDTree(need)
    if O:hc,hr=np.concatenate([h[1] for h in O]),np.concatenate([h[3] for h in O]);ho=cKDTree(hc)
    def near(V):
        p=V[:,:3];q=lambda t,m:np.minimum(t.query(p,distance_upper_bound=m)[0],m);dl=q(ln,.3) if S else np.full(len(p),.3);dh=q(ht,.3) if S else dl
        if O:d,i=ho.query(p,k=3,distance_upper_bound=.45);hd=np.minimum((d-np.r_[hr,0][i]).min(1),.3)
        else:hd=np.full(len(p),.3)
        return dl,dh,hd
    if cut and(S or O):
        for _ in range(2):
            dl,dh,hd=near(V);V,F=refine(V,F,np.where(hd<.09,.016,np.where(np.minimum(dl,np.abs(V[:,6]))<.075,.030,9.)))
    if edge:
        for l in LEV:V,F=split(V,F,6,l)
    if O:
        V=np.c_[V,near(V)[2]];V,F=split(V,F,14,0.);F=F[V[F,14].max(1)>1e-4];V,F=compact(V,F)
        for l in(.018,.05):V,F=split(V,F,14,l)
        V=V[:,:14]
    V,F=compact(V,F);_,k=np.unique(np.round(V[:,:3]/.002).astype(np.int64),axis=0,return_inverse=True);k=k.ravel();e=np.r_[k[F[:,:2]],k[F[:,1:]]];_,lb=cc(sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(k.max()+1,)*2),directed=False);lf=lb[k[F[:,0]]];F=F[np.bincount(lf)[lf]>len(F)*.02];V,F=compact(V,F)
    n=V[:,3:6]/np.linalg.norm(V[:,3:6],axis=1,keepdims=True);t=np.interp(V[:,6],(0,)+LEV,[0,.74,.90,.97,1.]) if edge else 1.;dl,dh,hd=near(V)
    h=V[:,7]+(V[:,8]-V[:,7])*t;h=h-(.012*np.exp(-(dl/.050)**2)+.026*np.exp(-(dh/.036)**2)-.007*np.exp(-((dl-.10)/.035)**2)*np.exp(-(dh/.12)**2))*(V[:,6]>.02)-.030*np.exp(-np.maximum(hd,0)/.024)
    v=V[:,:3]+n*h[:,None];ar=np.linalg.norm(np.cross(v[F[:,1]]-v[F[:,0]],v[F[:,2]]-v[F[:,0]]),axis=1);F=F[ar>1e-9];fn=np.cross(v[F[:,1]]-v[F[:,0]],v[F[:,2]]-v[F[:,0]])
    if np.mean((fn*n[F[:,0]]).sum(1))<0:F=F[:,::-1]
    Q5[name+'_'*plain]=dict(v=v,f=F,d=np.clip(V[:,6],0,6),fe=V[:,9],cv=V[:,10],fx=V[:,11],uv=V[:,[13,12]],dl=dl,hd=hd);log(name+'_'*plain,len(v),len(F))
    if not plain:panel5(name,D,low,high,edge,tri,cut,True)
panel5('vamp',mn([under_,-DQ+1.0,-DW+1.0,np.where(Y>9,(10.0-Y),5)]),0.,0.,edge=False)
panel5('puff',mn([under_,DW-.95]),-.03,-.03,edge=False,tri=TRI2,cut=False)
panel5('wing',mn([DW,under_]),0.,TH)
panel5('quarter',mn([inQ,under_,-DB+1.0,-DC+1.0]),0.,TH)
panel5('band',mn([DB,inQ]),np.where(inQ<DB,0.,TH),hb)
panel5('counter',mn([DC,DT,under_]),TH,hb)
panel5('lining',mn([DT,np.where((X>-6)&(Y>8),np.abs(Z)-.9*gap,5),(Y-(4.6+3.9*np.clip((X+5)/4.5,0,1)))]),0.,-.15)
tongue=field(mn([1.95+.02*(Y-10)-np.abs(Z)+.05*np.sin(Y*1.3+Z),np.where(X>-6,5,-5),Y-8.4,21.95+.10*Z-.30*np.abs(Z/1.45)**4+.06*np.sin(Z*2.9+1)-Y]));curl=.055*np.clip(Y-19.9,0,9)**2+(.13*np.sin(Z*2.1+.9)+.10*np.sin(Y*2.6+Z*1.3)*.6)*ss(18.8,21.3,Y)-.10*np.abs(Z)*ss(19.5,21.8,Y)
panel5('tongue',tongue,-.25+curl,-.15+curl)
# ---- thread: two strands twisted together, dropping into the leather at both ends
PN=['wing','vamp','quarter','band','counter','tab','welt']
def threads(S,r,sag=.030,rise=.010,na=10,nl=11,turns=1.5):
    p0,p1,n,h=[np.concatenate(a) for a in zip(*[(s[2],s[3],s[4],np.full(len(s[1]),s[5])) for s in S])];rg=np.random.default_rng(3);N=len(p0);t=np.linspace(0,1,nl)[None,:,None];n=n/np.linalg.norm(n,axis=1,keepdims=True);ax=p1-p0;L=np.linalg.norm(ax,axis=1,keepdims=True);ax/=L;sd=np.cross(ax,n)
    prof=np.clip(np.sin(np.pi*t),0,1)**.45;c=p0[:,None]*(1-t)+p1[:,None]*t+n[:,None]*(h[:,None,None]-sag+(sag+rise+.006*rg.normal(size=(N,1,1)))*prof)+sd[:,None]*(rg.normal(size=(N,1,1))*.012+(t-.5)*rg.normal(size=(N,1,1))*.022)
    a=np.arange(na)/na*2*np.pi;tw=a[None,None]-2*np.pi*turns*t[...,0:1]+rg.random((N,1,1))*6.28;rr=r*(.84+.20*np.abs(np.cos(tw)))*(.93+.14*rg.random((N,1,1)));v=c[:,:,None]+(sd[:,None,None]*np.cos(a)[None,None,:,None]+n[:,None,None]*np.sin(a)[None,None,:,None])*rr[...,None]
    I=(np.arange(N)[:,None,None]*nl+np.arange(nl-1)[None,:,None])*na+np.arange(na)[None,None];J=(np.arange(N)[:,None,None]*nl+np.arange(nl-1)[None,:,None])*na+(np.arange(na)+1)[None,None]%na;F=np.stack([I,J,J+na,I+na],-1).reshape(-1,4);return dict(v=v.reshape(-1,3),f=F,rnd=np.repeat(rg.random(N),nl*na),part=np.repeat(np.concatenate([np.full(len(s[1]),PN.index(s[0])) for s in S]),nl*na))
def tubes(H,m=16):   # the walls of the punched holes
    p,n,r,h=[np.concatenate(a) for a in zip(*[(x[1],x[2],x[3],np.full(len(x[1]),x[4])) for x in H])];a=np.arange(m)/m*2*np.pi;u=np.cross(n,[.3,.1,.9]);u/=np.linalg.norm(u,axis=1,keepdims=True);w=np.cross(n,u);e=u[:,None]*np.cos(a)[None,:,None]+w[:,None]*np.sin(a)[None,:,None]
    V=np.stack([p[:,None]+e*(r[:,None,None]*1.03)+n[:,None]*(h[:,None,None]-.030),p[:,None]+e*(r[:,None,None]*.98)+n[:,None]*(h[:,None,None]-TH-.02)],1);N=len(p);I=np.arange(N)[:,None]*2*m+np.arange(m);J=np.arange(N)[:,None]*2*m+(np.arange(m)+1)%m;return dict(v=V.reshape(-1,3),f=np.stack([I,I+m,J+m,J],-1).reshape(-1,4),part=np.repeat(np.concatenate([np.full(len(x[1]),PN.index(x[0])) for x in H]),2*m))
Q5['walls']=tubes(HO)
# ---- pull loop
STO=ST;ST=[];P={};LOOP=dict(P);run('# ---------- pull loop at the back','# ---------- sole',('105',str(105*FI)),('wd,ht=1.12,.085','wd,ht=1.05,.070'),('np.linspace(0,t[-1],72)','np.linspace(0,t[-1],420)'),('np.linspace(0,2*np.pi,28','np.linspace(0,2*np.pi,72'),('tp+[.22,2.62,0]','tp+[.16,2.50,0]'),('.28),k(np.sin(a),.5)','.16),k(np.sin(a),.34)'))
TB=P['tab'];TBS=[('tab',p,p-g*.135,p+g*.135,n,0.) for _,p,g,n,_a,_b in ST];Q5['tab']=dict(v=TB['v'],f=TB['f'],d=TB['d'][:,0]);ST=STO
Q5['thread']=threads(ST+TBS,.0205)
# ---- sole, welt and heel, finer, with rounded corners and a wheel-marked welt
P={};run('# ---------- sole: slabs','slab(\'insole\'');N5=900
def ring(name,rg,**k):slab(name,rg,**{'n':N5,**k});p=P[name];Q5[name]=dict(v=p['v'],f=p['f'],d=p['d'][:,0],e=p['d'][:,1],ex=p['d'][:,2]);return Q5[name]
ring('insole',[(-.52,h(-.26)),(-.44,h(-.24)),(-.40,h(-.20)),(-.40,h(-.07)),(-.44,h(-.02)),(-.52,h(0.))],n=200)
WR=[(-.79,h(.05)),(.10,h(.040)),(.20,h(.036)),(.245,h(.044)),(.275,h(.066)),(.305,h(.074)),(.335,h(.066)),(.365,h(.044)),(.42,h(.034)),(.50,h(.036)),(.555,h(.050)),(.590,h(.075)),(.612,h(.110)),(.618,h(.16)),(.612,h(wt-.085)),(.602,h(wt-.045)),(.575,h(wt-.018)),(.50,h(wt)),(-.79,h(wt)),(-.79,h(.05))]
w_=ring('welt',WR,cap=(0,0));m=len(w_['v'])//len(WR);v=w_['v'].reshape(len(WR),m,3);PW=.272
c=v[5];L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))];WL=L;ph=np.cos(2*np.pi*L/PW);mk=np.exp(-((1-ph)/.42))    # 1 at every wheel mark
for i,a in((8,.6),(9,1.),(10,1.),(11,.8),(12,.4)):v[i,:,1]-=.034*a*mk*(.75+.25*np.sin(L*1.7))
v[4:7,:,1]+=(.012*(1-mk))[None];w_['v']=v.reshape(-1,3);w_['s']=np.tile(L,len(WR));w_['mk']=(np.array([0,0,0,0,0,0,0,.3,.7,1,1,.9,.5,.2]+[0]*(len(WR)-14))[:,None]*mk).ravel()
sb=wt+ot;ring('outsole',[(-.79,h(wt)),(.50,h(wt+.002)),(.585,h(wt+.018)),(.625,h(wt+.050)),(.648,h(wt+.11)),(.655,h(wt+.22)),(.650,h(sb-.14)),(.632,h(sb-.07)),(.595,h(sb-.022)),(.52,h(sb)),(.30,h(sb+.004))])
HX=-6.35;plane=lambda y:(lambda x,w:np.full_like(np.asarray(x,float),y));hb_=lambda x,w:B0(x)-sb
def lift(lo,hi,off,name,ex,r=.022):
    g=lambda a:(lambda x,w:hi(x,w)-a);l=lambda a:(lambda x,w:lo(x,w)+a);f=lambda k:(lambda x,w:lo(x,w)*(1-k)+hi(x,w)*k)
    ring(name,[(off-.07,g(.002)),(off-.02,g(.006)),(off,g(r)),(off+.006,g(r*2.2)),(off+.010,f(.5)),(off+.006,l(r*2.2)),(off,l(r)),(off-.02,l(.006)),(off-.07,l(.002))],extra=ex,xmax=HX,n=420,nz=40)
lift(plane(0.),plane(.62),.585,'rubber',1.,.03);lift(plane(.625),plane(1.085),.600,'lift1',.15);lift(plane(1.09),plane(1.535),.612,'lift2',.62);lift(plane(1.54),hb_,.622,'lift3',.36)
# the rubber is worn round at the back, on the outside
Q5['rubber_']={k:np.array(a) for k,a in Q5['rubber'].items()};v=Q5['rubber']['v'];wa=np.clip((-v[:,0]-7.6+.40*v[:,2])/7.2,0,1);v[:,1]=np.maximum(v[:,1],wa*wa*.50+.0)
k_w=k=int(L[-1]/PW);S=[];e=(np.arange(k))*PW;JW=J=lambda A,e:np.stack([np.interp(e,L,A[:,i]) for i in range(3)],1);cc_=c+np.array([0,.012,0]);a,b=J(cc_,e),J(cc_,e+PW);n=np.tile([0.,1.,0.],(k,1));keep=(a[:,0]<16.2)
SEW=J(cc_,np.arange(k+1)*PW);Q5['wthread']=threads([('welt',(a+b)[keep]/2,a[keep],b[keep],n[keep],.030)],.034,sag=.055,rise=.014,na=12,nl=13,turns=1.);log('sole')
ring('cork',[(-1.05,h(-.02)),(-1.0,h(-.005)),(-.98,h(.03)),(-.98,h(.25)),(-1.0,h(.295)),(-1.05,h(.31))],n=300,nz=30)
ring('rib',[(-.94,h(.0)),(-.935,h(.20)),(-.91,h(.245)),(-.86,h(.26)),(-.81,h(.245)),(-.785,h(.20)),(-.78,h(.0))],cap=(0,0),n=900)
x=np.linspace(-9.2,1.6,160);u_=(x+3.8)/5.4;w=.66*np.clip(1-np.abs(u_)**7,0,1)**.5+.004;a=np.linspace(0,2*np.pi,24,endpoint=False);ca,sa=np.sign(np.cos(a))*np.abs(np.cos(a))**.35,np.sign(np.sin(a))*np.abs(np.sin(a))**.6
v=np.stack([np.repeat(x[:,None],24,1),(B0(x)-.37)[:,None]+sa*.036+.05*(ca*ca)*np.sign(1)*.6,cen(x)[:,None]+w[:,None]*ca],-1);I=np.arange(160*24).reshape(160,24);J=np.roll(I,-1,1);f=np.stack([I[:-1],J[:-1],J[1:],I[1:]],-1).reshape(-1,4);f=np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]],np.stack([np.full(22,I[0,0]),I[0,2:],I[0,1:-1]],1),np.stack([np.full(22,I[-1,0]),I[-1,1:-1],I[-1,2:]],1)]);v=v.reshape(-1,3)
c=np.repeat(v.reshape(160,24,3).mean(1),24,0);fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);f=f[:,::-1] if np.mean((fn*(v-c)[f[:,0]]).sum(1))<0 else f;Q5['shank']=dict(v=v,f=f,d=np.zeros(len(v)))
# ---- eyelets
ys=np.linspace(11.0,20.0,7);EY=[];rows_e=[]
def on(cond,score):s=np.where(cond,score,1e9);i=np.unravel_index(np.argmin(s),s.shape);return G[i]+Nn[i]*hb,Nn[i]
for y in ys:
    r=[]
    for s in(1,-1):pt,n=on((np.sign(Z)==s)&(X>-6),(DG-.92)**2+((Y-y)*.6)**2);r.append((pt,n));EY.append(np.r_[pt,n])
    rows_e.append(r)
rg=np.random.default_rng(8);LA=[]
for i,(r,l) in enumerate(rows_e):
    a,na=r;b,nb=l;m=(a+b)/2;j=np.argmin(np.abs(Y[:,NU-1]-m[1])+10*(X[:,NU-1]<-6));top_=G[j,NU-1]+Nn[j,NU-1]*.17;sg=.16*rg.normal();da=(b-a)/np.linalg.norm(b-a);u=np.array([0,1.,0])
    LA.append(np.array([a-na*.22-da*.02,a+na*.02+da*.02,a+na*.15+da*.16,a+na*.13+da*.42+u*.05*rg.normal(),top_*.62+(a*.72+b*.28)*.38+u*sg*.4,top_+u*sg,top_*.62+(a*.28+b*.72)*.38+u*sg*.5,b+nb*.13-da*.42+u*.05*rg.normal(),b+nb*.15-da*.16,b+nb*.02-da*.02,b-nb*.22+da*.02]))
# ---- the bow: ropes that fall onto the boot and stay there
def lay(y,z,lift):
    s=np.where(X>-6,(Y-y)**2+(Z-z)**2,1e9);i=np.unravel_index(np.argsort(s,axis=None)[:4],s.shape);w=1/(np.sqrt(s[i])+1e-3);w/=w.sum();return (G[i]*w[:,None]).sum(0)+(Nn[i]*w[:,None]).sum(0)*(hb+lift)
kn=(20.15,0.);BOW=[[lay(*kn,.30),lay(20.55,.75,.60),lay(20.60,1.85,.92),lay(19.8,2.95,.80),lay(18.35,3.35,.48),lay(17.15,2.85,.32),lay(17.45,1.95,.32),lay(18.85,1.05,.38),lay(*kn,.34)],
 [lay(*kn,.30),lay(20.5,-.8,.62),lay(20.65,-1.8,1.0),lay(20.0,-2.8,.9),lay(18.7,-3.2,.52),lay(17.75,-2.7,.34),lay(18.1,-1.8,.36),lay(19.3,-.9,.38),lay(*kn,.34)],
 [lay(*kn,.30),lay(19.35,.62,.52),lay(17.9,1.45,.44),lay(16.1,2.0,.32),lay(14.5,1.85,.24),lay(12.9,2.35,.22)],[lay(*kn,.30),lay(19.3,-.6,.50),lay(17.7,-1.0,.44),lay(16.2,-1.6,.30),lay(15.0,-1.7,.22),lay(14.1,-1.35,.20)],
 [lay(20.62,.12,.16),lay(20.45,.30,.42),lay(20.1,.34,.58),lay(19.75,.16,.46),lay(19.62,-.06,.18)]]
def resample(p,n):L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];cs=CubicSpline(L,p);return cs(np.linspace(0,L[-1],n))
RL=.14;ln_=lambda p:np.linalg.norm(np.diff(p,axis=0),axis=1).sum();ropes=[(p,ln_(p),i<2) for i,p in enumerate(resample(np.array(BOW[i]),n) for i,n in enumerate((70,66,52,50)))]
sv=np.concatenate([Q5[k]['v'][::3] for k in('band','quarter','vamp','tongue')]);
def near_n(k):v,f=Q5[k]['v'],Q5[k]['f'];return vnorm(v,f)[::3]
sn=np.concatenate([near_n(k) for k in('band','quarter','vamp','tongue')]);kd=cKDTree(sv);bars=np.concatenate([resample(l,24)[2:-2] for l in LA]);kb=cKDTree(bars)
x=[r[0].copy() for r in ropes];off=np.r_[0,np.cumsum([len(a) for a in x])];X_=np.concatenate(x);V_=np.zeros_like(X_);rest=np.concatenate([np.full(len(a),r[1]/(len(a)-1)) for a,r in zip(x,ropes)]);pin=np.zeros(len(X_),bool)
for r,(a,b) in zip(ropes,zip(off[:-1],off[1:])):
    pin[a:a+2]=1
    if r[2]:pin[b-2:b]=1
P0=X_.copy();ID=np.repeat(np.arange(len(ropes)),np.diff(off));same=lambda d:np.nonzero(ID[d:]==ID[:-d])[0];C=[(same(1),1,1.,1.),(same(2),2,1.985,.8),(same(4),4,3.90,.55),(same(9),9,8.2,.30)]
for it in range(700):
    dt=.016;V_[:,1]-=26*dt;V_*=.965;q=X_+V_*dt+(P0-X_)*.009;q[pin]=P0[pin]
    for _ in range(6):
        for ii,d,fac,st in C:
            for par in((0,1) if d==1 else (0,)):
                I=ii[ii%2==par] if d==1 else ii;dv=q[I+d]-q[I];l=np.linalg.norm(dv,axis=1)+1e-9;want=rest[I]*fac;c=(l-want)/l*st;c=np.where((d>1)&(l>want),0,c);c=(c*.5)[:,None]*dv/(1 if d==1 else d*.8)
                if d==1:q[I]+=c;q[I+d]-=c
                else:np.add.at(q,I,c);np.add.at(q,I+d,-c)
        q[pin]=P0[pin]
    dd,ii=kd.query(q,k=1);s=((q-sv[ii])*sn[ii]).sum(1);hit=(s<RL)&(dd<1.2)&~pin;q[hit]+=sn[ii[hit]]*(RL-s[hit])[:,None];V_=(q-X_)/dt;V_[hit]*=.5
    dd,ii=kb.query(q);hit=(dd<RL*2)&~pin;q[hit]+=(q[hit]-bars[ii[hit]])/(dd[hit]+1e-9)[:,None]*(RL*2-dd[hit])[:,None]*.5
    if it%3==0:
        t_=cKDTree(q);pr=t_.query_pairs(RL*1.9,output_type='ndarray')
        if len(pr):
            a,b=pr.T;k_=(np.abs(a-b)>5)|(ID[a]!=ID[b]);a,b=a[k_],b[k_];dv=q[a]-q[b];l=np.linalg.norm(dv,axis=1)+1e-9;c=dv/l[:,None]*(RL*1.9-l)[:,None]*.35;np.add.at(q,a,c*~pin[a][:,None]);np.add.at(q,b,-c*~pin[b][:,None])
    sp_=np.linalg.norm(V_,axis=1,keepdims=True);V_*=np.minimum(1,40/(sp_+1e-9));X_=q
ROPE=[X_[a:b] for a,b in zip(off[:-1],off[1:])];log('bow',float(np.abs(V_).mean()))
def braid(p,r,fl=.80,ds=.022,na=30,seed=0):
    # a woven round lace, a little flat, a little uneven
    L=np.linalg.norm(np.diff(p,axis=0),axis=1).sum();c=resample(gf(p,1.,axis=0,mode='nearest'),int(L/ds));n=len(c);t=np.gradient(c,axis=0);t/=np.linalg.norm(t,axis=1,keepdims=True);u=np.cross(t[0],[.31,.2,.93]);u/=np.linalg.norm(u);U=[u]
    for i in range(1,n):u=u-t[i]*(u@t[i]);u=u/np.linalg.norm(u);U.append(u)
    U=np.array(U);W=np.cross(t,U);a=np.arange(na)/na*2*np.pi;s=np.arange(n)*ds;r_=np.random.default_rng(seed);tw=.9*np.sin(s*.33+seed)+.5*np.sin(s*.8+seed*2);A=a[None]+0*s[:,None];k=5
    q1,q2=np.cos(k*A+2*np.pi*s[:,None]/.23),np.cos(k*A-2*np.pi*s[:,None]/.23);b=.5+.5*q1*q2;rad=r*(1+.035*np.sin(s*1.9+seed)+.03*np.sin(s*5.3+seed))[:,None]*(.90+.13*np.sqrt(b))*(1-(1-fl)*np.abs(np.sin(A-tw[:,None]))**1.5)
    v=c[:,None]+(U[:,None]*np.cos(A)[...,None]+W[:,None]*np.sin(A)[...,None])*rad[...,None];I=np.arange(n-1)[:,None]*na+np.arange(na);J=np.arange(n-1)[:,None]*na+(np.arange(na)+1)%na;return v.reshape(-1,3),np.stack([I,J,J+na,I+na],-1).reshape(-1,4),b.ravel()
Vs,Fs,Bs,k=[],[],[],0
KN=[resample(np.array(BOW[4]),40),resample(np.array([lay(20.28,-.42,.30),lay(20.42,-.12,.52),lay(20.36,.22,.56),lay(20.05,.40,.40),lay(19.86,.12,.24)]),30)]
for i,(p,r) in enumerate([(resample(l,60),.135) for l in LA]+[(p,.128) for p in ROPE]+[(p,.140) for p in KN]):v,f,b=braid(p,r,seed=i);Vs.append(v);Fs.append(f+k);Bs.append(b);k+=len(v)
Q5['lace']=dict(v=np.concatenate(Vs),f=np.concatenate(Fs),b=np.concatenate(Bs));log('laces',k)
# a light copy of the surface to find where the hand is; the points between which the welt is sewn; the nails
sk,sc_=np.r_[np.arange(0,NV-1,4*FI),NV-1],np.r_[np.arange(0,NC-1,4*FI),NC-1];skin=G[np.ix_(sk,sc_)]+Nn[np.ix_(sk,sc_)]*TH;girth=np.stack([np.linalg.norm(np.diff(G,axis=1),axis=2).sum(1)[sk],np.linalg.norm(np.gradient(G,axis=0),axis=2).mean(1)[sk]*(NV-1),sk/(NV-1)],1)
xx,ww=outline(.22,60);NA=np.array([(x_,0.,cen(x_)+s_*w_) for x_,w_ in list(zip(xx,ww))[::3] if x_<HX-.6 for s_ in(1,-1)])
o={'skin':skin,'girth':girth,'sew':SEW,'nails':NA,'names':np.array(list(Q5)),'eyelets':np.array(EY),'tips':np.array([np.r_[r[-1],r[-1]-r[-5]] for r in ROPE[2:]]),**{f'rope{i}':gf(p_,1.,axis=0,mode='nearest') for i,p_ in enumerate([resample(l,60) for l in LA]+ROPE+KN)},'PN':np.array(PN)}
for n,p in Q5.items():
    for a,b in p.items():o[f'{n}.{a}']=np.asarray(b,np.int32 if a=='f' else np.float32)
np.savez(OUT,**o);log('saved',sum(len(p['v']) for p in Q5.values()),'verts',sum(len(p['f']) for p in Q5.values()),'faces')
