"""Reproducible, locally served MolViewSpec comparisons for scientific review."""

import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import tempfile

from .contracts import canonical_hash
from .mmcif import assembly_chain_operations, prepare_mmcif
from .pdb_ids import normalize_pdb_id
from .rcsb_metadata import candidate_metadata_index
from .residue_mapping import verify_mapping
from .worker import sha256_file


PALETTE = ("#4677C8", "#D77A3C", "#579B78", "#9669B5")
MOLSTAR_VERSION = "5.13.1"
VIEWER_ASSETS = {
    "build/viewer/molstar.js": "4fc6493c2471db8834dcc391151b344d7017e4eb8a4eb76c152be5f9dbd23874",
    "build/viewer/molstar.css": "22fbf73b75c11ef57687d08437c95dbfe8430ea895264f6da2b9b01e28bacc49",
    "LICENSE": "aa42900c6ea7bfcf22d25a4c369025e01a526c66501fd9193f9a8aecee7a0753",
}


def _id(value):
    return normalize_pdb_id(value).accession


def _write_json(path, value):
    path.write_bytes((json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8"))


def _node(kind, params=None, children=None):
    node = {"kind": kind}
    if params is not None:
        node["params"] = params
    if children:
        node["children"] = children
    return node


def _vector(value, name):
    if (not isinstance(value, list) or len(value) != 3
            or any(type(v) not in (int, float) or not math.isfinite(v) for v in value)):
        raise ValueError(f"{name} must be a finite three-dimensional vector")
    return value


def _camera(value):
    if value is None:
        return None
    if not isinstance(value, dict) or set(value) - {"position", "target", "up"}:
        raise ValueError("camera requires position, target and optional up")
    position, target = (_vector(value.get(k), k) for k in ("position", "target"))
    up = _vector(value.get("up", [0, 1, 0]), "up")
    direction = [position[i] - target[i] for i in range(3)]
    cross = [direction[(i + 1) % 3] * up[(i + 2) % 3] - direction[(i + 2) % 3] * up[(i + 1) % 3]
             for i in range(3)]
    if not any(direction) or not any(cross):
        raise ValueError("camera direction and up must be nonzero and nonparallel")
    return {"position": position, "target": target, "up": up}


def _missing(chain_id, chain):
    if not chain.get("sequence_complete"):
        return []
    missing = [int(p["label_seq_id"]) for p in chain["sequence_positions"] if not p["observed"]]
    result = []
    for pos in missing:
        if result and result[-1]["end"] + 1 == pos:
            result[-1]["end"] = pos
        else:
            result.append({"label_asym_id": chain_id, "begin": pos, "end": pos})
    return result


def _assembly_operations(path, assembly):
    try:
        from Bio.PDB.MMCIF2Dict import MMCIF2Dict
    except ImportError as exc:
        raise RuntimeError("comparison preparation requires Biopython") from exc
    return assembly_chain_operations(MMCIF2Dict(str(path)), assembly)


def _fit_matches(a, b):
    """Compare complete recomputed fit records, allowing floating-point roundoff."""
    if type(a) is bool or type(b) is bool:
        return type(a) is type(b) and a == b
    if type(a) in (float, int) and type(b) in (float, int):
        return math.isfinite(a) and math.isfinite(b) and math.isclose(a, b, rel_tol=1e-8, abs_tol=1e-6)
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_fit_matches(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_fit_matches(x, y) for x, y in zip(a, b))
    return type(a) is type(b) and a == b


def _fit_transform(fit):
    if not isinstance(fit, dict):
        raise ValueError("fit must be a recorded rigid fit")
    matrix = fit.get("rotation_row_vector")
    translation = _vector(fit.get("translation_angstrom"), "fit translation")
    if not isinstance(matrix, list) or len(matrix) != 3:
        raise ValueError("fit rotation must be a 3 by 3 matrix")
    for row in matrix:
        _vector(row, "fit rotation")
    for i in range(3):
        for j in range(3):
            dot = sum(matrix[i][k] * matrix[j][k] for k in range(3))
            if abs(dot - int(i == j)) > 1e-5:
                raise ValueError("fit rotation must be orthonormal")
    a, b, c = matrix
    determinant = (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
                   + a[2] * (b[0] * c[1] - b[1] * c[0]))
    if abs(determinant - 1) > 1e-5:
        raise ValueError("fit rotation must be a proper rotation")
    # Row-vector rotation transposed to a column-vector matrix, flattened column-major.
    return {"rotation": [v for row in matrix for v in row], "translation": translation}


def _normalized_options(values, name, allowed):
    if not isinstance(values, dict):
        raise ValueError(f"{name} must be keyed by PDB identifier")
    result = {}
    for key, value in values.items():
        accession = _id(key)
        if accession not in allowed or accession in result:
            raise ValueError(f"unknown or repeated {name} identifier {key}")
        result[accession] = value
    return result


def _scene(record, color):
    components = []
    for chain in record["chain_ids"]:
        selector = {"label_asym_id": chain}
        components.append(_node("component", {"selector": selector}, [
            _node("representation", {"type": "cartoon"}, [_node("color", {"color": color})]),
            _node("tooltip", {"text": f'{record["accession"]} chain {chain}'})]))
    for annotation in record["annotations"]:
        if annotation["visibility"] != "observed":
            continue
        selector = {"label_asym_id": annotation["label_asym_id"],
                    "label_seq_id": annotation["label_seq_id"]}
        components.append(_node("component", {"selector": selector},
                                [_node("label", {"text": annotation["text"]})]))
    children = list(components)
    if record.get("fit_transform"):
        children.insert(0, _node("transform", record["fit_transform"]))
    params = {"type": "assembly", "assembly_id": record["assembly_id"]}
    if record["model_index"]:
        params["model_index"] = record["model_index"]
    structure = _node("structure", params, children)
    parse = _node("parse", {"format": "mmcif"}, [structure])
    nodes = [_node("download", {"url": "structures/" + record["coordinate_sha256"] + ".cif"}, [parse])]
    if record["camera"] is not None:
        nodes.append(_node("camera", record["camera"]))
    return {"kind": "single", "root": _node("root", children=nodes),
            "metadata": {"timestamp": record["metadata_retrieved_at"], "version": "1.8"}}


def build_comparison(candidate_records: list[dict], output_dir: Path, *, view_options: dict | None = None) -> dict:
    """Build new, content-bound review files. Coordinate sources must be pinned local ASU files.

    Each candidate has an independent Mol* pane displaying the selected biological
    assembly. Optional rigid fits are applied only when bound to supplied mappings.
    """
    index = {_id(key): value for key, value in candidate_metadata_index(candidate_records).items()}
    if not 2 <= len(index) <= 4 or len(index) != len(candidate_records):
        raise ValueError("comparison requires two to four distinct candidates")
    options = view_options or {}
    if not isinstance(options, dict) or set(options) - {"sources", "cameras", "mappings", "fits"}:
        raise ValueError("unsupported comparison options")
    sources = _normalized_options(options.get("sources", {}), "source", index)
    cameras = _normalized_options(options.get("cameras", {}), "camera", index)
    fits = _normalized_options(options.get("fits", {}), "fit", index)
    if set(sources) != set(index):
        raise ValueError("provide a pinned coordinate source for every candidate")
    mappings = options.get("mappings", [])
    if not isinstance(mappings, list) or any(not verify_mapping(m) for m in mappings):
        raise ValueError("invalid residue mapping evidence")
    by_mapping = {m["mapping_sha256"]: m for m in mappings}
    output_dir = Path(output_dir).resolve()
    if output_dir.exists():
        raise FileExistsError(f"comparison output already exists: {output_dir}")
    records, paths, chain_hashes, prepared_chains, operations = [], {}, {}, {}, {}
    for i, candidate in enumerate(candidate_records):
        accession = _id(candidate["accession"])
        if candidate.get("status") == "unavailable":
            raise ValueError(f"{accession}: candidate metadata is unavailable")
        source = sources[accession]
        if not isinstance(source, dict) or not isinstance(source.get("coordinate"), dict):
            raise ValueError(f"{accession}: missing coordinate source")
        coordinate = source["coordinate"]
        path = Path(coordinate.get("path", ""))
        digest = coordinate.get("sha256")
        if (not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest)
                or not path.is_file() or sha256_file(path) != digest):
            raise ValueError(f"{accession}: coordinate source is missing or failed its hash check")
        if _id(coordinate.get("accession")) != accession or coordinate.get("assembly") is not None:
            raise ValueError(f"{accession}: use the matching deposited coordinate source")
        assembly = source.get("assembly_id")
        if not isinstance(assembly, str) or assembly not in {a["assembly_id"] for a in candidate["assemblies"]}:
            raise ValueError(f"{accession}: assembly is not documented in candidate metadata")
        chains = source.get("chain_ids")
        if (not isinstance(chains, list) or not chains or any(not isinstance(c, str) or not c for c in chains)
                or len(set(chains)) != len(chains)):
            raise ValueError(f"{accession}: provide distinct label chain IDs")
        documented = {}
        for entity in candidate["polymer_entities"]:
            for chain in entity.get("label_asym_ids", []):
                if chain in documented and documented[chain] != str(entity["entity_id"]):
                    raise ValueError(f"{accession}: ambiguous metadata for label chain {chain}")
                documented[chain] = str(entity["entity_id"])
        chain_ops = _assembly_operations(path, assembly)
        if set(chains) - set(documented) or set(chains) - set(chain_ops):
            raise ValueError(f"{accession}: selected chains are not documented in the chosen assembly")
        prepared = prepare_mmcif(path, accession=accession, include_chains=chains, model=source.get("model_id"))
        if any(prepared["chains"][chain]["entity_id"] != documented[chain] for chain in chains):
            raise ValueError(f"{accession}: coordinate chain and metadata entity identities differ")
        timestamp = candidate.get("retrieved_at")
        if not isinstance(timestamp, str) or not timestamp:
            raise ValueError(f"{accession}: candidate retrieval time is required")
        from datetime import datetime
        try:
            if datetime.fromisoformat(timestamp).tzinfo is None:
                raise ValueError("timezone missing")
        except ValueError as exc:
            raise ValueError(f"{accession}: invalid candidate retrieval time") from exc
        for chain in chains:
            chain_hashes[(accession, chain)] = canonical_hash(prepared["chains"][chain])
            prepared_chains[(accession, chain)] = prepared["chains"][chain]
            operations[(accession, chain)] = chain_ops[chain]
        annotations = []
        for annotation in source.get("annotations", []):
            if (not isinstance(annotation, dict) or set(annotation) != {"label_asym_id", "label_seq_id", "text"}
                    or annotation["label_asym_id"] not in chains or type(annotation["label_seq_id"]) is not int
                    or annotation["label_seq_id"] < 1 or not isinstance(annotation["text"], str)
                    or not annotation["text"].strip() or len(annotation["text"]) > 250):
                raise ValueError(f"{accession}: invalid residue annotation")
            chain = prepared["chains"][annotation["label_asym_id"]]
            positions = {int(p["label_seq_id"]): p for p in chain["sequence_positions"]}
            if annotation["label_seq_id"] not in positions:
                raise ValueError(f"{accession}: annotation residue is not in the declared sequence")
            annotations.append({**annotation, "visibility": "observed" if positions[annotation["label_seq_id"]]["observed"]
                                else "unobserved"})
        record = {"accession": accession, "metadata_sha256": candidate["record_sha256"],
            "metadata_retrieved_at": timestamp, "coordinate_sha256": digest,
            "coordinate_source": {k: coordinate.get(k) for k in ("url", "retrieved_at")},
            "assembly_id": assembly, "chain_ids": chains, "color": PALETTE[i],
            "model_id": prepared["model_id"], "model_index": prepared["available_model_ids"].index(prepared["model_id"]),
            "assembly_chain_operations": {chain: chain_ops[chain] for chain in chains},
            "annotation_scope": "label chain and residue across all assembly copies",
            "camera": _camera(cameras.get(accession)), "annotations": annotations,
            "missing_regions": [r for chain in chains for r in _missing(chain, prepared["chains"][chain])],
            "missing_region_basis": "No selected backbone coordinate in the prepared trace.",
            "sequence_completeness": {chain: prepared["chains"][chain]["sequence_complete"] for chain in chains},
            "scene": "comparison.mvsj" if i == 0 else f"candidate-{accession}.mvsj",
            "fit_transform": None, "fit_sha256": None, "fit_reference": None}
        records.append(record)
        paths[digest] = path

    for mapping in mappings:
        for side in ("source", "target"):
            chain = mapping[side + "_chain"]
            key = (_id(chain.get("entry_id")), chain.get("label_asym_id"))
            if key not in chain_hashes or chain_hashes[key] != mapping[side + "_chain_sha256"]:
                raise ValueError("mapping does not match the selected pinned coordinate chain")
    for record in records:
        accession = record["accession"]
        if accession not in fits:
            continue
        item = fits[accession]
        if (not isinstance(item, dict) or set(item) != {"fit", "reference_accession"}
                or not isinstance(item["fit"], dict)):
            raise ValueError("fit needs a recorded fit and reference accession")
        fit, reference = item["fit"], _id(item["reference_accession"])
        mapping = by_mapping.get(fit.get("mapping_sha256"))
        if (reference == accession or reference not in index or not mapping
                or _id(mapping["source_chain"]["entry_id"]) != accession
                or _id(mapping["target_chain"]["entry_id"]) != reference):
            raise ValueError("fit mapping must connect this candidate to its reference")
        keys = [(_id(mapping[side + "_chain"]["entry_id"]), mapping[side + "_chain"]["label_asym_id"])
                for side in ("source", "target")]
        if any(len(operations[key]) != 1 or not operations[key][0]["identity_operation"] for key in keys):
            raise ValueError("fitted assembly chains require one verified identity operator per chain")
        parameters = fit.get("fit_parameters")
        if not isinstance(parameters, dict) or set(parameters) != {"source_limit", "target_limit", "outlier_cutoff_angstrom"}:
            raise ValueError("fit parameters are missing; regenerate the fit from the mapping")
        from .structure_mapping import align_trace
        recomputed = align_trace(prepared_chains[keys[0]], prepared_chains[keys[1]],
                                 residue_mapping=mapping, **parameters)
        if not _fit_matches(fit, recomputed):
            raise ValueError("fit does not match the pinned chains and mapping")
        record.update(fit_transform=_fit_transform(recomputed), fit_sha256=canonical_hash(recomputed),
                      fit_reference=reference)

    output_dir.parent.mkdir(parents=True, exist_ok=True)
    temporary = Path(tempfile.mkdtemp(prefix=".bioadk-comparison-", dir=output_dir.parent))
    try:
        (temporary / "structures").mkdir()
        for digest, path in paths.items():
            dest = temporary / "structures" / (digest + ".cif")
            shutil.copyfile(path, dest)
            if sha256_file(dest) != digest:
                raise ValueError("coordinate changed while copying")
        for record in records:
            _write_json(temporary / record["scene"], _scene(record, record["color"]))
            record["scene_sha256"] = sha256_file(temporary / record["scene"])
        (temporary / "index.html").write_bytes(INDEX_HTML.encode("utf-8"))
        (temporary / "viewer.html").write_bytes(VIEWER_HTML.encode("utf-8"))
        body = {"schema": "bioadk_molecular_comparison", "schema_version": 1,
                "layout": "independent_molstar_panes", "scientific_review": "required",
                "viewer": {"name": "Mol*", "version": MOLSTAR_VERSION, "assets": VIEWER_ASSETS},
                "viewer_pages_sha256": {name: sha256_file(temporary / name) for name in ("index.html", "viewer.html")},
                "mapping_sha256": sorted(by_mapping), "candidates": records}
        manifest = {**body, "comparison_sha256": canonical_hash(body)}
        _write_json(temporary / "comparison.json", manifest)
        temporary.rename(output_dir)
        return manifest
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)


