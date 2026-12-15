# Corrected clip review

## Scope and method

The four files below came from the fresh targeted run in `final-verification-20261215T170849Z` at code revision `45753473bf89dce70b7856bc340ccfe68b143ac8`. All 188 encoded frames were decoded and inspected in presentation order using timestamped sheets at the native 24 fps cadence. Stream metadata and hashes were checked against the remote outputs. The native streams were also decoded without errors using FFmpeg. Each clip contains 47 frames and lasts about 1.96 seconds.

The review was performed on ordered frame sheets. Continuous real-time visual perception and human artistic approval remain unverified. Small text and fine motion should be assessed during actual playback on the intended display.

| Clip | Fresh SHA-256 | Encoded format |
|---|---|---|
| OpenMM | `111670336ab233ccf6dbdca64eb4bc9fc48b561a9639e509325405bcc599f32d` | 1280 × 720, 24 fps |
| ATP synthase assembly orbit | `fdaf35ed404e1a95c96507502bc601a1029aa53807a8910377e59da704fe2035` | 1280 × 720, 24 fps |
| ProteinBlender controllers | `530f50a7b92d15f48c495fbafcc31e9aab778df18469cb97f6582c1cffe47aaf` | 1280 × 720, 24 fps |
| F02 Molecular Nodes | `40838ff8f9f226ae76f4158ca3590b05961dbbde4f441ddffe2e13f647e50986` | 640 × 360, 24 fps |

## OpenMM

The ubiquitin ribbon remains centered on a dark background. The outline changes gradually across the sequence, with the exposed tail and upper loop providing the clearest motion. The graph and progress indicator advance throughout. The final frames retain the endpoint shape without the previous obvious jump. Motion is subtle over this short clip and the display explicitly amplifies displacement fivefold. The graph represents unscaled RMSD. This is a short trajectory demonstration and provides no evidence of a folding mechanism.

## ATP synthase assembly orbit

The chain-colored Cα point cloud remains within the viewport. The changing silhouette and camera-angle readout progress from 0 to 90 degrees. Dense regions overlap in projection and the view is best suited to inspecting overall assembly shape. The assembly is static and the camera moves. There is no modeled rotor cycle, proton transfer or ATP synthesis. The saved camera was evaluated at every frame in the separate replay check.

## ProteinBlender controllers

The blue structure provides a stable reference while the gold and teal selections identify the independently illustrated controllers. Pink markers identify pivots. The boundary-distance traces and values advance across the clip. Changes in the silhouette are modest and the colored regions remain distinguishable. The unconstrained linkers limit the biological interpretation of the transitions. The separate saved-scene check evaluates controller isolation and boundary measurements.

## F02 Molecular Nodes

The gray Cα spheres remain in frame and the point-cloud shape changes progressively through the sequence. Overlap makes individual sites hard to follow, and the clip has no on-screen explanation or secondary-structure coloring. The imported coordinates describe a path modeled outside Molecular Nodes. The saved scene replay confirms the coordinate mapping over 47 frames. This does not establish kinetics or native morph-solver behavior.

The fresh F02 encoding differs from the earlier checked-in file. The fresh verified encoding is now the version in the repository. The older hash was `845e24e718545ec0ca37060ca8bb0d62a5b2ba666c7b45fd59eb90add7f33ac0`. The previous inventory remains historical.
