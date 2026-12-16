# AdK discovery example

The example uses public RCSB PDB records for 1AKE and 4AKE. The query searches for UniProt P69441 and a resolution of 2.5 Å or better. The entity conditions are checked again against each polymer entity. Search hits still require scientific review.

The pinned pilot uses `live-check-cache` for current candidate records, `sequence-cache` for sequence-coordinate snapshots and `quality-cache` for the 4AKE validation report. These folders contain raw public archive responses and their normalized records. The coordinate files for the comparison are the existing Pass 2 `assets/1AKE.cif` and `assets/4AKE.cif`, whose hashes are checked by the pilot. They are intentionally not duplicated here.

Run the offline pilot using the commands in [the runbook](../../docs/rcsb/RUNBOOK.md). It produces a draft selection with no reviewer approval. The example has no 1AKE validation report, so its validation remains unverified. Archive data and attribution are subject to the [RCSB policies](https://www.rcsb.org/pages/policies).

The `expected` directory contains the pinned example metadata, mapping, assessments and unapproved selection draft. The pilot regenerates these records alongside its comparison. The Pass 2 coordinate assets must be present as actual files in the original worktree.
