# Pass 1 execution checkpoint

Status: IN PROGRESS; installation and independent tests are not complete. This is a checkpoint, not the required final review.

Workspace: D:\projects\molecular-animation\pass1
Existing project files in the parent directory have been preserved.

Preflight: Windows 11 Home; RTX 3060 12 GiB, NVIDIA driver 610.88; Blender 5.2.4 LTS at D:\Apps\Blender-5.2.4\blender-5.2.4-windows-x64\blender.exe. Existing Blender user extensions include Molecular Nodes 520.2.0. D: had roughly 342 GiB free before installation; verify resource availability again. Python 3.11.4 is used in the isolated external environments. GitHub and PyPI returned HTTP 200.

Completed installation stage so far:
- Separate science environment, with resolved package lock; inspect logs for the complete package list.
- Separate OpenMM, ProDy, cellPACK, ProteinMotion, SimulariumIO and MolViewSpec environments. Their install process exit files recorded 0; this is not evidence that the packages or GPU work.
- Eleven repositories checked out independently; pinned HEADs saved in manifests where cloning succeeded.
- Plan stored as PLAN.md.
- Blender extension profiles in progress; inspect logs/profiles-finished.txt and profile-specific result logs before assuming installation success.

Commands and records: bootstrap.ps1, additional-installs.ps1, install-profiles.ps1, logs/ and manifests/. These scripts only install or copy test-specific resources. Review process status and incomplete downloads before resuming; don't rerun blindly or overwrite existing project work.

Outstanding:
- Complete Blender extension profiles and remaining tools, including documented installation or blockers for ChimeraX, MolViewStories, AmadeusBio pipeline requirements, FFmpeg and CUDA-capable OpenMM.
- Verify and record exact versions, licenses, installed package locks, install statuses, resource budget and test fixtures.
- After installation attempts finish, build and run each independent test and assess outputs visually and programmatically, including real-protein motion and renderer benchmarks.
- Write the full Pass 1 report and stop. No Pass 2 integration is authorized by the current request.

No substantive tests, renderer benchmarks, molecular trajectory validation or visual review have been completed in this checkpoint.

## Additional work
- Blender 5.2 profiles installer reported exit 0 for ProteinBlender and Gala; runtime compatibility not yet verified.
- science_independent.py: MDAnalysis and MDTraj processed 98 adenylate kinase frames; DCD header claims 500 frames and MDTraj flagged a mismatch. Both readers yielded 98 frames. NumPy/SciPy synthetic alignment error 3.33e-16. Results in science-test-results.json; no visual inspection.
- openmm_independent.py: 100-step synthetic harmonic bond calculation succeeded with finite energy on CPU. Reference, CPU and OpenCL listed; CUDA not available in this environment. Full molecular force-field test and GPU execution remain unverified.
- workbench_rotation.py: Blender headless exited 0 and produced 24 PNG files, saved a .blend. Image readability, actual visual motion, visual inspection and benchmark validation remain outstanding.
- Pass 1 remains incomplete: all other independent tests, installations, quality review and final report remain outstanding. No Pass 2 work.

## Subsequent test results
- Fixtures 1UBQ, 1AKE, 4AKE, 4ZG4 and 8H9T downloaded under assets; hash records in manifests/fixture-sha256.csv.
- Biopython PDB/mmCIF parsing agrees on 1UBQ atom/residue counts; 1AKE/4AKE mapped CA interpolation exported as assets/adk_ca_morph_24.pdb. Core alignment RMSD 1.975 A, 214 matched CA, maximum step 1.032 A; this is a CA-only illustrative interpolation, not a fully validated all-atom motion or an observed trajectory. Details in reports/structure-morph-result.json.
- ProDy ANM: 76 CA, five finite modes; reports/prody_mode1.npy and prody-result.json. Motion is modelled, not validated biological mechanism.
- Molecular Nodes imported 1UBQ and produced a .blend and PNG; animation and visual review remain outstanding. logs/molecularnodes-test.log.
- Workbench 24 frames encoded to H.264, ffprobe verified 640x360, 24 fps and 24 frames. Visual review and decode checks remain.
- cellPACK spheres example initially failed because of numcodecs/Zarr and NumPy compatibility. Re-locked isolated env with numcodecs<0.16 and numpy<2; test exit 0 and generated a 62848-byte .simularium. Placement count, overlap and viewer playback not verified.
- Molecular Animation doctor passed, including RTX 3060 OptiX/CUDA discovery. Its smoke test failed because art-rna requires a missing AF3 model file; see repositories/Molecular_Animation/renders/art-rna/build.log. Other examples not yet fully reviewed.
- OpenMM CUDA isolated env installed; openmm.testInstallation compared Reference, CPU, CUDA and OpenCL forces within tolerance. logs/openmm-cuda-test.log. This is not a full trajectory test.
- Pass 1 remains INCOMPLETE. Remaining: other installations, independent animation tests (especially ProteinBlender, Gala, ProteinMotion, nodebpy/databpy), trajectory motion render, preview and quality benchmark, viewing outputs, Simularium playback and comprehensive report. No Pass 2.
