// The boot of round 5. Colour, light and relief were baked in Cycles (src/bake5.py) for two states, after the winter and cared for; the hand
// paints the mask between them. Only the shine is worked out here, from the same window that stood in the Cycles room. Units are centimetres.
import {T,PI,TAU,sin,cos,abs,min,max,hypot,exp,lerp,cl,ss,q,qa,RM,LITE,geo,tube,gl,rig,rayHit,boot} from 'lib';
const V3=(...a)=>new T.Vector3(...a),VER='?v=6',B5='img/b5/';
// how many centimetres each patch of the map covers, so that the grain has the same size on every piece
function size(g){const P=g.attributes.position.array,W=g.attributes.uv.array,I=g.index.array,n=P.length/3,r=Uint16Array.from({length:n},(_,i)=>i),f=i=>{while(r[i]!=i)i=r[i]=r[r[i]];return i},a=new Float32Array(n),A=new Float32Array(n);
  for(let i=0;i<I.length;i+=3){const x=f(I[i]);r[f(I[i+1])]=x;r[f(I[i+2])]=x}
  for(let i=0;i<I.length;i+=3){const p=I[i],q=I[i+1],s=I[i+2],k=f(p),d=(u,c)=>P[u*3+c]-P[p*3+c],e=(u,c)=>W[u*2+c]-W[p*2+c];a[k]+=abs(e(q,0)*e(s,1)-e(q,1)*e(s,0));A[k]+=hypot(d(q,1)*d(s,2)-d(q,2)*d(s,1),d(q,2)*d(s,0)-d(q,0)*d(s,2),d(q,0)*d(s,1)-d(q,1)*d(s,0))}
  g.setAttribute('gs',new T.BufferAttribute(Float32Array.from({length:n},(_,i)=>cl(Math.sqrt(A[f(i)]/a[f(i)])||30,20,250)/3.05),1))}
// a dropped connection gets two more tries: a single lost file would cost the visitor the whole boot
const bytes=(u,n=2)=>fetch(u).then(r=>r.blob()).catch(e=>{if(!n)throw e;return new Promise(k=>setTimeout(k,700)).then(()=>bytes(u,n-1))});
const breath=()=>new Promise(r=>setTimeout(r));   // between two heavy bites of unpacking
async function load(u){   // written by src/pack5.py: differences from corner to corner, zigzagged, all low bytes first
  const b=await new Response((await bytes(u)).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(),n=new Uint32Array(b,0,1)[0],D=new Uint8Array(b),out={};let o=4+n;
  const ints=N=>{const a=new Int32Array(N);for(let i=0;i<N;i++){const z=D[o+i]|D[o+N+i]<<8;a[i]=z>>>1^-(z&1)}o+=2*N;return a},un=(v,k,m)=>{const s=ints(v*k),d=new Float32Array(v*k);for(let c=0;c<k;c++)for(let i=0,a=0;i<v;i++)d[i*k+c]=(a+=s[c*v+i])*m;return d};
  let t0=performance.now();for(const h of JSON.parse(new TextDecoder().decode(D.subarray(4,o)))){if(performance.now()-t0>20){await breath();t0=performance.now()}if(h.f){const k=h.f.length>1?h.f.at(-1):1;out[h.n]={a:un(h.f.reduce((x,y)=>x*y)/k,k,h.k/16383),s:h.f};continue}
    const g=new T.BufferGeometry(),P=un(h.v,3,h.k/8191),uv=un(h.v,2,1/16383),s=ints(h.i),ix=new Uint16Array(h.i);for(let i=0;i<P.length;i++)P[i]+=h.c[i%3];for(let i=0,top=0;i<h.i;i++){const x=ix[i]=top-s[i];if(x>=top)top=x+1}
    g.setAttribute('position',new T.BufferAttribute(P,3));g.setAttribute('uv',new T.BufferAttribute(uv,2));g.setIndex(new T.BufferAttribute(ix,1));g.computeVertexNormals();size(g);out[h.n]=g}
  return out}
// pictures are unpacked off the main thread; colours get their gamma undone by the card
const tex=async(n,rgb=0)=>{const b=await createImageBitmap(await bytes(B5+n+'.webp'+VER),{colorSpaceConversion:'none',premultiplyAlpha:'none'}),t=new T.Texture(b);t.flipY=false;t.premultiplyAlpha=false;t.generateMipmaps=true;t.minFilter=T.LinearMipmapLinearFilter;t.anisotropy=LITE?4:8;if(rgb)t.colorSpace=T.SRGBColorSpace;if(n=='hair')t.wrapS=T.RepeatWrapping;t.needsUpdate=true;return t};

// a piece of leather grain that repeats every 3 cm, drawn once by the card: slope in red and green, height in blue
const grain=async R=>{const t=new T.WebGLRenderTarget(512,512,{depthBuffer:false,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter,wrapS:T.RepeatWrapping,wrapT:T.RepeatWrapping,anisotropy:LITE?2:8}),s=new T.Scene(),e=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({depthTest:false,depthWrite:false,vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:`varying vec2 u;
vec2 h2(vec2 p){vec3 q=fract(p.xyx*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.xx+q.yz)*q.zy);}
float cell(vec2 p,float k,float s){vec2 g=p*k,i=floor(g);float a=9.,b=9.;for(int y=-1;y<2;y++)for(int x=-1;x<2;x++){vec2 o=vec2(float(x),float(y)),q=o+h2(mod(i+o,k)+s)-fract(g);float d=length(q);if(d<a){b=a;a=d;}else b=min(b,d);}return b-a;}
float H(vec2 p){return smoothstep(-.04,.5,cell(p,43.,3.))*.62+smoothstep(-.04,.45,cell(p,93.,71.))*.30+.05*sin(p.x*81.68+4.*sin(p.y*37.7))*sin(p.y*94.25+3.*sin(p.x*43.98));}
void main(){vec2 e=vec2(1./512.,0.);gl_FragColor=vec4(.502+.683*(H(u+e.xy)-H(u-e.xy)),.502+.683*(H(u+e.yx)-H(u-e.yx)),H(u)*1.02,1.);}`}));e.frustumCulled=false;s.add(e);await R.compileAsync(s,new T.Camera).catch(()=>0);R.setRenderTarget(t);R.render(s,new T.Camera);R.setRenderTarget(null);return t.texture};

