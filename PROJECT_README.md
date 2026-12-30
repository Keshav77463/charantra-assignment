# Deal Q&A interview MVP

A local investor question-answering service over a folder of deal documents.
The original assignment pack is private and is not included. See README.md for
the local-only input directory layout.

## Run on this laptop

Open PowerShell and run:

For the browser platform:

```powershell
Set-Location charantra-assignment
python web.py
```

Open **http://127.0.0.1:8000**. The server binds only to the local machine and is
started by the command above. Ctrl+C stops that instance.

- **Ask the deal room:** ask a question, choose all sources or one document,
  inspect cited and retrieved passages, copy the answer or save answer JSON.
- **Documents:** browse permitted files, filter by type/name, read extracted
  passages, and ask a question scoped to a document.
- **Test suite:** run either question set with live progress, expand expected
  fact checks, inspect any generated answer, and download results. These runs
  always use local extraction.

The browser does not serve the original data folder or display restricted
document names. API keys remain in the server environment; no key-entry form or
browser credential storage is used. Refresh the index after changing local
source files. Session history lives in page memory and clears on reload.

For the original command-line interface:

```powershell
Set-Location charantra-assignment
python ask.py data/deal_pack data/dev_questions.json output/answers.json
python chat.py
```

One question without an interactive session:

```powershell
python chat.py --question "What was FY26 net revenue?"
```

The default backend is **local extractive answering**. It runs without an API
key or a paid model. It retrieves evidence using Chroma and BM25, then selects
source sentences and spreadsheet rows. This is not a locally running generative
LLM. An optional OpenAI backend is available below.

## Setup on another machine

Tested here with Windows, Python 3.14.2, and the versions in `requirements.txt`.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe ask.py data/deal_pack data/dev_questions.json output/answers.json
```

The first use may download the MiniLM embedding model and RapidOCR models.
After models are cached, local answering does not require an external API.
No document pack was uploaded to a model service during implementation/testing.

## Architecture

```mermaid
flowchart TD
    A[Source files] --> B[Parse text, tables, headers, footers; local OCR]
    B --> C[Confidentiality and embedded-instruction checks]
    C -->|Permitted content| D[Chunks with source locators and metadata]
    C -->|Restricted or unreadable| X[Exclude or review]
    D --> E[Local MiniLM embeddings]
    E --> F[(Persistent local ChromaDB)]
    Q[Question] --> G[Explicit document/version/page filters]
    G --> H[Dense and BM25 retrieval; rank fusion]
    F --> H
    H --> I[Local extraction or optional model generation]
    I --> J[Evidence references and arithmetic checks]
    J --> K[Answer JSON and run statistics]
