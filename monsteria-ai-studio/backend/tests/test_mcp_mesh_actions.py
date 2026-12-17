import asyncio
import unittest
from unittest.mock import patch
from app import mcp_server

class FakeContext:
    session_id="monsteria-mcp-mesh-test"

class McpMeshActionTests(unittest.TestCase):
    def test_all_supported_mesh_actions_reach_api(self):
        edits=[
            {"object":"Body","action":"vertex_offset","indices":[0,1],"offset":[0.0,0.0,0.1]},
            {"object":"Body","action":"vertex_region_offset","center":[0.0,0.0,0.0],"radius":1.0,"offset":[0.0,0.0,0.1],"falloff":"smooth"},
            {"object":"Body","action":"face_extrude","face_indices":[0],"distance":0.2},
            {"object":"Body","action":"face_inset","face_indices":[1],"thickness":0.1,"depth":0.0},
            {"object":"Body","action":"edge_extrude","vertex_indices":[1,2],"offset":[0.0,0.0,0.2]},
            {"object":"Body","action":"edge_bevel","vertex_indices":[1,2],"width":0.12,"segments":3},
            {"object":"Body","action":"loop_cut","edge_index":0,"cuts":1},
            {"object":"Body","action":"subdivide_edges","edge_indices":[0],"cuts":2},
            {"object":"Body","action":"dissolve_edges","edge_indices":[0]},
            {"object":"Body","action":"triangulate_faces","face_indices":[]},
            {"object":"Body","action":"dissolve_faces","face_indices":[0]},
            {"object":"Body","action":"delete_faces","face_indices":[0]},
            {"object":"Body","action":"recalculate_normals","face_indices":[]},
            {"object":"Body","action":"flip_normals","face_indices":[]},
            {"object":"Body","action":"merge_vertices","vertex_indices":[0,1],"target":"CENTER"},
            {"object":"Body","action":"delete_vertices","vertex_indices":[0]},
            {"object":"Body","action":"delete_edges","edge_indices":[0]},
            {"object":"Body","action":"merge_by_distance","distance":0.0001},
            {"object":"Body","action":"fill_holes","max_sides":0},
            {"object":"Body","action":"material_color","value":"#AA33FF"},
            {"object":"Body","action":"material_settings","color":"#AA33FF","roughness":0.25,"metallic":0.8},
            {"object":"Body","action":"modifier_add","modifier_type":"DISPLACE","settings":{"strength":0.2,"mid_level":0.5,"direction":"NORMAL"}},
            {"object":"Body","action":"modifier_add","modifier_type":"REMESH","settings":{"mode":"VOXEL","voxel_size":0.05,"use_smooth_shade":True}},
            {"object":"Body","action":"modifier_add","modifier_type":"SIMPLE_DEFORM","settings":{"deform_method":"TWIST","factor":0.25,"limits":[0,1],"lock_x":False,"lock_y":False,"lock_z":False}},
            {"object":"Body","action":"modifier_apply","modifier_name":"Monsteria_Bevel"},
            {"object":"Body","action":"modifier_move","modifier_name":"Monsteria_Bevel","target_index":0},
            {"object":"Body","action":"modifier_toggle","modifier_name":"Monsteria_Bevel","show_viewport":False,"show_render":False},
            {"object":"Body","action":"uv_unwrap","method":"SMART","margin":0.02},
            {"object":"Body","action":"boolean","cutter":"Cutter","operation":"DIFFERENCE"}
        ]
        expected={"job_id":"new-revision","status":"queued"}
        with patch.object(mcp_server,"api",return_value=expected) as api_mock:
            results=[]
            for start in range(0,len(edits),20):
                results.append(asyncio.run(mcp_server.edit_creature_mesh(
                    FakeContext(),"00000000-0000-0000-0000-000000000001",edits[start:start+20],"fbx"
                )))
        self.assertEqual(results,[expected,expected])
        self.assertEqual(api_mock.call_count,2)
        for call in api_mock.call_args_list:
            self.assertEqual(call.args[0],"POST")
            self.assertEqual(call.args[1],"/api/jobs/00000000-0000-0000-0000-000000000001/edit")
        self.assertEqual(api_mock.call_args_list[0].args[2]["edits"],edits[:20])
        self.assertEqual(api_mock.call_args_list[1].args[2]["edits"],edits[20:])


    def test_build_studio_scene_queues_ordered_multi_part_commands(self):
        commands=[
            {"action":"create_primitive","primitive":"cube","object_name":"Car_Body","color":"#223344","position":[0,1,0],"scale":[4,1,2]},
            {"action":"create_primitive","primitive":"cylinder","object_name":"Wheel_FL","color":"#111111","position":[-1.4,.4,1],"scale":[.7,.7,.25]},
            {"action":"set_material","object_name":"Car_Body","color":"#AA3344","roughness":.3,"metalness":.6}
        ]
        with patch.object(mcp_server,"api",side_effect=[
            {"queued":True,"command_id":"cmd-1"},
            {"queued":True,"command_id":"cmd-2"},
            {"queued":True,"command_id":"cmd-3"}
        ]) as api_mock:
            result=asyncio.run(mcp_server.build_studio_scene(FakeContext(),commands))
        self.assertEqual(result["status"],"queued")
        self.assertEqual([x["command_id"] for x in result["queued"]],["cmd-1","cmd-2","cmd-3"])
        self.assertEqual(api_mock.call_count,3)
        self.assertEqual([call.args[2] for call in api_mock.call_args_list],commands)

    def test_build_studio_scene_reports_partial_queue_without_hiding_failure(self):
        commands=[
            {"action":"create_primitive","primitive":"cube","object_name":"Part"},
            {"action":"set_material","object_name":"Missing","unknown_field":True}
        ]
        with patch.object(mcp_server,"api",return_value={"queued":True,"command_id":"cmd-1"}) as api_mock:
            result=asyncio.run(mcp_server.build_studio_scene(FakeContext(),commands))
        self.assertEqual(result["status"],"partial")
        self.assertEqual(result["failed_index"],1)
        self.assertEqual(result["queued"][0]["command_id"],"cmd-1")
        self.assertEqual(api_mock.call_count,1)

    def test_build_studio_scene_rejects_oversized_batches(self):
        with self.assertRaises(ValueError):
            asyncio.run(mcp_server.build_studio_scene(FakeContext(),[{"action":"delete_object","object_name":"A"}]*31))

    def test_inspect_mesh_edges_requests_exact_paged_edge_indices(self):
        expected={"inspection":{"objects":[{"edge_page":{"start":250,"edges":[{"index":250,"vertex_indices":[10,11]}]}}]}}
        with patch.object(mcp_server,"api",return_value=expected) as api_mock:
            result=asyncio.run(mcp_server.inspect_mesh_edges(
                FakeContext(),"00000000-0000-0000-0000-000000000001","Body",250,50
            ))
        self.assertEqual(result,expected)
        self.assertIn("edge_start=250",api_mock.call_args.args[1])
        self.assertIn("edge_limit=50",api_mock.call_args.args[1])

if __name__=="__main__":
    unittest.main()
