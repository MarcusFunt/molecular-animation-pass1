# Shape state review

Frame by frame pixel screening flagged the transcription overview as nearly static. Inspecting its saved Blender scene revealed that the absolute shape keys used times 0 and 10, while the scene animated times 1 and 2. The RNA extension reached only a small fraction of its intended change. Translation's peptide cue used the same path.

The builder now uses each key's actual frame time and linear interpolation. The scene inspector checks the saved key times and coordinates at each specified state. The [verification report](../../manifests/pass2-shape-state-verification.json) records the original failures and corrected passes for both shots. Other structural shots use controller transforms and have no mapped shape states.

The original review records remain historical. The corrected scenes, previews, production videos and reviews are packaged with the release. Use the separate scientific and visual review records for the corrected videos.

To repeat the comparison with the original and corrected build caches:

    .\.venv\Scripts\python.exe -m bioadk.shape_state_verification --prepared pass2_outputs/prepared --original pass2_outputs/release --corrected pass2_outputs/revision2/release --blender $BioBlender --output pass2_outputs/shape-state-verification.json
