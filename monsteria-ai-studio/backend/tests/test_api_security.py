import unittest
import uuid
from fastapi.testclient import TestClient
from app.main import app

class ApiSecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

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

    def test_build_rejects_extra_fields(self):
        response = self.client.post(
            "/api/jobs",
            headers={"X-Monsteria-Owner": str(uuid.uuid4())},
            json={"prompt": "a detailed beetle creature", "unexpected": True}
        )
        self.assertEqual(response.status_code, 422)

if __name__ == "__main__":
    unittest.main()
