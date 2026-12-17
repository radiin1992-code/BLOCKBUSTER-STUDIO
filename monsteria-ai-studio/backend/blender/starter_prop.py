import bpy, sys, argparse, os, math, re, random
from mathutils import Vector

parser=argparse.ArgumentParser()
parser.add_argument("--output",required=True)
parser.add_argument("--format",default="fbx")
parser.add_argument("--prompt",default="fantasy prop")
parser.add_argument("--detail",default="High")
parser.add_argument("--plan",default="")
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
p=args.prompt.lower()
random.seed(23)
bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
def mat(name,color,rough=.35,metal=0,alpha=1):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,alpha);m.use_nodes=True
 bs=m.node_tree.nodes.get("Principled BSDF")
 bs.inputs["Base Color"].default_value=(*color,alpha);bs.inputs["Roughness"].default_value=rough;bs.inputs["Metallic"].default_value=metal
 if alpha<1:
  bs.inputs["Alpha"].default_value=alpha
  if hasattr(m,"surface_render_method"):m.surface_render_method="DITHERED"
 return m
def pick_color():
 palette={"crimson":(.48,.018,.035),"red":(.65,.055,.035),"blue":(.035,.18,.65),"purple":(.3,.07,.58),"violet":(.38,.08,.62),"pink":(.8,.16,.38),"yellow":(.85,.62,.04),"gold":(.8,.48,.08),"white":(.82,.86,.78),"black":(.018,.025,.02),"orange":(.9,.24,.025),"cyan":(.015,.62,.62),"jade":(.08,.38,.2),"green":(.18,.42,.1),"silver":(.48,.55,.58),"brown":(.22,.09,.035)}
 for k,v in palette.items():
  if k in p:return v
 return (.22,.32,.48)
base=pick_color()
accent=(.8,.48,.08) if "gold" in p or "royal" in p else (.48,.55,.58) if "silver" in p or "steel" in p else (.025,.025,.035)
wood=mat("Craft | Wood",(.20,.075,.028),.62)
main=mat("Primary | "+(" ".join(p.split()[:3])),base,.28,.16)
trim=mat("Trim | Forged metal",accent,.22,.72)
dark=mat("Dark | Recess",(.025,.03,.045),.42,.25)
glow=mat("Gem | Enchanted",(.015,.62,.72),.16,.22)
glass=mat("Glass | Translucent",(.35,.75,.9),.12,.08,.38)
def finish(o,name,material,bevel=0):
 o.name=name
 if material:o.data.materials.append(material)
 if o.type=="MESH":
  for f in o.data.polygons:f.use_smooth=True
  if bevel:
   mod=o.modifiers.new("Crafted edge bevel","BEVEL");mod.width=bevel;mod.segments=3
   o.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
 return o
def cube(n,loc,scale,ma,bevel=.04,rot=None):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.dimensions=scale
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 if rot:o.rotation_euler=rot
 return finish(o,n,ma,bevel)
def uv(n,loc,scale,ma):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=32 if args.detail=="Very High" else 20,ring_count=20,location=loc);o=bpy.context.object;o.scale=scale
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 return finish(o,n,ma)
def cyl(n,loc,r,depth,ma,vertices=32,rot=None):
 bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=depth,location=loc);o=bpy.context.object
 if rot:o.rotation_euler=rot
 return finish(o,n,ma,.025)
def cone(n,loc,r1,r2,depth,ma,rot=None):
 bpy.ops.mesh.primitive_cone_add(vertices=24,radius1=r1,radius2=r2,depth=depth,location=loc);o=bpy.context.object
 if rot:o.rotation_euler=rot
 return finish(o,n,ma,.02)
def rod(n,a,b,r,ma):
 d=Vector(b)-Vector(a);o=cyl(n,(Vector(a)+Vector(b))/2,r,d.length,ma,20);o.rotation_mode="QUATERNION";o.rotation_quaternion=d.to_track_quat("Z","Y");return o
def torus(n,loc,major,minor,ma,rot=None):
 bpy.ops.mesh.primitive_torus_add(major_radius=major,minor_radius=minor,major_segments=48,minor_segments=12,location=loc);o=bpy.context.object
 if rot:o.rotation_euler=rot
 return finish(o,n,ma)
def wedge(n,loc,scale,ma,rot=None):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.dimensions=scale
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 if rot:o.rotation_euler=rot
 return finish(o,n,ma,.025)
