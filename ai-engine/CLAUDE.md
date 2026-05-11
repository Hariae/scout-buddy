# CLAUDE.md — AI Engine

Agent context for `/scout-buddy/ai-engine/`. Read this before touching any file in this directory.

---

## Architecture Overview

```
                        ┌─────────────────────────────────────────────┐
                        │              engine/main.py                  │
                        │  Orchestrator — runs the 6-step pipeline     │
                        └────────────────────┬────────────────────────┘
                                             │
           ┌──────────────┬─────────────────┬┴──────────────┬──────────────────┐
           │              │                 │               │                  │
           ▼              ▼                 ▼               ▼                  ▼
  ┌────────────────┐ ┌──────────┐  ┌──────────────┐ ┌───────────┐  ┌──────────────────┐
  │ backend_client │ │  parser/ │  │  matcher/    │ │ ranker/   │  │  classifier/     │
  │                │ │          │  │              │ │           │  │                  │
  │ fetch_jobs()   │ │ JobParser│  │ Preference   │ │ JobRanker │  │ JobClassifier    │
  │ fetch_prefs()  │ │          │  │ Matcher      │ │           │  │                  │
  │ write_scores() │ │ LLM call │  │ LLM call     │ │ Pure sort │  │ Rules + LLM call │
  └────────┬───────┘ └────┬─────┘  └──────┬───────┘ └───────────┘  └──────────────────┘
           │              │               │
           ▼              ▼               ▼
  ┌─────────────────────────────────────────────────────┐
  │                  engine/llm/                        │
  │   client.py — Anthropic SDK wrapper + retry         │
  │   prompts.py — all prompt templates                 │
  └─────────────────────────────────────────────────────┘
           │
           ▼
  ┌──────────────────┐        ┌────────────────────────┐
  │  Anthropic API   │        │  Scout-buddy Backend   │
  │  (Claude Haiku)  │        │  REST API              │
  └──────────────────┘        └────────────────────────┘
```

Data flow (left to right through time):

```
Backend API
    │
    │  RawJob[]  +  UserPreferences
    ▼
  parser  ──LLM──►  ParsedJob[]
    │
    ▼
  matcher  ──LLM──►  MatchResult[]
    │
    ▼
  classifier  ──rules/LLM──►  labels per job
    │
    ▼
  ranker  ──sort──►  RankedJob[]  (sorted by score)
    │
    │  JobScore[]
    ▼
Backend API  (scores stored, served to frontend)
```

---

## AI Concepts Primer (for backend engineers new to AI)

### What is an LLM?

An LLM (Large Language Model) is a neural network trained on enormous amounts
of text — think of it as autocomplete at massive scale. Given a piece of text
("prompt"), it predicts the most likely continuation based on patterns it
learned from the training data.

In practice: you send it a question or instruction; it returns what a
knowledgeable human would plausibly write in response. The quality depends
heavily on how clearly you phrase the instruction.

This engine uses Claude (by Anthropic). We access it via the Anthropic REST
API using the official Python SDK.

### What is a prompt?

The prompt is the text you send to the LLM. Think of it like a SQL query —
specificity matters. A vague prompt gives vague results; a precise prompt
with examples and format constraints gives reliable, structured results.

This engine separates prompts into:
- **System message**: sets the model's role and global rules (applied once per call).
- **User message**: the per-call variable data (e.g. the job description to parse).

All prompt templates live in `engine/llm/prompts.py` as string constants.

### What are tokens?

Tokens are the unit of text that LLMs process. Roughly:
- 1 token ≈ 0.75 English words ≈ 4 characters
- "Kubernetes" = 3 tokens
- "is" = 1 token
- A typical 500-word job description ≈ 700–900 tokens

**You pay per token** (input + output), so minimising unnecessary text in
prompts saves money. The LLM client logs `prompt_tokens` and
`completion_tokens` on every call so you can track costs.

Rough cost estimates (Claude Haiku as of 2025):
- ~$0.0008 per 1 000 input tokens
- ~$0.004 per 1 000 output tokens
- Parsing one job description ≈ 900 input + 80 output tokens ≈ $0.001
- 1 000 jobs/day ≈ $1/day for parsing alone

### What is structured output?

Structured output means asking the LLM to return data in a typed format
(JSON) rather than prose. We specify the exact schema in the prompt and then
parse the response into a Pydantic model.

Example: instead of "Tell me about this job's requirements", we ask:
"Return a JSON object with these fields: skills (list), seniority (string),
work_mode (one of remote/hybrid/onsite/unknown), has_salary (bool)."

This is the core technique behind the parser and matcher modules. The LLM
acts like a very smart, context-aware data extractor.

Reference: https://docs.anthropic.com/en/docs/build-with-claude/tool-use

### When to use LLM vs rule-based logic?

| Situation | Use |
|-----------|-----|
| Parsing free-text descriptions for typed fields | LLM |
| Matching "SWE" to "Software Engineer" (synonyms) | LLM |
| Evaluating cultural/domain signals ("startup vibe") | LLM |
| Sorting a list of numbers | Rule / Python sort |
| Checking if work_mode == "remote" | Rule |
| Deciding if has_salary == True | Rule |
| Any clear-cut boolean from structured data | Rule |

