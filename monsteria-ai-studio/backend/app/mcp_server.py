import os, math, uuid, json, asyncio, urllib.request, urllib.error, time, hmac, hashlib, base64, secrets
from urllib.parse import quote
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from mcp.server.fastmcp import FastMCP, Context

ACCESS_TOKEN=os.getenv("MCP_ACCESS_TOKEN","").strip()
OWNER_ID=str(uuid.uuid5(uuid.NAMESPACE_URL,ACCESS_TOKEN or "monsteria-mcp-owner"))
API_PORT=os.getenv("PORT","8000").strip() or "8000"
API_BASE=os.getenv("MONSTERIA_API_BASE",f"http://127.0.0.1:{API_PORT}").rstrip("/")
PUBLIC_BASE=os.getenv("MONSTERIA_PUBLIC_BASE","https://monsteria-ai-engine.onrender.com").rstrip("/")
TOKEN_SECRET=(os.getenv("MCP_DOWNLOAD_SECRET") or os.getenv("MCP_ACCESS_TOKEN") or secrets.token_urlsafe(32)).encode()
mcp=FastMCP("Monsteria 3D Studio", instructions="Blender-backed procedural Roblox 3D asset workshop. Generate detailed multi-part vehicles, natural terrain, power-effect geometry and downloadable Roblox packages with SFX/effects manifests. Use get_roblox_rig_manifest to inspect exported skeleton, sampled animation clips and skinning metadata. The universal Studio plugin imports native weighted EditableMesh bones; imported animation playback still needs an in-place Play test. Use generate_roblox_asset for creatures, detailed multi-part cars, natural environments, power/VFX assets and modular props; completed builds can provide a Roblox package ZIP with Blender export, bridge mesh data, VFX configuration and generated WAV SFX. Use generate_creature for creature-focused builds. Use create_custom_animation for procedural motion families; use author_keyframe_animation for exact per-frame object and bone transforms. Both create revisions with native Blender source files. Use revise_roblox_asset to revise any generated model, and inspect_creature_asset, inspect_mesh_vertices, inspect_mesh_faces and edit_creature_mesh for mesh inspection and revision edits. Generic props, vehicles, terrain and power effects are Blender-generated procedural mesh assemblies with UVs and procedural material maps, not unrestricted arbitrary sculpted meshes. Use create_custom_animation to author new motion keyframes for object groups and rigged creatures. The Roblox Bridge can opt into automatic importing of newly completed assets into the currently open place; audio playback requires uploading the included WAV and setting its Roblox asset ID in the plugin. Start requested builds without extra confirmation; explain that edits create new revisions and preserve originals.")

class MCPAuthMiddleware(BaseHTTPMiddleware):
 async def dispatch(self,request,call_next):
  if request.url.path.startswith("/mcp") and ACCESS_TOKEN:
   if request.headers.get("authorization","") != "Bearer "+ACCESS_TOKEN:
    return JSONResponse({"error":"Unauthorized MCP connection"},status_code=401)
  return await call_next(request)

def session_owner(ctx):
 return str(uuid.uuid5(uuid.NAMESPACE_URL,"monsteria-mcp-session:"+str(ctx.session_id)))

def compose_revision_prompt(original,change_request):
 original=str(original or "").strip()[:900]
 change=str(change_request or "").strip()
 if len(change)<4 or len(change)>2000:raise ValueError("Change request must be 4-2000 characters")
 return (original+"\n\nREVISION REQUEST (preserve the existing creature concept or prop unless explicitly changed): "+change)[:3000]

def create_download_token(job_id,owner):
 payload=json.dumps({"job_id":str(job_id),"owner":str(owner),"exp":int(time.time())+900},separators=(",",":")).encode()
 body=base64.urlsafe_b64encode(payload).decode().rstrip("=")
 signature=hmac.new(TOKEN_SECRET,body.encode(),hashlib.sha256).hexdigest()
 return body+"."+signature

def verify_download_token(token,job_id):
 try:
  body,signature=token.split(".",1)
  expected=hmac.new(TOKEN_SECRET,body.encode(),hashlib.sha256).hexdigest()
  if not hmac.compare_digest(signature,expected):raise ValueError("Invalid download token")
  raw=base64.urlsafe_b64decode(body+"="*((4-len(body)%4)%4))
  payload=json.loads(raw)
  if payload.get("job_id")!=str(job_id) or int(payload.get("exp",0))<int(time.time()):raise ValueError("Expired or mismatched download token")
  return str(uuid.UUID(payload["owner"]))
 except Exception as exc:
  raise ValueError("Invalid or expired download token") from exc

def create_roblox_bridge_token(owner):
 payload=json.dumps({"owner":str(uuid.UUID(owner)),"scope":"roblox_mesh_read","exp":int(time.time())+30*24*60*60},separators=(",",":")).encode()
 body=base64.urlsafe_b64encode(payload).decode().rstrip("=")
 signature=hmac.new(TOKEN_SECRET,body.encode(),hashlib.sha256).hexdigest()
 return body+"."+signature

def verify_roblox_bridge_token(token):
 try:
  body,signature=token.split(".",1)
  expected=hmac.new(TOKEN_SECRET,body.encode(),hashlib.sha256).hexdigest()
  if not hmac.compare_digest(signature,expected):raise ValueError("Invalid bridge signature")
  raw=base64.urlsafe_b64decode(body+"="*((4-len(body)%4)%4))
  payload=json.loads(raw)
  if payload.get("scope")!="roblox_mesh_read" or int(payload.get("exp",0))<int(time.time()):raise ValueError("Expired or invalid bridge scope")
  return str(uuid.UUID(payload["owner"]))
 except Exception as exc:
  raise ValueError("Invalid or expired Roblox bridge token") from exc

def api(method,path,payload=None,owner=None):
 data=json.dumps(payload).encode() if payload is not None else None
 req=urllib.request.Request(API_BASE+path,data=data,method=method,headers={"Content-Type":"application/json","X-Monsteria-Owner":owner or OWNER_ID,"X-Monsteria-MCP-Key":ACCESS_TOKEN})
 try:
  with urllib.request.urlopen(req,timeout=30) as response:
   raw=response.read()
   return json.loads(raw.decode()) if raw else {"ok":True}
 except urllib.error.HTTPError as exc:
  detail=exc.read().decode(errors="replace")[:1200]
  raise RuntimeError(f"Monsteria engine HTTP {exc.code}: {detail}")
 except Exception as exc:
  raise RuntimeError(f"Cannot reach Monsteria engine: {exc}")

async def wait_for_studio_command(owner,command_id,timeout=24):
 deadline=time.monotonic()+timeout
 while time.monotonic()<deadline:
  state=await asyncio.to_thread(api,"GET","/api/mcp/studio/state",None,owner)
  for result in state.get("command_results",[]):
   if result.get("command_id")==command_id:
    return {"status":"completed" if result.get("ok") else "failed","command_id":command_id,"message":result.get("message","")}
  await asyncio.sleep(1.25)
 return {"status":"pending","command_id":command_id,"message":"The command is still queued or the Monsteria app has not reported its execution result. Keep the app open and inspect the scene again shortly."}


@mcp.tool()
async def get_roblox_bridge_token(ctx:Context)->dict:
 """Create a 30-day, read-only token for the universal Monsteria Roblox Studio plugin. Paste this token once into the plugin in any Studio project. It can only list and import assets generated in this same ChatGPT MCP session; it cannot edit projects or publish assets."""
 owner=session_owner(ctx)
 token=create_roblox_bridge_token(owner)
 return {"bridge_token":token,"expires_in_days":30,"scope":"read-only access to this MCP session's generated mesh assets","plugin_installation":"Install the Monsteria Bridge plugin once in Studio; it works in any place/project where the plugin is enabled."}

@mcp.tool()
async def get_roblox_rig_manifest(ctx:Context,job_id:str)->dict:
 """Inspect exported Roblox skeleton, bone hierarchy, sampled animation clips and skinning metadata for a generated asset. The universal Studio plugin imports weighted EditableMesh bones; animation preview still requires an in-place Play test."""
 owner=session_owner(ctx)
 return api("GET",f"/api/roblox/bridge/jobs/{quote(job_id,safe='')}/rig",owner=owner)

