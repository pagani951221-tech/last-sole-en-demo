# Turns the bakes into the files of the page: img/b5/*.webp (small first set, large second set) and boot.bin.
# python src/pack5.py <boot5.npz> <low5.npz> <bake folder/> [maps|mesh|brush|all]
import sys,os,json,gzip,numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt,gaussian_filter,binary_dilation,binary_erosion
from scipy.spatial import cKDTree
HI,LO,BK=sys.argv[1:4];WHAT=(sys.argv+['all'])[4];HERE=os.path.dirname(os.path.abspath(__file__));IMG=HERE+'/../img/b5/';os.makedirs(IMG,exist_ok=True);LD=np.load(LO);SIZE={}
srgb=lambda x:np.where(x<=.0031308,x*12.92,1.055*np.maximum(x,1e-9)**(1/2.4)-.055);lum=lambda a:a@np.array([.2126,.7152,.0722],np.float32)
def save(name,a,ql):   # a: 0..1, already in the space it is stored in
    p=IMG+name+'.webp';Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(p,quality=ql,method=6);SIZE[name]=os.path.getsize(p)//1024
def fill(a,m):   # beyond the edge of a piece its last colour goes on for a few pixels, then everything melts into a soft average that costs nothing
    d,(i,j)=distance_transform_edt(~m,return_indices=True);near=a[i,j];w=m.astype(np.float32)[...,None];h,b=m.shape;r=lambda q:q.reshape(h//8,8,b//8,8,-1).mean((1,3));aw,ww=r(a*w),r(w);s=0;t=0
    for g in(1,3,12,50):k=.02**(g/3);s=s+gaussian_filter(aw,(g,g,0))*k+gaussian_filter(aw,(g,g,0))*1e-7;t=t+gaussian_filter(ww,(g,g,0))*(k+1e-7)
    soft=s/np.maximum(t,1e-12);soft=np.stack([np.asarray(Image.fromarray(soft[...,c].astype(np.float32)).resize((b,h),Image.BILINEAR)) for c in range(a.shape[2])],-1);k=np.clip((d-7)/6,0,1)[...,None];return np.where(m[...,None],a,near*(1-k)+soft*k).astype(np.float32)
def half(a,n):   # shrink by averaging
    k=a.shape[0]/n
    if k==1:return a
    if k==int(k):k=int(k);return a.reshape(n,k,n,k,-1).mean((1,3))
    im=[np.asarray(Image.fromarray(a[...,c]).resize((n,n),Image.BOX)) for c in range(a.shape[2])];return np.stack(im,-1)
# the frame the relief is measured in, the same formula as in the page: no seam anywhere, its one bad direction points where no leather looks
PL=np.array([.36,-.86,.36]);PL/=np.linalg.norm(PL)
def frame(n):
    z=-PL;x=np.cross([0,0,1.],z);x/=np.linalg.norm(x);y=np.cross(z,x);a,b,c=n@x,n@y,n@z;k=1/np.maximum(1+c,1e-3);t=np.stack([1-a*a*k,-a*b*k,-a],-1);u=np.stack([-a*b*k,1-b*b*k,-b],-1);R=np.stack([x,y,z],0);return t@R,u@R
def raster(names,n):   # the smooth direction the page itself knows at every texel, and which texels belong to a piece
    NL=np.zeros((n,n,3),np.float32);full=np.zeros((n,n),bool)
    for k in names:
        v,f,uv=LD[k+'.v'],LD[k+'.f'],LD[k+'.uv'];g=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);N=np.stack([sum(np.bincount(f[:,i],g[:,c],len(v)) for i in range(3)) for c in range(3)],1);N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9);P=np.c_[uv[:,0],1-uv[:,1]]*n-.5
        for a,b,c in f.tolist():
            A,B,C=P[a],P[b],P[c];x0,x1=int(np.ceil(min(A[0],B[0],C[0])-.01)),int(np.floor(max(A[0],B[0],C[0])+.01));y0,y1=int(np.ceil(min(A[1],B[1],C[1])-.01)),int(np.floor(max(A[1],B[1],C[1])+.01));d=(B[0]-A[0])*(C[1]-A[1])-(C[0]-A[0])*(B[1]-A[1])
            if x1<x0 or y1<y0 or abs(d)<1e-9:continue
            x=np.arange(x0,x1+1)[None,:];y=np.arange(y0,y1+1)[:,None];w1=((x-A[0])*(C[1]-A[1])-(C[0]-A[0])*(y-A[1]))/d;w2=((B[0]-A[0])*(y-A[1])-(x-A[0])*(B[1]-A[1]))/d;w0=1-w1-w2;m=(w0>-1e-3)&(w1>-1e-3)&(w2>-1e-3)
            if m.any():q=(w0[...,None]*N[a]+w1[...,None]*N[b]+w2[...,None]*N[c]);NL[y0:y1+1,x0:x1+1][m]=q[m];full[y0:y1+1,x0:x1+1]|=m
    return NL/np.maximum(np.linalg.norm(NL,axis=2,keepdims=True),1e-6),full