**Default rule**: if you can express the logic as a simple comparison on
structured data, use a rule. Only escalate to the LLM when understanding
natural language context is genuinely required.

---

## Module-by-module description

| Module | File | Does |
|--------|------|------|
| Entry point | `engine/main.py` | Orchestrates all 6 pipeline steps |
| Config | `engine/config.py` | Pydantic Settings; loads from `.env` |
| Logging | `engine/logging_config.py` | structlog JSON setup |
| LLM client | `engine/llm/client.py` | Anthropic SDK wrapper; retry; token logging |
| Prompts | `engine/llm/prompts.py` | All prompt templates as string constants |
| Parser | `engine/parser/job_parser.py` | LLM → structured ParsedJob from raw description |
| Matcher | `engine/matcher/preference_matcher.py` | LLM → MatchResult score + explanation |
| Ranker | `engine/ranker/job_ranker.py` | Pure Python sort by score |
| Classifier | `engine/classifier/job_classifier.py` | Hybrid rule + LLM label assignment |
| Models: jobs | `engine/models/job.py` | RawJob, ParsedJob, JobScore |
| Models: users | `engine/models/user.py` | UserPreferences, MatchResult |
| Backend client | `engine/backend_client.py` | httpx async client for backend REST API |

---

## How to add a new AI capability

Follow these steps every time you add a new LLM-powered feature:

1. **Define the Pydantic models** in `engine/models/`.
   What does the input look like? What does the output look like?
   Never pass raw dicts between modules — always use typed models.

2. **Write the prompt** in `engine/llm/prompts.py`.
   Add a `_SYSTEM` constant and a `_USER_TEMPLATE` constant.
   Include: task description, output format (JSON schema), one example input
   and output, and any constraints (allowed values, etc.).

3. **Create a new module** (e.g. `engine/summariser/job_summariser.py`).
   - Accept `LLMClient` via constructor injection.
   - Call `llm.complete(user_message=..., system=...)`.
   - Parse the JSON response.
   - Validate into your Pydantic model.
   - Log the result with `get_logger(__name__)`.

4. **Wire it into `engine/main.py`**.
   Add a new numbered step comment in the orchestration flow.
   Keep steps sequential and clearly commented.

5. **Handle failures gracefully**.
   LLM calls can fail (rate limits, malformed JSON, network errors). Every
   module should return a safe fallback rather than raise an exception that
   crashes the whole pipeline.

---

## Cost and latency considerations

### When to cache

LLM calls are expensive. Cache when:
- The same job description is likely to be parsed more than once (store
  `ParsedJob` in the backend with a content hash key).
- User preferences haven't changed since the last run (skip re-matching jobs
  that were already matched against the same preference version).
- Classifier labels are unlikely to change for a given job + label set.

A simple cache: store `ParsedJob` in the backend DB keyed by `job_id + content_hash`.
On subsequent runs, fetch from cache instead of calling the LLM.
Savings: up to 90% of parser LLM calls on repeat runs.

### When to batch

The Anthropic API supports the Batch API for asynchronous bulk calls at
50% cost. Use it when:
- You have >100 jobs to process and latency is not critical.
- You are running a scheduled nightly job rather than a real-time request.

Reference: https://docs.anthropic.com/en/docs/build-with-claude/batch-api

### Estimated token costs per pipeline run (100 jobs)

| Step | Calls | Avg tokens in | Avg tokens out | Est. cost |
|------|-------|--------------|----------------|-----------|
| Parse | 100 | ~900 | ~80 | ~$0.10 |
| Match | 100 | ~600 | ~120 | ~$0.08 |
| Classify (ambiguous only) | ~30 | ~400 | ~30 | ~$0.01 |
| **Total** | | | | **~$0.19** |

At 10 users × daily runs = ~$1.90/day. At 1 000 users = ~$190/day. Plan
accordingly and add caching before scaling.

### Latency

- Haiku p50 latency: ~500–900 ms per call.
- 100 sequential jobs = ~60–90 seconds end-to-end.
- To reduce wall time: switch `parse_batch` / `match_batch` to use
  `asyncio.gather()` with a semaphore to cap concurrency at ~10 parallel
  calls (respecting rate limits).

---

## Reference links

| Topic | URL |
|-------|-----|
| Anthropic API getting started | https://docs.anthropic.com/en/api/getting-started |
| Claude model overview | https://docs.anthropic.com/en/docs/about-claude/models/overview |
| Prompt engineering guide | https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/overview |
| Structured output / tool use | https://docs.anthropic.com/en/docs/build-with-claude/tool-use |
| Batch API | https://docs.anthropic.com/en/docs/build-with-claude/batch-api |
| Anthropic Python SDK | https://github.com/anthropics/anthropic-sdk-python |
| Pydantic v2 models | https://docs.pydantic.dev/latest/concepts/models/ |
| Pydantic Settings | https://docs.pydantic.dev/latest/concepts/pydantic_settings/ |
| structlog | https://www.structlog.org/en/stable/getting-started.html |
| tenacity (retries) | https://tenacity.readthedocs.io/en/latest/ |
| httpx async | https://www.python-httpx.org/async/ |
