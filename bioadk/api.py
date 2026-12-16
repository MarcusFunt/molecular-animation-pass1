"""Structured public operations used by both Python callers and the CLI."""

import json
from pathlib import Path

from .contracts import canonical_hash, validate


def matching_candidate_entities(candidate, metadata):
    """Find entities supporting both supplied names on the same entity.

    Archive descriptions and scientific organism names are compared literally
    after case and whitespace normalization. Mechanism remains a review claim.
    """
    def normalized(value):
        return " ".join(value.split()).casefold() if isinstance(value, str) else None
    molecule, organism = normalized(candidate.get("molecule")), normalized(candidate.get("organism"))
    matches = []
    for entity in metadata.get("polymer_entities", []):
        if not isinstance(entity, dict) or not entity.get("entity_id"):
            continue
        names = {normalized(o.get("name")) for o in entity.get("organisms", []) if isinstance(o, dict)}
        if molecule and organism and normalized(entity.get("description")) == molecule and organism in names:
            matches.append(str(entity["entity_id"]))
    return sorted(set(matches))


def validate_file(kind, path):
    record = json.loads(Path(path).read_text(encoding="utf-8"))
    validate(kind, record)
    return {"status": "passed", "record_type": kind, "record_id": record["id"],
            "record_hash": canonical_hash(record), "diagnostics": []}


def select_candidates(intent, candidates, *, candidate_metadata=None):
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
    evidence = None
    if candidate_metadata is not None:
        from .pdb_ids import normalize_pdb_id
        from .rcsb_metadata import candidate_metadata_index
        index = candidate_metadata_index(candidate_metadata)
        keys = {c["id"]: normalize_pdb_id(c["id"]).canonical for c in candidates}
        if set(keys.values()) != set(index):
            raise ValueError("metadata must cover exactly the supplied candidate entries")
        by_id = {c["id"]: c for c in candidates}
        evidence = {candidate_id: {"record_sha256": index[key]["record_sha256"],
                    "status": index[key]["status"],
                    "matching_entity_ids": matching_candidate_entities(by_id[candidate_id], index[key]),
                    "mechanism_evidence_status": "review_required"} for candidate_id, key in keys.items()}
    matches = sorted((c for c in candidates if all(c[key].casefold() == value.casefold()
                      for key, value in intent.items())), key=lambda c: c["id"])
    if not matches:
        result = {"status": "no_candidates", "candidates": [], "reasons": ["No candidate meets all supplied constraints."]}
        return {**result, **({"candidate_evidence": evidence} if evidence is not None else {})}
    reasons = [f"{name} is unspecified and requires a decision" for name in ("organism", "mechanism")
               if name not in intent]
    if len(matches) > 1:
        reasons.append("Multiple candidates meet the supplied constraints.")
    if evidence is not None and any(evidence[c["id"]]["status"] != "available" for c in matches):
        reasons.append("Candidate metadata is incomplete or unavailable and requires review.")
    if evidence is not None and any(not evidence[c["id"]]["matching_entity_ids"] for c in matches):
        reasons.append("Molecule and organism are not supported by the same documented polymer entity.")
    if evidence is not None and any(len(evidence[c["id"]]["matching_entity_ids"]) > 1 for c in matches):
        reasons.append("Multiple polymer entities match and require an explicit entity choice.")
    if reasons:
        result = {"status": "selection_needed", "candidates": matches, "reasons": reasons}
    else:
        result = {"status": "selected", "selected_id": matches[0]["id"], "candidates": matches,
            "reasons": ["Candidate matches the explicit molecule, organism and mechanism constraints; scientific review remains required."]}
    return {**result, **({"candidate_evidence": evidence} if evidence is not None else {})}
