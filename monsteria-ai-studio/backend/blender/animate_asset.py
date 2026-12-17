import bpy, sys, os, math, json, argparse
from pathlib import Path
from mathutils import Vector

parser=argparse.ArgumentParser()
parser.add_argument("--input",required=True)
parser.add_argument("--output",required=True)
parser.add_argument("--source-blend",required=True)
parser.add_argument("--format",choices=("fbx","glb","blend"),default="glb")
parser.add_argument("--prompt",required=True)
parser.add_argument("--name",default="Monsteria_Custom")
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
ext=Path(args.input).suffix.lower()
if ext==".blend": bpy.ops.wm.open_mainfile(filepath=args.input)
elif ext==".fbx": bpy.ops.import_scene.fbx(filepath=args.input)
elif ext in (".glb",".gltf"): bpy.ops.import_scene.gltf(filepath=args.input)
else: raise RuntimeError("Unsupported source format for animation authoring")
scene=bpy.context.scene
scene.render.fps=30
scene.frame_start=1
scene.frame_end=61
brief=args.prompt.lower()
style="drive" if any(x in brief for x in ("drive","driving","accelerate","vehicle","car movement")) else "attack" if any(x in brief for x in ("attack","strike","slash","punch","hit","impact")) else "charge" if any(x in brief for x in ("charge","power up","charging","gather energy")) else "explode" if any(x in brief for x in ("explode","explosion","burst","detonate")) else "fly" if any(x in brief for x in ("fly","flight","hover","levitate")) else "spin" if any(x in brief for x in ("spin","rotate","orbit","twirl")) else "open" if any(x in brief for x in ("open","unfold","deploy","transform")) else "run" if any(x in brief for x in ("run","walk")) else "idle"
frames=[1,11,21,31,41,51,61]
def set_linear(action):
 for fc in getattr(action,"fcurves",[]) or []:
  for key in fc.keyframe_points:key.interpolation="BEZIER"
def animate_armature(arm):
 if not arm.animation_data:arm.animation_data_create()
 looped=not any(k in brief for k in ("drive forward","driving forward","explode","explosion","launch","one shot","one-shot"))
 action=bpy.data.actions.new(args.name[:50]+("__LOOP" if looped else "__ONESHOT"))
 action["monsteria_looped"]=looped
 for track in arm.animation_data.nla_tracks:track.mute=True
 arm.animation_data.action=action
 bones=arm.pose.bones
 for frame in frames:
  phase=(frame-1)/60*math.tau
  scene.frame_set(frame)
  for bone in bones:
   name=bone.name.lower()
   bone.rotation_mode="XYZ"
   if any(x in name for x in ("root","body","thorax")):
    if style=="attack":bone.rotation_euler[0]=-.38*math.sin(phase)**2
    elif style=="run":bone.rotation_euler[0]=.12*math.sin(phase*2)
    elif style=="fly":bone.rotation_euler[0]=.08*math.sin(phase)
    else:bone.rotation_euler[0]=.025*math.sin(phase)
   elif "head" in name:
    bone.rotation_euler[1]=(.35 if style=="attack" else .08)*math.sin(phase)
   elif any(x in name for x in ("wing","arm")):
    amp=.75 if style=="fly" else .48 if style=="attack" else .12
    bone.rotation_euler[1]=amp*math.sin(phase*2+(0 if "l" in name else math.pi))
   elif any(x in name for x in ("tail","abdomen")):
    bone.rotation_euler[0]=(.45 if style=="attack" else .18)*math.sin(phase*1.5)
   elif any(x in name for x in ("leg","foot")):
    amp=.52 if style=="run" else .28 if style=="attack" else .06
    bone.rotation_euler[1]=amp*math.sin(phase*2+(0 if "l" in name else math.pi))
   bone.keyframe_insert(data_path="rotation_euler",frame=frame,group=bone.name)
  if "root" in bones:
   root=bones["root"]
   if style=="fly":root.location.z=.22*(.5-.5*math.cos(phase))
   elif style=="run":root.location.z=.08*abs(math.sin(phase*2))
   elif style=="attack":root.location.z=.12*math.sin(phase)**2
   root.keyframe_insert(data_path="location",frame=frame,group="Root")
 set_linear(action)
 return action.name