def gem(n,loc,size,ma=glow):
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=size,location=loc);return finish(bpy.context.object,n,ma,.01)
def make_sword(axe=False):
 cube("Pommel",(0,-1.02,0),(.32,.3,.32),trim,.1)
 cyl("Grip core",(0,-.55,0),.105,.78,wood,24)
 for y in [-.84,-.64,-.44,-.24]:torus("Grip binding",(0,y,0),.11,.025,trim, (math.pi/2,0,0))
 if axe:
  cube("Weapon head socket",(0,.05,0),(.35,.42,.38),trim,.07)
  for s in [-1,1]:
   # Swept axe blades assembled from beveled tapered segments.
   uv("Axe blade root",(s*.28,.14,0),(.25,.34,.12),main)
   cone("Axe blade",(s*.58,.18,0),.32,.025,.82,main,(0,s*-.35,math.pi/2))
   rod("Axe cutting edge",(s*.55,-.20,.015),(s*.82,.42,.015),.025,trim)
 else:
  cube("Crossguard",(0,-.02,0),(1.05,.14,.22),trim,.07)
  uv("Guard end L",(-.52,-.02,0),(.1,.13,.13),trim);uv("Guard end R",(.52,-.02,0),(.1,.13,.13),trim)
  blade=cube("Blade",(0,.91,0),(.38,1.9,.105),main,.045)
  cone("Blade tip",(0,1.96,0),.19,0,.42,main,(math.pi/2,0,0))
  cube("Blade fuller",(0,.92,.058),(.055,1.48,.012),trim,.008)
  for s in [-1,1]:
   for y in [.35,.72,1.09,1.46]:gem("Blade rune",(s*.105,y,.065),.035,glow)
def make_staff():
 cyl("Staff shaft",(0,0,0),.105,3.4,wood,24)
 for y in [-1.25,-.8,.8,1.25]:torus("Staff metal ring",(0,y,0),.115,.035,trim,(math.pi/2,0,0))
 torus("Orb cradle",(0,1.72,0),.42,.07,trim)
 gem("Staff core",(0,2.0,0),.34)
 for s in [-1,1]:
  rod("Cradle prong",(s*.3,1.62,0),(s*.2,2.15,0),.045,trim)
def make_shield():
 uv("Shield body",(0,0,0),(1.12,1.38,.22),main)
 uv("Shield raised boss",(0,.12,.205),(.34,.38,.12),trim)
 torus("Shield rim",(0,0,.04),.91,.055,trim)
 gem("Shield crest",(0,.15,.33),.19,glow)
 for y in [-.72,.72]:
  for x in [-.55,.55]:gem("Shield rivet",(x,y,.17),.055,trim)
 cube("Rear grip",(0,0,-.22),(.62,.16,.16),wood,.06)
def make_chest():
 cube("Chest lower body",(0,0,0),(2.0,1.25,1.15),wood,.12)
 cube("Chest front plate",(0,.635,.05),(1.75,.055,.86),main,.035)
 # Curved lid approximation with layered top and side panels.
 cube("Chest lid",(0,-.02,.68),(2.02,1.3,.28),wood,.12)
 cube("Chest lid crown",(0,-.02,.84),(1.88,1.12,.12),main,.045)
 for x in [-.72,0,.72]:
  cube("Chest vertical band",(x,.67,.05),(.12,.06,1.02),trim,.025)
  cube("Chest top band",(x,-.02,.92),(.12,1.22,.05),trim,.02)
 cube("Chest lock plate",(0,.72,.08),(.38,.08,.45),trim,.045)
 uv("Lock jewel",(0,.78,.1),(.1,.055,.12),glow)
 for x in [-.72,.72]:
  for z in [-.38,.43]:uv("Chest rivet",(x,.71,z),(.055,.035,.055),trim)
 for x in [-.68,.68]:cube("Chest hinge",(x,-.68,.58),(.22,.1,.22),trim,.025)
def make_crown():
 cyl("Crown band",(0,0,0),.78,.28,trim,48)
 torus("Crown lower rim",(0,0,-.11),.78,.055,main)
 torus("Crown upper rim",(0,0,.12),.78,.05,trim)
 for i in range(9):
  a=i*math.tau/9
  x,z=math.cos(a)*.7,math.sin(a)*.7
  cone("Crown point",(x,0.12,z),.14,.015,.55,main,(0,0,-a))
  gem("Crown jewel",(x*1.04,.02,z*1.04),.075,glow)
 gem("Crown centerpiece",(0,.17,.79),.18)
