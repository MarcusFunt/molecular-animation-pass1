"""Structured public operations used by both Python callers and the CLI."""

import json
from pathlib import Path

from .contracts import canonical_hash, validate


def validate_file(kind, path):
    record = json.loads(Path(path).read_text(encoding="utf-8"))
    validate(kind, record)
    return {"status": "passed", "record_type": kind, "record_id": record["id"],
            "record_hash": canonical_hash(record), "diagnostics": []}


def select_candidates(intent, candidates):
    if not isinstance(intent, dict) or not isinstance(candidates, list):
        raise ValueError("intent must be an object and candidates a list")
    if set(intent) - {"molecule", "organism", "mechanism"}:
        raise ValueError("unknown intent constraint")
    if not isinstance(intent.get("molecule"), str) or not intent["molecule"].strip():
        raise ValueError("molecule is required")
    if any(not isinstance(value, str) or not value.strip() for value in intent.values()):
        raise ValueError("intent constraints must be nonempty strings")
    required = {"id", "molecule", "organism", "mechanism"}
    if any(not isinstance(c, dict) or set(c) != required
           or any(not isinstance(c[k], str) or not c[k].strip() for k in required) for c in candidates):
        raise ValueError("each candidate needs id, molecule, organism and mechanism")
    ids = [c["id"] for c in candidates]
    if len(set(ids)) != len(ids):
        raise ValueError("candidate IDs must be unique")
    matches = sorted((c for c in candidates if all(c[key].casefold() == value.casefold()
                      for key, value in intent.items())), key=lambda c: c["id"])
    if not matches:
        return {"status": "no_candidates", "candidates": [], "reasons": ["No candidate meets all supplied constraints."]}
    reasons = [f"{name} is unspecified and requires a decision" for name in ("organism", "mechanism")
               if name not in intent]
    if len(matches) > 1:
        reasons.append("Multiple candidates meet the supplied constraints.")
    if reasons:
        return {"status": "selection_needed", "candidates": matches, "reasons": reasons}
    return {"status": "selected", "selected_id": matches[0]["id"], "candidates": matches,
            "reasons": ["Candidate matches the explicit molecule, organism and mechanism constraints; scientific review remains required."]}
