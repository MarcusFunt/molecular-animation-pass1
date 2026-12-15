> Historical baseline. See [the closure review](PASS1_CLOSURE_REVIEW.md) for current evidence and limitations.

# Pass 1 compatibility matrix

Blender 5.2.4 LTS, embedded Python 3.13.13. Profile records below come from the captured extension manifests. The successful tests apply to the specific operations in the evidence index.

| Profile | Extension | Version | Minimum Blender |
|---|---|---|---|
| gala | blender_gala | 0.3.0 | 5.1.0 |
| gala | molecularnodes | 520.2.0 | 5.2.0 |
| molecularnodes | molecularnodes | 520.2.0 | 5.2.0 |
| proteinblender | molecularnodes | 520.2.0 | 5.2.0 |
| proteinblender | proteinblender | 1.3.1 | 5.0.0 |
| proteinblender | molecularnodes | 4.2.10 | 4.2.0 |

## Observed compatibility

- Molecular Nodes 520.2.0 imported PDB/mmCIF and played the tested trajectories.
- ProteinBlender 1.3.1 saved independently scripted domain controllers and NMR morphsets. Its tests used an isolated profile. No general coexistence claim is made.
- Gala 0.3.0 produced annotated and membrane scenes in its own profile. The membrane test adapted the scale to Molecular Nodes 520.
- The Molecular Nodes profile exposed nodebpy 520.27.0 and databpy 0.9.0. Their tested node, attribute and position operations survived saving and reopening.
- External Python versions and all resolved package versions are in install-manifest.yaml and the lock files. These are separate from Blender Python.
- ProteinMotion uses its own Vulkan renderer and NVENC on this machine. OpenMM CUDA and CPU were separately tested.
- The local MolViewStories viewer needs Node and its installed dependencies. Simularium playback used the hosted viewer.

The 4.2.10 Molecular Nodes entry is nested inside ProteinBlender under utils/molecularnodes. The 520.2.0 entry is the separate profile extension. This inventory does not imply both versions were active at once.

A compatible profile for all add-ons together has not been established. Keep the tested profiles isolated until coexistence is separately verified.
