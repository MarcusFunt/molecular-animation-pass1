# Data and third-party notices

## Structures

PDB structures 1UBQ, 4AKE, 1AKE, 4ZG4, 8H9T, 1C3W and the reference 5AWL were used in the tests. The AmadeusBio channelrhodopsin example uses 9GO1 and 9GO2. Cite the corresponding PDB entries and their original publications. RCSB PDB data are available under CC0.

- https://www.rcsb.org/pages/policies
- https://www.rcsb.org/structure/1UBQ
- https://www.rcsb.org/structure/4AKE
- https://www.rcsb.org/structure/1AKE
- https://www.rcsb.org/structure/4ZG4
- https://www.rcsb.org/structure/8H9T
- https://www.rcsb.org/structure/1C3W
- https://www.rcsb.org/structure/5AWL
- https://www.rcsb.org/structure/9GO1
- https://www.rcsb.org/structure/9GO2

## Chignolin folding trajectory

Shinji Iida, *Molecular dynamics trajectories of protein folding*, Zenodo, version 0.2, https://doi.org/10.5281/zenodo.6349893. The deposit lists CC BY 4.0, https://creativecommons.org/licenses/by/4.0/. The project sampled frames 0–150 from nvt_prod_2, reconstructed periodic images and aligned C-alpha positions to 5AWL. The movie is time-compressed and uses a reduced representation. The original archive is distributed as two parts in the pass1-data-v1 GitHub release. See the release notes for reconstruction and checksums.

## Adenylate kinase DIMS test data

The PSF and DCD originate from MDAnalysisTests. The source data are credited to Oliver Beckstein, Elizabeth J. Denning, Juan R. Perilla and Thomas B. Woolf, *Zipping and unzipping of adenylate kinase: atomistic insights into the ensemble of open–closed transitions*, J. Mol. Biol. (2009), https://doi.org/10.1016/j.jmb.2009.09.009. The [upstream test-data register](https://github.com/MDAnalysis/mdanalysis/wiki/UnitTests#data) identifies both files and describes the applicable data terms. The [distribution register](docs/pass2/DISTRIBUTION.md) records the verified source hashes and retained notices. The clips sample and visualize the trajectory in chronological order.

## Software and generated outputs

The AmadeusBio example is from https://github.com/AmadeusBio-ai/Molecular_Animation. Its Apache 2.0 license and NOTICE are in third_party_notices. The project includes independent tests and generated outputs. Source repositories, exact commits and installed package versions are listed in manifests/install-manifest.yaml and the lock files.

UCSF ChimeraX is separately licensed for non-commercial research. The installed software is excluded. The comparison image was generated from PDB structure coordinates after alignment. Obtain ChimeraX directly from https://www.rbvi.ucsf.edu/chimerax/ and review https://github.com/RBVI/ChimeraX/blob/develop/License.md before use.

The project does not redistribute installed applications, virtual environments, caches or complete third-party source checkouts. Refer to the [distribution register](docs/pass2/DISTRIBUTION.md) for the scope of source permissions and historical media restrictions. The review videos are diagnostic illustrations and do not establish validated molecular mechanisms.
