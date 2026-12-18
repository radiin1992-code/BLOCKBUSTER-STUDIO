import bpy, sys, argparse, os, math, re, random
from mathutils import Vector
from array import array
from pathlib import Path

parser=argparse.ArgumentParser()
parser.add_argument("--output",required=True)
parser.add_argument("--format",default="fbx")
parser.add_argument("--prompt",default="fantasy prop")
parser.add_argument("--detail",default="High")
parser.add_argument("--plan",default="")
parser.add_argument("--source-blend",default="")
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
def make_fountain():
 cyl("Fountain foundation",(0,0,.12),1.25,.24,trim,64)
 cyl("Fountain basin",(0,0,.32),1.12,.28,main,64)
 torus("Basin carved rim",(0,0,.48),1.05,.075,trim)
 cyl("Central pedestal",(0,0,.94),.25,.95,trim,32)
 cyl("Upper bowl",(0,0,1.48),.72,.16,main,48)
 torus("Upper bowl rim",(0,0,1.58),.7,.055,trim)
 uv("Water surface",(0,0,1.57),(.62,.62,.045),glow)
 for i in range(8):
  a=i*math.tau/8
  x,y=math.cos(a),math.sin(a)
  rod("Water jet",(x*.18,y*.18,1.62),(x*.52,y*.52,2.08+(i%2)*.12),.025,glow)
  uv("Water droplet",(x*.52,y*.52,2.08+(i%2)*.12),(.055,.055,.09),glass)
  gem("Basin ornament",(x*.92,y*.92,.5),.07,trim)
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
 # Detailed, editable sports-car assembly: body panels, glass, interior, lights, trim and four independent wheels.
 rubber=mat("Tire | Rubber",(.018,.022,.028),.88)
 tire_side=mat("Tire sidewall",(.035,.04,.045),.76)
 interior=mat("Cabin | Leather",(.055,.065,.078),.68)
 seat_trim=mat("Seat stitching",(.28,.22,.16),.5)
 chrome=mat("Chrome | Polished alloy",(.62,.69,.76),.18,.88)
 rim_dark=mat("Wheel | Graphite",(.055,.07,.085),.24,.82)
 lens=mat("Headlamp | LED",(.78,.9,1.0),.12,.1)
 red_lens=mat("Tail lamp | Ruby",(.65,.012,.02),.18,.08)
 signal=mat("Signal | Amber",(.95,.3,.025),.2,.05)
 window=mat("Glass | Smoked blue",(.025,.075,.105),.12,.25,.48)
 paint=main
 # Underbody and sculpted lower body.
 cube("Chassis | Structural floor",(0,0,.59),(1.88,4.25,.34),dark,.13)
 cube("Undertray | Front splitter",(0,1.98,.43),(2.02,.42,.12),rim_dark,.035)
 cube("Undertray | Rear diffuser",(0,-1.98,.43),(1.98,.42,.14),rim_dark,.035)
 cube("Body | Main monocoque",(0,0,.91),(1.94,4.12,.64),paint,.28)
 cube("Hood | Sculpted bonnet",(0,1.38,1.2),(1.78,1.15,.22),paint,.14)
 cube("Front bumper | Fascia",(0,2.02,.83),(1.96,.28,.42),paint,.12)
 cube("Rear bumper | Fascia",(0,-2.02,.83),(1.96,.28,.42),paint,.12)
 cube("Front splitter | Carbon",(0,2.13,.56),(2.04,.38,.075),rim_dark,.025)
 cube("Rear diffuser | Carbon",(0,-2.12,.54),(1.9,.34,.09),rim_dark,.025)
 # Wheel arches, tires, alloy rims, brake rotors and calipers.
 for side in [-1,1]:
  for axle,y in enumerate([1.32,-1.32]):
   x=side*1.0;z=.57
   cyl("Wheel %s | Performance tire"%(("L" if side<0 else "R")+str(axle)),(x,y,z),.48,.28,rubber,48,(0,math.pi/2,0))
   torus("Wheel %s %s | Sidewall ring"%(side,y),(x+side*.145,y,z),.375,.045,tire_side,(0,math.pi/2,0))
   cyl("Wheel %s %s | Inner barrel"%(side,y),(x+side*.155,y,z),.34,.045,rim_dark,48,(0,math.pi/2,0))
   cyl("Wheel %s %s | Alloy face"%(side,y),(x+side*.185,y,z),.285,.035,chrome,48,(0,math.pi/2,0))
   cyl("Wheel %s %s | Hub"%(side,y),(x+side*.21,y,z),.105,.055,rim_dark,32,(0,math.pi/2,0))
   torus("Wheel %s %s | Outer rim lip"%(side,y),(x+side*.208,y,z),.29,.025,chrome,(0,math.pi/2,0))
   for spoke in range(10):
    ang=spoke*math.tau/10
    yy=y+math.cos(ang)*.19;zz=z+math.sin(ang)*.19
    rod("Wheel %s %s | Forged spoke"%(side,y),(x+side*.212,y,z),(x+side*.212,yy,zz),.022,chrome)
   cyl("Brake rotor | %s %s"%(side,y),(x+side*.13,y,z),.245,.025,chrome,40,(0,math.pi/2,0))
   cube("Brake caliper | %s %s"%(side,y),(x+side*.16,y+.14,z),(.075,.12,.27),red_lens,.035)
   for tread in range(16):
    ang=tread*math.tau/16
    yy=y+math.cos(ang)*.47;zz=z+math.sin(ang)*.47
    rod("Tire tread | %s %s"%(side,y),(x-side*.12,yy,zz),(x+side*.12,yy,zz),.014,tire_side)
   # Arch lips and side skirts.
   torus("Wheel arch trim | %s %s"%(side,y),(x-side*.01,y,z),.53,.045,paint,(0,math.pi/2,0))
  cube("Side skirt | Carbon",(side*1.0,0,.55),(.12,2.15,.14),rim_dark,.045)
  cube("Door panel | Lower",(side*.985,-.05,.94),(.085,1.55,.38),paint,.07)
  cube("Door handle | Chrome",(side*1.04,-.05,1.16),(.035,.24,.045),chrome,.018)
  cube("Mirror mount",(side*.93,.68,1.63),(.12,.22,.1),rim_dark,.035)
  uv("Side mirror housing",(side*1.02,.72,1.69),(.18,.28,.11),paint)
  cube("Side mirror glass",(side*1.17,.72,1.69),(.025,.19,.075),chrome,.025)
  # Side windows and pillars.
  cube("Side window | Front",(side*.79,.42,1.66),(.035,.82,.52),window,.055,(.12,0,0))
  cube("Side window | Rear",(side*.79,-.56,1.66),(.035,.72,.52),window,.055,(-.1,0,0))
  rod("A pillar",(side*.78,.93,1.25),(side*.78,.57,1.98),.055,paint)
  rod("B pillar",(side*.79,-.02,1.25),(side*.79,-.02,1.98),.06,rim_dark)
  rod("C pillar",(side*.78,-.98,1.25),(side*.78,-.65,1.98),.055,paint)
 # Roof, windshield, rear glass and interior cabin.
 cube("Roof | Panoramic panel",(0,-.05,2.03),(1.53,1.5,.16),paint,.12)
 cube("Windshield | Front",(0,.69,1.68),(1.48,.045,.58),window,.045,(.27,0,0))
 cube("Rear glass",(0,-.78,1.68),(1.43,.04,.55),window,.045,(-.27,0,0))
 cube("Dashboard",(0,.65,1.28),(1.42,.34,.22),interior,.08)
 cube("Center console",(0,.05,1.15),(.42,1.05,.16),interior,.06)
 cube("Instrument display",(0,.84,1.43),(.65,.035,.16),dark,.025)
 cube("Digital screen",(0,.86,1.44),(.48,.015,.11),glow,.018)
 for side in [-1,1]:
  x=side*.48
  cube("Front seat | Cushion",(x,.05,1.24),(.64,.72,.22),interior,.11)
  cube("Front seat | Backrest",(x,-.22,1.62),(.64,.22,.78),interior,.12,(-.12,0,0))
  cube("Seat headrest",(x,-.25,2.02),(.38,.2,.24),interior,.09)
  for seam in [-1,1]:
   rod("Seat stitching",(x+seam*.22,-.34,1.4),(x+seam*.22,-.34,1.85),.009,seat_trim)
  cube("Door interior trim",(side*.86,-.1,1.18),(.06,1.35,.32),interior,.06)
 # Steering wheel and gear selector.
 torus("Steering wheel",( -.48,.66,1.48),.22,.035,interior,(math.pi/2,0,0))
 rod("Steering column",(-.48,.65,1.44),(-.48,.3,1.28),.045,chrome)
 cube("Gear selector",(0,.08,1.31),(.1,.14,.24),chrome,.035)
 # Front lighting and grille.
 for side in [-1,1]:
  x=side*.67
  uv("Headlamp | Main projector",(x,2.13,1.13),(.36,.055,.13),lens)
  uv("Headlamp | Inner LED",(x,2.17,1.13),(.2,.025,.045),chrome)
  cube("Front intake",(x,2.16,.78),(.48,.045,.18),dark,.035)
  for fin in range(4):
   cube("Front grille fin",(x,2.19,.72+fin*.035),(.42,.025,.012),chrome,.005)
  uv("Tail lamp | Red LED",(x,-2.15,1.08),(.34,.055,.1),red_lens)
  uv("Tail lamp | Indicator",(x,-2.16,.94),(.12,.035,.055),signal)
  cyl("Exhaust tip",(x*.82,-2.16,.53),.09,.22,chrome,24,(math.pi/2,0,0))
 # Hood vents, badges, wipers, rear wing and body details.
 for side in [-1,1]:
  cube("Hood vent",(side*.52,1.38,1.325),(.18,.58,.025),rim_dark,.025)
  for fin in range(4):
   cube("Hood vent slat",(side*.52,1.38,.0+1.35+fin*.018),(.15,.48,.012),chrome,.006)
  rod("Windshield wiper",(side*.45,.87,1.4),(side*.05,.92,1.42),.018,rim_dark)
 cube("Front badge",(0,2.17,1.02),(.18,.025,.12),chrome,.025)
 cube("Rear badge",(0,-2.17,1.12),(.2,.025,.08),chrome,.02)
 cube("Rear wing | Blade",(0,-1.86,1.74),(1.85,.32,.09),rim_dark,.04)
 for side in [-1,1]:
  rod("Rear wing support",(side*.58,-1.83,1.35),(side*.58,-1.83,1.72),.045,chrome)
 for y in [-.9,-.45,0,.45,.9]:
  cube("Roof seam",(0,y,2.115),(1.2,.012,.008),chrome,.003)
