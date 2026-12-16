# ATP synthase state comparison

The [comparison](../../manifests/pass2-atp-state-comparison.json) uses the biological assemblies for [8H9S](https://www.rcsb.org/structure/8H9S), [8H9T](https://www.rcsb.org/structure/8H9T), [8H9U](https://www.rcsb.org/structure/8H9U) and [8H9V](https://www.rcsb.org/structure/8H9V). Input hashes are pinned in [the state lock](../../manifests/pass2-atp-state-lock.json).

Each state is fitted to 8H9T using sequence matched C-alpha coordinates of the three alpha and three beta chains plus unique a and B1 chains. The fit evaluates the 36 alpha and beta permutations. The membrane axis comes from the reference c ring and points toward gamma. The gamma axial differences for S, U and V are approximately -122.8°, +117.1° and +98.3°. Stator fit RMSDs are 4.01, 4.19 and 3.83 Å respectively.

The report retains all eight c-ring correspondences and selects the one closest to gamma for comparison. The repeated subunits leave symmetry ambiguity. Nucleotide centroids are reported with nearby alpha and beta C-alpha distances; proximity alone does not establish a catalytic event. The snapshots do not establish time, direction or a continuous path. The shot therefore keeps its explicitly illustrative 8H9T motion and ligand cues.

The [comparison figure](../../deliverables/pass2/atp-synthase/state-comparison.png) shows top and side traces at the same scale. The [figure record](../../deliverables/pass2/atp-synthase/state-comparison.json) identifies the source and comparison hashes.
