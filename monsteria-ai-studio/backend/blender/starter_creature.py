import bpy,sys,argparse,math,re,random,json,os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mathutils import Vector
from material_textures import generate_material_textures
for numpy_path in ("/usr/lib/python3/dist-packages", "/usr/lib/python3.13/dist-packages"):
 if os.path.isdir(numpy_path) and numpy_path not in sys.path:sys.path.append(numpy_path)
p=argparse.ArgumentParser()
p.add_argument("--output",required=True);p.add_argument("--format",default="fbx");p.add_argument("--prompt",default="detailed beetle");p.add_argument("--detail",default="High");p.add_argument("--plan",default="");p.add_argument("--source-blend",default="")
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
prompt=a.prompt.lower()
plan={}
if a.plan:
 with open(a.plan,"r",encoding="utf-8") as f:plan=json.load(f)
if plan:
 tags={"species":plan.get("species","insect")}
 prompt=tags["species"]
 if plan.get("wing_pairs",0)>0:prompt+=" wing flying"
 if plan.get("wing_pairs",0)>1:prompt+=" four wings"
 if plan.get("horns"):prompt+=" horns"
 if plan.get("tail"):prompt+=" tail"
 if plan.get("antennae",True):prompt+=" antennae"
 else:prompt+=" no antenna"
 if plan.get("armor_spikes"):prompt+=" armor spikes"
 if plan.get("shell_markings")=="spots":prompt+=" spots"
 if plan.get("shell_markings")=="stripes":prompt+=" stripes"
 if plan.get("shell_markings")=="ridges":prompt+=" ridges"
 if plan.get("body_shape")=="long":prompt+=" long body"
 if plan.get("body_shape")=="compact":prompt+=" compact body"
 if plan.get("body_shape")=="armored":prompt+=" armored"
 if plan.get("style")=="mechanical":prompt+=" mechanical robot"
 if plan.get("style")=="fantasy":prompt+=" fantasy monster"
 if plan.get("species")=="fantasy_beast":prompt+=" demon monster horns tail"
def has(*words):
 return any(w in prompt for w in words)
def color_from_prompt():
 palette={"red":(.65,.055,.035),"crimson":(.48,.015,.035),"blue":(.035,.18,.65),"azure":(.02,.48,.8),"purple":(.3,.07,.58),"violet":(.38,.08,.62),"pink":(.8,.16,.38),"yellow":(.85,.62,.04),"gold":(.8,.48,.08),"white":(.82,.86,.78),"black":(.018,.025,.02),"orange":(.9,.24,.025),"cyan":(.015,.62,.62),"green":(.18,.42,.1),"jade":(.08,.38,.2),"silver":(.48,.55,.58)}
 for k,v in palette.items():
  if k in prompt:return v
 return (.18,.38,.12)
def mat(n,c,r=.35,m=0):
 x=bpy.data.materials.new(n);x.diffuse_color=(*c,1);x.use_nodes=True
 shader=x.node_tree.nodes.get("Principled BSDF")
 shader.inputs["Base Color"].default_value=(*c,1)
 shader.inputs["Roughness"].default_value=r
 shader.inputs["Metallic"].default_value=m
 return x