def make_terrain():
 # Natural sculpted landscape tile with elevation bands, rock outcrops, trees and ground cover.
 grass_mat=mat("Terrain | Meadow grass",(.12,.27,.075),.94)
 dark_grass=mat("Terrain | Deep grass",(.055,.16,.045),.98)
 soil_mat=mat("Terrain | Exposed soil",(.25,.13,.065),.96)
 stone_mat=mat("Terrain | Rock",(.25,.28,.29),.82)
 snow_mat=mat("Terrain | Pale summit",(.72,.76,.74),.88)
 verts=[];faces=[];rows=54;cols=54;size=22.0
 for iy in range(rows):
  y=(iy/(rows-1)-.5)*size
  for ix in range(cols):
   x=(ix/(cols-1)-.5)*size
   broad=1.1*math.sin(x*.31)*math.cos(y*.24)+.62*math.sin((x+y)*.43)
   ridge=max(0,math.sin(x*.17+y*.11))**3*.9
   fine=.16*math.sin(x*1.1)*math.cos(y*.92)+.08*math.sin(x*2.7+y*1.9)
   z=broad+ridge+fine
   verts.append((x,y,z))
 for iy in range(rows-1):
  for ix in range(cols-1):
   a=iy*cols+ix;b=a+1;d=(iy+1)*cols+ix;cc=d+1
   faces.append((a,b,cc,d))
 mesh=bpy.data.meshes.new("Landscape | Sculpted terrain grid");mesh.from_pydata(verts,[],faces);mesh.materials.clear()
 for ma in [grass_mat,dark_grass,soil_mat,stone_mat,snow_mat]:mesh.materials.append(ma)
 ground=bpy.data.objects.new("Terrain | Sculpted meadow and hills",mesh);bpy.context.collection.objects.link(ground)
 for poly in mesh.polygons:
  z=sum(verts[i][2] for i in poly.vertices)/len(poly.vertices)
  poly.material_index=4 if z>1.45 else 3 if z>.95 else 2 if z<-.55 else 1 if z<-.05 else 0
  poly.use_smooth=True
 solid=ground.modifiers.new("Terrain edge thickness","SOLIDIFY");solid.thickness=.18
 # Scatter natural trees with varied scale and orientation.
 for index,(x,y) in enumerate([(-8,-6),(-5,-8),(-1,-7),(4,-8),(8,-5),(-8,1),(-5,5),(0,7),(5,5),(8,1),(-2,2),(3,-2)]):
  before=set(bpy.context.scene.objects);make_tree();created=list(set(bpy.context.scene.objects)-before)
  scale=random.uniform(.72,1.35)
  for obj in created:
   obj.location.x+=x;obj.location.y+=y;obj.location.z+=max(0,1.1*math.sin(x*.31)*math.cos(y*.24))*.35
   obj.scale*=scale
 # Weathered rock formations and scattered boulders.
 for index in range(28):
  x=random.uniform(-10,10);y=random.uniform(-10,10)
  bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1,location=(x,y,.15))
  rock=bpy.context.object;rock.name="Terrain | Weathered boulder %02d"%index
  rock.scale=(random.uniform(.22,.75),random.uniform(.25,.9),random.uniform(.18,.62))
  bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
  finish(rock,rock.name,stone_mat,.035)
 # Clumps of varied ground cover, not a repetitive carpet.
 for index in range(85):
  x=random.uniform(-10.2,10.2);y=random.uniform(-10.2,10.2)
  z=1.1*math.sin(x*.31)*math.cos(y*.24)+.62*math.sin((x+y)*.43)
  for blade in range(3):
   a=blade*math.tau/3+random.random()*.4
   bpy.ops.mesh.primitive_cone_add(vertices=5,radius1=.045,radius2=.006,depth=random.uniform(.18,.42),location=(x+math.cos(a)*.09,y+math.sin(a)*.09,z+.12))
   blade_obj=bpy.context.object;blade_obj.name="Terrain | Grass blade"
   blade_obj.rotation_euler[1]=random.uniform(-.25,.25);blade_obj.rotation_euler[0]=random.uniform(-.25,.25)
   finish(blade_obj,blade_obj.name,dark_grass if blade%2 else grass_mat)
 # A winding trail of compact soil stones creates a readable traversable route.
 for index in range(24):
  y=-10+index*.85;x=1.5*math.sin(index*.24)
  bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1,location=(x,y,.04))
  stone=bpy.context.object;stone.name="Terrain | Path pebble"
  stone.scale=(random.uniform(.28,.55),random.uniform(.22,.42),.07)
  bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
  finish(stone,stone.name,soil_mat)

