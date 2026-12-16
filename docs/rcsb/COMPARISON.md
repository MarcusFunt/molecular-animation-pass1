# Molecular comparison review

## Build and inspect

Build the comparison from pinned candidate metadata and deposited coordinate files. The output directory must be new. A comparison contains a manifest, local copies of the coordinate files, one MolViewSpec scene per candidate and a local viewer page for each pane. The manifest binds the metadata, coordinate hashes, assembly, label chains, model, annotations, camera and optional mapping and fit.

The [runbook](RUNBOOK.md) generates the AdK example. Open the served `index.html` in a browser. Drag each pane to rotate and use the wheel to zoom. The text below each pane lists the chosen assembly, chain IDs, coordinate hash, annotations and regions without a selected backbone coordinate. An unobserved annotation is listed without placing a label on a nonexistent coordinate.

The viewer uses the pinned Mol* 5.13.1 build. The asset installer verifies the JavaScript, CSS and license hashes. Validate scene serialization with MolViewSpec 1.8.1 and run the separate browser check when Playwright and Chrome are available.

For a custom comparison, `pdb-compare` accepts a metadata array and an options JSON file. The options contain a `sources` object keyed by accession. Each source supplies a pinned deposited `coordinate` record with `path`, `sha256` and `accession`. Its `assembly` field must be null. Each source also supplies `assembly_id` and `chain_ids`. Optional `annotations` use `label_asym_id`, `label_seq_id` and `text`. Optional `cameras` are keyed by accession and contain `position`, `target` and `up` vectors. The Python example in `tools/rcsb_adk_pilot.py` also shows how to supply mappings and fits.

## Model and assembly limits

The default model is the first model in the file. Set `model_id` on a comparison source to choose another model. The scene uses the corresponding zero-based model index. Preparation never combines coordinates or components from different models.

Labels refer to a label chain and residue across all assembly copies. The manifest records the assembly generator expressions for each selected chain. A fitted comparison currently requires one verified identity operator for both the moving and reference chains. Complex, repeated or nonidentity operations are rejected for fitting. Such assemblies can still be viewed without a fit. Copy-specific annotations are not supported.

## Fits and selection

Supply a mapping and the complete `align_trace` result to show a fitted candidate against a reference. The viewer recomputes the fit from the pinned chains and recorded parameters, then checks the supplied result within floating-point tolerance. A changed mapping or coordinate file invalidates the fit. Residue pairs rejected by the fit remain available in the mapping and fit record.

Build the view before recording a selection. The selection binds the manifest file and checks the pinned files, chosen entity, assembly, mapping and available assessments. When assessments are supplied with a comparison, prepare the chosen assembly chains from the same deposited coordinate file. The selection reconstructs the assessment trace from those pinned coordinates. A reviewer must separately determine biological state, mechanism and visual suitability.

A good RMSD only describes the selected geometric fit. It does not establish a transition, a mechanism or an approved animation.
