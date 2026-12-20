import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import main
from app.main import app


class ProjectApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.project_root = Path(self.temp_dir.name) / "projects"
        self.client = TestClient(app)
        self.patcher = patch.object(main, "PROJECTS", self.project_root)
        self.s3_patcher = patch.object(main, "S3", None)
        self.secret_patcher = patch.object(main, "SESSION_SECRET", b"test-radin-session-secret-32-bytes-minimum")
        self.patcher.start()
        self.s3_patcher.start()
        self.secret_patcher.start()
        self.sessions = {}
        self.owner = self.new_session()["owner_id"]
        self.other_owner = self.new_session()["owner_id"]

    def tearDown(self):
        self.secret_patcher.stop()
        self.s3_patcher.stop()
        self.patcher.stop()
        self.temp_dir.cleanup()

    def new_session(self):
        response = self.client.post("/api/session")
        self.assertEqual(response.status_code, 200)
        session = response.json()
        self.sessions[session["owner_id"]] = session["access_token"]
        return session

    def headers(self, owner=None):
        owner = owner or self.owner
        token = self.sessions.get(owner)
        if token is None:
            raise AssertionError("No signed test session for owner")
        return {"Authorization": "Bearer " + token}

    def document(self, name="Test Scene", scene=None):
        return {
            "name": name,
            "scene": scene if scene is not None else {
                "format": "monsteria-project",
                "objects": [{"name": "Cube", "position": [0, 0, 0]}],
            },
            "format_version": 1,
            "metadata": {"source": "unit-test"},
        }

    def test_create_list_get_update_and_delete_project(self):
        created = self.client.post(
            "/api/projects", headers=self.headers(), json=self.document()
        )
        self.assertEqual(created.status_code, 200)
        project = created.json()["project"]
        project_id = project["project_id"]
        self.assertEqual(project["name"], "Test Scene")
        self.assertEqual(project["owner_id"], self.owner)

        listed = self.client.get("/api/projects", headers=self.headers())
        self.assertEqual(listed.status_code, 200)
        self.assertEqual([item["project_id"] for item in listed.json()["projects"]], [project_id])

        opened = self.client.get(
            f"/api/projects/{project_id}", headers=self.headers()
        )
        self.assertEqual(opened.status_code, 200)
        self.assertEqual(opened.json()["project"]["scene"]["objects"][0]["name"], "Cube")

        updated = self.client.post(
            f"/api/projects/{project_id}",
            headers=self.headers(),
            json=self.document(
                name="Updated Scene",
                scene={"objects": [{"name": "Dragon"}]},
            ),
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["project"]["name"], "Updated Scene")
        self.assertEqual(
            updated.json()["project"]["scene"]["objects"][0]["name"], "Dragon"
        )
        self.assertEqual(
            updated.json()["project"]["created_at"], project["created_at"]
        )

        deleted = self.client.post(
            f"/api/projects/{project_id}/delete", headers=self.headers()
        )
        self.assertEqual(deleted.status_code, 200)
        self.assertTrue(deleted.json()["deleted"])
        missing = self.client.get(
            f"/api/projects/{project_id}", headers=self.headers()
        )
        self.assertEqual(missing.status_code, 404)

    def test_projects_are_isolated_between_client_namespaces(self):
        created = self.client.post(
            "/api/projects", headers=self.headers(), json=self.document()
        )
        project_id = created.json()["project"]["project_id"]

        denied_get = self.client.get(
            f"/api/projects/{project_id}", headers=self.headers(self.other_owner)
        )
        denied_update = self.client.post(
            f"/api/projects/{project_id}",
            headers=self.headers(self.other_owner),
            json=self.document(name="Attempted overwrite"),
        )
        denied_delete = self.client.post(
            f"/api/projects/{project_id}/delete",
            headers=self.headers(self.other_owner),
        )
        other_list = self.client.get(
            "/api/projects", headers=self.headers(self.other_owner)
        )

        self.assertEqual(denied_get.status_code, 404)
        self.assertEqual(denied_update.status_code, 404)
        self.assertEqual(denied_delete.status_code, 404)
        self.assertEqual(other_list.json()["projects"], [])

        original = self.client.get(
            f"/api/projects/{project_id}", headers=self.headers()
        )
        self.assertEqual(original.json()["project"]["name"], "Test Scene")

    def test_project_routes_require_a_signed_session(self):
        missing = self.client.get("/api/projects")
        forged = self.client.get(
            "/api/projects",
            headers={"Authorization": "Bearer " + self.owner + ".9999999999.not-a-signature"},
        )
        spoofed_legacy_header = self.client.get(
            "/api/projects", headers={"X-Monsteria-Owner": self.owner}
        )
        self.assertEqual(missing.status_code, 401)
        self.assertEqual(forged.status_code, 401)
        self.assertEqual(spoofed_legacy_header.status_code, 401)

    def test_cloud_projects_fail_closed_without_server_secret(self):
        with patch.object(main, "SESSION_SECRET", b""):
            session = self.client.post("/api/session")
            projects = self.client.get("/api/projects", headers=self.headers())
        self.assertEqual(session.status_code, 503)
        self.assertEqual(projects.status_code, 503)

    def test_expired_signed_session_is_rejected(self):
        import time
        owner = str(uuid.uuid4())
        expires = int(time.time()) - 1
        message = f"{owner}.{expires}"
        import hmac
        import hashlib
        signature = hmac.new(main.SESSION_SECRET, message.encode(), hashlib.sha256).hexdigest()
        response = self.client.get(
            "/api/projects",
            headers={"Authorization": f"Bearer {message}.{signature}"},
        )
        self.assertEqual(response.status_code, 401)

    def test_project_id_must_be_a_uuid(self):
        response = self.client.get(
            "/api/projects/not-a-project-id", headers=self.headers()
        )
        self.assertEqual(response.status_code, 404)

    def test_project_document_is_limited_to_five_megabytes(self):
        response = self.client.post(
            "/api/projects",
            headers=self.headers(),
            json=self.document(scene={"payload": "x" * (5 * 1024 * 1024)}),
        )
        self.assertEqual(response.status_code, 413)
        self.assertEqual(list(self.project_root.rglob("*.json")), [])

    def test_project_request_rejects_unknown_fields(self):
        payload = self.document()
        payload["unexpected"] = True
        response = self.client.post(
            "/api/projects", headers=self.headers(), json=payload
        )
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
