# Cycles pictures of the round 5 boot in the page's own framing. Linear light in an .exr, graded outside by look5.py.
# blender -b -P src/shot5.py -- <boot5.npz> <out without ending> <view: d page 1440x900, m phone 390x844, n near, k colour stop> <scale> <samples> [state: first|winter|cared|clay]
import bpy,sys,os,json,math,time,numpy as np
from mathutils import Vector as V
npz,out,view,sc,spp=sys.argv[sys.argv.index('--')+1:][:5];state=(sys.argv[sys.argv.index('--')+1:]+['first'])[5];sc=float(sc);D=np.load(npz);T0=time.time();OPT=json.loads(os.environ.get('OPT','{}'))
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;co=S.collection
# the page's camera (KEYS in scene.js): target, turn, height, distance, shift
CAM=dict(d=((1440,900),(.6,11.3,0),.70,.17,56,.158,-.008),m=((780,1688),(1.6,11,0),.90,.18,96,.005,.028),k=((1440,900),(9.5,4.2,0),.78,.55,34,.13,.02),n=((1400,875),(9.3,4.7,2.6),.62,.36,25,0,0),r=((1440,900),(.4,11.2,0),-.34,.10,57,.165,0.))[view]
(W,H),T,az,el,dist,ox,oy=CAM;B=lambda p:V((p[0],-p[2],p[1]))   # the page has y up, Blender z
# ---------------------------------------------------------------- small helpers for shader nodes
class M:
    def __init__(s,name):s.m=bpy.data.materials.new(name);s.m.use_nodes=True;s.t=s.m.node_tree;s.b=s.t.nodes['Principled BSDF'];s.P=E(s,s.t.nodes.new('ShaderNodeTexCoord').outputs['Object'])
    def n(s,k,o=0,p={},**i):
        x=s.t.nodes.new('ShaderNode'+k);[setattr(x,a,v) for a,v in p.items()]
        for a,v in i.items():s.put(x.inputs[int(a[1:])] if a[0]=='i' and a[1:].isdigit() else x.inputs[a.replace('_',' ')],v)
        return E(s,x.outputs[o])
    def put(s,i,v):
        v=v.o if isinstance(v,E) else v
        if isinstance(v,bpy.types.NodeSocket):s.t.links.new(v,i)
        elif isinstance(v,tuple) and len(v)==3 and i.type=='RGBA':i.default_value=(*v,1)
        else:i.default_value=v
    def set(s,**k):
        for a,v in k.items():s.put(s.b.inputs[a.replace('_',' ')],v)
        return s
    def at(s,k):return s.n('Attribute',2,{'attribute_name':k})
    def math(s,op,a,b=0.):return s.n('Math',0,{'operation':op},i0=a,i1=b)
    def vec(s,a,b=0.,c=0.):return s.n('CombineXYZ',i0=a,i1=b,i2=c)
    def xyz(s,v=None):q=s.t.nodes.new('ShaderNodeSeparateXYZ');s.put(q.inputs[0],v or s.P);return [E(s,o) for o in q.outputs]
    def noise(s,v,f,det=3.,ro=.55,dist=0.):return s.n('TexNoise',0,Vector=v,Scale=f,Detail=det,Roughness=ro,Distortion=dist)
    def warp(s,v,f,a):return s.n('VectorMath',0,{'operation':'ADD'},i0=v,i1=s.n('VectorMath',0,{'operation':'SCALE'},i0=s.n('VectorMath',0,{'operation':'SUBTRACT'},i0=s.n('TexNoise',1,Vector=v,Scale=f,Detail=2.),i1=(.5,.5,.5)),i3=a))
    def scale(s,v,x,y,z):return s.n('VectorMath',0,{'operation':'MULTIPLY'},i0=v,i1=(x,y,z))
    def mix(s,f,a,b):
        n=s.t.nodes.new('ShaderNodeMix');n.data_type='RGBA';s.put(n.inputs[0],f);s.put(n.inputs[6],a);s.put(n.inputs[7],b);return E(s,n.outputs[2])
    def cells(s,v,f,kind='DISTANCE_TO_EDGE',r=1.):return s.n('TexVoronoi',0,{'feature':kind},Vector=v,Scale=f,Randomness=r)
    def bump(s,h,st=1.,nrm=None):return s.n('Bump',Height=h,Strength=st,Distance=1.,**({'Normal':nrm} if nrm else {}))   # heights in cm
class E:   # sockets that can be added and multiplied
    def __init__(s,m,o):s.m,s.o=m,o
    def _(s,op,b,r=0):return s.m.math(op,b,s) if r else s.m.math(op,s,b)
    def __add__(s,b):return s._('ADD',b)
    def __mul__(s,b):return s._('MULTIPLY',b)
    def __sub__(s,b):return s._('SUBTRACT',b)
    def __rsub__(s,b):return s._('SUBTRACT',b,1)
    def __truediv__(s,b):return s._('DIVIDE',b)
    __radd__,__rmul__=__add__,__mul__
    def ab(s):return s._('ABSOLUTE',0.)
    def mx(s,b):return s._('MAXIMUM',b)
    def mn(s,b):return s._('MINIMUM',b)
    def pw(s,b):return s._('POWER',b)
    def ss(s,a,b):   # 0 at a, 1 at b
        n=s.m.t.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';f=a>b;a,b=(b,a) if f else (a,b)
        s.m.put(n.inputs[0],s);[s.m.put(n.inputs[i+1],v) for i,v in enumerate((a,b,1. if f else 0.,0. if f else 1.))];return E(s.m,n.outputs[0])
    def lin(s,a,b,c=0.,d=1.):return s.m.n('MapRange',0,{'clamp':True},Value=s,From_Min=a,From_Max=b,To_Min=c,To_Max=d)
def mesh(name,v,f,mat,at={},smooth=True,sharp=None):
    me=bpy.data.meshes.new(name);v=np.stack([v[:,0],-v[:,2],v[:,1]],1);n,k=f.shape;me.vertices.add(len(v));me.vertices.foreach_set('co',v.astype(np.float32).ravel());me.loops.add(n*k);me.loops.foreach_set('vertex_index',f.astype(np.int32).ravel());me.polygons.add(n);me.polygons.foreach_set('loop_start',np.arange(n,dtype=np.int32)*k);me.polygons.foreach_set('use_smooth',np.full(n,smooth));me.update(calc_edges=True)
    for a,x in at.items():me.attributes.new(a,'FLOAT','POINT').data.foreach_set('value',x.astype(np.float32))
    if sharp:me.set_sharp_from_angle(angle=sharp)
    o=bpy.data.objects.new(name,me);co.objects.link(o);me.materials.append(mat.m);return o
