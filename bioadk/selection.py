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
                     assessments=None, mappings=None, require_verified=False):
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
    if require_verified:
        if candidate_metadata is None or assessments is None or not mappings or not comparison or Path(comparison).suffix.lower() != ".json":
            raise ValueError("verified selection requires metadata, assessments, mappings and a molecular comparison")
        inputs["selection_policy"] = "verified_v1"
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
            verified_chains = {}
            for view in bundle["candidates"]:
                assessment = assessed[normalize_pdb_id(view["accession"]).canonical]
                prepared_hash = assessment.get("prepared_source_sha256")
                if prepared_hash is None:
                    if require_verified:
                        raise ValueError("verified selection requires prepared coordinate evidence")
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
                if require_verified:
                    from .structure_quality import assess_candidate
                    from Bio.PDB.MMCIF2Dict import MMCIF2Dict
                    from .mmcif import assembly_chain_operations
                    operators = assembly_chain_operations(MMCIF2Dict(str(coordinate)), view["assembly_id"])
                    if {chain: operators.get(chain) for chain in view["chain_ids"]} != view.get("assembly_chain_operations"):
                        raise ValueError("comparison assembly operations differ from the pinned coordinates")
                    candidate = index[normalize_pdb_id(view["accession"]).canonical]
                    checked = assess_candidate(candidate, rebuilt, assessment.get("validation_report"),
                                               requirements=assessment["requirements"])
                    if any(checked[field] != assessment.get(field) for field in
                           ("criteria", "exclusions", "warnings", "unresolved_questions")):
                        raise ValueError("assessment criteria differ from the pinned evidence")
                    asu = prepare_mmcif(coordinate, accession=view["accession"], include_chains=view["chain_ids"],
                                        model=view["model_id"])
                    documented = {chain: str(entity["entity_id"]) for entity in candidate["polymer_entities"]
                                  for chain in entity.get("label_asym_ids", [])}
                    for chain_id, chain in asu["chains"].items():
                        if documented.get(chain_id) != str(chain.get("entity_id")):
                            raise ValueError("comparison chain identity differs from candidate metadata")
                        verified_chains[(normalize_pdb_id(view["accession"]).canonical, chain_id)] = chain
            if require_verified:
                from .residue_mapping import map_residues
                for mapping in mappings:
                    sides = []
                    for side in ("source_chain", "target_chain"):
                        identity = mapping[side]
                        key = (normalize_pdb_id(identity["entry_id"]).canonical, identity["label_asym_id"])
                        if key not in verified_chains:
                            raise ValueError("mapping chain is absent from the pinned comparison")
                        sides.append(verified_chains[key])
                    if not all(chain.get("sequence_complete") for chain in sides):
                        raise ValueError("verified mapping requires complete declared polymer sequences")
                    if mapping.get("reference_snapshot_sha256") and not mapping.get("reference_snapshots"):
                        raise ValueError("verified mapping requires its reference snapshots")
                    rebuilt_mapping = map_residues(*sides, reference_mapping=mapping.get("reference_snapshots"))
                    if rebuilt_mapping != mapping:
                        raise ValueError("residue mapping differs from the pinned coordinate evidence")
    return inputs


def selection_is_current(record, intent, candidates, *, source_lock=None, comparison=None, candidate_metadata=None,
                         assessments=None, mappings=None, require_verified=False):
    try:
        current = canonical_hash(selection_inputs(intent,candidates,source_lock,comparison,
                                                 candidate_metadata=candidate_metadata, assessments=assessments,
                                                 mappings=mappings, require_verified=require_verified))
        return record.get("input_identity") == canonical_hash(record.get("inputs")) == current
    except (ValueError, KeyError, TypeError, OSError, RuntimeError):
        return False


