import io
import json
import tempfile
import unittest
import uuid
from pathlib import Path
from fastapi import Request
from unittest.mock import patch
from app import main

class FakeS3:
    def __init__(self):
        self.objects = {}

    def put_object(self, Bucket, Key, Body, **kwargs):
        self.objects[Key] = Body if isinstance(Body, bytes) else Body.read()

    def upload_file(self, filename, bucket, key):
        self.objects[key] = Path(filename).read_bytes()

    def get_object(self, Bucket, Key):
        if Key not in self.objects:
            raise KeyError(Key)
        return {"Body": io.BytesIO(self.objects[Key])}

class DurableStorageTests(unittest.TestCase):
    def test_job_record_can_be_loaded_after_local_cache_is_removed(self):
        fake = FakeS3()
        with tempfile.TemporaryDirectory() as tmp:
            jobs = Path(tmp) / "jobs"
            jobs.mkdir()
            job_id = str(uuid.uuid4())
            record = {"job_id": job_id, "owner_id": str(uuid.uuid4()), "status": "completed"}
            with patch.object(main, "JOBS", jobs), patch.object(main, "S3", fake), patch.object(main, "S3_BUCKET", "test-bucket"):
                main.save(job_id, record)
                (jobs / f"{job_id}.json").unlink()
                self.assertEqual(main.read(job_id), record)

    def test_asset_can_be_downloaded_from_object_storage_after_restart(self):
        fake = FakeS3()
        with tempfile.TemporaryDirectory() as tmp:
            assets = Path(tmp) / "assets"
            assets.mkdir()
            source = Path(tmp) / "creature.glb"
            source.write_bytes(b"monsteria-test-asset")
            asset_id = str(uuid.uuid4())
            with patch.object(main, "ASSETS", assets), patch.object(main, "S3", fake), patch.object(main, "S3_BUCKET", "test-bucket"):
                main.store_asset(asset_id, source)
                data, filename = main.load_asset(asset_id)
                self.assertEqual(data, b"monsteria-test-asset")
                self.assertEqual(filename, f"{asset_id}.glb")


    def test_job_record_write_is_atomic_and_replaces_previous_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            jobs = Path(tmp) / "jobs"
            jobs.mkdir()
            job_id = str(uuid.uuid4())
            target = jobs / f"{job_id}.json"
            target.write_text('{"status":"old"}')
            record = {"job_id": job_id, "status": "completed", "message": "saved"}
            with patch.object(main, "JOBS", jobs), patch.object(main, "S3", None):
                main.save(job_id, record)
            self.assertEqual(json.loads(target.read_text()), record)
            self.assertEqual(list(jobs.glob("*.tmp")), [])
            self.assertEqual([p.name for p in jobs.iterdir()], [target.name])

    def test_failed_atomic_replace_preserves_previous_job_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            jobs = Path(tmp) / "jobs"
            jobs.mkdir()
            job_id = str(uuid.uuid4())
            target = jobs / f"{job_id}.json"
            original = b'{"status":"old"}'
            target.write_bytes(original)
            with (
                patch.object(main, "JOBS", jobs),
                patch.object(main, "S3", None),
                patch.object(main.os, "replace", side_effect=OSError("simulated disk error")),
            ):
                with self.assertRaises(OSError):
                    main.save(job_id, {"job_id": job_id, "status": "completed"})
            self.assertEqual(target.read_bytes(), original)
            self.assertEqual(list(jobs.glob("*.tmp")), [])

    def test_project_round_trip_and_owner_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            projects = Path(tmp) / "projects"
            owner = str(uuid.uuid4())
            other_owner = str(uuid.uuid4())
            project_id = str(uuid.uuid4())
            document = {
                "project_id": project_id,
                "owner_id": owner,
                "name": "Dragon Workshop",
                "scene": {"objects": [{"name": "Dragon", "type": "mesh"}]},
                "format_version": 1,
                "metadata": {"unit": "meters"},
                "created_at": 1.0,
                "updated_at": 1.0,
            }
            with patch.object(main, "PROJECTS", projects), patch.object(main, "S3", None):
                main.save_project(project_id, owner, document)
                self.assertEqual(main.read_project(project_id, owner), document)
                self.assertEqual(main.list_projects(owner), [document])
                with self.assertRaises(Exception) as caught:
                    main.read_project(project_id, other_owner)
                self.assertEqual(getattr(caught.exception, "status_code", None), 404)

    def test_project_api_create_list_update_get_delete(self):
        with tempfile.TemporaryDirectory() as tmp:
            projects = Path(tmp) / "projects"
            with patch.object(main, "SESSION_SECRET", b"test-radin-session-secret-32-bytes-minimum"):
                session = main.issue_project_session()
            owner = session["owner_id"]
            request = Request({
                "type": "http",
                "headers": [(b"authorization", ("Bearer " + session["access_token"]).encode())],
                "client": ("127.0.0.1", 1),
                "method": "POST",
                "path": "/api/projects",
                "query_string": b"",
                "server": ("test", 80),
                "scheme": "http",
            })
            with patch.object(main, "PROJECTS", projects), patch.object(main, "S3", None), patch.object(main, "SESSION_SECRET", b"test-radin-session-secret-32-bytes-minimum"):
                created = main.create_project(
                    main.ProjectDocument(name="Test Scene", scene={"objects": [{"name": "Cube"}]}),
                    request,
                )["project"]
                project_id = created["project_id"]
                self.assertEqual(main.get_projects(request)["projects"][0]["name"], "Test Scene")
                self.assertEqual(main.get_project(project_id, request)["project"]["scene"], {"objects": [{"name": "Cube"}]})
                updated = main.update_project(
                    project_id,
                    main.ProjectDocument(name="Updated Scene", scene={"objects": []}, metadata={"camera": {"zoom": 2}}),
                    request,
                )["project"]
                self.assertEqual(updated["name"], "Updated Scene")
                self.assertEqual(updated["metadata"]["camera"]["zoom"], 2)
                self.assertTrue(main.remove_project(project_id, request)["deleted"])
                with self.assertRaises(Exception) as caught:
                    main.get_project(project_id, request)
                self.assertEqual(getattr(caught.exception, "status_code", None), 404)

    def test_project_is_restored_from_object_storage(self):
        fake = FakeS3()
        with tempfile.TemporaryDirectory() as tmp:
            projects = Path(tmp) / "projects"
            owner = str(uuid.uuid4())
            project_id = str(uuid.uuid4())
            document = {
                "project_id": project_id,
                "owner_id": owner,
                "name": "Cloud Project",
                "scene": {"objects": []},
                "format_version": 1,
                "metadata": {},
                "created_at": 1.0,
                "updated_at": 2.0,
            }
            with patch.object(main, "PROJECTS", projects), patch.object(main, "S3", fake), patch.object(main, "S3_BUCKET", "test-bucket"):
                main.save_project(project_id, owner, document)
                (projects / owner / f"{project_id}.json").unlink()
                self.assertEqual(main.read_project(project_id, owner), document)

    def test_interrupted_local_job_is_marked_failed_on_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            jobs = Path(tmp) / "jobs"
            jobs.mkdir()
            job_id = str(uuid.uuid4())
            record = {"job_id": job_id, "owner_id": str(uuid.uuid4()), "status": "running"}
            (jobs / f"{job_id}.json").write_text(json.dumps(record))
            with patch.object(main, "JOBS", jobs), patch.object(main, "S3", None):
                self.assertEqual(main.recover_interrupted_jobs(), 1)
                recovered = main.read(job_id)
                self.assertEqual(recovered["status"], "failed")
                self.assertIn("worker restarted", recovered["message"])

if __name__ == "__main__":
    unittest.main()