def make_power_effect():
 # Prompt-adaptive layered VFX assembly. All generated components remain editable Blender geometry.
 families={
  "fire":((1.0,.16,.025),(.95,.48,.035),(.16,.018,.006),(1.0,.82,.35)),
  "ice":((.12,.72,1.0),(.28,.92,1.0),(.018,.09,.22),(.82,.98,1.0)),
  "shadow":((.22,.08,.48),(.055,.025,.16),(.008,.006,.025),(.58,.28,.95)),
  "poison":((.25,.95,.12),(.08,.48,.035),(.012,.065,.008),(.72,1.0,.35)),
  "water":((.025,.42,1.0),(.08,.82,1.0),(.008,.045,.18),(.65,.94,1.0)),
  "holy":((1.0,.72,.12),(.95,.92,.55),(.12,.065,.008),(1.0,.98,.78)),
  "cosmic":((.42,.16,1.0),(.08,.55,.95),(.025,.008,.12),(.9,.65,1.0)),
  "lightning":((.12,.48,1.0),(.55,.82,1.0),(.008,.025,.12),(1.0,1.0,.82)),
 }
 family=next((k for k in families if k in p), "cosmic" if any(k in p for k in ("bankai","arcane","magic","aura")) else "lightning")
 primary,secondary,deep,hot=families[family]
 pwr=mat("VFX | "+family.title()+" core",primary,.12,.15)
 rim=mat("VFX | "+family.title()+" shell",secondary,.18,.25,.42)
 dark_vfx=mat("VFX | Deep contrast",deep,.35,.35)
 white_vfx=mat("VFX | Hot highlights",hot,.12,.1)
 for material,color,strength in ((pwr,primary,4.0),(rim,secondary,2.4),(white_vfx,hot,5.0)):
  bs=material.node_tree.nodes.get("Principled BSDF")
  if bs:
   if "Emission Color" in bs.inputs:bs.inputs["Emission Color"].default_value=(*color,1)
   if "Emission Strength" in bs.inputs:bs.inputs["Emission Strength"].default_value=strength
 core=uv("VFX | Central energy core",(0,0,1.35),(.55,.55,.72),pwr)
 uv("VFX | Inner light nucleus",(0,0,1.35),(.28,.28,.4),white_vfx)
 for radius,z,minor,material in [(1.0,.38,.055,trim),(1.35,.72,.035,pwr),(1.72,1.15,.028,rim),(1.15,1.95,.04,white_vfx)]:
  torus("VFX | Rotating energy ring",(0,0,z),radius,minor,material,(math.pi/2,0,0))
 # Orbiting energy nodes and tapered pillars.
 for i in range(12):
  a=i*math.tau/12
  radius=1.48 if i%2 else 1.08
  x=math.cos(a)*radius;y=math.sin(a)*radius
  gem("VFX | Orbiting energy node",(x,y,1.15+(i%3)*.18),.095 if i%2 else .13,pwr if i%3 else white_vfx)
  if i%2==0:
   cone("VFX | Floating energy shard",(x*1.12,y*1.12,1.15),.13,.008,.62,trim,(0.18*math.sin(a),0.18*math.cos(a),-a))
 # Helical arc segments create a true volumetric swirl around the core.
 for strand in range(3):
  previous=None
  for step in range(18):
   t=step/17*math.tau*1.45+strand*math.tau/3
   radius=.78+.22*math.sin(t*1.4)
   point=(math.cos(t)*radius,math.sin(t)*radius,.55+step/17*1.65)
   if previous:rod("VFX | Helical energy filament",previous,point,.025 if strand==0 else .016,pwr if strand!=1 else white_vfx)
   previous=point
 # Ground sigil and radial runic markers.
 torus("VFX | Ground sigil outer",(0,0,.08),2.05,.035,trim)
 torus("VFX | Ground sigil inner",(0,0,.1),1.78,.018,white_vfx)
 for i in range(24):
  a=i*math.tau/24
  x=math.cos(a)*1.92;y=math.sin(a)*1.92
  rod("VFX | Rune tick",(x*.94,y*.94,.11),(x*1.04,y*1.04,.11),.018,white_vfx)
 # Lightning-like branches / energy lashes.
 for branch in range(8):
  a=branch*math.tau/8
  previous=(math.cos(a)*.5,math.sin(a)*.5,1.25)
  for step in range(5):
   t=step/4
   radius=.55+t*(.9+(branch%3)*.18)
   angle=a+(step%2-.5)*.24
   point=(math.cos(angle)*radius,math.sin(angle)*radius,1.2+t*(.5 if branch%2 else -.35))
   rod("VFX | Arc branch",previous,point,.022 if step<3 else .012,white_vfx if branch%3==0 else pwr)
   previous=point
 # Ground-facing energy pillars.
 for i in range(6):
  a=i*math.tau/6
  x=math.cos(a)*1.48;y=math.sin(a)*1.48
  cone("VFX | Rising energy pillar",(x,y,.58),.16,.025,.95,pwr,(.18*math.sin(a),.18*math.cos(a),-a))
 # Family signatures add distinct silhouettes instead of using one fixed blue effect.
 if family=="fire":
  for i in range(18):
   a=i*math.tau/18;r=random.uniform(.45,1.75);x,y=math.cos(a)*r,math.sin(a)*r
   cone("VFX | Flame tongue",(x,y,random.uniform(.45,1.25)),random.uniform(.12,.22),.008,random.uniform(.55,1.15),pwr,(random.uniform(-.35,.35),random.uniform(-.35,.35),-a))
 elif family=="ice":
  for i in range(20):
   a=i*math.tau/20;r=random.uniform(.7,1.9);x,y=math.cos(a)*r,math.sin(a)*r
   cone("VFX | Crystal spike",(x,y,random.uniform(.25,.9)),random.uniform(.10,.19),.004,random.uniform(.45,1.0),white_vfx,(.25*math.sin(a),.25*math.cos(a),-a))
 elif family=="shadow":
  for i in range(12):
   a=i*math.tau/12;prev=(math.cos(a)*.35,math.sin(a)*.35,.2)
   for step in range(1,8):
    t=step/7;angle=a+.28*math.sin(t*math.pi*2+i)
    point=(math.cos(angle)*(.4+t*1.6),math.sin(angle)*(.4+t*1.6),.2+t*(1.1+.25*math.sin(i)))
    rod("VFX | Shadow tendril",prev,point,.07*(1-t)+.012,dark_vfx);prev=point
 elif family=="water":
  for i in range(16):
   a=i*math.tau/16;r=random.uniform(.8,1.8)
   uv("VFX | Water droplet",(math.cos(a)*r,math.sin(a)*r,random.uniform(.35,1.8)),(.055,.055,.12),white_vfx)
  for radius in (2.25,2.55):torus("VFX | Water ripple",(0,0,.18),radius,.025,rim,(math.pi/2,0,0))
 else:
  for i in range(36):
   a=random.random()*math.tau;r=random.uniform(.45,2.0);z=random.uniform(.2,2.25);size=random.uniform(.025,.075)
   uv("VFX | Floating spark",(math.cos(a)*r,math.sin(a)*r,z),(size,size,size*random.uniform(1.0,2.8)),white_vfx if i%4==0 else pwr)
 # Give the core a simple pulse animation for GLB preview.
 scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=48
 for frame,scale in [(1,1.0),(24,1.13),(48,1.0)]:
  core.scale=(scale,scale,scale);core.keyframe_insert(data_path="scale",frame=frame)
 for obj in [o for o in bpy.context.scene.objects if "Rotating energy ring" in o.name]:
  obj.keyframe_insert(data_path="rotation_euler",frame=1)
  obj.rotation_euler[2]+=math.tau
  obj.keyframe_insert(data_path="rotation_euler",frame=48)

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
if any(k in p for k in ["chest","treasure box","crate"]):make_chest();category="Treasure Chest"
elif any(k in p for k in ["crown","tiara"]):make_crown();category="Crown"
elif any(k in p for k in ["fountain","water feature"]):make_fountain();category="Fountain"
elif any(k in p for k in ["house","cottage","building","shop"]):make_house();category="Building"
elif any(k in p for k in ["tree","oak","pine","palm"]):make_tree();category="Tree"
elif any(k in p for k in ["chair","table","throne","furniture","desk"]):make_furniture(any(k in p for k in ["chair","throne"]));category="Furniture"
elif any(k in p for k in ["bankai","vfx","power effect","energy aura","spell effect","magic circle","ability effect","explosion effect","lightning effect","fire aura","energy attack"]):make_power_effect();category="3D Power VFX"
elif any(k in p for k in ["terrain","landscape","forest","meadow","mountain","hills","ground","valley","island","environment","biome"]):make_terrain();category="Natural Environment"
elif any(k in p for k in ["car","vehicle","cart","truck","sports car","supercar"]):make_vehicle();category="Detailed Vehicle"
elif any(k in p for k in ["potion","bottle","flask"]):make_potion();category="Potion"
else:make_generic();category="Modular Prop"
if any(k in p for k in ["glowing","magic","enchanted","rune"]):
 for i in range(8):
  a=i*math.tau/8;gem("Floating magic rune",(math.cos(a)*1.12,math.sin(a)*.75,.6),.065,glow)
