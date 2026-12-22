# -*- coding: utf-8 -*-
"""
RTS Human Peasant - Blender procedural starter
Target: Blender 5.3.1 (v0.7.3 measured cranial fit, integrated head/neck, fitted gear and forged axe)
Creates:
  output/Human_Peasant.blend
  output/Human_Peasant.glb

IMPORTANT:
Procedural refinement based on the approved reference, not image-to-3D reconstruction.
Custom loft geometry and selected blended joint weights; visual testing required.
"""

import bpy
import math
import os
import sys
import json
import struct
from mathutils import Vector

# ---------------------------------------------------------------------------
# Paths and scene setup
# ---------------------------------------------------------------------------

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(SCRIPT_DIR, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

BLEND_PATH = os.path.join(OUTPUT_DIR, "Human_Peasant.blend")
GLB_PATH = os.path.join(OUTPUT_DIR, "Human_Peasant.glb")

def log(message):
    print("[RTS Peasant] " + str(message), flush=True)

def deselect_all():
    bpy.ops.object.select_all(action='DESELECT')

def activate(obj):
    deselect_all()
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    # Remove unused meshes/materials/actions for a clean deterministic build.
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials,
                       bpy.data.actions, bpy.data.armatures, bpy.data.cameras,
                       bpy.data.lights):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)

def make_material(name, color, roughness=0.92, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    # Blender 5.x creates a material node tree by default. Enable nodes only
    # on older versions if needed, avoiding the 5.x deprecation warning.
    if mat.node_tree is None:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
    return mat

def create_materials():
    return {
    "skin": make_material("Skin - warm", (0.58, 0.32, 0.19)),
    "shirt": make_material("Shirt - cream", (0.82, 0.75, 0.58)),
    "blue": make_material("Tabard - peasant blue", (0.028, 0.082, 0.29)),
    "blue_light": make_material("Tabard edge blue", (0.065, 0.17, 0.39)),
    "gold": make_material("Gold trim", (0.66, 0.40, 0.095), metallic=0.16),
    "embroidery_gold": make_material("Muted gold embroidery thread", (0.62, 0.39, 0.12), roughness=0.78, metallic=0.08),
    "face_crease": make_material("Facial crease and nostril shadow", (0.39, 0.19, 0.12), roughness=0.92),
    "leather": make_material("Leather - brown", (0.20, 0.095, 0.045)),
    "glove_leather": make_material("Glove leather - dark worn brown", (0.105, 0.047, 0.022), .88),
    "thread": make_material("Waxed linen stitching", (0.48, 0.30, 0.13), .92),
    "leather_light": make_material("Leather highlights", (0.34, 0.18, 0.075)),
    "pants": make_material("Trousers - dark brown", (0.075, 0.045, 0.030), roughness=0.92),
    "boots": make_material("Boots", (0.12, 0.060, 0.032), roughness=0.88),
    "hair": make_material("Hair and beard", (.075, 0.038, 0.021)),
    "cap": make_material("Work cap", (0.48, 0.40, 0.29)),
    "metal": make_material("Axe steel", (0.23, 0.25, 0.28), roughness=0.49, metallic=0.68),
    "eye": make_material("Eyes", (0.025, 0.018, 0.012)),
    "eye_white": make_material("Eye whites", (.57,.52,.43)),
    "iris": make_material("Brown iris", (.22,.10,.035)),
    "skin_shadow": make_material("Warm skin shadows", (.35,.16,.08)),
    "hair_light": make_material("Beard highlights", (.135,.062,.028)),
    "shirt_shadow": make_material("Folded linen", (.65,.57,.43)),
    "cap_shadow": make_material("Cap seams", (.42,.31,.18)),
    "sole": make_material("Boot sole", (.045,.035,.028)),
    "rope": make_material("Hemp rope", (.48,.29,.095)),
    "wood": make_material("Axe ash wood", (.31,.15,.06)),
    "steel_edge": make_material("Polished steel edge", (.40,.43,.46), .42,.75),
    "axe_steel": make_material("Forged axe dark steel", (.19,.19,.18), .52,.72),
    "axe_edge": make_material("Sharpened axe edge", (.36,.37,.37), .39,.83),
    "axe_rivet": make_material("Old brass axe rivet", (.37,.21,.08), .54,.72),
    }

MAT = {}
PARTS = []

def finish_part(obj, material, bone_name):
    if material:
        obj.data.materials.append(material)
    # Bake transforms so all joined parts share a common origin.
    activate(obj)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if bone_name:
        vg = obj.vertex_groups.new(name=bone_name)
        if len(obj.data.vertices):
            vg.add([v.index for v in obj.data.vertices], 1.0, 'REPLACE')
    PARTS.append(obj)
    return obj

def add_sphere(name, location, scale, material, bone_name,
               segments=16, rings=10):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments, ring_count=rings, radius=1.0, location=location
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    return finish_part(obj, material, bone_name)

def add_cube(name, location, scale, material, bone_name, bevel=0.025):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    activate(obj)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if bevel and bevel > 0:
        mod = obj.modifiers.new("Soft stylized edges", 'BEVEL')
        mod.width = bevel
        mod.segments = 2
        try:
            bpy.ops.object.modifier_apply(modifier=mod.name)
        except Exception:
            # Keeping the unapplied bevel modifier is acceptable for the .blend;
            # the GLB exporter can evaluate it when exporting.
            pass
    if material:
        obj.data.materials.append(material)
    if bone_name:
        vg = obj.vertex_groups.new(name=bone_name)
        vg.add([v.index for v in obj.data.vertices], 1.0, 'REPLACE')
    PARTS.append(obj)
    return obj

def add_cylinder(name, p1, p2, radius, material, bone_name,
                 vertices=12, radius2=None):
    a = Vector(p1)
    b = Vector(p2)
    direction = b - a
    length = direction.length
    mid = (a + b) * 0.5
    if radius2 is None:
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=vertices, radius=radius, depth=length, location=mid
        )
    else:
        bpy.ops.mesh.primitive_cone_add(
            vertices=vertices, radius1=radius, radius2=radius2,
            depth=length, location=mid
        )
    obj = bpy.context.object
    obj.name = name
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = direction.to_track_quat('Z', 'Y')
    return finish_part(obj, material, bone_name)

# ---------------------------------------------------------------------------
# Armature
# ---------------------------------------------------------------------------

def create_armature():
    bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
    arm = bpy.context.object
    arm.name = "HumanPeasant_Rig"
    arm.data.name = "HumanPeasant_Armature"
    edit = arm.data.edit_bones

    for bone in list(edit):
        edit.remove(bone)

    bones = {}

    def bone(name, head, tail, parent=None, connected=False):
        b = edit.new(name)
        b.head = head
        b.tail = tail
        b.use_deform = True
        if parent:
            b.parent = bones[parent]
            b.use_connect = connected
        bones[name] = b
        return b

    bone("root", (0, 0, 0.05), (0, 0, 0.90))
    bone("pelvis", (0, 0, 0.90), (0, 0, 1.25), "root", True)
    bone("spine", (0, 0, 1.25), (0, 0, 1.65), "pelvis", True)
    bone("chest", (0, 0, 1.65), (0, 0, 2.00), "spine", True)
    bone("neck", (0, 0, 2.00), (0, 0, 2.20), "chest", True)
    bone("head", (0, 0, 2.20), (0, 0, 2.58), "neck", True)

    for side,sign in [('L',1),('R',-1)]:
        bone("upper_arm."+side, (sign*.42,0,1.96), (sign*.65,0,1.65), "chest")
        bone("forearm."+side, (sign*.65,0,1.65), (sign*.83,-.025,1.34), "upper_arm."+side, True)
        bone("hand."+side, (sign*.83,-.025,1.34), (sign*.90,-.065,1.17), "forearm."+side, True)
        bone("thigh."+side, (sign*.26,0,1.10), (sign*.32,0,.62), "pelvis")
        bone("shin."+side, (sign*.32,0,.62), (sign*.332,0,.17), "thigh."+side, True)
        bone("foot."+side, (sign*.332,0,.17), (sign*.332,-.23,.10), "shin."+side)

    bpy.ops.object.mode_set(mode='OBJECT')
    arm.show_in_front = True
    arm.data.display_type = 'OCTAHEDRAL'
    return arm

# ---------------------------------------------------------------------------
# Character geometry
# Front of character is toward -Y. Character height is about 2.8 Blender units.
# Selected joints use blended ring weights; rigid accessories use one bone.
# ---------------------------------------------------------------------------

# Sculpted ring surfaces, with interpolated skin weights across joint rings.
def loft(name, start, end, sections, material, n=20, smooth=True):
    a,b=Vector(start),Vector(end)
    axis=(b-a).normalized()
    u=Vector((1,0,0)); u=u-axis*u.dot(axis)
    if u.length<0.01: u=Vector((0,1,0)); u=u-axis*u.dot(axis)
    u.normalize(); v=axis.cross(u).normalized()
    verts=[]; faces=[]; weights=[]
    for t,rx,ry,offset,group in sections:
        center=a+(b-a)*t+Vector(offset)
        for j in range(n):
            theta=2*math.pi*j/n
            # Add subtle asymmetric folds to cloth and leather without changing rig weights.
            ripple=0.0
            if any(k in name for k in ('Trouser and knee','Leather boot shaft','Rolled shirt sleeve','Arm muscles','Leather glove cuff')):
                amp=.045 if material in ('pants','shirt','leather') else .022
                ripple=amp*(.55*math.sin(5*theta+9*t)+.30*math.sin(9*theta-16*t)+.15*math.cos(3*theta+22*t))
            verts.append(tuple(center+u*(rx*(1+ripple)*math.cos(theta))+v*(ry*(1+ripple)*math.sin(theta))))
            weights.append(group)
    for k in range(len(sections)-1):
        for j in range(n):
            j2=(j+1)%n
            faces.append((k*n+j,k*n+j2,(k+1)*n+j2,(k+1)*n+j))
    faces.extend([tuple(reversed(range(n))),tuple(range((len(sections)-1)*n,len(sections)*n))])
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob)
    me.materials.append(MAT[material])
    for f in me.polygons: f.use_smooth=smooth and len(f.vertices)==4
    groups={}
    for i,w in enumerate(weights):
        if isinstance(w,str): w={w:1.0}
        if abs(sum(w.values())-1)>1e-6: raise ValueError('Bad weight sum: '+name)
        for key,value in w.items():
            if key not in groups: groups[key]=ob.vertex_groups.new(name=key)
            groups[key].add([i],value,'REPLACE')
    PARTS.append(ob)
    return ob


def rings_z(name, x,y, rows, mat,n=24):
    z0=rows[0][0]; z1=rows[-1][0]
    return loft(name,(x,y,z0),(x,y,z1),[((z-z0)/(z1-z0),rx,ry,(0,dy,0),w) for z,rx,ry,dy,w in rows],mat,n)


def ell(name,xyz,sc,mat,bone,segments=20):
    ob=add_sphere(name,xyz,sc,MAT[mat],bone,segments,12)
    for f in ob.data.polygons: f.use_smooth=True
    return ob


def box(name,xyz,sc,mat,bone,bevel=.018):
    return add_cube(name,xyz,sc,MAT[mat],bone,bevel)


def rod(name,a,b,r,mat,bone,r2=None):
    return add_cylinder(name,a,b,r,MAT[mat],bone,12,r2)


def path_tube(name, points, radius, mat, bone):
    # Closed or open curves are built as an actual mesh for reliable GLB export.
    cv=bpy.data.curves.new(name,'CURVE'); cv.dimensions='3D'; cv.bevel_depth=radius; cv.bevel_resolution=2; cv.resolution_u=8
    spl=cv.splines.new('POLY'); spl.points.add(len(points)-1)
    for p,xyz in zip(spl.points,points): p.co=(*xyz,1)
    ob=bpy.data.objects.new(name,cv); bpy.context.collection.objects.link(ob)
    activate(ob); bpy.ops.object.convert(target='MESH')
    ob=bpy.context.object
    return finish_part(ob,MAT[mat],bone)



def tapered_path_tube(name, points, radii, mat, bone, radius=.004):
    """A real tapered curve strand converted to a GLB-safe mesh."""
    if len(points) != len(radii) or len(points) < 2: raise ValueError("Tapered strand requires matching points/radii")
    cv=bpy.data.curves.new(name,'CURVE');cv.dimensions='3D';cv.bevel_depth=radius;cv.bevel_resolution=3;cv.resolution_u=12;cv.use_fill_caps=True
    spl=cv.splines.new('POLY');spl.points.add(len(points)-1)
    for p,xyz,r in zip(spl.points,points,radii):p.co=(*xyz,1);p.radius=float(r)
    ob=bpy.data.objects.new(name,cv);bpy.context.collection.objects.link(ob);activate(ob);bpy.ops.object.convert(target='MESH')
    return finish_part(bpy.context.object,MAT[mat],bone)


def stitch_dashes(name, points, spacing=.024, dash=.010, radius=.0017, mat='thread', bone='pelvis'):
    """Create individually separated thread stitches along a polyline."""
    pts=[Vector(p) for p in points]
    if len(pts)<2:return None
    seg=[];total=0.0
    for a,b in zip(pts,pts[1:]):
        length=(b-a).length;seg.append((total,total+length,a,b));total+=length
    if total<=1e-6:return None
    def at(distance):
        d=max(0.,min(total,distance))
        for lo,hi,a,b in seg:
            if lo<=d<=hi:return a.lerp(b,(d-lo)/max(1e-8,hi-lo))
        return pts[-1]
    cv=bpy.data.curves.new(name,'CURVE');cv.dimensions='3D';cv.bevel_depth=radius;cv.bevel_resolution=2;cv.resolution_u=2;cv.use_fill_caps=True
    d=0.0;count=0
    while d<total:
        end=min(total,d+dash)
        if end-d>0.002:
            spl=cv.splines.new('POLY');spl.points.add(1);spl.points[0].co=(*at(d),1);spl.points[1].co=(*at(end),1);count+=1
        d+=spacing
    if not count:bpy.data.curves.remove(cv);return None
    ob=bpy.data.objects.new(name,cv);bpy.context.collection.objects.link(ob);activate(ob);bpy.ops.object.convert(target='MESH')
    return finish_part(bpy.context.object,MAT[mat],bone)


def plate(name,points,thick,mat,bone):
    # Points are ordered around a front-facing (XZ) silhouette. Extrude along Y.
    n=len(points); verts=list(points)+[(x,y+thick,z) for x,y,z in points]
    # Determine winding in XZ; front normals must point -Y.
    area=sum(points[i][0]*points[(i+1)%n][2]-points[(i+1)%n][0]*points[i][2] for i in range(n))
    order=list(range(n)) if area>0 else list(reversed(range(n)))
    faces=[tuple(order),tuple(i+n for i in reversed(order))]
    for i,j in zip(order,order[1:]+order[:1]): faces.append((j,i,i+n,j+n))
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob)
    return finish_part(ob,MAT[mat],bone)


