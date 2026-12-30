# Worklog

## 1. Summary

| | |
|---|---|
| Name | Keshav Sachdeva |
| Problem chosen (A, B or C) and why | C: investor Q&A over deal documents. My focus was designing a workflow that combines different formats, retrieves relevant evidence, and gives traceable answers while protecting restricted information. |
| Total hours spent (roughly) | Approximately 4-5 hours on architecture, technology choices, understanding the workflow, and personally testing the platform. |
| What works | Format-specific document parsing, scanned-PDF OCR, ChromaDB storage, semantic/BM25 retrieval, source metadata and citations, confidentiality checks, batch/interactive CLIs, browser source inspection, and local development evaluations. Optional Groq/OpenAI adapters are implemented. |
| What does not work yet | No recorded live LLM accuracy benchmark; limited reasoning in the local answerer; incomplete support for complex Excel layouts; heuristic injection checks; no production login/RBAC, general PII redaction, or application-level encryption of the local index. |

This log consolidates existing development notes, tool results and Git history.
I confirmed my name, approximate hours, architecture contribution and personal
platform testing on 30 December 2026. Individual session times were not tracked
as a personal timesheet and have not been invented below.

## 2. AI tools I used

| Tool and model | What I used it for | Why this one | Cost, if any |
|---|---|---|---|
| Codex coding assistant; exact hosted model ID not recorded | Architecture discussion, file inspection, code generation, tests, debugging and documentation | It could inspect the local files, implement the discussed design and run checks in the workspace | Coding-session/subscription cost was not measured separately |
| all-MiniLM-L6-v2 through local ONNX Runtime | Embeddings for chunks and questions | Local indexing and semantic search without a paid embedding request per question | No external embedding API charge in recorded runs |
| RapidOCR with local ONNX models | Read the scanned PDF | One input PDF has no selectable text | No external OCR API charge in recorded runs |
| Groq adapter, default model openai/gpt-oss-120b | Optional structured answer generation | Supports the schema-based answer and validation approach | Tested with mocks; no live-model cost benchmark recorded |
| Optional OpenAI adapter; model user-configurable | Alternative structured answer generation | Uses the same source and arithmetic validation flow | No live OpenAI generation run recorded during implementation |
| Impeccable guidance and AI reviewer/documenter agents | Frontend layout, keyboard/responsive review and design documentation | Helped inspect the implemented browser workflow | No separate cost measurement recorded |

**My setup:** Codex had local terminal/filesystem access in the Windows
workspace and used Python, Git/GitHub CLI and Playwright with Chrome. The browser
work used Impeccable guidance and its reviewer/documenter handoffs. No project
`CLAUDE.md` or `.cursorrules` was used. Credentials stay in the server environment
or Windows Credential Manager and are not included in this log.

## 3. Work sessions

### Session 1: 29 December 2026 - architecture and local Q&A MVP

* **Goal:** Build Problem C and understand ingestion, storage, retrieval and citations.
* **What I asked the AI to do:** Explain storage choices, discuss ChromaDB and metadata, describe the architecture, then build the MVP.
* **What I did myself:** Chose C, supplied the files, worked on how to proceed and what technologies to use, and asked about storage, metadata and direct search.
* **What I checked, and how:** I personally tested the platform against the provided questions and answers. Separately, the AI ran development evaluations and tests using independently constructed fixtures.
* **What went wrong, and how I fixed it:** Indexing concurrency, embedding padding and answer-selection errors were found in tool runs. The AI corrected them and reran checks; section 5 records examples.
* **Result:** The local ChromaDB/BM25 pipeline, document parsers, source locators, validation and required `ask.py` interface. Included in commit `b5795c4`.

### Session 2: 29 December 2026 - browser interface and platform testing

* **Goal:** Ask questions, inspect sources and run sample questions in a browser.
* **What I asked the AI to do:** Build a frontend. I selected the workflow ?Ask questions, inspect sources, and run sample questions?.
* **What I did myself:** Selected the testing workflow and personally tested the platform with the given Q&A.
* **What I checked, and how:** I compared platform answers with supplied answers. The AI additionally ran desktop/mobile checks for citations, OCR sources, scoped questions, exports, refusals and test runs.
* **What went wrong, and how I fixed it:** Browser review exposed literal `null` text, false conflict notices and keyboard focus loss. The AI fixed these and added regression checks.
* **Result:** FastAPI browser views for Ask, Documents and Test suite. The recorded browser run passed 11 workflows with no uncaught browser errors. Included in `b5795c4`.

### Session 3: 30 December 2026 - optional Groq integration

