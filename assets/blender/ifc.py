"""Metre-scale architectural solids. Plans use campus (X,Z), elevations use Y.
Run any entry point with blender -b -P path/to/Id.py. Set IFC_OUT to override output.
"""
import bpy, bmesh, os, json
from math import *
from mathutils import Vector
from pathlib import Path
from collections import defaultdict

parts = defaultdict(list)
palette = {}
out = Path(os.environ.get("IFC_OUT", Path(__file__).resolve().parents[2] / "studio/uploads" if len(Path(__file__).resolve().parents)>2 else "/content/out"))
out.mkdir(parents=True, exist_ok=True)

def material(key, kind, rgb, reflectance=0):
    palette[key] = dict(material=kind, color=rgb, reflectance=reflectance, transparency=0)

def solid(key, verts, faces):
    parts[key].append((verts, faces))

def ring(n, r, x=0, z=0, a=0):
    return [(x+r*cos(a+i*tau/n), z+r*sin(a+i*tau/n)) for i in range(n)]

def rect(w,d,x=0,z=0,cut=0):
    a,b=w/2,d/2
    if cut:
        return [(x+u,z+v) for u,v in [(-a+cut,-b),(a-cut,-b),(a,-b+cut),(a,b-cut),(a-cut,b),(-a+cut,b),(-a,b-cut),(-a,-b+cut)]]
    return [(x+i*a,z+j*b) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]

def rotate(p,a,center=(0,0)):
    x,z=p
    return (center[0]+cos(a)*x-sin(a)*z,center[1]+sin(a)*x+cos(a)*z)

def loft(key, levels, triangulate=False):
    # The mesh is closed at both ends. Adjacent contours have corresponding vertices.
    n=len(levels[0][1])
    verts=[(x,z,h) for h,pts in levels for x,z in pts]
    faces=[list(reversed(range(n))),list(range(len(verts)-n,len(verts)))]
    for k in range(len(levels)-1):
        for i in range(n):
            a=k*n+i; b=k*n+(i+1)%n
            if triangulate: faces.extend([(a,b,b+n),(b+n,a+n,a)])
            else: faces.append((a,b,b+n,a+n))
    solid(key,verts,faces)

def slab(key,p,base,top):
    loft(key,[(base,p),(top,p)])

def box(key,x,z,w,d,base,top,cut=0):
    slab(key,rect(w,d,x,z,cut),base,top)

def beam(key,p,q,w,d=None):
    """Rectangular section. First side is horizontal, second lies in vertical plane."""
    u=Vector(p);v=Vector(q);t=(v-u).normalized()
    s=Vector((-t.y,t.x,0)).normalized() if abs(t.z)<.999999 else Vector((1,0,0))
    b=t.cross(s).normalized()*(d or w)/2
    s*=w/2
    verts=[tuple(c+i*s+j*b) for c in (u,v) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    solid(key,verts,[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)])

def edges(p):
    return zip(p,p[1:]+p[:1])

def line(key,p,h,w,d=None):
    for a,b in edges(p): beam(key,(*a,h),(*b,h),w,d)

def facade(key,side,x,z,w,d,base,top,center=(0,0)):
    # side 0 faces +Z. Each subsequent rotation is +90 degrees in plan.
    u,v=rotate((x,z),side*pi/2,center)
    if side%2: w,d=d,w
    box(key,u,v,w,d,base,top)

def export(name,origin,feature):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1
    for key, items in parts.items():
        spec=palette[key]
        mat=bpy.data.materials.new(key)
        mat.diffuse_color=[((c/255+.055)/1.055)**2.4 if c>10 else c/3294.6 for c in spec['color']]+[1]
        mat.metallic=.5 if spec['material']=='Metal' else .04
        mat.roughness=.24 if spec['material']=='Glass' else .54
        # glTF reads the BSDF sockets, independent of the viewport colour.
        mat.use_backface_culling=True
        bsdf=next(node for node in mat.node_tree.nodes if node.type=='BSDF_PRINCIPLED')
        bsdf.inputs['Base Color'].default_value=mat.diffuse_color
        bsdf.inputs['Metallic'].default_value=mat.metallic
        bsdf.inputs['Roughness'].default_value=mat.roughness
        chunks=[[]];count=0
        for vs,fs in sorted(items,key=lambda pair:min(p[2] for p in pair[0])):
            tris=sum(len(f)-2 for f in fs)
            if count+tris>14800:
                chunks.append([]);count=0
            chunks[-1].append((vs,fs)); count+=tris
        for i,chunk in enumerate(chunks,1):
            label=f'{name}_{key}'+(f'_Part{i}' if len(chunks)>1 else '')
            vertices=[];faces=[]
            for vs,fs in chunk:
                offset=len(vertices)
                vertices.extend((x,-z,y) for x,z,y in vs)
                faces.extend(tuple(offset+j for j in reversed(f)) for f in fs)
            mesh=bpy.data.meshes.new(label)
            mesh.from_pydata(vertices,[],faces)
            bm=bmesh.new(); bm.from_mesh(mesh)
            assert all(e.is_manifold for e in bm.edges),label
            bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
            bmesh.ops.triangulate(bm,faces=list(bm.faces))
            assert all(f.calc_area()>1e-7 for f in bm.faces),label
            bm.to_mesh(mesh);bm.free()
            mesh.update()
            assert not mesh.validate(),label
            mesh.materials.append(mat)
            scene.collection.objects.link(bpy.data.objects.new(label,mesh))
    bpy.ops.export_scene.gltf(filepath=str(out/(name+'.glb')),export_format='GLB',export_yup=True,export_cameras=False,export_lights=False,export_texcoords=False,export_normals=True)
    (out/(name+'.json')).write_text(json.dumps(dict(origin_m=origin,orientation_check=feature,materials={k:palette[k] for k in parts})))

def rounded(w,d,r,x=0,z=0,segments=5):
    pts=[]
    for j,(sx,sz) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
        for i in range(segments+1):
            a=(j+i/segments)*pi/2
            pts.append((x+sx*(w/2-r)+r*cos(a),z+sz*(d/2-r)+r*sin(a)))
    return pts
