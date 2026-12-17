import json
import tempfile
import unittest
import uuid
from collections import defaultdict, deque
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import main
from app.main import app

class MeshEditApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client=TestClient(app)

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.jobs=Path(self.temp.name)/"jobs"
        self.jobs.mkdir()
        self.owner=str(uuid.uuid4())
        self.job_id=str(uuid.uuid4())
        (self.jobs/f"{self.job_id}.json").write_text(json.dumps({
            "job_id":self.job_id,"owner_id":self.owner,"status":"completed",
            "prompt":"A detailed fantasy dragon","format":"fbx"
        }))

    def tearDown(self):
        self.temp.cleanup()

    def test_edit_requires_original_owner(self):
        with patch.object(main,"JOBS",self.jobs):
            response=self.client.post(
            f"/api/jobs/{self.job_id}/edit",
                headers={"X-Monsteria-Owner":str(uuid.uuid4())},
                json={"edits":[{"object":"Head","action":"geometry_scale","value":[1.2,1,1]}]}
            )
        self.assertEqual(response.status_code,404)

    def test_edit_rejects_invalid_geometry_scale(self):
        with patch.object(main,"JOBS",self.jobs):
            response=self.client.post(
                f"/api/jobs/{self.job_id}/edit",
                headers={"X-Monsteria-Owner":self.owner},
                json={"edits":[{"object":"Head","action":"geometry_scale","value":[9,1,1]}]}
            )
        self.assertEqual(response.status_code,422)

    def test_edit_queues_private_revision_and_preserves_original(self):
        class FakeThread:
            def __init__(self,target,args,daemon=True):
                self.target=target
                self.args=args
            def start(self):
                pass
        with patch.object(main,"JOBS",self.jobs), \
             patch.object(main,"CREATE_EVENTS",defaultdict(deque)), \
             patch.object(main.threading,"Thread",FakeThread):
            response=self.client.post(
                f"/api/jobs/{self.job_id}/edit",
                headers={"X-Monsteria-Owner":self.owner},
                json={"edits":[
                    {"object":"Head","action":"geometry_scale","value":[1.2,1.0,1.0]},
                    {"object":"Head","action":"material_color","value":"#AA33FF"}
                ]}
            )
        self.assertEqual(response.status_code,200)
        result=response.json()
        self.assertEqual(result["revision_of"],self.job_id)
        self.assertEqual(result["edit_count"],2)
        new_id=result["job_id"]
        saved=json.loads((self.jobs/f"{new_id}.json").read_text())
        original=json.loads((self.jobs/f"{self.job_id}.json").read_text())
        self.assertEqual(saved["status"],"queued")
        self.assertEqual(saved["revision_of"],self.job_id)
        self.assertEqual(original["status"],"completed")
        self.assertEqual(saved["edit_operations"][1]["value"],"#AA33FF")

if __name__=="__main__":
    unittest.main()
