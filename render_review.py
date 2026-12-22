"""Render the actual exported GLB with Blender in background mode.
Usage: blender -b --factory-startup --python-exit-code 1 --python render_review.py -- --input asset.glb
Only the review directory and zip are written; the source model is not modified.
"""
import argparse, sys, json, math, zipfile, hashlib
from pathlib import Path
import bpy
from mathutils import Vector, Matrix

def args():
    p=argparse.ArgumentParser()
    p.add_argument('--input',required=True)
    p.add_argument('--size',type=int,default=512)
    p.add_argument('--samples',type=int,default=16)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--views-only',action='store_true')
    mode.add_argument('--reuse-views',action='store_true')
    return p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])

def camera_orientation(direction, up):
    z=Vector(direction).normalized()
    x=Vector(up).cross(z).normalized()
    y=z.cross(x).normalized()
    return Matrix((x,y,z)).transposed().to_quaternion()

def main():
    a=args(); src=Path(a.input).expanduser().resolve()
    if not src.is_file() or src.suffix.lower() not in ('.glb','.blend'):
        raise ValueError('Input must be an existing GLB or BLEND file: '+str(src))
    if not 128<=a.size<=2048 or not 1<=a.samples<=128: raise ValueError('Invalid render settings')
    out=src.parent/(src.stem+'_review');out.mkdir(exist_ok=True)
    bundle=src.parent/(src.stem+'_review.zip')
    if bundle.exists(): bundle.unlink()
    if src.suffix.lower()=='.glb':
        bpy.ops.wm.read_factory_settings(use_empty=True)
        result=bpy.ops.import_scene.gltf(filepath=str(src))
        if 'FINISHED' not in result: raise RuntimeError('GLB import failed')
    else:
        bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    sc=bpy.context.scene
    for ob in list(sc.objects):
        if ob.type in ('LIGHT','CAMERA'):
            bpy.data.objects.remove(ob,do_unlink=True)
        if ob.type=='ARMATURE': ob.data.pose_position='REST'
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    meshes=[ob for ob in sc.objects if ob.type=='MESH' and not ob.hide_render]
    character=[o for o in meshes if any(m.type=='ARMATURE' for m in o.modifiers)]
    if character:
        for ob in meshes:
            if ob not in character: ob.hide_render=True
        meshes=character
    if not meshes: raise RuntimeError('No visible mesh in file')
    pts=[]
    for ob in meshes:
        ev=ob.evaluated_get(dg)
        # Use evaluated surface vertices; bound_box may include stale or padded bounds.
        mesh=ev.to_mesh()
        try:
            pts.extend(ev.matrix_world@v.co for v in mesh.vertices)
        finally:
            ev.to_mesh_clear()
    lo=Vector([min(p[i] for p in pts) for i in range(3)])
    hi=Vector([max(p[i] for p in pts) for i in range(3)])
    center=(lo+hi)/2; span=max(hi-lo)
    if span<=0: raise RuntimeError('Empty model bounds')
    radius=max((p-center).length for p in pts)
    sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=a.samples
    sc.cycles.use_denoising=True
    sc.render.resolution_x=a.size;sc.render.resolution_y=a.size;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
    sc.render.film_transparent=False
    sc.view_settings.view_transform='AgX'
    sc.world=bpy.data.worlds.new('Review world');sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.60,.60,.60,1);bg.inputs['Strength'].default_value=.42
    for name,xyz,power in [('Key',(3,-4,5),4.5),('Fill',(-4,-2,3),.9),('Rim',(1,4,4),3.4),('Bottom',(1,-1,-3),.35)]:
        ld=bpy.data.lights.new('Review '+name,'AREA');ld.energy=power*span*span*45;ld.shape='DISK';ld.size=span*1.5
        lamp=bpy.data.objects.new(ld.name,ld);sc.collection.objects.link(lamp)
        lamp.location=center+Vector(xyz)*span;lamp.rotation_euler=(center-lamp.location).to_track_quat('-Z','Y').to_euler()
    cd=bpy.data.cameras.new('Review camera');cam=bpy.data.objects.new(cd.name,cd);sc.collection.objects.link(cam);sc.camera=cam
    cd.type='ORTHO';cd.ortho_scale=span*1.18;cd.clip_start=max(.0001,span*.0001);cd.clip_end=span*30
    views=[('01_front',(0,-1,0),(0,0,1)),('02_back',(0,1,0),(0,0,1)),('03_left',(-1,0,0),(0,0,1)),('04_right',(1,0,0),(0,0,1)),('05_top',(0,0,1),(0,1,0)),('06_bottom',(0,0,-1),(0,1,0)),('07_front_three_quarter',(-1,-1,.35),(0,0,1)),('08_back_three_quarter',(1,1,.35),(0,0,1))]
    files=[]
    source_hash=hashlib.sha256(src.read_bytes()).hexdigest()
    if a.reuse_views:
        previous=json.loads((out/'review_report.json').read_text(encoding='utf-8'))
        if previous.get('source_sha256')!=source_hash or previous.get('views')!=[name+'.png' for name,_,_ in views]:
            raise RuntimeError('Earlier review does not match current GLB')
    for name,d,up in views:
        if a.reuse_views:
            p=out/(name+'.png')
            if not p.is_file() or p.stat().st_size<100:raise RuntimeError('Missing reusable render '+name)
            files.append(p);continue
        q=camera_orientation(d,up)
        inv=q.inverted()
        projected=[inv@(p-center) for p in pts]
        xmin,xmax=min(p.x for p in projected),max(p.x for p in projected)
        ymin,ymax=min(p.y for p in projected),max(p.y for p in projected)
        mid=center+q@Vector(((xmin+xmax)/2,(ymin+ymax)/2,0))
        cd.ortho_scale=max(xmax-xmin,ymax-ymin)*1.05
        cam.location=mid+Vector(d).normalized()*span*4
        cam.rotation_mode='QUATERNION';cam.rotation_quaternion=q
        sc.render.filepath=str(out/(name+'.png'))
        print('[REVIEW] Rendering '+name,flush=True)
        bpy.ops.render.render(write_still=True)
        p=out/(name+'.png')
        if not p.is_file() or p.stat().st_size<100: raise RuntimeError('Missing render: '+name)
        files.append(p)
    report={'status':'RENDERED','source':src.name,'source_sha256':source_hash,'blender_version':bpy.app.version_string,'engine':'Cycles CPU','pose':'rest pose','views':[p.name for p in files],'bounds':[list(lo),list(hi)],'note':'Rendered actual source geometry; no artistic acceptance claimed.'}
    if a.views_only:
        report['note']='Early eight-view render only; detailed and animation review not yet executed.'
        (out/'review_report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print('[EARLY REVIEW SUCCESS]',flush=True)
        return
    # Dedicated optical close-ups, not crops of the full-body render.
    # Coordinates are in Blender world space for this character's known rig.
    closeups=[
        ('face_front',(0,-1,0),(0,0,1),(0,0,2.39),.82),
        ('face_profile',(-1,0,0),(0,0,1),(0,0,2.39),.84),
        ('chest',(0,-1,0),(0,0,1),(0,0,1.84),1.45),
        ('back_detail',(0,1,0),(0,0,1),(0,0,2.12),1.40),
        ('belt_gear',(0,-1,0),(0,0,1),(0,0,1.29),1.40),
        ('glove_left',(0,-1,0),(0,0,1),(0.88,0,1.32),.78),
        ('glove_right',(0,-1,0),(0,0,1),(-.88,0,1.32),.78),
        ('tabard_emblem',(0,-1,0),(0,0,1),(0,-.42,1.80),.72),
        ('pouch_detail',(0,-1,0),(0,0,1),(.39,-.30,1.26),.62),
        ('boot_profile',(-1,0,0),(0,0,1),(-.33,0,.29),.78),
        ('axe_profile',(-1,0,0),(0,0,1),(-1.24,-.43,.77),.62),
        ('axe_right',(0,-1,0),(0,0,1),(-1.29,0,.96),1.24),
        ('boots',(0,-1,0),(0,0,1),(0,0,.40),1.18),
        ('sole_detail',(0,0,-1),(0,1,0),(0,0,.1),1.42)]
    sc.render.resolution_x=768;sc.render.resolution_y=768
    sc.cycles.samples=max(a.samples,24)
    detail_names=[]
    for name,d,up,target,size in closeups:
        q=camera_orientation(d,up);cam.rotation_quaternion=q
        cam.location=Vector(target)+Vector(d).normalized()*span*4;cd.ortho_scale=size
        filename='detail_'+name+'.png';sc.render.filepath=str(out/filename)
        bpy.ops.render.render(write_still=True)
        p=out/filename
        if not p.is_file() or p.stat().st_size<100: raise RuntimeError('Missing detail render: '+filename)
        files.append(p);detail_names.append(filename)
    report['detail_views']=detail_names
    # Re-imported GLB action samples, not synthetic illustrations.
    expected=('Idle','Walk','Run','Attack','Chop','Mine','Build','Repair','Carry','Death')
    armatures=[o for o in sc.objects if o.type=='ARMATURE' and o.animation_data]
    animation_report={}
    if not armatures:
        raise RuntimeError('No imported armature animation data')
    arm=armatures[0]; ad=arm.animation_data
    actions={}
    for tr in ad.nla_tracks:
        for st in tr.strips:
            if st.action:
                for name in expected:
                    if tr.name==name or st.name==name or st.action.name==name or st.action.name.startswith(name+'_') or st.action.name.startswith(name+'.'):
                        actions.setdefault(name,(st.action,getattr(st,'action_slot',None)))
        tr.mute=True
    for action in bpy.data.actions:
        for name in expected:
            if action.name==name or action.name.startswith(name+'_') or action.name.startswith(name+'.'):
                actions.setdefault(name,(action,None))
    arm.data.pose_position='POSE'
    sc.render.resolution_x=320;sc.render.resolution_y=320;sc.cycles.samples=min(a.samples,8)
    q=camera_orientation((-1,-2,.35),(0,0,1))
    cam.rotation_quaternion=q
    cd.ortho_scale=span*1.50
    cam.location=center+Vector((-1,-2,.35)).normalized()*span*4
    for name in expected:
        if name not in actions:
            raise RuntimeError('Missing imported action: '+name)
        action,slot=actions[name]
        ad.action=None
        for pb in arm.pose.bones: pb.matrix_basis.identity()
        ad.action=action
        if slot is not None:
            ad.action_slot=slot
        elif hasattr(action,'slots') and len(action.slots):
            ad.action_slot=action.slots[0]
        start,end=map(float,action.frame_range)
        if end<=start: raise RuntimeError('Empty action: '+name)
        samples=[]; transforms=[]
        fractions=(0,.33,.66,1) if name=='Death' else (0,.25,.5,.75)
        for i,frac in enumerate(fractions):
            frame=start+(end-start)*frac
            sc.frame_set(math.floor(frame),subframe=frame-math.floor(frame))
            bpy.context.view_layer.update()
            transform=[float(v) for pb in arm.pose.bones for row in pb.matrix for v in row]
            transforms.append(transform)
            fname='anim_'+name+'_'+str(i+1)+'.png'
            sc.render.filepath=str(out/fname)
            bpy.ops.render.render(write_still=True)
            files.append(out/fname);samples.append({'file':fname,'frame':frame})
        variation=max(max(abs(a-b) for a,b in zip(transforms[0],p)) for p in transforms[1:])
        if variation<1e-5: raise RuntimeError('No evaluated skeletal motion: '+name)
        animation_report[name]={'action':action.name,'samples':samples,'max_matrix_change':variation,'status':'SAMPLED'}
    report['animation_review']=animation_report
    report['note']='Actual imported GLB rest-pose renders and sampled skeletal poses; visual quality and continuous motion still require review.'
    rp=out/'review_report.json';rp.write_text(json.dumps(report,indent=2),encoding='utf-8');files.append(rp)
    with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files: z.write(p,p.name)
        z.write(src,src.name)
    print('[REVIEW SUCCESS] '+str(bundle),flush=True)

if __name__=='__main__': main()