def verify_comparison(manifest, *, directory=None, check_viewer=True):
    """Check manifest identity and, when supplied, all pinned review files."""
    try:
        body = {k: v for k, v in manifest.items() if k != "comparison_sha256"}
        if (manifest.get("schema") != "bioadk_molecular_comparison" or manifest.get("schema_version") != 1
                or canonical_hash(body) != manifest["comparison_sha256"]):
            return False
        if directory is not None:
            root = Path(directory).resolve()
            def matches(relative, digest):
                path = (root / relative).resolve()
                return path.is_relative_to(root) and path.is_file() and sha256_file(path) == digest
            for record in manifest["candidates"]:
                if (not matches(record["scene"], record["scene_sha256"])
                        or not matches("structures/" + record["coordinate_sha256"] + ".cif", record["coordinate_sha256"])):
                    return False
            for name, digest in manifest["viewer_pages_sha256"].items():
                if not matches(name, digest):
                    return False
            if check_viewer and (root / "viewer").exists():
                for relative, digest in VIEWER_ASSETS.items():
                    if not matches("viewer/" + Path(relative).name, digest):
                        return False
        return True
    except (OSError, KeyError, TypeError, ValueError, AttributeError):
        return False


def install_viewer_assets(molstar_package: Path, comparison_dir: Path):
    """Copy the exact pinned local Mol* build, including its license, for offline viewing."""
    package, root = Path(molstar_package).resolve(), Path(comparison_dir).resolve()
    manifest = json.loads((root / "comparison.json").read_text(encoding="utf-8"))
    if not verify_comparison(manifest, directory=root, check_viewer=False):
        raise ValueError("comparison failed its hash check")
    info = json.loads((package / "package.json").read_text(encoding="utf-8"))
    if info.get("name") != "molstar" or info.get("version") != MOLSTAR_VERSION:
        raise ValueError(f"Mol* {MOLSTAR_VERSION} is required")
    for relative, digest in VIEWER_ASSETS.items():
        if not (package / relative).is_file() or sha256_file(package / relative) != digest:
            raise ValueError(f"pinned Mol* asset failed its hash check: {relative}")
    destination = root / "viewer"
    destination.mkdir(exist_ok=True)
    for relative, digest in VIEWER_ASSETS.items():
        target = destination / Path(relative).name
        if target.exists() and sha256_file(target) != digest:
            raise ValueError(f"refusing to overwrite changed viewer asset: {target}")
        if not target.exists():
            shutil.copyfile(package / relative, target)
    return {"version": MOLSTAR_VERSION, "directory": str(destination), "assets": dict(VIEWER_ASSETS)}