def make_helmet():
 uv("Helmet shell",(0,0,.2),(1,.85,.85),main)
 cube("Helmet brow",(0,.68,.18),(1.75,.16,.22),trim,.07)
 cube("Helmet visor",(0,.72,-.12),(1.18,.08,.25),dark,.03)
 for s in [-1,1]:
  uv("Helmet cheek guard",(s*.77,.36,-.28),(.24,.42,.48),trim)
  cone("Helmet horn",(s*.72,-.02,.65),.23,.015,.9,main,(0,0,s*.55))
 for x in [-.55,-.28,0,.28,.55]:rod("Helmet crest",(x,-.08,.82),(x*.8,-.12,1.05),.035,trim)
def make_house():
 cube("Foundation",(0,0,-.1),(4.5,3.5,.35),trim,.08)
 cube("House walls",(0,0,1.25),(4.0,3.0,2.5),main,.04)
 cube("Front door",(0,1.53,.82),(.85,.08,1.65),wood,.04)
 uv("Door knob",(.3,1.62,.82),(.07,.04,.07),trim)
 for x in [-1.25,1.25]:
  cube("Window frame",(x,1.55,1.65),(.78,.1,.78),trim,.035)
  cube("Window glass",(x,1.61,1.65),(.62,.04,.62),glass,.02)
  cube("Window crossbar",(x,1.64,1.65),(.045,.03,.62),trim,.01)
 # Gabled roof using two broad sloped panels.
 cube("Roof left",(-.95,0,2.72),(2.35,3.45,.2),trim,.05,(0,-.52,0))
 cube("Roof right",(.95,0,2.72),(2.35,3.45,.2),trim,.05,(0,.52,0))
 rod("Roof ridge",(0,-1.75,3.18),(0,1.75,3.18),.11,main)
def make_tree():
 cyl("Tree trunk",(0,0,1.3),.25,2.6,wood,20)
 for s in [-1,1]:
  rod("Tree branch",(0,0,1.5),(s*.62,0,2.2),.12,wood)
 for i,(loc,scale) in enumerate([((0,0,2.65),(.95,.9,.95)),((-.55,.08,2.35),(.68,.65,.7)),((.55,-.08,2.38),(.7,.68,.72)),((0,0,3.35),(.65,.62,.68))]):
  uv("Foliage cluster "+str(i),loc,scale,main if i%2==0 else trim)
 for i in range(12):
  a=i*math.tau/12;gem("Leaf detail",(math.cos(a)*.65,math.sin(a)*.58,2.65+(i%3)*.18),.12,main)
def make_furniture(chair=False):
 cube("Furniture top",(0,0,.95),(2.0,1.35,.18),wood,.08)
 for x in [-.82,.82]:
  for y in [-.5,.5]:cube("Furniture leg",(x,y,.43),(.16,.16,.9),trim,.04)
 if chair:
  cube("Chair seat",(0,-.45,.78),(1.35,.8,.15),wood,.06)
  cube("Chair back",(0,-.98,1.4),(1.35,.16,1.25),wood,.06)
  for x in [-.55,.55]:rod("Chair back spindle",(x,-.98,.85),(x,-.98,1.95),.055,trim)
def make_vehicle():
 cube("Vehicle chassis",(0,0,.55),(3.2,1.5,.48),trim,.15)
 cube("Vehicle body",(0,0,.95),(2.8,1.4,.62),main,.18)
 cube("Cabin",(0,-.12,1.48),(1.55,1.15,.62),glass,.14)
 for s in [-1,1]:
  for y in [-.82,.82]:
   cyl("Wheel",(s*1.48,y,.45),.43,.22,dark,32,(0,math.pi/2,0))
   cyl("Wheel hub",(s*1.61,y,.45),.19,.04,trim,24,(0,math.pi/2,0))
 for x in [-.82,.82]:
  cube("Headlight",(x,.72,.92),(.34,.08,.2),glow,.04)
def make_potion():
 cyl("Bottle neck",(0,0,.82),.24,.42,glass,32)
 uv("Bottle body",(0,0,.12),(.58,.58,.72),glass)
 uv("Potion liquid",(0,0,-.04),(.49,.49,.48),glow)
 cyl("Bottle cork",(0,0,1.16),.2,.25,wood,24)
 torus("Bottle neck collar",(0,0,.62),.24,.04,trim)
 gem("Bottle seal",(0,.22,.25),.11,trim)
