import bpy,sys,argparse
from mathutils import Vector
p=argparse.ArgumentParser();p.add_argument("--output",required=True);p.add_argument("--format",default="fbx");a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
def mat(n,c,r=.35,m=0):
 x=bpy.data.materials.new(n);x.diffuse_color=(*c,1);x.use_nodes=True;s=x.node_tree.nodes.get("Principled BSDF");s.inputs["Base Color"].default_value=(*c,1);s.inputs["Roughness"].default_value=r;s.inputs["Metallic"].default_value=m;return x
shell=mat("Carapace | Forest Jade",(.18,.38,.12),.28,.1);dark=mat("Legs | Deep Moss",(.05,.1,.04));eye=mat("Eyes | Obsidian",(.005,.01,.008),.12);gold=mat("Details | Amber",(.8,.45,.1),.28,.2)
def ball(n,loc,scale,ma):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=28,location=loc);o=bpy.context.object;o.name=n;o.scale=scale;o.data.materials.append(ma)
 for f in o.data.polygons:f.use_smooth=True
 return o
def rod(n,start,end,r,ma):
 v=Vector(end)-Vector(start);bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=r,depth=v.length,location=(Vector(start)+Vector(end))/2);o=bpy.context.object;o.name=n;o.rotation_mode="QUATERNION";o.rotation_quaternion=v.to_track_quat("Z","Y");o.data.materials.append(ma);be=o.modifiers.new("Soft edges","BEVEL");be.width=r*.3;be.segments=3;o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
ball("Thorax | Main shell",(0,0,1.25),(.82,.64,.96),shell);ball("Abdomen | Rear segment",(0,-.72,1.12),(.72,.72,.67),shell);ball("Head | Sculpt base",(0,.78,1.58),(.52,.46,.48),shell)
for s in (-1,1):
 ball("Eye",(s*.28,1.13,1.72),(.13,.105,.16),eye);rod("Antenna",(s*.18,.94,1.96),(s*.36,1.12,2.42),.035,dark);ball("Antenna tip",(s*.36,1.12,2.42),(.07,.07,.07),gold)
 for i in range(3):
  y=.52-i*.55;hip=(s*.56,y,1.16);knee=(s*(1.02+.06*(i%2)),y-.13,.77);foot=(s*(1.16+.08*(i%2)),y-.38,.12);rod("Leg femur",hip,knee,.085,dark);ball("Leg joint",knee,(.105,.105,.105),gold);rod("Leg tibia",knee,foot,.052,dark);ball("Foot",foot,(.09,.16,.07),dark)
for i in range(5):
 x=(i-2)*.22;ball("Carapace ridge",(x,-.12,2.03-abs(x)*.25),(.045,.43,.045),gold)
bpy.ops.object.camera_add(location=(4.8,5.8,3.5));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,1.2))-cam.location).to_track_quat("-Z","Y").to_euler();bpy.context.scene.camera=cam
bpy.ops.object.light_add(type="AREA",location=(3,4,6));bpy.context.object.data.energy=900;bpy.context.object.data.shape="DISK";bpy.context.object.data.size=5
bpy.ops.object.light_add(type="AREA",location=(-4,-2,3));bpy.context.object.data.energy=500
bpy.context.scene.render.engine="BLENDER_EEVEE_NEXT" if bpy.app.version >= (4,2,0) else "BLENDER_EEVEE"
if a.format=="blend":bpy.ops.wm.save_as_mainfile(filepath=a.output)
elif a.format=="fbx":
 bpy.ops.object.select_all(action="SELECT");bpy.ops.export_scene.fbx(filepath=a.output,use_selection=True,apply_unit_scale=True,object_types={"MESH","EMPTY","ARMATURE"})
elif a.format=="glb":
 bpy.ops.object.select_all(action="SELECT");bpy.ops.export_scene.gltf(filepath=a.output,export_format="GLB",use_selection=True)
else:raise ValueError("Unsupported output format")