def validate_molviewspec(comparison_dir: Path):
    """Validate each pinned scene with the project's pinned MolViewSpec package."""
    from importlib.metadata import PackageNotFoundError, version
    try:
        installed = version("molviewspec")
        from molviewspec.nodes import validate_state_tree
    except (PackageNotFoundError, ImportError) as exc:
        raise RuntimeError("MolViewSpec validation requires molviewspec 1.8.1") from exc
    if installed != "1.8.1":
        raise RuntimeError(f"MolViewSpec 1.8.1 is required, found {installed}")
    root = Path(comparison_dir).resolve()
    manifest = json.loads((root / "comparison.json").read_text(encoding="utf-8"))
    if not verify_comparison(manifest, directory=root):
        raise ValueError("comparison failed its hash check")
    for candidate in manifest["candidates"]:
        validate_state_tree((root / candidate["scene"]).read_text(encoding="utf-8"))
    return {"status": "validated", "molviewspec_version": installed,
            "scenes": [c["scene"] for c in manifest["candidates"]]}


INDEX_HTML = """<!doctype html>
<html lang="en"><meta charset="utf-8"><title>BioADK molecular comparison</title>
<style>
body{font:15px system-ui,sans-serif;margin:1.2rem;background:#f2f5f8;color:#182334}
#panels{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:1rem}
article{background:white;border:1px solid #ccd4dc;border-radius:8px;padding:.8rem}
iframe{width:100%;height:420px;border:1px solid #ccd4dc}h1,h2{margin:.5rem 0}p{line-height:1.4}
</style>
<h1>BioADK molecular comparison</h1>
<p>Inspect each assembly independently. Drag to rotate and use the mouse wheel to zoom.
Missing backbone regions and annotations are listed below each viewer.</p>
<div id="panels"></div><p id="status" role="status">Loading comparison…</p>
<script>
(async()=>{try{
 const response=await fetch('comparison.json'); if(!response.ok)throw Error(response.status);
 const manifest=await response.json(), panels=document.querySelector('#panels');
 for(const c of manifest.candidates){
  const card=document.createElement('article'), title=document.createElement('h2');
  title.textContent=c.accession+' · assembly '+c.assembly_id;card.append(title);
  const frame=document.createElement('iframe');frame.title=c.accession+' molecular viewer';
  frame.src='viewer.html?scene='+encodeURIComponent(c.scene);card.append(frame);
  const detail=document.createElement('p');detail.textContent='Label chains '+c.chain_ids.join(', ')+
   ' · coordinate SHA-256 '+c.coordinate_sha256;card.append(detail);
  const note=document.createElement('p');note.textContent='Annotations: '+(c.annotations.map(a=>
   a.label_asym_id+':'+a.label_seq_id+' '+a.text+' ('+a.visibility+')').join('; ')||'none');
  card.append(note);
  const missing=document.createElement('p');missing.textContent='Missing backbone regions: '+(c.missing_regions.map(r=>
   r.label_asym_id+':'+r.begin+'–'+r.end).join(', ')||'none documented');
  card.append(missing);panels.append(card);
 }
 document.querySelector('#status').textContent='Comparison '+manifest.comparison_sha256;
}catch(e){document.querySelector('#status').textContent='Unable to load comparison: '+e;}})();
</script></html>
"""

