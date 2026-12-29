"""Local browser interface. Run: python web.py"""
from __future__ import annotations

import argparse
import json
import os
import threading
import time
import uuid
from collections import defaultdict
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from dealqa.answers import LocalAnswerer, OpenAIAnswerer, GroqAnswerer, MISSING
from dealqa.credentials import groq_available, groq_settings
from dealqa.index import DealIndex
from dealqa.retrieval import Retriever
from dealqa.security import question_refusal
from dealqa.types import Answer

ROOT = Path(__file__).resolve().parent


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1, max_length=12000)
    document_id: str | None = None
    backend: Literal["local", "openai", "groq"] = "local"


class TestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    suite: Literal["development", "additional"] = "development"


class Workspace:
    def __init__(self, docs: Path, storage: Path, deal_name: str):
        self.docs, self.storage, self.deal_name = docs, storage, deal_name
        self.ready = False
        self.loading = False
        self.error = None
        self.lock = threading.RLock()
        self.job_lock = threading.Lock()
        self.index = self.retriever = self.local = self.model = None
        self.groq_model = None
        self.documents = []
        self.jobs = {}

    def load(self):
        with self.lock:
            self.loading, self.ready, self.error = True, False, None
            try:
                self.index = DealIndex(self.docs, self.storage).build()
                self.retriever = Retriever(self.index)
                self.local = LocalAnswerer(self.retriever)
                self.model = None
                self.groq_model = None
                groups = defaultdict(list)
                for chunk in self.index.chunks:
                    groups[chunk.metadata["document_id"]].append(chunk)
                self.documents = []
                for did, chunks in groups.items():
                    m = chunks[0].metadata
                    self.documents.append({
                        "id": did, "name": m["document"],
                        "type": Path(m["document"]).suffix[1:].upper(),
                        "date": m["document_date"], "version": m["version"],
                        "chunks": len(chunks),
                        "pages": len({c.metadata["page"] for c in chunks if c.metadata["page"]}),
                        "ocr": any(c.metadata["extraction_method"] == "ocr" for c in chunks),
                        "superseded": m["superseded"],
                    })
                self.documents.sort(key=lambda d: d["name"])
                self.ready = True
            except Exception:
                # Avoid exposing file paths or confidential parsing context.
                self.error = "The document index could not be loaded. Check the server terminal and retry."
                import traceback
                traceback.print_exc()
            finally:
                self.loading = False

    def require_ready(self):
        if not self.ready:
            raise HTTPException(503, self.error or "The document index is still preparing. Try again shortly.")

    def status(self):
        return {"ready": self.ready, "loading": self.loading,
                "error": self.error, "deal_name": self.deal_name,
                "summary": self.index.summary if self.ready else None,
                "model_available": bool(os.environ.get("OPENAI_API_KEY") and os.environ.get("OPENAI_MODEL")),
                "groq_available": groq_available()}

    def document(self, document_id: str):
        self.require_ready()
        item = next((d for d in self.documents if d["id"] == document_id), None)
        if item is None:
            raise HTTPException(404, "Document not found in the permitted index.")
        return item

    @staticmethod
    def passage(chunk):
        m = chunk.metadata
        return {"id": chunk.id, "document_id": m["document_id"],
                "document": m["document"], "locator": m["locator"],
                "text": chunk.text, "date": m["document_date"],
                "version": m["version"], "method": m["extraction_method"],
                "superseded": m["superseded"]}

    def ask(self, payload: AskRequest):
        self.require_ready()
        question = payload.question.strip()
        if not question:
            raise HTTPException(422, "Enter a question before asking.")
        with self.lock:
            self.require_ready()
            started = time.perf_counter()
            selected = self.document(payload.document_id) if payload.document_id else None
            query = f"According to {selected['name']}, {question}" if selected else question
            evidence = [] if question_refusal(question) else self.retriever.retrieve(query)
            if payload.backend == "groq":
                if not groq_available():
                    raise HTTPException(409, "Groq is not configured. Run python configure_llm.py in your terminal, then retry.")
                settings = groq_settings()
                if self.groq_model is None or self.groq_model.revision != settings["revision"]:
                    self.groq_model = GroqAnswerer(self.retriever)
                answer = self.groq_model.answer(query)
            elif payload.backend == "openai":
                if not (os.environ.get("OPENAI_API_KEY") and os.environ.get("OPENAI_MODEL")):
                    raise HTTPException(409, "Model generation is not configured. Use local extraction or configure the server environment.")
                if self.model is None:
                    self.model = OpenAIAnswerer(self.retriever)
                answer = self.model.answer(query)
            else:
                answer = self.local.answer(question, evidence=evidence)
            if selected and any(c["doc"] != selected["name"] for c in answer.citations):
                answer = Answer(MISSING, False)
            if answer.answerable and not answer.citations:
                answer = Answer(MISSING, False)
            cited = []
            for c in answer.citations:
                matches = [chunk for chunk in self.index.chunks
                           if chunk.metadata["document"] == c["doc"] and chunk.metadata["locator"] == c["locator"]]
                if not matches:
                    raise HTTPException(500, "An answer had an invalid source reference. Please retry.")
                cited.append({**c, "document_id": matches[0].metadata["document_id"],
                              "passages": [self.passage(chunk) for chunk in matches]})
            return {"id": uuid.uuid4().hex, "question": question,
                    "answer": answer.answer, "answerable": answer.answerable,
                    "refused": question_refusal(question), "citations": cited,
                    "evidence": [self.passage(e.chunk) for e in evidence[:8]],
                    "elapsed_seconds": round(time.perf_counter() - started, 3),
                    "backend": payload.backend}

    def start_tests(self, suite: str):
        self.require_ready()
        with self.job_lock:
            if any(j["status"] == "running" for j in self.jobs.values()):
                raise HTTPException(409, "A test run is already active. Wait for it or stop it first.")
            path = ROOT / ("data/dev_questions.json" if suite == "development" else "evals/questions.json")
            questions = json.loads(path.read_text(encoding="utf8"))
            job_id = uuid.uuid4().hex
            self.jobs[job_id] = {"id": job_id, "suite": suite, "status": "running", "total": len(questions),
                                 "completed": 0, "passed": 0, "results": [], "cancel": False}
            threading.Thread(target=self._run_tests, args=(job_id, questions), daemon=True).start()
            return {"id": job_id}

    def _run_tests(self, job_id, questions):
        from evals.evaluate import evaluate
        started = time.perf_counter()
        job = self.jobs[job_id]
        labels_path = ROOT / ("data/dev_answers.json" if job["suite"] == "development" else "evals/expected.json")
        try:
            for question in questions:
                if job["cancel"]:
                    break
                result = self.ask(AskRequest(question=question["question"]))
                # Label access happens after the service returns its answer.
                labels = json.loads(labels_path.read_text(encoding="utf8"))
                label = next(l for l in labels if l["id"] == question["id"])
                locators = {(c.metadata["document"], c.metadata["locator"]) for c in self.index.chunks}
                evaluation = evaluate([{"id": question["id"], **{k: result[k] for k in ["answer", "answerable", "citations"]}}], [label], locators)
                scored = evaluation["results"][0]
                with self.job_lock:
                    job["results"].append({"id": question["id"], "question": question["question"],
                        "pass": scored["pass"], "reasons": scored["reasons"],
                        "expected": [group[0] for group in label.get("key_facts", [])],
                        "expected_answerable": label["answerable"], "response": result})
                    job["completed"] += 1
                    job["passed"] += int(scored["pass"])
            with self.job_lock:
                job["status"] = "stopped" if job["cancel"] else "completed"
                job["elapsed_seconds"] = round(time.perf_counter() - started, 3)
        except Exception:
            with self.job_lock:
                job["status"] = "error"
                job["error"] = "The test run stopped unexpectedly. Check the server terminal."
            import traceback
            traceback.print_exc()


