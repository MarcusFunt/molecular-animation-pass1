# Verification

## Revisions and environment

The implementation and full regression suite were tested at `c7ceaccd640f59d104d6cb971dbf76f97ff4630c`. The two evidence utilities were also run from the worktree and committed with the documentation. The core implementation is unchanged since the tested revision. The Pass 2 baseline is `384f3c9ea72d4216081fe737e8347e2838e960f3`.

The complete suite used the pinned scientific Python 3.11.15 environment with Biopython 1.88 and NumPy 2.4.6. Blender 5.2.4, FFmpeg and FFprobe were available. The folding source, scientific Python and recovery scene were configured explicitly.

```powershell
$base = 'D:\projects\molecular-animation\bioadk-pass2'
$w = 'D:\projects\molecular-animation\bioadk-rcsb-discovery'
$py = "$base\pass2_outputs\clean-science\Scripts\python.exe"
$env:PYTHONPATH = $w
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:BIOADK_BLENDER = 'D:\Apps\Blender-5.2.4\blender-5.2.4-windows-x64\blender.exe'
$env:BIOADK_SCIENCE_PYTHON = $py
$env:BIOADK_CHIGNOLIN_DIR = 'D:\projects\molecular-animation\pass1\assets\chignolin'
$env:BIOADK_RECOVERY_SCENE = "$base\pass2_outputs\adk-pilot-final\jobs\scene.blend"
$env:Path = "C:\Users\marcu\AppData\Local\Programs\Python\Python311\Scripts;$env:Path"
Set-Location $w
& $py -m unittest discover -s bioadk_tests -v
```

The complete result is in [regression-tests.txt](evidence/regression-tests.txt). All 89 tests passed in 64.713 seconds. The separate offline run without the integration configuration skipped six tests that require Blender, folding or recovery inputs. The configured run had no skips.

## Live and offline evidence

The [live check](evidence/live-check.json) records the query and candidate responses. The [final live check](evidence/live-release-check.json) confirms a successful repeat. RCSB returned the requested metadata with partial status because some assembly generator chains lacked normalized component identities. Known polymer copy counts are retained when they agree with the reported total. The associated public raw responses and content-addressed records are under the example cache.

The [offline pilot](evidence/pilot-evidence.json) blocked network requests and generated two identical comparison manifests. The [browser check](evidence/browser-evidence.json) loaded both Mol* panes, verified annotation labels and camera movement, and observed no external requests or page errors. Both scenes passed MolViewSpec 1.8.1 validation. The checked viewer and screenshot are in `D:\projects\molecular-animation\bioadk-rcsb-evidence\adk-comparison-accepted` and `D:\projects\molecular-animation\bioadk-rcsb-evidence\adk-comparison-release\comparison.png`. The latter screenshot has the same comparison hash.

The AdK mapping contains 214 paired positions with identity 1.0. The rigid fit retained 149 pairs and excluded 65 at a 5 Å cutoff. Its retained RMSD was about 1.979 Å. The example uses a real 4AKE validation report. Its R-free is unavailable. The 1AKE validation report was not supplied, so its validation remains unverified. The selection draft has no reviewer decision.

The [MCP evaluation](MCP_EVALUATION.md) records the official hosted interface and direct API comparison. The hosted version was 0.23.0 at evaluation time.

An independent review identified gaps in entity matching, fit verification, assembly-copy handling, model selection and assessment source consistency. Regression tests now cover those cases, along with explicit unmet shot requirements.

The PowerShell 7 discovery, preparation, assessment and mapping examples in the runbook were executed successfully. The offline selection CLI produced the same input identity as the pilot draft.

## Preserved Pass 2 outputs

The [scene reproduction](evidence/scene-reproduction.json) regenerated the six scene specifications produced by the existing shot builders from the pinned cache and matched their original hashes. The separate folding integration test ran in the configured suite.

The [read-only integrity audit](evidence/pass2-output-integrity.json) checked all seven original scene and video hashes, the serialized scene specifications or folding display preparation, and all 1,104 EXR masters against their indices. The Pass 2 Git tree and source lock matched the baseline. The original tracked worktree was clean. The audit was recorded at `b939806a613381d31eb5ed35d31cee9215ce88f3` before the final requirement-reporting changes.

The audit can be repeated with a new output file.

```powershell
& $py tools\verify_pass2_outputs.py --baseline $base --followup $w --output 'D:\projects\molecular-animation\bioadk-rcsb-evidence\integrity-new.json'
```

The original videos and review decisions were not modified. Scientific and visual approval of any new animation remains a separate review.