# Consolidate dense assemblies into editable material-preserving mesh groups.
def join_mesh_group(objects,name):
 objects=[o for o in objects if o and o.name in bpy.context.scene.objects and o.type=="MESH"]
 if not objects:return None
 for obj in objects:
  bpy.ops.object.select_all(action="DESELECT")
  obj.select_set(True);bpy.context.view_layer.objects.active=obj
  for modifier in list(obj.modifiers):
   try:bpy.ops.object.modifier_apply(modifier=modifier.name)
   except Exception:pass
 bpy.ops.object.select_all(action="DESELECT")
 for obj in objects:obj.select_set(True)
 bpy.context.view_layer.objects.active=objects[0]
 if len(objects)>1:bpy.ops.object.join()
 result=bpy.context.view_layer.objects.active
 result.name=name
 return result

if category=="Detailed Vehicle":
 groups={"Vehicle_Body":[],"Vehicle_Glass":[],"Vehicle_Interior":[],"Vehicle_Lighting":[],"Vehicle_Trim":[]}
 wheel_centers={
  "Vehicle_Wheel_Front_Left":Vector((-1.0,1.32,.57)),
  "Vehicle_Wheel_Front_Right":Vector((1.0,1.32,.57)),
  "Vehicle_Wheel_Rear_Left":Vector((-1.0,-1.32,.57)),
  "Vehicle_Wheel_Rear_Right":Vector((1.0,-1.32,.57))}
 wheel_groups={name:[] for name in wheel_centers}
 wheel_terms=("tire","wheel ","brake rotor","brake caliper","inner barrel","alloy face","forged spoke","rim lip","sidewall ring","hub |")
 for obj in [o for o in bpy.context.scene.objects if o.type=="MESH"]:
  n=obj.name.lower()
  if any(k in n for k in wheel_terms):
   nearest=min(wheel_centers,key=lambda key:(obj.matrix_world.translation-wheel_centers[key]).length_squared)
   wheel_groups[nearest].append(obj)
  elif any(k in n for k in ("glass","windshield","side window")):groups["Vehicle_Glass"].append(obj)
  elif any(k in n for k in ("seat","dashboard","console","steering","gear selector","door interior")):groups["Vehicle_Interior"].append(obj)
  elif any(k in n for k in ("headlamp","tail lamp","indicator","exhaust","badge")):groups["Vehicle_Lighting"].append(obj)
  elif any(k in n for k in ("hood vent","grille","wiper","seam","mirror","pillar","handle","stitching","spoke","trim","splitter","diffuser")):groups["Vehicle_Trim"].append(obj)
  else:groups["Vehicle_Body"].append(obj)
 for name,objects in groups.items():join_mesh_group(objects,name)
 for name,objects in wheel_groups.items():
  if objects:join_mesh_group(objects,name)
