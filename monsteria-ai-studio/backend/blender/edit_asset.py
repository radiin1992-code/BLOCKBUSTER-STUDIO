import bpy, json, os, sys, math
from mathutils import Vector, Euler

args=sys.argv[sys.argv.index("--")+1:]
source, edits_path, output, out_format=args
ext=os.path.splitext(source)[1].lower()
if ext==".blend":
    bpy.ops.wm.open_mainfile(filepath=source)
elif ext==".fbx":
    bpy.ops.import_scene.fbx(filepath=source, automatic_bone_orientation=False)
elif ext in (".glb",".gltf"):
    bpy.ops.import_scene.gltf(filepath=source)
else:
    raise ValueError("Unsupported source format: "+ext)

with open(edits_path,"r",encoding="utf-8") as f:
    edits=json.load(f)
if not isinstance(edits,list) or not edits or len(edits)>20:
    raise ValueError("Provide 1-20 mesh edits")

def color_from_hex(value):
    value=str(value)
    if len(value)!=7 or value[0]!="#":
        raise ValueError("Color must be #RRGGBB")
    try:
        rgb=tuple(int(value[i:i+2],16)/255.0 for i in (1,3,5))
    except ValueError:
        raise ValueError("Color must be #RRGGBB")
    def linear(c):
        return c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4
    return tuple(linear(c) for c in rgb)+(1.0,)

results=[]
for edit in edits:
    if not isinstance(edit,dict):
        raise ValueError("Each edit must be an object")
    name=edit.get("object")
    action=edit.get("action")
    if not isinstance(name,str) or not name or len(name)>120:
        raise ValueError("Each edit requires an exact mesh object name")
    obj=bpy.data.objects.get(name)
    if obj is None or obj.type!="MESH":
        raise ValueError("Mesh object not found: "+name)
    if action=="vertex_offset":
        indices=edit.get("indices")
        offset=edit.get("offset")
        if not isinstance(indices,list) or not indices or len(indices)>500 or any(type(i) is not int or i<0 for i in indices):
            raise ValueError("Vertex edit requires 1-500 non-negative integer indices")
        if len(set(indices))!=len(indices):
            raise ValueError("Vertex indices must be unique")
        if not isinstance(offset,list) or len(offset)!=3 or any(not isinstance(v,(int,float)) or not math.isfinite(v) or abs(v)>10 for v in offset):
            raise ValueError("Vertex offset must contain three finite values between -10 and 10")
        if any(i>=len(obj.data.vertices) for i in indices):
            raise ValueError("Vertex index is outside the selected mesh")
        delta=Vector(offset)
        for index in indices:
            obj.data.vertices[index].co+=delta
        obj.data.update()
        for polygon in obj.data.polygons: polygon.use_smooth=True
        results.append({"object":name,"action":action,"indices":indices,"offset":offset})
    elif action in ("geometry_scale","geometry_offset","geometry_rotate"):
        vec=edit.get("value")
        if not isinstance(vec,list) or len(vec)!=3 or any(not isinstance(v,(int,float)) or not math.isfinite(v) for v in vec):
            raise ValueError("Geometry value must be three finite numbers")
        if action=="geometry_scale":
            if any(v<0.1 or v>5.0 for v in vec):
                raise ValueError("Geometry scale values must be between 0.1 and 5")
            coords=[v.co.copy() for v in obj.data.vertices]
            if not coords: raise ValueError("Mesh has no vertices")
            center=sum(coords,Vector((0.0,0.0,0.0)))/len(coords)
            scale=Vector(vec)
            for vertex in obj.data.vertices:
                vertex.co=center+(vertex.co-center)*scale
        elif action=="geometry_rotate":
            if any(abs(v)>360 for v in vec):
                raise ValueError("Geometry rotation values must be between -360 and 360 degrees")
            coords=[v.co.copy() for v in obj.data.vertices]
            if not coords: raise ValueError("Mesh has no vertices")
            center=sum(coords,Vector((0.0,0.0,0.0)))/len(coords)
            rotation=Euler(tuple(math.radians(v) for v in vec),"XYZ").to_matrix()
            for vertex in obj.data.vertices:
                vertex.co=center+rotation @ (vertex.co-center)
        else:
            if any(abs(v)>10 for v in vec):
                raise ValueError("Geometry offsets must be between -10 and 10")
            delta=Vector(vec)
            for vertex in obj.data.vertices:
                vertex.co+=delta
        obj.data.update()
        for polygon in obj.data.polygons: polygon.use_smooth=True
        results.append({"object":name,"action":action,"value":vec})
    elif action=="material_color":
        color=color_from_hex(edit.get("value"))
        if not obj.data.materials:
            mat=bpy.data.materials.new(name[:55]+"_MonsteriaMaterial")
            obj.data.materials.append(mat)
        for mat in obj.data.materials:
            if mat is None: continue
            mat.diffuse_color=color
            mat.use_nodes=True
            bsdf=mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
            if bsdf:
                bsdf.inputs["Base Color"].default_value=color
        results.append({"object":name,"action":action,"value":edit.get("value")})
    else:
        raise ValueError("Unsupported edit action: "+str(action))

os.makedirs(os.path.dirname(os.path.abspath(output)),exist_ok=True)
meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
if not meshes: raise RuntimeError("Edited scene contains no meshes")
bpy.ops.object.select_all(action="DESELECT")
for obj in meshes: obj.select_set(True)
armatures=[o for o in bpy.context.scene.objects if o.type=="ARMATURE"]
for arm in armatures: arm.select_set(True)
bpy.context.view_layer.objects.active=armatures[0] if armatures else meshes[0]
if out_format=="blend":
    result=bpy.ops.wm.save_as_mainfile(filepath=output)
elif out_format=="fbx":
    options={"filepath":output,"use_selection":True,"apply_unit_scale":True,"object_types":{"MESH","ARMATURE"},"mesh_smooth_type":"FACE","bake_anim":True,"bake_anim_use_all_actions":True}
    allowed={p.identifier for p in bpy.ops.export_scene.fbx.get_rna_type().properties}
    result=bpy.ops.export_scene.fbx(**{k:v for k,v in options.items() if k in allowed})
elif out_format=="glb":
    options={"filepath":output,"export_format":"GLB","use_selection":True,"export_animations":True,"export_nla_strips":True}
    allowed={p.identifier for p in bpy.ops.export_scene.gltf.get_rna_type().properties}
    result=bpy.ops.export_scene.gltf(**{k:v for k,v in options.items() if k in allowed})
else:
    raise ValueError("Output format must be fbx, glb or blend")
if "FINISHED" not in result: raise RuntimeError("Blender export did not finish: "+str(result))
print("MONSTERIA_EDIT_JSON="+json.dumps({"edits":results,"mesh_count":len(meshes),"armature_count":len(armatures),"format":out_format},separators=(",",":")))
