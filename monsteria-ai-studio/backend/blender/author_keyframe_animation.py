import bpy, sys, os, json, argparse, math
from pathlib import Path
from mathutils import Euler

parser=argparse.ArgumentParser()
parser.add_argument("--input",required=True)
parser.add_argument("--output",required=True)
parser.add_argument("--source-blend",required=True)
parser.add_argument("--keyframes",required=True)
parser.add_argument("--format",choices=("fbx","glb","blend"),default="glb")
parser.add_argument("--fps",type=int,default=30)
parser.add_argument("--frame-end",type=int,default=120)
parser.add_argument("--looped",choices=("true","false"),default="false")
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])

bpy.ops.wm.open_mainfile(filepath=args.input)
scene=bpy.context.scene
scene.render.fps=args.fps
scene.frame_start=1
scene.frame_end=args.frame_end
spec=json.loads(Path(args.keyframes).read_text())
frames=spec.get("keyframes",[])
if not frames: raise RuntimeError("No keyframes supplied")
grouped={}
for item in frames:
 kind=item["target_type"]; target=item["target"]
 if kind=="object":
  obj=bpy.data.objects.get(target)
  if obj is None: raise RuntimeError("Object not found: "+target)
  key=("object",target)
 elif kind=="bone":
  arm_name=item.get("armature")
  arm=bpy.data.objects.get(arm_name) if arm_name else next((o for o in scene.objects if o.type=="ARMATURE" and o.pose.bones.get(target)),None)
  if arm is None or arm.type!="ARMATURE" or arm.pose.bones.get(target) is None:
   raise RuntimeError("Armature/bone not found: "+str(arm_name)+"/"+target)
  obj=arm.pose.bones[target]
  key=("bone",arm.name)
 else: raise RuntimeError("Unsupported target_type: "+str(kind))
 grouped.setdefault(key,[]).append(item)

for key,items in grouped.items():
 if key[0]=="object":
  target=bpy.data.objects[key[1]]
  if not target.animation_data: target.animation_data_create()
  action=bpy.data.actions.new(("Monsteria_Custom_"+target.name)[:60])
  action["monsteria_looped"]=args.looped=="true"
  for track in target.animation_data.nla_tracks: track.mute=True
  target.animation_data.action=action
 else:
  arm=bpy.data.objects[key[1]]
  if not arm.animation_data: arm.animation_data_create()
  action=bpy.data.actions.new(("Monsteria_Custom_"+key[1])[:60])
  action["monsteria_looped"]=args.looped=="true"
  for track in arm.animation_data.nla_tracks: track.mute=True
  arm.animation_data.action=action
 for item in sorted(items,key=lambda x:(str(x.get("target","")),int(x["frame"]))):
  if key[0]=="bone":
   target=arm.pose.bones[item["target"]]
   target.rotation_mode="XYZ"
  frame=int(item["frame"]);scene.frame_set(frame)
  if "location" in item:
   target.location=item["location"]
   target.keyframe_insert(data_path="location",frame=frame,group=target.name if key[0]=="bone" else key[-1])
  if "rotation_degrees" in item:
   target.rotation_mode="XYZ"
   target.rotation_euler=Euler(tuple(math.radians(v) for v in item["rotation_degrees"]),"XYZ")
   target.keyframe_insert(data_path="rotation_euler",frame=frame,group=key[-1])
  if "scale" in item:
   target.scale=item["scale"]
   target.keyframe_insert(data_path="scale",frame=frame,group=key[-1])
 for fc in getattr(action,"fcurves",[]) or []:
  for point in fc.keyframe_points:
   point.interpolation="BEZIER"
   point.handle_left_type="AUTO_CLAMPED"
   point.handle_right_type="AUTO_CLAMPED"

scene.frame_set(1)
Path(args.source_blend).parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=args.source_blend)
if args.format=="blend":
 Path(args.output).write_bytes(Path(args.source_blend).read_bytes())
elif args.format=="glb":
 bpy.ops.export_scene.gltf(filepath=args.output,export_format="GLB",export_animations=True,export_nla_strips=True,export_skins=True,export_apply=False)
else:
 bpy.ops.export_scene.fbx(filepath=args.output,use_selection=False,apply_scale_options="FBX_SCALE_ALL",bake_anim=True,bake_anim_use_all_actions=True,bake_anim_use_nla_strips=True,add_leaf_bones=False)
print("MONSTERIA_EXACT_KEYFRAME_ANIMATION_OK",json.dumps({"targets":len(grouped),"keyframes":len(frames),"fps":args.fps,"frame_end":args.frame_end,"looped":args.looped=="true"}))