# ---------------------------------------------------------------- how far the polish has come: 0 a long winter, 1 cared for
def cared(m):
    if state=='winter':return m.math('ADD',0.,0.)
    if state=='cared':return m.math('ADD',1.,0.)
    if state=='bake':q=m.t.nodes.new('ShaderNodeValue');q.name='CARE';return E(m,q.outputs[0])
    x,y,z=m.xyz();s=m.noise(m.scale(m.warp(m.P,.35,1.4),.45,1.1,2.4),.8,4.,.6)-.5;q=m.noise(m.P,2.6,3.)-.5
    return ((x+2.6-z*.71+s*4.6+q*.9).ss(-1.3,1.2)*(x+q*.8).ss(15.35,14.75)).mn(1.)
def fresh(m):   # sole and heel: 0 as they came in, 1 new
    return cared(m) if state in('bake','cared') else m.math('ADD',0.,0.)
# ---------------------------------------------------------------- the upper leather
def leather(name,tint=1.,burn=0.,low=0.):
    m=M(name);P=m.P;x,y,z=m.xyz();d,fe,cv,fx,dl,hd=[m.at(k) for k in('d','fe','cv','fx','dl','hd')];g=cared(m)
    groove0=dl.ss(.16,.03);nx,ny,up=m.xyz(m.n('NewGeometry',1));n0,n1,n2,n3,n4=m.noise(P,.13,3.),m.noise(P,.42,4.,.6),m.noise(P,1.6,4.,.6),m.noise(P,5.5,3.),m.noise(P,17.,3.)
    toe=x.ss(9.2,14.6);heel=x.ss(-10.8,-13.6);lo=fe.ss(3.2,.3)
    # grain: small pebbles with finer ones between them, pores in groups; pulled flat over the toe, coarse where the leather bends
    w=m.warp(P,3.1,.10);c1,c2=m.cells(w,14.5).ss(-.04,.34),m.cells(w,31.).ss(-.04,.32);po=m.cells(P,8.5,'F1').ss(.17,.06)*n1.ss(.42,.60);wr=m.noise(m.scale(w,2.1,1.,1.),3.4,2.)
    amp=.34+fx*.70+n1.ss(.35,.7)*.30-toe*.24;c1=m.math('ADD',c1*(1.-toe*.85),toe*.85*m.noise(P,24.,2.,.6));c2=m.math('ADD',c2*(1.-toe*.9),toe*.9*m.noise(P,46.,2.,.5));grain=(c1*.62+c2*.30+n4*.35)*amp;fw=(m.noise(m.scale(m.warp(P,1.2,.5),2.6,.55,.8),2.2,3.,.6)-.5).ab().ss(.05,.0)*fx
    # what the street did: hairline scratches in a few directions, knocks at the toe
    def scr(rx,rz,f,a,b,k):return m.noise(m.scale(m.n('Mapping',Vector=m.warp(P,.16,1.3),Rotation=(rx,.3*k,rz),Location=(k*3.1,k*1.7,k)),1.,f,f),.13,1.,.4).ss(a,b)
    s1,s2,s3=scr(.5,.25,74.,.625,.72,1.),scr(-.4,-.7,60.,.63,.73,2.),scr(1.1,.9,82.,.625,.72,3.);kn=(toe*fe.ss(4.4,.2)+heel*.75*fe.ss(4.,.4)).mn(1.);sr=((s1+s2+s3)*n1.ss(.40,.58)*(.80+kn*.30+heel*.2)).mn(1.)
    sk=m.noise(m.scale(m.n('Mapping',Vector=m.warp(P,.8,.35),Rotation=(.15,.25,-.35)),1.,3.2,9.),1.15,4.,.62);ab=(n2*.46+sk*.62+n3*.14+kn*.40+x.ss(14.2,15.3)*.26+cv*.05).ss(.89,1.12);deep=(sr*(.34+n3*.30+kn*.40)).mx(ab*(sk*.7+n4*.4).ss(.44,.66))
    # colour, cared for: tan in the open fields, brown towards seams, folds, the welt and the toe
    tan,mid,dark=(.372,.112,.0215),(.215,.0545,.0112),(.050,.0122,.0042)
    base=m.mix(n0.ss(.34,.66),tan,mid);base=m.mix((n1.ss(.42,.72)*.45),base,mid)
    bu=(d.ss(.70,.0)*.40+lo*.46+x.ss(10.2,14.6)*.60+(.0-cv).ss(.20,.80)*.40+heel*.24+burn)*(.62+n2*.76);bu=bu.mn(.94);good=m.mix(bu,base,dark);good=m.mix(cv.ss(.22,.95)*.22,good,(.42,.150,.040))
    good=m.mix(((c1-1.)*-.32+po*.45)*amp.mn(1.),good,(.028,.0088,.0042))
    # colour after the winter: dried out and grey, dust in the grain, a salt line, raw leather where it was knocked
    dry=m.mix(.16+n1*.34+n2.ss(.45,.75)*.16,m.mix(bu*.80,m.mix(m.math('ADD',n1*.65,n0*.55).ss(.40,.82),(.300,.138,.055),(.160,.066,.026)),(.052,.0225,.0110)),(.262,.140,.068))
    dry=m.mix(cv.ss(.16,.85)*.42,dry,(.50,.310,.165));dry=m.mix((.0-cv).ss(.25,.95)*.42,dry,(.050,.027,.017));damp=(fe+(n1-.5)*2.6).ss(2.6,.7);dry=m.mix(damp*.34,dry,(.110,.056,.029))
    dry=m.mix((1.-bu*.75)*(.16+n1*.26),dry,(.52,.305,.150));dry=m.mix(d.ss(1.15,.05)*(.20+n2*.45),dry,(.060,.027,.014));wear=(n0*.34+n1*.30+n2*.42+cv*.12+heel*.06).ss(.53,.70);dry=m.mix(wear*.50*(.35+n3*1.1),dry,(.66,.440,.255));tide=m.noise(m.scale(m.warp(P,.25,2.5),1.,1.,.7),.23,3.,.5);wet=tide.ss(.47,.62)*(1.-toe*.6)*z.ss(15.,4.);dry=m.mix(wet*.42,dry,(.070,.034,.018));dust=((1.-c1*.72-c2*.20)*(.46-toe*.20)+n2.ss(.42,.72)*.44)*(.12+lo*.72*(1.-toe*.55)+n0.ss(.42,.66)*.16+groove0*.5+up.ss(.30,.95)*.34);dry=m.mix(dust.mn(.85)*.50,dry,(.560,.440,.300));dry=m.mix(((c1-1.)*-.40)*amp*.6,dry,(.075,.045,.028))
    ln=m.noise(m.scale(P,1.,1.,0.),.21,2.)*3.1-.25+m.noise(m.scale(P,1.,1.,.4),1.5,2.)*.30;q=fe-ln;gone=m.noise(m.scale(P,1.,1.,.5),.62,2.).ss(.38,.55);edge=q.ss(.040,.0)*(q.ss(-.17,-.01).pw(2.2))*n2.ss(.34,.62);in2=(q+.55+n1*.5).ab().ss(.10,.0)*.22*n2.ss(.44,.66);cr=n4.ss(.36,.64)*n3.ss(.25,.60)
    salt=((edge*.95+in2+q.ss(-.9,-.05)*q.ss(.05,-.05)*.10)*(.34+cr*.80)*gone).mn(1.);dry=m.mix(salt*.74,dry,(.74,.690,.600))
    raw=m.mix(sk*.35+n4*.25,(.420,.225,.105),(.560,.345,.185));dry=m.mix(deep.mn(1.)*.78,dry,raw);dry=m.mix(ab*.40*(1.-deep),dry,(.225,.128,.070))
    # rubbing fills the light scuffs, it does not make a new skin: the deep ones stay as a slightly paler mark
    good=m.mix(deep*.20,good,(.20,.080,.030));col=m.mix(g,dry,good)
    cut=d.ss(.020,.006);col=m.mix(cut*.86,col,m.mix(g,(.118,.070,.043),(.030,.0105,.0055)));groove=dl.ss(.075,.015);col=m.mix(groove*(.42+g*.10),col,(.034,.0165,.0095));col=m.mix(hd.ss(.05,.0)*.55,col,(.024,.010,.006))
    ro=m.mix(g,(.50+n2*.22-cv.ss(.2,.9)*.10+dust*.22+salt*.25+deep*.20-n1.ss(.52,.72)*.12),(.375+n2*.17+(1.-c1)*.10+(.0-cv).ss(.1,.7)*.12));h=grain*.0050*(1.-g*.35)+po*-.0040*amp+fw*-.0060+deep*-.0032*(1.-g*.75)+salt*cr*.006*(1.-g)+(n3-.5)*.0046+wr*.0030*fx
    nb=m.bump(h);wax=m.bump(grain*.0008+(n3-.5)*.0030+(n2-.5)*.018+fw*-.004+deep*-.0008)
    m.set(Base_Color=col,Roughness=ro,Normal=nb,Specular_IOR_Level=m.math('ADD',.40,g*.08),Coat_Weight=g*(.95-(1.-c1)*.25)*(1.-groove),Coat_Roughness=.085+n2*.10,Coat_IOR=1.46,Coat_Normal=wax,Sheen_Weight=(1.-g)*.05,Sheen_Roughness=.5,Sheen_Tint=(.62,.55,.46))
    return m
