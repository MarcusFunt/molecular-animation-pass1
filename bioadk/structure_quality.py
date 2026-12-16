"""Evidence-based structure assessment using wwPDB validation reports."""

from datetime import datetime, timezone
import gzip
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from .contracts import canonical_hash
from .pdb_ids import normalize_pdb_id
from .rcsb_metadata import _write_once, candidate_metadata_index, verify_candidate_record
from .worker import atomic_json


_LIMIT = 64 * 1024 * 1024
_MISSING = {"", ".", "?", "notavailable", "n/a", "na", "none", "null"}


def validation_url(accession, *, archive=None):
    identifier = normalize_pdb_id(accession)
    archive = archive or ("current" if identifier.legacy else "beta")
    if archive == "current" and identifier.legacy:
        code = identifier.legacy.lower()
        return f"https://files.wwpdb.org/pub/pdb/validation_reports/{code[1:3]}/{code}/{code}_validation.xml.gz"
    if archive == "beta":
        code = identifier.canonical
        return (f"https://files-beta.wwpdb.org/pub/wwpdb/pdb/data/entries/{code[-3:-1]}/"
                f"{code}/validation_reports/{code}_validation.xml.gz")
    raise ValueError("the current archive requires a legacy ID; archive must be current or beta")


def _seal(record, field):
    data = {k: v for k, v in record.items() if k != field}
    return {**data, field: canonical_hash(data)}


def _verified(record, field):
    try:
        return isinstance(record, dict) and _seal(record, field)[field] == record[field]
    except (ValueError, KeyError, TypeError):
        return False


def assessment_index(assessments, candidate_metadata):
    if not isinstance(assessments, list) or not assessments:
        raise ValueError("assessments must be a nonempty list")
    candidates = candidate_metadata_index(candidate_metadata)
    index = {}
    for assessment in assessments:
        if not _verified(assessment, "assessment_sha256"):
            raise ValueError("assessment failed its hash check")
        key = normalize_pdb_id(assessment.get("accession")).canonical
        if key not in candidates or assessment.get("candidate_sha256") != candidates[key]["record_sha256"]:
            raise ValueError("assessment does not match the candidate snapshot")
        if key in index:
            raise ValueError("duplicate candidate assessment")
        index[key] = assessment
    if set(index) != set(candidates):
        raise ValueError("assessments must cover every candidate")
    return index


def _method(bins):
    parts = {p.strip().lower() for p in (bins or "").split(",")}
    for label in ("xray", "em", "nmr"):
        if label in parts:
            return label
    return "unknown"


def _experimental_methods(methods):
    result = set()
    for method in methods:
        name = str(method).upper()
        if "X-RAY" in name:
            result.add("xray")
        if "ELECTRON MICROSCOPY" in name:
            result.add("em")
        if "NMR" in name:
            result.add("nmr")
    return result


def _metric(attrs, fields, unit, applicability, *, maximum=None):
    field = next((name for name in fields if name in attrs), fields[0])
    raw = attrs.get(field)
    result = {"value": None, "unit": unit, "source_field": field,
              "applicability": applicability, "status": "unavailable"}
    if applicability == "not_applicable":
        return {**result, "status": "not_applicable"}
    if applicability == "unverified":
        return {**result, "status": "unverified"}
    if raw is None or str(raw).strip().lower() in _MISSING:
        return result
    try:
        value = float(raw)
        if not math.isfinite(value) or value < 0 or (maximum is not None and value > maximum):
            return result
    except (ValueError, TypeError):
        return result
    return {**result, "value": value, "status": "available"}