def record_selection(intent, candidates, output, *, source_lock=None, comparison=None,
                     choice=None, reason=None, reviewer=None, candidate_metadata=None, chosen_assembly=None,
                     chosen_entity=None, assessments=None, mappings=None, require_verified=False):
    result = select_candidates(intent,candidates,candidate_metadata=candidate_metadata)
    inputs = selection_inputs(intent,candidates,source_lock,comparison,candidate_metadata=candidate_metadata,
                              assessments=assessments,mappings=mappings,require_verified=require_verified)
    if require_verified and not choice:
        raise ValueError("verified selection requires an explicit candidate choice")
    if require_verified and candidate_metadata is None:
        raise ValueError("verified selection requires candidate metadata")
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
            verified_counts = assembly.get("polymer_entity_copy_counts")
            if require_verified and (not isinstance(verified_counts, dict)
                    or type(verified_counts.get(chosen_entity)) is not int or verified_counts[chosen_entity] < 1):
                raise ValueError("verified selection requires verified assembly copy counts")
            counts = assembly.get("polymer_entity_copy_counts") or assembly.get("known_entity_copy_counts") or {}
            if type(counts.get(chosen_entity)) is not int or counts[chosen_entity] < 1:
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
                if require_verified and any(len(ops) != 1 or not ops[0].get("identity_operation")
                        for ops in selected["assembly_chain_operations"].values()):
                    raise ValueError("verified selection requires explicit identity assembly chains")
            if assessments is not None:
                from .structure_quality import assessment_index
                assessment = assessment_index(assessments, candidate_metadata)[normalize_pdb_id(choice).canonical]
                if any(assessment["criteria"].get(name, {}).get("status") == "unmet" for name in ("coverage", "components", "quality")):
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
                if require_verified:
                    req = assessment["requirements"]
                    chosen_chains = set(entity.get("label_asym_ids", [])) & set(selected["chain_ids"])
                    required_chains = set(req.get("required_chain_ids", []))
                    regions = req.get("required_residue_ranges", {})
                    if (reviewed_assembly != chosen_assembly or not chosen_chains & required_chains
                            or not chosen_chains & required_chains & set(regions)
                            or (req.get("minimum_observed_fraction") or 0) <= 0
                            or (req.get("minimum_mapped_fraction") or 0) <= 0
                            or (req.get("minimum_sequence_identity") or 0) <= 0
                            or not req.get("validation_limits")
                            or not assessment.get("prepared_source_sha256")
                            or assessment.get("prepared_coordinate_basis") != "deposited_asu_assembly_chains"
                            or assessment["criteria"]["coverage"]["status"] != "observed"
                            or assessment["criteria"]["components"]["status"] not in ("observed", "not_requested")
                            or assessment["criteria"].get("quality", {}).get("status") != "passed"):
                        raise ValueError("verified selection requires passed quality and bound assembly and coverage requirements")
                    def supports_chosen(mapping):
                        coverage = mapping.get("coverage", {})
                        observed = coverage.get("observed_in_both", 0)
                        lengths = [coverage.get(k, 0) for k in ("source_positions", "target_positions")]
                        observed_pairs = [pair for pair in mapping["pairs"]
                                          if pair["source"]["observed"] and pair["target"]["observed"]]
                        matches = sum(pair["same_residue"] and pair["source"]["letter"].upper() not in {"X", "?", "-"}
                                      for pair in observed_pairs)
                        if (mapping.get("status") != "mapped" or observed <= 0 or not all(n > 0 for n in lengths)
                                or min(observed / n for n in lengths) < req["minimum_mapped_fraction"]
                                or not observed_pairs or matches / len(observed_pairs) < req["minimum_sequence_identity"]):
                            return False
                        for side in ("source", "target"):
                            identity = mapping[side + "_chain"]
                            chain = identity.get("label_asym_id")
                            if (normalize_pdb_id(identity.get("entry_id")).canonical != normalize_pdb_id(choice).canonical
                                    or chain not in chosen_chains & required_chains & set(regions)):
                                continue
                            positions = {int(pair[side]["label_seq_id"]) for pair in observed_pairs}
                            if all(sum(start <= pos <= end for pos in positions) == end - start + 1
                                   for start, end in regions[chain]):
                                return True
                        return False
                    if not any(supports_chosen(mapping) for mapping in mappings):
                        raise ValueError("verified selection requires a residue mapping meeting observed coverage and identity limits")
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
