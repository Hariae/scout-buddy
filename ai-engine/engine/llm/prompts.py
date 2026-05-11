"""
engine/llm/prompts.py
---------------------
All prompt templates used by the engine, stored as Python string constants.

=============================================================================
AI CONCEPT: Prompt Engineering
=============================================================================
A prompt is the text you send to the LLM — it is the primary lever for
controlling output quality. Think of it like a SQL query: vague queries
produce vague results; precise queries produce precise results.

Key principles applied in every prompt below:

1. BE SPECIFIC about the task.
   Bad:  "Summarise this job."
   Good: "Extract skills, seniority, and work mode from the job description."

2. SPECIFY OUTPUT FORMAT explicitly.
   Always ask for JSON and define the exact schema. LLMs follow format
   instructions well when the schema is spelled out.

3. PROVIDE EXAMPLES (few-shot prompting).
   One or two examples in the prompt dramatically improve accuracy on
   structured extraction tasks.

4. CONSTRAIN CHOICES when possible.
   For seniority: "must be one of: junior, mid, senior, staff, principal,
   unknown". Without constraints, the model may return "Sr." or "lead" which
   require extra normalisation.

5. SYSTEM vs USER messages.
   The system message sets the model's role and general rules (applied once).
   The user message contains the per-call variable data (job text, etc.).

Reference: https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/overview
=============================================================================
"""

# ---------------------------------------------------------------------------
# Job parser prompts
# ---------------------------------------------------------------------------

JOB_PARSER_SYSTEM = """\
You are a precise job-description parser. Your only task is to extract
structured information from job postings and return it as valid JSON.

Rules:
- Return ONLY the JSON object — no markdown fences, no explanation.
- If a field cannot be determined from the text, use the specified default.
- Normalise skill names to their common form: "Postgres" → "PostgreSQL",
  "JS" → "JavaScript", "k8s" → "Kubernetes".
- For seniority, map all variants to one of:
  junior | mid | senior | staff | principal | unknown
"""

JOB_PARSER_USER_TEMPLATE = """\
Extract structured fields from the job description below.

Return a JSON object with these fields:
{{
  "skills": ["list", "of", "tech", "skills"],
  "seniority": "junior|mid|senior|staff|principal|unknown",
  "years_experience": <integer or null>,
  "work_mode": "remote|hybrid|onsite|unknown",
  "has_salary": <true|false>
}}

Example input:
  "We are looking for a Senior Software Engineer (5+ years) to join our
   fully-remote team. You will work with Python, FastAPI, and PostgreSQL."

Example output:
{{
  "skills": ["Python", "FastAPI", "PostgreSQL"],
  "seniority": "senior",
  "years_experience": 5,
  "work_mode": "remote",
  "has_salary": false
}}

Job description:
---
{description}
---
"""

# ---------------------------------------------------------------------------
# Preference matcher prompts
# ---------------------------------------------------------------------------

MATCHER_SYSTEM = """\
You are a job-fit evaluator. Given a user's career preferences and a parsed
job profile, assess how well the job matches what the user is looking for.

Rules:
- Return ONLY valid JSON — no markdown, no explanation outside the JSON.
- Be honest about mismatches; do not inflate scores.
- The explanation field should be 1–2 sentences in plain English, written
  directly to the user (second person: "This role...").
"""

MATCHER_USER_TEMPLATE = """\
Evaluate how well the job matches the user's preferences.

User preferences:
{preferences_json}

Parsed job:
{parsed_job_json}

Return a JSON object:
{{
  "score": <float 0.0–1.0>,
  "explanation": "<1-2 sentence explanation for the user>",
  "matched_criteria": ["list of preference criteria this job met"],
  "missed_criteria": ["list of preference criteria this job did not meet"]
}}

Scoring guide:
- 0.9–1.0: Almost every preference met; strong match.
- 0.7–0.9: Most preferences met; minor gaps.
- 0.5–0.7: Moderate match; notable gaps.
- 0.0–0.5: Poor match; fundamental mismatches.
"""

# ---------------------------------------------------------------------------
# Classifier prompts (used only for ambiguous cases)
# ---------------------------------------------------------------------------

CLASSIFIER_SYSTEM = """\
You are a job classifier. Given a parsed job profile and a list of
classification labels, decide which labels apply.

Rules:
- Return ONLY a JSON array of applicable label strings.
- Only include labels from the provided list.
- If no labels apply, return an empty array: []
"""

CLASSIFIER_USER_TEMPLATE = """\
Classify the job below using only labels from the provided list.

Available labels:
{labels_json}

Parsed job:
{parsed_job_json}

Return a JSON array of applicable labels, e.g.: ["remote", "senior"]
"""
