# Thai-market cars (CC BY models): loaded, stood on the ground facing +y at real size, wheels cut free so they roll
import bpy,bmesh,math,os
import numpy as np
from mathutils import Vector as V, Matrix
R0=os.path.dirname(os.path.abspath(__file__)); HID=[]
def raw(n,length,flip=True,skip=()):
    a=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{R0}/cars/{n}.glb'); new=[o for o in bpy.data.objects if o not in a]; bpy.context.view_layer.update()
    ms=[o for o in new if o.type=='MESH' and not any(s in o.name for s in skip)]; out=[]
    for o in ms:
        me=o.data.copy(); me.transform(o.matrix_world)
        if o.matrix_world.determinant()<0: me.flip_normals()
        out.append((o.name,me))
    for o in new: bpy.data.objects.remove(o,do_unlink=True)
    return out,length,flip
def ext(l): C=np.concatenate([co(m) for _,m in l]); return C.min(0),C.max(0)
def co(me): a=np.zeros(len(me.vertices)*3,'f'); me.vertices.foreach_get('co',a); return a.reshape(-1,3)
def load(n,length,flip=True,skip=(),keep=None):
    l,_,_=raw(n,length,flip,skip)
    if keep: l=[x for x in l if keep(x)]
    lo,hi=ext(l); d=hi-lo; k=length/max(d[0],d[1]); c=(lo+hi)/2
    M=Matrix.Rotation(math.pi if flip else 0,4,'Z')@(Matrix.Rotation(math.pi/2,4,'Z') if d[0]>d[1] else Matrix())@Matrix.Scale(k,4)@Matrix.Translation((-c[0],-c[1],-lo[2]))
    for _,m in l: m.transform(M)
    return l
def hubs(l,tyre=None):
    C=np.concatenate([co(m) for _,m in l if tyre is None or any(tyre in (x.name if x else '') for x in m.materials)]); g=C[C[:,2]<.03]; out=[]
    for sx in (-1,1):
        for sy in (1,-1):
            q=g[(g[:,0]*sx>.3)&(g[:,1]*sy>.3)]; out.append((q[:,0].mean(),(q[:,1].min()+q[:,1].max())/2))
    return out                                                  # FL FR.. order: (left,front),(left,rear),(right,front),(right,rear)
def split(l,hub,R,xin,mats=None):
    """body meshes + per-wheel meshes (hub at the origin)"""
    body=[];wh=[[] for _ in hub]
    for n,m in l:
        C=co(m); bm0=np.zeros(len(m.vertices),int)-1
        for i,(hx,hy) in enumerate(hub):
            s=np.sign(hx); r=np.hypot(C[:,1]-hy,C[:,2]-R); bm0[(r<R*1.025)&(C[:,0]*s>xin)]=i
        ok=[mats is None or any(q in (x.name if x else '') for q in mats) for x in m.materials] or [True]
        F=np.array([bm0[p.vertices[0]] if ok[min(p.material_index,len(ok)-1)] and len({bm0[v] for v in p.vertices})==1 else -1 for p in m.polygons])
        for i in [-1]+list(range(len(hub))):
            if not (F==i).any(): continue
            b=bmesh.new(); b.from_mesh(m); b.faces.ensure_lookup_table(); bmesh.ops.delete(b,geom=[f for f in b.faces if F[f.index]!=i],context='FACES'); q=bpy.data.meshes.new(m.name)
            for x in m.materials: q.materials.append(x)
            b.to_mesh(q); b.free()
            if i>=0: q.transform(Matrix.Translation((-hub[i][0],-hub[i][1],-R))); wh[i].append(q)
            else: body.append(q)
    return body,wh
def straighten(ms):
    """undo a baked-in steering angle: the axle is the thinnest direction of the tyre"""
    C=np.concatenate([co(m) for m in ms]); X=C[:,:2]-C[:,:2].mean(0); w,v=np.linalg.eigh(X.T@X); a=v[:,0]; a=a*np.sign(a[0]); ang=math.atan2(a[1],a[0])
    for m in ms: m.transform(Matrix.Rotation(-ang,4,'Z'))
    return math.degrees(ang)

def clean(ms,ang=32):
    """weld the split vertices and rebuild the shading so panels read flat instead of dented"""
    for m in ms:
        b=bmesh.new(); b.from_mesh(m); bmesh.ops.remove_doubles(b,verts=b.verts,dist=.0006); bmesh.ops.dissolve_degenerate(b,edges=b.edges,dist=.0004)
        for f in b.faces: f.smooth=True
        for e in b.edges: e.smooth=not(len(e.link_faces)==2 and e.calc_face_angle(0)>math.radians(ang)) if len(e.link_faces)==2 else True
        b.to_mesh(m); b.free()
        if m.has_custom_normals:
            a=m.attributes.get('custom_normal')
            if a: m.attributes.remove(a)
    return ms