def parse_validation_report(raw: bytes, accession: str, *, source_url: str, retrieved_at=None):
    """Parse entry-wide metrics from a bounded wwPDB XML or gzip response."""
    identifier = normalize_pdb_id(accession)
    if not isinstance(raw, bytes) or len(raw) > _LIMIT:
        raise ValueError("invalid or oversized validation report")
    try:
        if raw.startswith(b"\x1f\x8b"):
            with gzip.GzipFile(fileobj=BytesIO(raw)) as stream:
                xml = stream.read(_LIMIT + 1)
        else:
            xml = raw
        if len(xml) > _LIMIT or b"<!DOCTYPE" in xml.upper() or b"<!ENTITY" in xml.upper():
            raise ValueError("unsafe or oversized validation XML")
        root = ET.fromstring(xml)
    except (ET.ParseError, OSError, EOFError) as exc:
        raise ValueError("malformed validation report") from exc
    if root.tag != "wwPDB-validation-information":
        raise ValueError("unexpected validation XML root")
    entries = root.findall("Entry")
    if len(entries) != 1:
        raise ValueError("validation report must contain one entry")
    attrs = entries[0].attrib
    ids = [attrs[k] for k in ("pdbid", "extended_pdbid") if attrs.get(k) and attrs[k].upper() != "XXXX"]
    try:
        if not ids or any(normalize_pdb_id(value).canonical != identifier.canonical for value in ids):
            raise ValueError("validation report identity mismatch")
    except ValueError as exc:
        raise ValueError("validation report identity mismatch") from exc
    method = _method(attrs.get("percentilebins"))
    def applies(*methods):
        return "unverified" if method == "unknown" else "applicable" if method in methods else "not_applicable"
    general = applies("xray", "em", "nmr")
    resolution_fields = ["EMDB-resolution", "PDB-resolution"] if method == "em" else ["PDB-resolution"]
    metrics = {
        "resolution": _metric(attrs, resolution_fields, "angstrom", applies("xray", "em")),
        "r_work": _metric(attrs, ["PDB-R"], "fraction", applies("xray"), maximum=1),
        "r_free": _metric(attrs, ["PDB-Rfree"], "fraction", applies("xray"), maximum=1),
        "clashscore": _metric(attrs, ["clashscore", "clashscore-full-length"], "clashes_per_1000_atoms", general),
        "rama_outliers": _metric(attrs, ["percent-rama-outliers", "percent-rama-outliers-full-length"], "percent", general, maximum=100),
        "rotamer_outliers": _metric(attrs, ["percent-rota-outliers", "percent-rota-outliers-full-length"], "percent", general, maximum=100),
        "q_score": _metric(attrs, ["Q_score"], "dimensionless", applies("em"), maximum=1),
    }
    return _seal({"schema_version": 1, "accession": identifier.accession, "canonical_accession": identifier.canonical,
        "method": method, "metrics": metrics, "source_url": source_url, "retrieved_at": retrieved_at,
        "raw_sha256": hashlib.sha256(raw).hexdigest(), "xml_sha256": hashlib.sha256(xml).hexdigest(),
        "report_revision": attrs.get("PDB-revision-date"), "xml_creation_date": attrs.get("XMLcreationDate")},
        "report_sha256")


def fetch_validation(client, accession, *, offline=False, archive=None):
    """Keep immutable raw reports and snapshots; offline reuse verifies both."""
    identifier = normalize_pdb_id(accession)
    cache = Path(client.cache_dir)
    index = cache / "validation" / "index" / f"{identifier.accession}.json"
    if offline:
        try:
            pointer = json.loads(index.read_text(encoding="utf-8"))
            digest = pointer["report_sha256"]
            if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise ValueError("invalid report pointer")
            record = json.loads((cache / "validation" / "records" / f"{digest}.json").read_text(encoding="utf-8"))
            raw_digest = record["raw_sha256"]
            if (not _verified(record, "report_sha256") or record["report_sha256"] != digest
                    or record["canonical_accession"] != identifier.canonical
                    or not re.fullmatch(r"[0-9a-f]{64}", raw_digest)
                    or hashlib.sha256((cache / "validation" / "raw" / f"{raw_digest}.xml.gz").read_bytes()).hexdigest() != raw_digest):
                raise ValueError("invalid cached report")
            return record
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise RuntimeError(f"no verified offline validation report for {identifier.accession}") from exc
    url = validation_url(accession, archive=archive)
    raw = client._request(url, max_bytes=_LIMIT)
    record = parse_validation_report(raw, accession, source_url=url,
                                     retrieved_at=datetime.now(timezone.utc).isoformat())
    raw_digest, digest = record["raw_sha256"], record["report_sha256"]
    _write_once(cache / "validation" / "raw" / f"{raw_digest}.xml.gz", raw)
    encoded = (json.dumps(record, indent=2, allow_nan=False) + "\n").encode()
    _write_once(cache / "validation" / "records" / f"{digest}.json", encoded)
    atomic_json(index, {"report_sha256": digest})
    return record


