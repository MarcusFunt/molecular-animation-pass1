"""Bounded RCSB discovery with pinned evidence and explicit scientific review."""

import json
from pathlib import Path
import re

from .api import matching_candidate_entities
from .mmcif import assembly_chain_operations, prepare_mmcif
from .pdb_ids import normalize_pdb_id
from .rcsb_metadata import candidate_metadata_index, collect_candidate_metadata
from .rcsb_query import validate_query
from .structure_quality import assess_candidate, fetch_validation, validate_shot_requirements


def validate_discovery_request(request):
    """Require a complete intent and explicit, bounded scientific criteria."""
    if (not isinstance(request, dict)
            or set(request) != {"schema_version", "intent", "query", "requirements", "limits"}
            or type(request["schema_version"]) is not int or request["schema_version"] != 1):
        raise ValueError("discovery requires a version 1 request")
    intent = request["intent"]
    if (not isinstance(intent, dict) or set(intent) != {"molecule", "organism", "mechanism"}
            or any(not isinstance(value, str) or not value.strip() for value in intent.values())):
        raise ValueError("discovery requires molecule, organism and mechanism")
    validate_query(request["query"])
    requirements = validate_shot_requirements(request["requirements"])
    if not requirements.get("validation_limits") or not (requirements.get("minimum_observed_fraction") or 0) > 0:
        raise ValueError("discovery requires validation limits and positive observed coverage")
    limits = request["limits"]
    bounds = {"max_candidates": 50, "page_size": 100, "max_assemblies_per_candidate": 10}
    if (not isinstance(limits, dict) or set(limits) != set(bounds)
            or any(type(limits[key]) is not int or not 1 <= limits[key] <= maximum
                   for key, maximum in bounds.items())):
        raise ValueError("invalid discovery limits")
    return request


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")


def _search(request, client):
    limits = request["limits"]
    pages, ids, seen = [], [], set()
    offset, scanned, truncated = 0, 0, False
    while scanned < limits["max_candidates"]:
        rows = min(limits["page_size"], limits["max_candidates"] - scanned)
        page = client.search_query(request["query"], start=offset, rows=rows, return_type="entry")
        raw_ids = page.get("candidate_ids")
        if not isinstance(raw_ids, list) or len(raw_ids) > rows:
            raise RuntimeError("invalid discovery search page")
        pages.append(page)
        for value in raw_ids:
            identity = normalize_pdb_id(value)
            if identity.canonical not in seen:
                ids.append(identity.accession)
                seen.add(identity.canonical)
        scanned += len(raw_ids)
        next_offset = page.get("next_offset")
        if next_offset is None:
            truncated = bool(page.get("warnings") and any("limit" in str(w).lower() for w in page["warnings"]))
            break
        if type(next_offset) is not int or not raw_ids or next_offset != offset + len(raw_ids):
            raise RuntimeError("non-advancing discovery search page")
        offset = next_offset
        if scanned == limits["max_candidates"]:
            truncated = True
    return pages, ids, truncated


