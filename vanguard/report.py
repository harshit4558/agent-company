"""The fixed report every agent run ends with (returned through the SDK's structured output)."""

from __future__ import annotations

from typing import Any

OUTCOMES = ("done", "blocked", "failed", "needs_approval")
VERDICTS = ("ACCEPT", "CHANGES_NEEDED", "N/A")

SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["outcome", "summary", "checks", "files_changed", "verdict", "findings",
                 "memory_proposals", "needs_from_human", "follow_ups"],
    "properties": {
        "outcome": {"type": "string", "enum": list(OUTCOMES)},
        "summary": {"type": "string", "description": "What you did, in plain words. At most ~120 words."},
        "checks": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["name", "passed", "detail"],
                "properties": {
                    "name": {"type": "string", "description": "The command you ran"},
                    "passed": {"type": "boolean"},
                    "detail": {"type": "string", "description": "Short result, e.g. '6 passed'"},
                },
            },
        },
        "files_changed": {"type": "array", "items": {"type": "string"}},
        "verdict": {"type": "string", "enum": list(VERDICTS),
                    "description": "Reviewers only: ACCEPT or CHANGES_NEEDED. Everyone else: N/A."},
        "findings": {"type": "array", "items": {"type": "string"},
                     "description": "Reviewers: concrete problems as 'file:line: problem'. Others: empty."},
        "memory_proposals": {"type": "array", "items": {"type": "string"},
                             "description": "Durable facts about the project worth remembering, with where they come from."},
        "needs_from_human": {"type": ["string", "null"],
                             "description": "A question or an action that needs the user's OK, else null."},
        "follow_ups": {"type": "array", "items": {"type": "string"},
                       "description": "Work you noticed that is outside this ticket."},
    },
}

OUTPUT_FORMAT = {"type": "json_schema", "schema": SCHEMA}


class ReportError(ValueError):
    pass


def validate(data: Any) -> dict:
    """Light validation (the SDK enforces the schema; this guards against surprises and fakes)."""
    if not isinstance(data, dict):
        raise ReportError(f"report is not an object: {type(data).__name__}")
    missing = [k for k in SCHEMA["required"] if k not in data]
    if missing:
        raise ReportError(f"report is missing {missing}")
    if data["outcome"] not in OUTCOMES:
        raise ReportError(f"bad outcome {data['outcome']!r}")
    if data["verdict"] not in VERDICTS:
        raise ReportError(f"bad verdict {data['verdict']!r}")
    return data


def blank(**overrides) -> dict:
    """A valid report with defaults (used by tests and fakes)."""
    r = {"outcome": "done", "summary": "", "checks": [], "files_changed": [], "verdict": "N/A", "findings": [],
         "memory_proposals": [], "needs_from_human": None, "follow_ups": []}
    r.update(overrides)
    return validate(r)


# ---------- Rook's plan (kind = "plan") ----------

PLAN_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["summary", "tickets", "needs_from_human"],
    "properties": {
        "summary": {"type": "string", "description": "The plan in 1-3 plain sentences."},
        "needs_from_human": {"type": ["string", "null"],
                             "description": "A question if the request is too unclear to plan, else null."},
        "tickets": {
            "type": "array",
            "maxItems": 8,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["title", "role", "goal", "done_when", "after", "check", "write_scope"],
                "properties": {
                    "title": {"type": "string"},
                    "role": {"type": "string", "description": "One of the role keys listed in the brief."},
                    "goal": {"type": "string"},
                    "done_when": {"type": "string", "description": "Observable, checkable condition."},
                    "after": {"type": "array", "items": {"type": "integer"},
                              "description": "0-based indexes of earlier tickets in THIS list it waits for."},
                    "check": {"type": ["string", "null"],
                              "description": "Command that must pass, or null to use the project's check."},
                    "write_scope": {"type": ["array", "null"], "items": {"type": "string"},
                                    "description": "Paths it may change, or null for anywhere."},
                },
            },
        },
    },
}

PLAN_FORMAT = {"type": "json_schema", "schema": PLAN_SCHEMA}


def validate_plan(data: Any) -> dict:
    if not isinstance(data, dict) or "tickets" not in data or "summary" not in data:
        raise ReportError("plan must have summary and tickets")
    for i, t in enumerate(data["tickets"]):
        for k in ("title", "role"):
            if not t.get(k):
                raise ReportError(f"plan ticket {i} has no {k}")
        for dep in t.get("after") or []:
            if not isinstance(dep, int) or not 0 <= dep < i:
                raise ReportError(f"plan ticket {i} waits for {dep}, which is not an earlier ticket")
    data.setdefault("needs_from_human", None)
    return data


def format_for(kind: str) -> dict:
    return PLAN_FORMAT if kind == "plan" else OUTPUT_FORMAT


def validate_for(kind: str, data: Any) -> dict:
    return validate_plan(data) if kind == "plan" else validate(data)