def plain(name,**k):m=M(name);m.set(**k);return m
clay=state=='clay'
if clay:CL=plain('clay',Base_Color=(.42,.40,.38),Roughness=.6);leather=lambda *a,**k:CL
parts={};put=lambda n,mat,**k:parts.__setitem__(n,mesh(n,D[n+'.v'],D[n+'.f'],mat,{a[len(n)+1:]:D[a] for a in D.files if a.startswith(n+'.') and a[len(n)+1:] not in('v','f','uv')},**k))
UP=leather('field');WG=leather('wing',burn=.05);BD=leather('band',burn=.02)
put('vamp',UP);put('puff',plain('puff',Base_Color=(.050,.028,.017),Roughness=.9));put('wing',WG,sharp=.62);put('quarter',UP,sharp=.62);put('band',BD,sharp=.62);put('counter',BD,sharp=.62);put('tongue',leather('tongue',burn=-.40),sharp=.62)
# lining: undyed leather, darker where the foot went in
m=M('lining');n1,n2=m.noise(m.P,.5,3.),m.noise(m.P,6.,3.);d=m.at('d');m.set(Base_Color=m.mix(d.ss(.05,.0)*.7,m.mix(n1*.7+n2*.25,(.46,.30,.175),(.30,.175,.095)),(.10,.055,.030)),Roughness=.72,Normal=m.bump(m.cells(m.P,13.).ss(0.,.2)*.003+n2*.004));put('lining',CL if clay else m)
m=M('walls');m.set(Base_Color=(.105,.058,.034),Roughness=.9);put('walls',CL if clay else m)
# thread
def thread(name,a,b,dirt):
    m=M(name);r=m.at('rnd');g=cared(m);n=m.noise(m.P,3.,3.);f=m.noise(m.P,60.,2.);c=m.mix(r,a,b);c=m.mix(m.math('MULTIPLY',1.-g*.8,n.ss(.30,.66)*.75),c,dirt);m.set(Base_Color=m.mix(f*.35,c,(.10,.065,.04)),Roughness=.62-g*.15,Sheen_Weight=.15,Normal=m.bump(f*.004));return m
