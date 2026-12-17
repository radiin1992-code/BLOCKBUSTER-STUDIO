import bpy, bmesh, json, os, sys, math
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
boolean_cutters=set()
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
    if action=="uv_unwrap":
        method=edit.get("method","SMART");margin=float(edit.get("margin",0.02))
        if method not in ("SMART","CUBE","CYLINDER","SPHERE"): raise ValueError("Unsupported UV projection method")
        if not math.isfinite(margin) or not 0.001<=margin<=0.1: raise ValueError("UV island margin must be between 0.001 and 0.1")
        if not obj.data.uv_layers: obj.data.uv_layers.new(name="MonsteriaUV")
        bpy.ops.object.select_all(action="DESELECT");obj.select_set(True);bpy.context.view_layer.objects.active=obj
        if obj.mode!="OBJECT": bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.object.mode_set(mode="EDIT");bpy.ops.mesh.select_all(action="SELECT")
        if method=="SMART": bpy.ops.uv.smart_project(island_margin=margin)
        elif method=="CUBE": bpy.ops.uv.cube_project(cube_size=1.0,correct_aspect=True,clip_to_bounds=False,scale_to_bounds=False)
        elif method=="CYLINDER": bpy.ops.uv.cylinder_project(direction="VIEW_ON_EQUATOR",align="POLAR")
        elif method=="SPHERE": bpy.ops.uv.sphere_project(direction="VIEW_ON_EQUATOR",align="POLAR")
        bpy.ops.uv.pack_islands(margin=margin)
        bpy.ops.object.mode_set(mode="OBJECT")
        layer=obj.data.uv_layers.active
        results.append({"object":name,"action":action,"method":method,"margin":margin,"uv_map":layer.name if layer else None,"uv_layers":len(obj.data.uv_layers),"loops":len(layer.data) if layer else 0})
    elif action in ("modifier_add","modifier_apply"):
        if action=="modifier_add":
            modifier_type=edit.get("modifier_type")
            settings=edit.get("settings",{})
            allowed={"BEVEL":{"width","segments"},"SUBSURF":{"levels","render_levels"},"SOLIDIFY":{"thickness","offset"},"ARRAY":{"count","relative_offset"},"MIRROR":{"use_axis"},"DECIMATE":{"ratio"},"WIREFRAME":{"thickness"},"SMOOTH":{"factor","iterations"},"WEIGHTED_NORMAL":set(),"TRIANGULATE":set(),"DISPLACE":{"strength","mid_level","direction"},"REMESH":{"mode","octree_depth","voxel_size","use_smooth_shade"},"SIMPLE_DEFORM":{"deform_method","factor","limits","lock_x","lock_y","lock_z"}}
            if modifier_type not in allowed: raise ValueError("Unsupported modifier type: "+str(modifier_type))
            if not isinstance(settings,dict) or set(settings)-allowed[modifier_type]: raise ValueError("Modifier settings contain unsupported properties")
            modifier=obj.modifiers.new(name="Monsteria_"+modifier_type.title(),type=modifier_type)
            for key,value in settings.items():
                if key in ("use_axis","relative_offset","limits"):
                    expected_length=2 if key=="limits" else 3
                    if not isinstance(value,list) or len(value)!=expected_length:
                        raise ValueError(key+" must contain "+str(expected_length)+" values")
                    value=tuple(value)
                property_name="relative_offset_displace" if key=="relative_offset" else key
                setattr(modifier,property_name,value)
            results.append({"object":name,"action":action,"modifier":modifier.name,"modifier_type":modifier_type,"settings":settings,"stack_index":len(obj.modifiers)-1})
        else:
            modifier_name=edit.get("modifier_name")
            modifier=obj.modifiers.get(modifier_name) if isinstance(modifier_name,str) else None
            if modifier is None: raise ValueError("Exact modifier name was not found: "+str(modifier_name))
            modifier_type=modifier.type
            bpy.ops.object.select_all(action="DESELECT");obj.select_set(True);bpy.context.view_layer.objects.active=obj
            applied=bpy.ops.object.modifier_apply(modifier=modifier.name)
            if "FINISHED" not in applied: raise RuntimeError("Blender could not apply modifier")
            results.append({"object":name,"action":action,"modifier":modifier_name,"modifier_type":modifier_type})
    elif action=="modifier_toggle":
        modifier_name=edit.get("modifier_name");show_viewport=edit.get("show_viewport");show_render=edit.get("show_render")
        if not isinstance(modifier_name,str) or not modifier_name.strip() or len(modifier_name)>120: raise ValueError("Provide the exact modifier name to toggle")
        if type(show_viewport) is not bool or type(show_render) is not bool: raise ValueError("Modifier visibility flags must be booleans")
        modifier=obj.modifiers.get(modifier_name)
        if modifier is None: raise ValueError("Exact modifier name was not found: "+modifier_name)
        modifier.show_viewport=show_viewport;modifier.show_render=show_render
        results.append({"object":name,"action":action,"modifier":modifier_name,"show_viewport":show_viewport,"show_render":show_render})
    elif action=="modifier_move":
        modifier_name=edit.get("modifier_name");target_index=edit.get("target_index")
        if not isinstance(modifier_name,str) or not modifier_name.strip() or len(modifier_name)>120: raise ValueError("Provide the exact modifier name to move")
        if type(target_index) is not int or not 0<=target_index<len(obj.modifiers): raise ValueError("Modifier target index is outside the stack")
        current_index=next((i for i,modifier in enumerate(obj.modifiers) if modifier.name==modifier_name),None)
        if current_index is None: raise ValueError("Exact modifier name was not found: "+modifier_name)
        obj.modifiers.move(current_index,target_index)
        results.append({"object":name,"action":action,"modifier":modifier_name,"from_index":current_index,"to_index":target_index})
    elif action=="boolean":
        cutter_name=edit.get("cutter")
        operation=edit.get("operation")
        if not isinstance(cutter_name,str) or not cutter_name or len(cutter_name)>120:
            raise ValueError("Boolean operation requires an exact cutter mesh name")
        if cutter_name==name:
            raise ValueError("Boolean target and cutter must be different objects")
        if operation not in ("DIFFERENCE","UNION","INTERSECT"):
            raise ValueError("Boolean operation must be DIFFERENCE, UNION or INTERSECT")
        cutter=bpy.data.objects.get(cutter_name)
        if cutter is None or cutter.type!="MESH":
            raise ValueError("Boolean cutter mesh not found: "+cutter_name)
        modifier=obj.modifiers.new(name="Monsteria_Boolean",type="BOOLEAN")
        modifier.operation=operation
        modifier.object=cutter
        modifier.solver="EXACT"
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
        applied=bpy.ops.object.modifier_apply(modifier=modifier.name)
        if "FINISHED" not in applied:
            raise RuntimeError("Blender could not apply the boolean modifier")
        boolean_cutters.add(cutter.name)
        results.append({"object":name,"action":action,"operation":operation,"cutter":cutter_name,"result_vertices":len(obj.data.vertices),"result_faces":len(obj.data.polygons)})
    elif action=="vertex_region_offset":
        center=edit.get("center");radius=edit.get("radius");offset=edit.get("offset");falloff=edit.get("falloff")
        if not isinstance(center,list) or len(center)!=3 or any(not isinstance(v,(int,float)) or not math.isfinite(v) or abs(v)>100 for v in center):
            raise ValueError("Region center must be three finite local-space coordinates within +/-100")
        if not isinstance(radius,(int,float)) or not math.isfinite(radius) or not 0.001<=radius<=10:
            raise ValueError("Region radius must be between 0.001 and 10")
        if not isinstance(offset,list) or len(offset)!=3 or any(not isinstance(v,(int,float)) or not math.isfinite(v) or abs(v)>10 for v in offset):
            raise ValueError("Region offset must contain three finite values between -10 and 10")
        if falloff not in ("smooth","linear"): raise ValueError("Falloff must be smooth or linear")
        origin=Vector(center);delta=Vector(offset);changed=0
        for vertex in obj.data.vertices:
            distance=(vertex.co-origin).length
            if distance>radius: continue
            t=max(0.0,1.0-distance/radius)
            weight=t*t*(3.0-2.0*t) if falloff=="smooth" else t
            vertex.co+=delta*weight
            changed+=1
        if changed==0: raise ValueError("No vertices fall inside the requested region")
        obj.data.update()
        for polygon in obj.data.polygons: polygon.use_smooth=True
        results.append({"object":name,"action":action,"center":center,"radius":float(radius),"falloff":falloff,"changed_vertices":changed})
    elif action in ("face_extrude","face_inset"):
        face_indices=edit.get("face_indices")
        if not isinstance(face_indices,list) or not face_indices or len(face_indices)>50 or any(type(i) is not int or i<0 for i in face_indices) or len(set(face_indices))!=len(face_indices):
            raise ValueError("Face operation requires 1-50 unique non-negative face indices")
        bm=bmesh.new()
        try:
            bm.from_mesh(obj.data)
            bm.faces.ensure_lookup_table()
            bm.faces.index_update()
            if any(i>=len(bm.faces) for i in face_indices):
                raise ValueError("Face index is outside the selected mesh")
            selected=[bm.faces[i] for i in face_indices]
            if action=="face_extrude":
                distance=edit.get("distance")
                if not isinstance(distance,(int,float)) or not math.isfinite(distance) or abs(distance)>5 or abs(distance)<0.001:
                    raise ValueError("Face extrusion distance must be between 0.001 and 5 in magnitude")
                original_verts={v for face in selected for v in face.verts}
                normal=sum((face.normal.copy() for face in selected),Vector((0.0,0.0,0.0)))
                if normal.length<1e-8: raise ValueError("Selected faces have no stable extrusion direction")
                normal.normalize()
                result=bmesh.ops.extrude_face_region(bm,geom=selected,use_keep_orig=False)
                new_verts=[item for item in result.get("geom",[]) if isinstance(item,bmesh.types.BMVert) and item not in original_verts]
                if not new_verts: raise ValueError("Blender could not extrude the selected faces")
                bmesh.ops.translate(bm,verts=new_verts,vec=normal*float(distance))
                results.append({"object":name,"action":action,"face_indices":face_indices,"distance":float(distance),"created_vertices":len(new_verts)})
            else:
                thickness=edit.get("thickness")
                depth=edit.get("depth",0.0)
                if not isinstance(thickness,(int,float)) or not math.isfinite(thickness) or not 0.001<=thickness<=2:
                    raise ValueError("Face inset thickness must be between 0.001 and 2")
                if not isinstance(depth,(int,float)) or not math.isfinite(depth) or abs(depth)>2:
                    raise ValueError("Face inset depth must be between -2 and 2")
                inset_result=bmesh.ops.inset_region(bm,faces=selected,thickness=float(thickness),depth=float(depth),use_even_offset=True,use_relative_offset=False)
                if not inset_result.get("faces"): raise ValueError("Blender could not inset the selected faces")
                results.append({"object":name,"action":action,"face_indices":face_indices,"thickness":float(thickness),"depth":float(depth),"created_faces":len(inset_result["faces"])})
            bm.normal_update()
            bm.to_mesh(obj.data)
            obj.data.update()
        finally:
            bm.free()
    elif action=="edge_extrude":
        indices=edit.get("vertex_indices");offset=edit.get("offset")
        if not isinstance(indices,list) or len(indices)!=2 or any(type(i) is not int or i<0 for i in indices) or len(set(indices))!=2:
            raise ValueError("Edge extrusion requires two unique vertex indices")
        if not isinstance(offset,list) or len(offset)!=3 or any(not isinstance(v,(int,float)) or not math.isfinite(v) or abs(v)>5 for v in offset) or sum(v*v for v in offset)<1e-8:
            raise ValueError("Edge extrusion offset must be a non-zero 3D vector within +/-5")
        bm=bmesh.new()
        try:
            bm.from_mesh(obj.data);bm.verts.ensure_lookup_table();bm.verts.index_update();bm.edges.ensure_lookup_table()
            if any(i>=len(bm.verts) for i in indices): raise ValueError("Edge vertex index is outside the selected mesh")
            selected=set(indices);edge=next((e for e in bm.edges if {v.index for v in e.verts}==selected),None)
            if edge is None: raise ValueError("The selected vertices do not form a connected mesh edge")
            result=bmesh.ops.extrude_edge_only(bm,edges=[edge])
            new_verts=[item for item in result.get("geom",[]) if isinstance(item,bmesh.types.BMVert) and item not in edge.verts]
            if not new_verts: raise ValueError("Blender could not extrude the selected edge")
            bmesh.ops.translate(bm,verts=new_verts,vec=Vector(offset));bm.normal_update();bm.to_mesh(obj.data);obj.data.update()
            results.append({"object":name,"action":action,"vertex_indices":indices,"offset":offset,"created_vertices":len(new_verts)})
        finally: bm.free()
    elif action=="edge_bevel":
        indices=edit.get("vertex_indices");width=edit.get("width");segments=edit.get("segments")
        if not isinstance(indices,list) or len(indices)!=2 or any(type(i) is not int or i<0 for i in indices) or len(set(indices))!=2:
            raise ValueError("Edge bevel requires two unique vertex indices")
        if not isinstance(width,(int,float)) or not math.isfinite(width) or not 0.001<=width<=1:
            raise ValueError("Bevel width must be between 0.001 and 1")
        if type(segments) is not int or not 1<=segments<=8:
            raise ValueError("Bevel segments must be an integer between 1 and 8")
        bm=bmesh.new()
        try:
            bm.from_mesh(obj.data);bm.verts.ensure_lookup_table();bm.verts.index_update();bm.edges.ensure_lookup_table()
            if any(i>=len(bm.verts) for i in indices): raise ValueError("Bevel vertex index is outside the selected mesh")
            selected=set(indices);edge=next((e for e in bm.edges if {v.index for v in e.verts}==selected),None)
            if edge is None: raise ValueError("The selected vertices do not form a connected mesh edge")
            result=bmesh.ops.bevel(bm,geom=[edge],offset=float(width),segments=segments,profile=0.5,affect="EDGES",clamp_overlap=True)
            created_faces=len(result.get("faces",[]));created_edges=len(result.get("edges",[]))
            if created_faces==0: raise ValueError("Blender could not bevel the selected edge")
            bm.normal_update();bm.to_mesh(obj.data);obj.data.update()
            results.append({"object":name,"action":action,"vertex_indices":indices,"width":float(width),"segments":segments,"created_faces":created_faces,"created_edges":created_edges})
        finally: bm.free()
    elif action=="loop_cut":
        edge_index=edit.get("edge_index");cuts=edit.get("cuts",1)
        if type(edge_index) is not int or edge_index<0: raise ValueError("Loop cut requires one non-negative seed edge index")
        if type(cuts) is not int or not 1<=cuts<=8: raise ValueError("Loop cut count must be an integer from 1 to 8")
        bm=bmesh.new()
        try:
            bm.from_mesh(obj.data);bm.edges.ensure_lookup_table();bm.edges.index_update()
            if edge_index>=len(bm.edges): raise ValueError("Loop cut seed edge index is outside the selected mesh")
            seed=bm.edges[edge_index];loop_edges={seed};pending=[seed]
            while pending:
                current=pending.pop()
                for face in current.link_faces:
                    if len(face.verts)!=4: continue
                    opposite=next((edge for edge in face.edges if not any(vertex in current.verts for vertex in edge.verts)),None)
                    if opposite is not None and opposite not in loop_edges:
                        loop_edges.add(opposite);pending.append(opposite)
            if len(loop_edges)<2: raise ValueError("A continuous quad edge loop could not be found from the selected edge")
            result=bmesh.ops.subdivide_edges(bm,edges=list(loop_edges),cuts=cuts,use_grid_fill=True)
            created=len([item for item in result.get("geom_inner",[]) if isinstance(item,bmesh.types.BMVert)])
            if created<2: raise ValueError("Loop cut created insufficient topology")
            bm.normal_update();bm.to_mesh(obj.data);obj.data.update()
            results.append({"object":name,"action":action,"seed_edge":edge_index,"loop_edges":len(loop_edges),"cuts":cuts,"created_vertices":created})
        finally: bm.free()
    elif action in ("subdivide_edges","dissolve_edges"):
        edge_indices=edit.get("edge_indices")
        if not isinstance(edge_indices,list) or not edge_indices or len(edge_indices)>500 or any(type(i) is not int or i<0 for i in edge_indices) or len(set(edge_indices))!=len(edge_indices):
            raise ValueError("Edge operation requires 1-500 unique non-negative edge indices")
        bm=bmesh.new()
        try:
            bm.from_mesh(obj.data);bm.edges.ensure_lookup_table();bm.edges.index_update()
            if any(i>=len(bm.edges) for i in edge_indices): raise ValueError("Edge index is outside the selected mesh")
            selected=[bm.edges[i] for i in edge_indices]
            if action=="subdivide_edges":
                cuts=edit.get("cuts",1)
                if type(cuts) is not int or not 1<=cuts<=8: raise ValueError("Subdivision cuts must be an integer from 1 to 8")
                result=bmesh.ops.subdivide_edges(bm,edges=selected,cuts=cuts,use_grid_fill=True)
                created_verts=len([item for item in result.get("geom_inner",[]) if isinstance(item,bmesh.types.BMVert)])
                if created_verts==0: raise ValueError("Subdivision created no new vertices")
                results.append({"object":name,"action":action,"edge_indices":edge_indices,"cuts":cuts,"created_vertices":created_verts})
            else:
                result=bmesh.ops.dissolve_edges(bm,edges=selected,use_verts=False,use_face_split=False)
                if not result: raise ValueError("Blender could not dissolve the selected edges")
                results.append({"object":name,"action":action,"edge_indices":edge_indices,"dissolved_edges":len(selected)})
            bm.normal_update();bm.to_mesh(obj.data);obj.data.update()
        finally: bm.free()
    elif action in ("triangulate_faces","dissolve_faces","delete_faces","recalculate_normals","flip_normals"):
        face_indices=edit.get("face_indices",[])
        if not isinstance(face_indices,list) or len(face_indices)>500 or any(type(i) is not int or i<0 for i in face_indices) or len(set(face_indices))!=len(face_indices):
            raise ValueError("Face indices must be unique non-negative integers")
        bm=bmesh.new()
        try:
            bm.from_mesh(obj.data);bm.faces.ensure_lookup_table();bm.faces.index_update()
            if any(i>=len(bm.faces) for i in face_indices): raise ValueError("Face index is outside the selected mesh")
            selected=[bm.faces[i] for i in face_indices] if face_indices else list(bm.faces)
            if not selected: raise ValueError("The mesh has no faces to process")
            if action=="triangulate_faces":
                result=bmesh.ops.triangulate(bm,faces=selected,quad_method="BEAUTY",ngon_method="BEAUTY")
                results.append({"object":name,"action":action,"source_faces":len(selected),"created_faces":len(result.get("faces",[]))})
            elif action=="dissolve_faces":
                result=bmesh.ops.dissolve_faces(bm,faces=selected,use_verts=False,keep_boundaries=True)
                results.append({"object":name,"action":action,"dissolved_faces":len(selected)})
            elif action=="delete_faces":
                bmesh.ops.delete(bm,geom=selected,context="FACES_ONLY")
                results.append({"object":name,"action":action,"deleted_faces":len(selected)})
            elif action=="recalculate_normals":
                bmesh.ops.recalc_face_normals(bm,faces=selected)
                results.append({"object":name,"action":action,"processed_faces":len(selected)})
            else:
                bmesh.ops.reverse_faces(bm,faces=selected)
                results.append({"object":name,"action":action,"flipped_faces":len(selected)})
            bm.normal_update();bm.to_mesh(obj.data);obj.data.update()
        finally: bm.free()
    elif action in ("delete_vertices","delete_edges"):
        kind="vertex_indices" if action=="delete_vertices" else "edge_indices"
        indices=edit.get(kind)
        if not isinstance(indices,list) or not indices or len(indices)>500 or any(type(i) is not int or i<0 for i in indices) or len(set(indices))!=len(indices):
            raise ValueError("Delete operation requires 1-500 unique non-negative topology indices")
        bm=bmesh.new()
        try:
            bm.from_mesh(obj.data)
            elements=bm.verts if action=="delete_vertices" else bm.edges
            elements.ensure_lookup_table();elements.index_update()
            if any(i>=len(elements) for i in indices): raise ValueError("Delete index is outside the selected mesh")
            selected=[elements[i] for i in indices]
            bmesh.ops.delete(bm,geom=selected,context="VERTS" if action=="delete_vertices" else "EDGES")
            bm.normal_update();bm.to_mesh(obj.data);obj.data.update()
            results.append({"object":name,"action":action,"deleted_elements":len(indices)})
        finally: bm.free()
    elif action=="merge_vertices":
        indices=edit.get("vertex_indices");target=edit.get("target","CENTER")
        if not isinstance(indices,list) or not 2<=len(indices)<=500 or any(type(i) is not int or i<0 for i in indices) or len(set(indices))!=len(indices):
            raise ValueError("Merge requires 2-500 unique non-negative vertex indices")
        if target not in ("CENTER","FIRST"): raise ValueError("Merge target must be CENTER or FIRST")
        bm=bmesh.new()
        try:
            bm.from_mesh(obj.data);bm.verts.ensure_lookup_table();bm.verts.index_update()
            if any(i>=len(bm.verts) for i in indices): raise ValueError("Vertex index is outside the selected mesh")
            verts=[bm.verts[i] for i in indices]
            center=sum((v.co.copy() for v in verts),Vector((0.0,0.0,0.0)))/len(verts) if target=="CENTER" else verts[0].co.copy()
            bmesh.ops.pointmerge(bm,verts=verts,merge_co=center)
            bm.normal_update();bm.to_mesh(obj.data);obj.data.update()
            results.append({"object":name,"action":action,"merged_vertices":len(indices),"target":target})
        finally: bm.free()
    elif action=="merge_by_distance":
        distance=edit.get("distance",0.0001)
        if not isinstance(distance,(int,float)) or not math.isfinite(distance) or not 0.000001<=distance<=0.1: raise ValueError("Merge distance must be between 0.000001 and 0.1")
        bm=bmesh.new()
        try:
            bm.from_mesh(obj.data);before=len(bm.verts)
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=float(distance))
            merged=before-len(bm.verts)
            bm.normal_update();bm.to_mesh(obj.data);obj.data.update()
            results.append({"object":name,"action":action,"distance":float(distance),"merged_vertices":merged})
        finally: bm.free()
    elif action=="fill_holes":
        max_sides=edit.get("max_sides",0)
        if type(max_sides) is not int or not 0<=max_sides<=100: raise ValueError("Maximum hole sides must be between 0 and 100")
        bm=bmesh.new()
        try:
            bm.from_mesh(obj.data)
            boundary=[edge for edge in bm.edges if edge.is_boundary]
            if not boundary: raise ValueError("The mesh has no open boundary edges")
            result=bmesh.ops.holes_fill(bm,edges=boundary,sides=max_sides)
            created=len(result.get("faces",[]))
            if created==0: raise ValueError("No holes could be filled")
            bm.normal_update();bm.to_mesh(obj.data);obj.data.update()
            results.append({"object":name,"action":action,"created_faces":created,"boundary_edges":len(boundary)})
        finally: bm.free()
    elif action=="vertex_offset":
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
    elif action=="material_settings":
        color=color_from_hex(edit.get("color"));roughness=edit.get("roughness");metallic=edit.get("metallic")
        if not isinstance(roughness,(int,float)) or not math.isfinite(roughness) or not 0<=roughness<=1:
            raise ValueError("Roughness must be between 0 and 1")
        if not isinstance(metallic,(int,float)) or not math.isfinite(metallic) or not 0<=metallic<=1:
            raise ValueError("Metallic must be between 0 and 1")
        if not obj.data.materials:
            obj.data.materials.append(bpy.data.materials.new(name[:55]+"_MonsteriaMaterial"))
        for mat in obj.data.materials:
            if mat is None: continue
            mat.diffuse_color=color;mat.use_nodes=True
            bsdf=mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
            if bsdf:
                bsdf.inputs["Base Color"].default_value=color
                bsdf.inputs["Roughness"].default_value=float(roughness)
                bsdf.inputs["Metallic"].default_value=float(metallic)
        results.append({"object":name,"action":action,"color":edit.get("color"),"roughness":float(roughness),"metallic":float(metallic)})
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

for cutter_name in boolean_cutters:
    cutter=bpy.data.objects.get(cutter_name)
    if cutter is not None:
        bpy.data.objects.remove(cutter,do_unlink=True)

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