only=lambda k,n:raster(k,n)[1]
def maps(at,files,small,large):
    acc={};full=cov=hit=None
    for f in files:
        if not os.path.exists(BK+at+'-'+f+'.npz'):print('missing',at,f);continue
        Z=np.load(BK+at+'-'+f+'.npz')
        if full is None:n=Z['cov'].shape[0];full,cov,hit=np.zeros((n,n),bool),np.zeros((n,n),bool),np.zeros((n,n),np.float32)
        c=Z['cov'];cov|=c;hit=np.maximum(hit,Z['hit'])
        for k in('W','C','LA','N','K'):
            if k in Z.files:a=Z[k].astype(np.float32);acc.setdefault(k,np.zeros((n,n,3),np.float32));m=np.abs(a).sum(2)>0;acc[k][m]=a[m]
    for f in files:
        if os.path.exists(BK+at+'-'+f+'-new.npz'):a=np.load(BK+at+'-'+f+'-new.npz')['C'].astype(np.float32);m=np.abs(a).sum(2)>0;acc['C'][m]=a[m]   # baked again on its own
    m=binary_erosion(cov&(acc['C'].sum(2)==0),iterations=2);m=binary_dilation(m,iterations=4,mask=cov&(acc['C'].sum(2)==0));acc['C'][m]=acc['W'][m];hitC=acc['C'].sum(2)>0;hitN=(acc['N'].sum(2)>.6)&(acc['K'].sum(2)>.05)   # some pieces have one state only. On half covered texels at a seam one bake may have hit and the other not
    nl,full=raster([str(k) for k in LD[at]],n);hole=full&~cov;hole&=binary_dilation(cov,iterations=14);hole&=binary_dilation(hole&binary_erosion(full,iterations=2),iterations=4,mask=hole);hole&=at=='A'   # single texels the bake missed along a seam are no holes, and the sole has none
    rim=binary_dilation(hole,iterations=2)&full;h=np.where(rim,np.clip(hit,0,1),1.)[...,None]*cov[...,None];solid=cov&~binary_dilation(hole,iterations=3);W0=acc['W'];C0=acc.get('C',W0)   # a punched hole shows the leather below it, in its own shade
    under=lambda a,k:fill(a,solid)*k*(1-h)*full[...,None]
    pg=lambda a:np.stack([a[...,0],a[...,2],-a[...,1]],-1)   # Blender's axes to the page's
    nh=pg(acc['N']*2-1);nh/=np.maximum(np.linalg.norm(nh,axis=2,keepdims=True),1e-6);t,b=frame(nl);dx,dy,dz=(nh*t).sum(2),(nh*b).sum(2),(nh*nl).sum(2)
    cov&=full;bad=~cov|(dz<.02);print(at,'relief off the skin, share of texels beyond 60 degrees:',round(float((bad&cov).sum()/cov.sum()),4),'median tilt',round(float(np.median(np.hypot(dx,dy)[cov])),4));l=np.hypot(dx,dy);k=np.minimum(1,.93/np.maximum(l,1e-6));dx,dy=np.where(bad,0,dx*k),np.where(bad,0,dy*k);enc=lambda d:.5+.5*np.sign(d)*np.sqrt(np.abs(d))
    coat=np.where(cov,acc['K'][...,0],0)*h[...,0];rough=np.where(cov,acc['K'][...,1],.8)
    if at=='A':   # the pull loop was baked dry only: cared for it takes the colour and the wax of the leather next to it, its own light and wear stay
        i,j=only(['tab'],n)&cov,only(['band'],n)&solid;tint=lambda c,m:c[m].mean(0)/acc['LA'][m].mean(0);C0[i]=W0[i]*tint(C0,j)/tint(W0,i);coat[i]=np.median(coat[j]);print('loop: dry',tint(W0,i).round(3),'cared for',tint(C0,i).round(3),'wax',coat[i][:1])
    LT=np.load(BK+at+'-together.npz')['LT'].astype(np.float32)
    again=dict(A=['lining'],B=['rubber','lift1','lift2','lift3'])[at];a=np.load(BK+at+'-together-'+again[0]+'.npz')['LT'].astype(np.float32);m=(np.abs(a).sum(2)>0)|only(again,n);LT[m]=a[m]   # baked once more on their own
    ok=cov&(lum(acc['LA'])>1e-3);T=np.where(ok,lum(LT)/np.maximum(lum(acc['LA']),1e-3),0);T=np.clip(T,0,1.6)
    P={'w':srgb(W0*h+under(W0,.19)),'c':srgb(C0*h+under(C0,.40)),'n':np.stack([enc(dx),enc(dy),coat],-1),'t':T[...,None]/1.6}
    core=binary_erosion(full,iterations=1);core|=full&~binary_dilation(core,iterations=2);ok&=core;there=core&(cov|hole)   # the outermost ring of a patch was hit by part of the rays only and is too dark: it takes the colour next to it
    msk={'w':there,'c':there&(hitC|hole),'n':there&(hole|hitN&~bad),'t':ok}
    if at=='A':P['m']=np.load(BK+'A-mask.npz')['M'].astype(np.float32)[...,:1];msk['m']=full
    P={k:fill(a.astype(np.float32),msk[k]) for k,a in P.items()}
    for tag,(n,qw,qc,qn) in(('',small),('-l',large['desk']),('-p',large['phone'])):
        for k,q_ in(('w',qw),('c',qc),('n',qn)):a=half(P[k],n);save(at.lower()+'-'+k+tag,a,q_)
    save(at.lower()+'-t',half(P['t'],512)[...,0],82)
    if 'm' in P:save('a-m',half(P['m'],512)[...,0],80)
    print(at,'light in place / alone: median',np.median(T[ok]).round(3),' 5%',np.percentile(T[ok],5).round(3),'95%',np.percentile(T[ok],95).round(3),' rough',np.median(rough[cov]).round(3));return P
