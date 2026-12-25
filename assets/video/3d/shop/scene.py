# AUTO 1 shop front at dusk: a customer drives in, staff walk out, wai and wave the car into the bay while mechanics work.
# Building and motion are built here; people = MakeHuman CC0, cars = CC BY 4.0 models (see README), textures/props/sky = Poly Haven CC0.  python3 scene.py w=1280 spp=24 a=1 step=2 out=f/   |   frames=1,90 out=t
import bpy, bmesh, math, random, sys, time, os
from mathutils import Vector as V, Matrix, Euler
OPT=dict(a.split('=') for a in sys.argv[1:] if '=' in a)
R0=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,R0); HERE=os.path.join(R0,'..','shop3d'); W=int(OPT.get('w',1280)); H=int(OPT.get('h',W*9//16)); SPP=int(OPT.get('spp',24)); FPS=24; N=254; T00=time.time()
random.seed(7); pi=math.pi; sin,cos=math.sin,math.cos
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
from human import Human,ik as _ik
def link(o,p=None):
    S.collection.objects.link(o)
    if p: o.parent=p
    return o
def empty(n,p=None): return link(bpy.data.objects.new(n,None),p)
def mat(n,c,metal=0,rough=.5,coat=0,emit=0,bump=0,scale=40,alpha=1,var=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; I=b.inputs
    I['Base Color'].default_value=(*c,1); I['Metallic'].default_value=metal; I['Roughness'].default_value=rough; I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.04
    if emit: I['Emission Color'].default_value=(*c,1); I['Emission Strength'].default_value=emit
    if alpha<1: I['Alpha'].default_value=alpha
    if bump or var:
        t=nt.nodes.new('ShaderNodeTexCoord'); x=nt.nodes.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value=scale; x.inputs['Detail'].default_value=6; nt.links.new(t.outputs['Object'],x.inputs['Vector'])
        if bump:
            p=nt.nodes.new('ShaderNodeBump'); p.inputs['Strength'].default_value=bump; p.inputs['Distance'].default_value=.01; nt.links.new(x.outputs['Fac'],p.inputs['Height']); nt.links.new(p.outputs['Normal'],I['Normal'])
        if var:
            x2=nt.nodes.new('ShaderNodeTexNoise'); x2.inputs['Scale'].default_value=.6; x2.inputs['Detail'].default_value=5; nt.links.new(t.outputs['Object'],x2.inputs['Vector'])
            r=nt.nodes.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value=.35; r.inputs['From Max'].default_value=.65; r.inputs['To Min'].default_value=max(.03,rough-var); r.inputs['To Max'].default_value=rough+var; nt.links.new(x2.outputs['Fac'],r.inputs['Value']); nt.links.new(r.outputs['Result'],I['Roughness'])
    return m
def imat(n,f,emit=.0):
    m=mat(n,(1,1,1),0,.45); nt=m.node_tree; t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(os.path.join(HERE,f)); b=nt.nodes['Principled BSDF']
    nt.links.new(t.outputs['Color'],b.inputs['Base Color'])
    if emit: nt.links.new(t.outputs['Color'],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=emit
    if f[0]=='t': nt.links.new(t.outputs['Color'],b.inputs['Alpha'])      # lettering only
    return m
M=dict(
 asphalt=mat('asphalt',(.045,.048,.055),0,.42,0,0,.35,60,var=.12), concrete=mat('concrete',(.22,.225,.235),0,.5,0,0,.1,20,var=.15), line=mat('line',(.75,.75,.72),0,.6), yline=mat('yline',(.85,.52,.02),0,.6),
 yellow=mat('yellow',(1,.60,.0),0,.42,.2), blue=mat('blue',(.008,.055,.29),.1,.42,.3), navy=mat('navy',(.008,.02,.075),0,.6), white=mat('white',(.78,.80,.82),0,.55), wall=mat('wall',(.62,.65,.69),0,.7), grey=mat('grey',(.2,.21,.23),.2,.5),
 dark=mat('dark',(.012,.013,.015),0,.55), rubber=mat('rubber',(.016,.016,.017),0,.75), steel=mat('steel',(.6,.6,.62),1,.28), alloy=mat('alloy',(.72,.73,.75),1,.25), red=mat('red',(.55,.015,.012),.1,.35,.8),
 floor=mat('floor',(.30,.32,.35),0,.18,.3,var=.08), led=mat('led',(.92,.96,1),emit=6), warm=mat('warm',(1,.72,.40),emit=6), head=mat('head',(1,.95,.85),emit=14), tail=mat('tail',(.8,.01,.008),emit=1.2), amber=mat('amber',(1,.35,.02),emit=.8),
 glass=mat('glass',(.012,.016,.022),0,.03,1), pane=mat('pane',(.55,.75,.95),0,.03,1,alpha=.10), pwhite=mat('pwhite',(.80,.81,.82),.05,.28,1), pred=mat('pred',(.45,.012,.014),.3,.3,1), psilver=mat('psilver',(.36,.40,.46),.8,.32,1),
 skin=mat('skin',(.56,.29,.165),0,.5), hair=mat('hair',(.012,.009,.008),0,.6), shirt=mat('shirt',(.012,.085,.42),0,.75), trouser=mat('trouser',(.012,.017,.040),0,.8), over=mat('over',(.016,.045,.17),0,.8), glove=mat('glove',(.03,.03,.035),0,.6), shoe=mat('shoe',(.015,.015,.016),0,.45),
 leaf=mat('leaf',(.05,.15,.055),0,.8), trunk=mat('trunk',(.05,.032,.02),0,.8), city=mat('city',(.045,.07,.15),0,.9), win=mat('win',(1,.66,.34),emit=.8), smile=mat('smile',(.25,.05,.04),0,.6),
 sign=imat('sign','sign.png',.42), badge=imat('badge','badge.png',.2), t1=imat('t1','t1.png',1.3), t2=imat('t2','t2.png',1.3), t3=imat('t3','t3.png',1.3))
def tmat(n,t,scale,tint=(1,1,1),rough=1.,bump=1.,coat=0,rmin=0,big=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; L=nt.links.new; b=nt.nodes['Principled BSDF']; g=nt.nodes.new('ShaderNodeNewGeometry'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1/scale,)*3; L(g.outputs['Position'],mp.inputs[0])
    def im(k,nc):
        q=nt.nodes.new('ShaderNodeTexImage'); q.image=bpy.data.images.load(f'{R0}/ph/tex/{t}_{k}.jpg',check_existing=True); q.projection='BOX'; q.projection_blend=.1; L(mp.outputs[0],q.inputs[0])
        if nc: q.image.colorspace_settings.name='Non-Color'
        return q
    mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; mx.inputs[7].default_value=(*tint,1); L(im('d',0).outputs[0],mx.inputs[6]); L(mx.outputs[2],b.inputs['Base Color'])
    r=nt.nodes.new('ShaderNodeMath'); r.operation='MULTIPLY_ADD'; r.inputs[1].default_value=rough; r.inputs[2].default_value=rmin; L(im('r',1).outputs[0],r.inputs[0]); L(r.outputs[0],b.inputs['Roughness'])
    if big:                                                     # damp patches: large soft areas where the ground is smoother and darker
        x=nt.nodes.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value=.35; x.inputs['Detail'].default_value=6; L(g.outputs['Position'],x.inputs['Vector']); mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value=.47; mr.inputs[2].default_value=.60; mr.inputs[3].default_value=1; mr.inputs[4].default_value=big; L(x.outputs[0],mr.inputs[0]); q=nt.nodes.new('ShaderNodeMath'); q.operation='MULTIPLY'; L(r.outputs[0],q.inputs[0]); L(mr.outputs[0],q.inputs[1]); L(q.outputs[0],b.inputs['Roughness'])
    if bump:
        h=nt.nodes.new('ShaderNodeBump'); h.inputs['Strength'].default_value=bump; h.inputs['Distance'].default_value=.004; bw=nt.nodes.new('ShaderNodeRGBToBW'); L(im('d',0).outputs[0],bw.inputs[0]); L(bw.outputs[0],h.inputs['Height']); L(h.outputs[0],b.inputs['Normal'])
    b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.12; return m
M.update(asphalt=tmat('asphalt2','clean_asphalt',3.2,(.62,.63,.66),.9,.8,big=.42), concrete=tmat('concrete2','concrete_floor_worn_001',2.6,(.85,.86,.88),.8,.6), floor=tmat('floor2','smooth_concrete_floor',3.4,(1.0,1.42,1.9),.55,.2,.45,.02),
 wall=mat('wall2',(.72,.75,.78),0,.7,bump=.15,scale=60,var=.08), white=tmat('white2','painted_plaster_wall',2,(.95,.95,.95),.9,.3),
 blue=mat('blue2',(.010,.060,.285),.0,.34,.35,bump=.03,scale=300), yellow=mat('yellow2',(.90,.50,.004),0,.38,.3,bump=.03,scale=300), navy=mat('navy2',(.010,.018,.045),.4,.42), grey=mat('grey2',(.20,.21,.23),.5,.5), pane=mat('pane2',(.86,.95,.96),0,.01,0,alpha=.12), slat=mat('slat',(.34,.36,.39),.7,.42), lamp=mat('lamp',(1,.95,.86),emit=9))
p=M['pane']; nt=p.node_tree; o_=nt.nodes['Material Output']; tr=nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.90,.97,.96,1); gl=nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=0; fr_=nt.nodes.new('ShaderNodeFresnel'); fr_.inputs[0].default_value=1.45; ms=nt.nodes.new('ShaderNodeMixShader'); nt.links.new(fr_.outputs[0],ms.inputs[0]); nt.links.new(tr.outputs[0],ms.inputs[1]); nt.links.new(gl.outputs[0],ms.inputs[2]); nt.links.new(ms.outputs[0],o_.inputs[0])
def fin(o,smooth=True,bevel=0,seg=3,sub=0):
    if bevel:
        b=o.modifiers.new('b','BEVEL'); b.width=bevel; b.segments=seg; b.limit_method='ANGLE'
    if sub:
        s=o.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=sub
    for f in o.data.polygons: f.use_smooth=smooth
    return o
def obj(n,v,f,m,p=None,smooth=True,bevel=0,seg=3,sub=0,fm=None):
    me=bpy.data.meshes.new(n); me.from_pydata(v,[],f)
    for k in (m if isinstance(m,(list,tuple)) else [m]): me.materials.append(M[k])
    if fm:
        for q,k in zip(me.polygons,fm): q.material_index=k
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    return fin(link(bpy.data.objects.new(n,me),p),smooth,bevel,seg,sub)
def box(c,d,m,p=None,bevel=.02,rot=None):
    x,y,z=[q/2 for q in d]
    o=obj('box',[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)],[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m,p,bool(bevel),min(bevel,min(d)*.3))
    o.location=c
    if rot: o.rotation_euler=rot
    return o
def ball(c,r,m,p=None,s=(1,1,1),n=24):
    v=[];f=[];k=n//2
    for i in range(k+1):
        a=pi*i/k
        for j in range(n): v.append((r*s[0]*sin(a)*cos(2*pi*j/n),r*s[1]*sin(a)*sin(2*pi*j/n),r*s[2]*cos(a)))
    for i in range(k):
        for j in range(n): f.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
    o=obj('ball',v,f,m,p); o.location=c; return o
def lathe(prof,m,p=None,n=48,axis='x'):
    """prof (r,a): turned round an axis"""
    v=[];f=[];k=len(prof)
    for i in range(n):
        t=2*pi*i/n
        for r,a in prof: v.append((a,r*cos(t),r*sin(t)) if axis=='x' else (r*cos(t),r*sin(t),a))
    for i in range(n):
        for q in range(k-1): f.append((i*k+q,(i+1)%n*k+q,(i+1)%n*k+q+1,i*k+q+1))
    return obj('lathe',v,f,m,p)
def plane(c,w,h,m,p=None):      # upright, faces the camera (-y)
    o=obj('pl',[(-w/2,0,-h/2),(w/2,0,-h/2),(w/2,0,h/2),(-w/2,0,h/2)],[(0,1,2,3)],m,p,False); o.location=c
    u=o.data.uv_layers.new()
    for l in o.data.loops: vv=o.data.vertices[l.vertex_index].co; u.data[l.index].uv=(vv.x/w+.5,vv.z/h+.5)
    return o
def key(o,fr,*ch):
    for c in ch: o.keyframe_insert(c,frame=fr)
def ease(u): u=max(0,min(1,u)); return u*u*(3-2*u)
def area(loc,to,size,e,c,sy=None):
    d=bpy.data.lights.new('a','AREA'); d.energy=e; d.color=c; d.size=size
    if sy: d.shape='RECTANGLE'; d.size_y=sy
    o=link(bpy.data.objects.new('a',d)); o.location=loc; o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler(); return o

# ───────────────────────── the shop
box((0,0,-.05),(90,90,.1),'asphalt',bevel=0)
box((-.8,-1.1,.0),(20,2.6,.05),'concrete',bevel=0)
box((-.8,4,.01),(19.2,8,.06),'floor',bevel=0)
X=[-3.0,.8,4.6,8.4]                                            # bay edges
for x in (-3.0,.8,4.6,8.4): box((x,.1,1.85),(.34,.5,3.7),'blue'); box((x,-.16,.55),(.36,.04,1.1),'yellow')
box((2.7,8.1,2.5),(11.8,.2,5),'wall'); box((8.5,4,2.5),(.2,8,5),'wall'); box((-10.1,4,2.5),(.2,8,5),'wall'); box((-6.5,8.1,2.5),(7,.2,5),'wall')
box((-.8,4,4.9),(19.2,8.2,.2),'grey')
box((2.75,-.12,4.35),(11.9,.55,1.5),'blue',bevel=.04); box((2.75,-.42,3.66),(11.9,.1,.12),'yellow'); box((2.75,-.42,5.06),(11.9,.1,.07),'led')
for k,x in zip(('t1','t2','t3'),(-1.1,2.7,6.5)): plane((x,-.402,4.36),2.9,.72,k)
PH=OPT.get('phone')=='1'                                       # phone cut: the sign stands over the bays so a square frame holds sign and action
sx,sz=(2.7,6.72) if PH else (-6.55,4.95)
box((sx,2.2,sz),(7.5,6.2,3.1),'yellow',bevel=.05); plane((sx,-.906,sz+.03),7.0,2.6,'sign')
if PH: box((-6.6,-.12,4.35),(6.9,.55,1.5),'blue',bevel=.04); box((-6.6,-.42,3.66),(6.9,.1,.12),'yellow')
for x in (sx-2.45,sx,sx+2.45): box((x,-1.35,sz+1.77),(.05,.9,.05),'dark'); box((x,-1.8,sz+1.73),(.3,.16,.1),'dark')
for x in (-10.0,-7.7,-5.4,-3.2): box((x,.0,1.7),(.12,.16,3.4),'navy')
box((-6.6,0,.12),(6.9,.18,.24),'navy'); box((-6.6,.02,1.75),(6.8,.02,3.1),'pane',bevel=0)
# showroom: counter, screen, tyre shelves
box((-5.2,2.6,.55),(2.6,.7,1.1),'white'); box((-5.2,2.22,.55),(2.5,.04,.3),'yellow'); box((-4.7,2.5,1.32),(.55,.04,.34),'dark')
box((-6.6,7.7,2.4),(5.6,.1,.9),'blue'); plane((-6.6,7.6,2.4),2.2,.82,'badge')
def tyre(c,p=None,rot=(0,0,0),rim=True,r=.32,w=.21):
    e=empty('tyre',p); e.location=c; e.rotation_euler=rot
    lathe([(r*.62,-w/2),(r*.93,-w/2),(r,-w*.34),(r,w*.34),(r*.93,w/2),(r*.62,w/2)],'rubber',e)
    if rim:
        lathe([(r*.64,-w*.45),(r*.60,-w*.38),(r*.60,w*.38),(r*.64,w*.45)],'alloy',e)
        for s in (-1,1):
            lathe([(.0,s*w*.40),(.055,s*w*.40),(.065,s*w*.30)],'alloy',e,24)
            for i in range(5):
                a=2*pi*i/5; box((s*w*.33,cos(a)*r*.34,sin(a)*r*.34),(.025,.055,r*.55),'alloy',e,.008,(a-pi/2,0,0))
        lathe([(.0,-.02),(r*.5,-.02),(r*.5,.02),(0,.02)],'grey',e,32)
    return e
RACK=[]
for i in range(5):
    for j in range(3): RACK.append((-9.55,1.4+i*.8,.5+j*.85))
for y in (.95,5.1):
    for z in (.1,.95,1.8,2.7): box((-9.55,3,z),(.5,4.6,.04),'steel',bevel=.01)
# workshop kit along the back wall
for x,c in ((-2.35,'red'),(-1.35,'blue'),(-.35,'red'),(6.3,'blue'),(7.3,'red')):
    box((x,7.5,.62),(.92,.62,1.05),c,bevel=.02); box((x,7.5,1.17),(.96,.66,.04),'dark')
    for k,(z,h) in enumerate(((.24,.2),(.47,.2),(.68,.16),(.85,.12),(.99,.1))): box((x,7.185,z),(.84,.02,h-.012),c,bevel=.006); box((x,7.165,z+h*.32),(.7,.02,.018),'steel',bevel=.005)
    for dx in (-.36,.36): o=lathe([(0,-.02),(.05,-.02),(.05,.02),(0,.02)],'rubber'); o.location=(x+dx,7.3,.09)
for x in (-1.1,2.7,6.5): box((x,7.95,2.6),(2.6,.06,1.2),'navy'); [box((x-1+.25*k,7.88,2.65+.1*(k%3)),(.05,.04,.5-.1*(k%2)),'steel',bevel=.01) for k in range(9)]
for x in (-1.1,2.7,6.5):
    for dx in (-.95,.95): box((x+dx,3.4,4.72),(.12,6,.05),'led',bevel=0)
    area((x,3.6,4.6),(x,3.6,0),2.6,310,(.93,.97,1),6)
    box((x-1.62,3.4,.045),(.07,6.4,.02),'yline',bevel=0); box((x+1.62,3.4,.045),(.07,6.4,.02),'yline',bevel=0)
area((-6.5,3,3.2),(-6.5,3,0),4.5,320,(1,.93,.82),4)
for x in (sx-2.05,sx,sx+2.05): area((x,-2.3,sz+1.75),(x,-.9,sz-.05),.5,38,(1,.93,.80))
# forecourt markings: an arrow into the reception bay
for x in (.9,4.5): box((x,-3.4,.004),(.1,3.6,.006),'line',bevel=0)
box((2.7,-3.6,.004),(.16,1.5,.006),'yline',bevel=0); obj('arr',[(2.3,-2.9,.008),(3.1,-2.9,.008),(2.7,-2.2,.008)],[(0,1,2)],'yline',smooth=False)
for x in (-7.95,-5.5): box((x,-3.4,.004),(.1,3.6,.006),'line',bevel=0)
PRO={}
def prop(n,loc,rot=0,sc=1):
    if n not in PRO:
        a=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{R0}/ph/m/{n}/{n}.gltf'); PRO[n]=[o for o in bpy.data.objects if o not in a]
        for o in PRO[n]: o.hide_render=True
        lo=min((o.matrix_world@V(c)).z for o in PRO[n] if o.type=='MESH' for c in o.bound_box); PRO[n+'#']=lo
        PRO[n+'@']=[(o,o.matrix_world.copy()) for o in PRO[n] if o.type=='MESH']
    T=Matrix.Translation(loc)@Matrix.Rotation(rot,4,'Z')@Matrix.Scale(sc,4)@Matrix.Translation((0,0,-PRO[n+'#']))
    for o,w in PRO[n+'@']:
        q=o.copy(); q.parent=None; q.hide_render=False; S.collection.objects.link(q); q.matrix_world=T@w
prop('metal_tool_chest',(1.4,7.35,.04),pi*0); prop('tool_cart',(4.05,3.1,.04),1.2); prop('drill_press_01',(4.7,7.3,.04)); prop('korean_fire_extinguisher_01',(4.62,-.38,.03)); prop('korean_fire_extinguisher_01',(.82,-.38,.03))
prop('plastic_jerrycan',(5.1,6.9,.04),.4); prop('plastic_jerrycan',(5.45,6.95,.04),1.2); prop('multi_cleaner_5_litre',(3.1,7.3,.04)); prop('small_oil_can_01',(4.05,3.1,.9),1); prop('cardboard_box_01',(8.0,5.2,.04),.3); prop('cardboard_box_01',(7.95,5.25,.42),.9)
prop('potted_plant_04',(-3.6,-.75,.03),0,1.7); prop('pachira_aquatica_01',(-9.75,-.75,.03),.7,1.25); prop('pachira_aquatica_01',(-8.9,6.6,.04),2,1.5); prop('potted_plant_04',(-3.75,2.6,.04),1,2)
prop('WetFloorSign_01',(8.95,-1.3,.03),.4); prop('security_camera_01',(8.2,-.42,3.35),pi)
for x in (-13.8,11.6): prop('tree_small_02',(x,3.5,0),x,1.15)
for i in range(9): prop('shrub_03',(-12.6+.0*i,-1+i*.9,0),i*1.3,1.1); prop('shrub_03',(10.2,-1+i*.9,0),i*1.7,1.1)
# building detail: cladding joints, shutters, ceiling services, dado, downlights, skirting
for i in range(1,8): box((-3.2+i*1.49,-.397,4.35),(.012,.012,1.46),'navy',bevel=0)
for x in (-1.1,2.7,6.5):
    box((x,.36,3.42),(3.46,.42,.44),'slat',bevel=.03)
    for k in range(4): box((x,.20,3.17-.0*k-.055*k),(3.4,.02,.05),'slat',bevel=.012)
    box((x-1.72,.2,1.6),(.06,.1,3.2),'slat'); box((x+1.72,.2,1.6),(.06,.1,3.2),'slat')
    for dx in (-1.0,0,1.0): lathe([(0,0),(.075,0),(.09,.02)],'lamp',None,24,'z').location=(x+dx,-.28,3.592)
    for dx in (-.95,.95): box((x+dx,3.4,4.765),(.2,6.1,.07),'white',bevel=.01)
box((2.7,7.98,.62),(11.6,.04,1.16),'blue',bevel=0); box((2.7,7.97,1.24),(11.6,.05,.07),'yellow',bevel=0); box((8.38,4,.62),(.04,7.8,1.16),'blue',bevel=0); box((8.37,4,1.24),(.05,7.8,.07),'yellow',bevel=0)
for y in (2.0,4.2,6.4): box((2.7,y,4.62),(11.6,.10,.22),'grey')
o=lathe([(.17,-5.6),(.17,5.6)],'steel',None,32); o.location=(2.7,5.5,4.42)
for i in range(12): o=lathe([(.178,-.02),(.178,.02)],'grey',None,32); o.location=(-2.7+i,5.5,4.42)
for x in (.55,4.35): box((x,1.2,2.9),(.05,.05,1.5),'grey'); ball((x,1.2,2.1),.16,'yellow',None,(.55,1,1)); lathe([(.0,-.05),(.015,-.05),(.015,.05),(0,.05)],'dark').location=(x,1.05,1.9)
box((-.8,-2.36,.014),(20,.10,.03),'yline',bevel=.004)
# ───────────────────────── cars (front = +y)
def lerpt(T,y):
    for (a,p),(b,q) in zip(T,T[1:]):
        if y<=b: u=(y-a)/(b-a); return p+(q-p)*u
    return T[-1][1]
from cars import *
plate=mat('plate',(.85,.86,.86),0,.4); film=mat('film',(.008,.010,.012),0,.02,1); PAINT={}
def paintm(k):
    if k not in PAINT:
        c,met,r=dict(orange=((.62,.095,.006),.25,.24),white=((.78,.79,.80),.0,.22),silver=((.33,.35,.38),.85,.27),red=((.36,.008,.010),.3,.25),blue=((.03,.09,.24),.6,.26))[k]
        m=mat('paint_'+k,c,met,r,1); m.node_tree.nodes['Principled BSDF'].inputs['Coat Roughness'].default_value=.015; PAINT[k]=m
    return PAINT[k]
def dress(ms,sub):
    for m in ms:
        for i,x in enumerate(m.materials):
            for k,v in sub.items():
                if x and x.name.split('.')[0]==k: m.materials[i]=v() if callable(v) else v
    return ms
def hang(ms,par,wn=False):
    for m in ms:
        q=bpy.data.objects.new(m.name,m); S.collection.objects.link(q); q.parent=par
        if wn: z=q.modifiers.new('wn','WEIGHTED_NORMAL'); z.keep_sharp=True; z.weight=80
def tune(m,rough=None,coat=0,metal=None,alpha=None):
    b=m.node_tree.nodes.get('Principled BSDF')
    if not b: return
    if rough is not None:
        for l in list(b.inputs['Roughness'].links): m.node_tree.links.remove(l)
        b.inputs['Roughness'].default_value=rough
    if metal is not None:
        for l in list(b.inputs['Metallic'].links): m.node_tree.links.remove(l)
        b.inputs['Metallic'].default_value=metal
    b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.02
RG=load('ford-ranger-next-gen',5.37); RR=.396; RB,RW=split(RG,[(-.777,1.765),(-.777,-1.434),(.777,1.765),(.777,-1.434)],RR,.48)
for i in (0,2): print('steer',straighten(RW[i]))
SUB={'carpaint':lambda:paintm('orange'),'clearglass':film,'windows_glass':film,'tyre':M['rubber'],'redglass':mat('rtail',(.55,.008,.006),0,.12,1,emit=.55)}
dress(RB,SUB); [dress(w_,SUB) for w_ in RW]
def ranger():
    e=empty('car'); b=empty('body',e); hang(RB,b,True); ws=[]
    for i,(x,y) in ((0,(-.777,1.765)),(2,(.777,1.765)),(1,(-.777,-1.434)),(3,(.777,-1.434))):
        st_=empty('steer',e); st_.location=(x,y,RR); rl=empty('roll',st_); hang(RW[i],rl); ws.append((st_,rl))
    return e,ws
def cwheel(c,rot=(0,0,0),ms=None):
    e=empty('w'); e.location=c; e.rotation_euler=rot; hang(ms or RW[3],e)
for c in RACK: cwheel(c)
def still(ms,loc,rot=0): e=empty('car'); e.location=loc; e.rotation_euler=(0,0,rot); hang(ms,e,True); return e
X1=[m for _,m in load('bmw-x1',4.48)]; DO=load('byd-dolphin',4.29); CI=[m for _,m in load('honda-city',4.55,skip=('shadow',))]
dress(X1,{'Material_1':lambda:paintm('red'),'Material_0':lambda:paintm('red')}); dress(CI,{'Body':lambda:paintm('silver'),'bodyList1':lambda:M['dark'],'Kaca':film,'Black80_Blin':M['dark']})
clean(RB); clean(X1); clean(CI); DR=.340; DB,DW=split(DO,[(-.80,1.409),(-.834,-1.39),(.803,1.409),(.835,-1.39)],DR,.55)
clean(DB)
for m in {x for q in DB+sum(DW,[]) for x in q.materials}: tune(m,.28,.8)
def spot(p,loc,to,e):
    d=bpy.data.lights.new('s','SPOT'); d.energy=e; d.spot_size=math.radians(60); d.spot_blend=.8; d.color=(1,.94,.82); d.shadow_soft_size=.06; o=link(bpy.data.objects.new('s',d),p); o.location=loc; o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler()
C,CW=ranger()
for sd in (-1,1): spot(C,(sd*.72,2.72,.98),(sd*.72,8,.0),130)
still(X1,(-1.1,3.3,1.72),pi)
low=still(DB+DW[0]+DW[1]+DW[3],(7.0,2.2,.90),pi)
for sx_ in (6.4,7.6):
    box((sx_,2.2,.90),(.42,1.9,.09),'yellow'); box((sx_,2.2,.07),(.46,2.0,.07),'dark')
    for a in (-1,1): box((sx_+a*.09,2.2,.48),(.05,1.95,.10),'grey',rot=(a*.42,0,0))
hub=empty('hub',low); hub.location=(.70,1.409,DR); lathe([(.06,-.012),(.150,-.012),(.150,.012),(.06,.012)],'steel',hub,64); lathe([(0,-.05),(.065,-.05),(.065,.035),(.035,.05),(0,.05)],'alloy',hub,32); box((0,.12,.06),(.09,.09,.17),'red',hub,.02)
for k in range(5): o=lathe([(0,.03),(.009,.03),(.009,.075),(0,.075)],'steel',hub,12); o.location=(0,.045*cos(2*pi*k/5),.045*sin(2*pi*k/5))
still(CI,(-6.75,-4.3,0),0)
cwheel((5.50,-.25,DR+.03),(0,0,.5+pi),DW[2])
def lift(x,y,h):                                              # two-post lift
    for s in (-1,1):
        box((x+s*1.38,y,1.95),(.26,.34,3.9),'yellow'); box((x+s*1.38,y,.06),(.6,.8,.08),'dark'); box((x+s*1.21,y,h+.1),(.16,.4,.5),'dark')
        for q in (-1,1):
            a=V((x+s*1.2,y,h+.12)); b=V((x+s*.62,y+q*1.0,h+.16)); d=b-a; box((a+b)/2,(d.length,.11,.10),'grey',rot=(0,0,math.atan2(d.y,d.x)))
    box((x,y,3.92),(3.0,.3,.14),'yellow')
lift(-1.1,3.3,1.72)

mix=lambda a,b,u:tuple(p+(q-p)*u for p,q in zip(a,b))
def angm(a,b,u): d=(b-a+pi)%(2*pi)-pi; return a+d*u

# ───────────────────────── the story
P=[V((9.4,-9.3,0)),V((5.8,-10.0,0)),V((2.7,-10.4,0)),V((2.7,-5.7,0))]
bz=lambda u:P[0]*(1-u)**3+P[1]*3*u*(1-u)**2+P[2]*3*u*u*(1-u)+P[3]*u**3
tab=[0]
for i in range(400): tab.append(tab[-1]+(bz((i+1)/400)-bz(i/400)).length)
LEN=tab[-1]
def at(s):
    if s>=LEN: return V((2.7,-5.7+(s-LEN),0)),0.
    i=max(j for j in range(400) if tab[j]<=s); u=(i+(s-tab[i])/(tab[i+1]-tab[i]))/400; d=bz(min(1,u+.002))-bz(max(0,u-.002)); return bz(u),math.atan2(-d.x,d.y)
def dist(t):
    u=min(1,t/3.9); s=LEN*(1-(1-u)**2.1)                       # rolls in and brakes
    v=max(0,min(1,(t-6.3)/4.6)); return s+8.6*v*v*(2.2-1.2*v)/1.0*.93
for fr in range(1,N+1):
    t=(fr-1)/FPS; s=dist(t); p,a=at(s); C.location=(p.x,p.y,0); C.rotation_euler=(0,0,a); key(C,fr,'location','rotation_euler')
    _,a2=at(s+1.6); st=max(-.5,min(.5,((a2-a+pi)%(2*pi)-pi)*1.1))
    dv=(dist(t+.1)-2*dist(t)+dist(max(0,t-.1)))/.01 if t>.1 else 0
    b=[o for o in C.children if o.name.startswith('body')][0]; b.rotation_euler=(max(-.018,min(.018,dv*.004)),0,0); key(b,fr,'rotation_euler')
    for i,(e,w) in enumerate(CW):
        e.rotation_euler=(0,0,st if i<2 else 0); key(e,fr,'rotation_euler'); w.rotation_euler=(-s/.396,0,0); key(w,fr,'rotation_euler')
YL=(.83,.47,.01); NV=(.012,.022,.07); BLK=(.02,.02,.022); tx=lambda **k:{a:R0+'/w/'+b for a,b in k.items()}; EV=int(OPT.get('ev',1))   # ev: key every n-th frame (tests)
FR=sorted(set([int(q)+d for q in OPT['frames'].split(',') for d in (-1,0,1)])) if 'frames' in OPT else range(0,N+2)
host=Human('host',clothes=('male_casualsuit04','shoes03'),tex=tx(male_casualsuit04='polo.png'),cap=YL,height=.62,skin='middleage_asian_male')
A0,A1=V((2.0,.6,0)),V((.95,-4.0,0)); WL=(A1-A0).length; STR=1.36; HS=host.scale; HH=host.hip-.012
hw=math.atan2(A1.x-A0.x,A1.y-A0.y)
def sc3(p,k): return tuple(q*k for q in p)
for fr in FR:
    t=max(0,(fr-1)/FPS); u=min(1,max(0,t/3.7)); g=min(1,u*1.08-.08*u**6) if u<1 else 1; d=WL*g; p=A0+(A1-A0)*g; ph=2*pi*d/STR; go=1-ease((t-3.35)/.4)
    feet={};fa=[];to=[]
    for k,o in (('L',0),('R',pi)):
        c=(ph+o)%(2*pi)
        if c<pi:                                               # stance: heel strike, flat, heel off
            q=c/pi; fw=.34*(1-2*q); r=.32*(1-ease(q/.18))-.42*ease((q-.68)/.32); z=.075*ease((q-.68)/.32); tt=.42*ease((q-.68)/.32)
        else: q=(c-pi)/pi; fw=-.34+.68*ease(q); r=-.42*(1-ease(q/.45))+.32*ease((q-.55)/.45); z=.075*(1-q)+.075*sin(pi*q); tt=.42*(1-ease(q/.3))
        feet[k]=((-1 if k=='L' else 1)*(.075+.03*(1-go)),fw*go,z*go); fa.append(r*go); to.append(-tt*go)
    sw=sin(ph+pi/2)*go; hip=HH-(.030+.012*cos(2*ph+.4))*go; sd=.035*sin(ph)*go
    rest={k:(sg*.235*HS,(.03+.21*sw*sg)*HS,(.815+.05*abs(sw))*HS) for k,sg in (('L',-1),('R',1))}
    turn=ease((t-3.3)/.7); hd=angm(hw,math.radians(128),turn)
    wai=ease((t-3.75)/.5)*(1-ease((t-5.35)/.45)); bow=ease((t-4.15)/.45)*(1-ease((t-5.0)/.45))
    beck=ease((t-5.7)/.5)*(1-ease((t-10.6)/.6)); hd=angm(hd,math.radians(100),beck); wv=sin(2*pi*(t-5.7)*.95)
    br=.004*sin(2*pi*t/3.4)
    hand={k:mix(rest[k],(sg*.030,.235,1.27*HS+br),wai) for k,sg in (('L',-1),('R',1))}
    hand['L']=mix(hand['L'],(-.52*HS,.16,1.33*HS+.02*wv),beck); hand['R']=mix(hand['R'],(.24-.10*wv,.36-.05*wv,1.26*HS+.07*wv),beck)
    el={'L':mix((-.12,-1,-.1),(-.9,-.1,-.8),max(wai,beck*.6)),'R':mix((.12,-1,-.1),(.9,-.1,-.8),max(wai,beck*.8))}
    pl={'L':((.03,.30,1),(1,.05,0),wai),'R':((-.03,.30,1),(-1,.05,0),wai)}
    if beck>.001: pl={'L':((-1,.10,.10),(0,.55,.85),beck),'R':((-.35-.35*wv,.55,.85+.1*wv),(-.75,-.65,.1),beck)}
    host.pose(fr,p.x,p.y,hd,hip,feet,hand,lean=.045*go+.30*bow,side=sd,twist=-.13*sw*go-.10*beck,nod=.20*bow+.02,look=.18*go*0+.25*beck*0,elb=el,foota=fa,toe=to,curl=(.42*(1-max(wai,beck))+.06,)*2 if beck<.5 else (.10,.12+.16*(1-wv)),palm=pl)
OV=dict(clothes=('male_worksuit01','shoes03'),glove=BLK)
m1=Human('m1',tex=tx(male_worksuit01='over.png'),cap=NV,hair='short01',skin='young_asian_male',weight=.55,height=.55,**OV)
for fr in FR:
    t=max(0,(fr-1)/FPS); r=sin(2*pi*t/1.27); q=sin(2*pi*t/5.08)
    m1.pose(fr,-.90+.02*q,2.05,math.radians(205),m1.hip-.025,{'L':(-.15,-.08,0),'R':(.15,.14,0)},{'L':(-.15,.27,1.70),'R':(.16+.09*r,.33+.02*r,1.68+.035*r)},lean=-.10,twist=.08*r,nod=-.50,look=.10*q,elb={'L':(-.8,.3,-.6),'R':(.9,.2,-.5)},curl=(.9,1.35),palm={'L':((.1,.25,1),(.3,1,0),.7),'R':((-.5,.35,.75),(.2,1,-.2),.7)})
m2=Human('m2',tex=tx(male_worksuit01='over.png'),cap=YL,hair='short04',skin='middleage_asian_male',weight=.6,height=.5,tone=(.72,.53,.40),**OV)
for fr in FR:
    t=max(0,(fr-1)/FPS); c=(t%2.12)/2.12; run=ease(c/.12)*(1-ease((c-.62)/.12)); j=.005*run*sin(fr*2.4); a=2*pi*int(t//2.12)*2/5
    m2.pose(fr,5.52,.92,math.radians(90),m2.hip-.05,{'L':(-.17,.20,0),'R':(.17,-.16,0)},{'L':(-.12,.46+j,1.33+.02*cos(a)),'R':(.05+.03*sin(a),.36+j-.05*(1-run),1.27+.04*cos(a))},lean=.16,twist=-.06*(1-run),nod=.22,elb={'L':(-.6,-.2,-.8),'R':(.7,-.4,-.6)},curl=(1.0,1.4),palm={'R':((0,1,.05),(-1,0,0),1),'L':((.35,1,0),(.6,0,.6),.8)})
gun=empty('gun'); gun.rotation_mode='QUATERNION'
lathe([(0,-.09),(.030,-.09),(.036,-.05),(.036,.03),(.026,.075),(.014,.09),(.014,.15),(0,.15)],'yellow',gun,32,'z').location=(0,0,0); box((0,-.075,-.045),(.034,.12,.04),'dark',gun,.012); box((0,-.145,-.045),(.05,.05,.075),'dark',gun,.01)
for fr in FR:
    S.frame_set(fr); pb=m2.arm.pose.bones['middle_01_r']; h=pb.head; R=Matrix.Rotation(-math.radians(90),3,'Z'); gun.location=h+R@V((-.03,.02,.06)); X=R@V((1,0,0)); Z=R@V((0,1,0)); Y=V((0,0,1)); gun.rotation_quaternion=Matrix((X*-1,Y,Z)).transposed().to_quaternion(); key(gun,fr,'location','rotation_quaternion')
wr=empty('wr'); wr.rotation_mode='QUATERNION'; box((0,0,.02),(.018,.010,.26),'steel',wr,.004); lathe([(.012,-.012),(.024,-.012),(.024,.012),(.012,.012)],'steel',wr,20,'x').location=(0,0,.155)
for fr in FR:
    S.frame_set(fr); pb=m1.arm.pose.bones; a=pb['pinky_01_r'].head; b=pb['index_01_r'].head; wr.location=(a+b)/2; q=(b-a).to_track_quat('Z','Y'); wr.rotation_quaternion=q; key(wr,fr,'location','rotation_quaternion')
m3=Human('m3','female','young_asian_female',('female_casualsuit01','shoes03'),'ponytail01',tex=tx(female_casualsuit01='polof.png'),height=.6)
for fr in FR:
    t=max(0,(fr-1)/FPS); q=sin(2*pi*t/5.3); m3.pose(fr,-5.0,3.35,pi,None,None,{'L':(-.12,.36,1.10+.006*q),'R':(.14,.36,1.10-.006*q)},lean=.06,look=.22*q,nod=.08,curl=(.4,.4),palm={'L':((.2,1,0),(0,0,-1),1),'R':((-.2,1,0),(0,0,-1),1)})
box((-5.0,2.98,1.12),(.42,.15,.02),'dark',bevel=.004)

# ───────────────────────── camera, sky, light
area((-.5,-10.5,2.6),(1.2,-3,1.35),3,170,(1,.95,.88)); area((-8,-15,8),(1,-2,1),7,260,(.78,.86,1)); area((13,-10,5),(3,-4,1),5,190,(1,.80,.58))
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']; ev=nt.nodes.new('ShaderNodeTexEnvironment'); ev.image=bpy.data.images.load(R0+'/ph/hdr/'+OPT.get('hdr','learner_park')+'.hdr'); tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(0,0,math.radians(float(OPT.get('sky','90')))); nt.links.new(tc.outputs['Generated'],mp.inputs[0]); nt.links.new(mp.outputs[0],ev.inputs[0])
mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; mx.inputs[7].default_value=(.62,.78,1.12,1); nt.links.new(ev.outputs[0],mx.inputs[6]); nt.links.new(mx.outputs[2],bg.inputs[0]); bg.inputs[1].default_value=float(OPT.get('sk','.42'))
cd=bpy.data.cameras.new('c'); cam=link(bpy.data.objects.new('c',cd)); S.camera=cam; cd.sensor_width=36; cd.lens=float(OPT.get('lens',26)); cd.shift_x=float(OPT.get('sx',0)); cd.shift_y=float(OPT.get('sy',0)); cd.clip_end=300; cd.dof.use_dof=True; cd.dof.focus_distance=13; cd.dof.aperture_fstop=2.0
cx,cy,cz=[float(q) for q in OPT.get('cam','-3.0,-15.2,2.5').split(',')]; tx,ty,tz=[float(q) for q in OPT.get('to','-.9,0,2.55').split(',')]
for fr in range(1,N+1):
    u=(fr-1)/(N-1); c=V((cx+.35*u,cy+.9*u,cz-.2*u)); cam.location=c; cam.rotation_euler=(V((tx-.05*u,ty,tz))-c).to_track_quat('-Z','Y').to_euler(); key(cam,fr,'location','rotation_euler')
print('built %.0fs'%(time.time()-T00),flush=True); S.frame_start=1; S.frame_end=N; r=S.render; r.engine='CYCLES'; r.resolution_x=W; r.resolution_y=H; r.fps=FPS; r.use_motion_blur=OPT.get('mb','1')=='1'; r.motion_blur_shutter=.4; r.use_persistent_data=True
c=S.cycles; c.device='CPU'; c.samples=SPP; c.use_adaptive_sampling=True; c.adaptive_threshold=.05; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=6; c.diffuse_bounces=2; c.glossy_bounces=3; c.transmission_bounces=4; c.transparent_max_bounces=12; c.sample_clamp_indirect=3; c.caustics_reflective=c.caustics_refractive=False; c.use_light_tree=True
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=float(OPT.get('ex',.35)); r.image_settings.file_format='PNG'
fs=[int(q) for q in OPT['frames'].split(',')] if 'frames' in OPT else range(int(OPT.get('a',1)),int(OPT.get('b',N))+1,int(OPT.get('step',1)))
for q in fs:
    fp=f"{OPT.get('out','f/')}{q:04d}.png"
    if 'frames' not in OPT and os.path.exists(fp): continue
    t0=time.time(); S.frame_set(q); r.filepath=os.path.abspath(fp); bpy.ops.render.render(write_still=True); print('frame',q,'%.1fs'%(time.time()-t0),flush=True)