elif category=="Natural Environment":
 ground_obj=bpy.data.objects.get("Terrain | Sculpted meadow and hills")
 if ground_obj:
  bpy.context.view_layer.objects.active=ground_obj
  for modifier in list(ground_obj.modifiers):
   try:bpy.ops.object.modifier_apply(modifier=modifier.name)
   except Exception:pass
 join_mesh_group([o for o in bpy.context.scene.objects if o.type=="MESH"],"Environment_Landscape")
elif category=="3D Power VFX":
 vfx_groups={"VFX_Core":[],"VFX_Rings":[],"VFX_Orbit":[],"VFX_Swirls":[],"VFX_Sigil":[],"VFX_Arcs":[],"VFX_Pillars":[]}
 for obj in [o for o in bpy.context.scene.objects if o.type=="MESH"]:
  n=obj.name.lower()
  if "central energy core" in n or "inner light nucleus" in n:group="VFX_Core"
  elif "rotating energy ring" in n:group="VFX_Rings"
  elif "orbiting energy" in n or "floating energy shard" in n:group="VFX_Orbit"
  elif "helical energy" in n:group="VFX_Swirls"
  elif "ground sigil" in n or "rune tick" in n:group="VFX_Sigil"
  elif "arc branch" in n:group="VFX_Arcs"
  else:group="VFX_Pillars"
  vfx_groups[group].append(obj)
 for name,objects in vfx_groups.items():
  if name in ("VFX_Core","VFX_Rings"):continue
  join_mesh_group(objects,name)