VIEWER_HTML = """<!doctype html>
<html lang="en"><meta charset="utf-8"><title>BioADK Mol* pane</title>
<link rel="stylesheet" href="viewer/molstar.css">
<style>html,body,#app{width:100%;height:100%;margin:0}#status{position:absolute;z-index:5;background:white;padding:.5rem}</style>
<div id="status" role="status">Loading local Mol* assets…</div><div id="app"></div>
<script src="viewer/molstar.js"></script>
<script>
(async()=>{try{
 const name=new URLSearchParams(location.search).get('scene');
 if(!name||!/^(comparison|candidate-(?:[0-9][A-Z0-9]{3}|pdb_[a-z0-9]{8}))\\.mvsj$/.test(name))
  throw Error('Invalid scene name');
 if(!window.molstar)throw Error('Install the pinned Mol* viewer assets first');
 const response=await fetch(name);if(!response.ok)throw Error('Scene HTTP '+response.status);
 const scene=await response.json();
 function resolve(node){if(node.kind==='download')node.params.url=new URL(node.params.url,location.href).href;
  for(const child of node.children||[])resolve(child);}
 resolve(scene.root);
 const viewer=await molstar.Viewer.create('app',{layoutIsExpanded:false,layoutShowControls:false,
  layoutShowSequence:false,layoutShowLog:false,layoutShowLeftPanel:false});
 await viewer.loadMvsData(JSON.stringify(scene),'mvsj');
 window.bioadkViewer=viewer;window.bioadkViewerReady=true;document.querySelector('#status').remove();
}catch(e){window.bioadkViewerError=String(e);document.querySelector('#status').textContent=String(e);}})();
</script></html>
"""