base=color_from_prompt()
color_values={"green":(.18,.42,.1),"red":(.65,.055,.035),"blue":(.035,.18,.65),"purple":(.3,.07,.58),"pink":(.8,.16,.38),"yellow":(.85,.62,.04),"gold":(.8,.48,.08),"white":(.82,.86,.78),"black":(.018,.025,.02),"orange":(.9,.24,.025),"cyan":(.015,.62,.62),"jade":(.08,.38,.2),"silver":(.48,.55,.58)}
if plan.get("primary_color") in color_values:base=color_values[plan["primary_color"]]
accent_palette = {'gold': (0.8, 0.48, 0.08), 'silver': (0.48, 0.55, 0.58), 'black': (0.018, 0.025, 0.02), 'white': (0.82, 0.86, 0.78), 'red': (0.65, 0.055, 0.035), 'blue': (0.035, 0.18, 0.65), 'purple': (0.3, 0.07, 0.58), 'green': (0.18, 0.42, 0.1), 'orange': (0.9, 0.24, 0.025)}
shell=mat("Body | Custom palette",base,.28,.12);accent=mat("Armor | Highlight",accent_palette.get(plan.get("accent_color"),tuple(min(1,c*1.35+.06) for c in base)),.25,.16);dark=mat("Joints | Dark material",tuple(c*.32 for c in base),.48);eye=mat("Eyes | Gloss",(.008,.012,.01),.1)
detail=mat("Detail | Accent",accent_palette.get(plan.get("accent_color"),(.72,.42,.1)),.25,.35);wingmat=mat("Wings | Translucent",(.42,.72,.62),.22)
segments=plan.get("body_segments",5 if a.detail=="Very High" else (3 if a.detail=="Mobile Optimized" else 4))
verts=48 if a.detail=="Very High" else (20 if a.detail=="Mobile Optimized" else 32)
def smooth(o):
 for f in o.data.polygons:f.use_smooth=True
 return o
