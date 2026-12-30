# Charantra Assignment — Dealroom

A local document Q&A application for investor diligence. It reads a mixed deal
folder, retrieves permitted evidence, and returns answers with source citations.
The repository contains the implementation, frontend, tests and evaluation
runner. **The private assignment pack and its answer keys are not included.**

## Features

- PDF, scanned PDF, Word, Excel, Markdown, CSV and text ingestion.
- Local OCR, source locators, document dates/versions and confidentiality checks.
- Persistent ChromaDB embeddings with BM25 keyword retrieval and rank fusion.
- Default offline extractive answers; optional Groq or OpenAI generation.
- Browser views for questions, cited/retrieved passages, permitted documents and
  live development checks, including keyboard and mobile support.
- Strict model-output schemas, source-quote validation and arithmetic checks.
- Windows Credential Manager setup for Groq; credentials never enter frontend
  storage or the repository.

## Setup

Tested on Windows with Python 3.14.2. Install dependencies in a virtual environment:

```powershell
git clone https://github.com/Keshav77463/charantra-assignment.git
cd charantra-assignment
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The first indexing run may download the local MiniLM and RapidOCR model files.
Restore the private materials from your authorized local assignment copy:

```text
data/
  deal_pack/           # Original deal documents
  dev_questions.json   # Supplied development questions
  dev_answers.json     # Supplied expected facts, scoring only
evals/
  evaluate.py          # Tracked evaluation runner
  questions.json       # Private additional development questions
  expected.json        # Private additional expected facts
```

The input directories and private labels are gitignored. Keep the original
assignment instructions and source pack outside the repository's tracked files.

## Browser interface

```powershell
.\.venv\Scripts\python.exe web.py
```

Open **http://127.0.0.1:8000**. The service listens only on the local machine.

- **Ask the deal room:** choose all permitted sources or one document, inspect
  citations/passages, and copy or export the answer.
- **Documents:** browse and search extracted permitted source text.
- **Test suite:** run the privately restored question sets with live results.

Local extraction is the default. Model generation requires an explicitly
configured provider and selection in the answer-mode dropdown.

## Required batch interface

```powershell
.\.venv\Scripts\python.exe ask.py data/deal_pack data/dev_questions.json output/answers.json
```

Input questions are a JSON list of objects with string `id` and `question`
fields. Answers contain `id`, `answer`, `answerable`, and citations with `doc`
and `locator`. Run metadata is written beside the output as `.run.json`.

Interactive terminal:

```powershell
.\.venv\Scripts\python.exe chat.py
```

## Optional Groq generation

On Windows, enter a key through the local hidden prompt:

```powershell
.\.venv\Scripts\python.exe configure_llm.py
```

The helper verifies model access and saves the key in Windows Credential Manager.
Only non-secret settings are written under the ignored `storage/` directory.
The browser detects the saved configuration without a server restart. The
default Groq model is `openai/gpt-oss-120b`; `openai/gpt-oss-20b` is also supported.

```powershell
.\.venv\Scripts\python.exe ask.py data/deal_pack data/dev_questions.json output/groq_answers.json --backend groq
```

Environment configuration is documented in `.env.example`; that file contains
placeholders, not credentials. `.env` files are not automatically loaded.
OpenAI generation is available with `OPENAI_API_KEY`, `OPENAI_MODEL`, and
`--backend openai`. Never commit a key, index or extracted document text.

## Architecture

```mermaid
flowchart TD
    A[Private source files] --> B[Format-aware parsing and local OCR]
    B --> C[Confidentiality and instruction checks]
    C -->|Permitted content| D[Source-located text chunks and metadata]
    D --> E[Local MiniLM embeddings and ChromaDB]
    Q[Question] --> F[Metadata filters and dense/BM25 retrieval]
    E --> F
    F --> G[Local extraction or configured LLM]
    G --> H[Source, numeric and arithmetic validation]
    H --> I[Answer with citations]