# v0.5.0: one connected anatomical quad cage; clothes extracted from it.
# No final body or facial features assembled from independent primitive solids.
def build_character():
    import bmesh
    from mathutils.bvhtree import BVHTree
    V=[]; W=[]; F=[]; R=[]
    N=48
    def add(p,w):
        if isinstance(w,str): w={w:1.0}
        V.append(Vector(p));W.append(w);return len(V)-1
    def face(ids,region):
        F.append(tuple(ids));R.append(region)
    def bridge(a,b,region):
        if len(a)!=len(b): raise RuntimeError('Ring mismatch')
        for i in range(len(a)):
            j=(i+1)%len(a);face((a[i],a[j],b[j],b[i]),region)
    def mix(a,b,t): return {a:1-t,b:t}
    # Pelvis, abdominal wall, rib cage, clavicle, neck and cranium share loops.
    # Front = -Y. Each ring is an anatomical section, not a separate object.
    rows=[
        (1.10,.39,.225,0,'pelvis'),(1.20,.405,.235,0,'pelvis'),
        (1.34,.355,.237,-.005,mix('pelvis','spine',.20)),
        (1.46,.345,.235,-.006,mix('pelvis','spine',.55)),
        (1.58,.390,.265,-.005,'spine'),(1.70,.448,.288,-.006,mix('spine','chest',.65)),
        (1.82,.505,.291,0,'chest'),(1.94,.483,.272,.007,'chest'),
        (2.035,.370,.220,.012,'chest'),(2.10,.218,.155,.004,mix('chest','neck',.65)),
        (2.18,.135,.122,0,'neck'),(2.22,.140,.125,-.008,mix('neck','head',.70)),
        (2.245,.176,.146,-.025,'head'),(2.28,.202,.168,-.018,'head'),
        (2.32,.223,.181,-.008,'head'),(2.36,.232,.190,0,'head'),
        (2.40,.224,.189,.003,'head'),(2.44,.218,.187,.003,'head'),
        (2.47,.223,.186,.003,'head'),(2.50,.218,.182,.004,'head'),
        (2.54,.214,.176,.008,'head'),(2.58,.199,.166,.010,'head'),
        (2.62,.158,.140,.010,'head'),(2.65,.095,.085,.008,'head'),
        (2.665,.030,.030,.008,'head')]
    def gauss(x,z,cx,cz,sx,sz):
        return math.exp(-((x-cx)/sx)**2-((z-cz)/sz)**2)
    def face_y(x,z,theta,ry,cy):
        front=max(0.,-math.sin(theta))**2
        # Brow, inset orbits, cheekbones, nasal bridge and tip, muzzle, chin:
        # displacement of the same continuous skin surface.
        a=abs(x)
        delta=(.028*gauss(a,z,.105,2.491,.075,.035)
            -.039*gauss(a,z,.105,2.458,.052,.025)
            +.030*gauss(a,z,.145,2.392,.068,.049)
            +.090*gauss(x,z,0,2.427,.047,.071)
            +.078*gauss(x,z,0,2.382,.061,.030)
            +.023*gauss(a,z,.041,2.365,.024,.023)
            +.018*gauss(x,z,0,2.326,.082,.026)
            -.013*gauss(x,z,0,2.309,.093,.009)
            +.017*gauss(x,z,0,2.270,.085,.025))
        return cy+ry*math.sin(theta)-front*delta
    rings=[]
    for z,rx,ry,cy,w in rows:
        ring=[]
        for j in range(N):
            t=2*math.pi*j/N;x=rx*math.cos(t)
            # Subtle chest volume and scapula on the anatomical cage.
            y=cy+ry*math.sin(t)
            if 1.57<=z<=2.035:
                y-=max(0.,-math.sin(t))*.025*gauss(abs(x),z,.19,1.84,.18,.16)
                y+=max(0.,math.sin(t))*.019*gauss(abs(x),z,.20,1.87,.18,.15)
            if z>=2.245: y=face_y(x,z,t,ry,cy)
            ring.append(add((x,y,z),w))
        rings.append(ring)
    # Remove two side patches and connect their open borders to the arm loops.
    low,high=5,8
    holes=[(0,4),(N//2,4)]
    for k in range(len(rows)-1):
        for j in range(N):
            if low<=k<high and any(((j-(c-h))%N)<2*h for c,h in holes): continue
            j2=(j+1)%N
            region='pelvis' if k<=2 else 'torso' if k<9 else 'neck' if k<11 else 'head'
            face((rings[k][j],rings[k][j2],rings[k+1][j2],rings[k+1][j]),region+':'+str(k))
    face(rings[-1],'head:cap')
    def branch_ring(boundary,center,axis,rx,ry,w,mod=None):
        axis=Vector(axis).normalized(); center=Vector(center)
        u=Vector((0,1,0));u=(u-axis*u.dot(axis)).normalized()
        v=axis.cross(u).normalized()
        # Preserve the boundary winding and phase to prevent a twisted limb.
        projected=[Vector(((V[i]-center).dot(u),(V[i]-center).dot(v))) for i in boundary]
        area=sum(p.x*q.y-p.y*q.x for p,q in zip(projected,projected[1:]+projected[:1]))
        direction=1 if area>=0 else -1
        phase=math.atan2(projected[0].y,projected[0].x)
        out=[]
        for j in range(len(boundary)):
            t=phase+direction*2*math.pi*j/len(boundary)
            p=center+rx*math.cos(t)*u+ry*math.sin(t)*v
            if mod: p=mod(p,t)
            out.append(add(p,w))
        return out
    for side,sign,c in [('L',1,0),('R',-1,N//2)]:
        up='upper_arm.'+side;fore='forearm.'+side;hand='hand.'+side
        h=4;js=[(c-h+j)%N for j in range(2*h+1)]
        boundary=[rings[low][j] for j in js]
        boundary += [rings[k][js[-1]] for k in range(low+1,high+1)]
        boundary += [rings[high][j] for j in js[-2::-1]]
        boundary += [rings[k][js[0]] for k in range(high-1,low,-1)]
        # The branch is a shoulder-to-hand skin surface with a bent anatomical axis.
        for idx in boundary:
            x,y,z=V[idx]
            W[idx]=mix('chest',up,.24 if z>1.80 else .38)
        axis=(sign*.25,-.02,-.33)
        specs=[
          ((sign*.485,0,1.887),.148,.177,mix('chest',up,.65),'sleeve'),
          ((sign*.557,-.003,1.79),.176,.178,up,'sleeve'),
          ((sign*.611,-.004,1.70),.152,.156,mix(up,fore,.24),'sleeve'),
          ((sign*.65,-.009,1.65),.142,.145,mix(up,fore,.50),'arm'),
          ((sign*.699,-.025,1.573),.187,.183,mix(up,fore,.82),'arm'),
          ((sign*.755,-.024,1.49),.157,.161,fore,'arm'),
          ((sign*.795,-.020,1.405),.111,.113,mix(fore,hand,.12),'glove'),
          ((sign*.83,-.024,1.34),.087,.092,mix(fore,hand,.50),'glove'),
          ((sign*.87,-.040,1.265),.109,.115,mix(fore,hand,.87),'glove'),
          ((sign*.899,-.063,1.19),.105,.100,hand,'glove'),
          ((sign*.905,-.078,1.135),.081,.077,hand,'glove'),
          ((sign*.894,-.084,1.10),.035,.045,hand,'glove')]
        prev=boundary
        for i,(center,rx,ry,w,tag) in enumerate(specs):
            # Palm and bent fingers have a sculpted profile; no individual spheres.
            def hand_shape(p,t):
                if i>=9:
                    p.y-=.012*math.cos(4*t)
                    p.z+=.012*math.cos(4*t)
                return p
            nxt=branch_ring(prev,center,axis,rx,ry,w,hand_shape)
            bridge(prev,nxt,tag+':'+side+':'+str(i));prev=nxt
        face(prev,'glove:'+side+':tip')
    # Split the pelvis at a shared crotch seam. Both legs use the SAME
    # inner seam vertices, so the anatomical body is one watertight shell.
    top=rings[0]
    seam=[top[N//4]]
    for k in range(1,7):
        t=k/7
        seam.append(add((0,.225*(1-2*t),1.10-.116*math.sin(math.pi*t)),'pelvis'))
    seam.append(top[3*N//4])
    pos=[top[j%N] for j in range(3*N//4,N+N//4+1)]+seam[1:-1]
    neg=[top[j] for j in range(N//4,3*N//4+1)]+seam[-2:0:-1]
    for side,sign,boundary in [('L',1,pos),('R',-1,neg)]:
        th='thigh.'+side;sh='shin.'+side;ft='foot.'+side
        specs=[
            ((sign*.235,.005,1.016),.222,.192,mix('pelvis',th,.57),'pants'),
            ((sign*.277,.012,.92),.215,.205,th,'pants'),
            ((sign*.302,.014,.80),.197,.190,th,'pants'),
            ((sign*.316,.014,.70),.176,.181,mix(th,sh,.23),'pants'),
            ((sign*.319,.009,.62),.164,.170,mix(th,sh,.50),'pants'),
            ((sign*.321,.018,.53),.158,.165,mix(th,sh,.83),'pants'),
            ((sign*.325,.026,.43),.162,.169,sh,'boot'),
            ((sign*.330,.018,.34),.135,.143,sh,'boot'),
            ((sign*.331,.003,.25),.106,.112,mix(sh,ft,.33),'boot'),
            ((sign*.332,-.034,.175),.150,.131,mix(sh,ft,.75),'boot'),
            ((sign*.332,-.105,.115),.218,.155,ft,'boot'),
            ((sign*.332,-.115,.061),.236,.160,ft,'boot'),
            ((sign*.332,-.115,.035),.226,.156,ft,'boot')]
        prev=boundary
        for i,(center,rx,ry,w,tag) in enumerate(specs):
            nxt=branch_ring(prev,center,(0,0,-1),rx,ry,w)
            bridge(prev,nxt,tag+':'+side+':'+str(i));prev=nxt
        face(prev,'boot:'+side+':sole')
    # Repair face winding, validate connectivity and remove any unused vertices
    # from the shoulder openings before producing the source mesh.
    used=sorted(set(i for f in F for i in f)); remap={i:k for k,i in enumerate(used)}
    V=[V[i] for i in used];W=[W[i] for i in used];F=[tuple(remap[i] for i in f) for f in F]
    def make_mesh(name,vertices,faces,weights,mat):
        me=bpy.data.meshes.new(name);me.from_pydata(vertices,[],faces);me.update()
        bm=bmesh.new();bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.update()
        ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob)
        me.materials.append(MAT[mat])
        for p in me.polygons:p.use_smooth=True
        groups={}
        for i,w in enumerate(weights):
            if isinstance(w,str): w={w:1.0}
            for bone,value in w.items():
                if value<=1e-8:continue
                if bone not in groups:groups[bone]=ob.vertex_groups.new(name=bone)
                groups[bone].add([i],float(value),'REPLACE')
        return ob
    base=make_mesh('01_Anatomical_Body_Cage',V,F,W,'skin')
    bm=bmesh.new();bm.from_mesh(base.data)
    bad=sum(not e.is_manifold for e in bm.edges)
    remaining=set(bm.verts);components=0
    while remaining:
        components+=1;stack=[remaining.pop()]
        while stack:
            for e in stack.pop().link_edges:
                for vv in e.verts:
                    if vv in remaining:remaining.remove(vv);stack.append(vv)
    quad=sum(len(f.verts)==4 for f in bm.faces)
    bm.free()
    if bad or components!=1:
        raise RuntimeError('Anatomical cage is not one manifold shell: '+str((bad,components)))
    normals=[v.normal.copy() for v in base.data.vertices]
    # Preserve the editable anatomical reference and all clothing surfaces.
    archive=bpy.data.collections.new('AUTHORING - anatomy and fitted layers')
    bpy.context.scene.collection.children.link(archive)
    def stash(ob,label):
        cp=ob.copy();cp.data=ob.data.copy();cp.name=label
        archive.objects.link(cp);cp.hide_render=True;cp.hide_set(True)
        return cp
    stash(base,'01_BODY - connected anatomical cage')
    layer_report={'anatomy':{'vertices':len(V),'faces':len(F),'quad_faces':quad,
                   'components':components,'nonmanifold_edges':bad},'layers':{}}
    bpy.data.objects.remove(base,do_unlink=True)
    def surface(name,predicate,material,offset=0.,thickness=0.,level=1,fold=None,archive_it=True):
        # Extract a connected subset of the actual body faces; inherited weights
        # and corresponding vertex normals keep garment and skin aligned.
        fs=[f for f,r in zip(F,R) if predicate(r,f)]
        if not fs:raise RuntimeError('Empty layer '+name)
        ids=sorted(set(i for f in fs for i in f));mp={i:k for k,i in enumerate(ids)}
        vs=[]
        for i in ids:
            p=V[i];d=offset+(fold(p) if fold else 0.)
            vs.append(p+normals[i]*d)
        ob=make_mesh(name,vs,[tuple(mp[i] for i in f) for f in fs],[W[i] for i in ids],material)
        activate(ob)
        if archive_it:stash(ob,'SOURCE - '+name)
        if level:
            mod=ob.modifiers.new('Anatomical quad subdivision','SUBSURF');mod.levels=level
            bpy.ops.object.modifier_apply(modifier=mod.name)
        if thickness:
            mod=ob.modifiers.new('Garment real wall thickness','SOLIDIFY')
            mod.thickness=thickness;mod.offset=-1.;mod.use_even_offset=False;mod.thickness_clamp=.9
            bpy.ops.object.modifier_apply(modifier=mod.name)
        # Normalize interpolated skin weights and verify complete assignment.
        for v in ob.data.vertices:
            ws=[(g.group,g.weight) for g in v.groups if g.weight>1e-8]
            total=sum(w for _,w in ws)
            if total<=0:raise RuntimeError('Unweighted subdivided vertex '+name)
            for k,w in ws:ob.vertex_groups[k].add([v.index],w/total,'REPLACE')
        layer_report['layers'][name]={'source_faces':len(fs),'surface_offset':offset,
            'wall_thickness':thickness,'final_vertices':len(ob.data.vertices)}
        PARTS.append(ob);return ob
    # Visible skin trimmed only after all clothes were defined.
    def is_skin(r,f):return r.startswith(('neck:','arm:')) or r.startswith('sleeve:') and r.endswith(':2')
    skin=surface('Skin - visible connected head neck and arms',is_skin,'skin',level=2)
    def cloth_fold(p):
        x,y,z=p; a=abs(x)
        # Wider tension folds near the elbow, underarm and waist, not global noise.
        def ridge(t,w):return math.exp(-(t/w)**2)
        return (.027*ridge(z-1.69+.12*(a-.58)+.10*y,.035)-.012*ridge(z-1.73+.09*(a-.58),.023)
            +.022*ridge(z-1.80+.24*(a-.54)-.09*y,.038)
            +.020*ridge(z-1.48-.17*x+.09*y,.045)-.008*ridge(z-1.43-.17*x,.024))
    shirt=surface('02 Linen shirt - joined torso and sleeves',
        lambda r,f:r.startswith(('torso:','neck:','sleeve:')),'shirt',.037,.020,2,cloth_fold)
    # Deep front neckline, armholes and a continuous blue torso garment.
    def tabard_faces(r,f):
        if not r.startswith('torso:'):return False
        k=int(r.split(':')[-1]);p=sum((V[i] for i in f),Vector())/len(f)
        if k>=8:return False
        if k>=7 and p.y<-.07 and abs(p.x)<.26:return False
        if k>=5 and abs(p.x)>.35:return False
        return True
    tabard=surface('03 Blue sleeveless tabard - fitted over linen',tabard_faces,'blue',.083,.022,2,
        lambda p:.009*math.sin(p.z*24+p.x*5)*math.exp(-((p.z-1.52)/.18)**2))
    pants=surface('04 Trousers - continuous pelvis crotch and legs',
        lambda r,f:r.startswith(('pelvis:','pants:')),'pants',.055,.021,2,
        lambda p: .038*math.exp(-((p.z-.68-.26*p.y+.10*abs(p.x))/.036)**2)
        -.013*math.exp(-((p.z-.72-.26*p.y+.10*abs(p.x))/.024)**2)
        +.029*math.exp(-((p.z-.82+.21*p.y-.08*abs(p.x))/.045)**2)
        +.018*math.exp(-((p.z-.97+.25*p.y)/.049)**2))
    gloves=surface('05 Leather gloves - shaped from hand skin',
        lambda r,f:r.startswith('glove:') and r.split(':')[-1].isdigit() and int(r.split(':')[-1])<=7,'leather',.024,.015,2)
    boots=surface('06 Boots - shaped from calf ankle and foot',
        lambda r,f:r.startswith('boot:'),'boots',.041,.022,2,
        lambda p:.008*math.sin(p.z*38+6*p.y)*math.exp(-((p.z-.27)/.16)**2))
    # Actual garment surface lookup, not assumed ellipsoid positions.
    bvh=BVHTree.FromPolygons([v.co.copy() for v in tabard.data.vertices],
              [tuple(p.vertices) for p in tabard.data.polygons])
    def fit(p,offset):
        near,norm,_,dist=bvh.find_nearest(Vector(p))
        if near is None:raise RuntimeError('Garment fitting failed')
        return near+norm*offset
    def torso_weight(z):
        if z<1.4:return mix('pelvis','spine',.35)
        if z<1.68:return mix('spine','chest',max(0.,min(1.,(z-1.4)/.28)))
        return 'chest'
    def fitted_ribbon(name,points,width,material,offset=.010):
        # A flat leather/trim strip fitted to the *actual subdivided garment*.
        vs=[];ws=[];fs=[]
        for i,p in enumerate(points):
            p=Vector(p)
            tangent=Vector(points[min(i+1,len(points)-1)])-Vector(points[max(i-1,0)])
            near,norm,_,dist=bvh.find_nearest(p)
            across=tangent.cross(norm).normalized()
            for sign in [-1,1]:
                q=fit(near+across*width*.5*sign,offset)
                vs.append(q);ws.append(torso_weight(q.z))
        for i in range(len(points)-1):fs.append((2*i,2*i+1,2*i+3,2*i+2))
        ob=make_mesh(name,vs,fs,ws,material);activate(ob)
        mod=ob.modifiers.new('Leather thickness','SOLIDIFY');mod.thickness=.016;mod.offset=-1
        bpy.ops.object.modifier_apply(modifier=mod.name);PARTS.append(ob)
        return ob
    for sign in [-1,1]:
        # Shoulder wrap is a single fitted strip from front belt to back belt.
        points=[]
        for i in range(33):
            t=i/32;angle=math.pi*t
            points.append((sign*(.258+.038*math.sin(angle)),-.40*math.cos(angle),1.43+.64*math.sin(angle)))
        fitted_ribbon('Fitted leather suspender',points,.083,'leather',.018)
        # Gold piping follows same underlying garment.
        fitted_ribbon('Gold garment edging',[(x+sign*.070,y,z) for x,y,z in points],.027,'gold',.009)
        for flip in [-1,1]:
            p=fit((sign*.29,flip*.45,1.91),.040)
            box('Suspender buckle',p,(.100,.043,.116),'metal','chest',.014)
    # Gold neck edging follows front opening.
    fitted_ribbon('Gold neckline trim',[(.27*math.cos(math.pi*i/36),-.45,1.94-.065*math.sin(math.pi*i/36)) for i in range(37)],.035,'gold',.013)
    # Tailored hanging panels are curved fabric sheets with edge thickness.
    def apron(flip):
        verts=[];weights=[];faces=[]
        for i in range(13):
            t=i/12;z=1.46-.63*t;half=.255-.05*t
            for j in range(13):
                u=2*j/12-1
                zz=z+.09*t**5*abs(u)
                y=flip*(.335+.045*math.sin(math.pi*t)+.019*math.cos(u*math.pi)+.010*math.sin(9*t+3*u))
                verts.append((half*u,y,zz));weights.append('pelvis')
        for i in range(12):
            for j in range(12):
                k=i*13+j;faces.append((k,k+1,k+14,k+13))
        ob=make_mesh('Curved tabard hanging panel',verts,faces,weights,'blue');activate(ob)
        mod=ob.modifiers.new('Panel thickness','SOLIDIFY');mod.thickness=.026;mod.offset=0
        bpy.ops.object.modifier_apply(modifier=mod.name);PARTS.append(ob)
        for ids in ([i*13 for i in range(13)],[i*13+12 for i in range(13)],list(range(156,169))):
            path_tube('Woven gold apron edge',[verts[i] for i in ids],.019,'gold','pelvis')
    apron(-1);apron(1)
    for sign in (-1,1):
        for flip in (-1,1):
            vs=[(sign*.18,flip*.34,1.43),(sign*.40,flip*.295,1.43),(sign*.48,flip*.29,.99),(sign*.24,flip*.36,.94)]
            side_panel=make_mesh('Tailored side tunic panel',vs,[(0,1,2,3)],['pelvis']*4,'blue')
            activate(side_panel);m=side_panel.modifiers.new('Cloth thickness','SOLIDIFY');m.thickness=.024;bpy.ops.object.modifier_apply(modifier=m.name);PARTS.append(side_panel)
            path_tube('Side panel woven gold hem',[vs[1],vs[2],vs[3]],.013,'gold','pelvis')
    # Layered belt and leather cuff surfaces are functional accessories.
    rings_z('Leather waist belt',0,0,[(1.365,.414,.321,0,'pelvis'),(1.38,.429,.332,0,'pelvis'),(1.47,.429,.332,0,'pelvis'),(1.485,.414,.321,0,'pelvis')],'leather',48)
    # Open-frame buckle built from a single rounded rectangular outline.
    def buckle(name,cx,cy,cz,w,h,bone):
        pts=[]
        for j in range(33):
            a=2*math.pi*j/32
            pts.append((cx+w*.5*math.copysign(abs(math.cos(a))**.42,math.cos(a)),cy,
                cz+h*.5*math.copysign(abs(math.sin(a))**.42,math.sin(a))))
        path_tube(name,pts,.016,'metal',bone)
        path_tube(name+' pin',[(cx-w*.32,cy-.014,cz),(cx+w*.37,cy-.014,cz)],.008,'metal',bone)
    buckle('Open steel belt buckle',0,-.361,1.425,.195,.155,'pelvis')
    for sign,side in [(1,'L'),(-1,'R')]:
        x=sign*.331;sh='shin.'+side;ft='foot.'+side
        rings_z('Flared turned-down boot cuff',x,0,[(.398,.225,.224,0,sh),(.424,.230,.231,0,sh),(.53,.204,.210,0,sh),(.607,.187,.190,0,sh),(.626,.182,.188,0,sh)],'leather',48)
        # Leather outsole follows an organic footprint, distinct from the boot upper.
        rings_z('Rounded outsole',x,-.113,[(.004,.194,.259,0,ft),(.022,.211,.278,0,ft),(.067,.214,.279,0,ft),(.080,.205,.269,0,ft)],'sole',40)
        for k in range(6):
            y=-.34+k*.083;w=.185*math.sqrt(max(.14,1-((y+.113)/.28)**2))
            for j in [-1,1]:
                box('Recessed tread lug',(x+j*w*.49,y,.006),(w*.9,.070,.025),'sole',ft,.008)
        buckle('Boot instep clasp',x,-.285,.20,.105,.070,ft)
        fore='forearm.'+side
        loft('Wide rolled glove gauntlet',(sign*.755,-.024,1.49),(sign*.83,-.024,1.34),
             [(0,.145,.150,(0,0,0),fore),(.12,.151,.155,(0,0,0),fore),
              (.63,.122,.128,(0,0,0),mix(fore,'hand.'+side,.20)),(1,.105,.110,(0,0,0),mix(fore,'hand.'+side,.40))],'glove_leather',32)
        up='upper_arm.'+side;lo='forearm.'+side
        loft('Rolled linen sleeve cuff',(sign*.557,-.003,1.79),(sign*.65,-.009,1.65),
             [(0,.174,.176,(0,0,0),up),(.18,.185,.188,(0,0,0),up),
              (.67,.164,.167,(0,0,0),mix(up,lo,.25)),(.95,.161,.163,(0,0,0),mix(up,lo,.43)),(1,.149,.151,(0,0,0),mix(up,lo,.45))],'shirt_shadow',36)
    # Slightly smaller rounded work pouches, with layered flap and compact clasp.
    for x,y in [(.39,-.256),(-.34,.26)]:
        rings_z('Soft leather satchel',x,y,[(1.015,.129,.079,0,'pelvis'),(1.055,.162,.100,0,'pelvis'),
             (1.27,.168,.109,0,'pelvis'),(1.40,.147,.091,0,'pelvis')],'leather',32)
        flip=-1 if y<0 else 1
        plate('Leather satchel flap',[(x-.155,y+flip*.105,1.38),(x+.155,y+flip*.105,1.38),
             (x+.143,y+flip*.125,1.23),(x+.065,y+flip*.135,1.19),(x-.132,y+flip*.125,1.24)],.018,'leather_light','pelvis')
        buckle('Satchel clasp',x+.052,y+flip*.151,1.22,.060,.104,'pelvis')
    # Rope is modeled as three helical strands along an oval coil.
    for k in range(3):
        for strand in range(3):
            pts=[]
            for j in range(193):
                t=2*math.pi*j/192;h=18*t+2*math.pi*strand/3
                rx=.086+.018*k;rz=.161+.014*k
                pts.append((-.375+(rx+.012*math.cos(h))*math.cos(t),
                    -.347-.013*k+.014*math.sin(h),1.205+(rz+.012*math.cos(h))*math.sin(t)))
            path_tube('Braided hemp rope',pts,.011,'rope','pelvis')
    # Raised hammer/anvil insignia with individually modeled laurel leaves.
    def emblem_poly(name,xz,flip=-1):
        pts=[tuple(fit((x,flip*.55,z),.014)) for x,z in xz]
        ob=make_mesh(name,pts,[tuple(range(len(pts)))],['chest']*len(pts),'gold');activate(ob)
        mod=ob.modifiers.new('Embroidery relief','SOLIDIFY');mod.thickness=.010;mod.offset=0;bpy.ops.object.modifier_apply(modifier=mod.name)
        mod=ob.modifiers.new('Soft embroidery edge','BEVEL');mod.width=.003;mod.segments=2;bpy.ops.object.modifier_apply(modifier=mod.name);PARTS.append(ob)
        return ob
    emblem_poly('Hammer head',[(-.073,1.916),(-.073,1.951),(.073,1.951),(.073,1.916),(.030,1.916),(.030,1.897),(-.030,1.897),(-.030,1.916)])
    emblem_poly('Hammer shaft',[(-.014,1.802),(.014,1.802),(.014,1.921),(-.014,1.921)])
    emblem_poly('Anvil horn and face',[(-.132,1.824),(-.070,1.824),(-.043,1.792),(.043,1.792),(.071,1.824),(.132,1.824),(.096,1.779),(.050,1.760),(.050,1.716),(.091,1.692),(-.091,1.692),(-.050,1.716),(-.050,1.760),(-.096,1.779)])
    for sign in (-1,1):
        branch=[]
        for j in range(21):
            t=j/20;x=sign*(.105+.070*math.sin(t*math.pi*.78));z=1.675+.255*t
            branch.append(tuple(fit((x,-.55,z),.020)))
        tapered_path_tube('Laurel branch raised thread '+str(sign),branch,[.65+.35*math.sin(math.pi*j/20) for j in range(21)],'gold','chest',.004)
        for j,t in enumerate((.12,.25,.38,.51,.64,.77,.90)):
            cx=sign*(.105+.070*math.sin(t*math.pi*.78));cz=1.675+.255*t;lean=sign*(.025 if j%2==0 else -.025)
            leaf=[(cx-sign*.009,cz-.018),(cx+lean*.45-sign*.014,cz-.006),(cx+lean,cz+.021),(cx+lean*.38+sign*.014,cz+.010),(cx+sign*.010,cz-.004)]
            emblem_poly('Separate laurel leaf '+str(sign)+' '+str(j),leaf)
    emblem_poly('Rear eight-point crest',[(0,2.005),(.028,1.966),(.078,1.948),(.030,1.929),(0,1.885),(-.030,1.929),(-.078,1.948),(-.028,1.966)],1)
    emblem_poly('Rear crest vertical mark',[(-.010,1.90),(.010,1.90),(.010,1.855),(-.010,1.855)],1)
    # Artist-built CC0 topology, not primitive facial or finger solids.
    anatomical=json.load(open(os.path.join(SCRIPT_DIR,'assets','mh_anatomy.json'),encoding='utf-8'))
    def head_map(p):
        x,y,z=p;ec=anatomical['eye_center']
        zz=2.475+(y-ec[1])*.176
        xx=x*(.108/ec[0])
        xx=math.copysign(min(abs(xx),.175)+max(0,abs(xx)-.175)*.63,xx)
        yy=-.125-(z-ec[2])*.210
        if z>.8:
            yy-=.024*math.exp(-((abs(xx)-.115)/.073)**2-((zz-2.522)/.030)**2)
            yy-=.010*math.exp(-(xx/.061)**2-((zz-2.414)/.078)**2)
            yy-=.006*math.exp(-(xx/.034)**2-((zz-2.382)/.025)**2)
        return Vector((xx,yy,zz))
    hv=[head_map(p) for p in anatomical['head']['v']]
    def refined(name,vertices,faces,material,bone,levels=1):
        ob=make_mesh(name,vertices,faces,[bone]*len(vertices),material)
        activate(ob);mod=ob.modifiers.new('Sculpt surface subdivision','SUBSURF');mod.levels=levels
        bpy.ops.object.modifier_apply(modifier=mod.name);PARTS.append(ob)
        return ob
    headob=refined('Artist topology - ears lips lids and nose',hv,anatomical['head']['f'],'face_skin','head')
    stash(headob,'SOURCE - artist facial topology CC0')
    # Bridge the actual head's lower rim into the original neck. Overlap both
    # meshes so that head turns do not expose the collar/head separation.
    rings_z('Anatomical neck bridge',0,.012,[(2.105,.146,.125,0,'neck'),(2.175,.143,.133,0,'neck'),(2.235,.171,.160,.012,mix('neck','head',.65)),(2.295,.186,.175,.012,'head')],'skin',40)
    for sign in [-1,1]:
        ev=[head_map((sign*p[0],p[1],p[2]))+Vector((0,-.012,0)) for p in anatomical['eye']['v']]
        ef=anatomical['eye']['f'] if sign==1 else [list(reversed(q)) for q in anatomical['eye']['f']]
        refined('Single anatomical eyeball '+str(sign),ev,ef,'eye_painted','head',2)
    # Transform real palm, finger and thumb loops into the existing glove cuff.
    sw=Vector((4.31185,2.4518125,1.75655));sa=Vector((.30,-.62,.70)).normalized()
    ss=Vector((.70,.04,-.30));ss=(ss-sa*ss.dot(sa)).normalized();sn=sa.cross(ss).normalized()
    for sign,side in [(1,'L'),(-1,'R')]:
        da=Vector((sign*.075,-.055,-.195)).normalized()
        ds=Vector((sign*.95,0,.35));ds=(ds-da*ds.dot(da)).normalized();dn=da.cross(ds).normalized()
        origin=Vector((sign*.825,-.020,1.365));gv=[]
        for p in anatomical['hand']['v']:
            d=Vector(p)-sw;l=d.dot(sa)*.190;w=d.dot(ss)*.310;h=d.dot(sn)*.295
            curl=max(0.,l-.115);l-=curl*curl*(2.5 if sign<0 else 1.45);h+=curl*curl*(2.7 if sign<0 else 1.8)
            gv.append(origin+da*l+ds*w+dn*h)
        ob=refined('Tailored glove - independent finger topology '+side,gv,anatomical['hand']['f'],'glove_leather','hand.'+side)
        stash(ob,'SOURCE - anatomically modeled glove '+side)
    # Hair follows the real head, with directed relief in a continuous scalp.
    # Connected scalp patch: no disconnected ear fragments or hair through cap.
    hf=[]
    for q in anatomical['head']['f']:
        c=sum((hv[i] for i in q),Vector())/len(q)
        if 2.32<c.z<2.577 and c.y>.006 and abs(c.x)<.228:hf.append(q)
    adj={}
    for fi,q in enumerate(hf):
        for i in q:adj.setdefault(i,[]).append(fi)
    unseen=set(range(len(hf)));components=[]
    while unseen:
        stack=[unseen.pop()];component=[]
        while stack:
            i=stack.pop();component.append(i)
            for v in hf[i]:
                for j in adj[v]:
                    if j in unseen:unseen.remove(j);stack.append(j)
        components.append(component)
    hf=[hf[i] for i in max(components,key=len)]
    hi=sorted(set(i for q in hf for i in q));hm={i:j for j,i in enumerate(hi)};hverts=[]
    center=Vector((0,.025,2.49))
    for i in hi:
        p=hv[i];a=math.atan2(p.x,p.y-.025)
        d=.018+.004*math.cos(21*a+5*p.z)+.0025*math.sin(37*a+15*p.z)
        v=p+(p-center).normalized()*d;v.z=min(v.z,2.565);hverts.append(v)
    ob=refined('Connected sculpted scalp and nape',hverts,[[hm[i] for i in q] for q in hf],'hair','head')
    activate(ob);mod=ob.modifiers.new('Hair volume','SOLIDIFY');mod.thickness=.008;mod.thickness_clamp=.7;bpy.ops.object.modifier_apply(modifier=mod.name)
    # Build brows, eyelid folds and nostril shadows directly on the anatomical
    # head surface using BVH projection, not stacked spheres or flat decals.
    facial_bvh=BVHTree.FromPolygons([v.co.copy() for v in headob.data.vertices],[tuple(p.vertices) for p in headob.data.polygons])
    def face_surface_point(x,z,offset=.0025):
        hit,normal,idx,dist=facial_bvh.ray_cast(Vector((x,-1.0,z)),Vector((0,1,0)))
        if hit is None:return Vector((x,-.24,z))
        return hit+normal*offset
    for sign in (-1,1):
        brow_v=[];brow_f=[];count=15
        for i in range(count):
            t=i/(count-1);x=sign*(.047+.128*t);z=2.527+.014*math.sin(math.pi*t)-.008*t
            for dz in (-.008,.008):brow_v.append(tuple(face_surface_point(x,z+dz,.003)))
        for i in range(count-1):brow_f.append((2*i,2*i+1,2*i+3,2*i+2))
        brow=make_mesh('Anatomical eyebrow ridge '+str(sign),brow_v,brow_f,['head']*len(brow_v),'hair')
        activate(brow);mod=brow.modifiers.new('Brow ridge smooth','SUBSURF');mod.levels=1;bpy.ops.object.modifier_apply(modifier=mod.name)
        for k in range(10):
            t=(k+.5)/10;x0=sign*(.050+.119*t);z0=2.526+.014*math.sin(math.pi*t)-.008*t
            pts=[tuple(face_surface_point(x0+sign*d,z0+dz,.004)) for d,dz in [(0,-.004),(.006,.002),(.012,.006)]]
            tapered_path_tube('Individual eyebrow hair '+str(sign)+' '+str(k),pts,[.08,1,.04],'hair','head',.0015)
        for upper in (True,False):
            pts=[]
            for j in range(17):
                t=-1+2*j/16;arc=math.sqrt(max(0.,1-t*t))
                x=sign*(.108+.043*t);z=2.475+(0.021 if upper else -.017)*arc+(0.008 if upper else -.002)
                pts.append(tuple(face_surface_point(x,z,.003)))
            tapered_path_tube(('Upper' if upper else 'Lower')+' eyelid rim '+str(sign),pts,
                [.12]+[.75]*15+[.08],'face_crease','head',.0016)
    for sign in (-1,1):
        pts=[tuple(face_surface_point(sign*.032+.010*math.cos(2*math.pi*j/20),
                    2.383+.0045*math.sin(2*math.pi*j/20),.0035)) for j in range(20)]
        make_mesh('Nostril inset shadow '+str(sign),pts,[tuple(range(20))],['head']*20,'face_crease')
    lip=[]
    for j in range(17):
        x=-.060+.120*j/16;z=2.337+.004*math.cos(x/.060*math.pi/2)
        lip.append(tuple(face_surface_point(x,z,.003)))
    tapered_path_tube('Upper lip vermilion crease',lip,[.08]+[.6]*15+[.08],'face_crease','head',.0015)
    # Face-conforming beard volume with a cheek taper and pointed chin.
    beard_knots=[(0,.178,.104,-.116,2.385),(.22,.215,.137,-.124,2.328),(.48,.207,.138,-.132,2.249),(.76,.149,.108,-.139,2.179),(1,.038,.035,-.151,2.131)]
    def beard_shape(t):
        k=min(len(beard_knots)-2,int(t*(len(beard_knots)-1)));f=t*(len(beard_knots)-1)-k
        return tuple((1-f)*a+f*b for a,b in zip(beard_knots[k][1:],beard_knots[k+1][1:]))
    bv=[];bf=[];n=128;rowsN=56
    for j in range(rowsN):
        t=j/(rowsN-1);rx,ry,cy,z0=beard_shape(t)
        for i in range(n):
            a=2*math.pi*i/n;front=max(0.,-math.sin(a));top_shape=(-.048*front**2.2+.027*abs(math.cos(a)))*(1-t)**1.4
            x=rx*math.cos(a)*(1-.20*max(0.,t-.78)/.22);z=z0+top_shape+.006*math.sin(7*a+4*t)*(1-t);y=cy+ry*math.sin(a)
            if front>.08 and z>2.16:
                hit,normal,idx,dist=facial_bvh.ray_cast(Vector((x,-1.0,z)),Vector((0,1,0)))
                if hit is not None:y=min(y,hit.y-.014-.003*math.sin(19*a+13*t)**2)
            bv.append((x,y,z))
    for j in range(rowsN-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n;bf.append((a,b,b+n,a+n))
    bf.extend([tuple(reversed(range(n))),tuple(range((rowsN-1)*n,rowsN*n))])
    beard=make_mesh('Sculpted beard volume - cheekline and rounded chin',bv,bf,['head']*len(bv),'hair')
    PARTS.append(beard)
    beard_bvh=BVHTree.FromPolygons([v.co.copy() for v in beard.data.vertices],
                 [tuple(p.vertices) for p in beard.data.polygons])
    # Short curved locks are projected onto the actual beard, not floating
    # vertical tubes calculated from a separate approximate ellipsoid.
    for k in range(31):
        t0=k/30
        x0=-.183+.366*t0
        for tier in (0,1):
            pts=[]
            for j in range(9):
                t=j/8
                z=2.343-.082*tier-(.086+.025*math.cos(8*t0))*t
                x=x0*(1-.28*t-.19*tier)+.012*math.sin(3.4*t+k*.53)
                hit,norm,_,_=beard_bvh.ray_cast(Vector((x,-1,z)),Vector((0,1,0)))
                if hit is not None:pts.append(tuple(hit+norm*.0020))
            if len(pts)>3:
                radii=[max(.02,math.sin(math.pi*j/(len(pts)-1))) for j in range(len(pts))]
                tapered_path_tube('Curved beard lock '+str(k)+' '+str(tier),pts,radii,'hair_light' if k%7==0 else 'hair','head',.003)
    for sign in (-1,1):
        pts=[]
        for j in range(13):
            t=j/12
            x=sign*(.011+.143*t)
            z=2.365+.013*math.sin(t*math.pi)-.048*t*t
            hit,norm,_,_=facial_bvh.ray_cast(Vector((x,-1,z)),Vector((0,1,0)))
            bh,bn,_,_=beard_bvh.ray_cast(Vector((x,-1,z)),Vector((0,1,0)))
            hits=[p for p in (hit,bh) if p is not None]
            if hits:
                p=min(hits,key=lambda v:v.y)
                pts.append((p.x,p.y-.004,p.z))
        if len(pts)>3:
            tapered_path_tube('Curved thick moustache '+str(sign),pts,
                [max(.04,math.sin(math.pi*j/(len(pts)-1))**.65) for j in range(len(pts))],'hair','head',.012)
    # Cap derives its envelope from the actual mapped cranium. A conservative
    # elliptical envelope encloses each upper-head slice, including the back.
    cap_z=2.535
    top=[p for p in hv if p.z>=cap_z-.018]
    cap_cy=(max(p.y for p in top)+min(p.y for p in top))*.5
    cap_rx=max(abs(p.x) for p in top)+.023
    cap_ry=max(abs(p.y-cap_cy) for p in top)+.023
    factor=max(math.sqrt((p.x/cap_rx)**2+((p.y-cap_cy)/cap_ry)**2) for p in top)
    cap_rx*=max(1.,factor)*1.04;cap_ry*=max(1.,factor)*1.04
    cap_top=max(p.z for p in top)+.048
    cap=rings_z('Fitted full crown linen work cap',0,cap_cy,[
        (cap_z-.010,cap_rx*.96,cap_ry*.96,0,'head'),
        (cap_z+.013,cap_rx,cap_ry,0,'head'),
        (cap_z+.060,cap_rx*1.015,cap_ry*1.015,0,'head'),
        (cap_top-.038,cap_rx*.94,cap_ry*.94,0,'head'),
        (cap_top-.012,cap_rx*.70,cap_ry*.70,0,'head'),
        (cap_top,cap_rx*.22,cap_ry*.22,0,'head')],'cap',64)
    for v in cap.data.vertices:
        x,y,z=v.co;ang=math.atan2((y-cap_cy)/cap_ry,x/cap_rx)
        v.co.x*=1+.008*math.cos(8*ang)
        v.co.y=cap_cy+(v.co.y-cap_cy)*(1+.008*math.cos(8*ang))
    activate(cap);mod=cap.modifiers.new('Soft tailored crown','SUBSURF');mod.levels=1;bpy.ops.object.modifier_apply(modifier=mod.name)
    rings_z('Fitted cap band',0,cap_cy,[(cap_z-.017,cap_rx*.973,cap_ry*.973,0,'head'),
        (cap_z-.008,cap_rx*1.006,cap_ry*1.006,0,'head'),(cap_z+.023,cap_rx*1.007,cap_ry*1.007,0,'head')],'cap_shadow',64)
    cap_seam=[(cap_rx*1.009*math.cos(2*math.pi*j/128),cap_cy+cap_ry*1.009*math.sin(2*math.pi*j/128),cap_z+.017) for j in range(129)]
    path_tube('Fitted cap band stitched edge',cap_seam,.0022,'cap_shadow','head')
    layer_report['cranial_fit']={'crown_center_y':cap_cy,'crown_radius_x':cap_rx,'crown_radius_y':cap_ry,'crown_top':cap_top,'head_top':max(p.z for p in top)}
    # Small tailored collar leaves close to the neck, not oversized panels.
    for sign in (-1,1):
        vv=[(sign*.052,-.178,2.173),(sign*.148,-.194,2.150),(sign*.171,-.239,2.104),(sign*.111,-.270,2.066),(sign*.052,-.226,2.112)]
        ob=make_mesh('Small tailored linen collar '+str(sign),vv,[(0,1,2,3,4)],['chest']*len(vv),'shirt')
        activate(ob);mod=ob.modifiers.new('Collar cloth thickness','SOLIDIFY');mod.thickness=.014;bpy.ops.object.modifier_apply(modifier=mod.name)
        mod=ob.modifiers.new('Collar softened edge','BEVEL');mod.width=.006;mod.segments=3;bpy.ops.object.modifier_apply(modifier=mod.name);PARTS.append(ob)
    # Nape strands follow the actual rear surface rather than guessed positions.
    for sign in (-1,1):
        for k in range(8):
            pts=[]
            for j in range(9):
                t=j/8;x=sign*(.018+.021*k+.012*math.sin(3*t+k))
                z=2.526-.165*t+.008*math.cos(k)
                hit,norm,_,_=facial_bvh.ray_cast(Vector((x,1,z)),Vector((0,-1,0)))
                if hit is not None:pts.append(tuple(hit+norm*.023))
            if len(pts)>3:
                tapered_path_tube('Nape contour hair '+str(sign)+' '+str(k),pts,
                    [max(.03,math.sin(math.pi*j/(len(pts)-1))) for j in range(len(pts))],'hair','head',.004)
    # Glove finger/palm seam detail, with the dark glove leather as its own material.
    for sign,side in [(1,'L'),(-1,'R')]:
        stitch_dashes('Glove palm seam '+side,[(sign*.790,-.118,1.270),(sign*.835,-.145,1.285),(sign*.885,-.142,1.275),(sign*.925,-.118,1.252)],.020,.009,.0018,'thread','hand.'+side)
        for k in range(4):
            x=sign*(.820+.026*k)
            stitch_dashes('Glove finger seam '+side+' '+str(k),[(x,-.128,1.235),(x+sign*.006,-.142,1.205),(x+sign*.010,-.132,1.174)],.018,.008,.0014,'thread','hand.'+side)
        stitch_dashes('Glove cuff double stitch '+side,[(sign*.73,-.17,1.49),(sign*.77,-.18,1.47),(sign*.81,-.16,1.43),(sign*.84,-.13,1.39)],.018,.008,.0017,'thread','forearm.'+side)
    # Pouch flap seams, corner rivets and belt keepers.
    for x,y,flip in [(.39,-.256,-1),(-.34,.26,1)]:
        flap=[(x-.155,y+flip*.105,1.38),(x+.155,y+flip*.105,1.38),(x+.143,y+flip*.125,1.23),(x+.065,y+flip*.135,1.19),(x-.132,y+flip*.125,1.24)]
        stitch_dashes('Pouch flap perimeter stitching',flap+[flap[0]],.018,.009,.0018,'thread','pelvis')
        for dx in (-.115,.115):ell('Pouch corner rivet',(x+dx,y+flip*.142,1.345),(.012,.006,.012),'metal','pelvis',12)
    for x in (-.22,0,.22):path_tube('Belt keeper loop '+str(x),[(x,-.365,1.46),(x,-.378,1.42),(x,-.365,1.38)],.012,'leather_light','pelvis')
    # Reinforced trouser knees, outer seams and boot panel construction.
    for sign,side in [(1,'L'),(-1,'R')]:
        patch=[(sign*.245,-.195,.655),(sign*.385,-.195,.655),(sign*.405,-.202,.535),(sign*.365,-.207,.505),(sign*.255,-.205,.520)]
        ob=plate('Trouser reinforced knee panel '+side,patch,.018,'leather','shin.'+side)
        activate(ob);mod=ob.modifiers.new('Knee panel soft bevel','BEVEL');mod.width=.012;mod.segments=3;bpy.ops.object.modifier_apply(modifier=mod.name)
        stitch_dashes('Knee panel stitch '+side,patch+[patch[0]],.022,.010,.0018,'thread','shin.'+side)
        outer=[(sign*.455,-.15,1.13),(sign*.470,-.16,.96),(sign*.450,-.17,.79),(sign*.420,-.18,.64)]
        tapered_path_tube('Trouser outer seam '+side,outer,[.25,1,1,.25],'leather_light','thigh.'+side,.0025)
        cuff=[(sign*.331+.196*math.cos(2*math.pi*j/80),.205*math.sin(2*math.pi*j/80),.505) for j in range(81)]
        stitch_dashes('Boot cuff stitching '+side,cuff,.024,.010,.0017,'thread','shin.'+side)
        shaft=[(sign*.331,-.142,.43),(sign*.331,-.166,.36),(sign*.332,-.182,.27),(sign*.332,-.205,.19)]
        tapered_path_tube('Boot front panel seam '+side,shaft,[.25,1,1,.25],'leather_light','shin.'+side,.0025)
        toe=[(sign*.205,-.345,.142),(sign*.255,-.357,.177),(sign*.332,-.365,.185),(sign*.409,-.357,.177),(sign*.459,-.345,.142),(sign*.430,-.355,.095),(sign*.332,-.365,.082),(sign*.234,-.355,.095)]
        toeob=plate('Layered boot toe cap '+side,toe,.018,'leather_light','foot.'+side)
        activate(toeob);mod=toeob.modifiers.new('Toe cap edge bevel','BEVEL');mod.width=.009;mod.segments=3;bpy.ops.object.modifier_apply(modifier=mod.name)
        stitch_dashes('Boot toe cap stitches '+side,toe+[toe[0]],.020,.009,.0015,'thread','foot.'+side)
    layer_report['reference_detail_layers']={'L0':'six-view reference silhouette','L1':'face-conforming beard, fitted hands, axe blade and garment panels',
        'L2':'collar, glove, pouch, knee and boot panel construction','L3':'hair locks, laurel leaves, stitches, rivets and hardware',
        'L4':'material-specific CC0 PBR maps with local wear/fold masks','L5':'armature and ten actions retained'}
    layer_report['artist_anatomy']={'source':anatomical['source'],'license':anatomical['license'],
        'head_faces':len(anatomical['head']['f']),'hand_faces_each':len(anatomical['hand']['f']),
        'eyes':'one anatomical eyeball per socket, iris and pupil painted, eyebrows painted on skin'}
    # Work axe: reference has a rectangular poll, narrow neck and a heavy
    # flaring blade. Use a local plane rotated around the vertical axis so
    # the actual blade is visible from front AND side; no checkerboard metal.
    grip=Vector((-.88,-.078,1.255));socket=Vector((-1.11,-.385,.825))
    axis=(socket-grip).normalized()
    rod('Axe ash haft',grip-axis*.095,socket+axis*.035,.035,'wood','hand.R',.028)
    # Local U points toward the outside of the worker; V is vertical.
    U=Vector((-.78,-.626,0)).normalized();N=Vector((-U.y,U.x,0));VZ=Vector((0,0,1))
    def ap(u,z,n=0):return tuple(socket+U*u+VZ*z+N*n)
    # Central body perimeter, clockwise in the U/Z plane.
    outline=[(-.085,.115),(.065,.115),(.101,.065),(.126,-.030),(.195,-.123),
             (.278,-.255),(.208,-.298),(.116,-.294),(.024,-.155),(-.029,-.064),(-.083,-.047)]
    # Each outer edge vertex receives a narrow sharpened wedge, while the
    # socket and poll retain genuine 3D mass.
    nv=len(outline);verts=[]
    for sign in (-1,1):
        for i,(u,z) in enumerate(outline):
            thickness=.007 if i in (5,6,7) else (.024 if i in (4,8) else .046)
            verts.append(ap(u,z,sign*thickness))
    faces=[tuple(reversed(range(nv))),tuple(range(nv,2*nv))]
    faces += [(i,(i+1)%nv,(i+1)%nv+nv,i+nv) for i in range(nv)]
    blade=make_mesh('Forged asymmetric axe body and wedge',verts,faces,['hand.R']*len(verts),'axe_steel')
    blade.data.materials.append(MAT['axe_edge'])
    for i,p in enumerate(blade.data.polygons):
        p.use_smooth=False
        if i in (6,7,8,9):p.material_index=1
    activate(blade);m=blade.modifiers.new('Small forged edge bevel','BEVEL');m.width=.006;m.segments=3;bpy.ops.object.modifier_apply(modifier=m.name);PARTS.append(blade)
    # Bright edge strips on the two broad blade faces, tapered to cutting edge.
    for sign in (-1,1):
        strip=[ap(.195,-.123,sign*.025),ap(.278,-.255,sign*.008),ap(.208,-.298,sign*.008),
               ap(.116,-.294,sign*.008),ap(.105,-.265,sign*.018),ap(.185,-.265,sign*.018),ap(.244,-.237,sign*.018)]
        ob=make_mesh('Sharpened bevel face '+str(sign),strip,[tuple(range(len(strip)))],['hand.R']*len(strip),'axe_edge');PARTS.append(ob)
    # Rectangular forged poll, thickness aligned to the blade plane.
    poll_outline=[(-.092,.123),(.074,.123),(.091,.055),(.064,-.034),(-.091,-.034)]
    pv=[ap(u,z,sign*.066) for sign in (-1,1) for u,z in poll_outline];pn=len(poll_outline)
    pf=[tuple(reversed(range(pn))),tuple(range(pn,2*pn))]+[(i,(i+1)%pn,(i+1)%pn+pn,i+pn) for i in range(pn)]
    poll=make_mesh('Forged axe socket and rectangular poll',pv,pf,['hand.R']*len(pv),'axe_steel')
    activate(poll);m=poll.modifiers.new('Poll edge bevel','BEVEL');m.width=.009;m.segments=3;bpy.ops.object.modifier_apply(modifier=m.name);PARTS.append(poll)
    for sign in (-1,1):
        a=Vector(ap(-.012,.042,sign*.065));b=a+N*sign*.008
        rod('Brass poll rivet '+str(sign),a,b,.019,'axe_rivet','hand.R',.017)
    # The archive is deliberately not selected or exported to GLB.
    stash(tabard,'02_BODY-FITTED TABARD - finished surface')
    # Preserve editable named parts, including small details, before the runtime join.
    for part in list(PARTS):
        stash(part,'FINAL PART - '+part.name)
    log('Anatomical topology and layers: '+json.dumps(layer_report))
    return layer_report

def add_surface_textures(mesh):
    # Packed, tileable PBR maps generated from material-specific height fields.
    import numpy as np
    uv=mesh.data.uv_layers.new(name='RTS_Surface_UV')
    mesh.data.uv_layers.active=uv
    for poly in mesh.data.polygons:
        axis=max(range(3),key=lambda i:abs(poly.normal[i]))
        axes=[i for i in range(3) if i!=axis]
        for li in poly.loop_indices:
            co=mesh.data.vertices[mesh.data.loops[li].vertex_index].co
            uv.data[li].uv=(co[axes[0]]*1.65,co[axes[1]]*1.65)
    uv.active_render=True
    kinds={'skin':'skin','shirt':'fabric','shirt_shadow':'fabric','blue':'fabric','blue_light':'fabric','pants':'fabric','leather':'leather','leather_light':'leather','glove_leather':'leather','boots':'leather','cap':'fabric','cap_shadow':'fabric','hair':'hair','hair_light':'hair','rope':'fiber','wood':'wood','metal':'metal','steel_edge':'metal','gold':'metal','sole':'leather'}
    N=256
    u,v=np.meshgrid(np.arange(N,dtype=np.float32)/N,np.arange(N,dtype=np.float32)/N)
    tau=2*np.pi
    def image_node(mat,key,suffix,rgb,space):
        im=bpy.data.images.new('RTS_'+key+'_'+suffix,width=N,height=N,alpha=False)
        im.colorspace_settings.name=space
        rgba=np.ones((N,N,4),dtype=np.float32)
        rgba[:,:,:3]=np.clip(rgb,0,1)
        im.pixels.foreach_set(rgba.ravel())
        im.update();im.pack()
        n=mat.node_tree.nodes.new('ShaderNodeTexImage');n.image=im;n.extension='REPEAT'
        return n
    for index,(key,kind) in enumerate(kinds.items()):
        mat=MAT[key];bsdf=mat.node_tree.nodes.get('Principled BSDF')
        base=np.array(bsdf.inputs['Base Color'].default_value[:3],dtype=np.float32)
        rough=float(bsdf.inputs['Roughness'].default_value)
        metallic=float(bsdf.inputs['Metallic'].default_value)
        grain=np.random.default_rng(710+index).random((N,N),dtype=np.float32)-.5
        broad=.35*np.sin(tau*(2*u+v))+.27*np.cos(tau*(3*u-4*v)+index)+.17*np.sin(tau*(7*u+5*v))
        if kind=='fabric':
            detail=.30*np.sin(tau*54*u)*np.cos(tau*54*v)+.18*np.sin(tau*19*v+.7*np.sin(tau*3*u))+.12*grain
            strength=.25
        elif kind in ('hair','fiber','wood'):
            detail=.40*np.sin(tau*(29*u+v)+1.6*np.sin(tau*3*v))+.15*np.cos(tau*61*u)+.10*grain
            strength=.36
        elif kind=='metal':
            detail=.18*np.sin(tau*(35*u+2*v))+.18*grain
            strength=.16
        elif kind=='skin':
            detail=.15*grain+.08*np.sin(tau*(43*u+49*v))
            strength=.11
        else:
            detail=.30*grain+.17*np.cos(tau*(23*u+19*v))+.15*np.sin(tau*(11*u-13*v))
            strength=.30
        h=broad*.24+detail
        tone=np.clip(1+.16*broad+.11*detail,.65,1.25)
        rgb=np.clip(tone[:,:,None]*base[None,None,:],0,1)
        srgb=np.where(rgb<=.0031308,12.92*rgb,1.055*np.power(rgb,1/2.4)-.055)
        c=image_node(mat,key,'basecolor',srgb,'sRGB')
        mat.node_tree.links.new(c.outputs['Color'],bsdf.inputs['Base Color'])
        dx=(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))*strength
        dy=(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))*strength
        normals=np.stack((-dx,-dy,np.ones_like(dx)),axis=2)
        normals/=np.linalg.norm(normals,axis=2,keepdims=True)
        n=image_node(mat,key,'normal',normals*.5+.5,'Non-Color')
        nm=mat.node_tree.nodes.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.65
        mat.node_tree.links.new(n.outputs['Color'],nm.inputs['Color'])
        mat.node_tree.links.new(nm.outputs['Normal'],bsdf.inputs['Normal'])
        rm=np.stack((np.ones_like(h),np.clip(rough+.10*broad+.07*detail,.12,.99),np.full_like(h,metallic)),axis=2)
        t=image_node(mat,key,'metalrough',rm,'Non-Color')
        separate=mat.node_tree.nodes.new('ShaderNodeSeparateColor')
        mat.node_tree.links.new(t.outputs['Color'],separate.inputs['Color'])
        mat.node_tree.links.new(separate.outputs['Green'],bsdf.inputs['Roughness'])
        mat.node_tree.links.new(separate.outputs['Blue'],bsdf.inputs['Metallic'])
    # Separate mapped facial surface. Paint real skin-color variation, brow hairs,
    # eyelid shadows, freckles and creases in anatomical coordinates.
    N=1024
    u,v=np.meshgrid(np.arange(N,dtype=np.float32)/(N-1),np.arange(N,dtype=np.float32)/(N-1))
    xx=(u*2-1)*.32;zz=2.10+v*.64
    ax=np.abs(xx)
    g=lambda a,b,c,d:np.exp(-((xx-a)/b)**2-((zz-c)/d)**2)
    ga=lambda a,b,c,d:np.exp(-((ax-a)/b)**2-((zz-c)/d)**2)
    rng=np.random.default_rng(1221);fine=rng.random((N,N),dtype=np.float32)-.5
    tone=1+.19*g(0,.12,2.43,.17)+.13*ga(.15,.10,2.39,.075)-.28*ga(.108,.069,2.482,.019)-.19*ga(.22,.06,2.43,.12)
    color=np.array([.57,.29,.14],dtype=np.float32)[None,None,:]*tone[:,:,None]
    color+=ga(.145,.08,2.37,.07)[:,:,None]*np.array([.045,-.008,-.012])
    color+=g(0,.070,2.338,.010)[:,:,None]*np.array([.038,-.010,-.006])
    color+=g(0,.066,2.324,.008)[:,:,None]*np.array([.048,-.014,-.008])
    # Tapered eyebrows, individually directional hair strokes painted in UV.
    bz=2.525+.015*np.sin(np.clip((ax-.040)/.15,0,1)*np.pi)-.13*np.maximum(ax-.13,0)
    mask=np.exp(-((zz-bz)/(.010+.004*np.cos(ax*17)))**4)*np.clip((ax-.031)/.022,0,1)*np.clip((.184-ax)/.026,0,1)
    strand=.75+.22*np.cos(950*ax+110*(zz-bz)+2*np.sin(75*ax))
    brown=np.stack((.070*strand,.027*strand,.010*strand),axis=2)
    color=color*(1-mask[:,:,None])+brown*mask[:,:,None]
    # Subtle lid and forehead wrinkles / crow's feet, not painted black lines.
    wrinkle=np.zeros_like(xx)
    for j in range(3):
        wrinkle+=np.exp(-((zz-(2.55+j*.021+.007*np.cos(14*xx)))/.0028)**2)*np.exp(-(xx/.14)**4)*.08
        wrinkle+=np.exp(-((zz-(2.466-(ax-.143)*(.35+j*.21)-j*.008))/.0028)**2)*np.exp(-((ax-.155)/.029)**2)*.06
    color*=np.clip(1-wrinkle+.04*fine,.7,1.12)[:,:,None]
    def srgb(a):return np.where(a<=.0031308,12.92*a,1.055*np.power(np.clip(a,0,1),1/2.4)-.055)
    mat=MAT['face_skin'];bsdf=mat.node_tree.nodes.get('Principled BSDF')
    face_rgb=np.clip(color,0,1)
    # Top half of atlas is neutral side/back skin, so eyebrows cannot repeat.
    atlas=np.empty_like(face_rgb)
    half=N//2
    atlas[:half]=face_rgb[::2]
    atlas[half:]=np.clip(np.array([.52,.27,.13])[None,None,:]*(1+.10*np.sin(u[half:]*12)+.03*fine[half:])[:,:,None],0,1)
    node=image_node(mat,'face_skin','anatomical_paint',srgb(atlas),'sRGB')
    mat.node_tree.links.new(node.outputs['Color'],bsdf.inputs['Base Color'])
    # The image is a single painted radial iris, limbal ring and pupil, not mesh layers.
    er=np.sqrt(((u-.5)*2)**2+((v-.5)*2)**2);ea=np.arctan2(v-.5,u-.5)
    iris=np.clip((.48-er)/.035,0,1);pupil=np.clip((.18-er)/.025,0,1)
    sclera=np.ones((N,N,3),dtype=np.float32)*np.array([.62,.55,.43])
    radial=.55+.25*np.sin(49*ea+23*er)+.12*np.cos(89*ea-31*er)
    irgb=np.stack((.21*radial,.10*radial,.035*radial),axis=2)
    eye=sclera*(1-iris[:,:,None])+irgb*iris[:,:,None]
    eye*=1-.65*np.exp(-((er-.445)/.025)**2)[:,:,None]
    eye=eye*(1-pupil[:,:,None])+np.array([.008,.005,.003])*pupil[:,:,None]
    mat=MAT['eye_painted'];bsdf=mat.node_tree.nodes.get('Principled BSDF')
    if 'Coat Weight' in bsdf.inputs:bsdf.inputs['Coat Weight'].default_value=.28
    if 'Coat Roughness' in bsdf.inputs:bsdf.inputs['Coat Roughness'].default_value=.055
    node=image_node(mat,'eye_painted','radial_iris',srgb(eye),'sRGB')
    mat.node_tree.links.new(node.outputs['Color'],bsdf.inputs['Base Color'])
    # Correct UVs only for the new anatomy materials; retain the other PBR maps.
    for poly in mesh.data.polygons:
        mat=mesh.data.materials[poly.material_index]
        if mat not in (MAT['face_skin'],MAT['eye_painted']):continue
        for li in poly.loop_indices:
            x,y,z=mesh.data.vertices[mesh.data.loops[li].vertex_index].co
            if mat==MAT['face_skin']:
                uu=max(.002,min(.998,.5+x/.64))
                vv=max(.002,min(.998,(z-2.10)/.64))*.5
                if poly.normal.y>-.18:vv+=.5
            else:
                uu=max(.002,min(.998,.5+(abs(x)-.108)/.087))
                vv=max(.002,min(.998,.5+(z-2.475)/.060))
            uv.data[li].uv=(uu,vv)
    log('Packed PBR surface maps and dedicated painted face and eyeball maps')

def add_region_paint(mesh):
    import numpy as np
    # Each material has six oriented, position-dependent tiles, not a single
    # repeating box texture. Specific seams, wear and fold shadows are painted.
    uv=mesh.data.uv_layers.active
    keys=['shirt','shirt_shadow','blue','pants','leather','leather_light','boots','cap','cap_shadow','hair','wood','metal','steel_edge','gold','sole','rope']
    T=384;H=2*T;W=3*T
    q,r=np.meshgrid(np.linspace(0,1,T,dtype=np.float32),np.linspace(0,1,T,dtype=np.float32))
    directions=[(1,-1,0,2),(1,1,0,2),(0,-1,1,2),(0,1,1,2),(2,1,0,1),(2,-1,0,1)]
    def rgba_image(mat,key,suffix,arr,space):
        im=bpy.data.images.new('Region_'+key+'_'+suffix,width=W,height=H,alpha=False)
        im.colorspace_settings.name=space
        a=np.ones((H,W,4),np.float32);a[:,:,:3]=np.clip(arr,0,1)
        im.pixels.foreach_set(a.ravel());im.update();im.pack()
        n=mat.node_tree.nodes.new('ShaderNodeTexImage');n.image=im;n.extension='EXTEND'
        return n
    def srgb(a):return np.where(a<=.0031308,12.92*a,1.055*np.power(np.clip(a,0,1),1/2.4)-.055)
    # Load CC0 measured material grain; geometry-local wear and seams are authored
    # independently. No user reference image or credential is uploaded.
    import urllib.request
    scans={};sources={}
    for kind,slug in [('leather','brown_leather'),('fabric','rough_linen'),('wood','fine_grained_wood'),('metal','metal_plate_02')]:
        try:
            req=urllib.request.Request('https://api.polyhaven.com/files/'+slug,headers={'User-Agent':'RTS-Blender-Cloud/1.0 (CC0 material study)'})
            with urllib.request.urlopen(req,timeout=12) as res:meta=json.load(res)
            item=meta['diff']['1k']['jpg'];url=item['url']
            local=os.path.join(OUTPUT_DIR,slug+'_source.jpg')
            with urllib.request.urlopen(url,timeout=20) as res:raw=res.read(12*1024*1024)
            open(local,'wb').write(raw)
            im=bpy.data.images.load(local,check_existing=False)
            px=np.empty(len(im.pixels),np.float32);im.pixels.foreach_get(px)
            arr=px.reshape(im.size[1],im.size[0],4)[:,:,:3].mean(axis=2)
            arr=np.clip(arr/(np.mean(arr)+1e-6),.52,1.50)
            scans[kind]=arr;sources[kind]={'asset':slug,'url':url,'license':'CC0'}
            bpy.data.images.remove(im);os.remove(local)
        except Exception as ex:log('Optional material scan fallback '+slug+': '+str(ex))
    for ki,key in enumerate(keys):
        mat=MAT[key];polys=[p for p in mesh.data.polygons if mesh.data.materials[p.material_index]==mat]
        if not polys:continue
        ids=sorted({i for p in polys for i in p.vertices})
        coords=np.array([mesh.data.vertices[i].co[:] for i in ids],np.float32)
        lo=coords.min(axis=0)-.012;hi=coords.max(axis=0)+.012;span=np.maximum(.035,hi-lo)
        base=np.array(mat.diffuse_color[:3],np.float32)
        bsdf=mat.node_tree.nodes.get('Principled BSDF');rough=bsdf.inputs['Roughness'].default_value;metal=bsdf.inputs['Metallic'].default_value
        # Avoid keeping unused generated nodes or image textures.
        for node in list(mat.node_tree.nodes):
            if node.type not in ('BSDF_PRINCIPLED','OUTPUT_MATERIAL'):mat.node_tree.nodes.remove(node)
        col=np.zeros((H,W,3),np.float32);nm=np.zeros_like(col);rm=np.zeros_like(col)
        for vi,(axis,sign,a,b) in enumerate(directions):
            p=[None,None,None];p[a]=lo[a]+q*span[a];p[b]=lo[b]+r*span[b]
            p[axis]=np.full_like(q,hi[axis] if sign>0 else lo[axis]);x,y,z=p;ax=np.abs(x)
            rng=np.random.default_rng(9000+ki*11+vi);grain=rng.random(q.shape,dtype=np.float32)-.5
            broad=.44*np.sin(13*x+5*y+8*z)+.25*np.cos(25*z-9*x+12*y)+.13*np.sin(49*x+31*y+13*z)
            ga=lambda d,w:np.exp(-(d/w)**2)
            crease=np.zeros_like(q);stitch=np.zeros_like(q);wear=np.zeros_like(q);flow=np.zeros_like(q)
            if key in ('shirt','shirt_shadow'):
                crease=.32*ga(z-1.70+.15*(ax-.56)+.13*y,.025)+.21*ga(z-1.81+.19*(ax-.56)-.11*y,.025)+.13*ga(z-1.45-.14*x,.022)
                stitch=ga(z-1.70+.13*(ax-.55),.007)*(.15+.85*(np.cos(430*x+70*y)>.25))*.16
                kind='fabric'
            elif key=='blue':
                crease=.17*ga(z-1.49+.13*x+.10*y,.04)+.15*ga(z-1.67-.22*x,.025)
                wear=.12*ga(ax-(.34+.045*np.sin(z*8)),.021)+.17*ga(z-.88-.13*ax,.028)
                stitch=.19*ga(ax-(.34+.045*np.sin(z*8)),.005)*(np.sin(310*z)>.1)
                kind='fabric'
            elif key=='pants':
                crease=.31*ga(z-.68-.26*y+.10*ax,.024)+.25*ga(z-.82+.21*y-.08*ax,.028)+.15*ga(z-1.04+.18*y,.035)
                seam=(ax-(.485+.027*np.sin(z*6))) if axis==1 else y+.03*np.sin(z*5)
                stitch=.32*ga(seam,.007)*(np.cos(290*z)>.05);wear=.13*ga(seam,.022)
                kind='fabric'
            elif key in ('leather','leather_light','boots','sole'):
                kind='leather'
                if key in ('boots','sole'):
                    crease=.24*ga(z-.16-.09*y,.015)+.22*ga(z-.28+.13*y,.017)+.19*ga(z-.37+.10*y,.020)
                    seam=(ax-.332) if axis==1 else y+.016
                    stitch=.34*ga(seam,.006)*(np.cos(330*z)>.1);wear=.16*ga(z-.08,.018)+.10*ga(seam,.018)
                else:
                    glove=ax>.62
                    cuff=ga(z-1.48+.18*(ax-.74),.019)*glove
                    crease=.27*cuff+.17*ga(z-1.23+.22*(ax-.84),.020)*glove+.12*ga(z-1.14+.08*np.sin(34*x),.012)*glove
                    seam=np.minimum(abs(ax-.265),abs(ax-.48))
                    pouch=(~glove)&(z>1.)&(z<1.45)
                    stitch=.32*(ga(seam,.006)*(np.cos(360*z)>.1)*pouch+ga(z-1.36,.006)*(np.cos(370*x+120*y)>.1)*pouch+ga(z-1.49+.18*(ax-.74),.006)*(np.cos(430*x+100*y)>.1)*glove)
                    wear=.13*ga(seam,.018)*pouch+.20*cuff+.09*ga(z-1.42,.015)*(~glove)
            elif key=='hair':
                kind='hair';a0=np.arctan2(x,y-.025)
                # Directional curved beard strokes and broader clumps.
                curve=x/(.10+.24*np.clip((z-2.09)/.30,0,1))+.075*np.sin(14*z)
                phase=curve*55+np.sin(31*z+6*x)
                flow=.27*np.sin(phase)+.13*np.sin(phase*2.31)+.08*np.cos(phase*4.12)
                if vi in (1,2,3):flow=.24*np.sin(a0*39+z*7)+.12*np.sin(a0*77-z*11)
                crease=.10*ga(z-2.355+.08*(ax-.07)**2,.010)*(ax<.12)
                wear=.12*ga(z-2.27,.12)
            elif key in ('cap','cap_shadow'):
                kind='fabric';theta=np.arctan2(y,x)
                panel=np.sin(theta*4+.1)
                crease=.18*ga(panel,.11)+.16*ga(z-2.574,.007)
                stitch=.28*ga(panel,.045)*(np.cos(220*z+100*np.sqrt(x*x+y*y))>.1)
                wear=.13*ga(z-2.59,.015)
            elif key=='wood':
                kind='wood';flow=.23*np.sin(90*x-21*z+2*np.sin(19*z))+.12*np.sin(183*x-40*z)
            elif key in ('metal','steel_edge','gold'):
                kind='metal';flow=.13*np.sin(77*x+13*z+19*y)+.07*np.cos(149*z-41*x)
                wear=.18*ga(z-.54,.10)+.12*np.maximum(0,np.sin(17*x+11*y+31*z))
            else:
                kind='fiber';flow=.17*np.sin(120*x+120*z)+.12*np.sin(180*y+80*z)
            # Photo-based grain modulated to keep the reference's stylized colors.
            if kind in scans:
                scan=scans[kind];ii=np.mod(np.floor((q*2.5+.17*vi)*(scan.shape[1]-1)).astype(int),scan.shape[1]);jj=np.mod(np.floor((r*3.0+.11*ki)*(scan.shape[0]-1)).astype(int),scan.shape[0])
                fine=(scan[jj,ii]-1)*.38
            else:
                fine=.075*np.sin(390*q)*np.cos(390*r)+.06*grain
            height=.13*broad+flow*.45+fine*.32-crease*.60+stitch*.30
            tone=np.clip(1+.16*broad+flow+fine-.68*crease+wear,.42,1.65)
            rgb=np.clip(base[None,None,:]*tone[:,:,None]+stitch[:,:,None]*np.array([.18,.115,.050]),0,1)
            # normal from the region height field, clamped to avoid extreme noise.
            dx=(np.roll(height,-1,axis=1)-np.roll(height,1,axis=1))*1.75
            dy=(np.roll(height,-1,axis=0)-np.roll(height,1,axis=0))*1.75
            normal=np.stack((-dx,-dy,np.ones_like(dx)),axis=2);normal/=np.linalg.norm(normal,axis=2,keepdims=True)
            y0=(vi//3)*T;x0=(vi%3)*T
            col[y0:y0+T,x0:x0+T]=srgb(rgb);nm[y0:y0+T,x0:x0+T]=normal*.5+.5
            rm[y0:y0+T,x0:x0+T]=np.stack((np.ones_like(q),np.clip(rough-.10*wear+.09*crease+.05*broad,.13,.99),np.full_like(q,metal)),axis=2)
        c=rgba_image(mat,key,'paint',col,'sRGB');mat.node_tree.links.new(c.outputs['Color'],bsdf.inputs['Base Color'])
        n=rgba_image(mat,key,'normal',nm,'Non-Color');nn=mat.node_tree.nodes.new('ShaderNodeNormalMap');nn.inputs['Strength'].default_value=.82
        mat.node_tree.links.new(n.outputs['Color'],nn.inputs['Color']);mat.node_tree.links.new(nn.outputs['Normal'],bsdf.inputs['Normal'])
        mr=rgba_image(mat,key,'metalrough',rm,'Non-Color');sep=mat.node_tree.nodes.new('ShaderNodeSeparateColor')
        mat.node_tree.links.new(mr.outputs['Color'],sep.inputs['Color']);mat.node_tree.links.new(sep.outputs['Green'],bsdf.inputs['Roughness']);mat.node_tree.links.new(sep.outputs['Blue'],bsdf.inputs['Metallic'])
        for p in polys:
            axis=max(range(3),key=lambda k:abs(p.normal[k]));sign=1 if p.normal[axis]>0 else -1
            vi=next(i for i,(a,b,_,__) in enumerate(directions) if a==axis and b==sign);_,_,a,b=directions[vi]
            for li in p.loop_indices:
                co=mesh.data.vertices[mesh.data.loops[li].vertex_index].co
                u0=max(.004,min(.996,(co[a]-lo[a])/span[a]));v0=max(.004,min(.996,(co[b]-lo[b])/span[b]))
                uv.data[li].uv=((vi%3+u0)/3,(vi//3+v0)/2)
        log('Localized paint atlas '+key)
    return {'method':'six position-dependent material projections; seam, fold, hair-flow and wear masks','CC0_scans':sources}


def add_region_paint(mesh):
    """Bake material-specific UV atlases from actual Poly Haven CC0 PBR source maps."""
    import numpy as np, urllib.request
    uv=mesh.data.uv_layers.active
    keys=['shirt','shirt_shadow','blue','pants','leather','leather_light','glove_leather','boots','cap','cap_shadow','hair','wood','metal','steel_edge','gold','sole','rope']
    T=384;H=2*T;W=3*T
    q,r=np.meshgrid(np.linspace(0,1,T,dtype=np.float32),np.linspace(0,1,T,dtype=np.float32))
    directions=[(1,-1,0,2),(1,1,0,2),(0,-1,1,2),(0,1,1,2),(2,1,0,1),(2,-1,0,1)]
    def rgba_image(mat,key,suffix,arr,space):
        im=bpy.data.images.new('Region_'+key+'_'+suffix,width=W,height=H,alpha=False);im.colorspace_settings.name=space
        data=np.ones((H,W,4),np.float32);data[:,:,:3]=np.clip(arr,0,1);im.pixels.foreach_set(data.ravel());im.update();im.pack()
        node=mat.node_tree.nodes.new('ShaderNodeTexImage');node.image=im;node.extension='EXTEND';return node
    def srgb(a):return np.where(a<=.0031308,12.92*a,1.055*np.power(np.clip(a,0,1),1/2.4)-.055)
    def read_map(path,non_color=True):
        im=bpy.data.images.load(path,check_existing=False)
        if non_color:im.colorspace_settings.name='Non-Color'
        w,h=im.size;px=np.empty(len(im.pixels),np.float32);im.pixels.foreach_get(px)
        arr=px.reshape((h,w,4))[:,:,:3].copy();bpy.data.images.remove(im);return arr
    def get_entry(level,names):
        for name in names:
            entry=level.get(name)
            if isinstance(entry,dict):
                fileinfo=entry.get('jpg') or entry.get('png') or entry.get('exr')
                if isinstance(fileinfo,dict) and fileinfo.get('url'):return name,fileinfo
        return None,None
    def load_asset(slug):
        cache=os.path.join(OUTPUT_DIR,'polyhaven_cache',slug);os.makedirs(cache,exist_ok=True)
        req=urllib.request.Request('https://api.polyhaven.com/files/'+slug,
            headers={'User-Agent':'RTS-HumanPeasant/0.7.0 (https://github.com/NOB-CSI/RTS-Blender-Cloud; PBR character assets)'})
        with urllib.request.urlopen(req,timeout=30) as response:files=json.load(response)
        # Poly Haven /files/{id} is a map-name -> resolution -> format tree:
        # files["Diffuse"]["1k"]["jpg"]["url"], not files["textures"]["1k"].
        aliases={'diff':('Diffuse',),'normal':('nor_gl','nor_dx'),'rough':('Rough',),
                 'ao':('AO',),'disp':('Displacement',),'metal':('Metal',)}
        maps={};used={};normal_type=''
        for label,names in aliases.items():
            selected=None
            for map_name in names:
                entry=files.get(map_name)
                if not isinstance(entry,dict):continue
                for resolution in ('1k','2k','4k'):
                    variants=entry.get(resolution)
                    if not isinstance(variants,dict):continue
                    for ext in ('jpg','png','exr'):
                        info=variants.get(ext)
                        if isinstance(info,dict) and info.get('url'):
                            selected=(map_name,ext,info);break
                    if selected:break
                if selected:break
            if not selected:continue
            map_name,ext,info=selected
            local=os.path.join(cache,label+'.'+ext)
            if not os.path.isfile(local) or os.path.getsize(local)<1024:
                req=urllib.request.Request(info['url'],headers={'User-Agent':'RTS-HumanPeasant/0.7.0 (https://github.com/NOB-CSI/RTS-Blender-Cloud; PBR map download)'})
                with urllib.request.urlopen(req,timeout=60) as response:raw=response.read(20*1024*1024)
                with open(local,'wb') as out:out.write(raw)
            maps[label]=read_map(local,non_color=(label!='diff'));used[label]=info['url']
            if label=='normal':normal_type=map_name
        if 'diff' not in maps or 'normal' not in maps or 'rough' not in maps:
            raise RuntimeError('Missing required Poly Haven Diffuse/nor_gl/Rough maps for '+slug+': '+str(list(maps))+'; API keys='+str(list(files.keys())[:20]))
        used['normal_type']=normal_type
        return maps,{'asset':slug,'license':'CC0','maps':used,'api':'https://api.polyhaven.com/files/'+slug}
    source_maps={};source_report={}
    for kind,slug in {'fabric':'rough_linen','leather':'brown_leather','wood':'fine_grained_wood','metal':'metal_plate_02'}.items():
        source_maps[kind],source_report[kind]=load_asset(slug);log('Loaded Poly Haven CC0 maps '+slug+': '+','.join(source_maps[kind].keys()))
    def sample(arr,uu,vv):
        h,w=arr.shape[:2];ix=np.mod(np.floor(np.mod(uu,1)*(w-1)).astype(np.int32),w);iy=np.mod(np.floor(np.mod(vv,1)*(h-1)).astype(np.int32),h)
        return arr[iy,ix]
    material_kind={'shirt':'fabric','shirt_shadow':'fabric','blue':'fabric','pants':'fabric','cap':'fabric','cap_shadow':'fabric',
        'leather':'leather','leather_light':'leather','glove_leather':'leather','boots':'leather','sole':'leather',
        'wood':'wood','metal':'metal','steel_edge':'metal','gold':'metal','hair':'hair','rope':'fiber'}
    for ki,key in enumerate(keys):
        mat=MAT[key];polys=[p for p in mesh.data.polygons if mesh.data.materials[p.material_index]==mat]
        if not polys:continue
        ids=sorted({i for p in polys for i in p.vertices});coords=np.array([mesh.data.vertices[i].co[:] for i in ids],np.float32)
        lo=coords.min(axis=0)-.012;hi=coords.max(axis=0)+.012;span=np.maximum(.035,hi-lo)
        base=np.array(mat.diffuse_color[:3],np.float32);bsdf=mat.node_tree.nodes.get('Principled BSDF')
        rough=float(bsdf.inputs['Roughness'].default_value);metal=float(bsdf.inputs['Metallic'].default_value)
        for node in list(mat.node_tree.nodes):
            if node.type not in ('BSDF_PRINCIPLED','OUTPUT_MATERIAL'):mat.node_tree.nodes.remove(node)
        col=np.zeros((H,W,3),np.float32);nm=np.zeros_like(col);rm=np.zeros_like(col);height_atlas=np.zeros_like(col)
        kind=material_kind[key];src=source_maps.get(kind)
        for vi,(axis,sign,a,b) in enumerate(directions):
            p=[None,None,None];p[a]=lo[a]+q*span[a];p[b]=lo[b]+r*span[b];p[axis]=np.full_like(q,hi[axis] if sign>0 else lo[axis])
            x,y,z=p;ax=np.abs(x);rng=np.random.default_rng(9000+ki*11+vi);grain=rng.random(q.shape,dtype=np.float32)-.5
            broad=.34*np.sin(13*x+5*y+8*z)+.20*np.cos(25*z-9*x+12*y)+.10*np.sin(49*x+31*y+13*z)
            ga=lambda d,w:np.exp(-(d/w)**2);crease=np.zeros_like(q);stitch=np.zeros_like(q);wear=np.zeros_like(q);flow=np.zeros_like(q)
            if key in ('shirt','shirt_shadow'):
                crease=.38*ga(z-1.69+.15*(ax-.56)+.13*y,.025)+.25*ga(z-1.81+.19*(ax-.56)-.11*y,.025)+.18*ga(z-1.45-.14*x,.022)
                stitch=ga(z-1.70+.13*(ax-.55),.006)*(.15+.85*(np.cos(430*x+70*y)>.25))*.12
            elif key=='blue':
                crease=.22*ga(z-1.49+.13*x+.10*y,.04)+.19*ga(z-1.67-.22*x,.025)
                wear=.13*ga(ax-(.34+.045*np.sin(z*8)),.021)+.17*ga(z-.88-.13*ax,.028)
                stitch=.20*ga(ax-(.34+.045*np.sin(z*8)),.005)*(np.sin(310*z)>.1)
            elif key=='pants':
                crease=.36*ga(z-.68-.26*y+.10*ax,.024)+.30*ga(z-.82+.21*y-.08*ax,.028)+.21*ga(z-1.04+.18*y,.035)
                seam=(ax-(.485+.027*np.sin(z*6))) if axis==1 else y+.03*np.sin(z*5)
                stitch=.32*ga(seam,.006)*(np.cos(290*z)>.05);wear=.14*ga(seam,.022)
            elif key in ('leather','leather_light','glove_leather','boots','sole'):
                if key in ('boots','sole'):
                    crease=.27*ga(z-.16-.09*y,.015)+.25*ga(z-.28+.13*y,.017)+.20*ga(z-.37+.10*y,.020)
                    seam=(ax-.332) if axis==1 else y+.016;stitch=.34*ga(seam,.006)*(np.cos(330*z)>.1);wear=.18*ga(z-.08,.018)+.12*ga(seam,.018)
                else:
                    glove=ax>.62;cuff=ga(z-1.48+.18*(ax-.74),.019)*glove
                    crease=.30*cuff+.20*ga(z-1.23+.22*(ax-.84),.020)*glove+.15*ga(z-1.14+.08*np.sin(34*x),.012)*glove
                    seam=np.minimum(abs(ax-.265),abs(ax-.48));pouch=(~glove)&(z>1.)&(z<1.45)
                    stitch=.32*(ga(seam,.006)*(np.cos(360*z)>.1)*pouch+ga(z-1.36,.006)*(np.cos(370*x+120*y)>.1)*pouch+ga(z-1.49+.18*(ax-.74),.006)*(np.cos(430*x+100*y)>.1)*glove)
                    wear=.14*ga(seam,.018)*pouch+.22*cuff+.10*ga(z-1.42,.015)*(~glove)
            elif key=='hair':
                a0=np.arctan2(x,y-.025);curve=x/(.10+.24*np.clip((z-2.09)/.30,0,1))+.075*np.sin(14*z)
                phase=curve*55+np.sin(31*z+6*x);flow=.27*np.sin(phase)+.13*np.sin(phase*2.31)+.08*np.cos(phase*4.12)
                if vi in (1,2,3):flow=.24*np.sin(a0*39+z*7)+.12*np.sin(a0*77-z*11)
                crease=.10*ga(z-2.355+.08*(ax-.07)**2,.010)*(ax<.12);wear=.12*ga(z-2.27,.12)
            elif key in ('cap','cap_shadow'):
                theta=np.arctan2(y,x);panel=np.sin(theta*4+.1);crease=.18*ga(panel,.11)+.16*ga(z-2.574,.007)
                stitch=.28*ga(panel,.045)*(np.cos(220*z+100*np.sqrt(x*x+y*y))>.1);wear=.13*ga(z-2.59,.015)
            elif key=='wood':flow=.23*np.sin(90*x-21*z+2*np.sin(19*z))+.12*np.sin(183*x-40*z)
            elif key in ('metal','steel_edge','gold'):flow=.13*np.sin(77*x+13*z+19*y)+.07*np.cos(149*z-41*x);wear=.18*ga(z-.54,.10)+.12*np.maximum(0,np.sin(17*x+11*y+31*z))
            else:flow=.17*np.sin(120*x+120*z)+.12*np.sin(180*y+80*z)
            uu=q*2.5+.17*vi;vv=r*3.0+.11*ki
            if src:
                diff=sample(src['diff'],uu,vv);luma=diff[:,:,0]*.2126+diff[:,:,1]*.7152+diff[:,:,2]*.0722
                fine=np.clip(luma/(float(luma.mean())+1e-6),.55,1.45)-1;rough_src=sample(src['rough'],uu,vv)[:,:,0]
                normal_src=sample(src['normal'],uu,vv)*2-1
                if source_report[kind]['maps'].get('normal_type')=='nor_dx':normal_src[:,:,1]*=-1
                disp_src=sample(src['disp'],uu,vv)[:,:,0] if 'disp' in src else fine
                ao_src=sample(src['ao'],uu,vv)[:,:,0] if 'ao' in src else np.ones_like(q)
                metal_src=sample(src['metal'],uu,vv)[:,:,0] if 'metal' in src else np.full_like(q,metal)
            else:
                fine=.045*np.sin(390*q)*np.cos(390*r)+.035*grain;rough_src=np.full_like(q,rough)
                normal_src=np.zeros((T,T,3),np.float32);normal_src[:,:,2]=1;disp_src=fine;ao_src=np.ones_like(q);metal_src=np.full_like(q,metal)
            height=.10*broad+flow*.35+fine*.25-.65*crease+.28*stitch+.12*(disp_src-.5)
            dx=(np.roll(height,-1,axis=1)-np.roll(height,1,axis=1))*1.45;dy=(np.roll(height,-1,axis=0)-np.roll(height,1,axis=0))*1.45
            generated=np.stack((-dx,-dy,np.ones_like(dx)),axis=2);generated/=np.linalg.norm(generated,axis=2,keepdims=True)
            combined=normal_src*.52+generated*.48;combined/=np.maximum(1e-6,np.linalg.norm(combined,axis=2,keepdims=True))
            tone=np.clip(1+.16*broad+.32*fine+flow-.68*crease+wear,.45,1.55)
            rgb=np.clip(base[None,None,:]*tone[:,:,None]*(.94+.06*ao_src[:,:,None]),0,1)
            roughness=np.clip(rough*(.72+.28*rough_src)-.10*wear+.09*crease+.04*broad,.13,.99)
            metallic=np.clip(metal_src,0,1) if kind=='metal' else np.full_like(q,metal);y0=(vi//3)*T;x0=(vi%3)*T
            col[y0:y0+T,x0:x0+T]=srgb(rgb);nm[y0:y0+T,x0:x0+T]=combined*.5+.5
            rm[y0:y0+T,x0:x0+T]=np.stack((np.ones_like(q),roughness,metallic),axis=2)
            height_atlas[y0:y0+T,x0:x0+T]=np.repeat(np.clip(height*.5+.5,0,1)[:,:,None],3,axis=2)
        c=rgba_image(mat,key,'cc0_basecolor',col,'sRGB');mat.node_tree.links.new(c.outputs['Color'],bsdf.inputs['Base Color'])
        n=rgba_image(mat,key,'cc0_normal',nm,'Non-Color');nn=mat.node_tree.nodes.new('ShaderNodeNormalMap');nn.inputs['Strength'].default_value=.72;mat.node_tree.links.new(n.outputs['Color'],nn.inputs['Color'])
        h=rgba_image(mat,key,'detail_height',height_atlas,'Non-Color');bump=mat.node_tree.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.10;bump.inputs['Distance'].default_value=.008
        mat.node_tree.links.new(h.outputs['Color'],bump.inputs['Height']);mat.node_tree.links.new(nn.outputs['Normal'],bump.inputs['Normal']);mat.node_tree.links.new(bump.outputs['Normal'],bsdf.inputs['Normal'])
        mr=rgba_image(mat,key,'cc0_metalrough',rm,'Non-Color');sep=mat.node_tree.nodes.new('ShaderNodeSeparateColor')
        mat.node_tree.links.new(mr.outputs['Color'],sep.inputs['Color']);mat.node_tree.links.new(sep.outputs['Green'],bsdf.inputs['Roughness']);mat.node_tree.links.new(sep.outputs['Blue'],bsdf.inputs['Metallic'])
        for poly in polys:
            axis=max(range(3),key=lambda k:abs(poly.normal[k]));sign=1 if poly.normal[axis]>0 else -1
            vi=next(i for i,(a,b,_,__) in enumerate(directions) if a==axis and b==sign);_,_,a,b=directions[vi]
            for li in poly.loop_indices:
                co=mesh.data.vertices[mesh.data.loops[li].vertex_index].co
                u0=max(.004,min(.996,(co[a]-lo[a])/span[a]));v0=max(.004,min(.996,(co[b]-lo[b])/span[b]))
                uv.data[li].uv=((vi%3+u0)/3,(vi//3+v0)/2)
        log('CC0 PBR region atlas: '+key)
    return {'method':'six-direction atlas with real diffuse, normal-GL, roughness, AO and displacement maps plus local wear masks',
        'CC0_scans':source_report,'attribution':'3D assets and source textures from Poly Haven (https://polyhaven.com), CC0; live API User-Agent used.'}

def join_and_skin(armature):
    if not PARTS:
        raise RuntimeError("No character mesh parts were created.")
    deselect_all()
    for obj in PARTS:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = PARTS[0]
    bpy.ops.object.join()
    mesh_obj = bpy.context.object
    mesh_obj.name = "HumanPeasant_Mesh"
    mesh_obj.data.name = "HumanPeasant_Geometry"
    # Flat-ish stylized facets; keep bevels and sphere normals as authored.
    arm_mod = mesh_obj.modifiers.new("Armature Deform", 'ARMATURE')
    arm_mod.object = armature
    mesh_obj.parent = armature
    mesh_obj.matrix_parent_inverse = armature.matrix_world.inverted()
    mesh_obj["asset_role"] = "RTS humanoid worker prototype"
    armature["asset_role"] = "Humanoid skeleton"
    return mesh_obj

# ---------------------------------------------------------------------------
# Animation clips
# ---------------------------------------------------------------------------

def ensure_action_slot(armature_obj, action):
    """Handle Blender 4.4+ layered action slots while remaining compatible."""
    ad = armature_obj.animation_data
    if hasattr(action, "slots"):
        try:
            if len(action.slots) == 0:
                slot = action.slots.new(id_type='OBJECT', name=armature_obj.name)
            else:
                slot = action.slots[0]
            if hasattr(ad, "action_slot"):
                ad.action_slot = slot
        except Exception as exc:
            log("Action slot compatibility note: " + str(exc))

def reset_pose(armature_obj):
    for pb in armature_obj.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (0.0, 0.0, 0.0)
        pb.location = (0.0, 0.0, 0.0)

def validate_action_keyframes(name, keyframes, bone_names):
    """Fail early with the exact clip, frame, bone and channel on bad data."""
    for frame, pose in keyframes:
        for bone_name, values in pose.items():
            if bone_name not in bone_names:
                raise ValueError(f"{name} frame {frame}: unknown bone {bone_name}")
            for channel, vector in values.items():
                if channel not in ('rot', 'loc'):
                    raise ValueError(f"{name} frame {frame}: {bone_name} unknown channel {channel}")
                if not isinstance(vector, (tuple, list)) or len(vector) != 3:
                    raise ValueError(f"{name} frame {frame}: {bone_name}.{channel} needs 3 components, got {vector!r}")
                if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in vector):
                    raise ValueError(f"{name} frame {frame}: {bone_name}.{channel} has invalid numeric data {vector!r}")


def create_action(armature_obj, name, keyframes):
    validate_action_keyframes(name, keyframes, {pb.name for pb in armature_obj.pose.bones})
    log(f"Building animation {name} ({len(keyframes)} key poses)")
    ad = armature_obj.animation_data_create()
    ad.action = None
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    ad.action = action
    ensure_action_slot(armature_obj, action)

    scene = bpy.context.scene
    # Key every animated channel at every authored frame, including zero
    # values, so a sparse pose cannot accidentally leak into another frame.
    channels = {(pb.name, channel) for pb in armature_obj.pose.bones for channel in ("rot", "loc")}
    for frame, pose_values in keyframes:
        scene.frame_set(frame)
        reset_pose(armature_obj)
        for bone_name, channel in sorted(channels):
            pb = armature_obj.pose.bones[bone_name]
            values = pose_values.get(bone_name, {})
            if channel == 'rot':
                pb.rotation_euler = values.get(channel, (0., 0., 0.))
                pb.keyframe_insert(data_path='rotation_euler', frame=frame)
            elif channel == 'loc':
                pb.location = values.get(channel, (0., 0., 0.))
                pb.keyframe_insert(data_path='location', frame=frame)

    # Use smooth interpolation where the legacy F-Curve API is available.
    try:
        for fc in action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'
    except Exception:
        pass
    return action

REQUIRED_CLIPS=('Idle','Walk','Run','Attack','Chop','Mine','Build','Repair','Carry','Death')

def build_animations(armature_obj):
    # Authored in-place skeletal motion. Rotations below are local bone axes.
    def pose(**kw):
        out={}
        for k,val in kw.items():
            name=k.replace('_L','.L').replace('_R','.R')
            if name=='height': out['root']={'loc':(0.0,float(val),0.0)}
            else: out[name]={'rot':tuple(math.radians(a) for a in val)}
        return out
    def clip(name, items, loop=False):
        if loop: items=items+[(items[-1][0]+(items[1][0]-items[0][0]),items[0][1])]
        create_action(armature_obj,name,items)
    def gait(name,duration,amp,knee,arm_amp,bob,lean,carry=False):
        keys=[]
        for i in range(9):
            t=i/8; ph=2*math.pi*t
            a=math.cos(ph); l=max(0,math.sin(ph)); r=max(0,-math.sin(ph))
            frame=1+round(duration*t)
            p=pose(thigh_L=(amp*a,0,0),thigh_R=(-amp*a,0,0),
                shin_L=(-knee*l,0,0),shin_R=(-knee*r,0,0),
                foot_L=(knee*l*.35-amp*a*.18,0,0),foot_R=(knee*r*.35+amp*a*.18,0,0),
                pelvis=(0,5*a,2*a),spine=(lean,-3*a,0),chest=(0,-4*a,-2*a),
                head=(-lean*.5,2*a,0),
                upper_arm_L=((-22 if carry else -arm_amp*a),0,0),
                upper_arm_R=((-22 if carry else arm_amp*a*.65),0,0),
                forearm_L=((-52 if carry else -14-12*r),0,0),
                forearm_R=((-52 if carry else -18-8*l),0,0),
                height=bob*(1-math.cos(2*ph))*.5)
            keys.append((frame,p))
        keys[-1]=(keys[-1][0],keys[0][1])
        create_action(armature_obj,name,keys)
    clip('Idle',[(1,pose(upper_arm_L=(0,0,2),upper_arm_R=(0,0,-2))),
        (13,pose(chest=(2,2,0),spine=(1,0,0),head=(-2,-2,0),forearm_R=(-4,0,0),height=.008)),
        (25,pose(chest=(-1,-2,0),head=(1,2,0),forearm_L=(-3,0,0)))],True)
    gait('Walk',24,27,43,22,.022,2)
    gait('Run',16,43,65,38,.055,9)
    gait('Carry',28,20,31,12,.014,4,True)
    neutral=pose()
    wind=pose(pelvis=(0,-12,0),spine=(-6,-9,0),chest=(-9,-20,0),head=(4,10,0),
        upper_arm_R=(-110,0,-16),forearm_R=(-53,0,0),hand_R=(8,0,0),
        upper_arm_L=(-30,0,13),forearm_L=(-24,0,0),thigh_L=(10,0,0),thigh_R=(-7,0,0),shin_L=(-17,0,0),height=-.025)
    hit=pose(pelvis=(5,10,0),spine=(14,12,0),chest=(18,20,0),head=(-5,-6,0),
        upper_arm_R=(40,0,12),forearm_R=(18,0,0),hand_R=(-8,0,0),
        upper_arm_L=(12,0,-6),forearm_L=(-25,0,0),thigh_L=(17,0,0),thigh_R=(6,0,0),shin_L=(-25,0,0),shin_R=(-15,0,0),height=-.075)
    clip('Attack',[(1,neutral),(5,wind),(9,hit),(12,hit),(17,pose(chest=(5,3,0),upper_arm_R=(10,0,0),forearm_R=(-18,0,0))),(23,neutral)])
    clip('Chop',[(1,neutral),(8,wind),(14,hit),(17,pose(chest=(14,18,0),upper_arm_R=(25,0,8),forearm_R=(12,0,0),height=-.05)),(22,neutral),(29,neutral)])
    mine_wind=pose(spine=(-4,0,0),chest=(-12,-6,0),upper_arm_R=(-125,0,-7),forearm_R=(-60,0,0),upper_arm_L=(-35,0,0),forearm_L=(-32,0,0),thigh_L=(12,0,0),shin_L=(-18,0,0),height=-.03)
    mine_hit=pose(spine=(21,0,0),chest=(24,8,0),head=(-8,0,0),upper_arm_R=(50,0,0),forearm_R=(12,0,0),upper_arm_L=(20,0,0),forearm_L=(-32,0,0),thigh_L=(28,0,0),thigh_R=(22,0,0),shin_L=(-35,0,0),shin_R=(-30,0,0),height=-.13)
    clip('Mine',[(1,neutral),(9,mine_wind),(15,mine_hit),(19,mine_hit),(27,neutral),(33,neutral)])
    for name,low in [('Build',False),('Repair',True)]:
        frames=[]
        for i in range(7):
            t=i/6; swing=math.sin(2*math.pi*t)
            frames.append((1+i*4,pose(spine=(12 if low else 5,0,0),chest=(8,-5+5*swing,0),
                head=(-4,3*swing,0),upper_arm_R=(-45-28*swing,0,-8),forearm_R=(-42+24*swing,0,0),
                upper_arm_L=(-28,0,8),forearm_L=(-50,0,0),
                thigh_L=(22 if low else 8,0,0),thigh_R=(16 if low else 8,0,0),
                shin_L=(-32 if low else -14,0,0),shin_R=(-26 if low else -14,0,0),height=-.12 if low else -.035)))
        frames[-1]=(frames[-1][0],frames[0][1])
        clip(name,frames)
    clip('Death',[(1,neutral),
        (8,pose(chest=(-14,0,8),head=(-16,0,0),upper_arm_L=(-45,0,15),upper_arm_R=(-25,0,-15),thigh_L=(12,0,0),shin_L=(-25,0,0),height=-.07)),
        (17,pose(root=(-44,0,0),pelvis=(0,0,6),chest=(-12,0,0),thigh_L=(12,0,0),thigh_R=(25,0,0),shin_L=(-22,0,0),shin_R=(-28,0,0),upper_arm_L=(-45,0,15),upper_arm_R=(-15,0,-22))),
        (29,pose(root=(-86,0,0),head=(4,0,9),upper_arm_L=(-15,0,22),upper_arm_R=(8,0,-18),forearm_L=(-15,0,0),forearm_R=(-18,0,0),thigh_L=(3,0,0),shin_L=(-8,0,0))),
        (41,pose(root=(-86,0,0),head=(4,0,9),upper_arm_L=(-15,0,22),upper_arm_R=(8,0,-18),forearm_L=(-15,0,0),forearm_R=(-18,0,0),thigh_L=(3,0,0),shin_L=(-8,0,0)))])
    ad=armature_obj.animation_data
    ad.action=bpy.data.actions.get('Idle')
    ensure_action_slot(armature_obj,ad.action)

# ---------------------------------------------------------------------------
# Export and save
# ---------------------------------------------------------------------------

def correct_ground_contact(arm, mesh):
    # Vertical correction sampled every frame on actual evaluated skinned geometry.
    # Not a full foot-locking inverse-kinematics solver.
    ad=arm.animation_data;sc=bpy.context.scene;root=arm.pose.bones['root']
    group_ids={g.index for g in mesh.vertex_groups if g.name in ('foot.L','foot.R')}
    feet=[v.index for v in mesh.data.vertices if any(g.group in group_ids and g.weight>.5 for g in v.groups)]
    if not feet: raise RuntimeError('No weighted foot vertices')
    dg=bpy.context.evaluated_depsgraph_get()
    def low(indices=None):
        e=mesh.evaluated_get(dg);m=e.to_mesh()
        try:
            vs=(m.vertices[i] for i in indices) if indices is not None else iter(m.vertices)
            return min((e.matrix_world@v.co).z for v in vs)
        finally: e.to_mesh_clear()
    report={}
    for name in REQUIRED_CLIPS:
        action=bpy.data.actions[name];ad.action=action;ensure_action_slot(arm,action)
        first,last=[int(round(x)) for x in action.frame_range]
        original=[]
        for frame in range(first,last+1):
            sc.frame_set(frame);bpy.context.view_layer.update()
            z=low(None if name=='Death' else feet)
            original.append((frame,tuple(root.location),z))
        for frame,loc,z in original:
            sc.frame_set(frame);root.location=loc
            root.location.y+=.006-z
            root.keyframe_insert(data_path='location',frame=frame)
        worst=0.
        for frame,_,_ in original:
            sc.frame_set(frame);bpy.context.view_layer.update()
            worst=max(worst,abs(low(None if name=='Death' else feet)-.006))
        report[name]={'frames':len(original),'max_root_correction':max(abs(.006-z) for _,_,z in original),
            'max_ground_height_error':worst,'scope':'full mesh' if name=='Death' else 'foot weighted vertices'}
        log('Ground sample '+name+': '+str(report[name]))
    ad.action=bpy.data.actions['Idle'];ensure_action_slot(arm,ad.action);sc.frame_set(1)
    return {'method':'vertical root correction at integer frames, no horizontal IK','clips':report}

def enable_gltf_exporter():
    if hasattr(bpy.ops.export_scene, "gltf"):
        return
    try:
        import addon_utils
        addon_utils.enable("io_scene_gltf2", default_set=True, persistent=True)
    except Exception as exc:
        log("Could not auto-enable glTF exporter: " + str(exc))
    if not hasattr(bpy.ops.export_scene, "gltf"):
        raise RuntimeError("Blender glTF exporter is unavailable in this installation.")

def export_glb(mesh_obj, armature_obj):
    enable_gltf_exporter()
    deselect_all()
    mesh_obj.select_set(True)
    armature_obj.select_set(True)
    bpy.context.view_layer.objects.active = armature_obj

    common = dict(
        filepath=GLB_PATH,
        export_format='GLB',
        use_selection=True,
        export_animations=True,
        export_skins=True,
        export_yup=True,
    )
    bpy.ops.export_scene.gltf(
        **common,
        export_animation_mode='ACTIONS',
        export_anim_single_armature=True,
        export_reset_pose_bones=True,
        export_frame_step=1,
    )

def validate_glb(path, blended_vertices, ground_report=None, sculpt_report=None):
    # Inspect the actual exported GLB, rather than assuming export succeeded.
    with open(path, 'rb') as f:
        magic, version, length = struct.unpack('<4sII', f.read(12))
        if magic != b'glTF' or version != 2 or length != os.path.getsize(path):
            raise RuntimeError('Invalid GLB header or length')
        size, kind = struct.unpack('<I4s', f.read(8))
        if kind != b'JSON':
            raise RuntimeError('GLB JSON chunk not found')
        data = json.loads(f.read(size).decode('utf-8'))
    skins = data.get('skins', [])
    nodes = data.get('nodes', [])
    joints = {j for skin in skins for j in skin.get('joints', [])}
    animations = data.get('animations', [])
    clip_names = [a.get('name', '') for a in animations]
    animated = {a.get('name'): sum(c.get('target', {}).get('node') in joints
                                  for c in a.get('channels', []))
                for a in animations}
    skinned_mesh = any('skin' in n and 'mesh' in n for n in nodes)
    passed = bool(data.get('meshes') and skinned_mesh and len(joints) >= 18
                  and all(animated.get(name, 0) > 0 for name in REQUIRED_CLIPS)
                  and all('JOINTS_0' in p['attributes'] and 'WEIGHTS_0' in p['attributes']
                          for m in data.get('meshes',[]) for p in m['primitives']))
    pbr_sources = (sculpt_report or {}).get('regional_paint',{}).get('CC0_scans',{})
    passed = passed and len(pbr_sources)>=4 and len(data.get('images',[])) >= 10 and set(REQUIRED_CLIPS).issubset(clip_names) and sum('normalTexture' in m for m in data.get('materials',[])) >=10 and sum('metallicRoughnessTexture' in m.get('pbrMetallicRoughness',{}) for m in data.get('materials',[]))>=10
    report = {
        'status': 'PASS' if passed else 'FAIL',
        'blender_version': bpy.app.version_string,
        'asset_version': '0.7.3',
        'polyhaven_cc0_source_count': len(pbr_sources),
        'polyhaven_attribution': '3D assets and source textures from Poly Haven (https://polyhaven.com), CC0',
        'blended_vertices_in_blender': blended_vertices,
        'glb_bytes': os.path.getsize(path),
        'triangles': sum(data['accessors'][p['indices']]['count']//3 for m in data.get('meshes',[]) for p in m['primitives'] if 'indices' in p and p.get('mode',4)==4),
        'image_count': len(data.get('images',[])),
        'normal_map_materials': sum('normalTexture' in m for m in data.get('materials',[])),
        'metalrough_map_materials': sum('metallicRoughnessTexture' in m.get('pbrMetallicRoughness',{}) for m in data.get('materials',[])),
        'ground_contact': ground_report,
        'anatomical_layer_report': sculpt_report,
        'exported_vertices': sum(data['accessors'][p['attributes']['POSITION']]['count'] for m in data.get('meshes',[]) for p in m['primitives']),
        'all_primitives_have_skin_attributes': all('JOINTS_0' in p['attributes'] and 'WEIGHTS_0' in p['attributes'] for m in data.get('meshes',[]) for p in m['primitives']),
        'mesh_count': len(data.get('meshes', [])),
        'material_count': len(data.get('materials', [])),
        'skin_count': len(skins),
        'joint_count': len(joints),
        'has_skinned_mesh': skinned_mesh,
        'animation_names': clip_names,
        'animation_joint_channels': animated,
        'note': 'Structural checks only; visual quality and deformation still need inspection.'
    }
    with open(os.path.join(OUTPUT_DIR, 'validation_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    log(json.dumps(report, indent=2))
    if not passed:
        raise RuntimeError('GLB structural validation failed; see validation_report.json')


def render_authoring_stages(mesh_obj):
    # Actual Blender renders of the stored source cage and garment layers.
    # The anatomy is a neutral, featureless modeling base under the costume.
    sc=bpy.context.scene
    archive=bpy.data.collections.get('AUTHORING - anatomy and fitted layers')
    if not archive: raise RuntimeError('Missing editable authoring layers')
    out=os.path.join(OUTPUT_DIR,'Human_Peasant_review');os.makedirs(out,exist_ok=True)
    original_world=sc.world
    world=bpy.data.worlds.new('Authoring stage light');world.use_nodes=True
    world.node_tree.nodes.get('Background').inputs['Color'].default_value=(.23,.23,.23,1)
    world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.8
    sc.world=world;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=16
    sc.cycles.use_denoising=True;sc.render.resolution_x=768;sc.render.resolution_y=768
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG'
    camera_data=bpy.data.cameras.new('Authoring stage camera');cam=bpy.data.objects.new(camera_data.name,camera_data)
    sc.collection.objects.link(cam);sc.camera=cam
    camera_data.type='ORTHO';camera_data.ortho_scale=3.12
    center=Vector((0,0,1.36))
    cam.location=center+Vector((2,-7,1.15));cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    lights=[]
    for name,loc,power in [('Key',(3,-4,5),850),('Fill',(-4,-3,2.5),500),('Rim',(1,4,4),650)]:
        ld=bpy.data.lights.new('Authoring '+name,'AREA');ld.energy=power;ld.shape='DISK';ld.size=3
        lamp=bpy.data.objects.new(ld.name,ld);sc.collection.objects.link(lamp);lights.append(lamp)
        lamp.location=loc;lamp.rotation_euler=(center-lamp.location).to_track_quat('-Z','Y').to_euler()
    mesh_obj.hide_render=True
    base=archive.objects.get('01_BODY - connected anatomical cage')
    # Neutral clay color and smooth subdivision of the actual stored cage.
    clay=make_material('Authoring clay',(.40,.39,.37),.95)
    base.data.materials.clear();base.data.materials.append(clay)
    mod=base.modifiers.new('Preview of anatomical cage','SUBSURF');mod.levels=2;mod.render_levels=2
    stage_paths=[]
    try:
        for label,show in [('stage_01_connected_body',lambda o:o==base),
            ('stage_02_body_and_linen',lambda o:o==base or o.name.startswith('SOURCE - 02 Linen')),
            ('stage_03_body_and_clothing',lambda o:o==base or o.name.startswith(('SOURCE - 02 Linen','SOURCE - 03 Blue','SOURCE - 04 Trousers','SOURCE - 05 Leather','SOURCE - 06 Boots')))]:
            for o in archive.objects:
                on=show(o);o.hide_render=not on;o.hide_set(not on)
            bpy.context.view_layer.update()
            filename=os.path.join(out,label+'.png');sc.render.filepath=filename
            bpy.ops.render.render(write_still=True)
            if not os.path.isfile(filename):raise RuntimeError('Missing stage render')
            stage_paths.append(os.path.basename(filename))
    finally:
        mesh_obj.hide_render=False
        for o in archive.objects:o.hide_render=True;o.hide_set(True)
        base.modifiers.remove(mod)
        base.data.materials.clear();base.data.materials.append(MAT['skin'])
        sc.camera=None;sc.world=original_world
        for o in lights+[cam]:bpy.data.objects.remove(o,do_unlink=True)
        bpy.context.view_layer.update()
    return stage_paths

def main():
    log("Starting procedural human peasant build with Blender " + bpy.app.version_string)
    for name in ("validation_report.json", "Human_Peasant.glb"):
        old = os.path.join(OUTPUT_DIR, name)
        if os.path.isfile(old):
            os.remove(old)
    clear_scene()
    MAT.update(create_materials()
    )
    MAT['face_skin']=make_material('Anatomical face - local painted skin',(.58,.32,.19),.78)
    MAT['eye_painted']=make_material('Single eye surface - painted iris',(.56,.50,.39),.32)
    armature = create_armature()
    sculpt_report=build_character()
    mesh_obj = join_and_skin(armature)
    # Match the reference's narrower frontal silhouette and deeper torso/profile.
    armature.scale.x *= .92
    armature.scale.y *= 1.22
    log('Reference proportion correction: X 0.92, Y 1.22, Z 1.00')
    # Blender may suffix duplicate vertex-group names when many separately
    # authored detail splines are joined. Merge bone.001 back into its actual
    # deform bone before validating; never export a zero-weight detail vertex.
    bone_names={b.name for b in armature.data.bones}
    duplicate_groups=[]
    for vg in list(mesh_obj.vertex_groups):
        base=next((bn for bn in sorted(bone_names,key=len,reverse=True)
                   if vg.name.startswith(bn+'.') and vg.name[len(bn)+1:].isdigit()),None)
        if not base:continue
        target=mesh_obj.vertex_groups.get(base)
        if target is None:
            vg.name=base
        else:
            old_index=vg.index
            for vert in mesh_obj.data.vertices:
                for assignment in vert.groups:
                    if assignment.group==old_index and assignment.weight>1e-8:
                        target.add([vert.index],assignment.weight,'ADD')
            duplicate_groups.append(vg)
    for vg in duplicate_groups:mesh_obj.vertex_groups.remove(vg)
    # Normalize each vertex after group merging. If a decorative micro-detail
    # has no matching deform group, bind it to the nearest rest-pose bone and
    # record the count for QA instead of silently shipping an unweighted vertex.
    fallback_weight_vertices=0
    bone_segments=[(b.name,Vector(b.head_local),Vector(b.tail_local)) for b in armature.data.bones]
    for vert in mesh_obj.data.vertices:
        valid=[(mesh_obj.vertex_groups[g.group],g.weight) for g in vert.groups
               if mesh_obj.vertex_groups[g.group].name in bone_names and g.weight>1e-8]
        total=sum(w for _,w in valid)
        if total<=1e-8:
            co=vert.co;best=None
            for name,a,b in bone_segments:
                ab=b-a;den=max(1e-9,ab.length_squared);t=max(0.,min(1.,(co-a).dot(ab)/den))
                dist=(co-(a+ab*t)).length_squared
                if best is None or dist<best[0]:best=(dist,name)
            mesh_obj.vertex_groups[best[1]].add([vert.index],1.0,'REPLACE')
            fallback_weight_vertices+=1
        elif abs(total-1.0)>1e-5:
            for group,weight in valid:group.add([vert.index],weight/total,'REPLACE')
    mesh_obj['fallback_weight_vertices']=fallback_weight_vertices
    log('Vertex-group normalization: '+str(len(duplicate_groups))+' suffixed groups merged; '+str(fallback_weight_vertices)+' nearest-bone fallback vertices')
    add_surface_textures(mesh_obj)
    sculpt_report['regional_paint']=add_region_paint(mesh_obj)
    names={b.name for b in armature.data.bones}
    blended_vertices=0
    for vert in mesh_obj.data.vertices:
        weights=[group.weight for group in vert.groups if mesh_obj.vertex_groups[group.group].name in names]
        if sum(w>0.0001 for w in weights)>1:
            blended_vertices+=1
        if abs(sum(weights)-1.0)>0.001:
            raise RuntimeError(f'Vertex {vert.index} skin weights do not sum to 1: {weights}')
    if not blended_vertices:
        raise RuntimeError('No blended skin weights found')
    log(f'Mesh weight check passed: {len(mesh_obj.data.vertices)} vertices; {blended_vertices} with blended weights')
    mesh_obj['blended_vertices']=blended_vertices
    build_animations(armature)
    ground_report=correct_ground_contact(armature,mesh_obj)

    scene = bpy.context.scene
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 49
    scene.frame_set(1)

    # Set a useful material-colored view for opening the saved project.
    activate(mesh_obj)
    armature.show_in_front = False
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                space=area.spaces.active
                space.shading.type='SOLID'
                space.shading.color_type='MATERIAL'
                space.overlay.show_overlays=False
                if space.region_3d:
                    space.region_3d.view_location=(0,0,1.35)
                    space.region_3d.view_distance=5.0
                    space.region_3d.view_rotation=Vector((0.9,-3.0,1.2)).to_track_quat('Z','Y')
    # Render actual isolated source layers, then save the dressed, editable project.
    sculpt_report['authoring_stage_renders']=render_authoring_stages(mesh_obj)
    activate(mesh_obj)
    # Save editable Blender project first.
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    log("Saved Blender project: " + BLEND_PATH)

    # Export only the skinned mesh and armature; no camera/lights are included.
    export_glb(mesh_obj, armature)
    log("Exported GLB: " + GLB_PATH)
    validate_glb(GLB_PATH, blended_vertices, ground_report, sculpt_report)
    log("DONE. Structural checks passed. Check the output folder.")

if __name__ == "__main__":
    main()