def ball(n,loc,scale,ma,sub=1):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=verts,ring_count=max(12,verts//2),location=loc);o=bpy.context.object;o.name=n;o.scale=scale;o.data.materials.append(ma);smooth(o)
 if sub and a.detail!="Mobile Optimized":
  m=o.modifiers.new("Surface refinement","SUBSURF");m.levels=1
 return o
def rod(n,start,end,r,ma):
 v=Vector(end)-Vector(start)
 if v.length<.001:return
 bpy.ops.mesh.primitive_cylinder_add(vertices=12 if a.detail=="Mobile Optimized" else 20,radius=r,depth=v.length,location=(Vector(start)+Vector(end))/2);o=bpy.context.object;o.name=n;o.rotation_mode="QUATERNION";o.rotation_quaternion=v.to_track_quat("Z","Y");o.data.materials.append(ma);be=o.modifiers.new("Rounded edges","BEVEL");be.width=min(r*.28,.035);be.segments=2;o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
 return o
def cone(n,start,end,r,ma):
 v=Vector(end)-Vector(start);bpy.ops.mesh.primitive_cone_add(vertices=16,radius1=r,radius2=.006,depth=v.length,location=(Vector(start)+Vector(end))/2);o=bpy.context.object;o.name=n;o.rotation_mode="QUATERNION";o.rotation_quaternion=v.to_track_quat("Z","Y");o.data.materials.append(ma);smooth(o)
def plate(n,loc,scale,ma):
 o=ball(n,loc,scale,ma,0);return o
# Prompt-driven creature families: insect-like, spider-like, dragon, fantasy beast and robot.
spider=has("spider","arachnid")
dragon=has("dragon","wyvern")
robot=has("robot","mech","mechanical")
winged=has("wing","fly","flying","dragon","butterfly","bee","moth")
wing_pairs=max(0,min(2,int(plan.get("wing_pairs",1 if winged else 0))))
leg_count=max(2,min(8,int(plan.get("legs",8 if spider else (4 if dragon else 6)))))
if leg_count%2:leg_count-=1
body_len=1.15 if dragon else 1.0
if has("long body","centipede","worm","serpent"):body_len=1.6
if has("compact body"):body_len=.78
ball("Thorax | Main organic volume",(0,0,1.25),(.72,.58,.7),shell)
ball("Abdomen | Primary volume",(0,-.72,1.18),(.68*body_len,.72,.58),shell)
ball("Head | Sculpted head",(0,.72,1.52),(.5,.43,.46),accent if has("armor","armored","gold trim") else shell)
if dragon:
 # Distinct reptilian head, articulated neck, jaw, nostrils, horns and facial armor.
 rod("Dragon neck | Lower",(0,.42,1.36),(0,.9,1.62),.25,shell);rod("Dragon neck | Upper",(0,.82,1.55),(0,1.15,1.72),.20,accent)
 ball("Dragon muzzle",(0,1.12,1.42),(.38,.43,.25),shell)
 ball("Dragon lower jaw",(0,1.08,1.22),(.34,.36,.13),dark,0)
 for side in (-1,1):
  ball("Dragon nostril",(side*.19,1.39,1.48),(.055,.035,.045),dark,0)
  cone("Dragon brow horn",(side*.28,.72,1.82),(side*.48,.66,2.24),.105,accent)
  cone("Dragon cheek spike",(side*.36,.58,1.46),(side*.53,.43,1.62),.07,detail)
  for toe in range(3):
   x=side*(.35+toe*.12)
   cone("Dragon toe claw",(x,.28,.16),(x*1.12,.43,.035),.055,detail)
 # A row of dorsal spines gives the dragon a readable reptilian silhouette.
 for i in range(7):
  y=.48-i*.34
  z=1.86-(i*.035)
  cone("Dragon dorsal spine",(0,y,z),(0,y-.06,z+.25-(i*.012)),.095,accent)
# Segmented abdomen with overlapping carapace bands.
for i in range(segments):
 y=-.35-i*.22
 width=.58*(1-i*.075)
 if dragon:
  # Overlapping dorsal scale plates instead of insect-like abdomen bands.
  plate("Dragon dorsal scale %02d"%i,(0,y,1.73),(width*.82,.19,.12),accent if i%2==0 else shell)
 else:
  plate("Abdominal armor segment %02d"%i,(0,y,1.35),(width,.15,.49),accent if i%2==0 else shell)
# Eyes, eye sockets, antennae, mandibles and horns.
eye_pairs=3 if has("many eyes","multiple eyes") else 1
for s in (-1,1):
 for e in range(eye_pairs):
  z=1.55+(e-(eye_pairs-1)/2)*.16
  ball("Eye socket",(s*(.25+e*.025),.99,z),(.15,.12,.17),dark,0)
  ball("Eye lens",(s*(.29+e*.025),1.075,z),(.095,.065,.11),eye,0)
 rod("Antenna base",(s*.16,.94,1.88),(s*.2,1.02,2.12),.045,dark)
 if not has("no antenna","without antenna"):
  rod("Antenna",(s*.2,1.02,2.12),(s*.38,1.18,2.52),.027,accent)
  ball("Antenna tip",(s*.38,1.18,2.52),(.055,.055,.055),detail,0)
 if has("horn","demon","devil","dragon"):
  cone("Crown horn",(s*.27,.78,1.85),(s*.48,.73,2.38),.13,accent)
 if has("mandible","fang","jaw"):
  cone("Mandible",(s*.2,1.02,1.28),(s*.3,1.32,1.03),.09,detail)
# Articulated leg layout with visible joints and tapered feet.
for s in (-1,1):
 for i in range(leg_count//2):
  y=.48-i*.43 if not spider else .48-i*.32
  hip=(s*.53,y,1.18);knee=(s*(.96+.08*(i%2)),y-.12,.82 if not spider else 1.0);foot=(s*(1.18+.09*(i%2)),y-.36,.12 if not spider else .28)
  if robot:
   rod("Mechanical upper limb",hip,knee,.12,accent);rod("Mechanical lower limb",knee,foot,.075,dark)
  else:
   rod("Leg femur",hip,knee,.085,dark);rod("Leg tibia",knee,foot,.052,accent)
  ball("Articulated joint",knee,(.115,.115,.115),detail,0);ball("Foot pad",foot,(.10,.15,.065),dark,0)
  if has("spikes","spiky","thorns"):cone("Leg spike",knee,(knee[0]*1.15,knee[1],knee[2]+.24),.07,accent)
# Wing pairs with vein structure.
if wing_pairs:
 for s in (-1,1):
  for i in range(wing_pairs):
   y=-.05-i*.24
   w=ball("Wing membrane",(s*.72,y,1.68+i*.08),(.62,.105,.34 if i==0 else .29),wingmat,0);w.rotation_euler[1]=s*-.35
   w.name="Wing membrane "+("Fore" if i==0 else "Hind")
   rod("Wing vein",(s*.48,y,1.7+i*.08),(s*1.25,y,1.91+i*.08),.018,detail)
   rod("Wing vein",(s*.55,y,1.65+i*.08),(s*1.08,y,1.39+i*.08),.014,detail)
   rod("Wing cross vein",(s*.78,y,1.68+i*.08),(s*.92,y,1.76+i*.08),.012,detail)
# Shell spots, stripes, ridges, armor spikes, tail and mouth details.
if has("spot","spots","polka"):
 for s in (-1,1):
  for i in range(3):
   ball("Shell marking",(s*(.36+i*.035),-.22-i*.2,1.62),(.075,.09,.035),detail,0)
if has("stripe","striped"):
 for i in range(4):
  plate("Contrasting shell stripe",(0,-.15-i*.22,1.79),(.58,.045,.035),detail)
if has("spike","spiky","thorns","armored"):
 for i in range(3):
  cone("Back armor spike",(0,-.15-i*.32,1.75),(0,-.15-i*.32,2.13),.12,accent)
if has("tail","stinger","scorpion"):
 rod("Tail segment 1",(0,-1.2,1.3),(0,-1.48,1.65),.13,dark);rod("Tail segment 2",(0,-1.48,1.65),(0,-1.68,2.0),.10,accent);cone("Tail tip",(0,-1.68,2.0),(0,-1.78,2.3),.13,detail)
# Extra decorative ridges and mandible feelers for richer silhouettes.
for s in (-1,1):
 for i in range(3):
  rod("Thorax contour",(s*.55,.35-i*.3,1.2),(s*.67,.28-i*.3,1.48),.025,detail)
# Build a reusable creature armature and a looping idle action.
bpy.ops.object.armature_add(enter_editmode=False, location=(0,0,0))
arm=bpy.context.object;arm.name="Monsteria_Rig";arm.data.name="Monsteria_Armature"
bpy.ops.object.mode_set(mode="EDIT")
edit=arm.data.edit_bones
for old in list(edit):edit.remove(old)
bone_points={}
bone_parents={}
def add_bone(name,head,tail,parent=None):
 b=edit.new(name);b.head=head;b.tail=tail
 if parent:b.parent=edit.get(parent)
 bone_points[name]=(Vector(head)+Vector(tail))/2
 bone_parents[name]=parent
 return b
add_bone("Root",(0,0,.05),(0,0,.8))
add_bone("Body",(0,0,.8),(0,0,1.5),"Root")
add_bone("Head",(0,.35,1.38),(0,.92,1.72),"Body")
add_bone("Abdomen",(0,-.25,1.2),(0,-1.05,1.28),"Body")
add_bone("Tail",(0,-.85,1.25),(0,-1.72,1.95),"Abdomen")
for side,label in [(-1,"L"),(1,"R")]:
 for wi in range(max(1,wing_pairs)):
  add_bone("Wing_"+label+"_"+str(wi),(side*.25,-.05-wi*.24,1.52+wi*.08),(side*(.95+wi*.08),-.08-wi*.24,1.78+wi*.08),"Body")
 for i in range(leg_count//2):
  y=.48-i*(.32 if spider else .43)
  hip=(side*.53,y,1.18);knee=(side*(.96+.08*(i%2)),y-.12,1.0 if spider else .82);foot=(side*(1.18+.09*(i%2)),y-.36,.28 if spider else .12)
  upper="Leg_Upper_"+label+"_"+str(i);lower="Leg_Lower_"+label+"_"+str(i)
  add_bone(upper,hip,knee,"Body");add_bone(lower,knee,foot,upper)
bpy.ops.object.mode_set(mode="OBJECT")
upper_names=[n for n in bone_points if n.startswith("Leg_Upper_")]
lower_names=[n for n in bone_points if n.startswith("Leg_Lower_")]
mesh_objects=[o for o in bpy.context.scene.objects if o.type=="MESH"]
for obj in mesh_objects:
 n=obj.name
 if any(x in n for x in ("Head","Eye","Antenna","Crown horn","Mandible")):target="Head"
 elif "Tail" in n:target="Tail"
 elif "Wing" in n:
  label="L" if obj.location.x<0 else "R"
  wi=min(max(1,wing_pairs)-1,max(0,round((-obj.location.y-.05)/.24)))
  target="Wing_"+label+"_"+str(wi)
 elif "Abdominal" in n or "Abdomen" in n:target="Abdomen"
 elif any(x in n for x in ("Leg femur","Mechanical upper limb")):
  target=min(upper_names,key=lambda k:(bone_points[k]-obj.location).length)
 elif any(x in n for x in ("Leg tibia","Mechanical lower limb","Articulated joint","Foot pad","Leg spike")):
  target=min(lower_names,key=lambda k:(bone_points[k]-obj.location).length)
 else:target="Body"
 target_bone=arm.data.bones.get(target)
 candidate_names={target}
 if target_bone and target_bone.parent:candidate_names.add(target_bone.parent.name)
 for child in arm.data.bones:
  if child.parent and child.parent.name==target:candidate_names.add(child.name)
 candidates=sorted(candidate_names,key=lambda name:(bone_points[name]-obj.location).length)[:4]
 groups={name:obj.vertex_groups.new(name=name) for name in candidates}
 buckets={name:{} for name in candidates}
 world_matrix=obj.matrix_world.copy()
 for vertex in obj.data.vertices:
  world_point=world_matrix @ vertex.co
  distances={name:max(.025,(arm.matrix_world @ bone_points[name]-world_point).length) for name in candidates}
  raw={name:1.0/(distance*distance) for name,distance in distances.items()}
  total=sum(raw.values()) or 1.0
  for name,value in raw.items():
   weight=round(value/total,3)
   if weight>0:
    buckets[name].setdefault(weight,[]).append(vertex.index)
 for name,weight_buckets in buckets.items():
  group=groups[name]
  for weight,indices in weight_buckets.items():
   if indices:group.add(indices,weight,"REPLACE")
 modifier=obj.modifiers.new("Monsteria Armature","ARMATURE");modifier.object=arm
 world=obj.matrix_world.copy();obj.parent=arm;obj.matrix_parent_inverse=arm.matrix_world.inverted();obj.matrix_world=world
arm.animation_data_create()
for pose_bone in arm.pose.bones:pose_bone.rotation_mode="XYZ"
def build_action(name,frames,kind):
 action=bpy.data.actions.new(name);arm.animation_data.action=action
 for frame,phase in frames:
  body=arm.pose.bones["Body"];head=arm.pose.bones["Head"]
  body.rotation_euler[2]=math.sin(phase)*(.025 if kind=="idle" else .075)
  body.location.z=.018*(1+math.sin(phase*2)) if kind!="idle" else .012*(1+math.sin(phase))
  head.rotation_euler[0]=math.sin(phase+.4)*(.035 if kind=="idle" else .07)
  tail=arm.pose.bones.get("Tail")
  root=arm.pose.bones.get("Root")
  if kind=="roar":
   head.rotation_euler[0]=-.38+math.sin(phase)*.06
   body.rotation_euler[0]=.08
  elif kind=="attack":
   body.rotation_euler[0]=-.22*math.sin(phase)
   head.rotation_euler[0]=.16*math.sin(phase+1)
  elif kind=="jump":
   if root: root.location.z=.42*max(0,math.sin(phase))
   body.rotation_euler[0]=-.10*math.sin(phase)
  elif kind=="run":
   body.rotation_euler[0]=.06
  elif kind=="victory":
   body.rotation_euler[2]=.12*math.sin(phase)
   head.rotation_euler[0]=-.12
  for bn in ("Body","Head"):
   arm.pose.bones[bn].keyframe_insert(data_path="rotation_euler",frame=frame,group=bn)
   if bn=="Body":body.keyframe_insert(data_path="location",frame=frame,group="Body")
  if tail:
   tail.rotation_euler[0]=math.sin(phase*2.0)*({"idle":.035,"walk":.12,"run":.2,"fly":.16,"attack":.42,"roar":.18,"jump":.25,"victory":.14}.get(kind,.08))
   tail.rotation_euler[2]=math.sin(phase)*({"attack":.32,"roar":.12}.get(kind,.08))
   tail.keyframe_insert(data_path="rotation_euler",frame=frame,group="Tail")
  if root and kind=="jump":root.keyframe_insert(data_path="location",frame=frame,group="Root")
  for side,label in [(-1,"L"),(1,"R")]:
   for wi in range(max(1,wing_pairs)):
    wing=arm.pose.bones["Wing_"+label+"_"+str(wi)]
    flap={"idle":.08,"walk":.12,"run":.18,"fly":.48,"attack":.30,"roar":.10,"jump":.34,"victory":.20}.get(kind,.1)
    wing.rotation_euler[1]=math.sin(phase*({"fly":4,"attack":3,"jump":2}.get(kind,2))+wi*.5)*flap*side
    wing.keyframe_insert(data_path="rotation_euler",frame=frame,group=wing.name)
   for i in range(leg_count//2):
    upper=arm.pose.bones["Leg_Upper_"+label+"_"+str(i)]
    lower=arm.pose.bones["Leg_Lower_"+label+"_"+str(i)]
    offset=i*.72+(0 if label=="L" else math.pi)
    stride={"idle":.045,"walk":.32,"run":.48,"fly":.12,"attack":.38,"roar":.08,"jump":.30,"victory":.16}.get(kind,.2)
    upper.rotation_euler[1]=math.sin(phase*2+offset)*stride
    lower.rotation_euler[1]=math.sin(phase*2+offset+1)*stride*.75
    if kind=="attack" and i==0:upper.rotation_euler[0]=-.28*math.sin(phase)
    if kind=="jump":lower.rotation_euler[0]=-.22*max(0,math.sin(phase))
    upper.keyframe_insert(data_path="rotation_euler",frame=frame,group=upper.name)
    lower.keyframe_insert(data_path="rotation_euler",frame=frame,group=lower.name)
 # Blender uses Bezier interpolation by default; Blender 5.x uses layered actions without action.fcurves.
 arm.animation_data.action=None
 track=arm.animation_data.nla_tracks.new();track.name=name
 strip=track.strips.new(name,frames[0][0],action);strip.blend_type="REPLACE"
 return action
idle=build_action("Monsteria_Idle",[(1,0),(13,math.pi/2),(25,math.pi),(37,math.pi*1.5),(49,math.pi*2)],"idle")
walk=build_action("Monsteria_Walk",[(1,0),(7,math.pi/2),(13,math.pi),(19,math.pi*1.5),(25,math.pi*2)],"walk")
run=build_action("Monsteria_Run",[(1,0),(5,math.pi/2),(9,math.pi),(13,math.pi*1.5),(17,math.pi*2)],"run")
fly=build_action("Monsteria_Fly",[(1,0),(5,math.pi/2),(9,math.pi),(13,math.pi*1.5),(17,math.pi*2)],"fly")
attack=build_action("Monsteria_Attack",[(1,0),(5,math.pi/2),(9,math.pi),(13,math.pi*1.5),(17,math.pi*2)],"attack")
roar=build_action("Monsteria_Roar",[(1,0),(8,math.pi/2),(16,math.pi),(24,math.pi*1.5),(32,math.pi*2)],"roar")
jump=build_action("Monsteria_Jump",[(1,0),(6,math.pi/2),(12,math.pi),(18,math.pi*1.5),(24,math.pi*2)],"jump")
victory=build_action("Monsteria_Victory",[(1,0),(10,math.pi/2),(20,math.pi),(30,math.pi*1.5),(40,math.pi*2)],"victory")
bpy.context.scene.frame_start=1;bpy.context.scene.frame_end=48;bpy.context.scene.frame_set(1)
print("MONSTERIA_RIG_OK",len(arm.data.bones),"bones","MONSTERIA_ANIMATIONS_OK","Idle,Walk,Run,Fly,Attack,Roar,Jump,Victory")

# Lighting/camera are kept in the blend, but only mesh objects are selected for FBX.
bpy.ops.object.camera_add(location=(4.8,5.8,3.5));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,1.25))-cam.location).to_track_quat("-Z","Y").to_euler();bpy.context.scene.camera=cam
bpy.ops.object.light_add(type="AREA",location=(3,4,6));bpy.context.object.data.energy=900;bpy.context.object.data.shape="DISK";bpy.context.object.data.size=5
bpy.ops.object.light_add(type="AREA",location=(-4,-2,3));bpy.context.object.data.energy=500
engine_ids={item.identifier for item in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
if "BLENDER_EEVEE_NEXT" in engine_ids:bpy.context.scene.render.engine="BLENDER_EEVEE_NEXT"
elif "BLENDER_EEVEE" in engine_ids:bpy.context.scene.render.engine="BLENDER_EEVEE"
else:bpy.context.scene.render.engine="BLENDER_WORKBENCH"
bpy.context.scene.unit_settings.system="METRIC"
os.makedirs(os.path.dirname(os.path.abspath(a.output)),exist_ok=True)
texture_dir=generate_material_textures(a.output)
meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
if not meshes:raise RuntimeError("Generator produced no mesh objects")
bpy.ops.object.select_all(action="DESELECT")
for o in meshes+[arm]:o.select_set(True)
bpy.context.view_layer.objects.active=arm
bpy.context.view_layer.update()
if a.format=="blend":
 result=bpy.ops.wm.save_as_mainfile(filepath=a.output)
else:
 if a.source_blend:
  os.makedirs(os.path.dirname(os.path.abspath(a.source_blend)),exist_ok=True)
  bpy.ops.wm.save_as_mainfile(filepath=a.source_blend)
 if a.format=="fbx":
  fbx_options={"filepath":a.output,"use_selection":True,"apply_unit_scale":True,"object_types":{"MESH","ARMATURE"},"mesh_smooth_type":"FACE","bake_anim":True,"bake_anim_use_all_actions":True}
  fbx_props={prop.identifier for prop in bpy.ops.export_scene.fbx.get_rna_type().properties}
  fbx_options={key:value for key,value in fbx_options.items() if key in fbx_props}
  result=bpy.ops.export_scene.fbx(**fbx_options)
 elif a.format=="glb":
  glb_options={"filepath":a.output,"export_format":"GLB","use_selection":True,"export_animations":True,"export_nla_strips":True}
  glb_props={prop.identifier for prop in bpy.ops.export_scene.gltf.get_rna_type().properties}
  glb_options={key:value for key,value in glb_options.items() if key in glb_props}
  result=bpy.ops.export_scene.gltf(**glb_options)
 else:
  raise ValueError("Unsupported output format")
if "FINISHED" not in result:raise RuntimeError("Blender export operator did not finish: "+str(result))
print("MONSTERIA_EXPORT_OK",a.format,"mesh_count",len(meshes),"armature",arm.name,"path",a.output)