TH=thread('thread',(.40,.225,.095),(.275,.142,.055),(.235,.175,.122));put('thread',CL if clay else TH);WT=thread('wthread',(.62,.53,.375),(.50,.405,.265),(.33,.275,.205));put('wthread',CL if clay else WT)
# pull loop: two layers of the same leather
m=M('tab');n1,n2,n3=m.noise(m.P,.6,3.),m.noise(m.P,2.4,4.),m.noise(m.P,9.,3.);d=m.at('d');gr=m.cells(m.warp(m.P,3.,.1),12.).ss(0.,.2);c=m.mix(n1.ss(.3,.7),(.50,.285,.135),(.385,.205,.092));c=m.mix(n2.ss(.42,.70)*.35,c,(.600,.430,.260));c=m.mix(d.ss(.10,.0)*.75,c,(.048,.026,.017));c=m.mix((1.-gr)*.35,c,(.07,.04,.025));m.set(Base_Color=c,Roughness=.62+n2*.18,Normal=m.bump(gr*.004+n3*.006+n2*.02),Specular_IOR_Level=.28);put('tab',CL if clay else m,sharp=.8)
# laces: waxed cotton, dust in the weave
m=M('lace');b=m.at('b');n=m.noise(m.P,2.2,3.);f=m.noise(m.P,48.,2.);c=m.mix(b.ss(.15,.75),(.012,.0075,.005),(.060,.034,.021));c=m.mix(n.ss(.42,.75)*(.30+(1.-b)*.35),c,(.20,.155,.115));m.set(Base_Color=c,Roughness=.52+f*.2,Normal=m.bump(f*.005),Sheen_Weight=.25,Sheen_Roughness=.4,Sheen_Tint=(.5,.42,.34),Specular_IOR_Level=.4);put('lace',CL if clay else m)
# ---------------------------------------------------------------- welt, sole, heel
def edgewax(m,col,worn,lines=24.,amt=.55):
    n1,n2,n3=m.noise(m.P,.5,3.),m.noise(m.P,2.2,4.,.6),m.noise(m.P,12.,3.);st=m.noise(m.scale(m.P,1.,1.,lines),.9,3.,.6);c=m.mix(st.ss(.35,.68)*.55,col,tuple(v*.45 for v in col));w=(n1*.45+n2*.60+n3*.25).ss(.62,.86)*amt*(1.-fresh(m)*.88);return m.mix(w,c,worn),n1,n2,n3,st,w
