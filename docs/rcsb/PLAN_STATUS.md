# RCSB discovery implementation ledger

The follow-up work is on `bioadk-rcsb-discovery`, based on Pass 2 revision `384f3c9ea72d4216081fe737e8347e2838e960f3`. The original plan and Pass 2 deliverables remain unchanged.

- [x] Task 0, baseline. [Baseline](BASELINE.md) records the branch, environment, initial tests and preserved inputs.
- [x] Task 1, extended identifiers. `pdb_ids.py`, coordinate identity checks and identifier/cache regression tests cover legacy aliases and synthetic extended-only IDs.
- [x] Task 2, structured search. `rcsb_query.py`, `search_query`, bounded pagination, raw response hashes and same-entity rechecking are covered by offline tests and a live query.
- [x] Task 3, candidate metadata. `rcsb_metadata.py` retains raw GraphQL responses, immutable records, assemblies and unresolved fields. Selection checks the chosen polymer entity and assembly.
- [x] Task 4, scientific quality. `structure_quality.py` parses real validation reports and checks local coverage and components. Explicit unmet requirements are reported and block selection.
- [x] Task 5, residue mapping. `residue_mapping.py`, `sequence_coordinates.py` and `structure_mapping.py` retain numbering, ambiguity, fit residuals and source identities. The AdK pilot uses pinned inputs.
- [x] Task 6, official MCP. [Evaluation](MCP_EVALUATION.md) records the hosted beta, direct API comparison and optional connection decision. No production adapter was added.
- [x] Task 7, interactive comparison. [Comparison guide](COMPARISON.md) covers the validated MolViewSpec scenes, local Mol* viewer, fit verification and selection binding. Chrome exercised both panes.
- [x] End-to-end. Offline fixture, live smoke, full regression suite, pinned AdK pilot, scene reproduction and Pass 2 integrity checks are recorded in [verification](VERIFICATION.md).

## Decisions

The direct RCSB API remains the production path because it provides locally pinned response evidence. The official MCP connection is optional and its hosted beta cannot be pinned by the client.

Molecule and organism names must match the same documented polymer entity. The comparison uses literal archive names after case and whitespace normalization. Mechanism and biological state require a reviewer. Ambiguous entity choices require an explicit entity ID.

Fits are recomputed from pinned chains. Fitted views require one verified identity operator per chain because assembly copies with other operations need copy-specific coordinate handling. Model selection is explicit for multi-model files.

Advanced structural similarity, sequence motif discovery and broader ontology search remain deferred. No new animation receives scientific or visual approval through this workflow.
