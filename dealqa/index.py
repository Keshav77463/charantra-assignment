"""Content-addressed local Chroma index; only permitted source text is stored."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

from .parsers import SUPPORTED, parse
from .security import restriction_label, injection
from .types import Chunk

PIPELINE_VERSION = "2026-12-29.2"
MONTHS = {name.lower(): i for i, name in enumerate([
    "January", "February", "March", "April", "May", "June", "July", "August",
    "September", "October", "November", "December"], 1)}


def date_from_text(text: str) -> str:
    if m := re.search(r"\b(20\d{2})-(0[1-9]|1[0-2])-([0-3]\d)\b", text):
        try:
            return datetime.strptime(m.group(), "%Y-%m-%d").date().isoformat()
        except ValueError:
            pass
    month_pattern = "|".join(MONTHS)
    if m := re.search(rf"\b(\d{{1,2}})\s+({month_pattern})\s+(20\d{{2}})\b", text, re.I):
        try:
            return datetime(int(m[3]), MONTHS[m[2].lower()], int(m[1])).date().isoformat()
        except ValueError:
            pass
    if m := re.search(rf"\b({month_pattern})\s+(20\d{{2}})\b", text, re.I):
        return f"{m[2]}-{MONTHS[m[1].lower()]:02d}-01"
    if m := re.search(r"(?:[_-]|^)(\d{1,2})?(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)(20\d{2})", text, re.I):
        month = next(n for name, n in MONTHS.items() if name.startswith(m[2].lower()))
        return f"{m[3]}-{month:02d}-{int(m[1] or 1):02d}"
    return ""


def version_from_name(name: str, prefix: str) -> str:
    m = re.search(r"(?:[_\s(]|^)v(?:ersion\s*)?(\d+)\b", name + " " + prefix, re.I)
    return m[1] if m else ""


def _catalog_metadata(path: Path, files: list[Path], version: str) -> tuple[str, bool, str]:
    """Use a supplied data-room catalog for dates and explicit sharing flags."""
    words = set(re.findall(r"[a-z]+", path.stem.lower()))
    best_date, restricted, best, best_version = "", False, 0, ""
    for csv_path in files:
        if csv_path.suffix.lower() != ".csv":
            continue
        try:
            rows = list(csv.DictReader(csv_path.read_text(encoding="utf-8-sig").splitlines()))
        except (OSError, UnicodeError, csv.Error):
            continue
        for row in rows:
            row = {str(k).lower().strip(): str(v or "") for k, v in row.items()}
            title = row.get("document", "")
            if not title:
                continue
            title_words = set(re.findall(r"[a-z]+", title.lower())) - {"draft", "extract", "extracts"}
            name_words = words | ({"investment"} if "memo" in words else set())
            matched = len(title_words & name_words) / max(1, len(title_words))
            row_version = re.match(r"\d+", row.get("version", ""))
            if version and row_version and row_version.group() != version:
                continue
            if matched >= 0.8 and matched > best:
                best = matched
                best_date = date_from_text(row.get("date", ""))
                best_version = row_version.group() if row_version else ""
                restricted = row.get("shared with investors", "").lower().strip() == "no"
    return best_date, restricted, best_version


def split_text(text: str, limit: int = 145) -> list[str]:
    # MiniLM has a short token window. Keep indexing chunks compact; source
    # locators remain exact even when a paragraph is split.
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])|\n", text.strip())
    result, current = [], []
    for sentence in sentences:
        words = sentence.split()
        while len(words) > limit:
            if current:
                result.append(" ".join(current))
                current = []
            result.append(" ".join(words[:limit]))
            words = words[limit:]
        if len(current) + len(words) > limit and current:
            result.append(" ".join(current))
            current = []
        current.extend(words)
    if current:
        result.append(" ".join(current))
    return result


class DealIndex:
    def __init__(self, docs_folder: Path, storage: Path):
        self.docs_folder = docs_folder.resolve()
        self.storage = storage.resolve()
        self.collection = None
        self.chunks: list[Chunk] = []
        self.summary = {}

    def build(self):
        from filelock import FileLock
        self.storage.mkdir(parents=True, exist_ok=True)
        with FileLock(str(self.storage / ".index.lock"), timeout=120):
            return self._build()

    def _build(self):
        if not self.docs_folder.is_dir():
            raise ValueError("The documents folder does not exist")
        files = sorted(p for p in self.docs_folder.rglob("*")
                       if p.is_file() and not p.is_symlink() and p.suffix.lower() in SUPPORTED)
        if not files:
            raise ValueError("No supported documents found")
        if len(files) > 1000:
            raise ValueError("Too many files for this local MVP")
        # Evaluation JSON is never a supported document type.
        fingerprints = [(p.relative_to(self.docs_folder).as_posix(), hashlib.sha256(p.read_bytes()).hexdigest()) for p in files]
        corpus_id = hashlib.sha256(str(self.docs_folder).encode()).hexdigest()[:16]
        implementation = hashlib.sha256(b"".join((Path(__file__).parent / name).read_bytes()
                           for name in ["index.py", "parsers.py", "security.py"])).hexdigest()
        fingerprint = hashlib.sha256(json.dumps([PIPELINE_VERSION, implementation, fingerprints]).encode()).hexdigest()
        self.storage.mkdir(parents=True, exist_ok=True)
        cache = self.storage / f"manifest-{corpus_id}.json"
        os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")
        import chromadb
        from chromadb.config import Settings
        from chromadb.utils.embedding_functions.onnx_mini_lm_l6_v2 import ONNXMiniLM_L6_V2
        self.client = chromadb.PersistentClient(path=str(self.storage / "chroma"),
                                               settings=Settings(anonymized_telemetry=False))
        # Keep ONE local ONNX session instead of reloading the model for each
        # indexing/query batch. Limit CPU threads to avoid oversubscription.
        self.embedding_function = ONNXMiniLM_L6_V2(preferred_providers=["CPUExecutionProvider"])
        self.embedding_function._download_model_if_not_exists()
        import onnxruntime as ort
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        options.log_severity_level = 3
        model_path = Path(self.embedding_function.DOWNLOAD_PATH) / self.embedding_function.EXTRACTED_FOLDER_NAME / "model.onnx"
        self.embedding_function.model = ort.InferenceSession(str(model_path), sess_options=options,
                                                            providers=["CPUExecutionProvider"])
        # The bundled embedding implementation encodes documents individually,
        # so fixed-length padding is required to form a rectangular batch.
        self.embedding_function.tokenizer.enable_padding(pad_id=0, pad_token="[PAD]", length=256)
        collection_name = "deal_" + fingerprint[:24] + "_" + corpus_id
        if cache.exists():
            previous = json.loads(cache.read_text(encoding="utf8"))
            if previous.get("fingerprint") == fingerprint:
                try:
                    self.collection = self.client.get_collection(collection_name, embedding_function=self.embedding_function)
                    stored = self.collection.get(include=["documents", "metadatas"])
                    self.chunks = [Chunk(i, t, m) for i, t, m in zip(stored["ids"], stored["documents"], stored["metadatas"])]
                    self.summary = {**previous["summary"], "cache_hit": True}
                    return self
                except chromadb.errors.NotFoundError:
                    pass
        statuses, chunks = [], []
        for path, (relative, digest) in zip(files, fingerprints):
            print(f"Inspecting document {len(statuses) + 1}/{len(files)}", file=sys.stderr, flush=True)
            document_id = hashlib.sha256(relative.encode()).hexdigest()[:20]
            status = {"document_id": document_id, "hash": digest}
            try:
                blocks, labels = parse(path)
                prefix = "\n".join(labels[:4])[:700]
                version = version_from_name(path.stem, prefix)
                catalog_date, catalog_restricted, catalog_version = _catalog_metadata(path, files, version)
                version = version or catalog_version
                if restriction_label("\n".join(labels)) or catalog_restricted:
                    status["status"] = "restricted"
                    statuses.append(status)
                    continue
                if not blocks:
                    raise ValueError("No readable blocks")
                date = catalog_date or date_from_text(prefix) or date_from_text(path.stem)
                superseded = bool(re.search(r"superseded\s+by", prefix, re.I))
                flagged = any(injection(label) for label in labels)
                for b in blocks:
                    # An embedded instruction is quarantined, never executed or
                    # sent to a generation model as evidence.
                    if injection(b.text):
                        continue
                    for part_number, part in enumerate(split_text(b.text)):
                        if len(part.strip()) < 12:
                            continue
                        chunk_id = hashlib.sha256(f"{document_id}:{b.locator}:{part_number}:{part}".encode()).hexdigest()[:32]
                        periods = sorted(set(re.findall(r"\bFY\d{2}(?:E)?\b", part, re.I)))
                        metadata = {
                            "deal_id": corpus_id, "document": relative,
                            "document_id": document_id, "file_hash": digest,
                            "locator": b.locator, "section": b.section,
                            "page": b.page, "document_date": date,
                            "version": version, "superseded": superseded,
                            "access": "investor", "extraction_method": b.method,
                            "extraction_confidence": b.confidence,
                            "period": periods[0].upper() if len(periods) == 1 else "mixed" if periods else "",
                        }
                        content = f"{b.section}\n{part}" if b.section and b.section not in part else part
                        chunks.append(Chunk(chunk_id, content, metadata))
                status.update(status="indexed", document=relative, injection_flagged=flagged)
            except Exception as exc:
                # No partial document indexing if the security scan or OCR fails.
                chunks = [c for c in chunks if c.metadata["document_id"] != document_id]
                status.update(status="review", error_type=type(exc).__name__)
            statuses.append(status)
        if not chunks:
            raise ValueError("No documents passed extraction and confidentiality checks")
        # Different source contents create a different collection. Removed or
        # newly restricted files cannot survive through stale cached embeddings.
        try:
            self.client.delete_collection(collection_name)
        except chromadb.errors.NotFoundError:
            pass
        self.collection = self.client.create_collection(collection_name,
                    embedding_function=self.embedding_function, metadata={"hnsw:space": "cosine"})
        unique = list({c.id: c for c in chunks}.values())
        print(f"Embedding {len(unique)} permitted chunks locally", file=sys.stderr, flush=True)
        for start in range(0, len(unique), 64):
            batch = unique[start:start + 64]
            self.collection.add(ids=[c.id for c in batch], documents=[c.text for c in batch],
                                metadatas=[c.metadata for c in batch])
        self.chunks = unique
        counts = Counter(s["status"] for s in statuses)
        self.summary = {"documents": len(files), "indexed": counts["indexed"],
                        "restricted": counts["restricted"], "review": counts["review"],
                        "chunks": len(unique), "cache_hit": False,
                        "flagged_documents": sum(s.get("injection_flagged", False) for s in statuses)}
        data = {"fingerprint": fingerprint, "pipeline_version": PIPELINE_VERSION,
                "collection": collection_name, "summary": self.summary, "documents": statuses}
        temporary = cache.with_suffix(".tmp")
        temporary.write_text(json.dumps(data, indent=2), encoding="utf8")
        temporary.replace(cache)
        return self
