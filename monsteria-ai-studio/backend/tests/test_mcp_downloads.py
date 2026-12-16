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
