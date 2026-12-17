import asyncio
import unittest
from unittest.mock import patch
from app import mcp_server

class FakeContext:
    session_id="monsteria-mcp-mesh-test"

class McpMeshActionTests(unittest.TestCase):
    def test_all_supported_mesh_actions_reach_api(self):
        edits=[
            {"object":"Body","action":"geometry_scale","value":[1.1,1.0,1.0]},
            {"object":"Body","action":"vertex_offset","indices":[0,1],"offset":[0.0,0.0,0.1]},
            {"object":"Body","action":"vertex_region_offset","center":[0.0,0.0,0.0],"radius":1.0,"offset":[0.0,0.0,0.1],"falloff":"smooth"},
            {"object":"Body","action":"face_extrude","face_indices":[0],"distance":0.2},
            {"object":"Body","action":"face_inset","face_indices":[1],"thickness":0.1,"depth":0.0},
            {"object":"Body","action":"edge_extrude","vertex_indices":[1,2],"offset":[0.0,0.0,0.2]},
            {"object":"Body","action":"edge_bevel","vertex_indices":[1,2],"width":0.12,"segments":3},
            {"object":"Body","action":"subdivide_edges","edge_indices":[0],"cuts":2},
            {"object":"Body","action":"dissolve_edges","edge_indices":[0]},
            {"object":"Body","action":"triangulate_faces","face_indices":[]},
            {"object":"Body","action":"dissolve_faces","face_indices":[0]},
            {"object":"Body","action":"delete_faces","face_indices":[0]},
            {"object":"Body","action":"recalculate_normals","face_indices":[]},
            {"object":"Body","action":"flip_normals","face_indices":[]},
            {"object":"Body","action":"merge_vertices","vertex_indices":[0,1],"target":"CENTER"},
            {"object":"Body","action":"merge_by_distance","distance":0.0001},
            {"object":"Body","action":"fill_holes","max_sides":0},
            {"object":"Body","action":"material_color","value":"#AA33FF"},
            {"object":"Body","action":"material_settings","color":"#AA33FF","roughness":0.25,"metallic":0.8},
            {"object":"Body","action":"boolean","cutter":"Cutter","operation":"DIFFERENCE"}
        ]
        expected={"job_id":"new-revision","status":"queued"}
        with patch.object(mcp_server,"api",return_value=expected) as api_mock:
            result=asyncio.run(mcp_server.edit_creature_mesh(FakeContext(),"00000000-0000-0000-0000-000000000001",edits,"fbx"))
        self.assertEqual(result,expected)
        api_mock.assert_called_once()
        call=api_mock.call_args
        self.assertEqual(call.args[0],"POST")
        self.assertEqual(call.args[1],"/api/jobs/00000000-0000-0000-0000-000000000001/edit")
        self.assertEqual(call.args[2]["edits"],edits)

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
