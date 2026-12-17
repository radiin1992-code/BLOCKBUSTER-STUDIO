import bpy, json, os, sys
from mathutils import Vector

args=sys.argv[sys.argv.index("--")+1:]
source=args[0]
target_name=args[1] if len(args)>1 else ""
start_index=max(0,int(args[2])) if len(args)>2 else 0
page_limit=max(1,min(250,int(args[3]))) if len(args)>3 else 100
face_start=max(0,int(args[4])) if len(args)>4 else 0
face_limit=max(1,min(250,int(args[5]))) if len(args)>5 else 100
edge_start=max(0,int(args[6])) if len(args)>6 else 0
edge_limit=max(1,min(250,int(args[7]))) if len(args)>7 else 100
ext=os.path.splitext(source)[1].lower()
if ext==".blend":
    bpy.ops.wm.open_mainfile(filepath=source)
elif ext==".fbx":
    bpy.ops.import_scene.fbx(filepath=source, automatic_bone_orientation=False)
elif ext in (".glb",".gltf"):
    bpy.ops.import_scene.gltf(filepath=source)
else:
    raise ValueError("Unsupported asset format: "+ext)

objects=[]
for obj in bpy.context.scene.objects:
    if obj.type!="MESH" or (target_name and obj.name!=target_name):
        continue
    points=[obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    mins=[min(p[i] for p in points) for i in range(3)]
    maxs=[max(p[i] for p in points) for i in range(3)]
    objects.append({
        "name":obj.name,
        "vertices":len(obj.data.vertices),
        "faces":len(obj.data.polygons),
        "materials":[m.name for m in obj.data.materials if m],
        "modifiers":[{"name":m.name,"type":m.type,"show_viewport":bool(m.show_viewport),"show_render":bool(m.show_render)} for m in obj.modifiers],
        "uv_maps":[{"name":uv.name,"active":bool(obj.data.uv_layers.active==uv),"loop_count":len(uv.data)} for uv in obj.data.uv_layers],
        "vertex_page":{"start":start_index,"total":len(obj.data.vertices),"vertices":[{"index":v.index,"co":[round(c,5) for c in v.co]} for v in obj.data.vertices[start_index:start_index+page_limit]]} if target_name else None,
        "face_page":{"start":face_start,"total":len(obj.data.polygons),"faces":[{"index":p.index,"vertex_indices":list(p.vertices),"center":[round(c,5) for c in p.center],"normal":[round(c,5) for c in p.normal]} for p in obj.data.polygons[face_start:face_start+face_limit]]} if target_name else None,
        "edge_page":{"start":edge_start,"total":len(obj.data.edges),"edges":[{"index":e.index,"vertex_indices":list(e.vertices),"boundary":len([p for p in obj.data.polygons if e.index in p.edge_keys])==1} for e in obj.data.edges[edge_start:edge_start+edge_limit]]} if target_name else None,
        "bounds":{"min":[round(v,4) for v in mins],"max":[round(v,4) for v in maxs]}
    })
armatures=[]
for obj in bpy.context.scene.objects:
    if obj.type=="ARMATURE":
        armatures.append({"name":obj.name,"bones":[b.name for b in obj.data.bones][:150]})
actions=[{"name":a.name,"frame_start":round(a.frame_range[0],2),"frame_end":round(a.frame_range[1],2)} for a in bpy.data.actions]
if target_name and not objects:
    raise ValueError("Mesh object not found: "+target_name)
result={"format":ext.lstrip("."),"mesh_count":len(objects),"total_vertices":sum(o["vertices"] for o in objects),"total_faces":sum(o["faces"] for o in objects),"objects":objects[:100],"armatures":armatures[:10],"actions":actions[:100]}
print("MONSTERIA_INSPECT_JSON="+json.dumps(result,separators=(",",":")))