def animate_objects():
 meshes=[o for o in scene.objects if o.type=="MESH"]
 wheels=[o for o in meshes if any(k in o.name.lower() for k in ("wheel","tire","rotor"))]
 rings=[o for o in meshes if any(k in o.name.lower() for k in ("ring","orbit","sigil","swirl"))]
 cores=[o for o in meshes if any(k in o.name.lower() for k in ("core","nucleus","energy"))]
 wings=[o for o in meshes if "wing" in o.name.lower()]
 doors=[o for o in meshes if "door" in o.name.lower()]
 vehicle_body=[o for o in meshes if any(k in o.name.lower() for k in ("vehicle_body","vehicle_trim","vehicle_glass","vehicle_interior","vehicle_lighting"))]
 vehicle_wheels=[o for o in meshes if "vehicle_wheel" in o.name.lower()]
 shards=[o for o in meshes if any(k in o.name.lower() for k in ("shard","pillar","arc","filament","branch"))]
 targets=set(wheels+rings+cores+wings+doors+vehicle_body+vehicle_wheels+shards)
 if not targets:targets=set(meshes)
 for obj in targets:
  base_loc=obj.location.copy();base_rot=obj.rotation_euler.copy();base_scale=obj.scale.copy()
  obj.rotation_mode="XYZ";obj.animation_data_create()
  looped=not any(k in brief for k in ("drive forward","driving forward","explode","explosion","launch","one shot","one-shot"))
  action=bpy.data.actions.new((args.name+"_"+obj.name)[:50]+("__LOOP" if looped else "__ONESHOT"))
  action["monsteria_looped"]=looped
  for track in obj.animation_data.nla_tracks:track.mute=True
  obj.animation_data.action=action
  for frame in frames:
   phase=(frame-1)/60*math.tau
   obj.location=base_loc.copy();obj.rotation_euler=base_rot.copy();obj.scale=base_scale.copy()
   if obj in vehicle_wheels:
    obj.rotation_euler.x=base_rot.x+phase*5.0
   elif obj in vehicle_body:
    if style=="drive":
     obj.location.y=base_loc.y+3.0*((frame-1)/60)
     obj.location.z=base_loc.z+.035*abs(math.sin(phase*4))
    elif style=="attack":
     obj.location.y=base_loc.y-.22*math.sin(phase)**2
     obj.location.z=base_loc.z+.06*math.sin(phase*2)
    else:
     obj.location.z=base_loc.z+.018*math.sin(phase*2)
   elif obj in wheels:
    obj.rotation_euler.x=base_rot.x+phase*2
   elif obj in rings:
    obj.rotation_euler.z=base_rot.z+phase*(1.0 if style!="spin" else 2.0)
   elif obj in cores:
    if style=="charge":
     pulse=.65+.65*((frame-1)/60)
    elif style=="explode":
     pulse=1+1.8*((frame-1)/60)
    else:
     pulse=1+.12*math.sin(phase*2)
    obj.scale=base_scale*pulse
   elif obj in shards:
    if style=="explode":
     obj.location=base_loc+Vector((math.sin(phase*1.7),math.cos(phase*1.3),math.sin(phase*2.1)))*((frame-1)/60)*1.8
     obj.rotation_euler.z=base_rot.z+phase*1.5
    else:
     obj.location.z=base_loc.z+.16*(.5-.5*math.cos(phase))
     obj.rotation_euler.z=base_rot.z+.25*math.sin(phase)
   elif obj in doors:
    obj.rotation_euler.z=base_rot.z+(.9 if style=="open" else .08)*(.5-.5*math.cos(phase))
   elif obj in wings:
    obj.rotation_euler.y=base_rot.y+.55*math.sin(phase*2)
   else:
    obj.location.z=base_loc.z+.025*math.sin(phase)
    obj.rotation_euler.z=base_rot.z+.035*math.sin(phase)
   obj.keyframe_insert(data_path="location",frame=frame,group=obj.name)
   obj.keyframe_insert(data_path="rotation_euler",frame=frame,group=obj.name)
   obj.keyframe_insert(data_path="scale",frame=frame,group=obj.name)
  set_linear(action)
 return len(targets)

arms=[o for o in scene.objects if o.type=="ARMATURE"]
if arms:
 count=sum(len(o.pose.bones) for o in arms)
 action_names=[animate_armature(o) for o in arms]
else:
 count=animate_objects()
 action_names=[args.name]
scene.frame_set(1)
scene.render.fps=30
Path(args.source_blend).parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=args.source_blend)
if args.format=="blend":
 Path(args.output).write_bytes(Path(args.source_blend).read_bytes())
elif args.format=="glb":
 bpy.ops.export_scene.gltf(filepath=args.output,export_format="GLB",export_animations=True,export_nla_strips=True,export_skins=True,export_apply=False)
else:
 bpy.ops.export_scene.fbx(filepath=args.output,use_selection=False,apply_scale_options="FBX_SCALE_ALL",bake_anim=True,bake_anim_use_all_actions=True,bake_anim_use_nla_strips=True,add_leaf_bones=False)
print("MONSTERIA_CUSTOM_ANIMATION_OK",json.dumps({"name":args.name,"style":style,"animated_objects":count,"actions":action_names}))
