import unittest
import uuid
from unittest.mock import patch
from botocore.exceptions import ClientError
from fastapi import HTTPException
from fastapi.testclient import TestClient
from app.main import app

class ApiSecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_plan_preview_requires_session(self):
        response = self.client.post("/api/plan", json={"prompt": "a detailed fantasy dragon"})
        self.assertEqual(response.status_code, 401)

    def test_plan_preview_returns_validated_procedural_plan(self):
        from app import main
        owner = str(uuid.uuid4())
        with patch.object(main, "ai_plan", return_value=({
            "species": "dragon", "body_segments": 6, "legs": 4, "wing_pairs": 1,
            "antennae": True, "horns": True, "tail": True, "shell_markings": "ridges",
            "armor_spikes": False, "primary_color": "green", "accent_color": "gold",
            "body_shape": "long", "style": "fantasy", "design_summary": "Preview dragon"
        }, "procedural")) as planner:
            response = self.client.post(
                "/api/plan",
                headers={"X-Monsteria-Owner": owner},
                json={"prompt": "a detailed fantasy dragon", "detail": "Very High"}
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["planner"], "procedural")
        self.assertFalse(response.json()["ai_configured"])
        self.assertTrue(response.json()["build_required"])
        self.assertEqual(response.json()["plan"]["species"], "dragon")
        planner.assert_called_once()

    def test_agent_requires_session(self):
        response = self.client.post("/api/agent", json={"prompt": "a detailed fantasy dragon"})
        self.assertEqual(response.status_code, 401)

    def test_agent_fallback_queues_real_build_without_openai_key(self):
        import os
        from app import main
        owner = str(uuid.uuid4())
        job = {"job_id": str(uuid.uuid4()), "status": "queued"}
        plan = {
            "species": "dragon", "body_segments": 6, "legs": 4, "wing_pairs": 1,
            "antennae": True, "horns": True, "tail": True, "shell_markings": "ridges",
            "armor_spikes": False, "primary_color": "green", "accent_color": "gold",
            "body_shape": "long", "style": "fantasy", "design_summary": "Agent fallback dragon"
        }
        with (
            patch.object(main, "ai_plan", return_value=(plan, "procedural")),
            patch.object(main, "enqueue_build", return_value=job) as enqueue,
            patch.dict(os.environ, {"OPENAI_API_KEY": ""}),
        ):
            response = self.client.post(
                "/api/agent",
                headers={"X-Monsteria-Owner": owner},
                json={"prompt": "a detailed fantasy dragon", "detail": "Very High", "format": "glb"}
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["agent"], "procedural_fallback")
        self.assertEqual(response.json()["job"], job)
        enqueue.assert_called_once()

    def test_agent_executes_openai_function_call_to_start_blender_job(self):
        import json
        import os
        from unittest.mock import MagicMock
        from app import main
        owner = str(uuid.uuid4())
        job = {"job_id": str(uuid.uuid4()), "status": "queued"}
        plan = {
            "species": "dragon", "body_segments": 6, "legs": 4, "wing_pairs": 1,
            "antennae": True, "horns": True, "tail": True, "shell_markings": "ridges",
            "armor_spikes": False, "primary_color": "green", "accent_color": "gold",
            "body_shape": "long", "style": "fantasy", "design_summary": "Tool-called dragon"
        }
        tool_response = {"output": [{
            "type": "function_call", "call_id": "call_create_1", "name": "create_model",
            "arguments": json.dumps({"prompt": "a detailed fantasy dragon", "detail": "Very High", "format": "glb"})
        }]}
        final_response = {"output": [{
            "type": "message", "content": [{"type": "output_text", "text": "Your dragon build has been queued."}]
        }]}
        def fake_open(*args, **kwargs):
            payload = tool_response if fake_open.calls == 0 else final_response
            fake_open.calls += 1
            response = MagicMock()
            response.__enter__.return_value = response
            response.__exit__.return_value = False
            response.read.return_value = json.dumps(payload).encode()
            return response
        fake_open.calls = 0
        with (
            patch.object(main, "ai_plan", return_value=(plan, "procedural")),
            patch.object(main, "enqueue_build", return_value=job) as enqueue,
            patch.object(main.urllib.request, "urlopen", side_effect=fake_open),
            patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}),
        ):
            response = self.client.post(
                "/api/agent",
                headers={"X-Monsteria-Owner": owner},
                json={"prompt": "a detailed fantasy dragon", "detail": "Very High", "format": "glb"}
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["agent"], "openai_tool_agent")
        self.assertIn("queued", response.json()["message"])
        self.assertEqual(response.json()["job"], job)
        enqueue.assert_called_once()
        self.assertEqual(fake_open.calls, 2)

    def test_agent_dispatches_validated_mesh_edit_tool(self):
        import json
        import os
        from unittest.mock import MagicMock
        from app import main
        owner = str(uuid.uuid4())
        source_job = str(uuid.uuid4())
        new_job = {"job_id": str(uuid.uuid4()), "status": "queued", "revision_of": source_job}
        tool_response = {"output": [{
            "type": "function_call", "call_id": "call_edit_1", "name": "edit_mesh",
            "arguments": json.dumps({
                "job_id": source_job,
                "edits": [{"object": "Body", "action": "geometry_scale", "value": [1.1, 1.1, 1.1]}],
                "format": "glb"
            })
        }]}
        final_response = {"output": [{
            "type": "message", "content": [{"type": "output_text", "text": "Mesh revision queued."}]
        }]}
        def fake_open(*args, **kwargs):
            payload = tool_response if fake_open.calls == 0 else final_response
            fake_open.calls += 1
            response = MagicMock()
            response.__enter__.return_value = response
            response.__exit__.return_value = False
            response.read.return_value = json.dumps(payload).encode()
            return response
        fake_open.calls = 0
        with (
            patch.object(main, "edit_job", return_value=new_job) as edit,
            patch.object(main.urllib.request, "urlopen", side_effect=fake_open),
            patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}),
        ):
            response = self.client.post(
                "/api/agent",
                headers={"X-Monsteria-Owner": owner},
                json={"prompt": "make my existing model larger", "detail": "High", "format": "glb"}
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["job"], new_job)
        edit.assert_called_once()
        self.assertEqual(edit.call_args.args[0], source_job)
        self.assertEqual(edit.call_args.args[1]["edits"][0]["action"], "geometry_scale")
        self.assertEqual(edit.call_args.args[2].headers["x-monsteria-owner"], owner)

    def test_build_creation_requires_session(self):
        response = self.client.post("/api/jobs", json={"prompt": "a detailed beetle creature"})
        self.assertEqual(response.status_code, 401)

    def test_history_requires_session(self):
        response = self.client.get("/api/jobs")
        self.assertEqual(response.status_code, 401)

    def test_history_is_available_to_valid_session(self):
        response = self.client.get("/api/jobs", headers={"X-Monsteria-Owner": str(uuid.uuid4())})
        self.assertEqual(response.status_code, 200)
        self.assertIn("jobs", response.json())

    def test_job_status_requires_session(self):
        response = self.client.get(f"/api/jobs/{uuid.uuid4()}")
        self.assertEqual(response.status_code, 401)

    def test_asset_download_requires_session(self):
        response = self.client.get(f"/api/assets/{uuid.uuid4()}/download")
        self.assertEqual(response.status_code, 401)

    def test_authenticated_missing_asset_is_not_found(self):
        response = self.client.get(
            f"/api/assets/{uuid.uuid4()}/download",
            headers={"X-Monsteria-Owner": str(uuid.uuid4())}
        )
        self.assertEqual(response.status_code, 404)

    def test_build_rejects_invalid_preview_plan_before_queueing(self):
        import tempfile
        from pathlib import Path
        from app import main
        owner = str(uuid.uuid4())
        with tempfile.TemporaryDirectory() as tmp, patch.object(main, "JOBS", Path(tmp)):
            response = self.client.post(
                "/api/jobs",
                headers={"X-Monsteria-Owner": owner},
                json={
                    "prompt": "a detailed fantasy dragon",
                    "plan_override": {"species": "dragon", "unexpected": True}
                }
            )
            self.assertEqual(response.status_code, 422)
            self.assertEqual(list(Path(tmp).glob("*.json")), [])

    def test_build_rejects_extra_fields(self):
        response = self.client.post(
            "/api/jobs",
            headers={"X-Monsteria-Owner": str(uuid.uuid4())},
            json={"prompt": "a detailed beetle creature", "unexpected": True}
        )
        self.assertEqual(response.status_code, 422)



    def test_build_plan_requires_owner_session(self):
        response = self.client.get(f"/api/jobs/{uuid.uuid4()}/plan")
        self.assertEqual(response.status_code, 401)

    def test_build_plan_is_private_and_available_to_owner(self):
        import json
        import tempfile
        from pathlib import Path
        from app import main

        owner = str(uuid.uuid4())
        job_id = str(uuid.uuid4())
        other_owner = str(uuid.uuid4())
        with tempfile.TemporaryDirectory() as tmp:
            jobs = Path(tmp) / "jobs"
            plans = Path(tmp) / "plans"
            jobs.mkdir()
            plans.mkdir()
            (jobs / f"{job_id}.json").write_text(json.dumps({
                "job_id": job_id, "owner_id": owner, "status": "completed",
                "planner": "procedural", "design_summary": "A test dragon"
            }))
            (plans / f"{job_id}.json").write_text(json.dumps({
                "species": "dragon", "legs": 4, "wing_pairs": 1
            }))
            with patch.object(main, "JOBS", jobs), patch.object(main, "PLANS", plans), patch.object(main, "S3", None):
                denied = self.client.get(f"/api/jobs/{job_id}/plan", headers={"X-Monsteria-Owner": other_owner})
                allowed = self.client.get(f"/api/jobs/{job_id}/plan", headers={"X-Monsteria-Owner": owner})
        self.assertEqual(denied.status_code, 404)
        self.assertEqual(allowed.status_code, 200)
        self.assertEqual(allowed.json()["plan"]["species"], "dragon")


    def test_customize_requires_owner_and_completed_build(self):
        owner = str(uuid.uuid4())
        job_id = str(uuid.uuid4())
        response = self.client.post(
            f"/api/jobs/{job_id}/customize",
            headers={"X-Monsteria-Owner": str(uuid.uuid4())},
            json={"changes": {"primary_color": "purple"}}
        )
        self.assertEqual(response.status_code, 404)

    def test_customize_rejects_unknown_design_fields(self):
        from app import main
        import json
        import tempfile
        from pathlib import Path
        owner = str(uuid.uuid4())
        job_id = str(uuid.uuid4())
        plan = {
            "species": "dragon", "body_segments": 6, "legs": 4, "wing_pairs": 1,
            "antennae": True, "horns": True, "tail": True, "shell_markings": "ridges",
            "armor_spikes": False, "primary_color": "green", "accent_color": "gold",
            "body_shape": "long", "style": "fantasy", "design_summary": "test dragon"
        }
        with tempfile.TemporaryDirectory() as tmp:
            jobs = Path(tmp) / "jobs"; plans = Path(tmp) / "plans"
            jobs.mkdir(); plans.mkdir()
            (jobs / f"{job_id}.json").write_text(json.dumps({
                "job_id": job_id, "owner_id": owner, "status": "completed",
                "prompt": "A detailed fantasy dragon", "format": "fbx", "detail": "Very High"
            }))
            (plans / f"{job_id}.json").write_text(json.dumps(plan))
            with patch.object(main, "JOBS", jobs), patch.object(main, "PLANS", plans), patch.object(main, "S3", None):
                response = self.client.post(
                    f"/api/jobs/{job_id}/customize",
                    headers={"X-Monsteria-Owner": owner},
                    json={"changes": {"unknown_mesh_magic": True}}
                )
        self.assertEqual(response.status_code, 422)


    def test_customize_creates_private_revision_with_exact_plan_override(self):
        from app import main
        import json
        import tempfile
        from pathlib import Path
        from collections import defaultdict, deque

        owner = str(uuid.uuid4())
        job_id = str(uuid.uuid4())
        plan = {
            "species": "dragon", "body_segments": 6, "legs": 4, "wing_pairs": 1,
            "antennae": True, "horns": True, "tail": True, "shell_markings": "ridges",
            "armor_spikes": False, "primary_color": "green", "accent_color": "gold",
            "body_shape": "long", "style": "fantasy", "design_summary": "test dragon"
        }
        class FakeThread:
            def __init__(self, target, args, daemon=True):
                self.target, self.args = target, args
            def start(self):
                pass

        with tempfile.TemporaryDirectory() as tmp:
            jobs = Path(tmp) / "jobs"; plans = Path(tmp) / "plans"
            jobs.mkdir(); plans.mkdir()
            (jobs / f"{job_id}.json").write_text(json.dumps({
                "job_id": job_id, "owner_id": owner, "status": "completed",
                "prompt": "A detailed fantasy dragon", "format": "fbx", "detail": "Very High"
            }))
            (plans / f"{job_id}.json").write_text(json.dumps(plan))
            with patch.object(main, "JOBS", jobs), patch.object(main, "PLANS", plans), \
                 patch.object(main, "S3", None), patch.object(main, "CREATE_EVENTS", defaultdict(deque)), \
                 patch.object(main.threading, "Thread", FakeThread):
                response = self.client.post(
                    f"/api/jobs/{job_id}/customize",
                    headers={"X-Monsteria-Owner": owner},
                    json={"changes": {"primary_color": "purple", "legs": 6}}
                )
                self.assertEqual(response.status_code, 200)
                new_id = response.json()["job_id"]
                saved = json.loads((jobs / f"{new_id}.json").read_text())
        self.assertEqual(response.json()["revision_of"], job_id)
        self.assertEqual(saved["customized_fields"], ["legs", "primary_color"])
        self.assertEqual(saved["status"], "queued")



    def test_live_studio_export_is_owned_by_paired_mcp_session(self):
        import json
        import tempfile
        from pathlib import Path
        from app import main

        client_owner = str(uuid.uuid4())
        mcp_owner = str(uuid.uuid4())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pairings = root / "pairings.json"
            pairings.write_text(json.dumps({
                "codes": {},
                "clients": {client_owner: {"mcp_owner": mcp_owner, "paired_at": 1}}
            }))
            saved = []
            with (
                patch.object(main, "PAIRING_FILE", pairings),
                patch.object(main, "ASSETS", root),
                patch.object(main, "S3", None),
                patch.object(main, "save", side_effect=lambda key, record: saved.append(record)),
            ):
                response = self.client.post(
                    "/api/studio/export",
                    headers={"X-Monsteria-Owner": client_owner, "Content-Type": "model/gltf-binary"},
                    content=b"glTF" + bytes([2,0,0,0,16,0,0,0]) + b"test"
                )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(saved[0]["owner_id"], mcp_owner)
            self.assertEqual(saved[0]["status"], "completed")

    def test_live_studio_export_rejects_unpaired_workspace(self):
        import json
        import tempfile
        from pathlib import Path
        from app import main

        client_owner = str(uuid.uuid4())
        with tempfile.TemporaryDirectory() as tmp:
            pairings = Path(tmp) / "pairings.json"
            pairings.write_text(json.dumps({"codes": {}, "clients": {}}))
            with patch.object(main, "PAIRING_FILE", pairings):
                response = self.client.post(
                    "/api/studio/export",
                    headers={"X-Monsteria-Owner": client_owner, "Content-Type": "model/gltf-binary"},
                    content=b"glTF" + bytes([2,0,0,0,16,0,0,0]) + b"test"
                )
        self.assertEqual(response.status_code, 403)

    def test_studio_inbox_ack_preserves_commands_and_execution_results(self):
        import json
        import tempfile
        from pathlib import Path
        from app import main

        client_owner = str(uuid.uuid4())
        mcp_owner = str(uuid.uuid4())
        first_id = str(uuid.uuid4())
        second_id = str(uuid.uuid4())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inbox = root / "inbox"
            inbox.mkdir()
            pairings = root / "pairings.json"
            pairings.write_text(json.dumps({
                "codes": {},
                "clients": {client_owner: {"mcp_owner": mcp_owner, "paired_at": 1}}
            }))
            queue = inbox / (client_owner + ".json")
            queue.write_text(json.dumps([
                {"command_id": first_id, "type": "scene_command", "action": "create_primitive"},
                {"command_id": second_id, "type": "scene_command", "action": "set_camera"}
            ]))
            with (
                patch.object(main, "STUDIO_INBOX", inbox),
                patch.object(main, "PAIRING_FILE", pairings),
                patch.object(main, "ACCESS_TOKEN", "test-mcp-secret"),
            ):
                headers = {"X-Monsteria-Owner": client_owner}
                pending = self.client.get("/api/studio/inbox", headers=headers)
                self.assertEqual(pending.status_code, 200)
                self.assertEqual(len(pending.json()["items"]), 2)
                self.assertTrue(queue.exists(), "Reading the inbox must not delete commands")

                acknowledged = self.client.post(
                    "/api/studio/inbox/ack",
                    headers=headers,
                    json={
                        "command_ids": [first_id],
                        "results": [{
                            "command_id": first_id,
                            "ok": True,
                            "message": "Created ChatGPT_cube"
                        }]
                    }
                )
                self.assertEqual(acknowledged.status_code, 200)
                self.assertEqual(acknowledged.json()["acknowledged"], 1)
                remaining = self.client.get("/api/studio/inbox", headers=headers)
                self.assertEqual([x["command_id"] for x in remaining.json()["items"]], [second_id])

                state = self.client.get(
                    "/api/mcp/studio/state",
                    headers={"X-Monsteria-Owner": mcp_owner, "X-Monsteria-MCP-Key": "test-mcp-secret"}
                )
                self.assertEqual(state.status_code, 200)
                self.assertTrue(state.json()["paired"])
                self.assertEqual(state.json()["command_results"][0]["command_id"], first_id)
                self.assertTrue(state.json()["command_results"][0]["ok"])

                snapshot = self.client.post(
                    "/api/studio/state",
                    headers=headers,
                    json={"objects": [{"name": "ChatGPT_cube", "type": "Mesh"}], "camera": {}}
                )
                self.assertEqual(snapshot.status_code, 200)
                saved_state = json.loads((inbox / (client_owner + ".state.json")).read_text())
                self.assertEqual(saved_state["command_results"][0]["command_id"], first_id)

    def test_s3_missing_asset_formats_are_skipped(self):
        from app import main

        class FakeS3:
            def get_object(self, **kwargs):
                if kwargs["Key"].endswith(".fbx"):
                    raise ClientError(
                        {"Error": {"Code": "NoSuchKey"}, "ResponseMetadata": {"HTTPStatusCode": 404}},
                        "GetObject"
                    )
                if kwargs["Key"].endswith(".glb"):
                    import io
                    return {"Body": io.BytesIO(b"valid-glb")}
                raise AssertionError("Unexpected format lookup")

        asset_id = str(uuid.uuid4())
        with patch.object(main, "S3", FakeS3()), patch.object(main, "S3_BUCKET", "test-bucket"):
            content, filename = main.load_asset(asset_id)
        self.assertEqual(content, b"valid-glb")
        self.assertEqual(filename, f"{asset_id}.glb")

    def test_s3_storage_errors_return_service_unavailable(self):
        from app import main

        class BrokenS3:
            def get_object(self, **kwargs):
                raise ClientError(
                    {"Error": {"Code": "AccessDenied"}, "ResponseMetadata": {"HTTPStatusCode": 403}},
                    "GetObject"
                )

        with patch.object(main, "S3", BrokenS3()), patch.object(main, "S3_BUCKET", "test-bucket"):
            with self.assertRaises(HTTPException) as error:
                main.load_asset(str(uuid.uuid4()))
        self.assertEqual(error.exception.status_code, 503)

if __name__ == "__main__":
    unittest.main()