def create_app(docs: Path = ROOT / "data/deal_pack", storage: Path = ROOT / "storage",
               deal_name: str = "Lumora Home Health", workspace=None):
    service = workspace or Workspace(docs, storage, deal_name)

    @asynccontextmanager
    async def lifespan(app):
        threading.Thread(target=service.load, daemon=True).start()
        yield

    app = FastAPI(title="Deal workspace", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.workspace = service
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])

    @app.middleware("http")
    async def browser_boundary(request: Request, call_next):
        if request.method == "POST":
            origin = request.headers.get("origin")
            if origin and urlparse(origin).netloc != request.headers.get("host"):
                return JSONResponse({"detail": "Cross-origin requests are not accepted."}, status_code=403)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/")
    def home():
        return FileResponse(ROOT / "frontend/index.html")

    @app.get("/api/status")
    def status():
        return service.status()

    @app.get("/api/documents")
    def documents():
        service.require_ready()
        return {"documents": service.documents}

    @app.get("/api/documents/{document_id}")
    def document(document_id: str):
        item = service.document(document_id)
        with service.lock:
            return {"document": item, "passages": [service.passage(c) for c in service.index.chunks
                                                    if c.metadata["document_id"] == document_id]}

    @app.post("/api/ask")
    def ask(payload: AskRequest):
        try:
            return service.ask(payload)
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(502, "The answer could not be completed. Try local extraction or check the server configuration.")

    @app.post("/api/reindex")
    def reindex():
        if service.loading or any(j["status"] == "running" for j in service.jobs.values()):
            raise HTTPException(409, "Wait for the current index or test run to finish.")
        service.ready, service.loading = False, True
        threading.Thread(target=service.load, daemon=True).start()
        return {"status": "loading"}

    @app.post("/api/tests")
    def start_tests(payload: TestRequest):
        return service.start_tests(payload.suite)

    @app.get("/api/tests/{job_id}")
    def test_status(job_id: str):
        with service.job_lock:
            job = service.jobs.get(job_id)
            if not job:
                raise HTTPException(404, "Test run not found.")
            return {k: v for k, v in job.items() if k != "cancel"}

    @app.post("/api/tests/{job_id}/stop")
    def stop_tests(job_id: str):
        with service.job_lock:
            if job_id not in service.jobs:
                raise HTTPException(404, "Test run not found.")
            service.jobs[job_id]["cancel"] = True
        return {"status": "stopping"}

    app.mount("/assets", StaticFiles(directory=ROOT / "frontend"), name="assets")
    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Start the local deal Q&A browser interface")
    parser.add_argument("--docs", type=Path, default=ROOT / "data/deal_pack")
    parser.add_argument("--storage", type=Path, default=ROOT / "storage")
    parser.add_argument("--deal-name", default="Lumora Home Health")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    import uvicorn
    uvicorn.run(create_app(args.docs, args.storage, args.deal_name), host="127.0.0.1", port=args.port)
