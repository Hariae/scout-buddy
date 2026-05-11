"""
engine/classifier/job_classifier.py
-------------------------------------

=============================================================================
AI CONCEPT: Hybrid Classification Strategy
=============================================================================
Classification = assigning labels from a fixed set to an input object.

For job classification we use a HYBRID strategy:

  Path A — Rule-based (no LLM, instant, free):
    Used when the answer is unambiguous from structured fields alone.
    Examples:
      parsed_job.work_mode == "remote"   → apply label "remote"
      parsed_job.has_salary == True      → apply label "salary-disclosed"
      parsed_job.seniority == "senior"   → apply label "senior"
      "Python" in parsed_job.skills      → apply label "python-role"

  Path B — LLM-based (costs tokens, slower, but context-aware):
    Used for labels that require semantic understanding.
    Examples:
      "startup" — no structured field; must infer from description context
      "fintech"  — domain label; requires understanding company/role context
      "open-source-friendly" — cultural signal; only inferable from prose

  Decision rule:
    If ALL applicable labels can be resolved by rules → skip the LLM call.
    If ANY label is ambiguous → send only the ambiguous labels to the LLM.
    This minimises LLM calls (and cost) while keeping accuracy high.

This pattern is common in production ML systems: a cheap decision upfront
routes traffic to the appropriate (expensive or cheap) handler.
=============================================================================
"""

from __future__ import annotations

import json

from engine.llm.client import LLMClient
from engine.llm.prompts import CLASSIFIER_SYSTEM, CLASSIFIER_USER_TEMPLATE
from engine.logging_config import get_logger
from engine.models.job import ParsedJob

log = get_logger(__name__)

# ---------------------------------------------------------------------------
# Rule-based label resolvers
# ---------------------------------------------------------------------------
# Each entry is (label_name, lambda ParsedJob -> bool).
# If the lambda returns True, the label is applied without an LLM call.

_RULE_BASED_LABELS: list[tuple[str, object]] = [
    ("remote", lambda j: j.work_mode == "remote"),
    ("hybrid", lambda j: j.work_mode == "hybrid"),
    ("onsite", lambda j: j.work_mode == "onsite"),
    ("salary-disclosed", lambda j: j.has_salary),
    ("junior", lambda j: j.seniority == "junior"),
    ("mid-level", lambda j: j.seniority == "mid"),
    ("senior", lambda j: j.seniority in ("senior", "staff", "principal")),
    ("python-role", lambda j: "Python" in j.skills),
    ("frontend-role", lambda j: any(s in j.skills for s in ("React", "Vue", "Angular", "TypeScript", "JavaScript"))),
    ("data-role", lambda j: any(s in j.skills for s in ("SQL", "Spark", "dbt", "Airflow", "Pandas", "NumPy"))),
]

# The set of labels covered by rules above — everything else goes to the LLM.
_RULE_COVERED_LABELS: frozenset[str] = frozenset(label for label, _ in _RULE_BASED_LABELS)


class JobClassifier:
    """
    Assigns classification labels to a ParsedJob using a hybrid rule/LLM approach.

    The LLM is only consulted for labels that cannot be resolved by rules.
    """

    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

    async def classify(
        self,
        job: ParsedJob,
        labels: list[str],
    ) -> list[str]:
        """
        Return the subset of `labels` that apply to `job`.

        Args:
            job:    A parsed job to classify.
            labels: User-defined set of label strings to evaluate.

        Returns:
            List of labels (subset of `labels`) that apply to this job.
        """
        if not labels:
            return []

        applied: list[str] = []
        ambiguous: list[str] = []

        for label in labels:
            # Check if a rule covers this label.
            rule_fn = self._find_rule(label)
            if rule_fn is not None:
                # Path A: rule-based — no LLM call.
                if rule_fn(job):
                    applied.append(label)
                    log.debug("label_applied_by_rule", job_id=job.job_id, label=label)
            else:
                # Path B: ambiguous — needs LLM.
                ambiguous.append(label)

        # Only make an LLM call if there are ambiguous labels.
        if ambiguous:
            llm_labels = await self._classify_with_llm(job, ambiguous)
            applied.extend(llm_labels)

        log.info(
            "job_classified",
            job_id=job.job_id,
            applied=applied,
            rule_resolved=len(labels) - len(ambiguous),
            llm_resolved=len(ambiguous),
        )
        return applied

    def _find_rule(self, label: str) -> object | None:
        """
        Return the rule lambda for `label` if one exists, else None.
        Matching is case-insensitive.
        """
        label_lower = label.lower()
        for rule_label, fn in _RULE_BASED_LABELS:
            if rule_label == label_lower:
                return fn
        return None

    async def _classify_with_llm(
        self,
        job: ParsedJob,
        ambiguous_labels: list[str],
    ) -> list[str]:
        """
        Ask the LLM which of the ambiguous labels apply to this job.

        Returns the subset of ambiguous_labels that the LLM determined apply.
        Returns an empty list on any error (fail safe — better to miss a label
        than to crash the pipeline).
        """
        parsed_job_json = job.model_dump_json(indent=2)
        labels_json = json.dumps(ambiguous_labels)

        user_message = CLASSIFIER_USER_TEMPLATE.format(
            labels_json=labels_json,
            parsed_job_json=parsed_job_json,
        )

        try:
            raw_response = await self._llm.complete(
                user_message=user_message,
                system=CLASSIFIER_SYSTEM,
                extra_params={"temperature": 0},
            )
        except Exception as exc:
            log.error("classifier_llm_error", job_id=job.job_id, error=str(exc))
            return []

        raw_response = raw_response.strip()

        try:
            result = json.loads(raw_response)
        except json.JSONDecodeError as exc:
            log.error(
                "classifier_json_decode_error",
                job_id=job.job_id,
                error=str(exc),
                raw_response=raw_response[:200],
            )
            return []

        if not isinstance(result, list):
            log.error(
                "classifier_unexpected_shape",
                job_id=job.job_id,
                result=result,
            )
            return []

        # Only return labels that were in the input set — guard against hallucination.
        valid = [lbl for lbl in result if lbl in ambiguous_labels]
        return valid
