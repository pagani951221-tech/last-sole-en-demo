# The cut fronts of the heel (lifts and rubber) were unrolled into needles by low5.py; here they get plain rectangles in free corners of map B.
# python src/front5.py <low5.npz>   (once, after low5.py and before bake5.py)
import sys,numpy as np
from scipy.ndimage import binary_dilation,uniform_filter
F=sys.argv[1];L=dict(np.load(F));N=2048;full=np.zeros((N,N),bool);todo=[]
def tri(uv,f):
    P=np.c_[uv[:,0],1-uv[:,1]]*N-.5
    for a,b,c in f.tolist():
        A,B,C=P[a],P[b],P[c];x=np.arange(int(min(A[0],B[0],C[0]))-1,int(max(A[0],B[0],C[0]))+2)[None,:];y=np.arange(int(min(A[1],B[1],C[1]))-1,int(max(A[1],B[1],C[1]))+2)[:,None];d=(B[0]-A[0])*(C[1]-A[1])-(C[0]-A[0])*(B[1]-A[1])
        if abs(d)<1e-9:continue
        u=((x-A[0])*(C[1]-A[1])-(C[0]-A[0])*(y-A[1]))/d;v=((B[0]-A[0])*(y-A[1])-(x-A[0])*(B[1]-A[1]))/d;m=(u>-.02)&(v>-.02)&(u+v<1.02);j,i=np.nonzero(m);j+=y[0,0];i+=x[0,0];k=(j>=0)&(j<N)&(i>=0)&(i<N);full[j[k],i[k]]=1
for k in L['B']:
    k=str(k);v,f,uv=L[k+'.v'],L[k+'.f'],L[k+'.uv'];n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12);m=(n[:,0]>.8)&(v[f][:,:,0].max(1)<-6.2) if k in('lift1','lift2','lift3','rubber') else np.zeros(len(f),bool)
    tri(uv,f[~m])
    if m.any():todo.append((k,m))
D=52.;busy=binary_dilation(full,iterations=5)
for k,m in todo:
    v,f,uv=L[k+'.v'],L[k+'.f'],L[k+'.uv'];u,i=np.unique(f[m],return_inverse=True);p=v[u];z0,y0=p[:,2].min(),p[:,1].min();w,h=int(np.ceil((p[:,2].max()-z0)*D))+2,int(np.ceil((p[:,1].max()-y0)*D))+2;best=None
    for rot in(0,1):   # the first free place, lying or standing
        W,H=(h,w) if rot else (w,h);c=np.cumsum(np.cumsum(np.pad(busy.astype(np.int32),((1,0),(1,0))),0),1);s=c[H:,W:]-c[:-H,W:]-c[H:,:-W]+c[:-H,:-W];j,i2=np.nonzero(s==0)
        if len(j):best=(int(i2[0]),int(j[0]),rot,W,H);break
    assert best,'no room for '+k
    x,y,rot,W,H=best;busy[max(0,y-5):y+H+5,max(0,x-5):x+W+5]=1;a,b=(p[:,2]-z0)*D+1.5,(p[:,1]-y0)*D+1.5;q=np.c_[x+(b if rot else a),y+(a if rot else b)]/N;q[:,1]=1-q[:,1];f=f.copy();f[m]=i.reshape(-1,3)+len(v);L[k+'.v'],L[k+'.uv'],L[k+'.f']=np.r_[v,p],np.r_[uv,q.astype(np.float32)],f;print(k,m.sum(),'triangles at',x,y,'size',W,H,'standing' if rot else 'lying')
print('map B filled',round(full.mean()*100),'%');np.savez(F,**L)
