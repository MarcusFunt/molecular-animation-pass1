# Contracts and interfaces

The standard library core validates version 1 records through `bioadk.contracts.validate`. Unknown fields and versions are rejected. Record kinds are asset, candidate, prepared, motion, shot, job and review. A review names its exact artifact hash and has a decision of approved, needs work or unreviewed. Scientific and visual records are separate.

## Scene specifications

The six structural shots use a version 1 scene specification in each delivery folder. Coordinates are in angstroms. A scene unit is 10 angstroms. Each object identifies its source, chain selection, display trace, pivot and optional controller. Controllers partition a cycle into named phases, with translations and Euler angles evaluated directly at any frame. Repeated cycles carry explicit track displacement and rotation. The specification distinguishes observed structure from modeled motion.

The preparation report records source hashes, mappings and fitting details. Scientific checks screen declared roles, direction, cycle seams and coarse backbone proximity where applicable. These screens do not establish atomic chemistry. Scene inspection reopens the saved Blender file and checks controller transforms and external dependencies.

## Worker and render records

The file protocol accepts probe, build, build_shot, inspect and render operations. The parent validates the result and artifact hashes. A render identity includes the saved scene, Blender executable, worker code and profile. Each frame has a PNG checkpoint and, for production, an EXR hash. A lock prevents simultaneous writers; incomplete frames are regenerated.

New render caches use a shortened directory name to keep Windows paths within the filesystem limit. The directory's identity record retains the full hash and rejects collisions. Completed legacy caches remain readable.

The folding display retains source frame indices and times in `display-prepared.json`. Its source and interpolation diagnostics are separate. The production master index records individual hashes; packaged EXRs are stored in Git LFS. Run `git lfs pull` to retrieve them after cloning.

## Source and import records

The PDB lock pins coordinate URLs and SHA-256 values. The source assessment records original entry metadata and citations. Local NIH 3D and cellPACK imports require explicit license, attribution and unit scale. See [source integrations](SOURCE_IMPORTS.md).