# Generate packed, UV-mapped material textures for GLB/FBX and the Roblox bridge.
def generate_material_textures():
 texture_dir=Path(args.output).with_suffix("")
 texture_dir=Path(str(texture_dir)+"_textures")
 texture_dir.mkdir(parents=True,exist_ok=True)
 resolution=512 if args.detail=="Very High" else 256 if args.detail=="High" else 128
 for obj in [o for o in bpy.context.scene.objects if o.type=="MESH"]:
  bpy.ops.object.select_all(action="DESELECT")
  obj.select_set(True);bpy.context.view_layer.objects.active=obj
  try:
   bpy.ops.object.mode_set(mode="EDIT")
   bpy.ops.mesh.select_all(action="SELECT")
   bpy.ops.uv.smart_project(island_margin=.018)
   bpy.ops.object.mode_set(mode="OBJECT")
  except Exception:
   try:bpy.ops.object.mode_set(mode="OBJECT")
   except Exception:pass
 for material in bpy.data.materials:
  if not material.use_nodes or not material.node_tree:continue
  bsdf=material.node_tree.nodes.get("Principled BSDF")
  if not bsdf:continue
  if any(node.type=="TEX_IMAGE" and node.image for node in material.node_tree.nodes):continue
  base=material.diffuse_color
  base_rgb=[max(0,min(1,float(base[i]))) for i in range(3)]
  label=material.name.lower()
  woodlike=any(k in label for k in ("wood","bark","timber"))
  rubberlike=any(k in label for k in ("rubber","tire"))
  metal_like=any(k in label for k in ("metal","chrome","alloy","steel","trim","iron"))
  glasslike=any(k in label for k in ("glass","crystal"))
  organic=any(k in label for k in ("grass","foliage","leaf","terrain","moss","plant"))
  leather=any(k in label for k in ("leather","interior","seat"))
  stone=any(k in label for k in ("stone","rock","concrete","brick"))
  pixels=array("f");rough_pixels=array("f");normal_pixels=array("f")
  for y in range(resolution):
   v=y/resolution
   for x in range(resolution):
    u=x/resolution
    grain=math.sin(y*.75+math.sin(x*.11)*2.1)*.07
    fine=math.sin(x*1.7+y*2.3)*.035+math.sin(x*.31-y*.47)*.025
    if woodlike:
     broad=math.sin(y*.19+math.sin(x*.035)*2.8)*.16
     finegrain=math.sin(y*1.65+math.sin(x*.08)*1.3)*.075
     variation=1+broad+finegrain+fine
     rough=.62+.18*(.5+.5*math.sin(y*.3+x*.035))
     bump=(broad+finegrain)*.45
    elif rubberlike:
     tread=(.5+.5*math.sin(x*.62+math.sin(y*.08)*2))* (.5+.5*math.sin(y*.62))
     variation=.68+.24*tread+fine*.45
     rough=.86+.09*tread;bump=(tread-.5)*.24
    elif metal_like:
     brushed=.5+.5*math.sin(y*2.8+math.sin(x*.025)*1.5)
     variation=.82+.17*brushed+fine*.3
     rough=.22+.24*(1-brushed);bump=(brushed-.5)*.045
    elif glasslike:
     wave=.5+.5*math.sin((u+v)*math.pi*8+math.sin(u*19)*.4)
     variation=.9+.1*wave+fine*.15
     rough=.12+.08*wave;bump=(wave-.5)*.025
    elif organic:
     mottling=math.sin(x*.075+math.sin(y*.04)*2)*math.cos(y*.09+math.sin(x*.05))
     spots=max(0,math.sin(x*.21)*math.sin(y*.17))
     variation=.72+.22*(mottling*.5+.5)+.12*spots+fine
     rough=.72+.18*(.5+.5*mottling);bump=mottling*.12+spots*.045
    elif leather:
     pores=.5+.5*math.sin(x*1.8)*math.sin(y*1.8)
     variation=.84+.1*pores+grain*.4+fine
     rough=.68+.16*pores;bump=(pores-.5)*.07
    elif stone:
     strata=math.sin(y*.16+math.sin(x*.07)*2.2)*.12
     fleck=math.sin(x*1.9+y*2.1)*.06
     variation=.78+strata+fleck+fine
     rough=.78+.16*(.5+.5*math.sin(x*.23-y*.19));bump=strata*.5+fleck*.4
    else:
     variation=.82+fine+grain*.35
     rough=.48+.22*(.5+.5*math.sin(x*.13+y*.17))
     bump=fine*.5+grain*.15
    variation=max(.45,min(1.35,variation))
    for channel in range(3):pixels.append(max(0,min(1,base_rgb[channel]*variation)))
    pixels.append(1.0)
    rough_pixels.extend((rough,rough,rough,1.0))
    nx=max(-.35,min(.35,-bump));ny=max(-.35,min(.35,bump*.7))
    nz=math.sqrt(max(.01,1-nx*nx-ny*ny))
    normal_pixels.extend(((nx*.5+.5,ny*.5+.5,nz*.5+.5,1.0)))
  safe=re.sub(r"[^A-Za-z0-9_-]+","_",material.name)[:55]
  image=bpy.data.images.new("Monsteria_Albedo_"+safe,width=resolution,height=resolution,alpha=False)
  image.pixels.foreach_set(pixels);image.file_format="PNG";image.filepath_raw=str(texture_dir/(safe+"_Albedo.png"));image.save();image.pack()
  tex_node=material.node_tree.nodes.new("ShaderNodeTexImage");tex_node.name="Monsteria_Albedo";tex_node.label="Generated detailed albedo";tex_node.image=image
  material.node_tree.links.new(tex_node.outputs["Color"],bsdf.inputs["Base Color"])
  rough_image=bpy.data.images.new("Monsteria_Roughness_"+safe,width=resolution,height=resolution,alpha=False)
  rough_image.pixels.foreach_set(rough_pixels);rough_image.file_format="PNG";rough_image.filepath_raw=str(texture_dir/(safe+"_Roughness.png"));rough_image.save();rough_image.pack()
  rough_node=material.node_tree.nodes.new("ShaderNodeTexImage");rough_node.name="Monsteria_Roughness";rough_node.label="Generated PBR roughness";rough_node.image=rough_image;rough_node.image.colorspace_settings.name="Non-Color"
  if "Roughness" in bsdf.inputs:material.node_tree.links.new(rough_node.outputs["Color"],bsdf.inputs["Roughness"])
  normal_image=bpy.data.images.new("Monsteria_Normal_"+safe,width=resolution,height=resolution,alpha=False)
  normal_image.pixels.foreach_set(normal_pixels);normal_image.file_format="PNG";normal_image.filepath_raw=str(texture_dir/(safe+"_Normal.png"));normal_image.save();normal_image.pack()
  normal_tex=material.node_tree.nodes.new("ShaderNodeTexImage");normal_tex.name="Monsteria_Normal";normal_tex.label="Generated micro surface normals";normal_tex.image=normal_image;normal_tex.image.colorspace_settings.name="Non-Color"
  normal_map=material.node_tree.nodes.new("ShaderNodeNormalMap");normal_map.inputs["Strength"].default_value=.55
  material.node_tree.links.new(normal_tex.outputs["Color"],normal_map.inputs["Color"]);material.node_tree.links.new(normal_map.outputs["Normal"],bsdf.inputs["Normal"])
 return texture_dir