const val=v=>({value:v}),U={apart:val(0),heel:val(0),sole:val(0),sepH:val(0),sepS:val(0),wipe:val(0),msk:val(null),stamp:val(null),gr:val(null),brI:val(new T.Matrix4),brK:val(1),shH:val(null),shF:val(null),aw:val(null),ac:val(null),an:val(null),at:val(null),bw:val(null),bc:val(null),bn:val(null),bt:val(null)};
// the room, the same as in src/shot5.py: a tall window at the front left, a small light behind, dim walls
const win=(()=>{const A=.8,d=V3(sin(A),0,cos(A)),l=V3(-cos(A),0,sin(A)),at=(a,b,c)=>V3(1,b,0).addScaledVector(l,a).addScaledVector(d,c),one=(c,to,w,h)=>{const n=V3(...to).sub(c).normalize(),x=V3().crossVectors(n,V3(0,1,0)).normalize(),y=V3().crossVectors(x,n),f=v=>`vec3(${v.toArray().map(e=>e.toFixed(5))})`;return`${f(c)},${f(n)},${f(x)},${f(y)},vec2(${(w/2).toFixed(2)},${(h/2).toFixed(2)})`};return[one(at(96,104,62),[1,7,0],84,150),one(at(-46,64,-74),[0,12,0],60,40)]})();
const LOOK=`uniform vec3 shH[9],shF[9];
vec3 sh(vec3 k[9],vec3 n){return max(k[0]+k[1]*n.x+k[2]*n.y+k[3]*n.z+k[4]*n.x*n.y+k[5]*n.y*n.z+k[6]*n.x*n.z+k[7]*(3.*n.y*n.y-1.)+k[8]*(n.x*n.x-n.z*n.z),vec3(.01));}
float ed(float x){return .5+.5*x/sqrt(1.+x*x);}
float stripe(float x,float c,float w,float s){return ed((x-c+w)*s)-ed((x-c-w)*s);}
vec4 seen(vec3 p,vec3 r,vec3 c,vec3 n,vec3 x,vec3 y,vec2 h,float a){float d=dot(r,n);if(d>-.02)return vec4(0.);float t=dot(c-p,n)/d;if(t<0.)return vec4(0.);vec3 q=p+r*t-c;vec2 u=vec2(dot(q,x),dot(q,y));float s=1./(t*a+.01);return vec4(u,s,ed((h.x-u.x)*s)*ed((h.x+u.x)*s)*ed((h.y-u.y)*s)*ed((h.y+u.y)*s));}
uniform vec4 GAIN;uniform float WIDE;uniform vec3 LT;uniform vec2 LS;
vec3 room(vec3 p,vec3 r,float a,float fl){p.xz=vec2(LT.x*p.x-LT.y*p.z,LT.y*p.x+LT.x*p.z);r.xz=vec2(LT.x*r.x-LT.y*r.z,LT.y*r.x+LT.x*r.z);float low=mix(1.,smoothstep(1.,5.,p.y),min(LT.z,1.));p.y+=LT.z;
 vec3 c=mix(vec3(.165,.168,.172),mix(vec3(.105,.105,.104),vec3(.60),fl),smoothstep(.30,-.45,r.y));
 c+=vec3(.150,.146,.142)*smoothstep(.30,.95,dot(r,vec3(-.85,.37,.37)));vec4 w=seen(p,r,${win[0]},a);if(w.w>.001)c+=vec3(11.62,10.98,10.17)*GAIN.x*w.w*(1.-.96*stripe(w.x,0.,1.6,w.z))*(1.-.96*stripe(w.y,-25.,1.9,w.z))*(1.-.96*stripe(w.y,25.,1.9,w.z))*(1.1+.0047*clamp(w.y,-75.,75.));
 w=seen(p,r,${win[1].replace(/vec2\((.*?),(.*?)\)$/,'vec2($1,$2+LT.z*LS.x)')},a);c+=vec3(3.35,3.40,3.45)*w.w*(1.+LT.z*LS.y)*low;return c;}
vec3 film(vec3 x){vec3 y=mix(x,.60+.385*(1.-exp(-(x-.60)/.385)),step(.60,x));y+=.0016*(1.-clamp(x/.05,0.,1.));return mix(y*12.92,1.055*pow(max(y,1e-5),vec3(1./2.4))-.055,step(.0031308,y));}
float hs(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float ns(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(hs(i),hs(i+vec3(1,0,0)),f.x),mix(hs(i+vec3(0,1,0)),hs(i+vec3(1,1,0)),f.x),f.y),mix(mix(hs(i+vec3(0,0,1)),hs(i+vec3(1,0,1)),f.x),mix(hs(i+vec3(0,1,1)),hs(i+vec3(1,1,1)),f.x),f.y),f.z);}
float p5(float x){float y=x*x;return y*y*x;}
`;
U.GAIN=val(new T.Vector4(.80,.06,1.4,.35)); // strength of the window, how soft the wax and the bare leather show it, how much grain breaks it
U.WIDE=val(.5);U.LT=val(V3(1,0,0)); // the window turned (cosine, sine) and lowered, for the last stop: an upright shaft only mirrors what stands low
U.LS=val(new T.Vector2(1.1,-.006));U.fin=val(0);const base={shH:U.shH,shF:U.shF,GAIN:U.GAIN,WIDE:U.WIDE,LT:U.LT,LS:U.LS};
// one of the baked pieces. s: 'a' upper, 'b' sole; on = how new it is; ap = how far its neighbours have moved away
const FR=(()=>{const z=V3(-.36,.86,-.36).normalize(),x=V3().crossVectors(V3(0,0,1),z).normalize(),y=V3().crossVectors(z,x),f=v=>`vec3(${v.toArray().map(e=>e.toFixed(6))})`;return`void frame(vec3 n,out vec3 t,out vec3 u){const vec3 X=${f(x)},Y=${f(y)},Z=${f(z)};float a=dot(n,X),b=dot(n,Y),c=dot(n,Z),k=1./max(1.+c,1e-3);t=X*(1.-a*a*k)-Y*(a*b*k)-Z*a;u=Y*(1.-b*b*k)-X*(a*b*k)-Z*b;}`})();
function skin(s,{on='0.',ap='apart',extra='',shine='',vert='',defs={},side=T.FrontSide}={}){
  const u={...base,W:U[s+'w'],C:U[s+'c'],N:U[s+'n'],TL:U[s+'t']};for(const k of['apart','heel','sole','sepH','sepS','wipe','msk','stamp','gr','brI','brK','fin'])u[k]=U[k];
  return new T.ShaderMaterial({side,forceSinglePass:true,defines:defs,uniforms:u,
    vertexShader:`uniform float heel;attribute float gs;varying vec3 vO,vP,vN;varying vec2 vU,vG;void main(){vec3 p=position;${vert}vO=p;vN=normal;vU=uv;vG=uv*gs;vec4 w=modelMatrix*vec4(p,1.);vP=w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}`,
    fragmentShader:`uniform float apart,heel,sole,sepH,sepS,wipe,brK,fin;uniform mat4 brI;uniform sampler2D W,C,N,TL,msk,stamp,gr;varying vec3 vO,vP,vN;varying vec2 vU,vG;${LOOK}${FR}
#ifndef KG
#define KG 1.
#endif
// 1 where the surface looks towards the middle of the boot
float inw(vec3 n){return smoothstep(.1,.5,-dot(n.xz,normalize(vO.xz-vec2(clamp(vO.x,-9.,11.),0.))));}

void main(){vec3 n0=normalize(vN),V=normalize(cameraPosition-vP);
 #ifdef TWO
 if(!gl_FrontFacing){float f=ns(vO*1.3)*.5+ns(vO*9.)*.3;vec3 k=mix(vec3(.40,.262,.152),vec3(.285,.172,.092),f);gl_FragColor=vec4(film(k*mix(sh(shH,-n0),sh(shF,-n0),.6*apart)*mix(.45,.92,apart)),1.);return;}
 #endif
 vec3 nm=texture2D(N,vU).xyz,t,b;vec2 d=nm.xy*2.-1.;d*=abs(d);frame(n0,t,b);vec3 n=normalize(t*d.x+b*d.y+n0*sqrt(max(.03,1.-dot(d,d))));
 float a0=${ap},g=${on};
 vec3 gm=texture2D(gr,vG).xyz;vec2 gd=(gm.xy-.502)*.625*KG;
 vec3 w=texture2D(W,vU).rgb,c=mix(w,texture2D(C,vU).rgb,g);float lt=mix(texture2D(TL,vU).r*1.6,1.,a0);
 #ifdef BRUSH
 // the last coat: deeper all over, burnished at the toe, round the heel and along the welt
 {float bu=max(max(smoothstep(6.,15.5,vO.x),smoothstep(-6.5,-13.5,vO.x)*smoothstep(17.,5.,vO.y)),smoothstep(3.6,1.2,vO.y)*.7);c*=mix(vec3(1.),mix(vec3(.80,.66,.56),vec3(.40,.27,.22),bu),fin*g);}
 {vec3 q=abs((brI*vec4(vP,1.)).xyz-vec3(0.,1.7,0.))-vec3(5.2,1.7,1.5);lt*=1.-.52*brK*exp(-length(max(q,0.))*.95);}
 #endif
 ${extra}
 c*=lt*(1.+(gm.z-.62)*.30*KG*(1.-g*.7));${s=='a'?'c=max(c,vec3(.105,.066,.043)*max(smoothstep(-.25,-.8,n0.y),inw(n0))*max(apart,sepS)*(.55+.6*gm.z));':''}
 float occ=smoothstep(.02,.70,lt)${s=='a'?'*smoothstep(.045,.15,w.r)':''},wax=nm.z*g*occ;vec3 nc=normalize(n+(t*gd.x+b*gd.y)*mix(1.,GAIN.w,g));float nv=clamp(dot(nc,V),0.,1.);
 float fc=(.0350+.965*p5(1.-nv))*wax;vec3 r=reflect(-V,nc);
 float a1=mix(.42,.19,g),f1=mix(.035,.052,g)+(1.-a1)*(1.-a1)*.55*p5(1.-nv);${shine}
 vec3 hi=room(vP,r,a1*GAIN.z,a0)*f1*(1.-fc)*occ;if(fc>.001)hi+=mix(room(vP,r,GAIN.y,a0),room(vP,r,.42,a0),WIDE)*fc;
 c=c*(1.-fc*.9)+hi+vec3(.0048,.0052,.0058)*wax;
 gl_FragColor=vec4(film(c),1.);}`})}
