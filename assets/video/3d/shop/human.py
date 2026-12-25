# realistic people: MakeHuman CC0 base mesh, targets, skins and clothes, read and assembled here
import bpy,json,gzip,os,math,random
import numpy as np
from mathutils import Vector as V, Matrix, Quaternion as Q
R0=os.path.dirname(os.path.abspath(__file__)); D=R0+'/mhdata/mpfb/data/'; A=R0+'/assets/'; T=D+'targets/'
def readobj(p):
    v=[];t=[];f=[];ft=[];g=[];cur=''
    for l in open(p):
        s=l.split()
        if not s: continue
        if s[0]=='v': v.append([float(x) for x in s[1:4]])
        elif s[0]=='vt': t.append([float(x) for x in s[1:3]])
        elif s[0]=='g': cur=s[1] if len(s)>1 else ''
        elif s[0]=='f':
            q=[x.split('/') for x in s[1:]]; f.append([int(x[0])-1 for x in q]); ft.append([int(x[1])-1 if len(x)>1 and x[1] else 0 for x in q]); g.append(cur)
    return np.array(v),np.array(t) if t else np.zeros((1,2)),f,ft,g
BASE=readobj(D+'3dobjs/base.obj'); GRP=json.load(open(D+'mesh_metadata/basemesh_vertex_groups.json'))
RIG=json.load(open(D+'rigs/standard/rig.game_engine.json')); WTS=json.load(open(D+'rigs/standard/weights.game_engine.json'))['weights']
def target(v,p,w):
    if abs(w)<1e-4: return
    f=T+p+'.target.gz'
    if not os.path.exists(f): print('missing',p); return
    for l in gzip.open(f,'rt'):
        if l[0]=='#' or not l.strip(): continue
        s=l.split(); v[int(s[0])]+=w*np.array([float(x) for x in s[1:4]])
idx=lambda n:[i for a,b in GRP[n] for i in range(a,b+1)] if isinstance(GRP[n][0],list) else GRP[n]
def c2b(v): return np.stack([-v[:,0],v[:,2],v[:,1]],1)*.1       # Blender metres, facing +y
def img(p,nc=False):
    i=bpy.data.images.load(p,check_existing=True)
    if nc: i.colorspace_settings.name='Non-Color'
    return i
