"""Hybrid dense/BM25 retrieval with explicit source filters and date awareness."""
from __future__ import annotations

import re
from collections import defaultdict

from .types import Evidence

STOP = set("a an the is was were are be been being what which who how when where why of for to in on at by from with and or does do did has have had it its their this that these those company business please tell me about can you give show much many now current latest total together before round percentage percent share through came already as per according document documents say said".split())
SYNONYMS = {
    "audits": "auditor audit statutory", "auditor": "audit statutory",
    "auditing": "auditor audit statutory", "audited": "auditor audit",
    "headquarters": "headquartered founded", "based": "headquartered headquarters",
    "cac": "customer acquisition cost", "cmo": "chief medical officer",
    "valuation": "pre money valuation", "raising": "raise raising series amount",
    "insurers": "insurer cashless", "partners": "partner hospital",
    "founders": "founder cap table holding", "ownership": "holding cap table",
    "satisfaction": "satisfaction nps score", "ticket": "minimum ticket",
    "employees": "staff employees full time", "staff": "employees full time",
}


def tokens(text: str, expand: bool = False) -> list[str]:
    raw = re.findall(r"[a-z]+\d*[a-z]*|\d+(?:\.\d+)?", text.lower().replace("non-participating", "non participating"))
    words = []
    for word in raw:
        if word not in STOP:
            words.append(word[:-1] if len(word) > 4 and word.endswith("s") and not word.endswith("ss") else word)
            if expand and word in SYNONYMS:
                words.extend(tokens(SYNONYMS[word]))
    return words


def historical(question: str) -> bool:
    return bool(re.search(r"\b(?:earlier|older|old|previous|original|superseded|september|v1|draft v\d|version\s*1)\b", question, re.I))


class Retriever:
    def __init__(self, index):
        from rank_bm25 import BM25Okapi
        self.index = index
        self.chunks = index.chunks
        self.by_id = {c.id: c for c in self.chunks}
        self.bm25 = BM25Okapi([tokens(c.text) for c in self.chunks])

    def retrieve(self, question: str, limit: int = 16) -> list[Evidence]:
        where = {"access": "investor"}
        named = {c.metadata["document"] for c in self.chunks
                 if c.metadata["document"].lower() in question.lower()}
        q = question.lower()
        requested_files = re.findall(r"[\w.-]+\.(?:pdf|docx|xlsx|md|csv|txt)\b", q)
        if requested_files and not named:
            return []
        if not named:
            types = [phrase for phrase in ["teaser", "investment memo", "financial model", "term sheet", "auditor letter", "board minutes"]
                     if phrase in q]
            if types:
                named = {c.metadata["document"] for c in self.chunks
                         if any(all(word in c.metadata["document"].lower().replace("_", " ") for word in phrase.split()) for phrase in types)}
                if not named:
                    return []
        # Explicit version requests select that version without deleting history.
        version = re.search(r"\b(?:v|version\s*)(\d+)\b", question, re.I)
        if version:
            matches = {c.metadata["document"] for c in self.chunks if c.metadata["version"] == version[1]}
            named = named & matches if named else matches
            if not named:
                return []
        if re.search(r"\b(?:draft|teaser|memo|call|according|reported)\b", q):
            from .index import MONTHS
            months = [number for month, number in MONTHS.items() if re.search(r"\b" + month + r"\b", q)]
            if len(months) == 1:
                matches = {c.metadata["document"] for c in self.chunks
                           if c.metadata["document_date"] and int(c.metadata["document_date"][5:7]) == months[0]}
                named = named & matches if named else matches
                if not named:
                    return []
        if named:
            where = {"$and": [where, {"document": {"$in": sorted(named)}}]}
        if m := re.search(r"\bpage\s+(\d+)\b", question, re.I):
            base = where.get("$and", [where])
            where = {"$and": base + [{"page": int(m[1])}]}
        dense = self.index.collection.query(query_texts=[question], n_results=min(35, len(self.chunks)),
                                            where=where, include=["distances"])
        dense_ids = dense["ids"][0]
        scores = self.bm25.get_scores(tokens(question, expand=True))
        allowed = [i for i, c in enumerate(self.chunks)
                   if (not named or c.metadata["document"] in named)
                   and (not re.search(r"\bpage\s+(\d+)\b", question, re.I)
                        or c.metadata["page"] == int(re.search(r"\bpage\s+(\d+)\b", question, re.I)[1]))]
        lexical = sorted(allowed, key=lambda i: scores[i], reverse=True)[:45]
        fused = defaultdict(float)
        for rank, cid in enumerate(dense_ids):
            fused[cid] += 1 / (30 + rank)
        for rank, i in enumerate(lexical):
            if scores[i] > 0:
                fused[self.chunks[i].id] += 1 / (30 + rank)
        if re.search(r"hospital.*partners?|partners?.*hospital", q):
            city_names = {m[1].strip() for c in self.chunks
                          if (m := re.search(r"\bCity:\s*([^|\n]+)", c.text))}
            if not any(re.search(r"\b" + re.escape(city) + r"\b", question, re.I) for city in city_names):
                for i in allowed:
                    chunk = self.chunks[i]
                    if re.search(r"(?:works?\s+with\s+\d+\s+hospital partners|takes us to\s+\d+)", chunk.text, re.I):
                        fused[chunk.id] += .09
        ranked = sorted(fused, key=lambda cid: fused[cid], reverse=True)
        result, per_doc = [], defaultdict(int)
        for cid in ranked:
            chunk = self.by_id[cid]
            if per_doc[chunk.metadata["document"]] >= 5:
                continue
            result.append(Evidence(chunk, fused[cid]))
            per_doc[chunk.metadata["document"]] += 1
            if len(result) >= limit:
                break
        return result
