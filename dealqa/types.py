from dataclasses import dataclass, field
from typing import Any


@dataclass
class Block:
    text: str
    locator: str
    section: str = ""
    page: int = 0
    method: str = "text"
    confidence: float = 1.0


@dataclass
class Chunk:
    id: str
    text: str
    metadata: dict[str, Any]


@dataclass
class Evidence:
    chunk: Chunk
    score: float = 0.0


@dataclass
class Answer:
    answer: str
    answerable: bool
    citations: list[dict[str, str]] = field(default_factory=list)

    def output(self, question_id: str) -> dict:
        return {"id": question_id, "answer": self.answer,
                "answerable": self.answerable, "citations": self.citations}