texture_dir=generate_material_textures()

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
if args.format=="blend":
 result=bpy.ops.wm.save_as_mainfile(filepath=args.output)
else:
 if args.source_blend:
  os.makedirs(os.path.dirname(os.path.abspath(args.source_blend)),exist_ok=True)
  bpy.ops.wm.save_as_mainfile(filepath=args.source_blend)
 if args.format=="fbx":
  opts={"filepath":args.output,"use_selection":False,"object_types":{"MESH","EMPTY"},"mesh_smooth_type":"FACE","apply_unit_scale":True}
  props={x.identifier for x in bpy.ops.export_scene.fbx.get_rna_type().properties}
  result=bpy.ops.export_scene.fbx(**{k:v for k,v in opts.items() if k in props})
 elif args.format=="glb":
  opts={"filepath":args.output,"export_format":"GLB","use_selection":True}
  props={x.identifier for x in bpy.ops.export_scene.gltf.get_rna_type().properties}
  result=bpy.ops.export_scene.gltf(**{k:v for k,v in opts.items() if k in props})
 else:
  raise ValueError("Unsupported format")
if "FINISHED" not in result:raise RuntimeError("Blender export failed: "+str(result))
print("MONSTERIA_PROP_EXPORT_OK",category,"meshes",len(meshes),"path",args.output)