@mcp.tool()
async def get_creature_capabilities(ctx:Context)->dict:
 """Describe the current Monsteria Blender generator, rig and animation capabilities."""
 return {
  "engine":"Blender procedural 3D asset builder",
  "supported_prop_categories":["treasure_chest","crown","building","tree","furniture","detailed_vehicle","natural_terrain","energy_vfx","power_effect","potion","modular_prop"],
  "custom_animation_authoring":{"procedural_motion_tool":"create_custom_animation","exact_keyframe_tool":"author_keyframe_animation","supports":["per-frame local position, Euler rotation and scale for named mesh objects","per-frame local position, Euler rotation and scale for individual rig bones","independent vehicle wheel, door, wing, VFX ring, core and chassis choreography","multiple bones combined into one Blender armature action"],"limits":{"keyframes_per_revision":1000,"fps":[12,60],"frame_end":[2,900]},"native_source":"animation_source.blend","roblox_object_tracks":"exported in the mesh manifest for bridge playback integration"},
  "supported_families":["insect","spider","dragon","fantasy_beast","robot"],
  "detail_levels":["High","Very High","Mobile Optimized"],
  "exports":["fbx","glb","blend","roblox_package_zip","rbxm_via_roblox_studio"],
  "live_viewport":{"paired_workspace":True,"scene_inspection":"inspect_studio_scene","mesh_topology_inspection":"inspect_live_studio_mesh","object_commands":"edit_studio_scene","blender_mesh_revision":"edit_live_studio_mesh","command_receipts":"get_studio_command_status","scene_export":"export_studio_scene","supports":["primitive creation","object transforms and visibility","rename and duplicate","material editing","camera and lighting","Blender topology edits","modifier stack edits","UV unwrap","GLB export"]},
  "roblox_package":{"contains":["requested Blender export","editable Roblox mesh manifest when available","effects.json","generated WAV sound effect","import instructions"],"direct_studio_import":"Universal Monsteria Bridge plugin","native_rbxm_export":"Import a completed model in the plugin, then use SAVE SELECTED .RBXM; Roblox Studio serializes the selection in its native model format."},
  "rigging":{"armature":True,"anatomy_matched_bones":True,"limb_pairs":"2-8 legs","wing_bones":"up to two pairs","tail_bone":True},
  "animation_clips":["Monsteria_Idle","Monsteria_Walk","Monsteria_Run","Monsteria_Fly","Monsteria_Attack","Monsteria_Roar","Monsteria_Jump","Monsteria_Victory"],
  "structured_customization":{"creates_new_revision":True,"preserves_original":True,"editable_fields":{"species":["insect","spider","dragon","fantasy_beast","robot"],"body_segments":"integer 2-8","legs":[2,4,6,8],"wing_pairs":"integer 0-2","antennae":"boolean","horns":"boolean","tail":"boolean","shell_markings":["none","spots","stripes","ridges"],"armor_spikes":"boolean","primary_color":["green","red","blue","purple","pink","yellow","gold","white","black","orange","cyan","jade","silver"],"accent_color":["gold","silver","black","white","red","blue","purple","green","orange"],"body_shape":["round","long","compact","armored"],"style":["natural","stylized","fantasy","mechanical"]}},
  "limitations":["Creature and prop geometry is procedural; it is not arbitrary image-to-3D or unrestricted freeform sculpting","Generic prop categories use modular assemblies of real Blender meshes and need manual refinement for unusual designs","Customization creates a regenerated revision, not in-place mesh editing","Procedural motion-brief animation uses supported movement families; exact custom object/bone keyframes are supported through author_keyframe_animation, but motion capture and humanoid retargeting are not yet available","No one-tap Roblox publishing; the universal Studio plugin imports native EditableMesh geometry and weighted bones but still requires Roblox Studio permissions","Generated WAV audio must be uploaded to Roblox Creator Dashboard and assigned an asset ID before it can play in a published game","Animation preview on imported skinned meshes and third-party RuStudio compatibility still need verification","Complex designs may need manual Blender cleanup"]
 }

@mcp.tool()
async def list_animation_clips(ctx:Context)->dict:
 """List animation clips included in every newly generated creature export."""
 return {"clips":[
  {"name":"Monsteria_Idle","loop":True,"purpose":"breathing and subtle body motion"},
  {"name":"Monsteria_Walk","loop":True,"purpose":"alternating limb gait"},
  {"name":"Monsteria_Run","loop":True,"purpose":"faster limb gait"},
  {"name":"Monsteria_Fly","loop":True,"purpose":"wing flapping and airborne pose"},
  {"name":"Monsteria_Attack","loop":False,"purpose":"forward body strike and limb motion"},
  {"name":"Monsteria_Roar","loop":False,"purpose":"head lift and expressive body pose"},
  {"name":"Monsteria_Jump","loop":False,"purpose":"root lift and tucked limb pose"},
  {"name":"Monsteria_Victory","loop":False,"purpose":"celebration pose"}
 ]}

@mcp.tool()
async def generate_creature(ctx:Context, prompt:str, detail:str="Very High", format:str="fbx")->dict:
 """Generate an articulated insect, spider, dragon, fantasy beast or robot creature in Blender. Formats: fbx, glb, blend."""
 if detail not in ("High","Very High","Mobile Optimized"): raise ValueError("Unsupported detail level")
 if format not in ("fbx","glb","blend"): raise ValueError("Format must be fbx, glb, or blend")
 if len(prompt.strip())<8 or len(prompt)>3000: raise ValueError("Prompt must be 8-3000 characters")
 return await asyncio.to_thread(api,"POST","/api/jobs",{"prompt":prompt,"detail":detail,"format":format},session_owner(ctx))

@mcp.tool()
async def generate_roblox_asset(ctx:Context, prompt:str, detail:str="Very High", format:str="fbx")->dict:
 """Generate a Roblox-ready Blender asset from a natural-language brief. Supports creatures, detailed multi-part vehicles with four separate wheel assemblies, UV-textured PBR props, natural terrain and layered 3D power/VFX geometry such as Bankai, shadow, lightning, ice, fire and magic effects. Returns a downloadable Roblox package with bridge mesh data, VFX manifest and synthesized WAV SFX when requested. Formats: fbx, glb, blend. The builder is Blender-backed procedural geometry, not an unrestricted generative sculpting model; unusual designs may need revisions."""
 if detail not in ("High","Very High","Mobile Optimized"): raise ValueError("Unsupported detail level")
 if format not in ("fbx","glb","blend"): raise ValueError("Format must be fbx, glb, or blend")
 if len(prompt.strip())<8 or len(prompt)>3000: raise ValueError("Prompt must be 8-3000 characters")
 return await asyncio.to_thread(api,"POST","/api/jobs",{"prompt":prompt,"detail":detail,"format":format},session_owner(ctx))

@mcp.tool()
async def get_build_status(ctx:Context, job_id:str)->dict:
 """Check the status and design summary of a build started in this MCP session."""
 return await asyncio.to_thread(api,"GET","/api/jobs/"+job_id,None,session_owner(ctx))

@mcp.tool()
async def create_custom_animation(ctx:Context, job_id:str, description:str, animation_name:str="Monsteria_Custom", format:str="glb")->dict:
 """Create a procedural Blender animation from a natural-language motion brief using supported movement families such as drive, attack, charge, explode, fly, spin, open, run and idle. For exact arbitrary motion with individually specified per-frame transforms, use author_keyframe_animation instead. Creates a new revision and preserves the original asset."""
 if format not in ("fbx","glb","blend"):raise ValueError("Format must be fbx, glb, or blend")
 if len(description.strip())<8 or len(description)>1500:raise ValueError("Describe the animation in 8-1500 characters")
 if len(animation_name.strip())<1 or len(animation_name)>64:raise ValueError("Animation name must contain 1-64 characters")
 owner=session_owner(ctx)
 return await asyncio.to_thread(api,"POST","/api/jobs/"+job_id+"/animate",{"description":description,"name":animation_name.strip(),"format":format},owner)

