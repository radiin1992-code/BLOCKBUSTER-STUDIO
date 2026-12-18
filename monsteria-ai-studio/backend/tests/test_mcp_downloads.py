import tempfile
import unittest
import uuid
from pathlib import Path
from fastapi.testclient import TestClient
from unittest.mock import patch
from app import main
from app.mcp_server import create_download_token, verify_download_token, compose_revision_prompt

class MCPDownloadTests(unittest.TestCase):
    def test_signed_token_round_trip(self):
        job_id = str(uuid.uuid4())
        owner = str(uuid.uuid4())
        token = create_download_token(job_id, owner)
        self.assertEqual(verify_download_token(token, job_id), owner)

    def test_in_app_roblox_export_data_is_owner_scoped(self):
        owner = str(uuid.uuid4())
        other_owner = str(uuid.uuid4())
        job_id = str(uuid.uuid4())
        with tempfile.TemporaryDirectory() as tmp:
            jobs = Path(tmp) / "jobs"
            assets = Path(tmp) / "assets"
            jobs.mkdir()
            assets.mkdir()
            (jobs / f"{job_id}.json").write_text(__import__("json").dumps({
                "job_id": job_id, "owner_id": owner, "status": "completed",
                "prompt": "A detailed oak dragon", "effects": {"enabled": True, "layers": []}
            }))
            mesh = {
                "schema": "monsteria.roblox.mesh.v1",
                "pivot": [0, 0, 0],
                "parts": [{
                    "name": "Oak_Dragon_Body",
                    "vertices": [[0, 0, 0], [1, 0, 0], [0, 1, 0]],
                    "triangles": [[1, 2, 3]],
                    "face_uvs": [[[0, 0], [1, 0], [0, 1]]],
                    "color": [0.2, 0.3, 0.1],
                    "transparency": 0,
                    "pbr": {"roughness": 0.4, "metallic": 0.1}
                }],
                "rig": {"name": "Monsteria_Rig", "bones": [{"name": "Root", "parent": None}]},
                "animations": [{"name": "Idle"}],
                "object_animations": [],
                "stats": {"parts": 1, "vertices": 3, "triangles": 1}
            }
            (assets / f"{job_id}.mesh.json").write_text(__import__("json").dumps(mesh))
            client = TestClient(main.app)
            with patch.object(main, "JOBS", jobs), patch.object(main, "ASSETS", assets), patch.object(main, "S3", None):
                response = client.get(
                    f"/api/assets/{job_id}/roblox/export-data",
                    headers={"X-Monsteria-Owner": owner}
                )
                denied = client.get(
                    f"/api/assets/{job_id}/roblox/export-data",
                    headers={"X-Monsteria-Owner": other_owner}
                )
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(response.json()["parts"][0]["name"], "Oak_Dragon_Body")
            self.assertEqual(response.json()["rig"]["bones"][0]["name"], "Root")
            self.assertEqual(response.json()["animations"][0]["name"], "Idle")
            self.assertEqual(denied.status_code, 404)

    def test_paired_chatgpt_assets_can_be_exported_inside_the_app(self):
        client_owner = str(uuid.uuid4())
        mcp_owner = str(uuid.uuid4())
        job_id = str(uuid.uuid4())
        with tempfile.TemporaryDirectory() as tmp:
            jobs = Path(tmp) / "jobs"
            assets = Path(tmp) / "assets"
            jobs.mkdir()
            assets.mkdir()
            pairings = Path(tmp) / "pairings.json"
            pairings.write_text(__import__("json").dumps({
                "codes": {},
                "clients": {client_owner: {"mcp_owner": mcp_owner, "paired_at": 1}}
            }))
            (jobs / f"{job_id}.json").write_text(__import__("json").dumps({
                "job_id": job_id, "owner_id": mcp_owner, "status": "completed",
                "prompt": "ChatGPT generated dragon"
            }))
            mesh = {
                "schema": "monsteria.roblox.mesh.v1", "pivot": [0, 0, 0],
                "parts": [{
                    "name": "Dragon_Body", "vertices": [[0, 0, 0], [1, 0, 0], [0, 1, 0]],
                    "triangles": [[1, 2, 3]], "color": [0.1, 0.2, 0.3], "transparency": 0
                }],
                "stats": {"parts": 1, "vertices": 3, "triangles": 1}
            }
            (assets / f"{job_id}.mesh.json").write_text(__import__("json").dumps(mesh))
            client = TestClient(main.app)
            with patch.object(main, "JOBS", jobs), patch.object(main, "ASSETS", assets), \
                 patch.object(main, "S3", None), patch.object(main, "PAIRING_FILE", pairings):
                response = client.get(
                    f"/api/assets/{job_id}/roblox/export-data",
                    headers={"X-Monsteria-Owner": client_owner}
                )
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(response.json()["job_id"], job_id)
            self.assertEqual(response.json()["parts"][0]["name"], "Dragon_Body")

    def test_signed_token_rejects_wrong_job(self):
        token = create_download_token(str(uuid.uuid4()), str(uuid.uuid4()))
        with self.assertRaises(ValueError):
            verify_download_token(token, str(uuid.uuid4()))

    def test_signed_token_rejects_tampering(self):
        job_id = str(uuid.uuid4())
        token = create_download_token(job_id, str(uuid.uuid4()))
        with self.assertRaises(ValueError):
            verify_download_token(token + "x", job_id)


    def test_revision_prompt_preserves_original_and_adds_change(self):
        prompt = compose_revision_prompt("A green dragon with four legs", "Make the wings wider")
        self.assertIn("A green dragon with four legs", prompt)
        self.assertIn("Make the wings wider", prompt)
        self.assertIn("preserve the existing creature concept", prompt)

    def test_revision_prompt_is_bounded(self):
        prompt = compose_revision_prompt("A" * 2000, "B" * 2000)
        self.assertLessEqual(len(prompt), 3000)
        self.assertIn("REVISION REQUEST", prompt)

    def test_revision_prompt_rejects_too_short_change(self):
        with self.assertRaises(ValueError):
            compose_revision_prompt("A dragon", "no")

    def test_signed_download_serves_only_owned_completed_asset(self):
        owner = str(uuid.uuid4())
        job_id = str(uuid.uuid4())
        with tempfile.TemporaryDirectory() as tmp:
            jobs = Path(tmp) / "jobs"
            assets = Path(tmp) / "assets"
            jobs.mkdir()
            assets.mkdir()
            (jobs / f"{job_id}.json").write_text(
                __import__("json").dumps({
                    "job_id": job_id, "owner_id": owner, "status": "completed"
                })
            )
            asset = assets / f"{job_id}.glb"
            asset.write_bytes(b"monsteria-glb-test")
            token = create_download_token(job_id, owner)
            client = TestClient(main.app)
            with patch.object(main, "JOBS", jobs), patch.object(main, "ASSETS", assets), patch.object(main, "S3", None):
                response = client.get(f"/api/mcp-download/{job_id}?token={token}")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.content, b"monsteria-glb-test")

    def test_native_blender_source_download_for_export_and_blend_formats(self):
        owner = str(uuid.uuid4())
        glb_job = str(uuid.uuid4())
        blend_job = str(uuid.uuid4())
        with tempfile.TemporaryDirectory() as tmp:
            jobs = Path(tmp) / "jobs"
            assets = Path(tmp) / "assets"
            jobs.mkdir()
            assets.mkdir()
            (jobs / f"{glb_job}.json").write_text(__import__("json").dumps({
                "job_id": glb_job, "owner_id": owner, "status": "completed", "format": "glb"
            }))
            (jobs / f"{blend_job}.json").write_text(__import__("json").dumps({
                "job_id": blend_job, "owner_id": owner, "status": "completed", "format": "blend"
            }))
            (assets / f"{glb_job}.source.blend").write_bytes(b"native-source-blend")
            (assets / f"{blend_job}.blend").write_bytes(b"requested-blend-export")
            client = TestClient(main.app)
            headers = {"X-Monsteria-Owner": owner}
            with patch.object(main, "JOBS", jobs), patch.object(main, "ASSETS", assets), patch.object(main, "S3", None):
                glb_source = client.get(f"/api/assets/{glb_job}/source", headers=headers)
                blend_source = client.get(f"/api/assets/{blend_job}/source", headers=headers)
            self.assertEqual(glb_source.status_code, 200)
            self.assertEqual(glb_source.content, b"native-source-blend")
            self.assertEqual(blend_source.status_code, 200)
            self.assertEqual(blend_source.content, b"requested-blend-export")

    def test_exact_keyframe_animation_endpoint_queues_valid_revision(self):
        owner = str(uuid.uuid4())
        job_id = str(uuid.uuid4())
        with tempfile.TemporaryDirectory() as tmp:
            jobs = Path(tmp) / "jobs"
            jobs.mkdir()
            (jobs / f"{job_id}.json").write_text(__import__("json").dumps({
                "job_id": job_id, "owner_id": owner, "status": "completed", "format": "glb"
            }))
            payload = {
                "name": "Car_Drive_And_Wheel_Turn", "format": "glb", "fps": 30,
                "frame_end": 60, "looped": False,
                "keyframes": [
                    {"target_type": "object", "target": "Vehicle_Body", "frame": 1, "location": [0, 0, 0]},
                    {"target_type": "object", "target": "Vehicle_Body", "frame": 60, "location": [0, 0, 12]},
                    {"target_type": "object", "target": "Vehicle_Wheel_FL", "frame": 1, "rotation_degrees": [0, 0, 0]},
                    {"target_type": "object", "target": "Vehicle_Wheel_FL", "frame": 60, "rotation_degrees": [0, 0, 720]}
                ]
            }
            client = TestClient(main.app)
            with patch.object(main, "JOBS", jobs), patch.object(main, "S3", None), patch.object(main.threading, "Thread") as thread, patch.object(main, "save") as save:
                response = client.post(f"/api/jobs/{job_id}/author-animation", json=payload, headers={"X-Monsteria-Owner": owner})
            self.assertEqual(response.status_code, 200, response.text)
            self.assertEqual(response.json()["keyframes"], 4)
            thread.assert_called_once()
            save.assert_called_once()

    def test_exact_keyframe_animation_rejects_out_of_range_frame(self):
        owner = str(uuid.uuid4())
        job_id = str(uuid.uuid4())
        with tempfile.TemporaryDirectory() as tmp:
            jobs = Path(tmp) / "jobs"
            jobs.mkdir()
            (jobs / f"{job_id}.json").write_text(__import__("json").dumps({
                "job_id": job_id, "owner_id": owner, "status": "completed", "format": "glb"
            }))
            payload = {"keyframes": [
                {"target_type": "object", "target": "Body", "frame": 1, "location": [0, 0, 0]},
                {"target_type": "object", "target": "Body", "frame": 999, "location": [0, 0, 1]}
            ], "frame_end": 60}
            client = TestClient(main.app)
            with patch.object(main, "JOBS", jobs), patch.object(main, "S3", None):
                response = client.post(f"/api/jobs/{job_id}/author-animation", json=payload, headers={"X-Monsteria-Owner": owner})
            self.assertEqual(response.status_code, 422)

    def test_signed_download_rejects_other_owner(self):
        owner = str(uuid.uuid4())
        job_id = str(uuid.uuid4())
        other_owner = str(uuid.uuid4())
        with tempfile.TemporaryDirectory() as tmp:
            jobs = Path(tmp) / "jobs"
            assets = Path(tmp) / "assets"
            jobs.mkdir()
            assets.mkdir()
            (jobs / f"{job_id}.json").write_text(
                __import__("json").dumps({
                    "job_id": job_id, "owner_id": other_owner, "status": "completed"
                })
            )
            (assets / f"{job_id}.glb").write_bytes(b"private")
            token = create_download_token(job_id, owner)
            client = TestClient(main.app)
            with patch.object(main, "JOBS", jobs), patch.object(main, "ASSETS", assets), patch.object(main, "S3", None):
                response = client.get(f"/api/mcp-download/{job_id}?token={token}")
            self.assertEqual(response.status_code, 404)

if __name__ == "__main__":
    unittest.main()