```

Storage:

- `data/deal_pack/`: untouched source files; never serve this directory directly
  to an investor-facing frontend.
- `storage/chroma/`: text, 384-dimensional local embeddings, source metadata.
- `storage/manifest-*.json`: file hashes, processing status, current collection.
  Restricted/reviewed entries retain opaque IDs and statuses, not their text.
- `storage/api_usage.jsonl`: optional provider usage ledger; no prompts/keys.
- `output/`: predictions, run metadata, evaluation reports.
- `data/dev_answers.json` and `evals/expected.json`: scorer-only answer keys.
  JSON is not an ingestible source format, so these files cannot enter retrieval.

Chunk metadata includes deal ID, document ID, relative filename, source locator,
section, page, date/version when available, file hash, fiscal period when clear,
extraction method/confidence, and access classification.

## Important behavior

- PDFs retain page numbers. Scans use local RapidOCR.
- Word retains section/paragraph or table-row locators. All Word header/footer
  XML parts are inspected, including first/even-page variants.
  Word files containing embedded images are excluded for visual review because
  this parser cannot reliably inspect access markings inside those images.
- Excel is parsed as OOXML with sheet/cell ranges. Formulas are never executed;
  missing cached formula values are marked unavailable.
- Text/Markdown/CSV retain line locators. An index row marked not shared is
  omitted rather than exposing a restricted entry through a public catalog.
- Access labels are checked before any text is embedded. Incidental prose such
  as `internal medicine` is not an access label.
- A failed extraction is excluded for review. It is not silently treated as an
  empty, successfully processed source.
- The content fingerprint selects the active collection. Changed/removed/newly
  restricted files cannot remain in active retrieval through a stale cache.
  Old derived collections may remain on local disk; this is not secure erasure.
  Each CLI invocation uses a source snapshot; restart the interactive demo after
  changing documents or their access markings.
- Explicit filename, version, month/document-type, and PDF page requests narrow
  retrieval. A missing requested source returns no evidence.
- Historical drafts are retained. Current questions favor newer evidence and
  surface a differing earlier figure when it is retrieved and comparable.
- Local founder-holding sums use Decimal arithmetic over cited cap-table rows.
- Refusals contain no restricted filenames, quotes, or citations.

## Evaluation and validation

```powershell
python evals/evaluate.py --questions data/dev_questions.json --expected data/dev_answers.json --output output/dev_evaluation.json
python evals/evaluate.py --output output/own_evaluation.json
python -m unittest discover -s tests -v
```

Development results during implementation:

| Set | Local score |
|---|---:|
| Supplied questions | 20/20 |
| 26 additional questions in `evals/` | 26/26 |

These are development scores, not held-out performance. The implementation was
iterated against both sets. The scorer checks answerability, required fact
strings, valid permitted source locators, expected supporting documents when
specified, and conflict acknowledgement. It does **not** establish full semantic
entailment, complete answers, or resistance to every prompt injection.

Behavioral tests construct another fictional deal and check access labels,
footer restrictions, prompt injection, unknown metrics, citation locators,
cache invalidation, and isolation between folders. Provider behavior is tested
with mocks; no live provider request has been made without a configured key.
The automated suite contains **46 passing tests**, including HTTP boundaries,
Groq transport, secure credential storage, equivalent decimal figures, city
subtotal regressions and eight metric-scoring tests.

The evaluator reports answerability precision/recall/F1 and its confusion matrix,
required-fact recall, citation locator validity/coverage, and document-level
Hit@K/MRR@K. Its listed-source precision/recall@K fields are reference-overlap
proxies, since source lists are not exhaustive and do not annotate relevant
individual chunks. Retrieval is measured in a separate local pass after all
answers are generated. These metrics are available in CLI/JSON evaluation
reports; the browser test table continues to show strict per-question checks.
Browser tests additionally exercise desktop/mobile questions, linked citations,
scanned-source reading, scoped questions, JSON downloads and both live test sets:

```powershell
# Optional browser test dependencies:
python -m pip install playwright httpx
# A running python web.py is required. The test uses installed Google Chrome.
python tests/browser_smoke.py
```

First measured full indexing plus 20 local questions: **226.349 seconds**.
The 60-question timing batch (three copies of the supplied set with distinct
IDs), including a fresh index build, completed in **237.469 seconds**. This is
a runtime/load check, not 60 independent accuracy questions.
Cached runs reuse the stored embeddings. Local API usage/cost is **USD 0**;
this excludes the laptop's compute/electricity and first-time model downloads.
Actual run timings and token usage are written beside predictions in `.run.json`.

## Optional LLM generation

### Groq setup

The browser and both CLIs also support Groq. Use a replacement key if a key has
been shared in a chat or source file. Enter it in your local terminal:

```powershell
Set-Location charantra-assignment
python configure_llm.py
```

The hidden prompt verifies account/model access with Groq's model-list endpoint
and saves the key in **Windows Credential Manager**. It is not written into the
project, frontend, JSON configuration or logs. `storage/llm_config.json` contains
only non-secret model settings and a revision ID. The running browser service
detects the saved key; refresh the page and choose **Groq generation** below the
question box. Local extraction remains the default and test-suite runs stay local.

The adapter uses `openai/gpt-oss-120b` by default, strict JSON Schema responses,
verbatim-quote validation, numeric/arithmetic checks and a per-session estimated
USD 0.90 budget. Default rate estimates of USD 1 input / USD 2 output per million
tokens are conservative configuration values, not quoted billing prices. Check
your account/model pricing and adjust the `GROQ_*_USD_PER_MILLION` environment
variables when needed.

```powershell
python ask.py data/deal_pack data/dev_questions.json output/groq_answers.json --backend groq
python chat.py --backend groq
# Optional alternative model:
python configure_llm.py --model openai/gpt-oss-20b
# Remove the saved credential:
python configure_llm.py --remove
```

Environment-only setup is also supported with `GROQ_API_KEY` and `GROQ_MODEL`.
Never put a real key in `.env.example` or a command that will be saved to shell
history. The setup helper does not accept an API key as a command-line argument.

Documentation checked for this adapter:

- https://console.groq.com/docs/openai
- https://console.groq.com/docs/structured-outputs
- https://console.groq.com/docs/model/openai/gpt-oss-120b

Groq transport and secure storage have been tested with dummy credentials and
mocked responses. The key pasted in chat was not used or saved; a real connection
is verified when the user enters a replacement through the setup helper.

### OpenAI setup

The local path is the default even if an API key happens to be present. To use
generation, explicitly select it and configure a currently available model:

```powershell
# Set OPENAI_API_KEY securely in your local environment, never in source code.
$env:OPENAI_MODEL = 'YOUR_AVAILABLE_MODEL_ID'
$env:INPUT_USD_PER_MILLION = 'YOUR_MODEL_INPUT_RATE'
$env:OUTPUT_USD_PER_MILLION = 'YOUR_MODEL_OUTPUT_RATE'
python ask.py data/deal_pack data/dev_questions.json output/model_answers.json --backend openai --budget 0.90
```

`.env.example` documents the names; `.env` files are not automatically loaded.
Only retrieved, permitted evidence is sent to the selected provider. Structured
outputs require source IDs and verbatim quotes. The application checks that
quotes exist in the retrieved evidence, verifies declared arithmetic, and
rejects unsupported answer numbers. This still cannot prove that a model's
natural-language interpretation is correct.

The run budget is estimated from configured prices and token counts. Set current
rates for the model you select. Defaults are conservative placeholders, not a
pricing promise. The budget gate stops before a request whose estimated maximum
would exceed the allowance; it does not substitute for provider billing limits.

References:

- https://docs.trychroma.com/docs/querying-collections/metadata-filtering
- https://developers.openai.com/api/docs/guides/structured-outputs
- https://developers.openai.com/api/docs/pricing

## Limits and next steps

- The offline answerer is a deliberately limited sentence/row extraction
  baseline. New multi-step questions, complex financial calculations, synonyms,
  and less structured documents may produce incomplete answers or abstentions.
- Conflict detection is evidence-dependent and metric-based; it is not a full
  claim graph. Document dates are evidence dates, not a universal authority rule.
- Access classification uses explicit labels and an optional data-room catalog.
  Ambiguous markings, embedded images in Word, or unusual document layouts need
  manual review and stronger document-level policy handling.
- The prompt-injection checks are layered heuristics, not a complete security
  guarantee. A public deployment also needs authentication and server-enforced
  authorization. This MVP is a local CLI and loopback-only browser interface.
- The embedding integration is pinned to the tested Chroma version and uses its
  bundled ONNX model with an explicitly limited CPU session.
- Next: evaluate an explicitly selected generative model on held-out questions,
  add stronger claim-level verification, and test a larger unseen deal pack.
