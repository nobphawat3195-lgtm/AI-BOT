# Render:  pip install bpy ; python3 scene.py w=1120 spp=20 out=f/     (skips frames already in f/; preview: frames=8,80 w=768 spp=14 mb=0)
# Encode:  ffmpeg -framerate 24 -i f/%04d.png -vf scale=1280:720:flags=lanczos -c:v libx264 -preset veryslow -tune film -crf 23 -pix_fmt yuv420p -movflags +faststart -an auto1-wheel3d.mp4
#          the same with scale=854:480 -crf 26 for auto1-wheel3d-sm.mp4
# AUTO 1 workshop close-up: a gloved mechanic runs an impact wrench round five wheel nuts. All geometry is built here.
import bpy, bmesh, math, random, sys
from mathutils import Vector, Matrix, Euler
A=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
OPT=dict(a.split('=') for a in A if '=' in a)
W=int(OPT.get('w',960)); H=W*9//16; SPP=int(OPT.get('spp',48)); FPS=24; N=120
random.seed(4); pi=math.pi
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; col=S.collection
def link(o,p=None):
    col.objects.link(o)
    if p: o.parent=p
    return o
def mat(name,color,metal=0,rough=.5,coat=0,bump=0,bscale=200,emit=0,var=0,vscale=6,sheen=0,aniso=0,sss=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; L=nt.links
    I=b.inputs; I['Base Color'].default_value=(*color,1); I['Metallic'].default_value=metal; I['Roughness'].default_value=rough
    I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.05; I['Sheen Weight'].default_value=sheen; I['Anisotropic'].default_value=aniso
    if emit: I['Emission Color'].default_value=(*color,1); I['Emission Strength'].default_value=emit
    tc=nt.nodes.new('ShaderNodeTexCoord')
    if bump:
        n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=bscale; n.inputs['Detail'].default_value=6; L.new(tc.outputs['Object'],n.inputs['Vector'])
        bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.002; L.new(n.outputs['Fac'],bp.inputs['Height']); L.new(bp.outputs['Normal'],I['Normal'])
    if var:   # dirt / wear: roughness and colour are never perfectly even
        n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=vscale; n.inputs['Detail'].default_value=8; L.new(tc.outputs['Object'],n.inputs['Vector'])
        r=nt.nodes.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value=.3; r.inputs['From Max'].default_value=.7; r.inputs['To Min'].default_value=max(0,rough-var); r.inputs['To Max'].default_value=min(1,rough+var)
        L.new(n.outputs['Fac'],r.inputs['Value']); L.new(r.outputs['Result'],I['Roughness'])
        mx=nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type='MULTIPLY'; mx.inputs['Fac'].default_value=.35; mx.inputs['Color1'].default_value=(*color,1); L.new(n.outputs['Fac'],mx.inputs['Color2']); L.new(mx.outputs['Color'],I['Base Color'])
    return m
M=dict(
 paint=mat('paint',(.012,.035,.12),.55,.32,1,0),
 rubber=mat('rubber',(.018,.018,.019),0,.72,0,.25,260,var=.12,vscale=9),
 alloy=mat('alloy',(.62,.64,.67),1,.27,.4,.03,900,var=.08,vscale=12),
 alloyd=mat('alloyd',(.10,.105,.115),1,.38,.2,0,var=.08),
 steel=mat('steel',(.55,.55,.56),1,.24,0,.05,500,var=.1,vscale=30),
 disc=mat('disc',(.47,.46,.45),1,.28,0,.06,400,var=.1,vscale=20,aniso=.7),
 dark=mat('dark',(.015,.016,.018),0,.6,0,.15,300),
 toolb=mat('toolb',(.018,.019,.021),0,.62,0,.3,700,var=.1,vscale=25),
 yellow=mat('yellow',(.83,.50,.012),0,.38,.25,.08,600,var=.1,vscale=18),
 red=mat('red',(.42,.012,.012),.2,.3,.8),
 glove=mat('glove',(.012,.013,.015),0,.56,0,.22,220,var=.08,vscale=40),
 cloth=mat('cloth',(.016,.030,.075),0,.86,0,.6,900,sheen=.08,var=.05,vscale=14),
 floor=mat('floor',(.17,.18,.19),0,.16,.4,.02,40,var=.09,vscale=1.6),
 wall=mat('wall',(.30,.32,.35),0,.7,0,.1,30,var=.1,vscale=1),
 blue=mat('blue',(.012,.075,.36),.1,.35,.4,0,var=.1),
 led=mat('led',(.86,.93,1),0,.5,emit=26),
 warm=mat('warm',(1,.72,.38),0,.5,emit=9),
 glass=mat('glass',(.02,.025,.03),0,.04,1),
 silver=mat('silver',(.42,.44,.47),.8,.3,1),
)
def obj(name,verts,faces,m,p=None,smooth=True,bevel=0,seg=3,sub=0):
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.validate(); me.update()
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    o=link(bpy.data.objects.new(name,me),p); me.materials.append(M[m])
    return fin(o,smooth,bevel,seg,sub)
def fin(o,smooth=True,bevel=0,seg=3,sub=0):
    if bevel:
        b=o.modifiers.new('b','BEVEL'); b.width=bevel; b.segments=seg; b.limit_method='ANGLE'; b.angle_limit=math.radians(35); b.harden_normals=False
    if sub:
        s=o.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=sub
    if smooth:
        for f in o.data.polygons: f.use_smooth=True
    return o
def lathe(name,prof,m,n=128,p=None,bevel=0,closed=False):
    """prof: (r,y) — turned round the Y axis"""
    v=[];f=[];k=len(prof)
    for i in range(n):
        a=2*pi*i/n
        for r,y in prof: v.append((r*math.cos(a),y,r*math.sin(a)))
    for i in range(n):
        j=(i+1)%n
        for q in range(k if closed else k-1):
            s=(q+1)%k; f.append((i*k+q,j*k+q,j*k+s,i*k+s))
    return obj(name,v,f,m,p,True,bevel)
def box(name,c,d,m,p=None,bevel=.004,rot=None,seg=3):
    x,y,z=[q/2 for q in d]
    o=obj(name,[(sx*x,sy*y,sz*z) for sx in(-1,1) for sy in(-1,1) for sz in(-1,1)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,p,True,bevel,seg)
    o.location=c
    if rot:o.rotation_euler=rot
    return o
def smooth_angle(o,deg=35):
    try:
        o.data.set_sharp_from_angle(angle=math.radians(deg))
    except Exception: pass

# ───────── wheel (axis = Y, outside faces the camera at -Y)
wheel=link(bpy.data.objects.new('wheel',None))
R=.335
t=[(.232,-.098),(.236,-.108),(.250,-.116),(.275,-.119),(.300,-.114),(.318,-.104),(.328,-.092),(.334,-.075)]
for gy in(-.052,0,.052): t+=[(.336,gy-.006),(.327,gy-.004),(.327,gy+.004),(.336,gy+.006)]
t+=[(.334,.075),(.328,.092),(.318,.104),(.300,.114),(.250,.116),(.232,.098)]
tire=lathe('tire',t,'rubber',160,wheel); smooth_angle(tire,28)
for r,w in((.262,.0016),(.306,.0016),(.246,.0012)):       # moulded rings on the sidewall
    y=-.1185 if r==.262 else -.1125 if r==.306 else -.1142
    lathe('ring',[(r-w,y),(r-w,y-.0018),(r+w,y-.0018),(r+w,y)],'rubber',128,wheel)
for i in range(72):                                          # tread blocks' shoulder cuts
    a=2*pi*i/72
    b=box('cut',(math.cos(a)*.3262,-.0905,math.sin(a)*.3262),(.016,.024,.0030),'dark',wheel,0); b.rotation_euler=(0,-a,0)
rim=[(.236,-.100),(.236,-.110),(.231,-.113),(.226,-.108),(.222,-.092),(.214,-.080),(.208,-.05),(.204,.02),(.212,.07),(.232,.098)]
smooth_angle(lathe('rim',rim,'alloy',160,wheel),30)
# five twin spokes, dished from the hub out to the lip
for i in range(5):
    for side in(-1,1):
        v=[];f=[]; ST=12
        for q in range(ST+1):
            u=q/ST; r=.050+u*.176; off=side*(.0205+.034*u**1.15)
            wid=.0168-.0045*math.sin(u*pi); y=-.066-.032*math.sin(min(1,u*1.05)*pi/2)+ .002*u; th=.026-.010*u
            for dx,dy in((-wid,.004),(-wid*.62,-.0035),(wid*.62,-.0035),(wid,.004),(wid*.8,th),(-wid*.8,th)): v.append((off+dx,y+dy,r))
        for q in range(ST):
            for k in range(6): f.append((q*6+k,q*6+(k+1)%6,q*6+6+(k+1)%6,q*6+6+k))
        f+= [tuple(range(6)),tuple(range(ST*6,ST*6+6))]
        o=obj('spoke',v,f,'alloy',wheel,True,.0014,2); smooth_angle(o,50); o.rotation_euler=(0,2*pi*i/5,0)
hub=lathe('hub',[(.0,-.076),(.026,-.076),(.030,-.073),(.031,-.066),(.036,-.0655),(.072,-.068),(.080,-.064),(.084,-.045),(.084,-.02)],'alloy',96,wheel); smooth_angle(hub,30)
lathe('cap',[(0,-.0805),(.020,-.0800),(.0245,-.078),(.0255,-.074)],'yellow',64,wheel)
NUTS=[]
def hexagon(name,r,y0,y1,m,p,ch=.0015):
    v=[];f=[]
    for y,rr in((y1,r),(y0+ch,r),(y0,r*.9)):
        for k in range(6): a=pi/3*k; v.append((rr*math.cos(a),y,rr*math.sin(a)))
    for q in range(2):
        for k in range(6): f.append((q*6+k,q*6+(k+1)%6,q*6+6+(k+1)%6,q*6+6+k))
    f.append(tuple(range(12,18))); return obj(name,v,f,m,p,False,.0006,2)
for i in range(5):
    a=2*pi*(i+.5)/5+pi/2; x,z=.0572*math.cos(a),.0572*math.sin(a); NUTS.append((x,z))
    e=link(bpy.data.objects.new('ne',None),wheel); e.location=(x,0,z)
    lathe('well',[(.0165,-.0685),(.0150,-.0665),(.0145,-.056),(0,-.056)],'alloyd',40,e)
    hexagon('nut',.0106,-.079,-.056,'steel',e)
# brake seen through the spokes
smooth_angle(lathe('disc',[(.07,-.022),(.072,-.012),(.165,-.012),(.1665,-.010),(.1665,.012),(.165,.014),(.07,.014)],'disc',128,wheel),30)
for i in range(60):
    a=2*pi*i/60+(.10*(i%3)); r=.10+.018*(i%3)
    c=lathe('hole',[(0,-.0126),(.0032,-.0126)],'dark',12,wheel); c.location=(r*math.cos(a),0,r*math.sin(a))
v=[];f=[]
for q in range(13):
    a=math.radians(-28+56*q/12)
    for r,y in((.115,-.036),(.178,-.036),(.186,-.026),(.186,.03),(.115,.03)): v.append((r*math.cos(a),y,r*math.sin(a)))
for q in range(12):
    for k in range(5): f.append((q*5+k,q*5+(k+1)%5,q*5+5+(k+1)%5,q*5+5+k))
f+=[tuple(range(5)),tuple(range(60,65))]
cal=obj('caliper',v,f,'red',None,True,.005,3); cal.rotation_euler=(0,math.radians(-28),0); smooth_angle(cal,40)

# ───────── car corner: a wing with a rolled arch
AR=.392
def skin(x,z):   # body side (y) with a shoulder line
    return -.128 -.035*math.exp(-((z-.52)/.11)**2) + .22*max(0,z-.55)**1.4 + .05*max(0,-z-.05) + 6*max(0,-x-.43)**1.8
v=[];f=[];na=72;nr=16
for i in range(na+1):
    a=math.radians(-24+228*i/na); c,s_=math.cos(a),math.sin(a)
    for j in range(nr+1):
        u=(j/nr)**1.5; far=min((1.5 if c>0 else .60)/max(1e-3,abs(c)), .82/max(1e-3,s_) if s_>0 else 9, .24/max(1e-3,-s_) if s_<0 else 9); r=AR+(far-AR)*u if far>AR else AR+.001*j
        x,z=r*c,r*s_; lip=.012*math.exp(-((r-AR)/.02)**2); v.append((x,skin(x,z)-lip,z))
for i in range(na):
    for j in range(nr): f.append((i*(nr+1)+j,i*(nr+1)+j+1,(i+1)*(nr+1)+j+1,(i+1)*(nr+1)+j))
wing=obj('wing',v,f,'paint'); so=wing.modifiers.new('so','SOLIDIFY'); so.thickness=.012; so.offset=1; wing.modifiers.new('ss','SUBSURF').render_levels=1
def patch(name,x0,x1,zlo,zhi,m,off,n=24,k=6):      # a panel lying on the body side
    v=[];f=[]
    for i in range(n+1):
        x=x0+(x1-x0)*i/n
        for j in range(k+1): z=zlo(x)+(zhi(x)-zlo(x))*j/k; v.append((x,skin(x,z)-off,z))
    for i in range(n):
        for j in range(k): f.append((i*(k+1)+j,(i+1)*(k+1)+j,(i+1)*(k+1)+j+1,i*(k+1)+j+1))
    return obj(name,v,f,m)
patch('lamp',-.595,-.33,lambda x:.345+.10*(x+.60),lambda x:.455-.30*max(0,x+.52),'glass',.017)
patch('drl',-.590,-.35,lambda x:.350+.10*(x+.60),lambda x:.359+.10*(x+.60),'led',.021,24,1)
patch('drl2',-.590,-.565,lambda x:.350+.10*(x+.60),lambda x:.450,'led',.021,4,4)
patch('seam',-.45,-.335,lambda x:.262-.2*(x+.45),lambda x:.266-.2*(x+.45),'dark',.016,12,1)       # bumper / wing joint
patch('crease',.40,1.45,lambda x:.300+.02*x,lambda x:.303+.02*x,'dark',.0135,20,1)
lathe('liner',[(AR+.004,-.10),(AR+.01,.25),(.2,.26)],'dark',96)
box('gap',(.66,-.142,.38),(.004,.05,.62),'dark',None,0)                         # door shut line
box('sill',(.95,-.105,-.20),(1.1,.09,.10),'dark',None,.02)
# strut + coil behind
lathe('strut',[(0,0),(.026,0),(.026,.24),(0,.24)],'dark',40).location=(-.10,.10,.16)
v=[];f=[];turn=5;st=36*turn
for i in range(st+1):
    a=2*pi*i/36; c=Vector((.062*math.cos(a),.062*math.sin(a),.12+.26*i/st)); d=Vector((math.cos(a),math.sin(a),0))
    for k in range(10):
        b=2*pi*k/10; q=c+d*(.0075*math.cos(b))+Vector((0,0,.0075*math.sin(b))); v.append(tuple(q))
for i in range(st):
    for k in range(10): f.append((i*10+k,i*10+(k+1)%10,(i+1)*10+(k+1)%10,(i+1)*10+k))
obj('coil',v,f,'yellow').location=(-.02,.14,0)

# ───────── impact wrench, nose towards +Y, origin at the socket mouth
rig=link(bpy.data.objects.new('rig',None)); tool=link(bpy.data.objects.new('tool',None),rig)
sock=link(bpy.data.objects.new('sock',None),tool)
smooth_angle(lathe('socket',[(.0115,.0),(.0148,.0),(.0152,-.002),(.0152,-.034),(.0135,-.037),(.0135,-.050),(.0,-.050)],'steel',48,sock),30)
for k in range(3): box('mark',(0,0,0),(.0312,.004,.0022),'dark',sock,0,(0,pi/3*k,0)).location=(0,-.028,0)
smooth_angle(lathe('anvil',[(0,-.046),(.0095,-.046),(.0095,-.060),(.019,-.062),(.027,-.070),(.034,-.090),(.0365,-.112),(.0365,-.118)],'steel',64,tool),25)
smooth_angle(lathe('nose',[(.0375,-.104),(.0385,-.106),(.0385,-.124),(.0365,-.127)],'toolb',64,tool),25)
smooth_angle(lathe('body',[(.035,-.118),(.0368,-.126),(.0372,-.170),(.0362,-.206),(.0335,-.222),(.025,-.231),(0,-.234)],'yellow',72,tool),30)
lathe('rear',[(.0350,-.212),(.0362,-.214),(.0345,-.226),(.026,-.236),(0,-.239)],'toolb',72,tool); smooth_angle(lathe('band',[(.0374,-.176),(.0388,-.178),(.0388,-.204),(.0372,-.207)],'toolb',72,tool),25)
for k in range(9): box('vent',(math.cos(k*.22-.9)*.0375,-.191,math.sin(k*.22-.9)*.0375),(.004,.018,.0032),'dark',tool,.0008,(0,-(k*.22-.9),0))
g=Vector((0,-.168,-.030)); gd=Vector((0,-.20,-1)).normalized()       # grip line
v=[];f=[];ST=9
for q in range(ST+1):
    u=q/ST; c=g+gd*(.118*u); a_,b_=.0165+.0015*math.cos(u*6),.0215+.003*(1-u)+.0015*math.cos(u*9)
    for k in range(20):
        an=2*pi*k/20; v.append((a_*math.cos(an),c.y+b_*math.sin(an),c.z))
for q in range(ST):
    for k in range(20): f.append((q*20+k,q*20+(k+1)%20,(q+1)*20+(k+1)%20,(q+1)*20+k))
f+=[tuple(range(20)),tuple(range(ST*20,ST*20+20))]
obj('grip',v,f,'toolb',tool)
box('trig',(0,-.142,-.052),(.012,.012,.026),'yellow',tool,.004)
bt=g+gd*.128
box('foot',(0,bt.y+.004,bt.z+.004),(.056,.082,.020),'toolb',tool,.007)
box('batt',(0,bt.y+.004,bt.z-.026),(.062,.096,.040),'toolb',tool,.009); box('batl',(0,bt.y+.004,bt.z-.024),(.0632,.060,.013),'yellow',tool,.002)

# ───────── gloved right hand round the grip + sleeve, fused into one skin
def capsules(name,segs,m,p,vox=.0026,sm=8):
    """segs: list of point lists [(co,r),...]; spheres are swept along them, then voxel-remeshed into one surface"""
    bm=bmesh.new()
    for s in segs:
        for (a,ra),(b,rb) in zip(s,s[1:]):
            a,b=Vector(a),Vector(b); n=max(2,int((b-a).length/(min(ra,rb)*.35)))
            for i in range(n+1):
                u=i/n; bmesh.ops.create_icosphere(bm,subdivisions=2,radius=ra+(rb-ra)*u,matrix=Matrix.Translation(a.lerp(b,u)))
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o=link(bpy.data.objects.new(name,me),p); me.materials.append(M[m])
    r=o.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=vox; r.use_smooth_shade=True
    s=o.modifiers.new('sm','SMOOTH'); s.factor=.5; s.iterations=sm
    return o
gp=lambda u:g+gd*(.118*u)
segs=[]
# palm sits behind the grip (towards the camera, -Y) on the right; fingers wrap round the front (+Y) to the left side
for i,(u,ln) in enumerate(((.20,1.0),(.40,1.05),(.60,1.0),(.79,.86))):
    c=gp(u); r=.0098-.0006*i
    if i==0:  # index finger lies along the trigger
        pts=[((.034,c.y-.020,c.z+.004),r+.0014),((.032,c.y+.016,c.z+.008),r+.0008),((.016,c.y+.040,c.z+.008),r),((-.008,c.y+.036,c.z+.006),r-.0008)]
    else:
        pts=[((.034,c.y-.020,c.z),r+.0014),((.031,c.y+.016,c.z+.001),r+.0009),((.010,c.y+.034*ln,c.z+.001),r+.0002),((-.019,c.y+.025*ln,c.z),r),((-.0285,c.y+.002,c.z-.001),r-.0008)]
    segs.append(pts)
c0,c1=gp(.12),gp(.85)
segs+=[[((.030,c0.y-.026,c0.z),.0165),((.030,c1.y-.024,c1.z),.0150)],[((.016,c0.y-.036,c0.z-.004),.0165),((.018,c1.y-.034,c1.z),.0160)],
       [((.026,c0.y-.034,c0.z+.004),.0175),((.024,c1.y-.040,c1.z+.02),.0185)]]
segs.append([((.012,c0.y-.040,c0.z-.012),.0160),((-.014,c0.y-.034,c0.z+.010),.0132),((-.027,c0.y-.010,c0.z+.014),.0112),((-.029,c0.y+.018,c0.z+.012),.0098)])  # thumb
wr=Vector((.040,c1.y-.085,c1.z+.012)); el=Vector((.215,-.555,-.255)); sh_=Vector((.62,-.78,.06))
segs.append([((.024,c0.y-.045,(c0.z+c1.z)/2),.0265),(tuple(wr),.0255)])
segs.append([(tuple(wr),.0255),(tuple(wr.lerp(el,.16)),.0290)])
hand=capsules('hand',segs,'glove',tool,.0021,7)
tx=bpy.data.textures.new('wr','CLOUDS'); tx.noise_scale=.012; d=hand.modifiers.new('d','DISPLACE'); d.texture=tx; d.strength=.0022; d.mid_level=.5
cu=lathe('cuffroll',[(.0275,0),(.0300,.002),(.0312,.005),(.0300,.008),(.0280,.010)],'glove',48,tool); cu.location=wr.lerp(el,.15); cu.rotation_mode='QUATERNION'; cu.rotation_quaternion=Vector((0,1,0)).rotation_difference(el-wr)
# sleeve: rings along wrist → elbow → shoulder, with folds that bunch at the cuff and in the elbow
P0=wr.lerp(el,.17); 
def path(u):    # rounded corner at the elbow
    if u<.40: return P0.lerp(el,u/.40*.80)
    if u>.62: return el.lerp(sh_,.16+(u-.62)/.38*.84)
    t=(u-.40)/.22; a_=P0.lerp(el,.80); c_=el.lerp(sh_,.16); return a_*(1-t)**2+el*2*t*(1-t)+c_*t*t
v=[];f=[]; SR=170;SK=64; up=Vector((.2,.9,.1)).normalized(); prev=None
for q in range(SR+1):
    u=q/SR; c=path(u); ax=(path(min(1,u+.01))-path(max(0,u-.01))).normalized()
    sx=ax.cross(up).normalized(); sy=sx.cross(ax)
    r0=.0365+.020*min(1,u/.4)+.026*max(0,u-.4); inner=(sh_-el).normalized()-(el-P0).normalized()*-1
    elb=math.exp(-((u-.50)/.10)**2); cuf=math.exp(-u/.10)
    for k in range(SK):
        an=2*pi*k/SK; dr=sx*math.cos(an)+sy*math.sin(an); ins=max(0,dr.z)      # folds are deepest inside the bend (upper side)
        fold=.0040*cuf*math.sin(u*150+1.6*math.sin(an+u*3))+.0085*elb*ins*math.sin(u*120+math.sin(an*2))+.0030*math.sin(u*44+an*2)+.0020*math.sin(u*71-an*3+1)
        v.append(tuple(c+dr*(r0+fold-(.004 if q<3 else 0))))
for q in range(SR):
    for k in range(SK): f.append((q*SK+k,q*SK+(k+1)%SK,(q+1)*SK+(k+1)%SK,(q+1)*SK+k))
sl=obj('sleeve',v,f,'cloth',tool,True,0,3,1); so=sl.modifiers.new('so','SOLIDIFY'); so.thickness=.0022; so.offset=-1
tx2=bpy.data.textures.new('cl','CLOUDS'); tx2.noise_scale=.045; d=sl.modifiers.new('d','DISPLACE'); d.texture=tx2; d.strength=.007
for uu in(.13,.155):     # stitched cuff band
    pass

# ───────── the workshop behind (soft in the lens)
fl=box('floor',(0,4,-1.05),(26,26,.02),'floor',None,0)
box('wall',(0,9.5,1.6),(26,.1,6),'wall',None,0); box('stripe',(0,9.43,1.15),(26,.02,.42),'blue',None,0); box('stripe2',(0,9.42,.88),(26,.02,.07),'yellow',None,0)
for x,y in((-3.9,5.2),(-1.55,5.2),(2.9,6.0),(-6.2,7.6)):
    box('post',(x,y,.65),(.26,.30,3.4),'blue',None,.02); box('arm',(x+.5,y-.25,.18),(1.0,.12,.10),'dark',None,.01); box('base',(x,y,-1.0),(.6,.7,.06),'blue',None,.01)
def bgcar(x,y,z,m):   # a plain saloon shape, only ever seen out of focus
    pr=[(-2.15,.10),(-2.2,.38),(-2.05,.62),(-1.25,.72),(-.72,1.12),(.55,1.16),(1.25,.78),(1.95,.70),(2.12,.42),(2.1,.12)]
    v=[(a,yy,b) for yy in(-.85,.85) for a,b in pr]; n=len(pr); f=[tuple(range(n)),tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    o=obj('bgcar',v,f,m,None,True,.10,4); o.location=(x,y,z)
    w=[(-1.12,.80),(-.68,1.08),(.50,1.11),(1.05,.80)]; o2=obj('win',[(a,-.862,b) for a,b in w],[(0,1,2,3)],'glass',None,False); o2.location=(x,y,z)
    for wx in(-1.38,1.32):
        lathe('w',[(0,-.12),(.20,-.12),(.21,-.10),(.32,-.10),(.33,.1),(0,.1)],'dark',40).location=(x+wx,y-.78,z+.12); lathe('w2',[(0,-.13),(.19,-.13)],'alloyd',40).location=(x+wx,y-.78,z+.12)
bgcar(-2.7,5.6,.42,'silver'); bgcar(4.4,7.2,-.80,'paint')
for i in range(3): box('cab',(-5.6+i*.75,8.9,-.45),(.70,.5,1.15),'red' if i==1 else 'blue',None,.02)
for i in range(4):
    for k in range(3): lathe('tyr',[(.18,-.1),(.32,-.1),(.34,0),(.32,.1),(.18,.1)],'dark',32,None).location=(5.8+k*.05+.72*(i%2),8.8,-.70+.0*k+.70*(i//2))
for x in(-4.2,-1.6,1.0,3.6):
    for y in(2.2,5.4,8.0): box('led',(x,y,3.05),(.10,1.7,.04),'led',None,0)
box('door',(-7.6,9.3,.9),(2.8,.05,3.6),'warm',None,0)
def area(name,loc,to,size,power,color,sy=None):
    l=bpy.data.lights.new(name,'AREA'); l.energy=power; l.size=size; l.color=color
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    o=link(bpy.data.objects.new(name,l)); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
area('key',(-1.5,-1.3,1.8),(0,0,0),.45,34,(.90,.95,1),1.5)
area('rim',(1.5,-.55,1.1),(0,-.15,0),.3,24,(.55,.74,1),1.2)
area('kick',(.5,-1.5,-1.0),(0,-.1,-.05),.8,6,(1,.74,.45))
area('strip',(-1.6,-1.1,.75),(-.45,-.1,.2),.06,9,(.80,.90,1),1.6)
area('spark',(.0,-.35,.02),(0,0,0),.05,.5,(1,.95,.85))
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.05,.065,.09,1); w.node_tree.nodes['Background'].inputs[1].default_value=.55

# ───────── motion: 5 nuts in star order, 1.2 s each, ends where it starts
ORDER=[0,2,4,1,3]
def ease(u): u=max(0,min(1,u)); return u*u*u*(u*(6*u-15)+10)
SEAT=-.0585; per=N/5
def pose(fr):
    k=int(fr//per)%5; t=(fr%per)/per
    a=NUTS[ORDER[k]]; b=NUTS[ORDER[(k+1)%5]]
    if t<.50: x,z=a; out=0; run=ease(min(1,t/.06))*(1-ease((t-.44)/.06))            # seated, hammering
    else:
        u=ease((t-.56)/.36); x=a[0]+(b[0]-a[0])*u; z=a[1]+(b[1]-a[1])*u; out=(ease((t-.50)/.12)-ease((t-.86)/.13))*.034; run=0
    h=fr*2.399
    j=run*.0011; sway=.0016*math.sin(2*pi*fr/N*2)
    loc=(x+j*math.sin(h*7.1)+sway*(out/.034 if out else .15),SEAT-out+run*.0008*math.sin(h*5.3),z+j*math.cos(h*6.3)-.004*math.sin(pi*min(1,max(0,(t-.5)/.45)))*1)
    rot=(run*.010*math.sin(h*4.7)+.030*(out/.034),run*.020*math.sin(h*8.9)-.05*math.sin(pi*t)*(1 if t>.5 else .3),.012*math.sin(2*pi*fr/N)+.035*(out/.034))
    return loc,rot,run
spin=0
for fr in range(N+1):
    loc,rot,run=pose(fr%N)
    rig.location=loc; rig.rotation_euler=rot; rig.keyframe_insert('location',frame=fr+1); rig.keyframe_insert('rotation_euler',frame=fr+1)
    spin+=run*1.9; sock.rotation_euler=(0,-spin,0); sock.keyframe_insert('rotation_euler',frame=fr+1)
    sh=run*.0006; wheel.location=(sh*math.sin(fr*5.1),sh*.6*math.sin(fr*3.7),sh*math.cos(fr*4.3)); wheel.keyframe_insert('location',frame=fr+1)
cd=bpy.data.cameras.new('cam'); cam=link(bpy.data.objects.new('cam',cd)); S.camera=cam
cd.lens=float(OPT.get('lens',44)); cd.sensor_width=36; cd.shift_x=float(OPT.get('shift',-.20)); cd.dof.use_dof=True; cd.dof.aperture_fstop=float(OPT.get('f',2.0)); cd.dof.aperture_blades=8
foc=link(bpy.data.objects.new('foc',None)); foc.location=(0,-.10,.0); cd.dof.focus_object=foc
for fr in range(N+1):      # a slow arc round the work and back: the parallax is what reads as depth
    p=2*pi*fr/N; an=math.radians(-27+10*math.sin(p)); d=1.30+.06*math.cos(p); c=Vector((d*math.sin(an),-d*math.cos(an),.10+.05*math.cos(p)))
    cam.location=c; cam.rotation_euler=(Vector((.0,-.08,.0))-c).to_track_quat('-Z','Y').to_euler(); cam.keyframe_insert('location',frame=fr+1); cam.keyframe_insert('rotation_euler',frame=fr+1)
S.frame_start=1; S.frame_end=N
r=S.render; r.engine='CYCLES'; r.resolution_x=W; r.resolution_y=H; r.fps=FPS; r.use_motion_blur=OPT.get('mb','1')=='1'; r.motion_blur_shutter=.45; r.use_persistent_data=True
c=S.cycles; c.device='CPU'; c.samples=SPP; c.use_adaptive_sampling=True; c.adaptive_threshold=.03; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=6; c.diffuse_bounces=2; c.glossy_bounces=4; c.sample_clamp_indirect=4; c.caustics_reflective=False; c.caustics_refractive=False
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=float(OPT.get('ex',.55))
r.image_settings.file_format='PNG'
import time
if 'frames' in OPT:
    for q in OPT['frames'].split(','):
        S.frame_set(int(q)); r.filepath=f"{OPT.get('out','t')}{int(q):04d}.png"; t0=time.time(); bpy.ops.render.render(write_still=True); print('frame',q,'%.1fs'%(time.time()-t0),flush=True)
else:
    import os
    a,b,stp=int(OPT.get('a',1)),int(OPT.get('b',N)),int(OPT.get('step',1))
    for q in range(a,b+1,stp):
        fp=f"{OPT.get('out','f/')}{q:04d}.png"
        if os.path.exists(fp): continue
        S.frame_set(q); r.filepath=fp; bpy.ops.render.render(write_still=True); print(q,flush=True)
