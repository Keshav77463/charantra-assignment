# Worklog

## 1. Summary

| | |
|---|---|
| Name | To be filled in by the candidate |
| Problem chosen and why | C; candidate chose investor document Q&A |
| Time | AI-assisted implementation began around 22:09 IST on 29 December 2026; candidate preparation time is not recorded here |
| What works | Local Chroma/BM25 retrieval, source parsing and OCR, permitted-source citations, batch CLI, interactive CLI, development evaluations |
| What does not work yet | Live generative backend has not been exercised against a provider; offline extraction is limited; no production authorization layer |

## 2. AI tools used

| Tool | Purpose | Cost |
|---|---|---|
| Codex in this session | Inspect assignment/data, design architecture, implement, run tests, document limitations | Session billing not available to the agent |
| Local ONNX all-MiniLM-L6-v2 | Create and query document embeddings | No external API charge |
| Local RapidOCR | Read scanned PDF | No external API charge |
| Optional OpenAI API | Implemented schema-constrained answer generation; not called live | No live provider calls during this build |

Setup: shell execution and file editing in the local Windows workspace. No
sub-agents were used during the initial CLI implementation. The later browser
session used the design skill's required reviewer/documenter handoffs. No candidate-only work or understanding is claimed here.

## 3. Work sessions

### 29 December 2026: implementation session

- Goal: build the architecture discussed in chat and provide a working local MVP.
- User instruction: `build it now`.
- AI work: extracted the supplied pack, inspected the actual formats and labels,
  wrote the parsers, confidentiality gates, Chroma index, hybrid retriever,
  answerers, CLIs, tests and evaluation runner.
- Candidate work: chose Problem C, supplied the file paths, and discussed storage,
  ChromaDB, metadata and direct lookup. Candidate code review is not yet recorded.
- Checks: ran the supplied 20 questions, added 26 separate questions, constructed
  an independent synthetic deal for behavioral tests, and checked citations.
- Git: no commits have been made by this session; do not invent a commit history.

## 4. Prompts that mattered

These are actual user messages from this conversation:

1. `i have chosen c option for interview`
2. `will we be using chroma db`
3. `should we also store metadata`
4. `so what is our rchitecture now`
5. `build it now`

The resulting implementation follows the Chroma-plus-metadata design. The
candidate should add their own important future prompts and review decisions.

## 5. Where the AI was wrong

| Issue | How detected | Correction |
|---|---|---|
| The initial inspection flagged incidental words such as `internal medicine` as potential restrictions | Read actual document headers, footers and surrounding prose | Use access-label patterns and catalog sharing flags, not a blanket keyword ban |
| Two first-pass indexing commands overlapped and one deleted the other's derived collection | Chroma raised a collection-not-found error | Add an interprocess file lock around indexing |
| Dynamic token padding produced ragged arrays in the bundled embedding implementation | First embedding pass raised an array-shape error | Restore fixed-length padding and reuse a CPU-limited ONNX session |
| Local selection used a city hospital count for a company-wide question | Compared the generated answer with source documents and dev expectations | Separate city qualifiers from company totals and improve total-count retrieval |
| The initial scorer rejected `5 Cr.` because its boundary check disallowed sentence punctuation | Read the answer and expected aliases side by side | Use distinct numeric and textual fact boundaries |
| The first extra-question run confused average revenue per patient with a monthly revenue row | Reviewed failed evaluation cases | Treat the complete metric phrase as the retrieval/selection target |
| A scanned-letter demo query was routed to the auditor identity because the filename contained `auditor` | Read the interactive demo output | Separate source names from question intent and add a regression test |

The additional question set was used during development, so its final score is
not an unbiased held-out estimate. See reports in `output/` for measured scores.

Runtime check: a 60-question batch built from three repetitions with distinct
IDs completed in 237.469 seconds including fresh indexing, with no provider API
calls. This measured load/runtime, not accuracy on 60 independent questions.

## 6. Who did what

| Part | Contribution | Candidate can explain/change without AI? |
|---|---|---|
| Reading formats and implementation | Mostly AI | Candidate to assess |
| Main retrieval/answer logic | Mostly AI, after architecture discussion | Candidate to assess |
| Prompts inside the application | AI | Candidate to assess |
| Tests and evaluation script | AI | Candidate to assess |
| Additional evaluation questions | AI-authored, not claimed as candidate-authored | Candidate must review and add their own |
| Documentation | AI | Candidate to assess |

## 7. Looking back

- Candidate decisions against AI advice: not recorded; do not invent one.
- With one more day: candidate code walkthrough, genuinely held-out questions,
  live model comparison if configured, and stronger conflict/claim verification.

## Browser interface session

User request: `give me a frontend so that i can test the platform`.
Confirmed workflow: `Ask questions, inspect sources, and run sample questions`.

- Added `web.py` and static HTML/CSS/JavaScript. The local server is bound to
  127.0.0.1:8000. Original source files, private filenames and project files are
  outside the served frontend routes.
- Added question/source views, permitted document browsing, scoped questions,
  JSON export and live 20/26-question runs. Expected facts are only read after
  each backend answer returns.
- Browser inspection caught literal `null` text in evidence cards; corrected
  optional DOM-node appending.
- Real answer inspection caught a false conflict between `38` and `38.0`;
  compare numeric values using Decimal. Also exclude city subtotals from
  company-wide revenue/EBITDA comparisons. Added independent regression cases.
- Finish review caught keyboard focus loss during rerenders. Added stable focus
  identities, selection restoration, retained open check details, and focus
  placement when opening a document or saved answer.
- Automated suite: 28 tests pass. Browser tests run real desktop and mobile
  workflows; reports are in `output/browser_checks.json`.
- Used Impeccable design guidance and its explicitly required independent
  reviewer/documenter handoffs. The design was implemented directly from the
  confirmed workflow; no concept roll or approved comp was used. That procedural
  deviation is documented rather than attributing a later seed to the design.

## Groq connection session

- User supplied a Groq-style key in chat and requested a connection. The key is
  deliberately not reproduced here, stored, or used for a request. Advised
  revocation and replacement because it had been shared in chat.
- Added a Groq chat-completions adapter using the OpenAI-compatible endpoint,
  strict structured outputs, existing quote/citation/arithmetic checks and
  explicit suppression of provider reasoning fields.
- Added `configure_llm.py`: a local hidden prompt, account/model-list check,
  Windows Credential Manager storage, and non-secret model settings. The
  browser detects configuration changes without a server restart.
- Added Groq choices to browser, batch CLI and interactive CLI. Default local
  extraction and local test-suite behavior are preserved.
- Tests use dummy credentials and mocks; no live connection or live-model
  answer quality is claimed before a replacement key is entered locally.
