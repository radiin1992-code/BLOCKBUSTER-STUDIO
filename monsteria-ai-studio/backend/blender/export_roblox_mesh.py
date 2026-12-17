import bpy,sys,json,os,math
from pathlib import Path
from mathutils import Vector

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
parts=[]
for obj in objects:
 mesh=obj.data
 groups={}
 for tri in mesh.loop_triangles:
  poly=mesh.polygons[tri.polygon_index]
  mi=poly.material_index
  groups.setdefault(mi,[]).append([int(v) for v in tri.vertices])
 for mi,tris in groups.items():
  material=mesh.materials[mi] if mi<len(mesh.materials) else None
  color=(0.68,0.70,0.74,1.0)
  if material:
   dc=material.diffuse_color
   color=(float(dc[0]),float(dc[1]),float(dc[2]),float(dc[3]))
  # Keep each HTTP bridge component comfortably below common Studio response limits.
  for chunk_index in range(0,len(tris),8000):
   chunk=tris[chunk_index:chunk_index+8000]
   used=sorted({v for tri in chunk for v in tri})
   remap={old:new for new,old in enumerate(used)}
   vertices=[]
   for old in used:
    p=world_vertices[obj.name][old]
    vertices.append([round((p[i]-center[i])*2.5,5) for i in range(3)])
   faces=[[remap[v] for v in tri] for tri in chunk]
   if len(vertices)>60000 or len(faces)>20000:
    raise RuntimeError("Mesh component exceeds Roblox EditableMesh limits: "+obj.name)
   if vertices and faces:
    base_name=obj.name if len(groups)==1 else obj.name+"_"+str(mi+1)
    suffix="_Part"+str(chunk_index//8000+1) if len(tris)>8000 else ""
    parts.append({"name":base_name+suffix,
     "vertices":vertices,"triangles":faces,
     "color":[round(max(0,min(1,x)),4) for x in color[:3]],
     "transparency":round(1-max(0,min(1,color[3])),4)})
if not parts: raise RuntimeError("No triangle mesh components could be exported")
result={"schema":"monsteria.roblox.mesh.v1","source":Path(source).name,
 "pivot":[round(center[0]*2.5,5),round(center[1]*2.5,5),round(center[2]*2.5,5)],
 "parts":parts,"stats":{"parts":len(parts),"vertices":sum(len(x["vertices"]) for x in parts),
 "triangles":sum(len(x["triangles"]) for x in parts)}}
Path(output).write_text(json.dumps(result,separators=(",",":")))
print("MONSTERIA_ROBLOX_MESH_OK",result["stats"])