* **Goal:** Add model generation with credentials kept outside source code and the browser.
* **What I asked the AI to do:** Connect an LLM provider to the platform.
* **What I did myself:** Requested the provider integration. A separate live-model accuracy benchmark is not recorded here.
* **What I checked, and how:** The AI tested structured output, quotes, numeric checks, truncation handling, usage accounting and secure storage using dummy credentials and mocked responses.
* **What went wrong, and how I fixed it:** A saved replacement key needed to override an older environment setting. The AI implemented and tested that precedence.
* **Result:** Groq adapter and `configure_llm.py`, with a hidden local prompt, model-access check and Windows Credential Manager storage. The full automated suite reached 38 passing tests. Included in `b5795c4`.

### Session 4: 30 December 2026 - repository and interview preparation

* **Goal:** Publish relevant code and understand the choices and limitations.
* **What I asked the AI to do:** Push the code and explain the business, diversified documents, metadata, guardrails and security.
* **What I did myself:** Worked through the architecture and technology choices, including what to use/not use, and asked follow-up questions about how the system works. My main hands-on contribution was architecture/planning and manual platform testing.
* **What I checked, and how:** The AI tested a clean checkout, scanned staged files for credential patterns and verified the private pack, evaluation labels, indexes and logs were excluded from Git.
* **What went wrong, and how I fixed it:** The old worklog still said no commits existed and did not follow the template fully. This version updates that record using verified history and my confirmed contribution.
* **Result:** Code published to `main` at https://github.com/Keshav77463/charantra-assignment. First commit: `b5795c4`, recorded at `2026-12-30 00:35:41 +05:30`.

The implementation phases were consolidated into that first commit. There is
no separate commit for each phase, and this log does not imply such a history.

### Recorded validation

| Check | Result | Qualification |
|---|---|---|
| Automated tests | 38 passed | Synthetic fixtures, HTTP boundaries and mocked provider checks |
| Supplied development Q&A | 20/20 passed | Development scorer, not held-out accuracy |
| Added development Q&A | 26/26 passed | AI-drafted and used during iteration; not an independent held-out set |
| Browser checks | 11 passed | Desktop, mobile and keyboard workflows |
| Runtime check | 60 questions in 237.469 seconds, including fresh indexing | Three repetitions of the supplied set with distinct IDs; a load check |
| Recorded local-run provider usage | USD 0 external API usage | Excludes laptop compute, coding-tool costs and unrecorded personal provider usage |

The scorer checks answerability, expected fact strings, source locators and
specified conflict language. A pass does not prove full semantic correctness or
protection against every attack. The extra questions were used during development.

## 4. Professional prompt examples

### Prompt 1 - Architectural design

* **Tool:** Codex coding assistant.
* **Prompt:**

```text
Describe an end-to-end architecture for an investor question-answering service
over PDF, Word, Excel and scanned documents. Explain the responsibilities of
ingestion, confidentiality filtering, chunking, retrieval, answer generation,
citation validation and evaluation. Include the data flow and key trade-offs.
```

* **Purpose:** Understand component boundaries and choose an implementation approach.
* **Related work:** The architecture connects format-specific parsers and OCR to permitted text chunks, ChromaDB, metadata-aware retrieval, answer validation and the required CLI.
* **How I used the discussion:** Worked through how to proceed and which technologies to use, then requested the MVP implementation.

### Prompt 2 - Storage and metadata design

* **Tool:** Codex coding assistant.
* **Prompt:**

```text
Recommend a persistent storage design for original deal documents, extracted
text, embeddings and source metadata. Explain how ChromaDB supports semantic
retrieval and metadata filtering, and how to preserve filenames, sheet/cell or
page references, document versions and file hashes for reliable citations and
incremental indexing.
```

* **Purpose:** Choose where each data type belongs and preserve traceability.
* **Related work:** Original documents remain on disk; ChromaDB stores chunks, embeddings and metadata; JSON manifests track processing and file changes.
* **How I used the discussion:** Compared storage options and refined the design around ChromaDB, source metadata and separate original files.

### Prompt 3 - Guardrails and answer integrity

* **Tool:** Codex coding assistant.
* **Prompt:**

```text
Explain the application-level guardrails needed for document-grounded Q&A.
Cover confidential-source exclusion, prompt-injection detection, evidence-based
answers, abstention, structured output, citation verification, numerical checks
and cost controls. Identify which checks are deterministic and where the MVP
still depends on heuristics or model behavior.
```

* **Purpose:** Understand how checks apply before retrieval and after generation.
* **Related work:** The MVP uses custom Python rules, Pydantic schemas, source-quote validation and Decimal arithmetic checks.
* **How I used the discussion:** Reviewed what the implementation enforces and clarified that dedicated tools such as Llama Guard and Presidio are not integrated.

### Prompt 4 - Security review and production gaps

* **Tool:** Codex coding assistant.
* **Prompt:**

