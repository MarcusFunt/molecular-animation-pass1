# Pass 2 status

Full-scope Pass 2 remains incomplete. No owner acceptance, scientific approval, visual approval or external publication has been recorded. The current work provides a working core, one engineering pilot and one primary-shot draft; it does not satisfy all stages or the seven-shot definition of done. The [machine-readable shot status](shot-status.json) names the folding artifact hashes and blocked subjects.

| Item | Status | Evidence or remaining work |
|---|---|---|
| AdK engineering pilot | Technical checks passed; scientific and visual reviews unreviewed | 24 frames at 24 fps, saved scene, modeled 4AKE/1AKE path, sampled coordinate and media checks. The one-second timing is a technical pilot, not a biological kinetics claim. |
| Chignolin folding | Draft; technical checks passed with continuity warnings; scientific and visual reviews unreviewed | All 151 source frames 0–150 are displayed at 24 fps, with 0–15,000 ps source times, matched topology, unscaled RMSD/contact plot, editable scene and decoded video. One event is not a general folding rate. Twenty-one adjacent reference-aligned frame pairs exceed the provisional 4 Å visual screening threshold; the largest is approximately 7.26 Å. Alignment can contribute, and human playback and scientific review are required. |
| Myosin V | Blocked | Compatible Va states, actin polarity, two-head mapping, contacts and two-cycle controller are not prepared or reviewed. |
| Myosin II | Blocked | Compatible motor/lever states, actin context and power-stroke/reset mapping are not prepared or reviewed. |
| ATP synthase | Blocked | Candidate entity metadata is recorded; membrane registration, symmetry-aware state correspondence, rotor/stator checks and timing model are not yet established. |
| Transcription | Blocked | Polymerase, template and non-template DNA, RNA identity and reconstructed emergence have not been mapped. |
| Translation | Blocked | Compatible organism, mRNA/tRNA states, binding-site mapping and peptide growth have not been prepared. |
| Mitochondria | Blocked | Membrane orientation, compatible complexes, scale, packing and minimal/dense benchmarks have not been established. |

The AdK rendered scene was copied to a new directory and reopened while its original build directory was temporarily unavailable. The inspection covered linked libraries, images, sounds, movie clips, cache files and fonts, and found no external references in those categories. In a separate real interruption, two frames existed, the worker was terminated, frame 2 was truncated, frame 1 was reused, the truncated and missing frames were rerendered, and the completed sequence decoded. Changing the render width caused both sampled stale frames to be rejected. Reports and logs are retained in the ignored `pass2_outputs` directory.

The native worker uses Blender 5.2.4 LTS and Workbench; the actual rendering device was not independently established. The preview runs did not measure process RAM or VRAM. Render budgets, EEVEE/Cycles production profiles, EXR masters and display-color verification are not implemented. PDB search, entry metadata and basic coordinate retrieval work, but candidate assessment, full mmCIF parsing and assembly/chain preparation remain incomplete. NIH 3D and cellPACK import paths are not yet implemented. Domain rigs, phase controllers, contact checks, general trajectory support and a persistent selective stage cache are also outstanding. The camera/mapping dependency rules are tested as identities, not as a complete automatic selective-rebuild workflow. Rights remain unresolved for downloaded assets until specifically assessed.

The Chignolin source is Iida's [v0.2 deposit](https://doi.org/10.5281/zenodo.6349893), listed in the Pass 1 source register as CC BY 4.0, with 5AWL as the reference. The AdK path is modeled interpolation from the existing 4AKE/1AKE Pass 1 records, not measured dynamics. The full raw trajectory remains outside this repository.

The [folding continuity investigation](FOLDING_CONTINUITY_REVIEW.md) found that nine adjacent pairs remain above the provisional threshold even after independent pairwise rigid fitting. The warnings and human reviews remain open.
