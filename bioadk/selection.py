"""Persist a candidate comparison and an explicit, hash-bound selection."""

from datetime import datetime, timezone
import json
from pathlib import Path
import re

from .api import select_candidates
from .contracts import canonical_hash
from .worker import sha256_file


def _comparison_manifest(path):
    """Validate a generated comparison bundle, retaining legacy image support."""
    if not path or Path(path).suffix.lower() != ".json":
        return None
    from .compare_view import verify_comparison
    path = Path(path)
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError("invalid comparison manifest") from exc
    if not verify_comparison(manifest, directory=path.parent):
        raise ValueError("comparison files failed their hash check")
    return manifest


def selection_inputs(intent, candidates, source_lock=None, comparison=None, *, candidate_metadata=None,
                     assessments=None, mappings=None):
    source_hashes = {}
    if source_lock:
        lock = json.loads(Path(source_lock).read_text(encoding="utf-8"))
        source_hashes = lock["sha256"]
        if any(c["id"] not in source_hashes for c in candidates):
            raise ValueError("source lock does not cover every candidate")
        source_hashes = {c["id"]:source_hashes[c["id"]] for c in candidates}
        if any(not isinstance(h,str) or not re.fullmatch(r"[0-9a-f]{64}",h) for h in source_hashes.values()):
            raise ValueError("source lock contains an invalid hash")
    preview_hash = sha256_file(comparison) if comparison else None
    inputs = {"intent":intent,"candidates":candidates,"source_sha256":source_hashes,"comparison_sha256":preview_hash}
    if candidate_metadata is not None:
        from .pdb_ids import normalize_pdb_id
        from .rcsb_metadata import candidate_metadata_index
        index = candidate_metadata_index(candidate_metadata)
        keys = {c["id"]: normalize_pdb_id(c["id"]).canonical for c in candidates}
        if set(keys.values()) != set(index):
            raise ValueError("metadata must cover exactly the supplied candidate entries")
        inputs["metadata_sha256"] = {key: index[value]["record_sha256"] for key, value in keys.items()}
    if assessments is not None:
        if candidate_metadata is None:
            raise ValueError("assessments require candidate metadata")
        from .structure_quality import assessment_index
        assessed = assessment_index(assessments, candidate_metadata)
        inputs["assessment_sha256"] = {key: assessed[value]["assessment_sha256"] for key, value in keys.items()}
        if source_lock:
            for key, value in keys.items():
                prepared_hash = assessed[value].get("prepared_source_sha256")
                if prepared_hash and prepared_hash != source_hashes[key]:
                    raise ValueError("assessment refers to a different coordinate source than the source lock")
    if mappings is not None:
        if candidate_metadata is None or not isinstance(mappings, list) or not mappings:
            raise ValueError("mappings require candidate metadata and a nonempty list")
        from .residue_mapping import verify_mapping
        allowed = set(keys.values())
        digests = []
        for mapping in mappings:
            if not verify_mapping(mapping):
                raise ValueError("residue mapping failed its hash check")
            for side in ("source_chain", "target_chain"):
                if normalize_pdb_id(mapping[side].get("entry_id")).canonical not in allowed:
                    raise ValueError("residue mapping refers to an unrelated candidate")
            digests.append(mapping["mapping_sha256"])
        inputs["mapping_sha256"] = sorted(set(digests))
    bundle = _comparison_manifest(comparison)
    if bundle is not None:
        if candidate_metadata is None:
            raise ValueError("a molecular comparison requires candidate metadata")
        from .pdb_ids import normalize_pdb_id
        bundle_metadata = {normalize_pdb_id(c["accession"]).canonical: c["metadata_sha256"]
                           for c in bundle["candidates"]}
        expected = {value: index[value]["record_sha256"] for value in keys.values()}
        if bundle_metadata != expected or bundle["mapping_sha256"] != inputs.get("mapping_sha256", []):
            raise ValueError("comparison refers to different metadata or mappings")
        if source_lock:
            locked = {normalize_pdb_id(key).canonical: value for key, value in source_hashes.items()}
            if any(locked.get(normalize_pdb_id(c["accession"]).canonical) != c["coordinate_sha256"]
                   for c in bundle["candidates"]):
                raise ValueError("comparison refers to different coordinate sources")
        if assessments is not None:
            for view in bundle["candidates"]:
                assessment = assessed[normalize_pdb_id(view["accession"]).canonical]
                prepared_hash = assessment.get("prepared_source_sha256")
                if prepared_hash is None:
                    continue
                if prepared_hash != view["coordinate_sha256"]:
                    raise ValueError("assessment and comparison use different coordinate sources")
                if assessment.get("prepared_coordinate_basis") != "deposited_asu_assembly_chains":
                    raise ValueError("comparison requires an assembly-chain assessment from the deposited coordinates")
                if assessment.get("prepared_model_id") != view.get("model_id"):
                    raise ValueError("assessment and comparison use different coordinate models")
                if not set(view["chain_ids"]) <= set(assessment.get("prepared_chain_ids", [])):
                    raise ValueError("assessment does not cover the comparison chains")
                assembly = assessment.get("prepared_assembly_id")
                if assembly != view["assembly_id"]:
                    raise ValueError("assessment and comparison use different assemblies")
                from .mmcif import prepare_mmcif, prepared_trace_hash
                coordinate = Path(comparison).parent / "structures" / (view["coordinate_sha256"] + ".cif")
                rebuilt = prepare_mmcif(coordinate, accession=view["accession"], assembly=view["assembly_id"],
                    include_chains=assessment["prepared_chain_ids"], model=view["model_id"],
                    assembly_from_deposited=True)
                if prepared_trace_hash(rebuilt) != assessment.get("prepared_trace_sha256"):
                    raise ValueError("assessment trace differs from the pinned coordinate source")
    return inputs


