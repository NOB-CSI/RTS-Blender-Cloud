# -*- coding: utf-8 -*-
"""
RTS Human Peasant - Blender procedural starter
Target: Blender 5.3.1 (v0.6.1 adult facial sculpt, shaped accessories and localized materials)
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
    "blue": make_material("Tabard - peasant blue", (0.045, 0.13, 0.42)),
    "blue_light": make_material("Tabard edge blue", (0.10, 0.25, 0.58)),
    "gold": make_material("Gold trim", (0.78, 0.48, 0.10), metallic=0.25),
    "leather": make_material("Leather - brown", (0.20, 0.095, 0.045)),
    "leather_light": make_material("Leather highlights", (0.34, 0.18, 0.075)),
    "pants": make_material("Trousers - dark brown", (0.105, 0.085, 0.068)),
    "boots": make_material("Boots", (0.095, 0.055, 0.035)),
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
        (1.82,.478,.291,0,'chest'),(1.94,.456,.265,.007,'chest'),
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
          ((sign*.699,-.025,1.573),.171,.164,mix(up,fore,.82),'arm'),
          ((sign*.755,-.024,1.49),.146,.147,fore,'arm'),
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
    # Layered belt and leather cuff surfaces are functional accessories.
    rings_z('Leather waist belt',0,0,[(1.365,.414,.321,0,'pelvis'),(1.38,.429,.332,0,'pelvis'),(1.47,.429,.332,0,'pelvis'),(1.485,.414,.321,0,'pelvis')],'leather',48)
    # Open-frame buckle built from a single rounded rectangular outline.
    def buckle(name,cx,cy,cz,w,h,bone):
        pts=[]
        for j in range(33):
            a=2*math.pi*j/32
            pts.append((cx+w*.5*math.copysign(abs(math.cos(a))**.42,math.cos(a)),cy,
                cz+h*.5*math.copysign(abs(math.sin(a))**.42,math.sin(a))))
        path_tube(name,pts,.023,'metal',bone)
        path_tube(name+' pin',[(cx-w*.32,cy-.018,cz),(cx+w*.37,cy-.018,cz)],.012,'metal',bone)
    buckle('Open steel belt buckle',0,-.361,1.425,.215,.163,'pelvis')
    for sign,side in [(1,'L'),(-1,'R')]:
        x=sign*.331;sh='shin.'+side;ft='foot.'+side
        rings_z('Flared turned-down boot cuff',x,0,[(.39,.208,.215,0,sh),(.42,.222,.228,0,sh),(.53,.198,.205,0,sh),(.57,.185,.193,0,sh)],'leather_light',32)
        # Leather outsole follows an organic footprint, distinct from the boot upper.
        rings_z('Rounded outsole',x,-.113,[(.004,.194,.259,0,ft),(.022,.211,.278,0,ft),(.067,.214,.279,0,ft),(.080,.205,.269,0,ft)],'sole',40)
        for k in range(6):
            y=-.34+k*.083;w=.185*math.sqrt(max(.14,1-((y+.113)/.28)**2))
            for j in [-1,1]:
                box('Recessed tread lug',(x+j*w*.49,y,.006),(w*.9,.070,.025),'sole',ft,.008)
        buckle('Boot instep clasp',x,-.285,.20,.105,.070,ft)
        fore='forearm.'+side
        loft('Wide rolled glove gauntlet',(sign*.755,-.024,1.49),(sign*.83,-.024,1.34),
             [(0,.172,.173,(0,0,0),fore),(.12,.181,.180,(0,0,0),fore),
              (.63,.139,.145,(0,0,0),mix(fore,'hand.'+side,.20)),(1,.119,.122,(0,0,0),mix(fore,'hand.'+side,.40))],'leather_light',28)
        up='upper_arm.'+side;lo='forearm.'+side
        loft('Rolled linen sleeve cuff',(sign*.557,-.003,1.79),(sign*.65,-.009,1.65),
             [(0,.196,.196,(0,0,0),up),(.18,.210,.211,(0,0,0),up),
              (.67,.183,.185,(0,0,0),mix(up,lo,.25)),(.95,.181,.182,(0,0,0),mix(up,lo,.43)),(1,.164,.167,(0,0,0),mix(up,lo,.45))],'shirt_shadow',32)
    # Pouches are tailored, rounded leather surfaces with a separate closing flap.
    for x,y in [( .39,-.256),(-.34,.26)]:
        rings_z('Soft leather satchel',x,y,[(1.02,.128,.078,0,'pelvis'),(1.05,.162,.100,0,'pelvis'),
             (1.27,.167,.108,0,'pelvis'),(1.40,.147,.09,0,'pelvis')],'leather',28)
        flip=-1 if y<0 else 1
        plate('Leather satchel flap',[(x-.155,y+flip*.105,1.38),(x+.155,y+flip*.105,1.38),
             (x+.143,y+flip*.125,1.23),(x+.065,y+flip*.135,1.19),(x-.132,y+flip*.125,1.24)],.024,'leather_light','pelvis')
        buckle('Satchel clasp',x+.052,y+flip*.151,1.22,.060,.104,'pelvis')
    # Rope is modeled as three helical strands along an oval coil.
    for k in range(3):
        for strand in range(3):
            pts=[]
            for j in range(193):
                t=2*math.pi*j/192;h=18*t+2*math.pi*strand/3
                rx=.105+.023*k;rz=.182+.015*k
                pts.append((-.375+(rx+.012*math.cos(h))*math.cos(t),
                    -.347-.013*k+.014*math.sin(h),1.205+(rz+.012*math.cos(h))*math.sin(t)))
            path_tube('Braided hemp rope',pts,.012,'rope','pelvis')
    # Chest insignia conformed to the actual tabard rather than floating.
    def emblem_poly(name,xz,flip=-1):
        pts=[tuple(fit((x,flip*.55,z),.009)) for x,z in xz]
        ob=make_mesh(name,pts,[tuple(range(len(pts)))],['chest']*len(pts),'gold');activate(ob)
        mod=ob.modifiers.new('Embossed emblem thickness','SOLIDIFY');mod.thickness=.006;mod.offset=0
        bpy.ops.object.modifier_apply(modifier=mod.name);PARTS.append(ob)
    emblem_poly('Anvil embroidery',[(-.13,1.79),(.13,1.79),(.065,1.74),(.025,1.74),(.025,1.69),(.085,1.66),(-.085,1.66),(-.025,1.69),(-.025,1.74),(-.07,1.74)])
    emblem_poly('Hammer head',[(-.065,1.89),(.065,1.89),(.065,1.935),(-.065,1.935)])
    emblem_poly('Hammer shaft',[(-.016,1.81),(.016,1.81),(.016,1.91),(-.016,1.91)])
    for sign in [-1,1]:
        for j in range(7):
            t=j/6;x=sign*(.10+.082*math.sin(t*2.5));z=1.64+.25*t
            emblem_poly('Laurel embroidery',[(x-.012,z-.015),(x+.025*sign,z+.012),(x+.009,z+.035),(x-.014*sign,z+.015)])
    emblem_poly('Rear diamond',[(0,2.00),(.043,1.945),(0,1.89),(-.043,1.945)],1)
    # Artist-built CC0 topology, not primitive facial or finger solids.
    anatomical=json.load(open(os.path.join(SCRIPT_DIR,'assets','mh_anatomy.json'),encoding='utf-8'))
    def head_map(p):
        x,y,z=p;ec=anatomical['eye_center']
        zz=2.475+(y-ec[1])*.171
        xx=x*(.0985/ec[0])
        xx=math.copysign(min(abs(xx),.175)+max(0,abs(xx)-.175)*.63,xx)
        yy=-.174-(z-ec[2])*.285
        if z>.8:
            yy-=.019*math.exp(-((abs(xx)-.11)/.070)**2-((zz-2.515)/.028)**2)
            yy-=.019*math.exp(-(xx/.057)**2-((zz-2.414)/.072)**2)
        return Vector((xx,yy,zz))
    hv=[head_map(p) for p in anatomical['head']['v']]
    def refined(name,vertices,faces,material,bone,levels=1):
        ob=make_mesh(name,vertices,faces,[bone]*len(vertices),material)
        activate(ob);mod=ob.modifiers.new('Sculpt surface subdivision','SUBSURF');mod.levels=levels
        bpy.ops.object.modifier_apply(modifier=mod.name);PARTS.append(ob)
        return ob
    headob=refined('Artist topology - ears lips lids and nose',hv,anatomical['head']['f'],'face_skin','head')
    stash(headob,'SOURCE - artist facial topology CC0')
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
            d=Vector(p)-sw;l=d.dot(sa)*.217;w=d.dot(ss)*.285;h=d.dot(sn)*.273
            curl=max(0.,l-.115);l-=curl*curl*(2.5 if sign<0 else 1.45);h+=curl*curl*(2.7 if sign<0 else 1.8)
            gv.append(origin+da*l+ds*w+dn*h)
        ob=refined('Tailored glove - independent finger topology '+side,gv,anatomical['hand']['f'],'leather','hand.'+side)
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
        d=.024+.006*math.cos(21*a+5*p.z)+.004*math.sin(37*a+15*p.z)
        v=p+(p-center).normalized()*d;v.z=min(v.z,2.565);hverts.append(v)
    ob=refined('Connected sculpted scalp and nape',hverts,[[hm[i] for i in q] for q in hf],'hair','head')
    activate(ob);mod=ob.modifiers.new('Hair volume','SOLIDIFY');mod.thickness=.008;mod.thickness_clamp=.7;bpy.ops.object.modifier_apply(modifier=mod.name)
    # Beard and moustache carved into a single dense sculpt surface.
    br=[(2.09,.046,.061,-.175),(2.12,.134,.114,-.161),(2.17,.201,.161,-.144),
        (2.23,.233,.170,-.128),(2.28,.237,.166,-.125),(2.33,.227,.152,-.130),
        (2.37,.201,.123,-.147),(2.396,.156,.080,-.176)]
    facial_bvh=BVHTree.FromPolygons([v.co.copy() for v in headob.data.vertices],
                    [tuple(p.vertices) for p in headob.data.polygons])
    bv=[];bf=[];n=96;rowsN=41
    for j in range(rowsN):
        t=j/(rowsN-1);k=min(len(br)-2,int(t*(len(br)-1)));f=t*(len(br)-1)-k
        z,rx,ry,cy=[(1-f)*a+f*b for a,b in zip(br[k],br[k+1])]
        for i in range(n):
            a=2*math.pi*i/n;w=a+.17*math.sin(5*a+3*t)*(1-t)
            cl=.045*math.cos(13*w+2.5*t)+.029*math.cos(23*w-2*t)+.014*math.sin(41*w+3*t)
            m=.035*math.exp(-((z-2.342)/.022)**2)*max(0,-math.sin(a))*(.45+.55*abs(math.sin(2.3*a)))
            x=rx*math.cos(a)*(1+cl);y=cy+ry*math.sin(a)*(1+cl)-m
            zz=z+.014*math.sin(9*a+.6*t)*(1-t)**2
            if t>.82 and math.sin(a)<0:
                zz+=.032*(abs(x)/.19)**1.7-.017*math.exp(-(x/.038)**2)
            if zz>2.20 and math.sin(a)<-.16:
                hit,normal,idx,dist=facial_bvh.ray_cast(Vector((x,-1,zz)),Vector((0,1,0)))
                if hit is not None:
                    relief=(.017+.012*(1-t))*(.75+.25*math.sin(16*w)**2)
                    y=min(y,hit.y-relief)
            bv.append((x,y,zz))
    for j in range(rowsN-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n;bf.append((a,b,b+n,a+n))
    bf.extend([tuple(reversed(range(n))),tuple(range((rowsN-1)*n,rowsN*n))])
    PARTS.append(make_mesh('Carved beard and integrated moustache',bv,bf,['head']*len(bv),'hair'))
    cap=rings_z('Tailored work cap',0,.004,[(2.545,.229,.200,0,'head'),(2.57,.253,.217,0,'head'),
        (2.609,.256,.218,0,'head'),(2.646,.242,.207,0,'head'),(2.681,.190,.163,0,'head'),(2.701,.075,.067,0,'head')],'cap',64)
    for v in cap.data.vertices:
        x,y,z=v.co;a=math.atan2(y-.004,x);f=1+.025*math.cos(8*a+.7)*max(0.,z-2.55)/.15
        v.co.x*=f;v.co.y=.004+(y-.004)*f;v.co.z+=.007*math.cos(8*a)*math.exp(-((z-2.65)/.065)**2)
    activate(cap);mod=cap.modifiers.new('Tailored cap smoothing','SUBSURF');mod.levels=1;bpy.ops.object.modifier_apply(modifier=mod.name)
    rings_z('Cap lower seam band',0,0,[(2.545,.239,.216,0,'head'),(2.55,.251,.225,0,'head'),(2.578,.253,.225,0,'head')],'cap_shadow',48)
    # Collar panels have an actual folded edge and lie over the existing shirt.
    for sign in (-1,1):
        vv=[(sign*.075,-.155,2.184),(sign*.213,-.163,2.15),(sign*.29,-.215,2.077),
            (sign*.17,-.290,2.005),(sign*.082,-.259,2.085),(sign*.06,-.195,2.15)]
        ob=make_mesh('Tailored turned linen collar',vv,[(0,1,2,3,4,5)],['chest']*len(vv),'shirt');activate(ob)
        mod=ob.modifiers.new('Collar thickness','SOLIDIFY');mod.thickness=.018;bpy.ops.object.modifier_apply(modifier=mod.name)
        mod=ob.modifiers.new('Soft collar edges','BEVEL');mod.width=.009;mod.segments=3;bpy.ops.object.modifier_apply(modifier=mod.name);PARTS.append(ob)
    layer_report['artist_anatomy']={'source':anatomical['source'],'license':anatomical['license'],
        'head_faces':len(anatomical['head']['f']),'hand_faces_each':len(anatomical['hand']['f']),
        'eyes':'one anatomical eyeball per socket, iris and pupil painted, eyebrows painted on skin'}
    # A real tapered forged blade in an oblique plane, rather than a pair of
    # overlapping plates: both front and side views show the cutting profile.
    grip=Vector((-.89,-.085,1.30));socket=Vector((-1.10,-.43,.81))
    rod('Axe ash haft',grip,socket,.039,'wood','hand.R',.032)
    axis=Vector((-.64,-.768,0)).normalized();normal=Vector((-axis.y,axis.x,0))
    outline=[(-.125,.91,.054),(.03,.96,.067),(.135,.87,.046),(.18,.76,.032),
             (.275,.53,.014),(.245,.48,.010),(.16,.515,.012),(.07,.59,.021),(-.03,.73,.039),(-.12,.80,.054)]
    vv=[]
    for side in [-1,1]:
        for u,z,t in outline:
            p=Vector((socket.x,socket.y,z))+axis*u+normal*t*side
            vv.append(p)
    n=len(outline);ff=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    for i in range(n):j=(i+1)%n;ff.append((i,j,j+n,i+n))
    ob=make_mesh('Tapered forged axe head',vv,ff,['hand.R']*len(vv),'metal')
    ob.data.materials.append(MAT['steel_edge'])
    for i,p in enumerate(ob.data.polygons):
        if i in (5,6,7,8):p.material_index=1
    activate(ob);mod=ob.modifiers.new('Forged edge micro bevel','BEVEL');mod.width=.008;mod.segments=2;bpy.ops.object.modifier_apply(modifier=mod.name)
    PARTS.append(ob)
    # Rivet and shaft socket are independent manufactured components.
    rod('Axe transverse pin',socket-normal*.065,socket+normal*.065,.034,'gold','hand.R')
    # The archive is deliberately not selected or exported to GLB.
    stash(tabard,'02_BODY-FITTED TABARD - finished surface')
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
    kinds={'skin':'skin','shirt':'fabric','shirt_shadow':'fabric','blue':'fabric','blue_light':'fabric','pants':'fabric','leather':'leather','leather_light':'leather','boots':'leather','cap':'fabric','cap_shadow':'fabric','hair':'hair','hair_light':'hair','rope':'fiber','wood':'wood','metal':'metal','steel_edge':'metal','gold':'metal','sole':'leather'}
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
    tone=1+.19*g(0,.12,2.43,.17)+.13*ga(.15,.10,2.39,.075)-.28*ga(.10,.069,2.482,.019)-.19*ga(.22,.06,2.43,.12)
    color=np.array([.57,.29,.14],dtype=np.float32)[None,None,:]*tone[:,:,None]
    color+=ga(.145,.08,2.37,.07)[:,:,None]*np.array([.045,-.008,-.012])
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
                uu=max(.002,min(.998,.5+(abs(x)-.0985)/.087))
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
    passed = passed and len(data.get('images',[])) >= 10 and set(REQUIRED_CLIPS).issubset(clip_names) and sum('normalTexture' in m for m in data.get('materials',[])) >=10 and sum('metallicRoughnessTexture' in m.get('pbrMetallicRoughness',{}) for m in data.get('materials',[]))>=10
    report = {
        'status': 'PASS' if passed else 'FAIL',
        'blender_version': bpy.app.version_string,
        'asset_version': '0.6.1',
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