@mcp.tool()
async def author_keyframe_animation(ctx:Context, job_id:str, keyframes:list[dict], animation_name:str="Monsteria_Authored", fps:int=30, frame_end:int=120, looped:bool=False, format:str="glb")->dict:
 """Author a fully custom Blender animation from explicit per-frame transforms, not a preset. Each keyframe is {target_type: object|bone, target: exact Blender object or bone name, optional armature: armature object name, frame: integer, and one or more of location:[x,y,z], rotation_degrees:[x,y,z], scale:[x,y,z]}. Object transforms are local Blender coordinates; bone transforms are local pose-bone transforms. You can animate separate car wheels, doors, wings, aura meshes, particles represented by geometry, or individual rig bones. Provide multiple frames per target to design motion precisely. Creates a new revision and returns a job ID; poll get_build_status then get_asset_download_info."""
 if format not in ("fbx","glb","blend"):raise ValueError("Format must be fbx, glb, or blend")
 if not isinstance(keyframes,list) or not 2<=len(keyframes)<=1000:raise ValueError("Provide 2-1000 explicit keyframes")
 if not 12<=fps<=60 or not 2<=frame_end<=900:raise ValueError("FPS must be 12-60 and frame_end 2-900")
 if not isinstance(looped,bool):raise ValueError("looped must be boolean")
 if not animation_name.strip() or len(animation_name)>64:raise ValueError("Animation name must contain 1-64 characters")
 return await asyncio.to_thread(api,"POST","/api/jobs/"+job_id+"/author-animation",{"name":animation_name.strip(),"format":format,"keyframes":keyframes,"fps":fps,"frame_end":frame_end,"looped":looped},session_owner(ctx))