def selection_is_current(record, intent, candidates, *, source_lock=None, comparison=None, candidate_metadata=None,
                         assessments=None, mappings=None):
    try:
        current = canonical_hash(selection_inputs(intent,candidates,source_lock,comparison,
                                                 candidate_metadata=candidate_metadata, assessments=assessments,
                                                 mappings=mappings))
        return record.get("input_identity") == canonical_hash(record.get("inputs")) == current
    except (ValueError, KeyError, TypeError, OSError, RuntimeError):
        return False


def record_selection(intent, candidates, output, *, source_lock=None, comparison=None,
                     choice=None, reason=None, reviewer=None, candidate_metadata=None, chosen_assembly=None,
                     chosen_entity=None, assessments=None, mappings=None):
    result = select_candidates(intent,candidates,candidate_metadata=candidate_metadata)
    inputs = selection_inputs(intent,candidates,source_lock,comparison,candidate_metadata=candidate_metadata,
                              assessments=assessments,mappings=mappings)
    decision = None
    if chosen_assembly is not None and (not choice or candidate_metadata is None):
        raise ValueError("an assembly choice requires a candidate choice and metadata")
    if chosen_entity is not None and (not choice or candidate_metadata is None):
        raise ValueError("an entity choice requires a candidate choice and metadata")
    if choice:
        if not reason or not reason.strip() or not reviewer or not reviewer.strip():
            raise ValueError("an explicit choice requires a reason and reviewer")
        if choice not in {c["id"] for c in result["candidates"]}:
            raise ValueError("selected candidate does not match the intent")
        if not all(key in intent for key in ("organism","mechanism")):
            raise ValueError("resolve organism and mechanism before selecting")
        if candidate_metadata is not None:
            from .pdb_ids import normalize_pdb_id
            from .rcsb_metadata import candidate_metadata_index
            evidence = candidate_metadata_index(candidate_metadata)[normalize_pdb_id(choice).canonical]
            if evidence["status"] == "unavailable":
                raise ValueError("cannot select a candidate with unavailable metadata")
            if chosen_assembly is None or chosen_assembly not in {a["assembly_id"] for a in evidence["assemblies"]}:
                raise ValueError("choose a documented assembly for the selected candidate")
            matching = result["candidate_evidence"][choice]["matching_entity_ids"]
            if not matching:
                raise ValueError("the candidate molecule and organism need matching evidence on one polymer entity")
            if chosen_entity is None:
                if len(matching) != 1:
                    raise ValueError("choose an explicit matching polymer entity")
                chosen_entity = matching[0]
            if chosen_entity not in matching:
                raise ValueError("the chosen polymer entity does not support the candidate identity")
            assembly = next(a for a in evidence["assemblies"] if a["assembly_id"] == chosen_assembly)
            counts = assembly.get("polymer_entity_copy_counts") or assembly.get("known_entity_copy_counts") or {}
            if not isinstance(counts.get(chosen_entity), int) or counts[chosen_entity] < 1:
                raise ValueError("the chosen polymer entity is unverified in the selected assembly")
            entity = next(e for e in evidence["polymer_entities"] if str(e["entity_id"]) == chosen_entity)
            bundle = _comparison_manifest(comparison)
            if bundle is not None:
                from .pdb_ids import normalize_pdb_id
                selected_view = next(v for v in bundle["candidates"]
                    if normalize_pdb_id(v["accession"]).canonical == normalize_pdb_id(choice).canonical)
                if not set(entity.get("label_asym_ids", [])) & set(selected_view["chain_ids"]):
                    raise ValueError("comparison does not display the chosen polymer entity")
            bundle = _comparison_manifest(comparison)
            if bundle is not None:
                selected = next(c for c in bundle["candidates"]
                                if normalize_pdb_id(c["accession"]).canonical == normalize_pdb_id(choice).canonical)
                if selected["assembly_id"] != chosen_assembly:
                    raise ValueError("comparison shows a different assembly")
            if assessments is not None:
                from .structure_quality import assessment_index
                assessment = assessment_index(assessments, candidate_metadata)[normalize_pdb_id(choice).canonical]
                if any(assessment["criteria"][name]["status"] == "unmet" for name in ("coverage", "components")):
                    raise ValueError("the candidate has an unmet shot requirement")
                reviewed_assembly = assessment["requirements"].get("assembly_id")
                if reviewed_assembly is not None and reviewed_assembly != chosen_assembly:
                    raise ValueError("assessment refers to a different assembly")
                if (assessment.get("prepared_source_sha256")
                        and assessment.get("prepared_assembly_id") != chosen_assembly):
                    raise ValueError("prepare the selected assembly before recording its assessment")
                if (assessment.get("prepared_source_sha256") and not
                        set(entity.get("label_asym_ids", [])) & set(assessment.get("prepared_chain_ids", []))):
                    raise ValueError("assessment does not cover the chosen polymer entity")
        decision = {"candidate_id":choice,"reason":reason,"reviewer":reviewer,
                    "created_at":datetime.now(timezone.utc).isoformat()}
        if chosen_assembly is not None:
            decision["assembly_id"] = chosen_assembly
        if chosen_entity is not None:
            decision["polymer_entity_id"] = chosen_entity
    elif reason or reviewer:
        raise ValueError("reason and reviewer require an explicit choice")
    record = {"schema_version":2 if candidate_metadata is not None else 1,"input_identity":canonical_hash(inputs),"inputs":inputs,
              "comparison":result,"decision":decision,"status":"selected" if decision else
              ("selection_needed" if result["status"]=="selected" else result["status"])}
    output = Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open("x",encoding="utf-8") as stream:
        json.dump(record,stream,indent=2,ensure_ascii=False)
        stream.write("\n")
    return record
