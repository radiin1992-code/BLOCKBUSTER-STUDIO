import bpy,sys,json,os,math,base64
from pathlib import Path
from mathutils import Vector, Matrix

args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=2: raise SystemExit("usage: export_roblox_mesh.py -- input_asset output_json")
source,output=args
ext=Path(source).suffix.lower()
if ext==".blend":
 bpy.ops.wm.open_mainfile(filepath=source)
elif ext==".fbx":
 bpy.ops.import_scene.fbx(filepath=source)
elif ext in (".glb",".gltf"):
 bpy.ops.import_scene.gltf(filepath=source)
else: raise ValueError("Unsupported source asset format")
bpy.context.view_layer.update()
objects=[o for o in bpy.context.scene.objects if o.type=="MESH"]
if not objects: raise RuntimeError("No mesh objects found in generated asset")
world_vertices={}
all_points=[]
for obj in objects:
 mesh=obj.data
 mesh.calc_loop_triangles()
 pts=[]
 for vertex in mesh.vertices:
  p=obj.matrix_world @ vertex.co
  # Blender Z-up to Roblox Y-up. Keep a right-handed coordinate mapping.
  q=(float(p.x),float(p.z),float(-p.y))
  pts.append(q);all_points.append(q)
 world_vertices[obj.name]=pts
mins=[min(p[i] for p in all_points) for i in range(3)]
maxs=[max(p[i] for p in all_points) for i in range(3)]
center=[(mins[i]+maxs[i])*0.5 for i in range(3)]
armatures=[o for o in bpy.context.scene.objects if o.type=="ARMATURE"]
arm=armatures[0] if armatures else None
bone_names={bone.name for bone in arm.data.bones} if arm else set()
object_bones={}
for obj in objects:
 totals={}
 for vertex in obj.data.vertices:
  for assignment in vertex.groups:
   if assignment.group<len(obj.vertex_groups):
    name=obj.vertex_groups[assignment.group].name
    totals[name]=totals.get(name,0.0)+float(assignment.weight)
 object_bones[obj.name]=max(totals,key=totals.get) if totals else None
