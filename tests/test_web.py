"""HTTP boundaries for the local UI, without loading documents or a model."""
from types import SimpleNamespace
from pathlib import Path
import unittest

from fastapi.testclient import TestClient
from web import create_app


class WebBoundaryTests(unittest.TestCase):
    def setUp(self):
        from fastapi import HTTPException
        class FakeWorkspace:
            ready = True
            loading = False
            jobs = {}
            documents = [{"id":"allowed", "name":"public.pdf"}]
            def require_ready(self): pass
            def status(self): return {"ready":True}
            def load(self): pass
            def document(self, document_id):
                raise HTTPException(404, "Document not found in the permitted index.")
            def ask(self, payload):
                return {"answer":"Source-supported result", "answerable":True, "citations":[]}
        self.client = TestClient(create_app(workspace=FakeWorkspace()))

    def test_only_frontend_assets_are_served(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/assets/app.js").status_code, 200)
        self.assertEqual(self.client.get("/data/deal_pack/private_notes.md").status_code, 404)
        self.assertEqual(self.client.get("/assets/../data/deal_pack/private_notes.md").status_code, 404)
        self.assertEqual(self.client.get("/PROJECT_README.md").status_code, 404)

    def test_unknown_or_restricted_document_id_is_not_exposed(self):
        response = self.client.get("/api/documents/not-permitted")
        self.assertEqual(response.status_code, 404)

    def test_document_listing_uses_permitted_index_only(self):
        self.assertEqual(self.client.get("/api/documents").json()["documents"], [{"id":"allowed", "name":"public.pdf"}])

    def test_cross_origin_mutation_is_rejected(self):
        response = self.client.post("/api/ask", json={"question":"What is revenue?"}, headers={"Origin":"https://another-site.example"})
        self.assertEqual(response.status_code, 403)

    def test_untrusted_host_is_rejected(self):
        self.assertEqual(self.client.get("/api/status", headers={"Host":"untrusted.example"}).status_code, 400)

    def test_invalid_backend_and_empty_question_are_rejected(self):
        self.assertEqual(self.client.post("/api/ask", json={"question":"","backend":"local"}).status_code, 422)
        self.assertEqual(self.client.post("/api/ask", json={"question":"Revenue?","backend":"other"}).status_code, 422)


if __name__ == "__main__":
    unittest.main()