m=M('welt');mk=m.at('mk');c,n1,n2,n3,st,w=edgewax(m,(.108,.050,.0235),(.285,.205,.140),9.,.78);x,y,z=m.xyz();c=m.mix(mk*.62,c,(.030,.0155,.0095));e=m.at('e');nook=e.ss(.17,.05);c=m.mix(nook*n2.ss(.30,.62)*.62*(1.-fresh(m)*.9),c,(.36,.30,.235));m.set(Base_Color=c,Roughness=.56+w*.26,Normal=m.bump(n3*.008+st*.006+m.cells(m.P,14.).ss(0.,.2)*.003),Specular_IOR_Level=.35);put('welt',CL if clay else m)
m=M('outsole');c,n1,n2,n3,st,w=edgewax(m,(.090,.0385,.0175),(.270,.185,.120),22.,.62);e=m.at('e');rim=(e-.45).ab().ss(.30,.46);c=m.mix(rim*.45,c,(.035,.018,.011));g=fresh(m);x,y,z=m.xyz();up=m.xyz(m.n('NewGeometry',1))[2];under=up.ss(-.55,-.85);over=up.ss(.55,.85)
# underneath: the old one is grey from the pavement and worn through at the ball of the foot, the new one is oak-bark leather with the seam in its channel
gr=m.cells(m.warp(m.P,3.,.12),13.).ss(0.,.22);lay=m.noise(m.scale(m.P,.5,3.2,1.),1.4,4.,.62);new=m.mix(n1.ss(.35,.68)*.6,(.500,.262,.110),(.385,.182,.070));new=m.mix(lay.ss(.45,.75)*.30,new,(.290,.128,.047));new=m.mix((1.-gr)*.20,new,(.13,.055,.022));ch=(e-.955).ab().ss(.020,.004)*0.;r_=((x-6.9)*(x-6.9)*.81+(y+.35)*(y+.35)*1.10).pw(.5)+(n1-.5)*1.1+(n2-.5)*.8
grit=m.noise(m.scale(m.n('Mapping',Vector=m.P,Rotation=(0.,0.,.25)),.5,5.,1.),3.2,5.,.7);old=m.mix(grit.ss(.35,.68),(.120,.083,.056),(.262,.196,.140));old=m.mix(n2.ss(.40,.66)*.55,old,(.075,.052,.036));old=m.mix(r_.ss(4.2,2.0)*.80,old,(.330,.230,.145));fray=m.noise(m.P,16.,4.,.7);old=m.mix((r_-1.95).ab().ss(.34,.0)*(.45+fray*.6),old,(.45,.325,.205));hole=r_.ss(1.74,1.56);old=m.mix(r_.ss(1.95,1.62)*.8,old,(.055,.032,.019));old=m.mix(hole,old,m.mix(fray,(.040,.022,.012),(.170,.092,.042)))
top=m.mix(n1.ss(.35,.68)*.6,(.480,.265,.120),(.370,.190,.078));top=m.mix(((1.-g)*(r_.ss(1.74,1.56))),top,(.030,.016,.009));c=m.mix(under,c,m.mix(g,old,new));c=m.mix(over,c,top);nat=under.mx(over)
m.set(Base_Color=c,Roughness=m.mix(nat,.44+w*.34+n3*.06,.86-g*.26),Normal=m.bump(st*.012*(1.-nat)+n3*.007+(gr*.004+lay*.012)*nat+(grit*.026+fray*.014*r_.ss(3.4,1.2)-r_.ss(1.95,1.62)*.10)*under*(1.-g)),Specular_IOR_Level=.45,Coat_Weight=(1.-w)*.18*(1.-nat),Coat_Roughness=.28);put('outsole',CL if clay else m)
m=M('lift');ex=m.at('ex');side=m.at('d');v=m.vec(0.,0.,ex*37.);P2=m.n('VectorMath',0,{'operation':'ADD'},i0=m.P,i1=v);n1,n2,n3=m.noise(P2,.45,3.),m.noise(P2,2.4,4.,.6),m.noise(P2,13.,3.);fib=m.noise(m.scale(P2,1.,1.,30.),.8,4.,.65);c=m.mix(ex,(.150,.070,.032),(.075,.0335,.0165));c=m.mix(fib.ss(.36,.70)*.62,c,(.042,.020,.0115));g=fresh(m);w=(n1*.45+n2*.62+n3*.22).ss(.60,.86)*(1.-g*.88);c=m.mix(w*.62,c,(.300,.215,.145));e=m.at('e');glue=(e-.5).ab();c=m.mix(glue.ss(.20,.36)*.70,c,(.030,.016,.011));c=m.mix(glue.ss(.40,.47)*n3.ss(.35,.60)*.55,c,(.245,.165,.085))
up=m.xyz(m.n('NewGeometry',1))[2].ab();nat=up.ss(.55,.85);gl=(m.noise(P2,1.3,4.,.65)*.7+n1*.3).ss(.46,.60);cap=m.mix(n1.ss(.35,.68)*.6,(.490,.275,.125),(.375,.195,.082));cap=m.mix(gl*.55,cap,(.300,.165,.070));cap=m.mix(n3.ss(.42,.7)*.25,cap,(.220,.105,.042));c=m.mix(nat,c,cap)
m.set(Base_Color=c,Roughness=m.mix(nat,.46+w*.32,.70-gl*.18),Normal=m.bump(fib*.016*(1.-nat)+n3*.008+n2*.02),Specular_IOR_Level=.42,Coat_Weight=(1.-w)*.12*(1.-nat),Coat_Roughness=.3)
for k in('lift1','lift2','lift3'):put(k,CL if clay else m)
m=M('rubber');n1,n2,n3=m.noise(m.P,.7,3.),m.noise(m.P,3.,4.),m.noise(m.P,22.,3.);g=fresh(m);m.set(Base_Color=m.mix((n1.ss(.35,.65)*.45+n2*.25)*(1.-g*.90),(.022,.021,.021),(.155,.138,.118)),Roughness=.78-g*.16,Normal=m.bump(n3*.012+n2*.02));put('rubber',CL if clay else m)
m=M('insole');y=m.xyz(m.n('NewGeometry',1))[2];n1,n2,n3=m.noise(m.P,.4,3.),m.noise(m.P,2.6,4.),m.noise(m.P,14.,3.);gr=m.cells(m.warp(m.P,3.,.1),15.).ss(0.,.22);x=m.xyz()[0];foot=(m.noise(m.P,.22,2.)*.7+n1*.3).ss(.42,.60)*y.ss(.2,.8);c=m.mix(n1.ss(.35,.68)*.7,(.500,.300,.150),(.385,.215,.098));c=m.mix(foot*.62,c,(.150,.075,.036));c=m.mix((1.-gr)*.22,c,(.10,.055,.030));c=m.mix(y.ss(-.2,-.8)*.75,c,(.555,.385,.225));m.set(Base_Color=c,Roughness=.66+n2*.14-foot*.14,Normal=m.bump(gr*.004+n3*.007+n2*.02),Specular_IOR_Level=.32);put('insole',CL if clay else m)
# cork: pressed crumbs, light and dark, with dark gaps between them
m=M('cork');w=m.warp(m.P,2.2,.16);ce=m.t.nodes.new('ShaderNodeTexVoronoi');m.put(ce.inputs['Vector'],w);ce.inputs['Scale'].default_value=4.6;cc_=E(m,ce.outputs['Color']);cr=m.xyz(cc_)[0];e1=m.cells(w,4.6);w2=m.warp(m.P,5.,.09);ce2=m.t.nodes.new('ShaderNodeTexVoronoi');m.put(ce2.inputs['Vector'],w2);ce2.inputs['Scale'].default_value=11.;cr2=m.xyz(E(m,ce2.outputs['Color']))[1];e2=m.cells(w2,11.);n2,n3=m.noise(m.P,9.,4.,.7),m.noise(m.P,1.1,3.);c=m.mix(cr,(.500,.285,.120),(.290,.148,.058));c=m.mix(cr2.ss(.62,.70)*.75,c,(.120,.055,.022));c=m.mix(cr2.ss(.30,.22)*.55,c,(.640,.415,.200));c=m.mix(e1.ss(.050,.0)*.62,c,(.060,.027,.012));c=m.mix(e2.ss(.030,.0)*.45,c,(.070,.032,.014));c=m.mix(n2.ss(.40,.72)*.35,c,(.150,.072,.030));m.set(Base_Color=c,Roughness=.86,Normal=m.bump(e1.ss(.0,.09)*.030+e2.ss(.0,.05)*.012+cr*.020+n2*.014),Specular_IOR_Level=.22);put('cork',CL if clay else m)
# sewing rib: a strip of glued canvas
m=M('rib');a=m.n('TexWave',0,{'wave_type':'BANDS','bands_direction':'DIAGONAL'},Vector=m.P,Scale=6.5,Distortion=.6);n2=m.noise(m.P,3.,3.);c=m.mix(a.ss(.2,.8)*.4,(.520,.405,.255),(.330,.235,.135));c=m.mix(n2.ss(.45,.75)*.5,c,(.235,.140,.066));m.set(Base_Color=c,Roughness=.88,Normal=m.bump(a*.012+n2*.010),Specular_IOR_Level=.2);put('rib',CL if clay else m)
# shank: rolled spring steel, brushed along its length, blued a little, a breath of rust at the ends
m=M('shank');x,y,z=m.xyz();br=m.noise(m.scale(m.P,.35,46.,46.),1.6,4.,.7);n1,n2=m.noise(m.P,.8,3.),m.noise(m.P,5.,4.,.65);rust=(n2*.7+n1*.3+(x+3.8).ab().ss(3.6,5.4)*.24).ss(.60,.78);c=m.mix(br.ss(.30,.70),(.300,.312,.325),(.520,.530,.540));c=m.mix(rust*.85,c,(.185,.075,.030));m.set(Base_Color=c,Metallic=1.-rust*.9,Roughness=.34+br*.14+rust*.35,Normal=m.bump(br*.0035+rust*.004));put('shank',CL if clay else m)
# eyelets: old brass
def brass(name):m=M(name);n1,n2=m.noise(m.P,4.,3.),m.noise(m.P,1.1,2.);m.set(Base_Color=m.mix(n1.ss(.40,.70)*.8,(.60,.40,.175),(.155,.092,.046)),Metallic=1.,Roughness=.24+n1*.26);return m
BR=CL if clay else brass('brass');Ev=[];Ef=[];k=0;na,nb_=40,12;a=np.arange(na)/na*2*np.pi;b=np.arange(nb_)/nb_*2*np.pi;A_,B_=np.meshgrid(a,b,indexing='ij');I=np.arange(na)[:,None]*nb_+np.arange(nb_);J=((np.arange(na)+1)%na)[:,None]*nb_+np.arange(nb_);R_=lambda K:np.arange(1)
F0=np.stack([I,J,np.roll(J,-1,1),np.roll(I,-1,1)],-1).reshape(-1,4)
for q in D['eyelets']:
    p,n=q[:3],q[3:]/np.linalg.norm(q[3:]);u=np.cross(n,[.2,1,.1]);u/=np.linalg.norm(u);w=np.cross(n,u);r=.232+.078*np.cos(B_);h=.030+.046*np.sin(B_);Ev.append((p+(u*(np.cos(A_)*r)[...,None]+w*(np.sin(A_)*r)[...,None])+n*h[...,None]).reshape(-1,3));Ef.append(F0+k);k+=na*nb_
