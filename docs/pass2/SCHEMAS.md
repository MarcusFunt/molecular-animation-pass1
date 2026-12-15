# Contracts and interfaces, version 1

Records are JSON objects with `schema_version: 1`; `bioadk.contracts.validate(kind, record)` rejects unknown top-level fields, missing fields, unsupported versions and the checks described below. Older or newer versions are rejected; there is no migration yet. Required fields in addition to `schema_version` are:

| Kind | Required fields |
|---|---|
| `asset` | `id`, `source`, `accession`, `source_version`, `original_url`, `citation`, `rights`, `file_hash`, `media_type`, `identity`, `units`, `created_at` |
| `candidate` | `id`, `query`, `source`, `asset_id`, `rank_components`, `validation_state`, `reasons`, `warnings`, `intended_use`, `created_at` |
| `prepared` | `id`, `source_ids`, `source_hashes`, `mapping`, `units`, `transforms`, `steps`, `created_at` |
| `motion` | `id`, `type`, `evidence`, `reference_frame`, `source_ids`, `phases`, `timing`, `limitations`, `created_at` |
| `shot` | `id`, `learning_goal`, `asset_ids`, `motion_id`, `camera`, `frame_start`, `frame_end`, `fps`, `review_requirements`, `created_at` |
| `job` | `id`, `shot_hash`, `profile`, `application_versions`, `device`, `output_dir`, `frames`, `status`, `created_at` |
| `review` | `id`, `review_type`, `reviewer`, `artifact_hash`, `decision`, `observations`, `unresolved_issues`, `created_at` |

Asset and prepared coordinates use angstroms. A scene unit is 10 angstroms in the current builders. IDs and referenced source lists must be nonempty; SHA-256 values are lowercase hexadecimal. Preparation source IDs and hashes must match. A shot requires separate scientific and visual review; valid human-review decisions are `approved`, `needs work` and `unreviewed`. A review refers to an exact artifact hash. Structural validation does not establish that references exist in an asset catalog, that rights are resolved or that a claim is scientifically correct.

Prepared coordinate payloads are currently narrower than general prepared records. The AdK importer accepts multi-model PDB C-alpha records from one explicitly selected chain and checks stable residue order, finite coordinates and declared neighbor-distance bounds. The fixed pilot refuses inputs whose hashes differ from the recorded Pass 1 files. The Chignolin extractor emits 151 actual source frames, their source atom and frame indices, times in picoseconds, raw selected coordinates, periodic corrections and per-frame rigid alignment transforms. It records that the rendered frames are retimed for display; Blender interpolates at subframes. Neither importer is a general mmCIF, chain mapping or trajectory preparation system.

The worker request contains exactly `schema_version`, `job_id`, `operation`, `input_manifest`, `output_dir`, `required_artifacts` and `profile_id`. The parent checks the allowlisted operation, paths and IDs before using an argument-list subprocess call. The worker emits an atomic result with matching identifiers, status, runtime, warnings, artifacts and SHA-256 hashes. The parent independently checks process status, result identity, output paths and hashes. The current native profile is tested with Blender 5.2.4; `profile_id` is recorded but is not yet a full enforceable compatibility-profile registry.

Scene inspection compares evaluated world-space coordinates to the independently fixed 0.1 scene units per angstrom conversion, and checks the projected sphere bounds against an image margin. Frame checkpoints name the exact scene, profile, Blender executable and worker source identities, plus frame number, dimensions and file hash. One process owns the frame directory from reuse checks through publication; a stale lock requires deliberate recovery. Before reuse, the PNG structure, chunk CRCs and complete compressed pixel stream are checked. The render path currently supports Workbench RGB PNG only. `stage_identities` separates source, preparation, motion, scene, render and review hashes; its selective dependency behavior has unit tests, but a general persistent stage cache and automatic selective rebuild are not yet implemented.