def make_generic():
 # Rich modular hard-surface/object starter with a clear silhouette and editable named components.
 cube("Main body",(0,0,0),(1.5,1.5,1.5),main,.18)
 for s in [-1,1]:
  cube("Side panel",(s*.82,0,0),(.18,1.12,1.15),trim,.05)
  for y in [-.35,0,.35]:gem("Panel fastener",(s*.93,y,.25),.055,glow)
 cube("Top detail",(0,0,.82),(.85,.85,.16),trim,.04)
 gem("Signature centerpiece",(0,.1,.95),.22,glow)
 for i in range(4):
  rod("Decorative rib",(-.45+i*.3,-.78,-.45),(-.45+i*.3,-.78,.45),.025,trim)
# Choose an actual object family from the brief.
if any(k in p for k in ["sword","blade","katana","dagger"]):make_sword(False);category="Sword"
elif any(k in p for k in ["axe","hatchet"]):make_sword(True);category="Axe"
elif any(k in p for k in ["staff","wand","magic rod"]):make_staff();category="Staff"
elif any(k in p for k in ["shield","buckler"]):make_shield();category="Shield"
elif any(k in p for k in ["chest","treasure box","crate"]):make_chest();category="Treasure Chest"
elif any(k in p for k in ["crown","tiara"]):make_crown();category="Crown"
elif any(k in p for k in ["helmet","helm","mask"]):make_helmet();category="Helmet"
elif any(k in p for k in ["house","cottage","building","shop"]):make_house();category="Building"
elif any(k in p for k in ["tree","oak","pine","palm"]):make_tree();category="Tree"
elif any(k in p for k in ["chair","table","throne","furniture","desk"]):make_furniture(any(k in p for k in ["chair","throne"]));category="Furniture"
elif any(k in p for k in ["car","vehicle","cart","truck"]):make_vehicle();category="Vehicle"
elif any(k in p for k in ["potion","bottle","flask"]):make_potion();category="Potion"
else:make_generic();category="Modular Prop"
# Add optional request-driven ornaments without changing the base silhouette.
if any(k in p for k in ["spike","spiked","thorns"]):
 for s in [-1,1]:
  for i in range(3):cone("Additional spike",(s*.9,-.35+i*.35,.58),.12,.01,.5,trim,(0,s*-.45,0))
if any(k in p for k in ["glowing","magic","enchanted","rune"]):
 for i in range(8):
  a=i*math.tau/8;gem("Floating magic rune",(math.cos(a)*1.12,math.sin(a)*.75,.6),.065,glow)
# Keep a named root collection-like model via a parent empty.
root=bpy.data.objects.new("Monsteria_"+category.replace(" ","_"),None);bpy.context.collection.objects.link(root)
for o in list(bpy.context.scene.objects):
 if o!=root and o.type in {"MESH","EMPTY"}:o.parent=root
root["monsteria_category"]=category;root["source_prompt"]=args.prompt
bpy.ops.object.camera_add(location=(4.8,5.8,3.5));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,.6))-cam.location).to_track_quat("-Z","Y").to_euler()
bpy.context.scene.camera=cam
bpy.ops.object.light_add(type="AREA",location=(3,4,6));bpy.context.object.data.energy=900
bpy.ops.object.light_add(type="AREA",location=(-4,-2,3));bpy.context.object.data.energy=500
scene=bpy.context.scene
scene.render.engine="BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in {x.identifier for x in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items} else "BLENDER_EEVEE"
os.makedirs(os.path.dirname(os.path.abspath(args.output)),exist_ok=True)
meshes=[o for o in scene.objects if o.type=="MESH"]
bpy.ops.object.select_all(action="DESELECT")
for o in meshes+[root]:o.select_set(True)
bpy.context.view_layer.objects.active=root
if args.format=="blend":result=bpy.ops.wm.save_as_mainfile(filepath=args.output)
elif args.format=="fbx":
 opts={"filepath":args.output,"use_selection":True,"object_types":{"MESH","EMPTY"},"mesh_smooth_type":"FACE","apply_unit_scale":True}
 props={x.identifier for x in bpy.ops.export_scene.fbx.get_rna_type().properties};result=bpy.ops.export_scene.fbx(**{k:v for k,v in opts.items() if k in props})
elif args.format=="glb":
 opts={"filepath":args.output,"export_format":"GLB","use_selection":True}
 props={x.identifier for x in bpy.ops.export_scene.gltf.get_rna_type().properties};result=bpy.ops.export_scene.gltf(**{k:v for k,v in opts.items() if k in props})
else:raise ValueError("Unsupported format")
if "FINISHED" not in result:raise RuntimeError("Blender export failed: "+str(result))
print("MONSTERIA_PROP_EXPORT_OK",category,"meshes",len(meshes),"path",args.output)