```text
Review the security controls in the current Q&A implementation. Examine
restricted-document exposure, credential storage, browser/API boundaries and
validation of model responses. Explain the limits of a local deployment and
identify what authentication, authorization, PII handling and storage protection
would be needed before serving real investors.
```

* **Purpose:** Distinguish implemented protections from future production requirements.
* **Related work:** The review covered pre-index filtering, permitted-source retrieval, loopback hosting, HTTP/browser protections, credential handling and output checks.
* **How I used the discussion:** Documented missing authentication/RBAC, general PII redaction and local-index encryption without claiming complete protection.

### Prompt 5 - Frontend and testability

* **Tool:** Codex coding assistant.
* **Prompt:**

```text
Build a local browser interface connected to the existing Q&A backend. Support
submitting investor questions, inspecting citations and supporting passages,
selecting a document scope, browsing permitted sources and running development
questions against expected answers. Include clear loading, error and refusal
states, JSON export, responsive layouts and keyboard accessibility.
```

* **Purpose:** Make the platform practical to test and demonstrate.
* **Related work:** Ask, Documents and Test suite views provide source inspection, scoped questions, JSON export and live test progress.
* **How I used the discussion:** Selected the question/source/test workflow and personally tested the platform with the given questions and answers.

## 5. Where the AI was wrong

These are real recorded failures. Tool-level failures and fixes were handled by
the AI tooling unless stated otherwise; my separate contribution was architecture
and manual platform testing.

| What the AI gave me | What was wrong | How I noticed | What I did |
|---|---|---|---|
| A broad scan for `internal` | It flagged ordinary prose such as `internal medicine` | Reading actual labels and surrounding text showed false positives | The AI narrowed matching to access labels and catalog sharing flags |
| Overlapping indexing runs | One run deleted a derived collection while another was writing | Chroma returned a collection-not-found error | The AI added an interprocess file lock |
| Dynamic embedding padding | Encoded batch arrays had different lengths | The embedding run failed with an array-shape error | The AI restored fixed padding and reused a CPU-limited ONNX session |
| A city count used as a company total | A subtotal answered an unqualified company-wide question | Answers were compared with source documents and supplied expectations | The AI separated city qualifiers from company totals; I also tested with supplied Q&A |
| A scorer rejecting sentence punctuation | A correct fact was marked wrong because of its boundary rule | The answer and expected aliases agreed when read side by side | The AI separated numeric and textual boundary checks |
| A scanned-letter revenue question routed to auditor identity | A filename overrode the requested metric | The demo returned the wrong kind of answer | The AI separated source names from question intent and added a regression test |
| False conflict notices | Equivalent decimal formats and city subtotals were treated as conflicting company figures | Reading the rendered answer exposed the mismatch | The AI added Decimal comparison and scope-aware filtering |
| Literal `null` in evidence cards | Optional DOM nodes were appended as text | The browser screenshot showed extra text | The AI corrected optional-node rendering and added an assertion |
| Keyboard focus lost on rerender | Actions and test polling interrupted keyboard navigation | Interface review and keyboard checks identified the issue | The AI added stable focus restoration, retained selection and persistent expanded checks |

## 6. Who did what

| Part of the project | Mostly AI, mostly me, or both | Can I explain it and change it without AI? |
|---|---|---|
| Problem choice and workflow | Mostly me | I chose C and worked on how to proceed |
| Architecture and technology choices | Both | I worked on storage, ChromaDB, metadata and the workflow; I should practise a small independent implementation change |
| Reading the input files | Mostly AI | I am reviewing the format-specific parsing; an independent parser change is not recorded |
| Main logic | Mostly AI, with my architecture input | I am working through ingestion, retrieval and validation; independent modification has not been assessed |
| Prompts inside the program | Mostly AI | I discussed grounding and guardrails; an independently edited/tested prompt is not recorded |
| Manual platform testing | Mostly me | I personally tested the given questions and answers |
| Automated tests and evaluation script | Mostly AI | I should practise adding a test and explaining the scorer's limitations |
| Additional development questions | Mostly AI | The 26 questions were AI-drafted, not claimed as independently authored by me |
| Frontend implementation | Mostly AI, with my workflow selection | I selected the workflow and tested the platform; independent frontend modification has not been assessed |
| Documentation | Both | I confirmed time and personal contributions; the AI drafted and consolidated the record |

## 7. Looking back

* **The one decision I made against the AI's advice, and why:** None recorded. I questioned the initial storage proposal and discussed ChromaDB, but the AI also recommended ChromaDB during that discussion, so I do not present this as rejecting its final advice.
* **What I would do next with one more day:** Practise a small independent code change and add a test; create genuinely held-out questions; benchmark the selected LLM on permitted evidence; improve complex tables and conflict handling; and design authenticated, per-request document authorization before a real investor deployment.