if WHAT in('maps','all'):
    maps('A',('wing','vamp','quarter','counter','lining'),(1024,74,72,74),dict(desk=(2048,78,74,80),phone=(1536,74,70,72)))
    maps('B',('welt','rubber','insole'),(640,70,68,76),dict(desk=(2048,76,72,74),phone=(1024,74,70,72)))
    save('ground',gaussian_filter(np.clip(np.load(BK+'extra.npz')['floor'],0,1),(1,1,0)),86)
if WHAT in('maps','all','brush'):   # src/brush5.py
    X=np.load(BK+'brush.npz');save('ground-b',np.concatenate([np.clip(X['brush.d'],0,1),np.clip(X['brush.m'],0,1)],1),80)
    wd=X['wood'].copy();h,w=wd.shape[:2];B,V=(np.load(BK+'extra.npz')[k] for k in('block','block.v'))
    # the last ring closes in one point at each end, nothing can be baked there: that small patch comes from the same board 1.2 cm further along the grain
    t=np.interp((np.arange(h)+.5)/h,V,np.arange(len(V)));j=np.minimum(t.astype(int),len(V)-2);t=(t-j)[:,None,None];c=np.arange(w)*B.shape[1]//w;P=(B[j]*(1-t)+B[j+1]*t)[:,c][...,[0,2]]
    bad=np.zeros((h,w),bool);bad[int(h*.92):,np.abs(B[-1][c,0])>3.5]=True;good=~bad&(np.arange(h)[:,None]>h*.6);wd[bad]=wd[good][cKDTree(P[good]).query(P[bad]-np.sign(P[bad])*[1.2,0])[1]]
    ok=~binary_dilation(np.pad(wd.sum(2)<.02,9,'edge'),iterations=8)[9:-9,9:-9];j,i=distance_transform_edt(~ok,return_distances=False,return_indices=True);wd=np.clip(wd[j,i],0,1);wd=wd*(wd/.30)**np.array([.22,.42,.55])*np.array([.92,.86,.80]);save('wood',srgb(np.clip(wd,0,1)),78)   # oiled for years: deeper and redder
    im=X['strip'];n=np.random.default_rng(3);w_=lambda g,k:(lambda q:np.clip((q-q.mean())/q.std()*.5+.35,0,1)*k)(gaussian_filter(n.random(im.shape[1]),g,mode='wrap'));up=w_(9,7.)+w_(1.6,5.);R_=np.arange(len(im))[:,None];src=np.clip(np.where(R_>16,16+(R_-16)*(152/(152-up))[None],R_),0,len(im)-1.001);a=src.astype(int);c_=np.arange(im.shape[1])[None];q=(src-a)[...,None];im=im[a,c_]*(1-q)+im[a+1,c_]*q   # no two tufts end at the same height
    al=np.clip(im[...,3:],0,1);c=im[...,:3]/np.maximum(al,1e-3);m=al[...,0]>.4;j,i=distance_transform_edt(~m,return_distances=False,return_indices=True);c=c[j,i];o=np.concatenate([srgb(np.clip(c,0,1)),al],-1);Image.fromarray((np.clip(o,0,1)*255+.5).astype(np.uint8)).save(IMG+'hair.webp',quality=62,method=6,alpha_quality=55);SIZE['hair']=os.path.getsize(IMG+'hair.webp')//1024
