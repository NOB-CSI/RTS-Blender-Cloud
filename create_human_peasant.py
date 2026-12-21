# -*- coding: utf-8 -*-
"""
RTS Human Peasant - Blender procedural starter
Target: Blender 5.3.1 (v0.3.1 reference-guided prototype)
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
    "eye_white": make_material("Eye whites", (.43,.38,.30)),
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
        bone("upper_arm."+side, (sign*.35,0,1.96), (sign*.56,0,1.65), "chest")
        bone("forearm."+side, (sign*.56,0,1.65), (sign*.72,-.025,1.34), "upper_arm."+side, True)
        bone("hand."+side, (sign*.72,-.025,1.34), (sign*.76,-.035,1.20), "forearm."+side, True)
        bone("thigh."+side, (sign*.20,0,1.10), (sign*.20,0,.60), "pelvis")
        bone("shin."+side, (sign*.20,0,.60), (sign*.20,0,.17), "thigh."+side, True)
        bone("foot."+side, (sign*.20,0,.17), (sign*.20,-.23,.10), "shin."+side)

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


def build_character():
    # Front is -Y. Adult worker, heavy boots, broad torso, lowered A-pose.
    # Shared loft rings at the knees and elbows blend adjacent joint weights.
    for side,sign in [('L',1),('R',-1)]:
        x=sign*.20; thigh='thigh.'+side; shin='shin.'+side; foot='foot.'+side
        knee={thigh:.5,shin:.5}
        rings_z('Trouser and knee '+side,x,0,[
          (.42,.13,.15,0,shin),(.52,.16,.16,0,{thigh:.2,shin:.8}),(.60,.17,.17,0,knee),(.69,.19,.18,0,{thigh:.8,shin:.2}),(.81,.20,.19,.012,thigh),(.98,.21,.20,.01,thigh),(1.13,.19,.18,0,thigh)],'pants')
        rings_z('Leather boot shaft '+side,x,0,[(.10,.15,.17,0,foot),(.17,.155,.16,0,{foot:.8,shin:.2}),(.25,.14,.15,0,{foot:.3,shin:.7}),(.38,.15,.16,0,shin),(.47,.17,.18,0,shin)],'leather')
        rings_z('Folded boot cuff '+side,x,0,[(.39,.195,.20,0,shin),(.43,.20,.205,0,shin),(.53,.185,.19,0,shin),(.55,.17,.18,0,shin)],'leather_light')
        ell('Boot toe '+side,(x,-.15,.13),(.19,.28,.135),'boots',foot)
        box('Boot sole '+side,(x,-.12,.045),(.37,.51,.075),'sole',foot,.028)
        for k in range(3):
            box('Sole tread '+side+str(k),(x,-.29+k*.12,.013),(.32,.055,.022),'sole',foot,.005)
        for k in range(2):
            box('Boot strap '+side+str(k),(x,-.20+k*.09,.235+k*.045),(.26,.052,.037),'leather_light',foot,.008)
        # Arms: continuous cream sleeve and exposed brawny forearm.
        upper='upper_arm.'+side; lower='forearm.'+side; hand='hand.'+side
        shoulder=(sign*.35,0,1.96); elbow=(sign*.56,0,1.65); wrist=(sign*.72,-.025,1.34)
        loft('Rolled shirt sleeve '+side,shoulder,elbow,[(-.10,.115,.13,(0,0,0),upper),(.05,.19,.18,(0,0,0),upper),(.40,.195,.19,(0,0,0),upper),(.70,.165,.17,(0,0,0),upper),(.84,.16,.16,(0,0,0),{upper:.85,lower:.15}),(.94,.153,.155,(0,0,0),{upper:.7,lower:.3})],'shirt')
        loft('Sleeve folded edge '+side,shoulder,elbow,[(.64,.17,.176,(0,0,0),upper),(.73,.183,.185,(0,0,0),upper),(.81,.17,.172,(0,0,0),{upper:.85,lower:.15}),(.89,.176,.176,(0,0,0),{upper:.75,lower:.25}),(.96,.158,.16,(0,0,0),{upper:.65,lower:.35})],'shirt_shadow')
        loft('Arm muscles '+side,elbow,wrist,[(-.18,.137,.145,(0,0,0),{upper:.75,lower:.25}),(0,.138,.147,(0,0,0),{upper:.5,lower:.5}),(.22,.155,.149,(0,0,0),{upper:.15,lower:.85}),(.46,.142,.136,(0,0,0),lower),(.70,.108,.111,(0,0,0),lower),(1,.09,.10,(0,0,0),{lower:.75,hand:.25})],'skin')
        loft('Leather glove cuff '+side,elbow,wrist,[(.50,.137,.135,(0,0,0),lower),(.55,.155,.15,(0,0,0),lower),(.67,.144,.145,(0,0,0),lower),(.95,.104,.112,(0,0,0),{lower:.75,hand:.25}),(1.03,.107,.115,(0,0,0),{lower:.3,hand:.7})],'leather')
        ell('Palm '+side,(sign*.75,-.035,1.29),(.105,.105,.13),'leather',hand)
        for j in range(4):
            xx=sign*(.69+j*.043)
            ell('Glove finger '+side+str(j),(xx,-.073,1.19+abs(j-1.5)*.009),(.030,.053,.075),'leather',hand,12)
        ell('Glove thumb '+side,(sign*.67,-.09,1.28),(.038,.05,.075),'leather_light',hand,12)
    # Small stitched panels and buckle detail, kept as low-profile geometry.
    for side,sign in [('L',1),('R',-1)]:
        x=sign*.20
        box('Boot buckle '+side,(x+sign*.10,-.194,.285),(.065,.025,.055),'metal','foot.'+side,.009)
        for j in range(3):
            box('Boot sole side groove '+side+str(j),(x+sign*.171,-.245+j*.12,.064),(.014,.052,.027),'sole','foot.'+side,.003)
    # Torso transitions from pelvis to spine to chest.
    rings_z('Trousers pelvis',0,0,[(.94,.28,.19,0,'pelvis'),(1.06,.38,.22,0,'pelvis'),(1.20,.34,.22,0,'pelvis')],'pants')
    torso_rows=[(1.16,.30,.21,0,'pelvis'),(1.31,.35,.25,0,'pelvis'),(1.43,.34,.25,0,{'pelvis':.6,'spine':.4}),(1.58,.36,.26,0,'spine'),(1.72,.42,.29,0,{'spine':.3,'chest':.7}),(1.90,.46,.285,0,'chest'),(2.00,.41,.24,0,'chest'),(2.09,.23,.16,0,'chest')]
    rings_z('Fitted blue tunic',0,0,torso_rows,'blue',40)
    def torso_surface(x,z,flip,offset=0.0):
        # Match the loft ellipse, keeping the straps close to the garment.
        for a,b in zip(torso_rows,torso_rows[1:]):
            if a[0]<=z<=b[0]:
                u=(z-a[0])/(b[0]-a[0])
                rx=a[1]+u*(b[1]-a[1]); ry=a[2]+u*(b[2]-a[2])
                return (x,flip*(ry*math.sqrt(max(.0,1-(x/rx)**2))+offset),z)
        raise ValueError('Strap point outside torso height')

    rings_z('Cream collar and neck',0,0,[(1.98,.20,.145,0,'chest'),(2.08,.19,.14,0,'neck'),(2.20,.13,.12,0,'neck')],'shirt')
    ell('Neck',(0,0,2.16),(.12,.12,.16),'skin','neck')
    # Gold edge + blue cloth flap, front and back.
    for flip in [-1,1]:
        y=flip*.238
        plate('Gold tabard hem '+str(flip),[(-.19,y,1.43),(.19,y,1.43),(.19,y,.97),(0,y,.89),(-.19,y,.97)],.024,'gold','pelvis')
        yo=y+flip*.024
        plate('Blue hanging cloth '+str(flip),[(-.153,yo,1.40),(.153,yo,1.40),(.153,yo,1.00),(0,yo,.94),(-.153,yo,1.00)],.015,'blue','pelvis')
    # Belt, metal buckle, straps and pouches.
    rings_z('Wide leather belt',0,0,[(1.35,.35,.251,0,'pelvis'),(1.36,.36,.26,0,'pelvis'),(1.47,.36,.26,0,'pelvis'),(1.49,.35,.25,0,'pelvis')],'leather')
    box('Belt buckle steel',(0,-.274,1.42),(.16,.058,.13),'metal', 'pelvis')
    box('Buckle inset',(0,-.308,1.42),(.105,.020,.080),'leather','pelvis',.008)
    box('Buckle pin',(0,-.324,1.42),(.10,.016,.014),'metal','pelvis',.003)
    # Broad flat leather straps follow the torso rather than floating above it.
    def strap_weights(z):
        # Use exactly the same vertical interpolation as the torso rings.
        for a,b in zip(torso_rows,torso_rows[1:]):
            if a[0]<=z<=b[0]:
                u=(z-a[0])/(b[0]-a[0])
                wa={a[4]:1.0} if isinstance(a[4],str) else a[4]
                wb={b[4]:1.0} if isinstance(b[4],str) else b[4]
                return {k:(1-u)*wa.get(k,0)+u*wb.get(k,0) for k in sorted(set(wa)|set(wb))}
        raise ValueError('Strap point outside torso height')
    def ribbon(name,sign,flip,center_offset,width,mat,depth,raise_by=0.0):
        verts=[]; faces=[]; ws=[]
        zs=[1.42+i*(2.065-1.42)/32 for i in range(33)]
        for z in zs:
            cx=sign*(.215+.055*math.sin(math.pi*(z-1.42)/.645))+sign*center_offset
            # Two sides of the ribbon, inner and outer surface.
            for h in (raise_by,raise_by+depth):
                for x in (cx-width/2,cx+width/2):
                    verts.append(torso_surface(x,z,flip,.006+h))
                    ws.append(strap_weights(z))
        for k in range(len(zs)-1):
            a=4*k; b=a+4
            faces.extend([(a,a+1,b+1,b),(a+2,b+2,b+3,a+3),(a,b,b+2,a+2),(a+1,a+3,b+3,b+1)])
        a=4*(len(zs)-1)
        faces.extend([(0,2,3,1),(a,a+1,a+3,a+2)])
        # For the opposite side, reverse all winding.
        # In front (-Y), the outer face order above points +Y, so flip there.
        if flip==-1: faces=[tuple(reversed(f)) for f in faces]
        me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
        ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob)
        me.materials.append(MAT[mat])
        for f in me.polygons: f.use_smooth=True
        groups={}
        for i,w in enumerate(ws):
            for bone,value in w.items():
                if value<1e-8: continue
                if bone not in groups: groups[bone]=ob.vertex_groups.new(name=bone)
                groups[bone].add([i],value,'REPLACE')
        PARTS.append(ob)
    for sign in [-1,1]:
        for flip in [-1,1]:
            ribbon('Fitted leather suspender',sign,flip,0,.064,'leather',.012)
            ribbon('Fitted gold piping',sign,flip,.036,.014,'gold',.012,.003)
        x=sign*(.215+.055*math.sin(math.pi*(1.92-1.42)/.645))
        pos=torso_surface(x,1.92,-1,.028)
        box('Suspender buckle',pos,(.082,.032,.095),'gold','chest',.008)
    for x,y,z in [( .29,-.205,1.28),(-.30,.16,1.27)]:
        box('Tool satchel',(x,y,z),(.22,.18,.27),'leather_light','pelvis',.04)
        box('Satchel flap',(x,y-.10,z+.06),(.225,.035,.15),'leather','pelvis',.02)
        box('Satchel latch',(x,y-.12,z+.02),(.048,.02,.07),'gold','pelvis',.006)
    # Coiled rope, visible on the worker's right hip in the reference.
    for k in range(3):
        pts=[(-.29+(.075+k*.017)*math.cos(t*2*math.pi/40),-.26-k*.013,1.23+(.15+k*.012)*math.sin(t*2*math.pi/40)) for t in range(41)]
        path_tube('Rope loop '+str(k),pts,.018,'rope','pelvis')
    # Chest insignia: stylized anvil and hammer (original geometry).
    insignia_start=len(PARTS)
    plate('Anvil emblem',[(-.11,-.267,1.73),(.11,-.267,1.73),(.06,-.274,1.69),(.027,-.274,1.69),(.025,-.27,1.65),(.07,-.27,1.64),(.07,-.27,1.62),(-.07,-.27,1.62),(-.07,-.27,1.64),(-.025,-.27,1.65),(-.025,-.27,1.69),(-.07,-.27,1.69)],.009,'gold','chest')
    box('Hammer emblem handle',(0,-.272,1.80),(.028,.022,.13),'gold','chest',.005)
    box('Hammer emblem head',(0,-.268,1.86),(.105,.022,.040),'gold','chest',.005)
    for sign in [-1,1]:
        for i in range(4):
            ell('Laurel leaf',(sign*(.10+.012*i),-.263,1.64+.045*i),(.017,.009,.028),'gold','chest',10)
    # Broader laurel wreath, with upward curved leaf arrangement.
    for sign in [-1,1]:
        for i in range(6):
            angle=math.radians(22+i*11)
            x=sign*(.14+.018*math.sin(angle))
            z=1.64+.032*i
            ell('Outer laurel leaf',(x,-.269,z),(.013,.008,.021),'gold','chest',10)
    # Conform each badge piece to the new chest depth, preserving its shape.
    for ob in PARTS[insignia_start:]:
        # All these vertices are already in world-space coordinates.
        for vert in ob.data.vertices:
            x,y,z=vert.co
            surface=torso_surface(x,z,-1,.025)[1]
            # Original emblem was authored near y=-.27.
            vert.co.y=surface+(y+.27)
    # Adult face: structured jaw, cheeks, ears, eyebrows and layered beard.
    rings_z('Sculpted head',0,0,[(2.19,.115,.11,-.015,'head'),(2.25,.18,.165,-.02,'head'),(2.34,.205,.18,-.005,'head'),(2.44,.204,.187,0,'head'),(2.53,.185,.17,.005,'head'),(2.60,.12,.13,.01,'head'),(2.63,.045,.06,.01,'head')],'skin',32)
    for sign in [-1,1]:
        ell('Ear',(sign*.207,.005,2.40),(.045,.06,.078),'skin','head')
        ell('Ear inner',(sign*.231,-.01,2.40),(.018,.035,.042),'skin_shadow','head',12)
        ell('Cheek',(sign*.115,-.145,2.35),(.085,.052,.067),'skin','head')
        ell('Eye socket',(sign*.083,-.174,2.448),(.059,.024,.024),'skin_shadow','head')
        ell('Eye white',(sign*.083,-.190,2.448),(.034,.010,.010),'eye_white','head',16)
        ell('Iris',(sign*.081,-.199,2.448),(.012,.005,.012),'iris','head',12)
        ell('Pupil',(sign*.081,-.203,2.448),(.006,.003,.009),'eye','head',10)
        path_tube('Upper eyelid',[(sign*.044,-.190,2.45),(sign*.082,-.201,2.458),(sign*.122,-.186,2.451)],.006,'skin_shadow','head')
        path_tube('Lower eyelid',[(sign*.045,-.188,2.442),(sign*.083,-.198,2.438),(sign*.122,-.184,2.444)],.0045,'skin','head')
        path_tube('Heavy brow',[(sign*.025,-.207,2.469),(sign*.077,-.214,2.497),(sign*.139,-.180,2.487)],.019,'hair','head')
        ell('Sideburn',(sign*.176,-.045,2.35),(.039,.07,.10),'hair','head')
    ell('Nose bridge',(0,-.182,2.418),(.037,.047,.071),'skin','head')
    ell('Nose tip',(0,-.226,2.371),(.049,.049,.035),'skin','head')
    rings_z('Sculpted full beard',0,-.10,[(2.095,.055,.065,-.025,'head'),(2.13,.125,.105,-.02,'head'),(2.19,.175,.13,-.02,'head'),(2.25,.192,.13,-.015,'head'),(2.30,.17,.108,-.01,'head'),(2.34,.13,.07,0,'head')],'hair',36)
    # Irregular tapered strands following the beard surface, not straight tubes.
    for i in range(13):
        u=(i-6)/6; x=.156*u
        z0=2.30-.012*abs(u); z1=2.118+.070*abs(u)
        pts=[(x,-.10-.128*math.sqrt(max(.15,1-u*u)),z0),
             (x*.92+.009*math.sin(i),-.11-.132*math.sqrt(max(.10,1-u*u)),(z0+z1)*.5),
             (x*.60,-.125-.092*math.sqrt(max(.1,1-u*u)),z1)]
        path_tube('Fine beard ridge '+str(i),pts,.008 if i%3 else .011,'hair_light','head')

    for sign in [-1,1]:
        ell('Mustache',(sign*.067,-.229,2.329),(.078,.037,.035),'hair','head')
    ell('Back hair',(0,.052,2.48),(.204,.15,.17),'hair','head')
    rings_z('Tailored cloth cap',0,0,[(2.535,.195,.177,0,'head'),(2.565,.215,.190,0,'head'),(2.61,.233,.205,0,'head'),(2.665,.208,.183,0,'head'),(2.695,.135,.115,0,'head'),(2.70,.035,.04,0,'head')],'cap',32)
    ell('Cap visor',(0,-.105,2.565),(.205,.13,.026),'cap_shadow','head')
    for angle in [0,math.pi/2,math.pi,3*math.pi/2]:
        path_tube('Cap stitched seam',[(.212*math.cos(angle)*math.sin(t),.185*math.sin(angle)*math.sin(t),2.58+.116*math.cos(t)) for t in [i*math.pi/2/16 for i in range(17)]],.0035,'cap_shadow','head')
    # Axe points downward in the right hand; steel head is a custom extruded shape.
    rod('Axe handle',(-.76,-.035,1.37),(-1.00,-.04,.81),.037,'wood','hand.R',.032)
    rod('Axe grip',(-.76,-.035,1.35),(-.83,-.036,1.18),.046,'leather_light','hand.R')
    blade=[(-.94,-.095,.94),(-1.03,-.095,1.015),(-1.16,-.095,.99),(-1.24,-.095,.91),(-1.30,-.095,.76),(-1.31,-.095,.66),(-1.27,-.095,.59),(-1.20,-.095,.63),(-1.10,-.095,.73),(-1.02,-.095,.79),(-.94,-.095,.84)]
    plate('Forged axe blade',blade,.10,'metal','hand.R')
    plate('Sharpened axe bevel',[(-1.24,-.101,.91),(-1.30,-.101,.76),(-1.31,-.101,.66),(-1.27,-.101,.59),(-1.235,-.101,.63),(-1.26,-.101,.69),(-1.25,-.101,.76),(-1.20,-.101,.88)],.006,'steel_edge','hand.R')
    ell('Axe pin',(-1.00,-.104,.85),(.036,.015,.033),'gold','hand.R',12)


def refine_proportions(armature):
    # Coordinate transformation is shared by mesh and skeleton.
    def transform(p, leg=0.0):
        x,y,z=p
        body=max(0.0,min(1.0,(2.25-z)/.22))
        # Heavy boots, broader shoulder girdle and a slightly wider stance.
        low=max(0.,min(1.,(.50-z)/.35))
        shoulder=math.exp(-((z-1.86)/.29)**2)
        return Vector((x*(1.075+.13*body+.055*shoulder)+leg*(.075+.025*low),
                       y*(1.06+.12*body+.19*low+.09*shoulder), z))
    for ob in PARTS:
        for v in ob.data.vertices:
            leg=0.0
            for g in v.groups:
                name=ob.vertex_groups[g.group].name
                if name.startswith(('thigh.','shin.','foot.')):
                    leg+=g.weight*(1 if name.endswith('.L') else -1)
            v.co=transform(v.co,leg)
        ob.data.update()
    activate(armature)
    bpy.ops.object.mode_set(mode='EDIT')
    for b in armature.data.edit_bones:
        leg=(1 if b.name.endswith('.L') else -1) if b.name.startswith(('thigh.','shin.','foot.')) else 0
        b.head=transform(b.head.copy(),leg)
        b.tail=transform(b.tail.copy(),leg)
    bpy.ops.object.mode_set(mode='OBJECT')

def add_reference_details():
    # Separate layered seams, buckles, folded cuffs and collar.
    for side,sign in [('L',1),('R',-1)]:
        shin='shin.'+side; foot='foot.'+side; thigh='thigh.'+side
        x=sign*.20
        for j in range(2):
            pts=[(x+.184*math.cos(t*math.pi/12),.188*math.sin(t*math.pi/12),.43+j*.075+.011*math.cos(t*math.pi/6)) for t in range(25)]
            path_tube('Boot cuff stitching '+side+str(j),pts,.006,'leather',shin)
        for j in range(3):
            z=.73+j*.104
            pts=[(x+(.178+.014*j/2)*math.cos(t*math.pi/18),(.169+.012*j/2)*math.sin(t*math.pi/18)-.008,z+.018*math.sin(t*math.pi/9+side.count('L'))) for t in range(19,36)]
            path_tube('Trouser fold '+side+str(j),pts,.010,'pants',thigh)
        # Heel and toe seam, solid strap buckle.
        path_tube('Boot toe seam '+side,[(x+.158*math.cos(t*math.pi/20),-.15-.259*math.sin(t*math.pi/20),.155) for t in range(21)],.008,'leather_light',foot)
        # Collar tips over the tabard (front).
        plate('Linen collar '+side,[(sign*.035,-.153,2.17),(sign*.16,-.148,2.17),(sign*.19,-.208,2.055),(sign*.085,-.214,2.015)],.018,'shirt','neck')
        # Back yoke detail.
        plate('Back yoke gold '+side,[(sign*.055,.242,1.955),(sign*.17,.236,1.955),(sign*.12,.265,1.89)],.012,'gold','chest')
    # Curved shoulder strap bridges: join the front and rear suspenders over the garment.
    for sign in [-1,1]:
        pts=[(sign*(.205+.015*math.sin(t)), .135*math.cos(t), 2.034+.058*math.sin(t)) for t in [math.pi*i/20 for i in range(21)]]
        path_tube('Shoulder leather bridge',pts,.028,'leather','chest')
        path_tube('Shoulder gold piping',[(x+sign*.031,y,z+.008) for x,y,z in pts],.008,'gold','chest')
        # Folded cuffs: angular low-profile ridge on the shin, rather than a smooth cylinder.
        x=sign*.20
        plate('Front boot cuff panel '+str(sign),[(x-.16,-.171,.53),(x+.16,-.171,.53),(x+.18,-.19,.39),(x-.17,-.19,.39)],.028,'leather','shin.'+('L' if sign==1 else 'R'))
        # Dark hair locks behind the ear and along the nape.
        for k in range(5):
            xx=sign*(.09+k*.018)
            path_tube('Nape hair lock',[(xx,.115,2.55),(xx*1.10,.147,2.48),(xx*1.18,.105,2.36+.01*(k%2))],.019,'hair','head')
        # Subtle crease geometry follows the gloved hand.
        side='L' if sign==1 else 'R'
        for k in range(3):
            xg=sign*(.705+k*.04)
            path_tube('Glove knuckle seam',[(xg-.009,-.112,1.258),(xg,-.127,1.241),(xg+.009,-.111,1.226)],.0045,'leather_light','hand.'+side)
    # Dark metal axe socket around the shaft, plus visible end grain.
    rod('Forged axe socket',(-.943,-.04,.945),(-1.00,-.04,.803),.061,'metal','hand.R',.057)
    # Reference-style large rear utility satchel, flap and steel clasp.
    box('Rear satchel flap',(.29,.217,1.33),(.22,.075,.14),'leather','pelvis',.018)
    box('Rear satchel clasp',(.29,.26,1.29),(.05,.023,.075),'metal','pelvis',.007)
    # Additional staggered rope loops and belt rivets.
    for k in range(2):
        pts=[(-.29+(.078+k*.013)*math.cos(t*2*math.pi/48),-.277-k*.018,1.23+(.155+k*.01)*math.sin(t*2*math.pi/48)) for t in range(49)]
        path_tube('Extra hemp coil '+str(k),pts,.013,'rope','pelvis')
    for sign in [-1,1]:
        for i in range(3):
            ell('Belt rivet',(sign*(.115+i*.048),-.261,1.421),(.014,.009,.014),'metal','pelvis',10)

def add_surface_textures(mesh):
    # Deterministic, generated (not reference-image projected) base-color maps.
    # Box-projected UVs work on all procedural meshes, including custom lofts.
    uv=mesh.data.uv_layers.new(name='RTS_Surface_UV')
    mesh.data.uv_layers.active=uv
    for poly in mesh.data.polygons:
        normal=poly.normal
        axis=max(range(3),key=lambda i:abs(normal[i]))
        axes=[i for i in range(3) if i!=axis]
        for li in poly.loop_indices:
            co=mesh.data.vertices[mesh.data.loops[li].vertex_index].co
            uv.data[li].uv=(co[axes[0]]*1.65,co[axes[1]]*1.65)
    uv.active_render=True
    kinds={'skin':'skin','shirt':'fabric','shirt_shadow':'fabric','blue':'fabric','blue_light':'fabric','pants':'fabric','leather':'leather','leather_light':'leather','boots':'leather','cap':'fabric','cap_shadow':'fabric','hair':'hair','hair_light':'hair','rope':'fiber','wood':'wood','metal':'metal','steel_edge':'metal','gold':'metal','sole':'leather'}
    N=256
    for key,kind in kinds.items():
        mat=MAT[key]
        bsdf=mat.node_tree.nodes.get('Principled BSDF')
        base=tuple(bsdf.inputs['Base Color'].default_value[:3])
        # The image is in sRGB, whereas Blender material factors are linear.
        def srgb(c): return 12.92*c if c<=.0031308 else 1.055*c**(1/2.4)-.055
        pix=[]
        for j in range(N):
            v=j/N
            for i in range(N):
                u=i/N
                wave=.55*math.sin(2*math.pi*(3*u+2*v))+.35*math.cos(2*math.pi*(7*u-5*v))+.2*math.sin(2*math.pi*(13*u+9*v))
                hashv=(((i*73856093)^(j*19349663))&255)/255.0-.5
                if kind=='fabric':
                    tone=1+.105*wave+.045*math.sin(2*math.pi*64*u)*math.cos(2*math.pi*64*v)+.045*hashv
                elif kind in ('hair','fiber','wood'):
                    tone=1+.11*wave+.095*math.sin(2*math.pi*(24*u+2*v)+.8*math.sin(2*math.pi*3*v))+.04*hashv
                elif kind=='metal':
                    tone=1+.09*wave+.05*math.cos(2*math.pi*(28*u+v))+.04*hashv
                elif kind=='skin':
                    tone=1+.09*wave+.035*hashv
                else:
                    tone=1+.16*wave+.075*hashv+.025*math.sin(2*math.pi*(37*u+41*v))
                pix.extend([srgb(max(0,min(1,c*tone))) for c in base]+[1.0])
        image=bpy.data.images.new('RTS_'+key+'_basecolor',width=N,height=N,alpha=False)
        image.colorspace_settings.name='sRGB'
        image.pixels.foreach_set(pix)
        image.update()
        image.pack()
        node=mat.node_tree.nodes.new('ShaderNodeTexImage')
        node.image=image
        node.extension='REPEAT'
        mat.node_tree.links.new(node.outputs['Color'],bsdf.inputs['Base Color'])
    log('Generated and packed '+str(len(kinds))+' base-color texture maps')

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

def validate_glb(path, blended_vertices):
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
    passed = passed and len(data.get('images',[])) >= 10 and set(REQUIRED_CLIPS).issubset(clip_names)
    report = {
        'status': 'PASS' if passed else 'FAIL',
        'blender_version': bpy.app.version_string,
        'asset_version': '0.3.1',
        'blended_vertices_in_blender': blended_vertices,
        'glb_bytes': os.path.getsize(path),
        'triangles': sum(data['accessors'][p['indices']]['count']//3 for m in data.get('meshes',[]) for p in m['primitives'] if 'indices' in p and p.get('mode',4)==4),
        'image_count': len(data.get('images',[])),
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


def main():
    log("Starting procedural human peasant build with Blender " + bpy.app.version_string)
    for name in ("validation_report.json", "Human_Peasant.glb"):
        old = os.path.join(OUTPUT_DIR, name)
        if os.path.isfile(old):
            os.remove(old)
    clear_scene()
    MAT.update(create_materials())
    armature = create_armature()
    build_character()
    add_reference_details()
    refine_proportions(armature)
    mesh_obj = join_and_skin(armature)
    add_surface_textures(mesh_obj)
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
    # Save editable Blender project first.
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    log("Saved Blender project: " + BLEND_PATH)

    # Export only the skinned mesh and armature; no camera/lights are included.
    export_glb(mesh_obj, armature)
    log("Exported GLB: " + GLB_PATH)
    validate_glb(GLB_PATH, blended_vertices)
    log("DONE. Structural checks passed. Check the output folder.")

if __name__ == "__main__":
    main()