def cmat(n,dif,nor=None,rough=.7,alpha=False,sss=0,spec=.4,ns=1,bump=None,sheen=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; I=b.inputs; I['Roughness'].default_value=rough; I['Specular IOR Level'].default_value=spec
    t=nt.nodes.new('ShaderNodeTexImage'); t.image=img(dif); nt.links.new(t.outputs['Color'],I['Base Color'])
    if alpha: nt.links.new(t.outputs['Alpha'],I['Alpha'])
    if sss: I['Subsurface Weight'].default_value=sss; I['Subsurface Radius'].default_value=(1,.35,.2); I['Subsurface Scale'].default_value=.006
    if sheen: I['Sheen Weight'].default_value=sheen
    last=None
    if nor:
        n2=nt.nodes.new('ShaderNodeTexImage'); n2.image=img(nor,True); q=nt.nodes.new('ShaderNodeNormalMap'); q.inputs[0].default_value=ns; nt.links.new(n2.outputs[0],q.inputs[1]); last=q.outputs[0]; nt.links.new(last,I['Normal'])
    if bump:
        x=nt.nodes.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value=bump[0]; co=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(co.outputs['UV'],x.inputs['Vector']); p=nt.nodes.new('ShaderNodeBump'); p.inputs['Strength'].default_value=bump[1]; p.inputs['Distance'].default_value=.002
        nt.links.new(x.outputs['Fac'],p.inputs['Height']); 
        if last: nt.links.new(last,p.inputs['Normal'])
        nt.links.new(p.outputs[0],I['Normal'])
    return m,t
def simple(n,c,rough=.6,metal=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; I=m.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value=(*c,1); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal; return m
def minrot(a,b): return a.rotation_difference(b)
def ik(a,b,l1,l2,hint):
    d=b-a; L=max(.05,min(d.length,(l1+l2)*.9985)); n=d.normalized(); b=a+n*L; x=(l1*l1-l2*l2+L*L)/(2*L); h=math.sqrt(max(0,l1*l1-x*x)); p=(hint-n*hint.dot(n)).normalized(); return a+n*x+p*h,b
class Human:
    def __init__(s,name,sex='male',skin='young_asian_male',clothes=(),hair='short04',cap=None,tex={},muscle=.55,weight=.5,height=.5,extra=(),old=0,glove=None,eyec='brown',browc='eyebrow010',lift=0,tone=(.80,.60,.47)):
        s.name=name; v=BASE[0].copy(); yo='young'
        for ag,wa in (('young',1-old),('old',old)): target(v,f'macrodetails/asian-{sex}-{ag}',wa)
        mu=(('averagemuscle',1-max(0,muscle-.5)*2 if muscle>=.5 else muscle*2),('maxmuscle',max(0,muscle-.5)*2),('minmuscle',max(0,.5-muscle)*2))
        we=(('averageweight',1-abs(weight-.5)*2),('maxweight',max(0,weight-.5)*2),('minweight',max(0,.5-weight)*2))
        for a,wa in mu:
            for b,wb in we:
                for ag,wo in (('young',1-old),('old',old)): target(v,f'macrodetails/universal-{sex}-{ag}-{a}-{b}',wa*wb*wo)
                h='maxheight' if height>.5 else 'minheight'; target(v,f'macrodetails/height/{sex}-young-{a}-{b}-{h}',wa*wb*abs(height-.5)*2)
                target(v,f'macrodetails/proportions/{sex}-young-{a}-{b}-idealproportions',wa*wb*.5)
        for p,w in extra: target(v,p,w)
        s.raw=v; P=c2b(v); gz=min(P[idx('joint-ground'),2].mean(),P[:13378,2].min()); P[:,2]-=gz-lift; s.P=P
        # armature
        s.H={};s.TL={}
        for k,b in RIG.items():
            for e,dst in (('head',s.H),('tail',s.TL)):
                q=b[e]; dst[k]=V(P[idx(q['cube_name'])].mean(0)) if q['strategy']=='CUBE' else V(P[q['vertex_indices']].mean(0))
        ar=bpy.data.armatures.new(name); s.arm=bpy.data.objects.new(name,ar); bpy.context.scene.collection.objects.link(s.arm); bpy.context.view_layer.objects.active=s.arm; bpy.ops.object.mode_set(mode='EDIT')
        for k in RIG:
            e=ar.edit_bones.new(k); e.head=s.H[k]; e.tail=s.TL[k]
            if (e.tail-e.head).length<.01: e.tail=e.head+V((0,0,.05))
        for k,b in RIG.items():
            if b['parent']: ar.edit_bones[k].parent=ar.edit_bones[b['parent']]
        bpy.ops.object.mode_set(mode='OBJECT'); s.rest={b.name:b.matrix_local.copy() for b in ar.bones}; s.par={k:b['parent'] for k,b in RIG.items()}; s.last={}
        for pb in s.arm.pose.bones: pb.rotation_mode='QUATERNION'
        s.order=[]
        def walk(k): s.order.append(k); [walk(c) for c in RIG if RIG[c]['parent']==k]
        walk('Root')
        s.W=np.zeros((len(v),len(RIG)),'f'); s.bn=list(RIG)
        for j,k in enumerate(s.bn):
            for i,w in WTS.get(k,[]): s.W[i,j]=w
        # what the clothes hide
        hide=np.zeros(len(v),bool); parts=[]
        for c in clothes: parts.append(s.fit(A+f'clothes/{c}/{c}')); hide|=parts[-1][-1]
        bv,bt,bf,bft,bg=BASE; keep=[i for i in range(len(bf)) if bg[i]=='body' and not hide[bf[i]].all()]
        sk,_=cmat(name+'skin',next(A+f'skins/{skin}/'+x for x in os.listdir(A+f'skins/{skin}') if x.endswith('.png')),None,.48,sss=.10,spec=.4,bump=(900,.12)); mats=[sk]; nt=sk.node_tree; t=_; mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; mx.inputs[7].default_value=(*tone,1); nt.links.new(t.outputs[0],mx.inputs[6]); nt.links.new(mx.outputs[2],nt.nodes['Principled BSDF'].inputs['Base Color']); fm=None
        if glove:
            mats.append(simple(name+'glove',glove,.75)); hv=set(np.where(s.W[:,[s.bn.index(k) for k in s.bn if any(q in k for q in('hand','index','middle','ring','pinky','thumb'))]].sum(1)>.6)[0]); fm=[1 if all(q in hv for q in bf[i]) else 0 for i in keep]
        s.body=s.mesh(name+'body',P,[bf[i] for i in keep],[bft[i] for i in keep],bt,s.W,mats,fm,1)
        if glove:                                                   # thicken the gloves a little
            pass
        for c,(cv,cf,cft,ct,cw,dl) in zip(clothes,parts):
            d=A+f'clothes/{c}/{c}'; nrm=d+'_normal.png'; m,_=cmat(name+c,tex.get(c,d+'_diffuse.png'),nrm if os.path.exists(nrm) else None,.82 if 'shoe' not in c else .4,spec=.25,sheen=.15 if 'shoe' not in c else 0,ns=1.0); s.mesh(name+c,cv,cf,cft,ct,cw,[m],None,1)
        d=A+'eyes/high-poly/high-poly'; q=s.fit(d); m,_=cmat(name+'eye',A+f'eyes/materials/{eyec}_eye.png',None,.08,spec=.6); m.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value=1; s.mesh(name+'eye',*q[:5],[m],None,1)
        d=A+f'eyebrows/{browc}/{browc}'; q=s.fit(d); m,_=cmat(name+'brow',d+'.png',None,.8,True); s.mesh(name+'brow',*q[:5],[m],None,0)
        d=A+'eyelashes/eyelashes01/eyelashes01'; q=s.fit(d); p=[x for x in os.listdir(A+'eyelashes/eyelashes01') if x.endswith('.png')]
        if p: m,_=cmat(name+'lash',A+'eyelashes/eyelashes01/'+p[0],None,.8,True); s.mesh(name+'lash',*q[:5],[m],None,0)
        head=s.H['head']; eye=V(P[idx('joint-l-eye')].mean(0)+P[idx('joint-r-eye')].mean(0))/2; s.eye=eye
        plane=lambda x,y,z:(z-(eye.z+.045))-(y-eye.y)*.36              # above = inside the cap
        if hair:
            d=A+f'hair/{hair}/{hair}'; q=list(s.fit(d)); f=q[1]; ft=q[2]
            if cap: 
                ok=[i for i,x in enumerate(f) if max(plane(*q[0][j]) for j in x)<.012]; q[1]=[f[i] for i in ok]; q[2]=[ft[i] for i in ok]
            m,t=cmat(name+'hair',d+'_diffuse.png',None,.5,True,spec=.5); nt=m.node_tree; hs=nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value=.45; hs.inputs['Saturation'].default_value=.5; nt.links.new(t.outputs[0],hs.inputs['Color']); nt.links.new(hs.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color'])
            if q[1]: s.mesh(name+'hair',*q[:5],[m],None,0)
        if cap: s.cap(cap,plane,eye)
        s.lens()
    def fit(s,p):
        v=s.raw; sc=[1,1,1]; rows=[]; dl=np.zeros(len(v),bool); mode=None
        for l in open(p+'.mhclo'):
            q=l.split()
            if not q or q[0][0]=='#': continue
            if q[0] in ('x_scale','y_scale','z_scale'): ax='xyz'.index(q[0][0]); sc[ax]=abs(v[int(q[1])][ax]-v[int(q[2])][ax])/float(q[3]); continue
            if q[0]=='verts': mode='v'; continue
            if q[0]=='delete_verts': mode='d'; continue
            if q[0]=='weights': mode='w'; continue
            if q[0] in ('material','obj_file','name','tag','uuid','basemesh','z_depth','max_pole','vertexboneweights_file','weights_file'): 
                continue
            if mode=='v' and q[0].lstrip('-').isdigit(): rows.append([float(x) for x in q])
            elif mode=='d':
                i=0
                while i<len(q):
                    if i+2<len(q) and q[i+1]=='-': dl[int(q[i]):int(q[i+2])+1]=1; i+=3
                    else:
                        if q[i].isdigit(): dl[int(q[i])]=1
                        i+=1
        of=[l.split()[1] for l in open(p+'.mhclo') if l.startswith('obj_file')][0]; ov,ot,f,ft,_=readobj(os.path.join(os.path.dirname(p),of)); O=np.zeros((len(rows),3)); W=np.zeros((len(rows),s.W.shape[1]),'f')
        for n,r in enumerate(rows):
            if len(r)==1: O[n]=v[int(r[0])]; W[n]=s.W[int(r[0])]
            else:
                a,b,c=int(r[0]),int(r[1]),int(r[2]); O[n]=v[a]*r[3]+v[b]*r[4]+v[c]*r[5]+np.array(r[6:9])*sc; W[n]=np.clip(s.W[a]*r[3]+s.W[b]*r[4]+s.W[c]*r[5],0,None)
        O=c2b(O); O[:,2]-=c2b(v)[0,2]-s.P[0,2]
        return O,f,ft,ot,W,dl
    def mesh(s,n,P,f,ft,uv,W,mats,fm,sub):
        used=sorted({i for q in f for i in q}); mp={i:k for k,i in enumerate(used)}
        me=bpy.data.meshes.new(n); me.from_pydata([tuple(P[i]) for i in used],[],[[mp[i] for i in q] for q in f]); u=me.uv_layers.new(); k=0; L=np.zeros(len(me.loops)*2,'f')
        for q in ft:
            for i in q: L[k]=uv[i][0]; L[k+1]=uv[i][1]; k+=2
        u.data.foreach_set('uv',L)
        for m in mats: me.materials.append(m)
        if fm: me.polygons.foreach_set('material_index',fm)
        me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); o=bpy.data.objects.new(n,me); bpy.context.scene.collection.objects.link(o); o.parent=s.arm
        WW=W[used]; WW=WW/np.maximum(WW.sum(1,keepdims=True),1e-6)
        for j,k in enumerate(s.bn):
            nz=np.where(WW[:,j]>.002)[0]
            if len(nz):
                g=o.vertex_groups.new(name=k)
                for i in nz: g.add([int(i)],float(WW[i,j]),'REPLACE')
        md=o.modifiers.new('a','ARMATURE'); md.object=s.arm; md.use_deform_preserve_volume=True
        if sub: q=o.modifiers.new('s','SUBSURF'); q.levels=0; q.render_levels=sub
        return o
    def cap(s,col,plane,eye):
        bv,bt,bf,bft,bg=BASE; P=s.P; hd=s.bn.index('head'); ear=max(P[i][1] for i in range(13378) if plane(*P[i])>0 and P[i][2]>eye.z)
        S=[i for i in range(len(bf)) if bg[i]=='body' and min(plane(*P[j]) for j in bf[i])>-.006]
        used=sorted({j for i in S for j in bf[i]}); top=P[used]; c=(top.max(0)+top.min(0))/2; r=(top.max(0)-top.min(0))/2; bz=eye.z+.045
        # a smooth crown around the skull: rings from the band to the button
        n=48;m=14;v=[];f=[]; rx,ry=r[0]+.011,r[1]+.010; cy=c[1]; top_z=top[:,2].max()+.014
        base=lambda y:bz+(y-eye.y)*.36
        for i in range(m+1):
            t=i/m; k=math.cos(t*math.pi/2)**.70 if t<1 else 0
            for j in range(n):
                a=2*math.pi*j/n; x=rx*math.sin(a)*k; y=cy+ry*math.cos(a)*k; z0=base(cy+ry*math.cos(a)); z=z0+(top_z-z0)*math.sin(t*math.pi/2)**.95; v.append((x+c[0],y,z))
        for i in range(m):
            for j in range(n): f.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
        mt=bpy.data.materials.new('cap'); mt.use_nodes=True; nt=mt.node_tree; I=nt.nodes['Principled BSDF'].inputs; I['Base Color'].default_value=(*col,1); I['Roughness'].default_value=.85; I['Sheen Weight'].default_value=.2
        x=nt.nodes.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value=700; b=nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.25; b.inputs['Distance'].default_value=.001; co=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(co.outputs['Object'],x.inputs['Vector']); nt.links.new(x.outputs['Fac'],b.inputs['Height']); nt.links.new(b.outputs[0],I['Normal'])
        def add(nm,v,f,mts,sub=1,th=.003,uv=None):
            me=bpy.data.meshes.new(nm); me.from_pydata(v,[],f); [me.materials.append(q) for q in mts]; me.polygons.foreach_set('use_smooth',[True]*len(f)); o=bpy.data.objects.new(nm,me); bpy.context.scene.collection.objects.link(o); o.parent=s.arm; g=o.vertex_groups.new(name='head'); g.add(list(range(len(v))),1,'REPLACE'); a=o.modifiers.new('a','ARMATURE'); a.object=s.arm
            if th: q=o.modifiers.new('t','SOLIDIFY'); q.thickness=th; q.offset=1
            if sub: q=o.modifiers.new('s','SUBSURF'); q.levels=0; q.render_levels=sub
            if uv: u=me.uv_layers.new(); [setattr(u.data[l.index],'uv',uv[l.vertex_index]) for l in me.loops]
            return o
        add('crown',v,f,[mt])
        # six stitched seams and the button
        for q in range(6):
            a=math.pi/6+q*math.pi/3; sv=[];sf=[]
            for i in range(m+1):
                t=i/m; k=math.cos(t*math.pi/2)**.70 if t<1 else 0; z0=base(cy+ry*math.cos(a)); z=z0+(top_z-z0)*math.sin(t*math.pi/2)**.95; e=.0045
                for d in (-1,1): sv.append((c[0]+(rx+.0035)*math.sin(a)*k+d*e*math.cos(a)*.5,cy+(ry+.0035)*math.cos(a)*k-d*e*math.sin(a)*.5,z+.0025*math.sin(t*math.pi/2)))
            for i in range(m): sf.append((2*i,2*i+1,2*i+3,2*i+2))
            add('seam',sv,sf,[mt],0,.001)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.009,location=(c[0],cy,top_z+.003)); o=bpy.context.object; o.scale=(1,1,.5); o.data.materials.append(mt); bpy.ops.object.transform_apply(location=True,scale=True); g=o.vertex_groups.new(name='head'); g.add(list(range(len(o.data.vertices))),1,'REPLACE'); a=o.modifiers.new('a','ARMATURE'); a.object=s.arm; o.parent=s.arm
        # curved brim
        v=[];f=[];nu,nw=20,8
        for i in range(nu+1):
            a=(i/nu-.5)*2*1.12; x0=rx*math.sin(a); y0=cy+ry*math.cos(a)
            for j in range(nw+1):
                q=j/nw; ln=.078*math.cos(a*1.18)**.55 if abs(a*1.18)<math.pi/2 else 0; x=x0*(1+.10*q*math.cos(a)); y=y0+ln*q; v.append((c[0]+x,y,base(y0)-.004-.020*q-.030*(x0/rx)**2*(.35+.65*q)))
        for i in range(nu):
            for j in range(nw): k=i*(nw+1)+j; f.append((k,k+1,k+nw+2,k+nw+1))
        add('brim',v,f,[mt],1,.004)
        # logo on the front panel
        v=[];f=[];uv=[]; w=.066; h=w*.374
        for i in range(9):
            for j in range(4):
                a=(i/8-.5)*w/ry*.98; zz=.030+h*j/3; t=.0; 
                th=None
                z0=base(cy+ry*math.cos(a)); tt=math.asin(min(1,(zz/(top_z-z0))**(1/.95)))/(math.pi/2); k=math.cos(tt*math.pi/2)**.70; v.append((c[0]-(rx+.0045)*math.sin(a)*k*-1,cy+(ry+.0045)*math.cos(a)*k+.0005,z0+zz)); uv.append((1-i/8,j/3))
        for i in range(8):
            for j in range(3): k=i*4+j; f.append((k,k+1,k+5,k+4))
        bm,_=cmat('capbadge',R0+'/../shop3d/badge.png',None,.7); add('capbadge',v,f,[bm],0,0,uv)
    def lens(s):
        L=lambda a,b:(s.H[a]-s.H[b]).length
        s.TH,s.SH,s.UA,s.FA=L('calf_l','thigh_l'),L('foot_l','calf_l'),L('lowerarm_l','upperarm_l'),L('hand_l','lowerarm_l'); s.hip=s.H['thigh_l'].z; s.ank=s.H['foot_l'].z; s.hw=abs(s.H['thigh_l'].x); s.scale=s.hip/.92
    def set(s,G,fr):
        """G: bone -> world 4x4 of the posed bone"""
        for k in s.order:
            pb=s.arm.pose.bones[k]; p=s.par[k]; M=(G[p]@s.rest[p].inverted()@s.rest[k]).inverted()@G[k] if p else s.rest[k].inverted()@G[k]
            l,q,_=M.decompose()
            if k in s.last and s.last[k].dot(q)<0: q.negate()
            s.last[k]=q.copy(); pb.rotation_quaternion=q; pb.keyframe_insert('rotation_quaternion',frame=fr)
            if k in('Root','pelvis'): pb.location=l; pb.keyframe_insert('location',frame=fr)
    def pose(s,fr,x,y,head,hip=None,feet=None,hands=None,lean=0,side=0,twist=0,nod=0,look=0,base=0,elb=None,foota=(0,0),curl=(.35,.35),palm=None,knee=None,toe=(0,0),wrist=(0,0)):
        """same body-frame convention as the first film: (right, forward, up); L = the person's left"""
        hip=s.hip-.012 if hip is None else hip
        R=Matrix.Rotation(-head,3,'Z'); O=V((x,y,base)); w=lambda p:O+R@V(p); D={}; Pt={}; G={}
        Rx=lambda a:Matrix.Rotation(-a,3,'X'); Rz=lambda a:Matrix.Rotation(-a,3,'Z')
        def put(k,M,pos=None):
            p=s.par[k]
            if pos is None: pos=Pt[p]+D[p]@(s.H[k]-s.H[p])
            D[k]=M; Pt[k]=pos; G[k]=(Matrix.Translation(pos)@M.to_4x4()@Matrix.Translation(-s.H[k]))@s.rest[k]
        Pl=w((0,0,hip))-R@V((0,s.H['thigh_l'].y,0)); 
        rr=s.H['Root']; put('Root',R,Pl+R@(rr-V((0,0,s.hip)))); T1=R@Rz(twist*-.35)@Rx(lean*.35)@Matrix.Rotation(side*.5,3,'Y'); put('pelvis',T1,Pl+R@(s.H['pelvis']-V((0,0,s.hip))))
        for k,a in (('spine_01',.55),('spine_02',.8),('spine_03',1.)): put(k,R@Rz(twist*(a*1.6-.6))@Rx(lean*a)@Matrix.Rotation(side*a,3,'Y'))
        put('neck_01',R@Rz(twist*.6+look*.45)@Rx(lean*.7+nod*.4)); put('head',R@Rz(twist*.4+look)@Rx(lean*.5+nod))
        for i,k in enumerate('LR'):
            sg=-1 if k=='L' else 1; b='_l' if k=='L' else '_r'
            hj=Pt['pelvis']+D['pelvis']@(s.H['thigh'+b]-s.H['pelvis']); ft=w(feet[k]) if feet else w((sg*.10,0,0)); fR=R@Matrix.Rotation(-sg*.10,3,'Z')@Matrix.Rotation(foota[i],3,'X')
            an=ft+fR@V((0,-.045,s.ank)); kn,an=ik(hj,an,s.TH,s.SH,R@V(knee[k] if knee else (sg*.10,1,0)))
            def bone(k2,a,b_,ref,c2):
                rd=s.H[c2]-s.H[k2]; M=(ref@minrot(rd,ref.inverted()@(b_-a)).to_matrix()); put(k2,M,a)
            bone('thigh'+b,hj,kn,R,'calf'+b); bone('calf'+b,kn,an,D['thigh'+b],'foot'+b); put('foot'+b,fR,an); put('ball'+b,fR@Matrix.Rotation(-toe[i],3,'X'))
            hd=w(hands[k]) if hands else None; cl=D['spine_03']
            if hd is not None:
                up=(R.inverted()@(hd-O)).z; raise_=max(0,min(1,(up-s.hip*1.35)/.5)); cl=cl@Matrix.Rotation(-sg*raise_*.2,3,'Y')
            put('clavicle'+b,cl); sj=Pt['clavicle'+b]+cl@(s.H['upperarm'+b]-s.H['clavicle'+b])
            if hd is None: hd=sj+D['spine_03']@V((sg*.10,.05,-(s.UA+s.FA)*.985))
            el,hd=ik(sj,hd,s.UA,s.FA,R@V(elb[k] if elb else (sg*.5,-1,-.3)))
            bone('upperarm'+b,sj,el,D['spine_03'],'lowerarm'+b); bone('lowerarm'+b,el,hd,D['upperarm'+b],'hand'+b)
            H=D['lowerarm'+b]; hdir=(s.H['middle_01'+b]-s.H['hand'+b]).normalized(); acr=(s.H['index_01'+b]-s.H['pinky_01'+b]).normalized(); pn=(hdir.cross(acr)*-sg).normalized()   # out of the palm
            if palm and palm.get(k):
                pd,pp,amt=palm[k]; a=R@V(pd).normalized(); n=R@V(pp); n=(n-a*n.dot(a)).normalized(); src=Matrix((hdir,pn,hdir.cross(pn))).transposed(); dst=Matrix((a,n,a.cross(n))).transposed(); tq=(dst@src.inverted()).to_quaternion(); hq=H.to_quaternion(); H=hq.slerp(tq,amt).to_matrix()
                # share the turn with the forearm so the wrist does not wring
                fa=(hd-el).normalized(); q=(H@D['lowerarm'+b].inverted()).to_quaternion(); pr=V((q.x,q.y,q.z)).dot(fa); tw=Q((q.w,*(fa*pr))); 
                if tw.magnitude>1e-6: tw.normalize(); put('lowerarm'+b,Q().slerp(tw,.5).to_matrix()@D['lowerarm'+b],el)
            put('hand'+b,H,hd); ax=hdir.cross(pn).normalized(); c=curl[i]
            for fi,fk in enumerate(('index','middle','ring','pinky')):
                M=H
                for j,a in ((1,.75),(2,1.0),(3,.65)): M=M@Matrix.Rotation(c*a*(1+.08*fi),3,ax); put(f'{fk}_0{j}{b}',M)
            M=H
            for j in (1,2,3): M=M@Matrix.Rotation(c*.38,3,(ax+hdir*.8*-sg*0).normalized()); put(f'thumb_0{j}{b}',M)
        s.G=G; s.D=D; s.Pt=Pt; s.set(G,fr)