// how clean each spot is: rubbed by hand, or done by the wipe that runs from toe to heel
const HAND='texture2D(msk,vU).r;{float z=ns(vO*vec3(1.1,1.6,1.6))*.6+ns(vO*3.7)*.4;g=smoothstep(0.,1.,g+(z-.5)*2.*g*(1.-g));g=max(g,smoothstep(0.,1.,(wipe*36.-(15.8-vO.x)+3.2*(z-.5))/3.));}';
const up=(o={})=>skin('a',{on:HAND,ap:'apart',defs:{BRUSH:1,TWO:1},side:T.DoubleSide,...o}),low=(on,ap,o={})=>skin('b',{on,ap,defs:{KG:'.45'},...o}),upper=up(),liftm=low('heel','max(apart,max(sepH,sepS*.75))');
const mats={vamp:upper,wing:upper,quarter:upper,band:upper,counter:upper,tongue:upper,tab:upper,lining:up({on:'0.',defs:{KG:'.5',TWO:1},vert:'p+=normal*.05;'}),
  welt:low('max(sole,wipe)','max(apart,sepS*max(smoothstep(-.2,-.6,vN.y),inw(vN)))',{defs:{},extra:'float ud=smoothstep(-.35,-.75,n0.y);n=normalize(mix(n,n0,ud));nm.z*=1.-ud;',shine:'f1*=1.-.85*ud;'}),lift1:liftm,lift2:liftm,lift3:liftm,
  rubber:low('heel','max(apart,max(sepH,sepS*.75))',{defs:{KG:'0.'},vert:'{float wa=clamp((-p.x-7.6+.40*p.z)/7.2,0.,1.);p.y=max(p.y,wa*wa*.50*(1.-heel));}'}),
  outsole:low('sole','max(max(apart,sepS),sepH*smoothstep(-.2,-.6,vN.y)*mix(.6,1.,smoothstep(-5.8,-6.6,vO.x)))',{extra:'if(n0.y<-.6){vec2 su=vec2((vO.x+6.2)/9.6,.5-vO.z/4.8);if(su.x>0.&&su.x<1.&&su.y>0.&&su.y<1.)c*=mix(vec3(1.),vec3(.20,.14,.11),texture2D(stamp,vec2(1.-su.x,su.y)).r*g*.92);}',shine:'f1*=1.-.75*smoothstep(-.3,-.7,n0.y);'}),
  insole:low('0.','max(apart,sepS)'),cork:low('0.','max(apart,sepS)',{defs:{KG:'0.'}}),rib:low('0.','max(apart,sepS)'),
  shank:low('0.','max(apart,sepS)',{shine:'{float px=length(fwidth(vO.xz)),l=(ns(vec3(vO.x*.5,vO.y*6.,vO.z*13.))-.5)*smoothstep(.09,.02,px)+(ns(vec3(vO.x*.8,vO.y*9.,vO.z*37.))-.5)*smoothstep(.03,.008,px);nc=normalize(n0+vec3(0.,.10,.34)*l);r=reflect(-V,nc);gl_FragColor=vec4(film(c+room(vP,r,.22,a0)*mix(vec3(.44,.465,.50),vec3(.04),smoothstep(.10,.28,c.r))*(.95+.85*l)*max(occ,.35)),1.);return;}'})};
// thread, laces, metal, wood: too small or too lively for a map. Their light is that of a little ball in the same room
function small(col,{metal=0,a=.3,occ='1.',pre='',uni={},vpars='',vert='',fpars=''}={}){
  return new T.ShaderMaterial({uniforms:{...base,apart:U.apart,col:val(new T.Color().setRGB(...col)),...uni},defines:metal?{METAL:1}:{},
    vertexShader:`varying vec3 vO,vP,vN,vT;varying vec2 vU;varying float vR;${vpars}void main(){vec3 p=position,n=normal;vU=uv;vR=0.;vO=p;${vert}
 #ifdef USE_INSTANCING
 mat3 m=mat3(instanceMatrix);n/=vec3(dot(m[0],m[0]),dot(m[1],m[1]),dot(m[2],m[2]));n=m*n;vT=m[0];p=(instanceMatrix*vec4(p,1.)).xyz;vO=p;vR=fract(sin(dot(instanceMatrix[3].xyz,vec3(12.9,78.2,37.7)))*4375.5);
 #endif
 vec4 w=modelMatrix*vec4(p,1.);vP=w.xyz;vN=mat3(modelMatrix)*n;gl_Position=projectionMatrix*viewMatrix*w;}`,
    fragmentShader:`uniform float apart;uniform vec3 col;varying vec3 vO,vP,vN,vT;varying vec2 vU;varying float vR;${LOOK}${fpars}void main(){vec3 n=normalize(vN),V=normalize(cameraPosition-vP),c=col;float a=${a.toFixed(3)},o=${occ},al=1.,sp=1.;${pre}
 vec3 r=reflect(-V,n);float f=.036+.5*(1.-a)*(1.-a)*p5(1.-clamp(dot(n,V),0.,1.));vec3 e=mix(sh(shH,n),sh(shF,n),apart*.7);
 #ifdef METAL
 c=c*room(vP,r,a,apart*.7)*o*sp;
 #else
 c=c*e*o+room(vP,r,a,apart*.7)*f*o*sp;
 #endif
 gl_FragColor=vec4(film(c),al);}`})}

