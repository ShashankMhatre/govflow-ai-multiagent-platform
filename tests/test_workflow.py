import os
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import jwt
from fastapi.testclient import TestClient

from govflow.api import create_app
from govflow.gates import evaluate, inspect_code
from govflow.models import Run, Stage
from govflow.providers import DemoProvider
from govflow.storage import Conflict, Store

SECRET = "fictional-test-secret-which-is-not-a-real-key"
REQUIREMENT = {"requirement": "Create a fictional permit application system for submission, review and tracking."}


def token(subject="dev", roles=("developer",), **extra):
    claims = {"sub": subject, "roles": list(roles), "iss": "govflow-local",
              "aud": "govflow-local-api", "exp": datetime.now(UTC) + timedelta(minutes=5)}
    claims.update(extra)
    return {"Authorization": "Bearer " + jwt.encode(claims, SECRET, algorithm="HS256")}


class DangerousProvider(DemoProvider):
    async def run(self, stage, context):
        if stage == Stage.DEVELOPMENT:
            return {"files": {"candidate.py": "eval('3+4')"}}
        return await super().run(stage, context)


class MissingCoverageProvider(DemoProvider):
    async def run(self, stage, context):
        if stage == Stage.TESTING:
            return {"cases": ["submit"]}
        return await super().run(stage, context)


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env = patch.dict(os.environ, {"GOVFLOW_AUTH_MODE": "local", "GOVFLOW_LOCAL_SECRET": SECRET})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.store = Store("sqlite:///" + str(Path(self.tmp.name) / "test.db"))
        self.client = TestClient(create_app(self.store, DemoProvider()))
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)

    def create(self, client=None):
        response = (client or self.client).post("/runs", json=REQUIREMENT, headers=token())
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def approve(self, run, client=None, decision=True, actor="reviewer"):
        return (client or self.client).post(f"/runs/{run['id']}/approval",
            headers=token(actor, ("reviewer",)), json={"decision": decision, "comment": "Reviewed artifact"})

    def test_seven_stages_two_checkpoints(self):
        run = self.create()
        self.assertEqual(run["status"], "architecture_approval")
        self.assertEqual(set(run["artifacts"]), {"requirements", "architecture"})
        response = self.approve(run)
        self.assertEqual(response.status_code, 200)
        output = response.json()
        self.assertEqual(output["status"], "release_approval")
        self.assertTrue(output["artifacts"]["security_gate"]["passed"])
        score = output["artifacts"]["benchmark"]
        self.assertEqual(score["passed"], score["total"])
        self.assertEqual(score["total"], 16)
        self.assertEqual(sum(e["kind"] == "stage_completed" for e in output["events"]), 7)
        final = self.approve(output)
        self.assertEqual(final.json()["status"], "approved")
        self.assertEqual(final.json()["revision"], 2)
        self.assertEqual(self.approve(final.json()).status_code, 409)

    def test_rejected(self):
        run = self.create()
        response = self.approve(run, decision=False)
        self.assertEqual(response.json()["status"], "rejected")
        self.assertNotIn("development", response.json()["artifacts"])

    def test_self_approval_denied(self):
        run = self.create()
        self.assertEqual(self.approve(run, actor="dev").status_code, 403)

    def test_cross_owner_hidden(self):
        run = self.create()
        self.assertEqual(self.client.get(f"/runs/{run['id']}", headers=token("other")).status_code, 404)
        self.assertEqual(self.client.get(f"/runs/{run['id']}", headers=token("reviewer", ("reviewer",))).status_code, 200)

    def test_role_required(self):
        self.assertEqual(self.client.post("/runs", json=REQUIREMENT, headers=token("x", ("reviewer",))).status_code, 403)

    def test_unauthenticated_and_wrong_audience(self):
        self.assertEqual(self.client.post("/runs", json=REQUIREMENT).status_code, 401)
        self.assertEqual(self.client.post("/runs", json=REQUIREMENT, headers=token(aud="wrong")).status_code, 401)

    def test_expired_token(self):
        self.assertEqual(self.client.post("/runs", json=REQUIREMENT,
            headers=token(exp=datetime.now(UTC) - timedelta(seconds=5))).status_code, 401)

    def test_durable_reopen(self):
        run = self.create()
        new_store = Store(self.store.url)
        self.assertEqual(new_store.get(run["id"]).status, "architecture_approval")

    def test_optimistic_concurrency(self):
        run = Run(owner="a", requirement="test", provider="demo")
        self.store.create(run)
        first, second = self.store.get(run.id), self.store.get(run.id)
        self.store.save(first, 0)
        with self.assertRaises(Conflict):
            self.store.save(second, 0)

    def test_security_blocks(self):
        with TestClient(create_app(self.store, DangerousProvider())) as client:
            run = self.create(client)
            output = self.approve(run, client).json()
            self.assertEqual(output["status"], "blocked")
            self.assertNotIn("release", output["artifacts"])

    def test_benchmark_blocks(self):
        with TestClient(create_app(self.store, MissingCoverageProvider())) as client:
            output = self.approve(self.create(client), client).json()
            self.assertEqual(output["status"], "blocked")
            self.assertFalse(output["artifacts"]["benchmark"]["gate_passed"])

    def test_code_policy(self):
        self.assertTrue(inspect_code({"../bad.py": "pass"}))
        self.assertTrue(inspect_code({"broken.py": "if:"}))
        self.assertTrue(inspect_code({"shell.py": "import subprocess"}))
        self.assertFalse(inspect_code({"safe.py": "print('hello')"}))

    def test_empty_eval_fails(self):
        self.assertEqual(evaluate({})["score"], 0)