mesh('eyelets',np.concatenate(Ev),np.concatenate(Ef),BR)
def lathe(name,p,ax,pr,mat,n=28):
    ax=np.array(ax,float);ax/=np.linalg.norm(ax);u=np.cross(ax,[.3,.2,.9]);u/=np.linalg.norm(u);w=np.cross(ax,u);a=np.arange(n)/n*2*np.pi;pr=np.array(pr);v=(np.array(p)+ax*pr[:,1][:,None,None]+(u*np.cos(a)[:,None]+w*np.sin(a)[:,None])[None]*pr[:,0][:,None,None]).reshape(-1,3);k=len(pr);I=np.arange(k-1)[:,None]*n+np.arange(n);J=np.arange(k-1)[:,None]*n+(np.arange(n)+1)%n;return mesh(name,v,np.stack([I,J,J+n,I+n],-1).reshape(-1,4),mat)
for q in D['tips']:lathe('tip',q[:3],q[3:],[(.118,-.12),(.122,-.05),(.110,0),(.108,.9),(.10,1.02),(.06,1.08),(0,1.09)],BR)
# ---------------------------------------------------------------- the brush: one piece of wood, horsehair in tufts
def brush(at,dr):
    r=np.random.default_rng(5);dr=np.array(dr,float);dr/=np.linalg.norm(dr);sd=np.cross(dr,[0,1.,0]);put_=lambda v:np.array(at)+v[...,0:1]*dr+v[...,1:2]*np.array([0,1.,0])+v[...,2:3]*sd
    t=np.linspace(0,2*np.pi,3001);c,s=np.cos(t),np.sin(t);O=np.stack([np.sign(c)*np.abs(c)**.55*5.4,np.sign(s)*np.abs(s)**.62*(1.75-.20*np.exp(-((c*5.4)**2)/6))],1);L=np.r_[0,np.cumsum(np.hypot(*np.diff(O,axis=0).T))];e=np.linspace(0,L[-1],401)[:-1];O=np.stack([np.interp(e,L,O[:,i]) for i in(0,1)],1);nx=np.roll(O,-1,0)-np.roll(O,1,0);nx=np.stack([nx[:,1],-nx[:,0]],1);nx/=np.linalg.norm(nx,axis=1,keepdims=True)
    rg=[(1.2,2.02),(.5,2.02),(.16,2.02),(.07,2.035),(.02,2.08),(0,2.15),(0,2.45),(.015,2.60),(.055,2.70),(.075,2.80),(.055,2.90),(.012,3.00),(.0,3.08),(.02,3.20),(.09,3.36),(.21,3.50),(.38,3.61),(.62,3.69),(.95,3.74),(1.3,3.765)];V_=[]
    for ins,y in rg:
        k=min(1,max(0,(ins-.6)/1.0));p=O-nx*min(ins,.6);p=p*(1-k)+np.stack([np.clip(p[:,0],-3.6,3.6),0*p[:,1]],1)*k;V_.append(np.stack([p[:,0],np.full(len(p),y)-.05*((p[:,0]/5.4)**2)*(y>3.2),p[:,1]],1))
    V_.append(np.stack([np.clip(O[:,0],-3.6,3.6),np.full(400,3.775),0*O[:,1]],1));V_=np.array(V_);k,n=V_.shape[:2];I=np.arange(k-1)[:,None]*n+np.arange(n);J=np.arange(k-1)[:,None]*n+(np.arange(n)+1)%n
    m=M('wood');uv=m.n('Attribute',1,{'attribute_name':'loc'});X,Y,Z=m.xyz(uv);wv=m.warp(m.scale(uv,.10,1.,1.),1.1,.9);a,b,c=m.xyz(wv);rad=((b+3.6).pw(2.)+(c-1.4).pw(2.)).pw(.5)+m.noise(m.scale(uv,.12,.5,.5),1.,2.)*.8;ring=m.math('FRACT',rad*4.3);late=ring.ss(.50,.95)*ring.ss(1.,.96)*(.25+.75*m.noise(m.scale(uv,.25,1.4,1.4),1.,2.).ss(.35,.65));pores=m.noise(m.scale(uv,2.6,46.,46.),1.,2.,.55);fl=m.noise(m.scale(uv,.8,7.,7.),1.,4.,.6);big=m.noise(uv,.35,3.)
    cw=m.mix(late*.55,(.330,.160,.066),(.185,.080,.033));cw=m.mix(fl.ss(.3,.7)*.40,cw,(.235,.105,.042));cw=m.mix(big.ss(.45,.72)*.38,cw,(.150,.063,.027));cw=m.mix(pores.ss(.60,.70)*.80,cw,(.050,.021,.011));wn=(m.noise(uv,1.6,4.,.65)*.6+Y.ss(3.0,3.6)*.30+(X.ab()).ss(4.2,5.4)*.22).ss(.50,.80);scr=m.noise(m.scale(m.warp(uv,.5,.6),1.1,30.,30.),1.,2.,.5).ss(.66,.72);wn=(wn+scr*.5*Y.ss(2.6,3.3)).ss(0.,1.);cw=m.mix(wn*.55,cw,(.46,.285,.150));low=(Y.ss(2.65,2.0)+m.noise(uv,1.7,4.).ss(.55,.75)*.35).ss(0.,1.);cw=m.mix(low*.55,cw,(.045,.022,.013))
    m.set(Base_Color=cw,Roughness=.34+wn*.22+pores*.10,Normal=m.bump(pores.ss(.55,.75)*-.006+late*.0025+m.noise(uv,1.1,2.)*.03),Coat_Weight=.30*(1.-wn*.7) if 0 else .22,Coat_Roughness=.22,Specular_IOR_Level=.45)
    o=mesh('block',put_(V_.reshape(-1,3)),np.stack([I,I+n,J+n,J],-1).reshape(-1,4),CL if clay else m);o.data.attributes.new('loc','FLOAT_VECTOR','POINT').data.foreach_set('vector',V_.reshape(-1,3).astype(np.float32).ravel())
    P_,Rn=[],[];nx_,nz_=27,9;mt=6
    for a in range(nx_):
        for b in range(nz_):
            x0=(a/(nx_-1)*2-1)*4.95+(.09 if b%2 else -.09);z0=(b/(nz_-1)*2-1)*1.42
            if (abs(x0)/5.2)**4+(abs(z0)/1.62)**4>1.:continue
            n=int(62+r.integers(0,22));q=r.random(n)*6.283;w=np.sqrt(r.random(n))*.155;dx,dz=np.cos(q)*w,np.sin(q)*w;tl=r.normal(size=2)*.045;ln=2.03-abs(r.normal())*.045-np.abs(r.normal(size=n))*.085;st=(r.random(n)<.016)*r.normal(size=n)*.30;sx=(x0*.030+tl[0])+dx*1.05+r.normal(size=n)*.045+st*.5;szz=(z0*.115+tl[1])+dz*1.05+r.normal(size=n)*.045+st;bx,bz=r.normal(size=(2,n))*.11;t=np.linspace(0,1,mt)[None]
            X=x0+dx[:,None]+(sx[:,None]*t+bx[:,None]*t*t)*1.;Zq=z0+dz[:,None]+(szz[:,None]*t+bz[:,None]*t*t);Yq=2.03-ln[:,None]*t*(1-.045*t*(sx**2+szz**2)[:,None]*4);Yq=np.maximum(Yq,.012+.02*r.random((n,1)));P_.append(np.stack([X,Yq,Zq],-1));Rn.append(r.random(n)*.75+r.random()*.25)
    P_=np.concatenate(P_);Rn=np.concatenate(Rn);n=len(P_);hc=bpy.data.hair_curves.new('hair');hc.add_curves([mt]*n);w=put_(P_.reshape(-1,3));hc.position_data.foreach_set('vector',np.stack([w[:,0],-w[:,2],w[:,1]],1).astype(np.float32).ravel());hc.attributes.new('radius','FLOAT','POINT').data.foreach_set('value',(np.linspace(1,.62,mt)[None]*(.0098*(.8+.4*Rn))[:,None]).astype(np.float32).ravel());hc.attributes.new('rnd','FLOAT','CURVE').data.foreach_set('value',Rn.astype(np.float32))
    m=M('hair');rn=m.at('rnd');ic=E(m,m.t.nodes.new('ShaderNodeHairInfo').outputs['Intercept']);h=m.t.nodes.new('ShaderNodeBsdfHairPrincipled');h.model='CHIANG';h.parametrization='COLOR';cl=m.mix(rn.ss(.55,1.),m.mix(rn,(.030,.018,.012),(.085,.050,.030)),(.225,.140,.082));cl=m.mix(ic.ss(.62,1.)*.38,cl,(.25,.165,.105));m.put(h.inputs['Color'],cl);h.inputs['Roughness'].default_value=.34;h.inputs['Radial Roughness'].default_value=.5;m.put(h.inputs['Random'],rn);m.t.links.new(h.outputs[0],m.t.nodes['Material Output'].inputs[0]);hc.materials.append(m.m);co.objects.link(bpy.data.objects.new('hair',hc));print('hairs',n,flush=True)