if(RM)document.documentElement.classList.add('no3d');else boot(async()=>{
  const cv=q('#boot'),sec=q('.show'),R=gl(cv),sc=new T.Scene();R.setClearColor(0,0);R.outputColorSpace=T.LinearSRGBColorSpace;
  const names=['a-w','a-c','a-n','b-w','b-c','b-n'],put=(n,t)=>U[n.replace('-','')].value=t;
  const[A,TA,TB,TM,GD,GB,WD,HR,...F0]=await Promise.all([load('boot.bin'+VER),tex('a-t'),tex('b-t'),tex('a-m'),tex('ground'),tex('ground-b'),tex('wood'),tex('hair',1),...names.map(n=>tex(n,/[wc]$/.test(n)))]);
  names.forEach((n,i)=>put(n,F0[i]));put('a-t',TA);put('b-t',TB);U.gr.value=await grain(R);const sh9=a=>Array.from({length:9},(_,i)=>V3(...a.a.subarray(i*3,i*3+3)));U.shH.value=sh9(A.home);U.shF.value=sh9(A.float);
  const st=document.createElement('canvas');st.width=1024;st.height=512;{const x=st.getContext('2d',{willReadFrequently:true});x.fillStyle='#000';x.fillRect(0,0,1024,512);x.fillStyle=x.strokeStyle='#fff';x.textAlign='center';x.font='600 150px "Barlow Semi Condensed",Arial,sans-serif';x.fillText('LAST & SOLE',512,280);x.font='600 62px "Barlow Semi Condensed",Arial,sans-serif';x.fillText('RESOLED BY HAND',512,370);x.lineWidth=7;x.strokeRect(96,110,832,300)}const stt=new T.CanvasTexture(st);stt.anisotropy=8;U.stamp.value=stt;

  const root=new T.Group();sc.add(root);const G={},grp=n=>G[n]||(G[n]=(()=>{const g=new T.Group();root.add(g);return g})()),where={rib:'insole'},add=(n,g,m)=>{const e=new T.Mesh(g,m);grp(n).add(e);return e};
  const TOP=['vamp','wing','quarter','band','counter','tongue','tab','lining'];for(const n of[...TOP,'insole','welt','outsole','rubber','lift1','lift2','lift3','cork','shank','rib'])add(where[n]||n,A[n],mats[n]).name=n;
  // ── the polish is painted straight onto the map of the upper: every spot of leather within reach of the brush, wherever it lies on the map
  const MS=LITE?512:1024,rt=()=>new T.WebGLRenderTarget(MS,MS,{depthBuffer:false,generateMipmaps:false}),mA=rt(),mB=rt(),ms=new T.Scene(),mc=new T.Camera,md={c:val(V3()),r:val(3),al:val(0),ini:val(TM),first:val(1)};
  const mm=new T.ShaderMaterial({side:T.DoubleSide,depthTest:false,depthWrite:false,transparent:true,blending:T.CustomBlending,blendSrc:T.SrcAlphaFactor,blendDst:T.OneMinusSrcAlphaFactor,blendSrcAlpha:T.OneFactor,blendDstAlpha:T.OneFactor,uniforms:md,vertexShader:'varying vec3 p;varying vec2 u;void main(){p=position;u=uv;gl_Position=vec4(uv*2.-1.,0.,1.);}',fragmentShader:'varying vec3 p;varying vec2 u;uniform vec3 c;uniform float r,al,first;uniform sampler2D ini;void main(){if(first>.5){gl_FragColor=vec4(texture2D(ini,u).rrr,1.);return;}float d=distance(p,c)/r;gl_FragColor=vec4(1.,1.,1.,al*(1.-.2*smoothstep(0.,.55,d))*smoothstep(1.,.55,d));}'});
  for(const n of TOP)if(n!='lining'){const e=new T.Mesh(A[n],mm);e.frustumCulled=false;ms.add(e)}
  const fs=new T.Scene();fs.add(Object.assign(new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({depthTest:false,depthWrite:false,uniforms:{m:val(mA.texture),px:val(1/MS)},vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:'varying vec2 u;uniform sampler2D m;uniform float px;void main(){vec4 a=texture2D(m,u);if(a.a<.5){float s=0.,k=0.;for(int i=-2;i<3;i++)for(int j=-2;j<3;j++){vec4 b=texture2D(m,u+vec2(float(i),float(j))*px);float w=step(.5,b.a)/(1.+float(i*i+j*j));s+=b.r*w;k+=w;}a=vec4(k>0.?s/k:0.);}gl_FragColor=vec4(a.rrr,1.);}'})),{frustumCulled:false}));
  const marksQ=[],paint=()=>{const c0=R.autoClear;R.autoClear=false;R.setRenderTarget(mA);if(md.first.value){R.clear();R.render(ms,mc);md.first.value=0}for(const[p,r,al]of marksQ){md.c.value.copy(p);md.r.value=r;md.al.value=al;R.render(ms,mc)}marksQ.length=0;R.setRenderTarget(mB);R.render(fs,mc);R.setRenderTarget(null);R.autoClear=c0};mB.texture.minFilter=T.LinearFilter;U.msk.value=mB.texture;
  // ── thread of the welt: two strands twisted together, one piece per wheel mark
  const m4=new T.Matrix4,ax=V3(),ay=V3(),az=V3(),pp=V3(),twist=(L,r,sag,rise,na=8,nl=9)=>{const P=[],ix=[];for(let i=0;i<nl;i++){const t=i/(nl-1),y=-sag+(sag+rise)*max(sin(PI*t),0)**.45;for(let j=0;j<na;j++){const a=j/na*TAU,k=r*(.84+.2*abs(cos(a-TAU*t)));P.push(t*L,y+sin(a)*k,cos(a)*k);if(i&&1){const o=(i-1)*na,b=o+(j+1)%na;ix.push(o+j,o+j+na,b,b,o+j+na,b+na)}}}const g=geo(P,ix);g.computeVertexNormals();return g};
  const TH='c*=.80+.45*vR;c=mix(c,vec3(.165,.138,.102),(1.-vF)*(.25+.6*ns(vO*2.6)));',thr=small([.60,.50,.335],{a:.5,occ:'.94',fpars:'uniform float vF;',uni:{vF:U.wipe},pre:TH});
  const SW=A.sew.a,sn=A.sew.s[0]-1,wst=new T.InstancedMesh(twist(.272,.034,.025,.044),thr,sn),torn=[];
  for(let i=0;i<sn;i++){pp.set(...SW.subarray(i*3,i*3+3));ax.set(...SW.subarray(i*3+3,i*3+6)).sub(pp);ax.normalize();ay.set(0,1,0).addScaledVector(ax,-ax.y).normalize();az.crossVectors(ax,ay);wst.setMatrixAt(i,m4.makeBasis(ax,ay,az).setPosition(pp));if(pp.z>0&&pp.x<13.2&&pp.x>-1)torn.push([i,m4.clone(),pp.toArray()])}
  wst.frustumCulled=false;grp('welt').add(wst);torn.sort((a,b)=>a[2][0]-b[2][0]);
  // ── eyelets, laces, nails
  const brass=small([.60,.40,.175],{metal:1,a:.10,pre:'float d=ns(vO*4.6)*.7+ns(vO*13.)*.3;d=smoothstep(.42,.72,d);c=mix(c,vec3(.150,.090,.045),d*.75*(1.-apart*.5));a=mix(a,.30,d);'});
  {const E=A.eyelets.a,n=E.length/6,i=new T.InstancedMesh(new T.TorusGeometry(.232,.066,10,28),brass,n),Q=new T.Quaternion;for(let j=0;j<n;j++){ay.set(E[j*6+3],E[j*6+4],E[j*6+5]).normalize();Q.setFromUnitVectors(V3(0,0,1),ay);i.setMatrixAt(j,m4.compose(pp.set(E[j*6],E[j*6+1],E[j*6+2]).addScaledVector(ay,.03),Q,ax.set(1,1,1)))}i.frustumCulled=false;grp('band').add(i)}
  // waxed cotton, woven
  const lace=small([.060,.034,.021],{a:.30,pre:'float u=vU.x*4.348*6.2832,v=vU.y*31.416,b=.5+.5*cos(v+u)*cos(v-u),w=ns(vO*2.2)*.6+ns(vO*6.)*.4;vec3 q=normalize(cross(n,vec3(.2,.9,.3)));n=normalize(n+q*sin(v+u)*.14*sin(v-u));c=mix(vec3(.030,.0175,.011),c,smoothstep(.0,.8,b));c=mix(c,vec3(.200,.155,.115),smoothstep(.40,.72,w)*(.34+(1.-b)*.16)*(1.-apart*.6));o=.80+.20*b;'});
  const rope=(a,k,n,r)=>{const P=[];for(let j=0;j<n;j++)P.push([...a.a.subarray((k*n+j)*3,(k*n+j)*3+3)]);let L=0;for(let j=1;j<n;j++)L+=hypot(P[j][0]-P[j-1][0],P[j][1]-P[j-1][1],P[j][2]-P[j-1][2]);const g=tube(P,r,8,Math.round(L*(LITE?5:8))),u=g.attributes.uv;for(let i=0;i<u.count;i++)u.setX(i,u.getX(i)*L);return add('laces',g,lace)};
  for(let k=0;k<A.bars.s[0];k++)rope(A.bars,k,A.bars.s[1],.130);for(let k=0;k<A.ends.s[0];k++)rope(A.ends,k,A.ends.s[1],k<4?.124:.136);
  for(let i=0;i<A.tips.s[0];i++){const e=A.tips.a.subarray(i*6,i*6+6),y=V3(e[3],e[4],e[5]).normalize(),c=add('laces',new T.LatheGeometry([[.1,-.12],[.122,-.05],[.11,0],[.108,.9],[.1,1.02],[.06,1.08],[0,1.09]].map(a=>new T.Vector2(...a)),14),brass);c.quaternion.setFromUnitVectors(V3(0,1,0),y);c.position.set(e[0],e[1],e[2])}
  {const E=A.nails.a,n=E.length/3,i=new T.InstancedMesh(new T.LatheGeometry([[.10,0],[.10,.05],[.052,.075],[.048,.95],[0,1.25]].map(a=>new T.Vector2(...a)),10),small([.98,.72,.36],{metal:1,a:.24,pre:'c*=.8+.3*vR;'}),n);for(let j=0;j<n;j++)i.setMatrixAt(j,m4.makeTranslation(E[j*3],.42,E[j*3+2]));i.frustumCulled=false;grp('rubber').add(i)}
  // skin: a light copy of the surface, only for finding where the hand is
  const [sr,scn]=A.skin.s,ix=[],suv=[];for(let i=0;i<sr;i++)for(let j=0;j<scn;j++){suv.push(j/(scn-1),A.girth.a[i*3+2]);if(i&&j){const a=i*scn+j;ix.push(a-scn-1,a-1,a,a-scn-1,a,a-scn)}}
  const skin=new T.Mesh(geo(A.skin.a,ix,{uv:[suv,2]}),new T.MeshBasicMaterial({side:T.DoubleSide}));skin.geometry.computeVertexNormals();skin.updateMatrixWorld();
  const girth=v=>{const g=A.girth.a;let i=0;while(i<sr-2&&g[i*3+5]<v)i++;return[g[i*3],g[i*3+1]]};
  const dab=(p,r,al)=>marksQ.push([V3().copy(p),r,al]);

  // ── the brush: the wood of the Cycles picture round its own shape, the hair as a picture on a slightly flared skirt
  const br=new T.Group();sc.add(br);{const[k,n]=A.block.s,B=A.block.a,P=[],uv=[],ix=[];for(let j=0;j<k;j++)for(let i=0;i<=n;i++){const o=(j*n+i%n)*3;P.push(B[o],B[o+1],B[o+2]);uv.push(i/n,1-A.blockv.a[j]);if(j&&i){const a=(j-1)*(n+1)+i-1,b=j*(n+1)+i-1;ix.push(a,b,a+1,a+1,b,b+1)}}
    for(let i=0;i<=n;i++){const o=((k-1)*n+i%n)*3;P.push(B[o]*.97,B[o+1]+.004,0);uv.push(i/n,1-A.blockv.a[k-1]);if(i){const a=(k-1)*(n+1)+i-1,b=k*(n+1)+i-1;ix.push(a,b,a+1,a+1,b,b+1)}}   // the last ring closes along its middle
    const g=geo(P,ix,{uv:[uv,2]});g.computeVertexNormals();const N=g.attributes.normal;for(let j=0;j<=k;j++){const a=j*(n+1),b=a+n;pp.fromBufferAttribute(N,a).add(ax.fromBufferAttribute(N,b)).normalize();N.setXYZ(a,...pp.toArray());N.setXYZ(b,...pp.toArray())}
    const d=V3(.97,0,-.24).normalize(),rest=new T.Matrix3().setFromMatrix4(m4.makeBasis(d,V3(0,1,0),V3().crossVectors(d,V3(0,1,0)))),lit={w:val(WD),rest:val(rest)};
    const wood=small([1,1,1],{a:.075,uni:lit,vpars:'uniform mat3 rest;varying vec3 vL;',vert:'vL=rest*n;',fpars:'uniform sampler2D w;varying vec3 vL;',pre:'c=texture2D(w,vec2(vU.x,1.-vU.y)).rgb;c=mix(c/12.92,pow((c+.055)/1.055,vec3(2.4)),step(.04045,c));c/=max(sh(shH,normalize(vL)),vec3(.06));float lu=dot(c,vec3(.3,.6,.1)),we=smoothstep(.36,.66,ns(vO*vec3(.55,1.3,1.1)+7.)*.7+ns(vO*2.7)*.3);vec3 px=dFdx(vP),py=dFdy(vP),q1=cross(py,n),q2=cross(n,px);float dt=dot(px,q1);n=normalize(abs(dt)*n-.035*sign(dt)*(dFdx(lu)*q1+dFdy(lu)*q2));a=mix(.06,.24,we);sp=mix(.85,.30,we)*smoothstep(.02,.16,lu);'});br.add(new T.Mesh(g,wood));
    const O=[];{const Q=[];let L=[0];for(let i=0;i<=720;i++){const t=TAU*i/720,c=cos(t),s=sin(t);Q.push([Math.sign(c)*abs(c)**.55*4.98,Math.sign(s)*abs(s)**.62*1.46]);if(i)L.push(L[i-1]+hypot(Q[i][0]-Q[i-1][0],Q[i][1]-Q[i-1][1]))}for(let k=0,j=0;k<=120;k++){const d=L[720]*k/120;while(j<719&&L[j+1]<d)j++;const f=(d-L[j])/(L[j+1]-L[j]);O.push([lerp(Q[j][0],Q[j+1][0],f),lerp(Q[j][1],Q[j+1][1],f)])}}
    const LO=[0];for(let i=1;i<=120;i++)LO.push(LO[i-1]+hypot(O[i][0]-O[i-1][0],O[i][1]-O[i-1][1]));
    // one strip all the way round (src/brush5.py), so light and shade go round the corner by themselves
    const skirt=(k,sc_,off,ord)=>{const P=[],uv=[],ix=[];for(let i=0;i<=120;i++)for(let j=0;j<6;j++){const y=2.08-2.10*j/5,f=(j/5)**2,o=O[i%120];P.push(o[0]*sc_*(1+.045*f),y,o[1]*sc_*(1+.17*f));uv.push(LO[i]/LO[120]+off,1-(y+.2)/2.4);if(i&&j){const a=i*6+j;ix.push(a-7,a-1,a-6,a-6,a-1,a)}}
      const g=geo(P,ix,{uv:[uv,2]});g.computeVertexNormals();const m=small([k,k,k],{uni:{w:val(HR),rest:val(rest)},vpars:'uniform mat3 rest;varying vec3 vL;',vert:'vL=rest*n;',fpars:'uniform sampler2D w;varying vec3 vL;',
        pre:'vec4 h=texture2D(w,vU);n=normalize(vec3(n.x,.10,n.z));c*=h.rgb*clamp(sh(shH,n)/max(sh(shH,normalize(vec3(vL.x,.10,vL.z))),vec3(.10)),.55,1.8);al=h.a;gl_FragColor=vec4(film(c)*al,al);return;'});
      m.transparent=true;m.premultipliedAlpha=true;m.depthWrite=false;const e=new T.Mesh(g,m);e.renderOrder=ord;return e};
    br.add(skirt(.45,.90,.031,1),skirt(1,1,0,2));const core=new T.Mesh(new T.BoxGeometry(8.9,1.5,2.1),small([.012,.008,.006],{a:.8}));core.position.y=1.32;br.add(core)}
  // needle for the welt
  const nd=new T.Group();grp('welt').add(nd);{const m=small([1,1,1],{vpars:'varying vec3 vA;',vert:'vA=mat3(modelMatrix)*vec3(0.,1.,0.);',fpars:'varying vec3 vA;',
      pre:'vec3 q=normalize(cross(vA,V));float x=dot(n,q)*sign(dot(q,vec3(-.19,0.,.98)));x=clamp(x,-1.,1.);vec3 k=mix(vec3(.030,.032,.037),vec3(.36,.375,.40),smoothstep(-.45,.75,x));k+=vec3(.10,.095,.09)*smoothstep(-.70,-.95,x);k+=vec3(1.7,1.66,1.6)*exp(-pow((x-.36)/.13,2.));k*=.90+.2*ns(vO*vec3(9.,2.5,9.));gl_FragColor=vec4(film(k),1.);return;'});   // a bright line towards the window, dark away from it
    nd.add(new T.Mesh(new T.LatheGeometry([[0,0],[.007,.03],[.024,.5],[.042,1.3],[.050,2.4],[.050,3.9],[.044,4.24],[.030,4.34],[0,4.36]].map(a=>new T.Vector2(...a)),16),m),new T.Mesh(tube([[0,4.27,0],[-.040,4.38,0],[-.058,4.56,0],[-.052,4.76,0],[-.026,4.89,0],[0,4.92,0],[.026,4.89,0],[.052,4.76,0],[.058,4.56,0],[.040,4.38,0],[0,4.27,0]],.024,8,60),m))}
  const tl=new T.Mesh(tube([[0,0,0],[0,1,0],[0,2,0]],.05,3,2),small([.60,.50,.335],{a:.5,pre:'float k=sin(vU.x*230.+vU.y*6.2832);c*=.72+.28*k*k;'}));grp('welt').add(tl);

  // ── the ground is the page itself; these two only take light away from it, measured in Cycles
  const dark=(map,fs,uni={})=>new T.Mesh(new T.PlaneGeometry(1,1).rotateX(-PI/2),new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{m:val(map),a:val(1),bg:val(new T.Color().setRGB(.855,.866,.871)),...uni},vertexShader:'varying vec2 u;void main(){u=vec2(uv.x,1.-uv.y);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:`varying vec2 u;uniform sampler2D m;uniform float a;uniform vec3 bg;uniform float hv;void main(){vec2 e=smoothstep(vec2(0.),vec2(.10),u)*smoothstep(vec2(0.),vec2(.10),1.-u);vec3 k=${fs};k=mix(vec3(1.),min(k,1.),a*e.x*e.y);vec3 b=pow(bg,vec3(2.2)),t=pow(b*k,vec3(1./2.2));float o=1.-min(min(t.r/bg.r,t.g/bg.g),t.b/bg.b);gl_FragColor=vec4(o>.001?(t-(1.-o)*bg)/o:vec3(0.),o);}`}));
  const fl=A.ground.a,floor=dark(GD,'texture2D(m,u).rgb');floor.scale.set(fl[2],1,fl[3]);floor.position.set(fl[0],0,fl[1]);floor.renderOrder=-2;sc.add(floor);
  const soft=dark(GB,'texture2D(m,vec2(u.x*.5+hv,u.y)).rgb',{hv:val(0)});soft.scale.set(22,1,22);soft.renderOrder=-1;sc.add(soft);

  // ── the scroll. p: heel apart, sole apart, panels apart, heel new, sole new, stitches sewn, colour back, ground
  const K=window.KEYS={land:[
    {t:[.6,11.3,0],a:.70,e:.17,d:56,x:.158,y:-.008,p:[0,0,0,0,0,0,0,1]},
    {t:[-9.5,-1.2,0],a:-.92,e:.10,d:43,x:-.20,y:.01,p:[1,0,0,0,0,0,.0,0]},
    {t:[-.5,.6,0],a:.42,e:-.40,d:57,x:.15,y:.02,p:[0,1,0,1,0,0,0,0]},
    {t:[7.6,2.7,4.3],a:.30,e:.42,d:25,x:-.12,y:-.07,p:[0,0,0,1,1,.38,0,1]},
    {t:[9.5,4.2,0],a:.78,e:.55,d:34,x:.13,y:.02,p:[0,0,0,1,1,1,.21,1]},
    {t:[2.4,10.2,0],a:.34,e:.13,d:89,x:.08,y:.0,p:[1,1,1,1,1,1,1,0]},
    {t:[.4,11.2,0],a:.50,e:.11,d:61,x:.150,y:.0,p:[0,0,0,1,1,1,1,1]}],
   port:[
    {t:[1.6,11,0],a:.90,e:.18,d:96,x:.005,y:.028,p:[0,0,0,0,0,0,0,1]},
    {t:[-9,-1.2,0],a:-.95,e:.10,d:62,x:0,y:-.10,p:[1,0,0,0,0,0,0,0]},
    {t:[0,1,0],a:.35,e:-.40,d:102,x:0,y:-.09,p:[0,1,0,1,0,0,0,0]},
    {t:[7,2.6,4.3],a:.42,e:.42,d:40,x:0,y:-.08,p:[0,0,0,1,1,.38,0,1]},
    {t:[9,4,0],a:.80,e:.58,d:52,x:0,y:-.08,p:[0,0,0,1,1,1,.21,1]},
    {t:[1.2,12.4,0],a:.36,e:.14,d:158,x:.005,y:-.125,p:[1,1,1,1,1,1,1,0]},
    {t:[.6,11,0],a:.80,e:.12,d:113,x:-.02,y:-.085,p:[0,0,0,1,1,1,1,1]}]};
  const caps=qa('.caps>li'),drag={a:0,va:0,on:0},hand={on:0,hit:null,p:V3(0,0,0),n:V3(0,1,0),d:V3(1,0,0),k:0,idle:9},auto={t:0,go:0},REST={p:V3(-10.4,0,9.2),n:V3(0,1,0),d:V3(.97,0,-.24)};
  let S,lastP=null,sewN=-1;
  const rest=()=>S?.port?{p:V3(8.0,0,10.9),n:REST.n,d:V3(.70,0,-.71)}:REST;
  const place=(o,p,n,d)=>{ay.copy(n).normalize();ax.copy(d).addScaledVector(ay,-d.dot(ay));if(ax.lengthSq()<1e-4)ax.set(1,0,.01);ax.normalize();az.crossVectors(ax,ay);o.quaternion.setFromRotationMatrix(m4.makeBasis(ax,ay,az));o.position.copy(p)};
  const bp=V3().copy(REST.p),bn=V3(0,1,0),bd=V3().copy(REST.d);
  const at=(u,v)=>{const j=u%1*(scn-1),i=cl((v*(sr-1)),0,sr-1.01),a=(i|0)*scn+Math.round(j);const P=skin.geometry.attributes.position,Nn=skin.geometry.attributes.normal;return{point:V3().fromBufferAttribute(P,a),normal:V3().fromBufferAttribute(Nn,a),uv:{x:Math.round(j)/(scn-1),y:suv[a*2+1]}}};
  const TAB=V3(-12.6,22.3,0); // the pull tab stands above everything the hand can reach
  const touch=(h,k=1)=>{const n=h.normal||h.face.normal;hand.d.lerp(pp.copy(h.point).sub(hand.p),.5);hand.p.copy(h.point);hand.n.lerp(n,.6);dab(h.point,2.9,.34*k);if(h.point.y>18.5&&h.point.x<-7)dab(TAB,3.6,.34*k);hand.idle=0};
  // the price tags on the loose parts
  const TAG=[['tabs','tab',-13.4,23,0],['laces','laces',-.4,20.1,1.2],['lining','lining',-9.6,19.9,4.1],['colour','counter',-12.7,7.4,2.9],['clean','quarter',-7.6,12.4,4.2],['seams','vamp',4.6,6.6,4.2],['toe','wing',13.2,4.7,1.2],['welt','welt',10.5,.95,4.4],['sole','outsole',3.4,.55,5.0],['heel','lift1',-12.6,.9,3.6]].map(([k,g,...p])=>[q(`#tags [value=${k}]`)?.parentNode,G[g],V3(...p),V3()]);
  const box=q('#tags');let shown=0;const marks=(cam,S,c)=>{const on=c>.93;if(on!=shown){shown=on;box?.classList.toggle('on',on);box&&(box.disabled=!on)}if(c<.5)return;for(const[e,g,p,v]of TAG){if(!e)continue;v.copy(p).add(g.position).project(cam);e.style.transform=`translate(${((v.x*.5+.5)*S.W).toFixed(1)}px,${((.5-v.y*.5)*S.H).toFixed(1)}px)`}};
  // all graphics programs are made ready while the page stays free for the hand; the first frame then draws at once
  // spreading this and the uploads over single frames was tried: the pause fell from .64 to .24 s, but 7 of 79 starts then froze for 1.7 to 13.5 s on a busy computer, none of 64 this way
  await Promise.all([sc,ms,fs].map(x=>R.compileAsync(x,mc).catch(()=>0)));
  S=rig({cv,sec,R,scene:sc,keys:K,fov:28,li:caps,early:.03,hold:.36,tail:.5,par:[.10,.05],speed:7,ref:0,near:2,far:400,update(p,{t,dt,seg,S,cam}){
    const[h,s,c,nh,ns,sw,col,gr]=p;let go=false;
    // wide screens: no words where the sole and the heel are just passing
    caps[1].classList.toggle('late',!S.port&&S.f>1.46);caps[2].classList.toggle('late',!S.port&&S.f<(S.W<S.H*1.5?1.88:1.81));
    U.apart.value=c;U.sepH.value=h;U.sepS.value=s;U.heel.value=ss(.25,.9,nh);U.sole.value=ss(.25,.9,ns);U.wipe.value=col*1.12;
    const held=max(sw,1-ss(.5,1.15,S.f)),key=[h,s,c,nh,ns,sw,col,S.port,held].map(v=>v.toFixed(4)).join();
    if(key!=lastP){lastP=key;const e=(g,x,y,z=0)=>G[g].position.set(x,y,z);
      // heel: rubber, then the leather layers. sole: old one down, then cork and steel
      const so=-lerp(8.5,5.6,c)*s,hh=h*lerp(1,.62,c),cs=s*lerp(1,.62,c);
      e('rubber',0,so-8.4*hh);e('lift1',0,so-6.1*hh);e('lift2',0,so-4.0*hh);e('lift3',0,so-2.0*hh);e('outsole',0,so);e('welt',0,-c*3.5);e('cork',0,-4.6*cs);e('shank',0,-2.5*cs);e('insole',0,-.5*c);
      const u=c,w=S.port?.5:1,z=S.port?1.55:1;e('wing',9.5*u*w,1.6*u);e('vamp',4.2*u*w,2.6*u);e('counter',-7.5*u*w,1.6*u);e('quarter',0,2.4*u);e('lining',0,2.4*u);e('band',-.4*u,7.4*u);e('tongue',7.5*u*w,8.2*u*z);e('laces',14*u*w,7.2*u*z);e('tab',-7.5*u*w,6.5*u*z);
      // whole on the first screen, comes loose on the way to the heel, sewn back at the welt
      const n=Math.round(held*torn.length);if(n!=sewN){sewN=n;const z=new T.Matrix4().makeScale(0,0,0);torn.forEach(([j,m],i)=>wst.setMatrixAt(j,i<n?m:z));wst.instanceMatrix.needsUpdate=true}
      const near=sw>.004&&sw<.985&&c<.01;nd.visible=tl.visible=near;if(near){const f=sw*torn.length,i=min(torn.length-1,f|0),k=f-i,a=torn[i][2],b=torn[min(torn.length-1,i+1)][2];nd.position.set(lerp(a[0],b[0],k),lerp(a[1],b[1],k)-1.1+2.6*abs(sin(k*PI)),lerp(a[2],b[2],k)+.25);nd.rotation.set(.5,0,-.42);nd.updateMatrix();const y=V3(0,4.62,0).applyMatrix4(nd.matrix),g=[a],to=(x,yy,z)=>g.push([y.x+x,y.y+yy,y.z+z]);
        for(let j=1;j<8;j++){const u=j/8.6,h=4*u*(1-u);g.push([lerp(a[0],y.x,u)-.55*h,lerp(a[1],y.y,u)-.42*h*u,lerp(a[2],y.z,u)+.80*h])}   // hangs a little on its way to the needle
        to(-.02,-.02,.12);to(.02,.01,-.10);to(.20,-.22,-.16);to(.36,-.80,-.02);to(.40,-1.45,.10);tl.geometry.dispose();tl.geometry=tube(g,.036,6,64)}}
    {const k=ss(5.1,5.95,S.f),a=(S.port?.64:.60)*k;U.fin.value=k;U.LT.value.set(cos(a),sin(a),(S.port?64:72)*k)}   // the light sweeps over the boot while it comes together
    floor.material.uniforms.a.value=gr;floor.visible=gr>.01;
    // the hand on the brush
    hand.idle+=dt;const hero=S.f<.75,want=hero&&hand.idle<.9;
    if(auto.go){auto.t+=dt/auto.len;const h=auto.path(min(1,auto.t));if(h)touch(h,auto.k);if(auto.t>=1)auto.go=0;go=true}
    const r0=rest(),tp=want?hand.p:r0.p,tn=want?hand.n:r0.n,td=want&&hand.d.lengthSq()>1e-5?hand.d:r0.d,k=1-exp(-dt*(want?(auto.go?16:22):5));
    if(want||bp.distanceTo(tp)>.01){const d0=bp.distanceTo(tp);bp.lerp(tp,k);if(!want){const y=max(0,min(1,(d0-1)/8))*2.2;bp.y=max(bp.y,min(y,3))}bn.lerp(tn,k*.8).normalize();const s=bd.dot(td)<0?-1:1;bd.lerp(pp.copy(td).normalize().multiplyScalar(s),k*.35).normalize();place(br,bp,bn,bd);go=true}
    const bv=cl(1.25-S.f*2.6);br.visible=bv>.01;br.position.z=bp.z+(1-bv)*22;br.updateMatrixWorld();U.brI.value.copy(br.matrixWorld).invert();U.brK.value=bv;
    // its shadow lies on the ground only while it stands there, in the direction it was measured
    soft.material.uniforms.a.value=gr*bv*cl(1-br.position.y*.8)*cl(1-br.position.distanceTo(r0.p)*.5);soft.material.uniforms.hv.value=r0.d.z<-.5?.5:0;   // its shade was baked for these two directions only
    soft.position.set(br.position.x,.012,br.position.z-2);soft.visible=soft.material.uniforms.a.value>.01;
    if(marksQ.length){paint();go=true}
    // turning by hand, and coming back when the page moves on
    if(!drag.on){drag.a+=drag.va*dt;drag.va*=exp(-dt*3.2);if(drag.seg!==seg&&seg>=0){drag.back=1;drag.seg=seg}if(drag.back){drag.a=lerp(drag.a,0,1-exp(-dt*5));drag.va=0;if(abs(drag.a)<.002){drag.a=0;drag.back=0}}if(abs(drag.va)>.004||drag.back)go=true}
    S.add={a:-drag.a,e:0};marks(cam,S,c);return go}});
  // a window that is less wide shows the same view smaller, just as style.css scales the picture shown first (a step back would shift the edges)
  S.onsize=(W,H)=>{S.cam.zoom=S.port?1:min(1,W/H/1.55)};
  window.BOOT={S,drag,G,U,K,dab,mats,touch,at,R};paint();
  br.position.copy(REST.p);place(br,bp,bn,bd);

  // ── hands. Mouse: over the boot polishes, pressed turns. Finger: across the boot polishes on the first screen, turns it everywhere else
  // the picture stays until the sharp maps are here: it shows the same boot, so nobody sees the change. A hand or a scroll brings the live one at once
  let from=null,moved=0,out=0,ready=0;const de=document.documentElement,reveal=byHand=>{if(out||!ready)return;out=1;if(scrollY>40)de.classList.add('cut');de.classList.add('live');if(!byHand&&!/[?&]still/.test(location.search)&&scrollY<innerHeight*.5)setTimeout(()=>{if(hand.idle<2)return;run(line([[.80,.20],[.62,.25],[.52,.20],[.66,.16],[.80,.24],[.64,.30],[.56,.26]]),1.9,1.3);S.kick()},700)};
  const turnable=()=>S.f>.75;
  const rub=e=>{const h=rayHit(S,cv,e,[skin]);if(h){auto.go=0;touch(h);S.kick();reveal(1)}return h};
  cv.addEventListener('pointerdown',e=>{moved=0;const h=!turnable()&&e.pointerType!='mouse'&&rub(e);from=h?null:[e.clientX,performance.now()];if(from){drag.on=1;drag.va=0;drag.back=0;cv.setPointerCapture?.(e.pointerId)}});
  cv.addEventListener('pointermove',e=>{if(from){const dx=e.clientX-from[0],n=performance.now(),d=dx/min(innerWidth,1100)*5;drag.a+=d;drag.va=d/max(.008,(n-from[1])/1000)*.6;from=[e.clientX,n];moved+=abs(dx);S.kick()}else if(!turnable())rub(e)});
  const up=()=>{from=null;drag.on=0;S.kick()};cv.addEventListener('pointerup',up);cv.addEventListener('pointercancel',up);
  // the brush starts by itself, once
  const line=(a,k=1)=>t=>{const f=t*(a.length-1),i=min(a.length-2,f|0),w=f-i;return at(lerp(a[i][0],a[i+1][0],w),lerp(a[i][1],a[i+1][1],w))};
  const run=(path,len,k)=>Object.assign(auto,{go:1,t:0,len,path,k});
  q('#polish')?.addEventListener('click',()=>{const z=[];for(let i=0;i<=26;i++){const v=.03+.95*(i/26)**.7;   /* quickly over the toe, it shines already */z.push([i%2?.94:.30,v])}
    const front=line(z),back=line(z.map(([u,v])=>[.94+(u-.30)*.56,v]));run(t=>{dab(back(t).point,3.6,.5);return front(t)},3.6,1.6);   // the side nobody sees gets its polish at the same time, for those who turn the boot
    hand.idle=0;S.kick();reveal(1)});

  if(/[?&]end/.test(location.search)){U.wipe.value=1.2;for(const k of['land','port'])K[k].forEach(s=>{Object.assign(s,{t:[2,10.6,0],a:1.16,e:.13,d:62,x:0,y:.03,p:[0,0,0,1,1,1,1,1]})});REST.p.set(11.5,0,12.6);REST.d.set(.70,0,-.71)}
  S.start();for(let i=0;i<2;i++)await new Promise(requestAnimationFrame);ready=1;
  if(scrollY>40)reveal(1);else addEventListener('scroll',()=>reveal(1),{once:true,passive:true});setTimeout(reveal,5000);
  // the sharp maps, one after the other while nothing moves; each is handed to the card before it is shown. One that never comes leaves the soft one in place
  for(const n of names){const t=await tex(n+(LITE?'-p':'-l'),/[wc]$/.test(n)).catch(()=>0);if(!t)continue;await new Promise(k=>setTimeout(k,60));R.initTexture(t);const o=U[n.replace('-','')].value;put(n,t);o.dispose();S.kick()}
  de.dataset.sharp=1;for(let i=0;i<2;i++)await new Promise(requestAnimationFrame);reveal();
});
