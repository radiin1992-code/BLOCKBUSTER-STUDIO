import json
import shutil
import subprocess
import tempfile
import unittest
import uuid
from collections import defaultdict, deque
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import main
from app.main import app

class MeshEditApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client=TestClient(app)

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.jobs=Path(self.temp.name)/"jobs"
        self.jobs.mkdir()
        self.owner=str(uuid.uuid4())
        self.job_id=str(uuid.uuid4())
        (self.jobs/f"{self.job_id}.json").write_text(json.dumps({
            "job_id":self.job_id,"owner_id":self.owner,"status":"completed",
            "prompt":"A detailed fantasy dragon","format":"fbx"
        }))

    def tearDown(self):
        self.temp.cleanup()

    def test_edit_requires_original_owner(self):
        with patch.object(main,"JOBS",self.jobs):
            response=self.client.post(
            f"/api/jobs/{self.job_id}/edit",
                headers={"X-Monsteria-Owner":str(uuid.uuid4())},
                json={"edits":[{"object":"Head","action":"geometry_scale","value":[1.2,1,1]}]}
            )
        self.assertEqual(response.status_code,404)

    def test_edit_rejects_invalid_geometry_scale(self):
        with patch.object(main,"JOBS",self.jobs):
            response=self.client.post(
                f"/api/jobs/{self.job_id}/edit",
                headers={"X-Monsteria-Owner":self.owner},
                json={"edits":[{"object":"Head","action":"geometry_scale","value":[9,1,1]}]}
            )
        self.assertEqual(response.status_code,422)

    def test_edit_queues_private_revision_and_preserves_original(self):
        class FakeThread:
            def __init__(self,target,args,daemon=True):
                self.target=target
                self.args=args
            def start(self):
                pass
        with patch.object(main,"JOBS",self.jobs), patch.object(main,"CREATE_EVENTS",defaultdict(deque)), patch.object(main.threading,"Thread",FakeThread):
            response=self.client.post(
                f"/api/jobs/{self.job_id}/edit",
                headers={"X-Monsteria-Owner":self.owner},
                json={"edits":[
                    {"object":"Head","action":"geometry_scale","value":[1.2,1.0,1.0]},
                    {"object":"Head","action":"material_color","value":"#AA33FF"},
                    {"object":"Head","action":"vertex_offset","indices":[0,1],"offset":[0.0,0.0,0.2]}
                ]}
            )
        self.assertEqual(response.status_code,200)
        result=response.json()
        self.assertEqual(result["revision_of"],self.job_id)
        self.assertEqual(result["edit_count"],3)
        new_id=result["job_id"]
        saved=json.loads((self.jobs/f"{new_id}.json").read_text())
        original=json.loads((self.jobs/f"{self.job_id}.json").read_text())
        self.assertEqual(saved["status"],"queued")
        self.assertEqual(saved["revision_of"],self.job_id)
        self.assertEqual(original["status"],"completed")
        self.assertEqual(saved["edit_operations"][1]["value"],"#AA33FF")


    @unittest.skipUnless(shutil.which(main.BLENDER), "Blender executable is not available in this test image")
    def test_blender_edit_script_changes_real_mesh_and_material(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=root/"source.blend"
            output=root/"edited.blend"
            edits_file=root/"edits.json"
            create_expr=(
                "import bpy; "
                "bpy.ops.object.select_all(action='SELECT'); "
                "bpy.ops.object.delete(use_global=False); "
                "bpy.ops.mesh.primitive_cube_add(); "
                "o=bpy.context.object; o.name='Head'; "
                "o.data.materials.append(bpy.data.materials.new(name='Base')); "
                f"bpy.ops.wm.save_as_mainfile(filepath={str(source)!r})"
            )
            created=subprocess.run(
                [main.BLENDER,"--background","--python-expr",create_expr],
                capture_output=True,text=True,timeout=90
            )
            self.assertEqual(created.returncode,0,created.stderr[-1500:])
            inspect_script=Path(__file__).resolve().parents[1]/"blender"/"inspect_asset.py"
            inspected=subprocess.run(
                [main.BLENDER,"--background","--python",str(inspect_script),"--",str(source),"Head","2","3"],
                capture_output=True,text=True,timeout=90
            )
            self.assertEqual(inspected.returncode,0,inspected.stderr[-1500:])
            inspect_marker="MONSTERIA_INSPECT_JSON="
            inspect_line=next((line for line in reversed(inspected.stdout.splitlines()) if line.startswith(inspect_marker)),None)
            self.assertIsNotNone(inspect_line,inspected.stdout[-1500:])
            inspection=json.loads(inspect_line[len(inspect_marker):])
            page=inspection["objects"][0]["vertex_page"]
            self.assertEqual(page["total"],8)
            self.assertEqual([v["index"] for v in page["vertices"]],[2,3,4])
            self.assertEqual(len(page["vertices"]),3)
            face_page=inspection["objects"][0]["face_page"]
            self.assertEqual(face_page["total"],6)
            self.assertEqual(face_page["faces"][0]["index"],0)
            self.assertEqual(len(face_page["faces"][0]["vertex_indices"]),4)
            edge_page=inspection["objects"][0]["edge_page"]
            self.assertEqual(edge_page["total"],12)
            self.assertEqual(edge_page["edges"][0]["index"],0)
            self.assertEqual(len(edge_page["edges"][0]["vertex_indices"]),2)
            edits=[
                {"object":"Head","action":"geometry_scale","value":[1.5,1.0,1.0]},
                {"object":"Head","action":"geometry_offset","value":[0.25,0.0,0.0]},
                {"object":"Head","action":"geometry_rotate","value":[0.0,0.0,45.0]},
                {"object":"Head","action":"material_color","value":"#AA33FF"},
                {"object":"Head","action":"material_settings","color":"#AA33FF","roughness":0.25,"metallic":0.8},
                {"object":"Head","action":"vertex_offset","indices":[0],"offset":[0.0,0.0,0.5]}
            ]
            edits_file.write_text(json.dumps(edits))
            script=Path(__file__).resolve().parents[1]/"blender"/"edit_asset.py"
            edited=subprocess.run(
                [main.BLENDER,"--background","--python",str(script),"--",str(source),str(edits_file),str(output),"blend"],
                capture_output=True,text=True,timeout=120
            )
            self.assertEqual(edited.returncode,0,edited.stderr[-2000:])
            marker="MONSTERIA_EDIT_JSON="
            result_line=next((line for line in reversed(edited.stdout.splitlines()) if line.startswith(marker)),None)
            self.assertIsNotNone(result_line,edited.stdout[-2000:])
            result=json.loads(result_line[len(marker):])
            self.assertEqual(result["mesh_count"],1)
            self.assertEqual(len(result["edits"]),6)
            verify_expr=(
                "import bpy,json; o=bpy.data.objects['Head']; "
                "m=o.data.materials[0]; "
                "bsdf=m.node_tree.nodes.get('Principled BSDF'); print('MONSTERIA_VERIFY='+json.dumps({'vertices':len(o.data.vertices),'dimensions':list(o.dimensions),'vertex0':list(o.data.vertices[0].co),'color':list(m.diffuse_color),'roughness':bsdf.inputs['Roughness'].default_value,'metallic':bsdf.inputs['Metallic'].default_value}))"
            )
            verified=subprocess.run(
                [main.BLENDER,"--background",str(output),"--python-expr",verify_expr],
                capture_output=True,text=True,timeout=90
            )
            self.assertEqual(verified.returncode,0,verified.stderr[-1500:])
            verify_marker="MONSTERIA_VERIFY="
            verify_line=next((line for line in reversed(verified.stdout.splitlines()) if line.startswith(verify_marker)),None)
            self.assertIsNotNone(verify_line,verified.stdout[-1500:])
            state=json.loads(verify_line[len(verify_marker):])
            self.assertEqual(state["vertices"],8)
            self.assertGreater(state["dimensions"][0],3.4)
            self.assertGreater(state["dimensions"][1],3.4)
            self.assertAlmostEqual(state["vertex0"][2],-0.5,places=3)
            self.assertGreater(state["color"][0],0.3)
            self.assertGreater(state["color"][2],0.9)
            self.assertAlmostEqual(state["roughness"],0.25,places=3)
            self.assertAlmostEqual(state["metallic"],0.8,places=3)

    @unittest.skipUnless(shutil.which(main.BLENDER), "Blender executable is not available in this test image")
    def test_blender_face_extrusion_and_inset_change_real_topology(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=root/"cube.blend"
            create_expr=(
                "import bpy; bpy.ops.object.select_all(action='SELECT'); "
                "bpy.ops.object.delete(use_global=False); bpy.ops.mesh.primitive_cube_add(); "
                "o=bpy.context.object; o.name='Head'; "
                f"bpy.ops.wm.save_as_mainfile(filepath={str(source)!r})"
            )
            created=subprocess.run([main.BLENDER,"--background","--python-expr",create_expr],capture_output=True,text=True,timeout=90)
            self.assertEqual(created.returncode,0,created.stderr[-1500:])
            script=Path(__file__).resolve().parents[1]/"blender"/"edit_asset.py"
            for action,edit,expected in [
                ("extrude",{"object":"Head","action":"face_extrude","face_indices":[0],"distance":0.5},">"),
                ("inset",{"object":"Head","action":"face_inset","face_indices":[0],"thickness":0.15,"depth":0.0},">"),
                ("edge",{"object":"Head","action":"edge_extrude","vertex_indices":[0,1],"offset":[0.0,0.0,0.5]},">"),
                ("bevel",{"object":"Head","action":"edge_bevel","vertex_indices":[0,1],"width":0.12,"segments":3},">")
            ]:
                edits_file=root/f"{action}.json"
                output=root/f"{action}.blend"
                edits_file.write_text(json.dumps([edit]))
                result=subprocess.run([main.BLENDER,"--background","--python",str(script),"--",str(source),str(edits_file),str(output),"blend"],capture_output=True,text=True,timeout=120)
                self.assertEqual(result.returncode,0,result.stderr[-2000:])
                verify_expr=(
                    "import bpy,json; o=bpy.data.objects['Head']; "
                    "print('MONSTERIA_TOPOLOGY='+json.dumps({'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'dimensions':list(o.dimensions)}))"
                )
                verified=subprocess.run([main.BLENDER,"--background",str(output),"--python-expr",verify_expr],capture_output=True,text=True,timeout=90)
                self.assertEqual(verified.returncode,0,verified.stderr[-1500:])
                marker="MONSTERIA_TOPOLOGY="
                line=next((x for x in reversed(verified.stdout.splitlines()) if x.startswith(marker)),None)
                self.assertIsNotNone(line,verified.stdout[-1500:])
                state=json.loads(line[len(marker):])
                self.assertGreater(state["faces"],6)
                self.assertGreaterEqual(state["vertices"],8)

    def test_topology_edits_are_validated_and_queued_as_private_revisions(self):
        class FakeThread:
            def __init__(self,target,args,daemon=True):
                self.target=target
                self.args=args
            def start(self):
                pass
        edits=[
            {"object":"Head","action":"subdivide_edges","edge_indices":[0],"cuts":2},
            {"object":"Head","action":"triangulate_faces","face_indices":[]},
            {"object":"Head","action":"merge_vertices","vertex_indices":[0,1],"target":"CENTER"},
            {"object":"Head","action":"merge_by_distance","distance":0.0001},
            {"object":"Head","action":"fill_holes","max_sides":0},
        ]
        with patch.object(main,"JOBS",self.jobs), \
             patch.object(main,"CREATE_EVENTS",defaultdict(deque)), \
             patch.object(main.threading,"Thread",FakeThread):
            response=self.client.post(
                f"/api/jobs/{self.job_id}/edit",
                headers={"X-Monsteria-Owner":self.owner},
                json={"edits":edits,"format":"blend"}
            )
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()["edit_count"],5)
        self.assertEqual(json.loads((self.jobs/f"{self.job_id}.json").read_text())["status"],"completed")

    def test_topology_edits_reject_invalid_indices_and_limits(self):
        invalid=[
            {"object":"Head","action":"subdivide_edges","edge_indices":[],"cuts":2},
            {"object":"Head","action":"triangulate_faces","face_indices":[-1]},
            {"object":"Head","action":"merge_vertices","vertex_indices":[1],"target":"CENTER"},
            {"object":"Head","action":"merge_by_distance","distance":1.0},
            {"object":"Head","action":"fill_holes","max_sides":101},
        ]
        for edit in invalid:
            with patch.object(main,"JOBS",self.jobs):
                response=self.client.post(
                    f"/api/jobs/{self.job_id}/edit",
                    headers={"X-Monsteria-Owner":self.owner},
                    json={"edits":[edit]}
                )
            self.assertEqual(response.status_code,422,(edit,response.text))

    def test_edit_rejects_invalid_boolean_operation(self):
        with patch.object(main,"JOBS",self.jobs):
            response=self.client.post(
                f"/api/jobs/{self.job_id}/edit",
                headers={"X-Monsteria-Owner":self.owner},
                json={"edits":[{"object":"Body","action":"boolean","cutter":"Cutter","operation":"XOR"}]}
            )
        self.assertEqual(response.status_code,422)

    @unittest.skipUnless(shutil.which(main.BLENDER), "Blender executable is not available in this test image")
    def test_blender_boolean_difference_union_and_intersection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/"boolean_source.blend"
            create_expr=(
                "import bpy; bpy.ops.object.select_all(action='SELECT'); "
                "bpy.ops.object.delete(use_global=False); "
                "bpy.ops.mesh.primitive_cube_add(size=2, location=(0,0,0)); "
                "target=bpy.context.object; target.name='Target'; "
                "bpy.ops.mesh.primitive_cube_add(size=2, location=(0.65,0,0), rotation=(0,0,0.31)); "
                "cutter=bpy.context.object; cutter.name='Cutter'; "
                f"bpy.ops.wm.save_as_mainfile(filepath={str(source)!r})"
            )
            created=subprocess.run([main.BLENDER,"--background","--python-expr",create_expr],capture_output=True,text=True,timeout=90)
            self.assertEqual(created.returncode,0,created.stderr[-1500:])
            script=Path(__file__).resolve().parents[1]/"blender"/"edit_asset.py"
            for operation in ("DIFFERENCE","UNION","INTERSECT"):
                edits_file=root/f"{operation}.json";output=root/f"{operation}.blend"
                edits_file.write_text(json.dumps([{
                    "object":"Target","action":"boolean","cutter":"Cutter","operation":operation
                }]))
                edited=subprocess.run(
                    [main.BLENDER,"--background","--python",str(script),"--",str(source),str(edits_file),str(output),"blend"],
                    capture_output=True,text=True,timeout=120
                )
                self.assertEqual(edited.returncode,0,edited.stderr[-2200:])
                verify_expr=(
                    "import bpy,bmesh,json; meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']; "
                    "o=bpy.data.objects['Target']; bm=bmesh.new(); bm.from_mesh(o.data); volume=abs(bm.calc_volume(signed=True)); bm.free(); "
                    "print('MONSTERIA_BOOLEAN='+json.dumps({'operation':"
                    +repr(operation)+",'mesh_count':len(meshes),'cutter_exists':bpy.data.objects.get('Cutter') is not None,"
                    "'vertices':len(o.data.vertices),'faces':len(o.data.polygons),'volume':volume}))"
                )
                verified=subprocess.run([main.BLENDER,"--background",str(output),"--python-expr",verify_expr],capture_output=True,text=True,timeout=90)
                self.assertEqual(verified.returncode,0,verified.stderr[-1500:])
                marker="MONSTERIA_BOOLEAN="
                line=next((x for x in reversed(verified.stdout.splitlines()) if x.startswith(marker)),None)
                self.assertIsNotNone(line,verified.stdout[-1500:])
                state=json.loads(line[len(marker):])
                self.assertEqual(state["mesh_count"],1)
                self.assertFalse(state["cutter_exists"])
                self.assertGreater(state["vertices"],0)
                self.assertGreater(state["faces"],0)
                self.assertGreater(state["volume"],0.1)
                if operation=="UNION":self.assertGreater(state["volume"],8.0)
                else:self.assertLess(state["volume"],8.0)

    @unittest.skipUnless(shutil.which(main.BLENDER), "Blender executable is not available in this test image")
    def test_blender_topology_edits_change_mesh_connectivity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/"topology_source.blend"
            create_expr=(
                "import bpy; bpy.ops.object.select_all(action='SELECT'); "
                "bpy.ops.object.delete(use_global=False); bpy.ops.mesh.primitive_cube_add(); "
                "o=bpy.context.object; o.name='Head'; "
                f"bpy.ops.wm.save_as_mainfile(filepath={str(source)!r})"
            )
            created=subprocess.run([main.BLENDER,"--background","--python-expr",create_expr],capture_output=True,text=True,timeout=90)
            self.assertEqual(created.returncode,0,created.stderr[-1500:])
            script=Path(__file__).resolve().parents[1]/"blender"/"edit_asset.py"
            cases=[
                ("subdivide",{"object":"Head","action":"subdivide_edges","edge_indices":[0],"cuts":2},"vertices",">",8),
                ("loop_cut",{"object":"Head","action":"loop_cut","edge_index":0,"cuts":1},"faces",">",6),
                ("triangulate",{"object":"Head","action":"triangulate_faces","face_indices":[0]},"faces",">",6),
                ("merge",{"object":"Head","action":"merge_vertices","vertex_indices":[0,1],"target":"FIRST"},"vertices","<",8),
                ("delete_vertex",{"object":"Head","action":"delete_vertices","vertex_indices":[0]},"vertices","<",8),
                ("delete_edge",{"object":"Head","action":"delete_edges","edge_indices":[0]},"edges","<",12),
                ("delete_face",{"object":"Head","action":"delete_faces","face_indices":[0]},"faces","<",6),
                ("dissolve_edge",{"object":"Head","action":"dissolve_edges","edge_indices":[0]},"edges","<",12),
            ]
            for label,edit,metric,comparison,threshold in cases:
                edits_file=root/f"{label}.json";output=root/f"{label}.blend"
                edits_file.write_text(json.dumps([edit]))
                edited=subprocess.run(
                    [main.BLENDER,"--background","--python",str(script),"--",str(source),str(edits_file),str(output),"blend"],
                    capture_output=True,text=True,timeout=120
                )
                self.assertEqual(edited.returncode,0,edited.stderr[-2200:])
                verify_expr=(
                    "import bpy,json; o=bpy.data.objects['Head']; "
                    "print('MONSTERIA_TOPOLOGY_CHECK='+json.dumps({'vertices':len(o.data.vertices),'edges':len(o.data.edges),'faces':len(o.data.polygons)}))"
                )
                verified=subprocess.run([main.BLENDER,"--background",str(output),"--python-expr",verify_expr],capture_output=True,text=True,timeout=90)
                self.assertEqual(verified.returncode,0,verified.stderr[-1500:])
                marker="MONSTERIA_TOPOLOGY_CHECK="
                line=next((x for x in reversed(verified.stdout.splitlines()) if x.startswith(marker)),None)
                self.assertIsNotNone(line,verified.stdout[-1500:])
                state=json.loads(line[len(marker):])
                actual=state[metric]
                if comparison==">":self.assertGreater(actual,threshold,(label,state))
                else:self.assertLess(actual,threshold,(label,state))

    def test_advanced_modifier_settings_are_validated(self):
        class FakeThread:
            def __init__(self,target,args,daemon=True):self.target=target;self.args=args
            def start(self):pass
        edits=[
            {"object":"Head","action":"modifier_add","modifier_type":"DISPLACE","settings":{"strength":0.2,"mid_level":0.5,"direction":"NORMAL"}},
            {"object":"Head","action":"modifier_add","modifier_type":"REMESH","settings":{"mode":"VOXEL","voxel_size":0.05,"use_smooth_shade":True}},
            {"object":"Head","action":"modifier_add","modifier_type":"SIMPLE_DEFORM","settings":{"deform_method":"TWIST","factor":0.25,"limits":[0,1],"lock_x":False,"lock_y":False,"lock_z":False}},
        ]
        with patch.object(main,"JOBS",self.jobs),patch.object(main,"CREATE_EVENTS",defaultdict(deque)),patch.object(main.threading,"Thread",FakeThread):
            response=self.client.post(f"/api/jobs/{self.job_id}/edit",headers={"X-Monsteria-Owner":self.owner},json={"edits":edits,"format":"blend"})
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()["edit_count"],3)

    def test_advanced_modifier_settings_reject_invalid_values(self):
        invalid=[
            {"object":"Head","action":"modifier_add","modifier_type":"DISPLACE","settings":{"strength":99}},
            {"object":"Head","action":"modifier_add","modifier_type":"REMESH","settings":{"mode":"ARBITRARY"}},
            {"object":"Head","action":"modifier_add","modifier_type":"SIMPLE_DEFORM","settings":{"deform_method":"TWIST","factor":1,"limits":[-1,2]}},
        ]
        for edit in invalid:
            with patch.object(main,"JOBS",self.jobs):
                response=self.client.post(f"/api/jobs/{self.job_id}/edit",headers={"X-Monsteria-Owner":self.owner},json={"edits":[edit]})
            self.assertEqual(response.status_code,422,(edit,response.text))

    @unittest.skipUnless(shutil.which(main.BLENDER), "Blender executable is not available in this test image")
    def test_blender_advanced_modifiers_create_real_modifier_stack_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/"advanced_source.blend"
            create_expr=("import bpy; bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False); "
                         "bpy.ops.mesh.primitive_cube_add(); o=bpy.context.object; o.name='Head'; "
                         f"bpy.ops.wm.save_as_mainfile(filepath={str(source)!r})")
            created=subprocess.run([main.BLENDER,"--background","--python-expr",create_expr],capture_output=True,text=True,timeout=90)
            self.assertEqual(created.returncode,0,created.stderr[-1500:])
            script=Path(__file__).resolve().parents[1]/"blender"/"edit_asset.py"
            cases=[
                ("DISPLACE",{"strength":0.2,"mid_level":0.5,"direction":"NORMAL"}),
                ("REMESH",{"mode":"VOXEL","voxel_size":0.05,"use_smooth_shade":True}),
                ("SIMPLE_DEFORM",{"deform_method":"TWIST","factor":0.25,"limits":[0,1],"lock_x":False,"lock_y":False,"lock_z":False}),
            ]
            for kind,settings in cases:
                edits_file=root/(kind+".json");output=root/(kind+".blend")
                edits_file.write_text(json.dumps([{"object":"Head","action":"modifier_add","modifier_type":kind,"settings":settings}]))
                result=subprocess.run([main.BLENDER,"--background","--python",str(script),"--",str(source),str(edits_file),str(output),"blend"],capture_output=True,text=True,timeout=120)
                self.assertEqual(result.returncode,0,result.stderr[-2200:])
                verify="import bpy,json; o=bpy.data.objects['Head']; print('MONSTERIA_ADV_MOD='+json.dumps([m.type for m in o.modifiers]))"
                checked=subprocess.run([main.BLENDER,"--background",str(output),"--python-expr",verify],capture_output=True,text=True,timeout=90)
                self.assertEqual(checked.returncode,0,kind+"\n"+checked.stdout[-1500:]+"\n"+checked.stderr[-1500:])
                line=next((x for x in reversed(checked.stdout.splitlines()) if x.startswith("MONSTERIA_ADV_MOD=")),None)
                self.assertIsNotNone(line,checked.stdout[-1500:])
                self.assertIn(kind,json.loads(line[len("MONSTERIA_ADV_MOD="):]))

    @unittest.skipUnless(shutil.which(main.BLENDER), "Blender executable is not available in this test image")
    def test_blender_modifier_stack_reorders_by_exact_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/"move_source.blend";output=root/"move_output.blend";edits_file=root/"move.json"
            create_expr=("import bpy; bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False); "
                         "bpy.ops.mesh.primitive_cube_add(); o=bpy.context.object; o.name='Head'; "
                         f"bpy.ops.wm.save_as_mainfile(filepath={str(source)!r})")
            created=subprocess.run([main.BLENDER,"--background","--python-expr",create_expr],capture_output=True,text=True,timeout=90)
            self.assertEqual(created.returncode,0,created.stderr[-1500:])
            edits_file.write_text(json.dumps([
                {"object":"Head","action":"modifier_add","modifier_type":"BEVEL","settings":{"width":0.1,"segments":2}},
                {"object":"Head","action":"modifier_add","modifier_type":"SOLIDIFY","settings":{"thickness":0.1,"offset":0}},
                {"object":"Head","action":"modifier_move","modifier_name":"Monsteria_Solidify","target_index":0},
                {"object":"Head","action":"modifier_toggle","modifier_name":"Monsteria_Solidify","show_viewport":False,"show_render":False}
            ]))
            script=Path(__file__).resolve().parents[1]/"blender"/"edit_asset.py"
            edited=subprocess.run([main.BLENDER,"--background","--python",str(script),"--",str(source),str(edits_file),str(output),"blend"],capture_output=True,text=True,timeout=120)
            self.assertEqual(edited.returncode,0,edited.stderr[-2200:])
            verify="import bpy,json; print('MONSTERIA_STACK_ORDER='+json.dumps([{"type":m.type,"show_viewport":m.show_viewport,"show_render":m.show_render} for m in bpy.data.objects['Head'].modifiers]))"
            checked=subprocess.run([main.BLENDER,"--background",str(output),"--python-expr",verify],capture_output=True,text=True,timeout=90)
            self.assertEqual(checked.returncode,0,checked.stderr[-1500:])
            line=next((x for x in reversed(checked.stdout.splitlines()) if x.startswith("MONSTERIA_STACK_ORDER=")),None)
            self.assertIsNotNone(line,checked.stdout[-1500:])
            stack=json.loads(line[len("MONSTERIA_STACK_ORDER="):])
            self.assertEqual([item["type"] for item in stack],["SOLIDIFY","BEVEL"])
            self.assertFalse(stack[0]["show_viewport"]);self.assertFalse(stack[0]["show_render"])

    @unittest.skipUnless(shutil.which(main.BLENDER), "Blender executable is not available in this test image")
    def test_blender_radial_vertex_region_uses_smooth_falloff(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/"cube.blend";output=root/"region.blend";edits_file=root/"region.json"
            create_expr=(
                "import bpy; bpy.ops.object.select_all(action='SELECT'); "
                "bpy.ops.object.delete(use_global=False); bpy.ops.mesh.primitive_cube_add(); "
                "o=bpy.context.object; o.name='Head'; "
                f"bpy.ops.wm.save_as_mainfile(filepath={str(source)!r})"
            )
            created=subprocess.run([main.BLENDER,"--background","--python-expr",create_expr],capture_output=True,text=True,timeout=90)
            self.assertEqual(created.returncode,0,created.stderr[-1500:])
            edits_file.write_text(json.dumps([{
                "object":"Head","action":"vertex_region_offset","center":[1.0,1.0,1.0],
                "radius":0.5,"offset":[0.0,0.0,0.5],"falloff":"smooth"
            }]))
            script=Path(__file__).resolve().parents[1]/"blender"/"edit_asset.py"
            edited=subprocess.run([main.BLENDER,"--background","--python",str(script),"--",str(source),str(edits_file),str(output),"blend"],capture_output=True,text=True,timeout=120)
            self.assertEqual(edited.returncode,0,edited.stderr[-2000:])
            verify_expr=(
                "import bpy,json; o=bpy.data.objects['Head']; "
                "print('MONSTERIA_REGION='+json.dumps([list(v.co) for v in o.data.vertices]))"
            )
            verified=subprocess.run([main.BLENDER,"--background",str(output),"--python-expr",verify_expr],capture_output=True,text=True,timeout=90)
            self.assertEqual(verified.returncode,0,verified.stderr[-1500:])
            marker="MONSTERIA_REGION="
            line=next((x for x in reversed(verified.stdout.splitlines()) if x.startswith(marker)),None)
            self.assertIsNotNone(line,verified.stdout[-1500:])
            vertices=json.loads(line[len(marker):])
            self.assertTrue(any(all(abs(p[i]-q[i])<1e-4 for i in range(3)) for p in vertices for q in [[1.0,1.0,1.5]]))

    def test_uv_unwrap_validates_projection_and_queues_revision(self):
        class FakeThread:
            def __init__(self,target,args,daemon=True): self.target=target;self.args=args
            def start(self): pass
        with (
            patch.object(main,"JOBS",self.jobs),
            patch.object(main,"CREATE_EVENTS",defaultdict(deque)),
            patch.object(main.threading,"Thread",FakeThread),
        ):
            response=self.client.post(
                f"/api/jobs/{self.job_id}/edit",
                headers={"X-Monsteria-Owner":self.owner},
                json={"edits":[{"object":"Head","action":"uv_unwrap","method":"SMART","margin":0.02}],"format":"blend"}
            )
        self.assertEqual(response.status_code,200,response.text)

    def test_uv_unwrap_rejects_invalid_method_and_margin(self):
        with patch.object(main,"JOBS",self.jobs):
            bad_method=self.client.post(
                f"/api/jobs/{self.job_id}/edit",
                headers={"X-Monsteria-Owner":self.owner},
                json={"edits":[{"object":"Head","action":"uv_unwrap","method":"AUTO","margin":0.02}]}
            )
            bad_margin=self.client.post(
                f"/api/jobs/{self.job_id}/edit",
                headers={"X-Monsteria-Owner":self.owner},
                json={"edits":[{"object":"Head","action":"uv_unwrap","method":"SMART","margin":0.5}]}
            )
        self.assertEqual(bad_method.status_code,422)
        self.assertEqual(bad_margin.status_code,422)

    @unittest.skipUnless(shutil.which(main.BLENDER), "Blender executable is not available in this test image")
    def test_blender_uv_unwrap_creates_real_uv_coordinates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/"source.blend";output=root/"uv.blend";edits_file=root/"uv.json"
            create_expr=(
                "import bpy; bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False); "
                "bpy.ops.mesh.primitive_cube_add(); o=bpy.context.object; o.name='Head'; "
                f"bpy.ops.wm.save_as_mainfile(filepath={str(source)!r})"
            )
            created=subprocess.run([main.BLENDER,"--background","--python-expr",create_expr],capture_output=True,text=True,timeout=90)
            self.assertEqual(created.returncode,0,created.stderr[-1500:])
            edits_file.write_text(json.dumps([{"object":"Head","action":"uv_unwrap","method":"SMART","margin":0.02}]))
            script=Path(__file__).resolve().parents[1]/"blender"/"edit_asset.py"
            edited=subprocess.run([main.BLENDER,"--background","--python",str(script),"--",str(source),str(edits_file),str(output),"blend"],capture_output=True,text=True,timeout=120)
            self.assertEqual(edited.returncode,0,edited.stderr[-1800:])
            verify_expr="import bpy,json; o=bpy.data.objects['Head']; uv=o.data.uv_layers.active; print('MONSTERIA_UV='+json.dumps({'layers':len(o.data.uv_layers),'loops':len(uv.data) if uv else 0,'finite':all(all(__import__('math').isfinite(c) for c in item.uv) for item in uv.data) if uv else False}))"
            verified=subprocess.run([main.BLENDER,"--background",str(output),"--python-expr",verify_expr],capture_output=True,text=True,timeout=90)
            self.assertEqual(verified.returncode,0,verified.stderr[-1500:])
            marker="MONSTERIA_UV="
            line=next((x for x in reversed(verified.stdout.splitlines()) if x.startswith(marker)),None)
            self.assertIsNotNone(line,verified.stdout[-1500:])
            state=json.loads(line[len(marker):])
            self.assertEqual(state["layers"],1);self.assertGreater(state["loops"],0);self.assertTrue(state["finite"])

    def test_modifier_add_validates_settings_and_queues_revision(self):
        class FakeThread:
            def __init__(self,target,args,daemon=True): self.target=target;self.args=args
            def start(self): pass
        with (
            patch.object(main,"JOBS",self.jobs),
            patch.object(main,"CREATE_EVENTS",defaultdict(deque)),
            patch.object(main.threading,"Thread",FakeThread),
        ):
            response=self.client.post(
                f"/api/jobs/{self.job_id}/edit",
                headers={"X-Monsteria-Owner":self.owner},
                json={"edits":[{"object":"Head","action":"modifier_add","modifier_type":"BEVEL","settings":{"width":0.12,"segments":3}}],"format":"blend"}
            )
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()["edit_count"],1)

    def test_modifier_rejects_unsafe_or_unknown_settings(self):
        with patch.object(main,"JOBS",self.jobs):
            response=self.client.post(
                f"/api/jobs/{self.job_id}/edit",
                headers={"X-Monsteria-Owner":self.owner},
                json={"edits":[{"object":"Head","action":"modifier_add","modifier_type":"BEVEL","settings":{"width":0.1,"python":"import os"}}]}
            )
        self.assertEqual(response.status_code,422)

    @unittest.skipUnless(shutil.which(main.BLENDER), "Blender executable is not available in this test image")
    def test_blender_modifier_stack_is_real_and_apply_is_non_destructive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/"source.blend";stacked=root/"stacked.blend";applied=root/"applied.blend"
            create_expr=(
                "import bpy; bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False); "
                "bpy.ops.mesh.primitive_cube_add(); o=bpy.context.object; o.name='Head'; "
                f"bpy.ops.wm.save_as_mainfile(filepath={str(source)!r})"
            )
            created=subprocess.run([main.BLENDER,"--background","--python-expr",create_expr],capture_output=True,text=True,timeout=90)
            self.assertEqual(created.returncode,0,created.stderr[-1500:])
            script=Path(__file__).resolve().parents[1]/"blender"/"edit_asset.py"
            add_file=root/"add.json";add_file.write_text(json.dumps([{
                "object":"Head","action":"modifier_add","modifier_type":"BEVEL","settings":{"width":0.12,"segments":3}
            }]))
            added=subprocess.run([main.BLENDER,"--background","--python",str(script),"--",str(source),str(add_file),str(stacked),"blend"],capture_output=True,text=True,timeout=120)
            self.assertEqual(added.returncode,0,added.stderr[-1800:])
            marker="MONSTERIA_EDIT_JSON="
            line=next((x for x in reversed(added.stdout.splitlines()) if x.startswith(marker)),None)
            self.assertIsNotNone(line,added.stdout[-1500:])
            edit_result=json.loads(line[len(marker):])["edits"][0]
            modifier_name=edit_result["modifier"]
            verify_expr="import bpy,json; o=bpy.data.objects['Head']; print('MONSTERIA_MOD='+json.dumps([{'name':m.name,'type':m.type} for m in o.modifiers]))"
            verified=subprocess.run([main.BLENDER,"--background",str(stacked),"--python-expr",verify_expr],capture_output=True,text=True,timeout=90)
            self.assertEqual(verified.returncode,0,verified.stderr[-1500:])
            verify_line=next((x for x in reversed(verified.stdout.splitlines()) if x.startswith("MONSTERIA_MOD=")),None)
            self.assertIsNotNone(verify_line,verified.stdout[-1500:])
            mods=json.loads(verify_line[len("MONSTERIA_MOD="):])
            self.assertEqual(mods[0]["name"],modifier_name);self.assertEqual(mods[0]["type"],"BEVEL")
            apply_file=root/"apply.json";apply_file.write_text(json.dumps([{
                "object":"Head","action":"modifier_apply","modifier_name":modifier_name
            }]))
            applied_result=subprocess.run([main.BLENDER,"--background","--python",str(script),"--",str(stacked),str(apply_file),str(applied),"blend"],capture_output=True,text=True,timeout=120)
            self.assertEqual(applied_result.returncode,0,applied_result.stderr[-1800:])
            final_verify=subprocess.run([main.BLENDER,"--background",str(applied),"--python-expr",verify_expr],capture_output=True,text=True,timeout=90)
            self.assertEqual(final_verify.returncode,0,final_verify.stderr[-1500:])
            final_line=next((x for x in reversed(final_verify.stdout.splitlines()) if x.startswith("MONSTERIA_MOD=")),None)
            self.assertIsNotNone(final_line,final_verify.stdout[-1500:])
            self.assertEqual(json.loads(final_line[len("MONSTERIA_MOD="):]),[])

if __name__=="__main__":
    unittest.main()