if view in 'd':brush((-10.4,0,9.2),(.97,0,-.24))
if view=='m':brush((8.0,0,10.9),(.70,0,-.71))
def crumbs(at,n,sx,sz,seed):
    r=np.random.default_rng(seed);a=np.linspace(0,np.pi,5);z=np.linspace(0,2*np.pi,8)[:-1];Ps,Fs=[],[];k=0
    for _ in range(n):
        e=min(.034,.010+.007*r.pareto(1.6));A,Z_=np.meshgrid(a,z,indexing='ij');U=np.stack([np.sin(A)*np.cos(Z_),np.cos(A)*.6,np.sin(A)*np.sin(Z_)],-1)*(1+.25*r.normal(size=A.shape))[...,None]*e;U[0]=U[0].mean(0);U[-1]=U[-1].mean(0);U[...,1]-=U[...,1].min();q=np.array(at)+[r.normal()*sx,0,r.normal()*sz];Ps.append((U+q).reshape(-1,3));I=np.arange(28).reshape(4,7);I=np.r_[I,I[-1:]+7];Fs.append(np.stack([I[:-1],np.roll(I,-1,1)[:-1],np.roll(I,-1,1)[1:],I[1:]],-1).reshape(-1,4)+k);k+=35
    mesh('crumbs',np.concatenate(Ps),np.concatenate(Fs),plain('crumb',Base_Color=(.165,.115,.078),Roughness=.95))
if view=='d':crumbs((-9.4,0,10.9),60,2.6,.75,2)
if view=='m':crumbs((8.6,0,11.9),50,2.4,.55,2)
# ---------------------------------------------------------------- ground and wall in one piece of paper
dirc=np.array([math.sin(az),0,math.cos(az)]);rt=np.array([math.cos(az),0,-math.sin(az)]);Q=[];q0=[(-160.,0.),(75.,0.)]+[(75+95*math.sin(a),95*(1-math.cos(a))) for a in np.linspace(.03,math.pi/2,40)]+[(170.,520.)]
for b,h in q0:
    for s in(-700.,700.):Q.append(-dirc*b+rt*s+np.array([0,h,0]))
