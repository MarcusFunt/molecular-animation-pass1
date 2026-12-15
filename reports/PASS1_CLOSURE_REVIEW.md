# Pass 1 closure review

## Current decision

**Pass 1 is complete for the tested technical scope, with documented limitations.** The fresh targeted closure run passed all 25 steps. All 19 Python unit tests passed. The resume integration check confirmed reuse for unchanged inputs and reruns for changed inputs. Pass 2 has not been started.

The tested code revision is `45753473bf89dce70b7856bc340ccfe68b143ac8` on `pass1-closure-20261215`. The final record commit adds documentation and replaces the F02 video with the freshly verified encoding. The source snapshot covers the unchanged tested Python and JavaScript/TypeScript source.

The earlier 143-pass catalogue and its one unverified human approval belong to the previous revision. They remain historical evidence for that revision. The full GPU catalogue was not rerun for this record. The current result is the targeted run described below.

## Fresh verification

| Check | Result | Evidence |
|---|---|---|
| Resume with unchanged inputs | Passed, both steps reused | [Resume record](closure-final-20261215/resume-verification.json) |
| Resume after changing an external repository input | Passed, affected step reran and scene step reused | [Resume record](closure-final-20261215/resume-verification.json) |
| Resume after changing the scene input | Passed, scene step reran and unaffected step reused | [Resume record](closure-final-20261215/resume-verification.json) |
| Targeted closure | 25 of 25 passed | [Run record](closure-final-20261215/closure--closure-run.json) |
| Python regression suite | 19 passed, including 6 evidence regressions | [Evidence manifest](closure-final-20261215/evidence-manifest.json) |
| Scientific and coordinate checks | Passed | [Scientific validation](closure-final-20261215/closure--scientific-validation.json), [source audit](closure-final-20261215/closure--scientific-source-audit.json) |
| Saved assembly camera | Passed at all 47 frames | [Camera replay](closure-final-20261215/closure--assembly-reopen.json) |
| Controller and rig extraction | Passed | [Controller replay](closure-final-20261215/closure--proteinblender-controls--control-check.json), [rig validation](closure-final-20261215/closure--rig-display-validation.json) |
| Molecular Nodes saved scene | Passed at all 47 frames | [F02 replay](closure-final-20261215/closure--f02-molecularnodes--reopen-check.json) |
| Encoded media | Four streams decoded and passed checks | [Media validation](closure-final-20261215/closure--media-validation.json), [output verification](closure-final-20261215/closure--output-verification.json) |
| Technical visual review | 188 ordered frames inspected at native cadence | [Clip review](closure-final-20261215/visual-review.md) |
| Human continuous playback and artistic approval | Unverified | Review on the intended display remains open |
| Source identity | 128 tracked source files recorded | [Source snapshot](closure-final-20261215/source-snapshot.json) |

The resume check used the committed runner's argument parser and step logic in an isolated synthetic workspace. It changed a tracked repository file and a declared scene input in separate runs. It verifies invalidation and reuse behavior for representative inputs. It does not exercise every production tool through a resumed full catalogue.

## Scientific and visual limits

- OpenMM used 10 source frames and 76 sites. The 47-frame display amplifies displacement fivefold. The largest display step was 0.09296 Å and the final step was 0.08597 Å. The unscaled RMSD graph remains separate from the display amplification.
- The ATP synthase clip shows a static assembly from a moving camera. The saved camera matched the intended transforms at all 47 frames. The clip does not model a rotor cycle, proton transfer or ATP synthesis.
- ProteinBlender demonstrates independently controlled domains. The linker regions are unconstrained, so the transitions do not establish a physical mechanism.
- F02 uses an externally modeled AdK path for Molecular Nodes playback. The saved coordinate replay passed. Kinetics, convergence and the native Molecular Nodes morph solver remain unverified.

The visual review used timestamped sheets of every decoded frame in presentation order. The streams decoded successfully at their recorded 24 fps. Continuous real-time visual perception and human artistic sign-off remain unverified.

## Evidence and revision handling

The raw run and logs are preserved on Marcus Computer at `D:\projects\molecular-animation\pass1-closure-runs\final-verification-20261215T170849Z`. The [evidence manifest](closure-final-20261215/evidence-manifest.json) records raw and path-sanitized record hashes. The source snapshot normalizes CRLF to LF before hashing.

The OpenMM, assembly and controller video hashes match the checked-in files. The newly verified F02 encoding replaced the earlier checked-in video. The previous F02 hash and the fresh hash are recorded in the [clip review](closure-final-20261215/visual-review.md). The previous inventory and catalogue retain their original scope.

## Historical evidence and reproduction

The [previous closure review](PASS1_CLOSURE_REVIEW_20261215_HISTORICAL.md) preserves the earlier catalogue, benchmark results, installation details, reproduction commands and conditional decisions. Its gate table describes the earlier revision. The current targeted result is recorded above.

For another run, use a new output directory and retain the prior evidence. The historical review contains the environment prerequisites and closure command. The source snapshot records the code used for this run.

## Remaining decisions

- Record continuous playback and artistic approval on the intended display if a human sign-off is required.
- Review unresolved third-party redistribution rights and binary metadata before publishing assets.
- Keep the documented scientific limits attached to any use of the clips.
- Begin Pass 2 only on an explicit request.