parts=[]
for obj in objects:
 mesh=obj.data
 groups={}
 for tri in mesh.loop_triangles:
  poly=mesh.polygons[tri.polygon_index]
  mi=poly.material_index
  uv_layer=mesh.uv_layers.active
  tri_uvs=[[round(float(uv_layer.data[loop_index].uv.x),6),round(float(uv_layer.data[loop_index].uv.y),6)] for loop_index in tri.loops] if uv_layer else [[0.0,0.0],[0.0,0.0],[0.0,0.0]]
  groups.setdefault(mi,[]).append(([int(v) for v in tri.vertices],tri_uvs))
 for mi,tris in groups.items():
  material=mesh.materials[mi] if mi<len(mesh.materials) else None
  color=(0.68,0.70,0.74,1.0)
  if material:
   dc=material.diffuse_color
   color=(float(dc[0]),float(dc[1]),float(dc[2]),float(dc[3]))
  # Keep each HTTP bridge component comfortably below common Studio response limits.
  for chunk_index in range(0,len(tris),8000):
   chunk=tris[chunk_index:chunk_index+8000]
   used=sorted({v for tri_vertices,tri_uvs in chunk for v in tri_vertices})
   remap={old:new for new,old in enumerate(used)}
   vertices=[]
   for old in used:
    p=world_vertices[obj.name][old]
    vertices.append([round((p[i]-center[i])*2.5,5) for i in range(3)])
   vertex_weights=[]
   if arm:
    for old_vertex in used:
     influences=[]
     for assignment in obj.data.vertices[old_vertex].groups:
      group_name=obj.vertex_groups[assignment.group].name
      weight=float(assignment.weight)
      if group_name in bone_names and weight>0.0001:
       influences.append((group_name,weight))
     influences.sort(key=lambda item:item[1],reverse=True)
     influences=influences[:4]
     total=sum(weight for _,weight in influences)
     vertex_weights.append([[name,round(weight/total,6)] for name,weight in influences] if total>0 else [])
   faces=[[remap[v] for v in tri_vertices] for tri_vertices,tri_uvs in chunk]
   face_uvs=[tri_uvs for tri_vertices,tri_uvs in chunk]
   if len(vertices)>60000 or len(faces)>20000:
    raise RuntimeError("Mesh component exceeds Roblox EditableMesh limits: "+obj.name)
   if vertices and faces:
    base_name=obj.name if len(groups)==1 else obj.name+"_"+str(mi+1)
    suffix="_Part"+str(chunk_index//8000+1) if len(tris)>8000 else ""
    texture_data=None;roughness=.55;metallic=0.0
    if material and material.use_nodes and material.node_tree:
     bsdf=material.node_tree.nodes.get("Principled BSDF")
     if bsdf:
      if "Roughness" in bsdf.inputs:roughness=float(bsdf.inputs["Roughness"].default_value)
      if "Metallic" in bsdf.inputs:metallic=float(bsdf.inputs["Metallic"].default_value)
     image_nodes=[node for node in material.node_tree.nodes if node.type=="TEX_IMAGE" and node.image]
     image_node=next((node for node in image_nodes if any(link.from_node==node and link.to_node==bsdf and link.to_socket.name=="Base Color" for link in material.node_tree.links)),None)
     if image_node is None:
      image_node=next((node for node in image_nodes if node.image.name.startswith("Monsteria_Texture_")),None)
     if image_node is None and image_nodes:
      image_node=image_nodes[0]
     if image_node:
      image=image_node.image
      rgba=bytes(int(max(0,min(1,float(value)))*255+0.5) for value in image.pixels[:])
      texture_data={"width":int(image.size[0]),"height":int(image.size[1]),"rgba_base64":base64.b64encode(rgba).decode("ascii")}
    parts.append({"name":base_name+suffix,"source_object":obj.name,"bone":object_bones.get(obj.name),
     "vertices":vertices,"triangles":faces,"face_uvs":face_uvs,"vertex_weights":vertex_weights,
     "color":[round(max(0,min(1,x)),4) for x in color[:3]],
     "transparency":round(1-max(0,min(1,color[3])),4),
     "pbr":{"roughness":round(max(0,min(1,roughness)),4),"metallic":round(max(0,min(1,metallic)),4)},
     "texture":texture_data})
if not parts: raise RuntimeError("No triangle mesh components could be exported")
# Preserve a structured skeleton/animation manifest alongside the editable mesh data.
rig=None
animations=[]
if arm:
 bones=[]
 for bone in arm.data.bones:
  head=arm.matrix_world @ bone.head_local
  tail=arm.matrix_world @ bone.tail_local
  convert=lambda p:[round(float(p.x)*2.5,5),round(float(p.z)*2.5,5),round(float(-p.y)*2.5,5)]
  rest_world=arm.matrix_world @ bone.matrix_local
  p=Matrix(((1,0,0),(0,0,1),(0,-1,0)))
  rest_rotation=p @ rest_world.to_3x3().to_quaternion().to_matrix() @ p.transposed()
  axes=[round(float(rest_rotation.col[col][row]),6) for col in range(3) for row in range(3)]
  bones.append({"name":bone.name,"parent":bone.parent.name if bone.parent else None,
   "head":convert(head),"tail":convert(tail),"length":round(float(bone.length)*2.5,5),"axes":axes})
 object_bindings=[{"object":obj.name,"bone":object_bones.get(obj.name)} for obj in objects]
 rig={"name":arm.name,"bones":bones,"object_bindings":object_bindings}
 if arm.animation_data:
  scene=bpy.context.scene
  original_action=arm.animation_data.action
  original_frame=scene.frame_current
  for action in bpy.data.actions:
   if len(animations)>=24:break
   start,end=action.frame_range
   first=int(math.floor(start));last=int(math.ceil(end))
   span=max(1,last-first+1);stride=max(1,int(math.ceil(span/48)))
   sample_frames=list(range(first,last+1,stride))
   if not sample_frames or sample_frames[-1]!=last:sample_frames.append(last)
   frames=[]
   arm.animation_data.action=action
   for frame in sample_frames:
    scene.frame_set(frame)
    poses={}
    for bone in arm.data.bones:
     pose_bone=arm.pose.bones.get(bone.name)
     if not pose_bone:continue
     basis=pose_bone.matrix_basis.copy()
     loc=basis.to_translation()
     p=Matrix(((1,0,0),(0,0,1),(0,-1,0)))
     converted_loc=p @ loc
     converted_loc*=2.5
     rotation=p @ basis.to_3x3().to_quaternion().to_matrix() @ p.transposed()
     axes=[round(float(rotation.col[col][row]),6) for col in range(3) for row in range(3)]
     poses[bone.name]=[round(float(converted_loc.x),6),round(float(converted_loc.y),6),round(float(converted_loc.z),6)]+axes
    frames.append({"frame":frame,"time":round((frame-first)/max(1,scene.render.fps),4),"poses":poses})
   animations.append({"name":action.name,"start_frame":first,"end_frame":last,
    "frame_rate":int(scene.render.fps),"duration_seconds":round(max(0.0,(last-first)/max(1,scene.render.fps)),3),
    "looped":any(x in action.name.lower() for x in ("idle","walk","run","fly","swim")),
    "frames":frames})
  arm.animation_data.action=original_action
  scene.frame_set(original_frame)
# Export object-level custom animation tracks for props, vehicles, VFX and other unrigged assets.
object_animations=[]
scene=bpy.context.scene
original_frame=scene.frame_current
for obj in objects:
 if not obj.animation_data or not obj.animation_data.action:continue
 action=obj.animation_data.action
 if len(object_animations)>=80:break
 first,last=action.frame_range
 first=int(math.floor(first));last=int(math.ceil(last))
 span=max(1,last-first+1);stride=max(1,int(math.ceil(span/48)))
 sample_frames=list(range(first,last+1,stride))
 if not sample_frames or sample_frames[-1]!=last:sample_frames.append(last)
 original_action=obj.animation_data.action
 track_states=[(track,track.mute) for track in obj.animation_data.nla_tracks]
 for track,_ in track_states:track.mute=True
 base_frame=scene.frame_current
 scene.frame_set(first)
 bpy.context.view_layer.update()
 rest_world=obj.matrix_world.copy()
 frames=[]
 obj.animation_data.action=action
 for frame in sample_frames:
  scene.frame_set(frame);bpy.context.view_layer.update()
  delta=obj.matrix_world @ rest_world.inverted()
  loc=delta.to_translation()
  p=Matrix(((1,0,0),(0,0,1),(0,-1,0)))
  converted=p @ loc
  converted*=2.5
  rotation=p @ delta.to_3x3().to_quaternion().to_matrix() @ p.transposed()
  axes=[round(float(rotation.col[col][row]),6) for col in range(3) for row in range(3)]
  frames.append({"frame":frame,"time":round((frame-first)/max(1,scene.render.fps),4),
   "delta":[round(float(converted.x),6),round(float(converted.y),6),round(float(converted.z),6)]+axes})
 obj.animation_data.action=original_action
 for track,state in track_states:track.mute=state
 object_animations.append({"name":action.name,"object":obj.name,"start_frame":first,"end_frame":last,
  "frame_rate":int(scene.render.fps),"duration_seconds":round(max(0.0,(last-first)/max(1,scene.render.fps)),3),
  "looped":bool(action.get("monsteria_looped","__ONESHOT" not in action.name)),"frames":frames})
scene.frame_set(original_frame)
result={"schema":"monsteria.roblox.mesh.v1","source":Path(source).name,
 "pivot":[round(center[0]*2.5,5),round(center[1]*2.5,5),round(center[2]*2.5,5)],
 "parts":parts,"rig":rig,"animations":animations,"object_animations":object_animations,"stats":{"parts":len(parts),"vertices":sum(len(x["vertices"]) for x in parts),
 "triangles":sum(len(x["triangles"]) for x in parts)}}
Path(output).write_text(json.dumps(result,separators=(",",":")))
print("MONSTERIA_ROBLOX_MESH_OK",result["stats"])