```

| Component | Implementation |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Web service | Python, FastAPI, Uvicorn |
| Retrieval | ChromaDB, local MiniLM/ONNX, BM25 |
| Documents | PyMuPDF, python-docx, ZIP/XML spreadsheet parsing |
| OCR | RapidOCR |
| Optional generation | Groq/OpenAI through the OpenAI SDK |
| Checks | unittest, FastAPI TestClient, Playwright |

## Validation

The unit/integration suite uses independently constructed synthetic fixtures and
runs without the private assignment pack:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The current suite has **46 passing automated tests**, including eight metric
regression tests. The implementation session also recorded browser
checks for questions, citations, OCR sources, scoped retrieval, JSON export,
live test runs, keyboard navigation and mobile layout.

With the private question/answer files restored:

```powershell
.\.venv\Scripts\python.exe evals/evaluate.py --questions data/dev_questions.json --expected data/dev_answers.json --output output/dev_evaluation.json
.\.venv\Scripts\python.exe evals/evaluate.py --output output/additional_evaluation.json
```

Development checks recorded **20/20 supplied** and **26/26 additional** passes.
Both sets informed development; these are **not held-out accuracy estimates**.
Scoring checks answerability, expected fact strings, allowed source locators
and specified conflict language. It does not prove every claim is correct.
The 60-question runtime check repeated the supplied set with distinct IDs and
finished in approximately four minutes including indexing; it was a load check.

### Evaluation metrics

The JSON report and CLI now separate several measurements:

- **Answerability precision, recall and F1:** positive means the question can
  be answered from permitted documents. These measure the decision to answer,
  not the truth of every generated claim. The confusion matrix is included.
- **Required-fact recall:** matched expected fact-string groups divided by all
  required groups. Extra unsupported statements are not scored by this metric.
- **Citation locator validity and coverage:** references resolve to the permitted
  index and answered questions have references. This is not semantic entailment.
- **Document Hit@K and MRR@K:** presence/rank of a listed supporting document
  among the top K distinct source documents from a separate retrieval pass.
- **Listed-source precision/recall@K:** overlap with the reference document list.
  These are annotation-overlap proxies because `expected_docs` is non-exhaustive
  and may list interchangeable sources. They are not true chunk-relevance scores.

```powershell
python evals/evaluate.py --questions data/dev_questions.json --expected data/dev_answers.json --output output/dev_evaluation_metrics.json --retrieval-k 5
```

On the supplied development set, the local baseline recorded TP=16, TN=4,
FP=0 and FN=0: answerability precision/recall/F1 were each 1.0. Document Hit@5
was 1.0 and MRR@5 was 0.8594 across 16 source-annotated questions. Listed-source
overlap precision/recall@5 were 0.35/0.875; unlisted retrieved sources can still
be relevant. Citation locators were valid for 22/22 emitted references.

These are in-sample, local-extraction results. The additional set has only
three questions with source-document annotations, so its retrieval metrics do
not describe all 26 questions. True chunk precision and answer-claim precision
need additional relevance/claim annotations or manual evaluation. Undefined
ratios are reported as `null`; missing and malformed predictions are reported
separately and fail strict checks.

For browser checks, restore the private data, start `web.py`, install optional
test dependencies with `python -m pip install -r requirements-dev.txt`, and run
`python tests/browser_smoke.py`. The script uses Google Chrome on Windows.

## Limitations

- Local answering is sentence/row extraction, with limited multi-step reasoning.
- Version/conflict handling depends on retrieved evidence and available dates.
- Excel assumes simple tables; cached formula values are not recalculated.
- Access labels and prompt-injection checks are heuristics. Image-bearing Word
  documents require review; uncertain parsing/OCR is excluded.
- Model quote/numeric checks do not establish full semantic entailment.
- Groq integration is tested with mocks. No live-model accuracy is claimed by
  the recorded development results.
- This is a local interview MVP; deployment would need authentication and
  server-enforced authorization.

See `PROJECT_README.md` for implementation details and `WORKLOG.md` for the
AI-assisted development record. No candidate-only authorship is implied.
