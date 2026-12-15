# Pass 1 visual improvements

The new clips are independent diagnostics of the original Pass 1 outputs. The original renders and test records remain available. No Pass 2 integration was started.

## Browse the results

- `deliverables/` contains eleven 720p review videos, contact sheets, membrane stills, renderer comparisons and EXR crops.
- `VISUAL_IMPROVEMENTS.md` summarizes the evidence and limitations.
- `deliverables/validation.json` records decoding and geometry checks.
- `data/` contains the derived display coordinates, refinement decisions and screening results.
- `runs/` contains the Blender scenes and raw PNG frames used for the videos.
- `benchmark/` contains matched renderer images, one EXR and timing data.
- `exr_review/` records checks of the original 1080p EXR masters.

## Interpretation

The AdK transition is a modeled interpolation between 4AKE and 1AKE. The 47-frame display contains 24 original samples and 23 inserted midpoints. Midpoints that failed the standard-bond or nonlocal-distance screen were refined with numerical restraints. A passing screen does not establish a biological path or kinetics.

The DIMS and Chignolin views use ordered samples. Intermediate display frames interpolate the sampled coordinates. The Chignolin contact map uses C-alpha distances below 8 Å for reference pairs separated by at least three residues. The ProteinBlender diagnostic applies the saved controller transforms to a C-alpha display trace. Its linkers remain unconstrained.

The rotor is schematic. The membrane cutaway removes foreground lipid instances for visibility. The OpenMM display amplifies displacements 5 times. ProDy mode amplitude and timing are illustrative. The 8H9T view moves the camera around a static selection.

## Reproduce on Windows

Use Blender 5.2.4, Python with NumPy, SciPy, Biopython, MDAnalysis, Pillow and threadpoolctl, and FFmpeg and ffprobe on PATH. The original Pass 1 scene files and fixtures must be present in the parent workspace. For the Chignolin reference, the script accepts either `assets/chignolin/5awl.pdb` or `assets/5AWL.pdb`. The latter is included in the repository. The large original trajectory archive is available in the repository's `pass1-data-v1` release.

From a PowerShell session in the parent workspace, run

```powershell
.\visual_improvements\run_review.ps1 -Root (Get-Location).Path -Blender 'C:\path\to\blender.exe' -Python 'C:\path\to\science\Scripts\python.exe'
```

The runner writes into `visual_improvements` and overwrites prior generated outputs there. Copy that directory first to retain an earlier run. OptiX must be available for the Cycles benchmark. The runner stops on a failed step and saves logs in the same directory. To recheck the published videos alone, run `python visual_improvements/validate.py --base visual_improvements`.

## Attribution

See the parent `DATA_SOURCES.md` and `third_party_notices/`. Chignolin trajectory data are from Shinji Iida, *Molecular dynamics trajectories of protein folding*, Zenodo v0.2, DOI 10.5281/zenodo.6349893, CC BY 4.0. The reference structure is [PDB 5AWL](https://www.rcsb.org/structure/5AWL), a chignolin mutant. The assembly is [human ATP synthase state 2, 8H9T](https://www.rcsb.org/structure/8H9T). Other structures and the F03 trajectory retain their original source attribution in the parent project.