Q=np.array(Q);k=len(q0);I=np.arange(k-1)*2;pap=mesh('paper',Q,np.stack([I,I+1,I+3,I+2],1),(m:=M('paper')));n1,n2,n3=m.noise(m.P,.018,3.),m.noise(m.P,.7,4.,.6),m.noise(m.P,9.,4.,.7);m.set(Base_Color=m.mix(m.n('LightPath','Is Glossy Ray')*.72,m.mix(n1,(.306,.315,.320),(.330,.339,.343)),(.030,.028,.027)),Roughness=.70+n2*.12,Normal=m.bump(n3*.010+n2*.012),Specular_IOR_Level=.22)
# ---------------------------------------------------------------- the window, a dim room
S.world=wd=bpy.data.worlds.new('room');wd.use_nodes=True;L=dict(p=[96,104,62],size=[84,150],e=4.6e5,room=.15,fill=5e3,back=2.6e4,far=1.25e6);L.update(OPT.get('L',{}))
def area(name,p,to,w,h,e,c=(1,1,1),only=None,pane=False):
    l=bpy.data.lights.new(name,'AREA');l.shape='RECTANGLE';l.size=w;l.size_y=h;l.energy=e;l.color=c;o=bpy.data.objects.new(name,l);co.objects.link(o);o.location=B(p);o.rotation_euler=(B(to)-B(p)).to_track_quat('-Z','Y').to_euler()
    if only:g=bpy.data.collections.new(name);[g.objects.link(x) for x in only];o.light_linking.receiver_collection=g
    if pane:   # bars across the window, brighter towards the top
        l.use_nodes=True;t=l.node_tree;N=t.nodes.new;K=t.links.new;g=N('ShaderNodeNewGeometry');s=N('ShaderNodeSeparateXYZ');K(g.outputs['Parametric'],s.inputs[0])
        def mt(op,*a):
            n=N('ShaderNodeMath');n.operation=op
            for i,v in enumerate(a):
                if isinstance(v,(int,float)):n.inputs[i].default_value=v
                else:K(v,n.inputs[i])
            return n.outputs[0]
        def bars(o,k):
            f=mt('ABSOLUTE',mt('SUBTRACT',mt('FRACT',mt('MULTIPLY',o,k)),.5));r=N('ShaderNodeMapRange');r.interpolation_type='SMOOTHSTEP';K(f,r.inputs[0])
            for i,v in enumerate((.445,.480,1.,.04)):r.inputs[i+1].default_value=v
            return r.outputs[0]
        K(mt('MULTIPLY',mt('MULTIPLY',bars(s.outputs[0],2.),bars(s.outputs[1],3.)),mt('MULTIPLY_ADD',s.outputs[1],.7,.75)),t.nodes['Emission'].inputs['Strength'])
    return o
AL=.80;dirc,rt=np.array([math.sin(AL),0,math.cos(AL)]),np.array([math.cos(AL),0,-math.sin(AL)]);lf=-rt;c0=np.array([1.,0,0]);pos=lambda p:c0+lf*p[0]+np.array([0,1.,0])*p[1]+dirc*p[2]
area('window',pos(L['p']),(1,7,0),*L['size'],L['e'],(1.,.945,.875),pane=True)
area('fill',pos((-105,46,46)),(1,8,0),120,90,L['fill'],(1.,.985,.96))
area('back',pos((-46,64,-74)),(0,12,0),60,40,L['back'],(.97,.985,1.))
far=area('far',lf*60-dirc*60+np.array([0,270.,0]),lf*60-dirc*135+np.array([0,10.,0]),980,190,L['far'],(.96,.98,1.),only=[pap])
bg=wd.node_tree.nodes['Background'];bg.inputs[0].default_value=(.90,.92,.94,1);bg.inputs[1].default_value=L['room']
# ---------------------------------------------------------------- camera and render
T=np.array(T,float);pos_=T+dist*np.array([math.sin(az)*math.cos(el),math.sin(el),math.cos(az)*math.cos(el)]);c=bpy.data.cameras.new('c');o=bpy.data.objects.new('c',c);co.objects.link(o);S.camera=o;o.location=B(pos_);o.rotation_euler=(B(T)-B(pos_)).to_track_quat('-Z','Y').to_euler()
c.sensor_fit='VERTICAL';c.sensor_height=24;c.lens=12/math.tan(math.radians(14));c.shift_x=-ox*W/H;c.shift_y=oy;c.clip_end=5000;c.clip_start=.5
foc=np.array(dict(d=(7.,6.,4.),m=(6.,6.,4.),k=(9.,4.6,3.2),n=(9.2,4.6,3.6),r=(4.,6.,4.))[view]);c.dof.use_dof=False;c.dof.focus_distance=float((pos_-foc)@((pos_-T)/dist));c.dof.aperture_fstop=dict(d=.62,m=.60,k=.75,n=.95,r=.6)[view]
S.render.engine='CYCLES';P=bpy.context.preferences.addons['cycles'].preferences;P.compute_device_type='OPTIX';P.get_devices();[setattr(d_,'use',d_.type=='OPTIX') for d_ in P.devices];C=S.cycles;C.device='GPU';C.samples=int(spp);C.use_adaptive_sampling=True;C.adaptive_threshold=.015;C.use_denoising=True;C.denoiser='OPENIMAGEDENOISE';C.denoising_use_gpu=True;C.max_bounces=6;C.diffuse_bounces=3;C.glossy_bounces=3;C.sample_clamp_indirect=6;S.cycles_curves.shape='RIBBONS'
CUT=bool(os.environ.get('CUT'))   # only the boot, on nothing, to compare with the page
if CUT:S.render.film_transparent=True;pap.visible_camera=False
f_=S.render.image_settings;f_.color_mode='RGBA' if CUT else 'RGB';f_.file_format='OPEN_EXR';f_.color_depth='16';f_.exr_codec='ZIP';S.view_settings.view_transform='Standard';S.render.resolution_x,S.render.resolution_y=W,H;S.render.resolution_percentage=round(sc*100);S.render.filepath=out+'.exr';t1=time.time();print(f'ready {t1-T0:.0f}s',flush=True);bpy.ops.render.render(write_still=True);print(f'render {time.time()-t1:.0f}s',flush=True)
im=bpy.data.images.load(out+'.exr');im.colorspace_settings.name='Non-Color';a=np.empty(im.size[0]*im.size[1]*4,np.float32);im.pixels.foreach_get(a);np.save(out+'.npy',a.reshape(im.size[1],im.size[0],4)[::-1,:,:4 if CUT else 3].astype(np.float16))
