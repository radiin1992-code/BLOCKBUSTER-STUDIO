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