if WHAT!='mesh':print('KB',SIZE)
# ---------------------------------------------------------------- the pieces themselves
def order(f):   # walk from triangle to neighbour, so every new corner lies next to the last ones
    n=len(f);E={}
    for t,(a,b,c) in enumerate(f.tolist()):
        for e in((a,b),(b,c),(c,a)):E.setdefault((min(e),max(e)),[]).append(t)
    done=np.zeros(n,bool);out=[];F=f.tolist()
    for s in np.argsort(f.min(1)).tolist():
        st=[s]
        while st:
            t=st.pop()
            if done[t]:continue
            done[t]=1;out.append(t);a,b,c=F[t]
            for e in((c,a),(b,c),(a,b)):
                for q in E[(min(e),max(e))]:
                    if not done[q]:st.append(q)
    return np.array(out)
if WHAT in('mesh','all'):
    D=np.load(HI)
    def dl(a):z=np.zeros((1,)+a.shape[1:],a.dtype);return np.diff(np.concatenate([z,a]),axis=0).T.copy()
    def hw(f):
        o=np.empty(f.size,np.int64);top=0
        for i,x in enumerate(f.ravel().tolist()):
            o[i]=top-x
            if x>=top:top=x+1
        return o
    def pack(file,parts,arrs):
        H=[];B=[];tot=0
        def put(a):a=a.astype(np.int64).ravel();assert np.abs(a).max()<32768;z=((a<<1)^(a>>63)).astype(np.uint16);b=np.frombuffer(z.tobytes(),np.uint8).reshape(-1,2).T.tobytes();B.append(b)
        for n in parts:
            v,f,uv,ck=LD[n+'.v'],LD[n+'.f'],LD[n+'.uv'],LD[n+'.ck'];f=f[order(f)];_,i=np.unique(f.ravel(),return_index=True);u=f.ravel()[np.sort(i)];m=np.full(len(v),-1);m[u]=np.arange(len(u));f=m[f];v,uv=v[u],np.c_[uv[u,0],1-uv[u,1]];c,k=ck[:3],float(ck[3]);tot+=len(f)
            H.append(dict(n=n,v=len(v),i=int(f.size),c=[round(float(x),6) for x in c],k=round(k,7)));put(dl(np.round((v-c)/k*8191).astype(np.int64)));put(dl(np.round(uv*16383).astype(np.int64)));put(hw(f))
        for n,a in arrs.items():a=np.asarray(a,np.float64);k=float(np.abs(a).max());H.append(dict(n=n,f=list(a.shape),k=round(k,7)));put(dl(np.round(a.reshape(-1,a.shape[-1] if a.ndim>1 else 1)/k*16383).astype(np.int64)))
        h=json.dumps(H,separators=(',',':')).encode();raw=np.uint32(len(h)).tobytes()+h+b''.join(B);z=gzip.compress(raw,9);open(HERE+'/../'+file,'wb').write(z);print(file,'triangles',tot,'packed',len(z)//1024,'KB')
    X=np.load(BK+'extra.npz');ro=[D[f'rope{i}'] for i in range(sum(k.startswith('rope') for k in D.files))];q=lambda a,n:np.stack([np.interp(np.linspace(0,len(a)-1,n),np.arange(len(a)),a[:,c]) for c in range(3)],1)
    ring=X['block'][:,::4];D2=np.load(HI.replace('.npz','x.npz')) if 'skin' not in D.files else D;arr=dict(skin=D2['skin'],girth=D2['girth'],eyelets=D['eyelets'],tips=D['tips'],sew=D2['sew'],nails=D2['nails'],bars=np.stack([q(r,40) for r in ro[:-6]]),ends=np.stack([q(r,80) for r in ro[-6:]]),home=X['sh.home'],float=X['sh.float'],ground=X['floor.at'],block=ring,blockv=X['block.v'])
    pack('boot.bin',['wing','vamp','quarter','band','counter','tongue','lining','tab','welt','outsole','rubber','lift1','lift2','lift3','insole','cork','shank','rib'],arr)
