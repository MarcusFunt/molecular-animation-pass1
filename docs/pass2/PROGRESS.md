# BioADK Pass 2 implementation record

This is the historical initial implementation record. See [current status](STATUS.md) for subsequent work and remaining acceptance.

- Specification: `BioADK_Pass_2_Specification_v1.1 _1_.md`, supplied 2026-12-15.
- Starting repository revision: `43ebf636f7efdc9a1c9e0943046b8c67842d7d22` on `bioadk-pass2`.
- Pass 1 evidence remains in the original checkout and in this worktree.
- Baseline: 19 Pass 1 regression tests passed using the existing science environment.
- The specification is a staged roadmap rather than a task/step plan; this record tracks the actual implementation and evidence instead of treating its headings as executable task briefs.
- Ruling: use a separate worktree and a standard-library-first core so the recorded scientific environment and incompatible Blender extensions remain untouched. Cost if wrong: optional integrations may require additional adapters.
- Stage dependencies: source hashes and mapping feed preparation; preparation and motion feed scientific review and scene; scene and rendering settings feed render and visual review. Camera changes do not change scientific identities.
- Ruling: Stage 2A and the AdK pilot are implemented as a narrow vertical slice; the broader roadmap remains open rather than treating identity calculation as an automatic cache or unreviewed output as accepted. Cost if wrong: additional integration work remains before a general release.
- Ruling: the Chignolin draft uses all 151 actual source frames from the recorded interval rather than interpolating the earlier 24-frame sample. Sparse linear interpolation reduced one C-alpha neighbor distance to about 1.4 Å. The 151-frame draft retains 21 reference-aligned displacements over the provisional 4 Å visual warning threshold. Cost if wrong: the preview may appear abrupt and needs human review; no physical trajectory was invented to smooth it.
- AdK: real worker probe, scene build, reopening, frame checks, MP4 decode and relocation were exercised. An actual interrupted render, truncated frame and changed render profile were tested in a separate retained output directory.
- Chignolin: extracted directly from matched topology/trajectory, checked source times and endpoint metrics, built a 151-frame editable scene, retained the unscaled plot and left scientific and visual reviews unreviewed.
- PDB: bounded search, entry metadata, basic mmCIF download, hash-based local reuse and explicit offline behavior exercised; full parsing and scientific assessment remain open.
- Fresh review identified clipping, local-only coordinate inspection, concurrent frame publication, discarded folding transforms, and unconstrained AdK provenance. Regression tests were observed failing before fixes. The scene camera now fits projected sphere bounds, inspection compares world-space coordinates, a render directory has an exclusive owner, folding records per-frame source/periodic/alignment transforms, and the pilot requires the recorded source hashes.
- The review's malformed metadata, incomplete worker-result and duplicate-residue findings were graded important because they could obscure source failures or corrupt scientific mapping; each was covered by a failing test and fixed.
- Final Ruling: the six unimplemented primary shots and later stages remain blocked — scientific assets and mechanisms are not invented — cost: full Pass 2 remains incomplete.
- Final Ruling: basic mmCIF marker checks remain explicitly narrower than full parsing and assembly validation — cost: retrieved candidates still require a scientific preparation step.
- Final Ruling: production color, device, memory and resource-budget claims remain unverified — cost: these outputs are previews, not production deliverables.
- Final Ruling: scientific and visual acceptance remain human decisions — cost: neither draft can be called approved.
- Final Ruling: the reviewer did not run output-producing integration tests — the implementer runs the complete suite separately — cost: the reviewer did not independently verify runtime results.
- Final verification: the complete BioADK suite passed 23 tests, including the real Blender, Chignolin trajectory and interruption cases; the preserved Pass 1 suite passed 19 tests. The corrected AdK and folding outputs were rebuilt, their sampled world coordinates and camera margins checked, and the final recovery and relocation exercises passed. Logs and job records are retained under `pass2_outputs`.
