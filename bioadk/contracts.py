"""Versioned records and dependency identities, independent of Blender."""

import hashlib
import json
import re


VERSION = 1
_HASH = re.compile(r"^[0-9a-f]{64}$")
_FIELDS = {
    "asset": {"id": str, "source": str, "accession": str, "source_version": str,
              "original_url": str, "citation": str, "rights": str, "file_hash": str,
              "media_type": str, "identity": str, "units": str, "created_at": str},
    "candidate": {"id": str, "query": dict, "source": str, "asset_id": str,
                  "rank_components": dict, "validation_state": str, "reasons": list,
                  "warnings": list, "intended_use": str, "created_at": str},
    "prepared": {"id": str, "source_ids": list, "source_hashes": dict, "mapping": dict,
                 "units": str, "transforms": list, "steps": list, "created_at": str},
    "motion": {"id": str, "type": str, "evidence": str, "reference_frame": str,
               "source_ids": list, "phases": list, "timing": dict,
               "limitations": list, "created_at": str},
    "shot": {"id": str, "learning_goal": str, "asset_ids": list, "motion_id": str,
             "camera": dict, "frame_start": int, "frame_end": int, "fps": int,
             "review_requirements": list, "created_at": str},
    "job": {"id": str, "shot_hash": str, "profile": dict, "application_versions": dict,
            "device": str, "output_dir": str, "frames": list, "status": str,
            "created_at": str},
    "review": {"id": str, "review_type": str, "reviewer": str, "artifact_hash": str,
               "decision": str, "observations": list, "unresolved_issues": list,
               "created_at": str},
}


def canonical_hash(value):
    """Return a stable SHA-256 for JSON data, rejecting non-finite numbers."""
    try:
        encoded = json.dumps(value, sort_keys=True, separators=(",", ":"),
                             ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError(f"not valid finite JSON data: {exc}") from exc
    return hashlib.sha256(encoded).hexdigest()


def validate(kind, record):
    """Validate and return a v1 record; no fields are silently ignored."""
    if kind not in _FIELDS:
        raise ValueError(f"unknown record type: {kind}")
    if not isinstance(record, dict):
        raise ValueError(f"{kind} must be an object")
    fields = {"schema_version": int, **_FIELDS[kind]}
    missing, extra = set(fields) - set(record), set(record) - set(fields)
    if missing or extra:
        raise ValueError(f"{kind}: missing fields {sorted(missing)}; unknown fields {sorted(extra)}")
    for name, expected in fields.items():
        value = record[name]
        if not isinstance(value, expected) or (expected is int and isinstance(value, bool)):
            raise ValueError(f"{kind}.{name} must be {expected.__name__}")
        if expected is str and not value.strip():
            raise ValueError(f"{kind}.{name} must not be empty")
    if record["schema_version"] != VERSION:
        raise ValueError(f"unsupported {kind} schema version: {record['schema_version']}")
    if kind in {"asset", "prepared"} and record["units"] != "angstrom":
        raise ValueError(f"{kind}.units must be angstrom")
    reference_field = {"prepared": "source_ids", "motion": "source_ids", "shot": "asset_ids"}.get(kind)
    if reference_field:
        refs = record[reference_field]
        if (not refs or any(not isinstance(ref, str) or not ref.strip() for ref in refs)
                or len(set(refs)) != len(refs)):
            raise ValueError(f"{kind}.{reference_field} must contain distinct nonempty IDs")
    if kind == "prepared":
        hashes = record["source_hashes"]
        if set(hashes) != set(record["source_ids"]) or any(
                not isinstance(value, str) or not _HASH.fullmatch(value) for value in hashes.values()):
            raise ValueError("prepared.source_hashes must identify each source with a SHA-256")
    if kind == "asset":
        if not _HASH.fullmatch(record["file_hash"]):
            raise ValueError("asset.file_hash must be a lowercase SHA-256")
        if record["rights"] not in {"confirmed", "restricted", "unresolved"}:
            raise ValueError("asset.rights must be confirmed, restricted, or unresolved")
    if kind == "candidate" and record["validation_state"] not in {"unverified", "passed", "warning", "failed", "blocked"}:
        raise ValueError("invalid candidate validation state")
    if kind == "motion" and record["evidence"] not in {
        "experimental", "simulated", "modeled", "reconstructed", "illustrative"
    }:
        raise ValueError("motion.evidence is not a supported evidence classification")
    if kind == "motion" and not record["phases"]:
        raise ValueError("motion.phases must describe at least one phase")
    if kind == "shot" and (record["fps"] <= 0 or record["frame_start"] < 1
                           or record["frame_end"] < record["frame_start"]):
        raise ValueError("shot frame range and fps must be positive and ordered")
    if kind == "shot" and (len(record["review_requirements"]) != 2 or
                           set(x for x in record["review_requirements"] if isinstance(x, str)) != {"scientific", "visual"}):
        raise ValueError("shot must require separate scientific and visual review")
    if kind == "job":
        frames = record["frames"]
        if not _HASH.fullmatch(record["shot_hash"]) or not frames or any(type(f) is not int or f < 1 for f in frames) or frames != sorted(set(frames)):
            raise ValueError("job needs a shot SHA-256 and ordered unique positive frames")
        if record["status"] not in {"pending", "running", "complete", "failed", "interrupted", "blocked", "unverified"}:
            raise ValueError("invalid job status")
    if kind == "review":
        if record["review_type"] not in {"scientific", "visual"}:
            raise ValueError("review.review_type must be scientific or visual")
        if record["decision"] not in {"approved", "needs work", "unreviewed"}:
            raise ValueError("invalid human review decision")
        if not _HASH.fullmatch(record["artifact_hash"]):
            raise ValueError("review.artifact_hash must be a lowercase SHA-256")
    canonical_hash(record)
    return record


def stage_identities(*, asset_hashes, selected_assets, mapping, preparation,
                     motion, camera, render, tools):
    """Identify the dependency graph for one shot, excluding unused assets."""
    if not selected_assets or len(set(selected_assets)) != len(selected_assets):
        raise ValueError("selected_assets must contain distinct asset IDs")
    if any(key not in asset_hashes or not isinstance(asset_hashes[key], str)
           or not _HASH.fullmatch(asset_hashes[key]) for key in selected_assets):
        raise ValueError("selected assets must have valid SHA-256 hashes")
    source = canonical_hash({key: asset_hashes[key] for key in sorted(selected_assets)})
    prepared = canonical_hash({"source": source, "mapping": mapping, "settings": preparation,
                               "tools": tools.get("preparation", {})})
    motion_id = canonical_hash({"prepared": prepared, "settings": motion,
                                "tools": tools.get("motion", {})})
    scene = canonical_hash({"motion": motion_id, "camera": camera,
                            "blender": tools.get("blender")})
    render_id = canonical_hash({"scene": scene, "settings": render,
                                "renderer": tools.get("renderer")})
    return {"source": source, "prepared": prepared, "motion": motion_id, "scene": scene,
            "render": render_id, "scientific_review": canonical_hash({"motion": motion_id}),
            "visual_review": canonical_hash({"render": render_id})}
