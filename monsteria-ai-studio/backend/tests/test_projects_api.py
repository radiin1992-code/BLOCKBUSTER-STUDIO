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
        self.owner = str(uuid.uuid4())
        self.other_owner = str(uuid.uuid4())
        self.client = TestClient(app)
        self.patcher = patch.object(main, "PROJECTS", self.project_root)
        self.s3_patcher = patch.object(main, "S3", None)
        self.patcher.start()
        self.s3_patcher.start()

    def tearDown(self):
        self.s3_patcher.stop()
        self.patcher.stop()
        self.temp_dir.cleanup()

    def headers(self, owner=None):
        return {"X-Monsteria-Owner": owner or self.owner}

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

    def test_project_routes_require_a_valid_client_namespace(self):
        missing = self.client.get("/api/projects")
        malformed = self.client.post(
            "/api/projects",
            headers={"X-Monsteria-Owner": "../not-a-uuid"},
            json=self.document(),
        )
        self.assertEqual(missing.status_code, 401)
        self.assertEqual(malformed.status_code, 401)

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