def assess_candidate(candidate: dict, prepared: dict | None = None, validation: dict | None = None,
                     *, requirements: dict | None = None) -> dict:
    """Assess evidence by criterion. Human scientific and visual review remain open."""
    if not verify_candidate_record(candidate):
        raise ValueError("candidate record failed its identity or hash check")
    identity = normalize_pdb_id(candidate["accession"])
    requirements = requirements or {}
    allowed = {"assembly_id", "required_entity_ids", "required_chain_ids", "required_component_ids",
               "minimum_observed_fraction"}
    if not isinstance(requirements, dict) or set(requirements) - allowed:
        raise ValueError("unsupported shot requirements")
    for key in ("required_entity_ids", "required_chain_ids", "required_component_ids"):
        if key in requirements and (not isinstance(requirements[key], list)
                or any(not isinstance(v, str) or not v for v in requirements[key])):
            raise ValueError(f"{key} must be a list of identifiers")
    minimum = requirements.get("minimum_observed_fraction")
    if minimum is not None and (type(minimum) not in (int, float) or not 0 <= minimum <= 1):
        raise ValueError("minimum_observed_fraction must be between zero and one")
    assembly_id = requirements.get("assembly_id")
    if assembly_id is not None and (not isinstance(assembly_id, str)
            or assembly_id not in {a["assembly_id"] for a in candidate.get("assemblies", [])}):
        raise ValueError("requested assembly is not documented in candidate metadata")
    if validation is not None:
        if (not _verified(validation, "report_sha256")
                or normalize_pdb_id(validation.get("accession")).canonical != identity.canonical):
            raise ValueError("validation report identity or hash mismatch")
        methods = _experimental_methods((candidate.get("entry") or {}).get("methods", []))
        if methods and validation["method"] != "unknown" and validation["method"] not in methods:
            raise ValueError("validation report experimental method does not match the candidate")
        metric_status = "observed" if any(m["status"] == "available" for m in validation["metrics"].values()) else "unverified"
        validation_criterion = {"status": metric_status, "scope": "entry",
                               "report_sha256": validation["report_sha256"],
                               "method": validation["method"], "metrics": validation["metrics"],
                               "source_url": validation["source_url"], "raw_sha256": validation["raw_sha256"]}
    else:
        validation_criterion = {"status": "unverified", "reason": "No verified validation report supplied."}
    warnings, questions, exclusions, coverage = [], [], [], {}
    chains = {}
    if prepared is not None:
        from .mmcif import prepared_trace_hash
        if (normalize_pdb_id(prepared.get("accession")).canonical != identity.canonical
                or not re.fullmatch(r"[0-9a-f]{64}", str(prepared.get("source_sha256", "")))):
            raise ValueError("prepared structure identity or source hash is invalid")
        if not prepared.get("model_id") or prepared.get("coordinate_basis") not in (
                "deposited_asu", "deposited_asu_assembly_chains", "archive_assembly"):
            raise ValueError("prepared coordinate model or basis is missing")
        if requirements.get("assembly_id") is not None and prepared.get("assembly") != requirements["assembly_id"]:
            raise ValueError("prepared assembly does not match the requested assembly")
        chains = prepared.get("chains", {})
        entities = {str(e["entity_id"]): e for e in candidate.get("polymer_entities", [])}
        for chain_id, chain in sorted(chains.items()):
            entity = entities.get(str(chain.get("entity_id")), {})
            length = entity.get("sequence_length") or len(entity.get("sequence") or "") or None
            if type(length) is not int or length <= 0:
                length = None
            def valid_coordinate(residue):
                xyz = residue.get("coordinate_angstrom")
                return (isinstance(xyz, (list, tuple)) and len(xyz) == 3
                        and all(type(v) in (int, float) and math.isfinite(v) for v in xyz))
            observed = {str(r["label_seq_id"]) for r in chain.get("residues", [])
                        if r.get("label_seq_id") is not None and valid_coordinate(r)}
            valid = {s for s in observed if s.isdigit() and (length is None or 1 <= int(s) <= length)}
            fraction = len(valid) / length if length and len(valid) <= length else None
            coverage[chain_id] = {"entity_id": chain.get("entity_id"), "observed_residues": len(valid),
                                  "sequence_length": length, "fraction": fraction}
    required_chains = set(requirements.get("required_chain_ids", []))
    required_entities = set(requirements.get("required_entity_ids", []))
    observed_entities = {str(c.get("entity_id")) for c in chains.values()}
    if prepared is None:
        coverage_status = "unverified"
    elif required_chains - set(chains) or required_entities - observed_entities:
        coverage_status = "unmet"
        if required_chains - set(chains):
            exclusions.append({"criterion": "coverage", "reason": "Required chains are absent.",
                               "identifiers": sorted(required_chains - set(chains))})
        if required_entities - observed_entities:
            exclusions.append({"criterion": "coverage", "reason": "Required entities are absent.",
                               "identifiers": sorted(required_entities - observed_entities)})
    elif minimum is not None and any(c["fraction"] is not None and c["fraction"] < minimum
                                      for c in coverage.values()):
        coverage_status = "unmet"
        exclusions.append({"criterion": "coverage", "reason": "Observed coverage is below the requested minimum.",
                           "chains": sorted(k for k, c in coverage.items()
                                            if c["fraction"] is not None and c["fraction"] < minimum)})
    elif any(c["fraction"] is None or c["observed_residues"] == 0
             for c in coverage.values()):
        coverage_status = "review"
    else:
        coverage_status = "observed" if coverage else "unverified"
    required_components = set(requirements.get("required_component_ids", []))
    components = None if prepared is None else prepared.get("observed_components")
    observed_components = {str(c.get("component_id")) for c in components} if isinstance(components, list) else set()
    component_status = ("not_requested" if not required_components else "unverified" if components is None
                        else "unmet" if required_components - observed_components else "observed")
    if component_status == "unmet":
        exclusions.append({"criterion": "components", "reason": "Required components were not observed.",
                           "identifiers": sorted(required_components - observed_components)})
    if validation_criterion["status"] == "unverified":
        warnings.append("Experimental validation is unavailable.")
    if coverage_status != "observed":
        questions.append("Confirm the required chains and local residue coverage for the shot.")
    if component_status in ("unverified", "unmet"):
        questions.append("Confirm required components in the chosen coordinate assembly.")
    questions.append("Review biological state and mechanism against the intended animation.")
    return _seal({"schema_version": 1, "accession": identity.accession,
        "candidate_sha256": candidate["record_sha256"], "requirements": requirements,
        "prepared_source_sha256": prepared.get("source_sha256") if prepared else None,
        "prepared_sha256": canonical_hash(prepared) if prepared else None,
        "prepared_trace_sha256": prepared_trace_hash(prepared) if prepared else None,
        "prepared_model_id": prepared.get("model_id") if prepared else None,
        "prepared_assembly_id": prepared.get("assembly") if prepared else None,
        "prepared_coordinate_basis": prepared.get("coordinate_basis") if prepared else None,
        "prepared_chain_ids": sorted(chains),
        "criteria": {"validation": validation_criterion, "coverage": {"status": coverage_status, "chains": coverage},
            "components": {"status": component_status, "required": sorted(required_components),
                "observed": sorted(observed_components),
                "missing": sorted(required_components - observed_components) if components is not None else None}},
        "exclusions": exclusions, "warnings": warnings, "unresolved_questions": questions, "scientific_review": "required",
        "visual_review": "required"}, "assessment_sha256")