def _assess_entry(request, client, candidate, root):
    accession = normalize_pdb_id(candidate["accession"]).accession
    matching = matching_candidate_entities(request["intent"], candidate)
    result = {"accession": accession, "metadata_sha256": candidate["record_sha256"],
              "metadata_status": candidate["status"], "matching_entity_ids": matching,
              "status": "needs_review", "assemblies": [], "notes": []}
    if candidate["status"] == "unavailable" or not matching:
        result["notes"].append("Molecule and organism lack matching evidence on one polymer entity.")
        return result, False
    requested = request["requirements"]
    assemblies = []
    for assembly in candidate["assemblies"]:
        aid = assembly.get("assembly_id")
        if not isinstance(aid, str) or not re.fullmatch(r"[1-9][0-9]{0,3}", aid):
            continue
        if requested.get("assembly_id") and aid != requested["assembly_id"]:
            continue
        counts = assembly.get("polymer_entity_copy_counts")
        if isinstance(counts, dict) and any(type(counts.get(e)) is int and counts[e] > 0 for e in matching):
            assemblies.append(assembly)
    assemblies.sort(key=lambda item: int(item["assembly_id"]))
    cap = request["limits"]["max_assemblies_per_candidate"]
    truncated = len(assemblies) > cap
    if not assemblies:
        result["notes"].append("No assembly has verified copies of a matching polymer entity.")
        return result, truncated
    try:
        coordinate = client.fetch(accession)
        from Bio.PDB.MMCIF2Dict import MMCIF2Dict
        coordinate_cif = MMCIF2Dict(str(coordinate["path"]))
    except (OSError, RuntimeError, ValueError) as exc:
        result["notes"].append(f"Coordinate retrieval failed: {exc}")
        return result, truncated
    try:
        validation = fetch_validation(client, accession)
        _write(root / "validation" / f"{accession}.json", validation)
    except (OSError, RuntimeError, ValueError) as exc:
        validation = None
        result["notes"].append(f"Validation is unavailable: {exc}")
    entities = {str(e["entity_id"]): e for e in candidate["polymer_entities"]}
    for assembly in assemblies[:cap]:
        aid = assembly["assembly_id"]
        row = {"assembly_id": aid, "polymer_entity_copy_counts": assembly["polymer_entity_copy_counts"],
               "status": "needs_review"}
        result["assemblies"].append(row)
        matching_here = [e for e in matching if assembly["polymer_entity_copy_counts"].get(e, 0) > 0]
        chains = set(requested.get("required_chain_ids", [])) | set(requested.get("required_residue_ranges", {}))
        for entity in set(matching_here) | set(requested.get("required_entity_ids", [])):
            chains.update(entities.get(entity, {}).get("label_asym_ids", []))
        row["matching_entity_ids"] = matching_here
        try:
            operations = assembly_chain_operations(coordinate_cif, aid)
            polymer_chains = {chain for entity in entities.values() for chain in entity.get("label_asym_ids", [])}
            chains &= set(operations) & polymer_chains
            matching_chains = {chain for entity in matching_here for chain in entities[entity].get("label_asym_ids", [])}
            if not chains & matching_chains:
                raise ValueError("matching polymer chains are absent from the deposited assembly")
            prepared = prepare_mmcif(coordinate["path"], accession=accession, assembly=aid,
                                     include_chains=sorted(chains), assembly_from_deposited=True)
            requirements = {**requested, "assembly_id": aid}
            assessment = assess_candidate(candidate, prepared, validation, requirements=requirements)
            stem = f"{accession}-assembly-{aid}"
            prepared_path, assessment_path = f"prepared/{stem}.json", f"assessments/{stem}.json"
            _write(root / prepared_path, prepared)
            _write(root / assessment_path, assessment)
            criteria = assessment["criteria"]
            quality, coverage, components = (criteria[key]["status"] for key in ("quality", "coverage", "components"))
            status = ("excluded" if "unmet" in (quality, coverage, components) else
                      "meets_configured_checks" if quality == "passed" and coverage == "observed"
                      and components in ("observed", "not_requested") else "needs_review")
            chain_operations = {chain: operations.get(chain, []) for chain in sorted(chains)}
            if any(len(ops) != 1 or not ops[0].get("identity_operation") for ops in chain_operations.values()):
                if status == "meets_configured_checks":
                    status = "needs_review"
                row["note"] = "Assembly copies require explicit symmetry expansion or review."
            row.update(status=status, quality_status=quality, coverage_status=coverage,
                       component_status=components, prepared_path=prepared_path, assessment_path=assessment_path,
                       assembly_chain_operations=chain_operations,
                       coordinate_sha256=prepared["source_sha256"], assessment_sha256=assessment["assessment_sha256"],
                       coordinate_basis=prepared["coordinate_basis"])
        except (OSError, RuntimeError, ValueError) as exc:
            row["error"] = str(exc)
    statuses = {row["status"] for row in result["assemblies"]}
    result["status"] = ("meets_configured_checks" if "meets_configured_checks" in statuses
                        else "needs_review" if "needs_review" in statuses else "excluded")
    return result, truncated


def run_discovery(request, client, output_dir):
    """Search, collect metadata and assess assemblies. Never make a selection."""
    validate_discovery_request(request)
    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=False)
    _write(root / "request.json", request)
    pages, ids, truncated = _search(request, client)
    _write(root / "search-pages.json", pages)
    metadata = collect_candidate_metadata(client, ids) if ids else []
    index = candidate_metadata_index(metadata) if metadata else {}
    if set(index) != {normalize_pdb_id(value).canonical for value in ids}:
        raise RuntimeError("metadata does not cover the search results")
    _write(root / "metadata.json", metadata)
    candidates = []
    for accession in ids:
        candidate, limited = _assess_entry(request, client, index[normalize_pdb_id(accession).canonical], root)
        candidates.append(candidate)
        truncated |= limited
    report = {"schema_version": 1, "selection_status": "review_required", "truncated": truncated,
              "candidates": candidates, "notes": [
                  "Mechanism, biological state and local structural details require scientific review.",
                  "Assembly-chain preparation does not expand nonidentity symmetry operations."]}
    _write(root / "report.json", report)
    return report
