import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from govflow.permit_service import create_permit_app
from test_workflow import SECRET, token


class PermitTests(unittest.TestCase):
    def setUp(self):
        patcher = patch.dict(os.environ, {"GOVFLOW_AUTH_MODE": "local", "GOVFLOW_LOCAL_SECRET": SECRET})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.client = TestClient(create_permit_app())
        self.applicant = token("citizen-a", ("applicant",))
        self.reviewer = token("reviewer-a", ("reviewer",))

    def submit(self):
        response = self.client.post("/permits", headers=self.applicant, json={"description": "Fictional shed permit"})
        self.assertEqual(response.status_code, 201)
        return response.json()["id"]

    def test_submit_track_review(self):
        permit = self.submit()
        self.assertEqual(self.client.get(f"/permits/{permit}", headers=self.applicant).json()["status"], "submitted")
        response = self.client.post(f"/permits/{permit}/review", headers=self.reviewer,
                                    json={"decision": "approved", "reason": "Meets fictional criteria"})
        self.assertEqual(response.json()["status"], "approved")
        self.assertEqual(self.client.get(f"/permits/{permit}", headers=self.applicant).json()["status"], "approved")
        self.assertEqual(self.client.post(f"/permits/{permit}/review", headers=self.reviewer,
            json={"decision": "rejected", "reason": "Duplicate decision"}).status_code, 409)

    def test_cross_owner_denied(self):
        permit = self.submit()
        self.assertEqual(self.client.get(f"/permits/{permit}", headers=token("other", ("applicant",))).status_code, 404)

    def test_self_review_denied(self):
        permit = self.submit()
        self.assertEqual(self.client.post(f"/permits/{permit}/review",
            headers=token("citizen-a", ("applicant", "reviewer")),
            json={"decision": "approved", "reason": "Self review"}).status_code, 403)

    def test_unauthenticated(self):
        self.assertEqual(self.client.post("/permits", json={"description": "Fictional request"}).status_code, 401)

    def test_applicant_cannot_review(self):
        permit = self.submit()
        self.assertEqual(self.client.post(f"/permits/{permit}/review", headers=self.applicant,
            json={"decision": "approved", "reason": "Not allowed"}).status_code, 403)
