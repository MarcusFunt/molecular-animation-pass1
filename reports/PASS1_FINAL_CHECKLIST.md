# Pass 1 final checklist

## Current state

The closure review at commit `7e1ac05` records 143 passing catalogue checks and one unverified human approval. Its source snapshot describes that commit's tested code. The working-tree changes described below require a fresh evidence record.

## Changes made

- Fingerprint saved scenes and intermediate files consumed by the affected tests.
- Fingerprint the Git revision and tracked/non-ignored source files of external test repositories, including uncommitted changes. Generated repository output folders are excluded from this inventory and must be declared separately when consumed.
- Prevent reuse when declared inputs or repository identity cannot be verified.
- Record numbered render frames as expected outputs for the mapped sequence-producing tests. Reject missing, empty or unchanged frames after a fresh render.
- Include image sequence inputs in encoding fingerprints and video inputs in probe/decode fingerprints.
- Add regression tests and run them in the CPU workflow, general runner and targeted closure runner.

## Before continuing

1. Review and commit the runner changes, then run the targeted closure checks with a new output directory. Keep the prior run as historical evidence.
2. Exercise an actual resume with a changed scene and external repository input. Confirm affected tests rerun and unchanged evidence can be reused.
3. Review any additional test-specific inputs introduced by other tools or local configuration. Extend the explicit dependency lists where needed.
4. Inspect the four corrected clips at normal playback speed and record technical observations. User artistic approval can remain unverified.
5. Update the closure decision, source snapshot and evidence links for the final revision. Review redistribution rights before any public release.

## Verification so far

The focused evidence, closure and coordinate-sampling unit suites passed on Marcus Computer. A temporary smoke test exercised the actual runner step with old frames and with freshly written frames. The old frames were rejected and the fresh 24-frame sequence passed. A closure-runner dry run also succeeded.

The full GPU catalogue and final rendered closure run have not been repeated for this working tree. Frame freshness checks use file metadata and cannot establish scientific correctness of the rendered pixels.
