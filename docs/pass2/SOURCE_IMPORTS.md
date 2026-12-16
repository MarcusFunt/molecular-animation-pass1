# Source preparation and integrations

## PDB

The [coordinate lock](../../manifests/pass2-pdb-lock.json) pins RCSB assembly or asymmetric-unit files. The [assessment](../../manifests/pass2-source-assessment.json) records entry titles, organisms, methods, resolutions, citation DOIs and metadata hashes from the original asymmetric units. Cite the source authors and consult the [RCSB usage policy](https://www.rcsb.org/pages/usage-policy).

The mmCIF reader uses label chain IDs, preserves author IDs and residue identifiers, selects alternate locations by occupancy and retains gaps. Protein traces use C-alpha; nucleic acids use phosphate or C4 prime. Display traces are smoothed and sampled. Sequence alignment and rigid fits are recorded separately from modeled motion. The source reports describe construct and species differences.

## NIH 3D

Register a local, self contained GLB or STL with the source URL, actual license, attribution and measured angstroms per mesh unit:

    python -m bioadk.importers nih3d --input model.glb --output model-import.json --url https://3d.nih.gov/entries/ENTRY --license LICENSE --attribution AUTHOR --angstrom-per-unit 1

Use the model's real scale and license. NIH 3D licenses vary by entry; see the [NIH 3D FAQ](https://3d.nih.gov/faqs). External GLB buffers and images are rejected.

## cellPACK

Register a local serialized recipe result and a JSON map of ingredient names to mesh paths and angstroms per mesh unit. Supply the actual position scale and confirm the export uses right handed WXYZ quaternions:

    python -m bioadk.importers cellpack --input result.json --assets assets.json --output packing-import.json --url https://mesoscope.github.io/cellpack/ --license LICENSE --attribution AUTHOR --angstrom-per-unit 1 --confirm-wxyz-right-handed

Example asset map: {"ingredient": {"path": "model.stl", "angstrom_per_unit": 1}}. Meshes and placements are hash checked. Fibers and matrix rotations are rejected. Check the export convention before registration.

Add an imports array to a scene specification, each entry containing a manifest path and sha256. The Blender worker imports and instances the registered meshes. Tests exercise local mesh and placement fixtures, including a real Blender import and reopen. The seven primary scenes use PDB and trajectory data; the optional adapters do not assert rights for arbitrary external assets.