@mcp.tool()
async def edit_creature_mesh(ctx:Context, job_id:str, edits:list[dict], format:str="fbx")->dict:
 """Apply real Blender BMesh topology, geometry and material edits, plus boolean Difference, Union or Intersect operations, to any generated 3D asset. Supported topology actions include quad loop cuts, edge subdivision/dissolve/deletion, vertex merge/deletion, face triangulation/dissolve/deletion, merge by distance, hole filling, and normal recalculation/flipping. Also supports validated modifier add/reorder/enable-disable/apply and Blender UV unwrap. Each edit targets an exact mesh object; boolean edits also name a separate cutter mesh and operation. Every edit creates a new revision and preserves the original."""
 if format not in ("fbx","glb","blend"):raise ValueError("Format must be fbx, glb, or blend")
 if not isinstance(edits,list) or not edits or len(edits)>20:raise ValueError("Provide between 1 and 20 mesh edits")
 for edit in edits:
  if not isinstance(edit,dict):raise ValueError("Each edit must be an object")
  action=edit.get("action")
  if action=="modifier_add":expected={"object","action","modifier_type","settings"}
  elif action=="modifier_apply":expected={"object","action","modifier_name"}
  elif action=="modifier_move":expected={"object","action","modifier_name","target_index"}
  elif action=="modifier_toggle":expected={"object","action","modifier_name","show_viewport","show_render"}
  elif action=="uv_unwrap":expected={"object","action","method","margin"}
  elif action=="boolean":expected={"object","action","cutter","operation"}
  elif action=="vertex_offset":expected={"object","action","indices","offset"}
  elif action=="vertex_region_offset":expected={"object","action","center","radius","offset","falloff"}
  elif action=="face_extrude":expected={"object","action","face_indices","distance"}
  elif action=="face_inset":expected={"object","action","face_indices","thickness","depth"}
  elif action=="edge_extrude":expected={"object","action","vertex_indices","offset"}
  elif action=="edge_bevel":expected={"object","action","vertex_indices","width","segments"}
  elif action=="loop_cut":expected={"object","action","edge_index","cuts"}
  elif action in ("subdivide_edges","dissolve_edges"):expected={"object","action","edge_indices","cuts"} if action=="subdivide_edges" else {"object","action","edge_indices"}
  elif action in ("triangulate_faces","dissolve_faces","delete_faces","recalculate_normals","flip_normals"):expected={"object","action","face_indices"}
  elif action=="merge_vertices":expected={"object","action","vertex_indices","target"}
  elif action=="delete_vertices":expected={"object","action","vertex_indices"}
  elif action=="delete_edges":expected={"object","action","edge_indices"}
  elif action=="merge_by_distance":expected={"object","action","distance"}
  elif action=="fill_holes":expected={"object","action","max_sides"}
  elif action=="material_settings":expected={"object","action","color","roughness","metallic"}
  else:expected={"object","action","value"}
  if set(edit)!=expected:raise ValueError("Each edit has missing or unsupported fields")
  if not isinstance(edit["object"],str) or not edit["object"].strip():raise ValueError("Each edit requires an exact mesh object name")
  value=edit.get("value")
  if action not in ("geometry_scale","geometry_offset","geometry_rotate","boolean","vertex_offset","vertex_region_offset","face_extrude","face_inset","edge_extrude","edge_bevel","loop_cut","subdivide_edges","dissolve_edges","triangulate_faces","dissolve_faces","delete_faces","recalculate_normals","flip_normals","merge_vertices","delete_vertices","delete_edges","merge_by_distance","fill_holes","material_color","material_settings","modifier_add","modifier_apply","modifier_move","modifier_toggle","uv_unwrap"):raise ValueError("Unsupported mesh edit action")
  if action=="modifier_add":
   kind=edit.get("modifier_type");settings=edit.get("settings")
   schemas={"BEVEL":{"width","segments"},"SUBSURF":{"levels","render_levels"},"SOLIDIFY":{"thickness","offset"},"ARRAY":{"count","relative_offset"},"MIRROR":{"use_axis"},"DECIMATE":{"ratio"},"WIREFRAME":{"thickness"},"SMOOTH":{"factor","iterations"},"WEIGHTED_NORMAL":set(),"TRIANGULATE":set(),"DISPLACE":{"strength","mid_level","direction"},"REMESH":{"mode","octree_depth","voxel_size","use_smooth_shade"},"SIMPLE_DEFORM":{"deform_method","factor","limits","lock_x","lock_y","lock_z"}}
   if kind not in schemas:raise ValueError("Unsupported modifier type")
   if not isinstance(settings,dict) or set(settings)-schemas[kind]:raise ValueError("Modifier settings contain unsupported properties")
   for key,value in settings.items():
    if key in ("use_axis","relative_offset","limits"):
     expected_length=2 if key=="limits" else 3
     if not isinstance(value,list) or len(value)!=expected_length:raise ValueError(key+" has an invalid vector length")
     if key=="use_axis" and any(type(v) is not bool for v in value):raise ValueError("Mirror axes must be booleans")
     if key=="relative_offset" and any(not isinstance(v,(int,float)) or not math.isfinite(v) or abs(v)>10 for v in value):raise ValueError("Array offsets must be finite values within +/-10")
     if key=="limits" and any(not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<=v<=1 for v in value):raise ValueError("Deform limits must be between 0 and 1")
    elif key in ("direction","mode","deform_method"):
     allowed_values={"direction":("NORMAL","X","Y","Z","RGB_TO_XYZ"),"mode":("BLOCKS","SMOOTH","SHARP","VOXEL"),"deform_method":("TWIST","BEND","TAPER","STRETCH")}
     if value not in allowed_values[key]:raise ValueError("Invalid modifier setting: "+key)
    elif key in ("use_smooth_shade","lock_x","lock_y","lock_z"):
     if type(value) is not bool:raise ValueError("Modifier boolean setting must be true or false: "+key)
    elif key in ("segments","levels","render_levels","count","iterations","octree_depth"):
     limits={"segments":(1,12),"levels":(0,4),"render_levels":(0,5),"count":(1,100),"iterations":(0,10),"octree_depth":(1,12)}
     lo,hi=limits[key]
     if type(value) is not int or not lo<=value<=hi:raise ValueError("Invalid modifier setting: "+key)
    else:
     limits={"width":(0.0001,2),"thickness":(-5,5),"offset":(-1,1),"ratio":(0.01,1),"factor":(0,1) if kind=="SMOOTH" else (-10,10),"strength":(-10,10),"mid_level":(0,1),"voxel_size":(0.001,1)}
     lo,hi=limits[key]
     if not isinstance(value,(int,float)) or not math.isfinite(value) or not lo<=value<=hi:raise ValueError("Invalid modifier setting: "+key)
  elif action=="modifier_toggle":
   modifier_name=edit.get("modifier_name")
   if not isinstance(modifier_name,str) or not modifier_name.strip() or len(modifier_name)>120:raise ValueError("Provide the exact modifier name to toggle")
   if type(edit.get("show_viewport")) is not bool or type(edit.get("show_render")) is not bool:raise ValueError("Modifier visibility flags must be booleans")
  elif action=="modifier_move":
   modifier_name=edit.get("modifier_name");target_index=edit.get("target_index")
   if not isinstance(modifier_name,str) or not modifier_name.strip() or len(modifier_name)>120:raise ValueError("Provide the exact modifier name to move")
   if type(target_index) is not int or not 0<=target_index<=100:raise ValueError("Modifier target index must be between 0 and 100")
  elif action=="modifier_apply":
   modifier_name=edit.get("modifier_name")
   if not isinstance(modifier_name,str) or not modifier_name.strip() or len(modifier_name)>120:raise ValueError("Provide the exact modifier name to apply")
  elif action=="uv_unwrap":
   if edit.get("method") not in ("SMART","CUBE","CYLINDER","SPHERE"):raise ValueError("Unsupported UV projection method")
   margin=edit.get("margin")
   if not isinstance(margin,(int,float)) or not math.isfinite(margin) or not 0.001<=margin<=0.1:raise ValueError("UV island margin must be between 0.001 and 0.1")
  if action=="boolean":
   cutter=edit.get("cutter");operation=edit.get("operation")
   if not isinstance(cutter,str) or not cutter.strip() or len(cutter)>120 or cutter==edit["object"]:raise ValueError("Boolean cutter must be a different exact mesh object name")
   if operation not in ("DIFFERENCE","UNION","INTERSECT"):raise ValueError("Boolean operation must be DIFFERENCE, UNION or INTERSECT")
  elif action=="vertex_offset":
   indices=edit.get("indices");offset=edit.get("offset")
   if not isinstance(indices,list) or not indices or len(indices)>500 or any(type(v) is not int or v<0 for v in indices) or len(set(indices))!=len(indices):raise ValueError("Vertex indices must be 1-500 unique non-negative integers")
   if not isinstance(offset,list) or len(offset)!=3 or any(not isinstance(v,(int,float)) or not math.isfinite(v) or abs(v)>10 for v in offset):raise ValueError("Vertex offset must be three finite values between -10 and 10")
  elif action=="vertex_region_offset":
   center=edit.get("center");radius=edit.get("radius");offset=edit.get("offset");falloff=edit.get("falloff")
   if not isinstance(center,list) or len(center)!=3 or any(not isinstance(v,(int,float)) or not math.isfinite(v) or abs(v)>100 for v in center):raise ValueError("Region center must be three finite coordinates within +/-100")
   if not isinstance(radius,(int,float)) or not math.isfinite(radius) or not 0.001<=radius<=10:raise ValueError("Region radius must be between 0.001 and 10")
   if not isinstance(offset,list) or len(offset)!=3 or any(not isinstance(v,(int,float)) or not math.isfinite(v) or abs(v)>10 for v in offset):raise ValueError("Region offset must be three finite values between -10 and 10")
   if falloff not in ("smooth","linear"):raise ValueError("Falloff must be smooth or linear")
  elif action in ("face_extrude","face_inset"):
   indices=edit.get("face_indices")
   if not isinstance(indices,list) or not indices or len(indices)>50 or any(type(v) is not int or v<0 for v in indices) or len(set(indices))!=len(indices):raise ValueError("Face indices must be 1-50 unique non-negative integers")
   if action=="face_extrude":
    distance=edit.get("distance")
    if not isinstance(distance,(int,float)) or not math.isfinite(distance) or not 0.001<=abs(distance)<=5:raise ValueError("Face extrusion distance must be between 0.001 and 5 in magnitude")
   else:
    thickness=edit.get("thickness");depth=edit.get("depth")
    if not isinstance(thickness,(int,float)) or not math.isfinite(thickness) or not 0.001<=thickness<=2:raise ValueError("Face inset thickness must be between 0.001 and 2")
    if not isinstance(depth,(int,float)) or not math.isfinite(depth) or abs(depth)>2:raise ValueError("Face inset depth must be between -2 and 2")
  elif action=="edge_extrude":
   indices=edit.get("vertex_indices");offset=edit.get("offset")
   if not isinstance(indices,list) or len(indices)!=2 or any(type(i) is not int or i<0 for i in indices) or len(set(indices))!=2:raise ValueError("Edge extrusion requires two unique vertex indices")
   if not isinstance(offset,list) or len(offset)!=3 or any(not isinstance(v,(int,float)) or not math.isfinite(v) or abs(v)>5 for v in offset) or sum(v*v for v in offset)<1e-8:raise ValueError("Edge extrusion offset must be a non-zero 3D vector within +/-5")
  elif action=="edge_bevel":
   indices=edit.get("vertex_indices");width=edit.get("width");segments=edit.get("segments")
   if not isinstance(indices,list) or len(indices)!=2 or any(type(v) is not int or v<0 for v in indices) or len(set(indices))!=2:raise ValueError("Edge bevel requires two unique vertex indices")
   if not isinstance(width,(int,float)) or not math.isfinite(width) or not 0.001<=width<=1:raise ValueError("Bevel width must be between 0.001 and 1")
   if type(segments) is not int or not 1<=segments<=8:raise ValueError("Bevel segments must be an integer between 1 and 8")
  elif action=="loop_cut":
   edge_index=edit.get("edge_index");cuts=edit.get("cuts")
   if type(edge_index) is not int or edge_index<0:raise ValueError("Loop cut requires one non-negative seed edge index")
   if type(cuts) is not int or not 1<=cuts<=8:raise ValueError("Loop cut count must be an integer from 1 to 8")
  elif action in ("subdivide_edges","dissolve_edges"):
   indices=edit.get("edge_indices")
   if not isinstance(indices,list) or not indices or len(indices)>500 or any(type(v) is not int or v<0 for v in indices) or len(set(indices))!=len(indices):raise ValueError("Edge indices must be 1-500 unique non-negative integers")
   if action=="subdivide_edges" and (type(edit.get("cuts")) is not int or not 1<=edit["cuts"]<=8):raise ValueError("Subdivision cuts must be an integer from 1 to 8")
  elif action in ("triangulate_faces","dissolve_faces","delete_faces","recalculate_normals","flip_normals"):
   indices=edit.get("face_indices")
   if not isinstance(indices,list) or len(indices)>500 or any(type(v) is not int or v<0 for v in indices) or len(set(indices))!=len(indices):raise ValueError("Face indices must be at most 500 unique non-negative integers; an empty list selects all faces")
  elif action in ("delete_vertices","delete_edges"):
   key="vertex_indices" if action=="delete_vertices" else "edge_indices";indices=edit.get(key)
   if not isinstance(indices,list) or not indices or len(indices)>500 or any(type(v) is not int or v<0 for v in indices) or len(set(indices))!=len(indices):raise ValueError("Delete operation requires 1-500 unique non-negative topology indices")
  elif action=="merge_vertices":
   indices=edit.get("vertex_indices")
   if not isinstance(indices,list) or not 2<=len(indices)<=500 or any(type(v) is not int or v<0 for v in indices) or len(set(indices))!=len(indices):raise ValueError("Merge requires 2-500 unique non-negative vertex indices")
   if edit.get("target") not in ("CENTER","FIRST"):raise ValueError("Merge target must be CENTER or FIRST")
  elif action=="merge_by_distance":
   distance=edit.get("distance")
   if not isinstance(distance,(int,float)) or not math.isfinite(distance) or not 0.000001<=distance<=0.1:raise ValueError("Merge distance must be between 0.000001 and 0.1")
  elif action=="fill_holes":
   sides=edit.get("max_sides")
   if type(sides) is not int or not 0<=sides<=100:raise ValueError("Maximum hole sides must be between 0 and 100")
  elif action=="material_color":
   import re
   if not isinstance(value,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",value):raise ValueError("Material color must be #RRGGBB")
  elif action=="material_settings":
   import re
   if not isinstance(edit.get("color"),str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",edit["color"]):raise ValueError("Material color must be #RRGGBB")
   if not isinstance(edit.get("roughness"),(int,float)) or not math.isfinite(edit["roughness"]) or not 0<=edit["roughness"]<=1:raise ValueError("Roughness must be between 0 and 1")
   if not isinstance(edit.get("metallic"),(int,float)) or not math.isfinite(edit["metallic"]) or not 0<=edit["metallic"]<=1:raise ValueError("Metallic must be between 0 and 1")
  elif action in ("geometry_scale","geometry_offset","geometry_rotate"):
   if not isinstance(value,list) or len(value)!=3 or any(not isinstance(v,(int,float)) or not math.isfinite(v) for v in value):
    raise ValueError("Geometry value must be an XYZ array")
 return await asyncio.to_thread(api,"POST","/api/jobs/"+job_id+"/edit",{"edits":edits,"format":format},session_owner(ctx))

@mcp.tool()
async def inspect_creature_asset(ctx:Context, job_id:str)->dict:
 """Inspect any completed Blender asset export: mesh object names, vertex/face counts, materials, world bounds, armature bones and animation actions."""
 return await asyncio.to_thread(api,"GET","/api/jobs/"+job_id+"/inspect",None,session_owner(ctx))

@mcp.tool()
async def inspect_mesh_vertices(ctx:Context, job_id:str, object_name:str, start_index:int=0, limit:int=100)->dict:
 """Read exact local-space vertex indices and coordinates for one named mesh. Use the returned indices with edit_creature_mesh action vertex_offset. Pages contain at most 250 vertices."""
 if not object_name.strip() or len(object_name)>120:raise ValueError("Provide an exact mesh object name")
 if start_index<0:raise ValueError("start_index must be zero or greater")
 if limit<1 or limit>250:raise ValueError("limit must be between 1 and 250")
 path="/api/jobs/"+job_id+"/inspect?object_name="+quote(object_name,safe="")+"&start_index="+str(start_index)+"&limit="+str(limit)
 return await asyncio.to_thread(api,"GET",path,None,session_owner(ctx))

@mcp.tool()
async def inspect_mesh_faces(ctx:Context, job_id:str, object_name:str, start_index:int=0, limit:int=100)->dict:
 """Read polygon face indices, vertex membership, centers and normals for one named mesh. Use exact face indices with edit_creature_mesh face_extrude or face_inset."""
 if not object_name.strip() or len(object_name)>120:raise ValueError("Provide an exact mesh object name")
 if start_index<0:raise ValueError("start_index must be zero or greater")
 if limit<1 or limit>250:raise ValueError("limit must be between 1 and 250")
 path="/api/jobs/"+job_id+"/inspect?object_name="+quote(object_name,safe="")+"&face_start="+str(start_index)+"&face_limit="+str(limit)
 return await asyncio.to_thread(api,"GET",path,None,session_owner(ctx))

@mcp.tool()
async def inspect_mesh_edges(ctx:Context, job_id:str, object_name:str, start_index:int=0, limit:int=100)->dict:
 """Read exact Blender edge indices and their endpoint vertex indices for one named mesh. Use these edge indices with edit_creature_mesh subdivide_edges or dissolve_edges."""
 if not object_name.strip() or len(object_name)>120:raise ValueError("Provide an exact mesh object name")
 if start_index<0:raise ValueError("start_index must be zero or greater")
 if limit<1 or limit>250:raise ValueError("limit must be between 1 and 250")
 path="/api/jobs/"+job_id+"/inspect?object_name="+quote(object_name,safe="")+"&edge_start="+str(start_index)+"&edge_limit="+str(limit)
 return await asyncio.to_thread(api,"GET",path,None,session_owner(ctx))

@mcp.tool()
async def get_build_details(ctx:Context, job_id:str)->dict:
 """Inspect the structured creature design plan, planner mode, summary and build status for a job in this MCP session."""
 owner=session_owner(ctx)
 job=await asyncio.to_thread(api,"GET","/api/jobs/"+job_id,None,owner)
 if job.get("status") in ("queued","planning"):
  return {"ready":False,"job_id":job_id,"status":job.get("status"),"message":job.get("message","Design plan is still being prepared")}
 try:
  details=await asyncio.to_thread(api,"GET","/api/jobs/"+job_id+"/plan",None,owner)
  return {"ready":True,**details}
 except RuntimeError:
  if job.get("status")!="completed":
   return {"ready":False,"job_id":job_id,"status":job.get("status"),"message":job.get("message","Design details are not available yet")}
  raise

@mcp.tool()
async def customize_creature(ctx:Context, job_id:str, changes:dict, detail:str="Very High", format:str="fbx")->dict:
 """Create a new revision using exact validated design-plan changes such as primary_color, accent_color, legs, wing_pairs, horns, tail, body_segments, shell_markings, body_shape or style. The original asset is preserved."""
 if detail not in ("High","Very High","Mobile Optimized"):raise ValueError("Unsupported detail level")
 if format not in ("fbx","glb","blend"):raise ValueError("Format must be fbx, glb, or blend")
 if not isinstance(changes,dict) or not changes:raise ValueError("Provide at least one structured design change")
 allowed={"species","body_segments","legs","wing_pairs","antennae","horns","tail","shell_markings","armor_spikes","primary_color","accent_color","body_shape","style"}
 unknown=set(changes)-allowed
 if unknown:raise ValueError("Unsupported design fields: "+", ".join(sorted(unknown)))
 if len(changes)>12:raise ValueError("A maximum of 12 design fields can be changed at once")
 return await asyncio.to_thread(api,"POST","/api/jobs/"+job_id+"/customize",{"changes":changes,"detail":detail,"format":format},session_owner(ctx))

@mcp.tool()
async def revise_creature(ctx:Context, job_id:str, change_request:str, detail:str="Very High", format:str="fbx")->dict:
 """Create a revised version of an earlier creature or prop using a natural-language change request. The original build is preserved; a new revision job is created."""
 if detail not in ("High","Very High","Mobile Optimized"):raise ValueError("Unsupported detail level")
 if format not in ("fbx","glb","blend"):raise ValueError("Format must be fbx, glb, or blend")
 if len(change_request.strip())<4 or len(change_request)>2000:raise ValueError("Change request must be 4-2000 characters")
 owner=session_owner(ctx)
 previous=await asyncio.to_thread(api,"GET","/api/jobs/"+job_id,None,owner)
 original=previous.get("prompt","")
 if not original:raise ValueError("The original design brief is unavailable for this build.")
 revised_prompt=compose_revision_prompt(original,change_request)
 result=await asyncio.to_thread(api,"POST","/api/jobs",{"prompt":revised_prompt,"detail":detail,"format":format},owner)
 return {"revision_of":job_id,**result}

@mcp.tool()
async def revise_roblox_asset(ctx:Context, job_id:str, change_request:str, detail:str="Very High", format:str="fbx")->dict:
 """Create a new revision of any generated Roblox 3D asset from a natural-language change request. Works for creatures and props; the original build is preserved."""
 if detail not in ("High","Very High","Mobile Optimized"):raise ValueError("Unsupported detail level")
 if format not in ("fbx","glb","blend"):raise ValueError("Format must be fbx, glb, or blend")
 if len(change_request.strip())<4 or len(change_request)>2000:raise ValueError("Change request must be 4-2000 characters")
 owner=session_owner(ctx)
 previous=await asyncio.to_thread(api,"GET","/api/jobs/"+job_id,None,owner)
 original=previous.get("prompt","")
 if not original:raise ValueError("The original design brief is unavailable for this build.")
 revised_prompt=compose_revision_prompt(original,change_request)
 result=await asyncio.to_thread(api,"POST","/api/jobs",{"prompt":revised_prompt,"detail":detail,"format":format},owner)
 return {"revision_of":job_id,**result}

@mcp.tool()
async def list_recent_builds(ctx:Context, limit:int=10)->dict:
 """List recent builds created in this MCP session."""
 limit=max(1,min(int(limit),30))
 return await asyncio.to_thread(api,"GET",f"/api/jobs?limit={limit}",None,session_owner(ctx))

@mcp.tool()
async def get_asset_download_info(ctx:Context, job_id:str)->dict:
 """Create a short-lived direct download link for a completed export."""
 owner=session_owner(ctx)
 job=await asyncio.to_thread(api,"GET","/api/jobs/"+job_id,None,owner)
 if job.get("status")!="completed" or not job.get("asset"):
  return {"ready":False,"status":job.get("status"),"message":job.get("message")}
 asset=job["asset"]
 token=create_download_token(job_id,owner)
 package=job.get("package") or {}
 return {"ready":True,"job_id":job_id,"filename":asset.get("filename"),"format":asset.get("format"),"size_bytes":asset.get("size_bytes"),"download_url":f"{PUBLIC_BASE}/api/mcp-download/{job_id}?token={token}","roblox_package":{"filename":package.get("filename"),"size_bytes":package.get("size_bytes"),"download_url":f"{PUBLIC_BASE}/api/mcp-download/{job_id}?package=true&token={token}"} if package else None,"blender_source":{"filename":(job.get("source_blend") or {}).get("filename",f"{job_id}.source.blend"),"download_url":f"{PUBLIC_BASE}/api/mcp-download/{job_id}?source=true&token={token}"} if job.get("source_blend") and asset.get("format")!="blend" else {"filename":asset.get("filename"),"download_url":f"{PUBLIC_BASE}/api/mcp-download/{job_id}?token={token}"} if asset.get("format")=="blend" else None,"expires_in_seconds":900}

@mcp.tool()
async def export_rbxm(ctx:Context, job_id:str)->dict:
 """Prepare a completed Monsteria asset for native Roblox .rbxm export. The binary .rbxm is serialized by Roblox Studio's own plugin API, not fabricated by the Blender server. Returns readiness and exact Bridge workflow; import the model in Studio and press SAVE SELECTED .RBXM to open Studio's native save dialog."""
 owner=session_owner(ctx)
 safe_id=quote(job_id,safe="")
 job=await asyncio.to_thread(api,"GET","/api/jobs/"+safe_id,None,owner)
 if job.get("status")!="completed":
  return {"ready":False,"job_id":job_id,"status":job.get("status"),"message":job.get("message","Build is not complete yet.")}
 mesh=await asyncio.to_thread(api,"GET",f"/api/roblox/bridge/jobs/{safe_id}/mesh?part_index=1",None,owner)
 if mesh.get("schema")!="monsteria.roblox.mesh.v1" or int(mesh.get("part_count",0))<1:
  return {"ready":False,"job_id":job_id,"reason":"No valid Roblox bridge mesh manifest is available for this build."}
 return {
  "ready":True,
  "job_id":job_id,
  "format":".rbxm",
  "method":"Roblox Studio native model serialization",
  "mesh_parts":mesh.get("part_count"),
  "instructions":[
   "Keep the Monsteria Bridge plugin installed and connected to this same MCP session.",
   "In the Bridge build list, press IMPORT for this completed build.",
   "After import, press SAVE SELECTED .RBXM.",
   "Choose a filename and destination in the native Roblox Studio save dialog."
  ],
  "included_in_model":["imported editable MeshParts","model hierarchy and names","supported materials and texture objects","supported rig bones and local preview objects","generated VFX instances and attachments when present"],
  "limitations":["The .rbxm file is generated by Roblox Studio, not by Blender or the remote backend.","Audio WAV files still need Roblox asset upload and ID assignment.","Local animation preview objects are not automatically published animation assets.","The native save dialog must be supported by the Studio runtime; mobile RuStudio compatibility needs a real-device test."]
 }

@mcp.tool()
async def monsteria_status(ctx:Context)->dict:
 """Check Blender availability and optional AI planner and persistent-storage status."""
 return await asyncio.to_thread(api,"GET","/health",None,session_owner(ctx))


# Clear, editor-oriented MCP tool names for ChatGPT clients.
# These intentionally wrap the existing Blender-backed job APIs so that clients
# discover a compact create -> inspect -> edit -> export workflow.
@mcp.tool()
async def create_model(ctx:Context, prompt:str, detail:str="Very High", format:str="glb")->dict:
 """Create a detailed 3D model with Blender from a natural-language request. Use this for cars, vehicles, creatures, buildings, props, terrain and VFX. Returns a job_id; poll get_build_status until completed, then inspect_asset and export_asset. Formats: glb, fbx, blend. This creates a real Blender asset job, not just an image or text description."""
 return await generate_roblox_asset(ctx,prompt,detail,format)

@mcp.tool()
async def inspect_asset(ctx:Context, job_id:str)->dict:
 """Inspect a completed model before editing. Returns actual mesh object names, geometry counts, materials, dimensions, bounds, rig and animation metadata. Use exact returned object names in edit_mesh."""
 return await inspect_creature_asset(ctx,job_id)

@mcp.tool()
async def edit_mesh(ctx:Context, job_id:str, edits:list[dict], format:str="glb")->dict:
 """Edit a completed Blender model using real geometry, topology, modifier, UV and material operations. Inspect the asset and exact topology indices first. Supported operations and schemas are documented by edit_creature_mesh. Each operation creates a new revision and keeps the original unchanged."""
 return await edit_creature_mesh(ctx,job_id,edits,format)

@mcp.tool()
async def revise_asset(ctx:Context, job_id:str, change_request:str, detail:str="Very High", format:str="glb")->dict:
 """Create a preserved-original revision of a generated model from a natural-language change request, for example changing a car body shape, adding doors, improving wheels or adjusting materials."""
 return await revise_roblox_asset(ctx,job_id,change_request,detail,format)

@mcp.tool()
async def list_assets(ctx:Context, limit:int=20)->dict:
 """List recent models created in this MCP connection, including their job IDs and build states."""
 return await list_recent_builds(ctx,limit)

@mcp.tool()
async def export_asset(ctx:Context, job_id:str)->dict:
 """Get download URLs for a completed Blender model, its native .blend source and its Roblox package when available. Poll get_build_status first if the build is not finished."""
 return await get_asset_download_info(ctx,job_id)

@mcp.tool()
async def get_mcp_connection_info(ctx:Context)->dict:
 """Return safe connection setup details for adding Monsteria to an MCP-compatible ChatGPT client. Never returns the secret token itself."""
 return {"server_name":"Monsteria 3D Studio","transport":"Streamable HTTP","mcp_url":PUBLIC_BASE+"/mcp","authorization":"Bearer token required" if ACCESS_TOKEN else "No bearer token configured (not recommended for a public endpoint)","bearer_token_configured":bool(ACCESS_TOKEN),"engine_url":PUBLIC_BASE,"workflow":["connect_studio","create_model","get_build_status","load_asset_into_studio","inspect_studio_scene","build_studio_scene","inspect_live_studio_mesh","edit_live_studio_mesh","export_studio_scene"],"note":"Set MCP_ACCESS_TOKEN as a secret environment variable on the Monsteria backend and configure the same value as the connector's Bearer token. Never share the token publicly."}


@mcp.tool()
async def connect_studio(ctx:Context)->dict:
 """Pair this ChatGPT MCP session with the open Monsteria 3D Studio app. Returns a one-time code. In Monsteria, open Build with AI > Connect ChatGPT, enter the code, and tap Pair. After pairing, load_asset_into_studio sends completed Blender models directly into that app's 3D viewport."""
 owner=session_owner(ctx)
 return await asyncio.to_thread(api,"POST","/api/mcp/studio/pairing",{},owner)

@mcp.tool()
async def load_asset_into_studio(ctx:Context,job_id:str)->dict:
 """Load a completed Blender-generated model directly into the 3D viewport of the Monsteria Studio workspace paired with this MCP session. First call connect_studio once and pair the code inside the app. Wait for get_build_status to report completed, then call this tool. The app imports the real GLB/FBX asset into its editable scene."""
 owner=session_owner(ctx)
 queued=await asyncio.to_thread(api,"POST","/api/mcp/studio/load",{"job_id":job_id},owner)
 result=await wait_for_studio_command(owner,queued["command_id"],30)
 return {**queued,"execution":result}



@mcp.tool()
async def edit_studio_scene(
 ctx:Context,
 action:str,
 object_name:str="",
 new_name:str|None=None,
 visible:bool|None=None,
 primitive:str="cube",
 color:str|None=None,
 position:list[float]|None=None,
 rotation:list[float]|None=None,
 scale:list[float]|None=None,
 roughness:float|None=None,
 metalness:float|None=None,
 opacity:float|None=None,
 transparent:bool|None=None,
 target:list[float]|None=None,
 fov:float|None=None,
 ambient_intensity:float|None=None,
 key_intensity:float|None=None,
 key_color:str|None=None,
 key_position:list[float]|None=None
)->dict:
 """Control the actual paired Monsteria 3D viewport. Actions: create_primitive (cube/sphere/cylinder/cone/torus/torusKnot/plane/ring/icosphere/capsule), transform_object (requires exact object_name; optional position/rotation/scale arrays), set_material (requires object_name; color hex and optional roughness/metalness/opacity/transparent), delete_object, rename_object (requires new_name), duplicate_object, set_visibility (requires visible boolean), set_camera (optional position/target/fov), set_lighting (optional ambient_intensity/key_intensity/key_color/key_position). Use inspect_studio_scene for exact object names before edits. Pair first with connect_studio. Commands execute in the open app and return a command_id; the app must be online and paired."""
 if action not in {"create_primitive","transform_object","set_material","delete_object","set_camera","set_lighting","rename_object","duplicate_object","set_visibility"}:raise ValueError("Unsupported scene action")
 payload={"action":action}
 optional={"object_name":object_name,"new_name":new_name,"visible":visible,"primitive":primitive,"color":color,"position":position,"rotation":rotation,"scale":scale,"roughness":roughness,"metalness":metalness,"opacity":opacity,"transparent":transparent,"target":target,"fov":fov,"ambient_intensity":ambient_intensity,"key_intensity":key_intensity,"key_color":key_color,"key_position":key_position}
 for key,value in optional.items():
  if value is None:continue
  if key=="object_name" and not value:continue
  if key=="primitive" and value=="cube":continue
  payload[key]=value
 owner=session_owner(ctx)
 queued=await asyncio.to_thread(api,"POST","/api/mcp/studio/command",payload,owner)
 result=await wait_for_studio_command(owner,queued["command_id"],24)
 return {**queued,"execution":result}


@mcp.tool()
async def build_studio_scene(ctx:Context,commands:list[dict])->dict:
 """Build or edit a multi-part model directly in the currently open Monsteria viewport by queuing an ordered batch of up to 30 real scene operations. Use create_primitive for mesh parts, then transform_object and set_material to assemble and finish them; also supports rename_object, duplicate_object, delete_object, set_visibility, set_camera and set_lighting. This is useful for constructing multi-part props and blockouts in one request. For detailed production-quality vehicles, creatures and complex assets, prefer create_model / generate_roblox_asset (Blender procedural generation), then load_asset_into_studio. Commands are executed in order by the paired app. Returns each command ID; poll get_studio_command_status for execution receipts. Keep Monsteria open."""
 if not isinstance(commands,list) or not commands or len(commands)>30:
  raise ValueError("Provide 1-30 scene commands")
 schemas={
  "create_primitive":{"action","primitive","object_name","color","position","scale"},
  "transform_object":{"action","object_name","position","rotation","scale"},
  "set_material":{"action","object_name","color","roughness","metalness","opacity","transparent"},
  "delete_object":{"action","object_name"},
  "rename_object":{"action","object_name","new_name"},
  "duplicate_object":{"action","object_name"},
  "set_visibility":{"action","object_name","visible"},
  "set_camera":{"action","position","target","fov"},
  "set_lighting":{"action","ambient_intensity","key_intensity","key_color","key_position"},
  "export_scene":{"action"}
 }
 owner=session_owner(ctx)
 queued=[]
 for index,command in enumerate(commands):
  if not isinstance(command,dict):
   return {"status":"partial" if queued else "failed","queued":queued,"failed_index":index,"error":"Each command must be an object"}
  action=command.get("action")
  if action not in schemas:
   return {"status":"partial" if queued else "failed","queued":queued,"failed_index":index,"error":"Unsupported scene action: "+str(action)}
  if set(command)-schemas[action]:
   return {"status":"partial" if queued else "failed","queued":queued,"failed_index":index,"error":"Unsupported fields for "+action+": "+", ".join(sorted(set(command)-schemas[action]))}
  try:
   result=await asyncio.to_thread(api,"POST","/api/mcp/studio/command",command,owner)
   queued.append({"index":index,"action":action,"command_id":result.get("command_id"),"queued":bool(result.get("queued"))})
  except Exception as exc:
   return {"status":"partial" if queued else "failed","queued":queued,"failed_index":index,"error":str(exc)[:500],"message":"Earlier commands remain queued and will execute in order. Fix the failed command and submit the remaining commands."}
 return {"status":"queued","queued":queued,"count":len(queued),"message":"All scene operations were queued in order. The paired Monsteria app must remain open; use get_studio_command_status with each command_id to verify execution."}



@mcp.tool()
async def inspect_studio_scene(ctx:Context)->dict:
 """Inspect the currently open, paired Monsteria viewport. Returns live object names, types, transforms, visibility, mesh/material summaries and camera state. Use exact object names returned here for edit_studio_scene. The app must be open and paired, and should have checked in recently."""
 return await asyncio.to_thread(api,"GET","/api/mcp/studio/state",None,session_owner(ctx))



@mcp.tool()
async def export_studio_scene(ctx:Context)->dict:
 """Export the entire currently open Monsteria editable viewport scene as a real binary GLB. The paired app must remain open. This asks the app's GLTFExporter to serialize the live scene and uploads the result to Monsteria storage. Returns a completed job_id and asset download metadata when the export arrives; then use get_asset_download_info for its download URL."""
 owner=session_owner(ctx)
 queued=await asyncio.to_thread(api,"POST","/api/mcp/studio/command",{"action":"export_scene"},owner)
 for _ in range(30):
  await asyncio.sleep(2)
  state=await asyncio.to_thread(api,"GET","/api/mcp/studio/state",None,owner)
  exported=state.get("last_export") or {}
  if exported.get("command_id")==queued.get("command_id") and exported.get("job_id"):
   return {"status":"completed","command_id":queued["command_id"],"job_id":exported["job_id"],"asset":exported.get("asset"),"message":"The live Monsteria scene was exported to a GLB asset."}
 return {"status":"pending","command_id":queued.get("command_id"),"message":"Export command is queued. Keep Monsteria open and call inspect_studio_scene shortly to retrieve last_export."}



@mcp.tool()
async def get_studio_command_status(ctx:Context,command_id:str)->dict:
 """Check whether a previously queued live Monsteria viewport command actually ran. Returns completed, failed, or pending with the app-reported result."""
 owner=session_owner(ctx)
 state=await asyncio.to_thread(api,"GET","/api/mcp/studio/state",None,owner)
 for result in state.get("command_results",[]):
  if result.get("command_id")==command_id:
   return {"status":"completed" if result.get("ok") else "failed",**result}
 return {"status":"pending","command_id":command_id,"online":state.get("online",False),"message":"No execution receipt has arrived yet. Keep Monsteria open and check again."}



@mcp.tool()
async def edit_live_studio_mesh(
 ctx:Context,
 edits:list[dict],
 format:str="glb",
 auto_load:bool=True
)->dict:
 """Perform real Blender topology, geometry, material, modifier and UV edits on the actual model currently open in the paired Monsteria viewport. The tool exports the scene to GLB, applies validated edits in Blender, preserves the original and can import the revised GLB/FBX back into the viewport. Inspect first with inspect_live_studio_mesh; use exact mesh object names and topology indices from that result. Submit 1-20 edit dictionaries. Each edit has an exact schema: geometry_scale/geometry_offset/geometry_rotate/material_color use {object,action,value}; vertex_offset uses {object,action,indices,offset}; vertex_region_offset uses {object,action,center,radius,offset,falloff}; face_extrude uses {object,action,face_indices,distance}; face_inset uses {object,action,face_indices,thickness,depth}; edge_extrude uses {object,action,vertex_indices,offset}; edge_bevel uses {object,action,vertex_indices,width,segments}; loop_cut uses {object,action,edge_index,cuts}; subdivide_edges uses {object,action,edge_indices,cuts}; dissolve_edges/delete_edges use {object,action,edge_indices}; triangulate_faces/dissolve_faces/delete_faces/recalculate_normals/flip_normals use {object,action,face_indices}; boolean uses {object,action,cutter,operation}; material_settings uses {object,action,color,roughness,metallic}; modifier_add uses {object,action,modifier_type,settings}; modifier_apply uses {object,action,modifier_name}; modifier_move uses {object,action,modifier_name,target_index}; modifier_toggle uses {object,action,modifier_name,show_viewport,show_render}; uv_unwrap uses {object,action,method,margin}. Other validated topology actions include merge_vertices, delete_vertices, merge_by_distance and fill_holes. Set format to glb or fbx to automatically import the result; format blend returns a native Blender download instead. Keep Monsteria open. The Blender edit may take time; poll get_build_status if the tool returns building."""
 if format not in ("glb","fbx","blend"):raise ValueError("Format must be glb, fbx or blend")
 if not isinstance(edits,list) or not edits or len(edits)>20:raise ValueError("Provide 1-20 valid Blender mesh edit operations")
 exported=await export_studio_scene(ctx)
 if exported.get("status")!="completed":
  return {"status":"export_pending","export":exported,"message":"The live scene has not finished exporting yet. Keep Monsteria open, then call export_studio_scene again before retrying this mesh revision."}
 base_job=exported["job_id"]
 revision=await edit_creature_mesh(ctx,base_job,edits,format)
 job_id=revision["job_id"]
 if not auto_load:
  return {"status":"queued","base_job_id":base_job,"revision":revision,"message":"Blender mesh revision queued. Poll get_build_status, then call load_asset_into_studio when completed."}
 deadline=time.monotonic()+90
 while time.monotonic()<deadline:
  status=await get_build_status(ctx,job_id)
  if status.get("status")=="completed":
   if format=="blend":
    download=await get_asset_download_info(ctx,job_id)
    return {"status":"completed","base_job_id":base_job,"revision":status,"download":download,"message":"Native .blend revision is ready to download; Blender project files cannot be imported into the Three.js viewport."}
   loaded=await load_asset_into_studio(ctx,job_id)
   return {"status":"completed","base_job_id":base_job,"revision":status,"viewport_import":loaded}
  if status.get("status")=="failed":
   return {"status":"failed","base_job_id":base_job,"revision":status}
  await asyncio.sleep(2)
 return {"status":"building","base_job_id":base_job,"job_id":job_id,"revision":revision,"message":"Blender is still processing the revision. Poll get_build_status and then load_asset_into_studio."}



@mcp.tool()
async def inspect_live_studio_mesh(
 ctx:Context,
 object_name:str="",
 include_vertices:bool=False,
 include_faces:bool=False,
 include_edges:bool=False,
 start_index:int=0,
 limit:int=100
)->dict:
 """Inspect the actual mesh currently open in the paired Monsteria viewport. Exports the live scene to GLB, returns object names, mesh vertex/face counts, materials, dimensions and bounds, and can return exact indexed vertices/faces/edges for a named object. Use this before edit_live_studio_mesh so geometry operations target real indices. Set object_name to an exact mesh name from the overview; optional topology pages are capped at 250 records."""
 if start_index<0 or limit<1 or limit>250:raise ValueError("start_index must be >=0 and limit must be 1..250")
 if any((include_vertices,include_faces,include_edges)) and not object_name.strip():
  raise ValueError("Provide an exact object_name when requesting topology pages")
 exported=await export_studio_scene(ctx)
 if exported.get("status")!="completed":
  return {"status":"export_pending","export":exported,"message":"Keep Monsteria open and call inspect_live_studio_mesh again after the scene export completes."}
 job_id=exported["job_id"]
 overview=await inspect_asset(ctx,job_id)
 result={"status":"completed","job_id":job_id,"asset":overview}
 if object_name.strip():
  topology={}
  if include_vertices:topology["vertices"]=await inspect_mesh_vertices(ctx,job_id,object_name,start_index,limit)
  if include_faces:topology["faces"]=await inspect_mesh_faces(ctx,job_id,object_name,start_index,limit)
  if include_edges:topology["edges"]=await inspect_mesh_edges(ctx,job_id,object_name,start_index,limit)
  if topology:result["topology"]=topology
 return result




# Dedicated VFX authoring workflow. These tools reuse the existing Blender job,
# revision, inspection and Roblox-package pipeline; no separate fake preview path.
def _vfx_prompt(description:str,style:str="custom")->str:
 description=str(description or "").strip()
 if len(description)<8 or len(description)>2800:
  raise ValueError("VFX description must be 8-2800 characters")
 style=str(style or "custom").strip().lower()
 if len(style)>40:raise ValueError("VFX style label is too long")
 translated=[]
 for family,terms in {
  "fire":("آتش","شعله","火","불"),"ice":("یخ","برف","کریستال یخی"),
  "shadow":("سایه","تاریکی","دارک","黑暗"),"poison":("سم","زهر","اسید"),
  "water":("آب","آبی","موج آب"),"holy":("مقدس","نور الهی","نورانی"),
  "cosmic":("کیهانی","فضایی","ستاره","کهکشانی"),"lightning":("برق","صاعقه","رعد","الکتریکی")
 }.items():
  if any(term in description for term in terms):translated.append(family)
 hint=", ".join(dict.fromkeys(translated)) if translated else "infer from the visual brief"
 return ("Create a dedicated, detailed, editable 3D VFX asset. VFX FAMILY/STYLE: "+style+
         ". DETECTED VISUAL FAMILY HINTS: "+hint+
         ". USER'S EXACT ART DIRECTION: "+description+
         ". Build a layered composition with a clear silhouette, a central subject or origin, "
         "secondary elements, depth, varied sizes, color hierarchy, emissive materials, "
         "named editable components and a coherent ground/space relationship. Do not replace "
         "the requested design with a generic cube or unrelated prop. This is a Roblox-oriented "
         "VFX asset; preserve component names for later animation and export.")[:3000]

@mcp.tool()
async def create_vfx(ctx:Context, description:str, style:str="custom", detail:str="Very High", format:str="glb")->dict:
 """Create a custom, layered VFX asset from a natural-language art direction brief. Supports prompt-adaptive families including fire, ice, shadow, poison, water, holy, cosmic and lightning, plus mixed concepts. Returns a real Blender build job; poll get_build_status, then preview_vfx and export_vfx_to_roblox. Geometry-based VFX is supported now; native live ParticleEmitter/Beam/Trail simulation is a separate Roblox runtime layer and is not falsely represented as baked Blender particles."""
 if detail not in ("High","Very High","Mobile Optimized"):raise ValueError("Unsupported detail level")
 if format not in ("fbx","glb","blend"):raise ValueError("Format must be fbx, glb or blend")
 prompt=_vfx_prompt(description,style)
 return await asyncio.to_thread(api,"POST","/api/jobs",{"prompt":prompt,"detail":detail,"format":format},session_owner(ctx))

@mcp.tool()
async def combine_vfx(ctx:Context, description:str, components:list[str], detail:str="Very High", format:str="glb")->dict:
 """Create one composite VFX asset from multiple named visual layers, such as dark aura + violet lightning + ground sigil + shockwave. Components are descriptive layers in a single editable Blender build."""
 if not isinstance(components,list) or not 1<=len(components)<=12:raise ValueError("Provide 1-12 VFX components")
 clean=[str(x).strip()[:180] for x in components if str(x).strip()]
 if not clean:raise ValueError("At least one VFX component is required")
 brief=str(description).strip()+"\nRequired VFX layers:\n"+"\n".join("- "+x for x in clean)
 return await create_vfx(ctx,brief,"composite",detail,format)

@mcp.tool()
async def revise_vfx(ctx:Context, job_id:str, change_request:str, detail:str="Very High", format:str="glb")->dict:
 """Create a new preserved-original revision of an existing VFX build, changing only the requested visual layers, colors, shapes, density or composition."""
 return await revise_roblox_asset(ctx,job_id,change_request,detail,format)

@mcp.tool()
async def animate_vfx(ctx:Context, job_id:str, description:str, animation_name:str="Monsteria_VFX_Custom", format:str="glb")->dict:
 """Create a custom animation revision for a VFX asset. Describe timing and motion for each named component, for example pulsing core, expanding shockwave, rotating rings, rising sparks and fading tendrils. For exact frame-by-frame motion use author_keyframe_animation."""
 return await create_custom_animation(ctx,job_id,description,animation_name,format)

@mcp.tool()
async def preview_vfx(ctx:Context, job_id:str)->dict:
 """Inspect VFX build status and, when completed, return its actual Blender mesh/component inspection so the VFX can be reviewed before export."""
 status=await get_build_status(ctx,job_id)
 if status.get("status")!="completed":return {"status":status.get("status"),"build":status,"message":"VFX is not ready for inspection yet; poll this tool again."}
 inspection=await inspect_creature_asset(ctx,job_id)
 return {"status":"completed","build":status,"vfx_inspection":inspection}

@mcp.tool()
async def export_vfx_to_roblox(ctx:Context, job_id:str)->dict:
 """Return the completed VFX asset and Roblox package download links. The package includes the geometry/mesh manifest and effects configuration when generated. Roblox-native ParticleEmitter, Beam and Trail runtime behavior still needs to be authored or imported in the Roblox bridge; this export does not claim unsupported runtime particle simulation."""
 status=await get_build_status(ctx,job_id)
 if status.get("status")!="completed":return {"ready":False,"status":status.get("status"),"build":status,"message":"Wait for the VFX build to complete, then call export_vfx_to_roblox again."}
 return await get_asset_download_info(ctx,job_id)
