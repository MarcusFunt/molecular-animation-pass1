# RCSB discovery runbook

## Setup

The commands below use PowerShell 7 and the pinned scientific Python on Marcus Computer. Create new output directories for each run. Keep the Pass 2 worktree and its source files unchanged.

```powershell
$w = 'D:\projects\molecular-animation\bioadk-rcsb-discovery'
$base = 'D:\projects\molecular-animation\bioadk-pass2'
$py = "$base\pass2_outputs\clean-science\Scripts\python.exe"
$run = 'D:\projects\molecular-animation\bioadk-rcsb-evidence\my-discovery-run'
$cache = "$run\cache"
New-Item -ItemType Directory -Path $run -ErrorAction Stop
Set-Location $w
$env:PYTHONPATH = $w
$env:PYTHONDONTWRITEBYTECODE = '1'
```

The example requires Python 3.11, Biopython and NumPy for preparation and fitting. The core search and metadata clients use the standard library. The pinned scientific environment used in verification contained Biopython 1.88 and NumPy 2.4.6.

## Explicit online discovery

Search a bounded page, then collect metadata for the candidate IDs. The example uses entry results for direct entry collection. Polymer-entity results contain entity identifiers and require an explicit entry conversion. Check `next_offset` before requesting another page.

```powershell
& $py -m bioadk pdb-search-query examples\rcsb-adk\query.json --cache $cache --rows 3 --return-type entry |
    Set-Content -Encoding utf8NoBOM "$run\search.json"
$hits = Get-Content "$run\search.json" -Raw | ConvertFrom-Json
if ($hits.candidate_ids.Count -eq 0) { throw 'No candidates returned. Adjust the query before continuing.' }
ConvertTo-Json -InputObject @($hits.candidate_ids) |
    Set-Content -Encoding utf8NoBOM "$run\search-ids.json"
& $py -m bioadk pdb-candidates "$run\search-ids.json" --cache $cache --output "$run\search-metadata.json"
& $py -m bioadk pdb-recheck "$run\search-metadata.json" examples\rcsb-adk\entity-conditions.json |
    Set-Content -Encoding utf8NoBOM "$run\entity-matches.json"
& $py -m bioadk pdb-candidates examples\rcsb-adk\ids.json --cache $cache --output "$run\metadata.json"
```

Inspect exit codes and the status of each candidate. The search results are collected automatically. The separate example ID file supplies the two curated AdK entries used in the remaining commands. The query may return different live results over time. Entity rechecking applies all supplied entity predicates to the same polymer entity. Entry-level resolution and method remain separate predicates. Local text matching is conservative and may differ from the RCSB search index.

The search response, raw metadata and normalized snapshots are stored with hashes and retrieval times. For later offline work, reuse the saved search result and cache rather than issuing another live search.

## Prepare and assess

Download the deposited coordinates explicitly. The assembly-chain view selects the documented assembly chains from the deposited file without expanding copies. It allows the assessment and viewer to share the same source hash. The default `--assembly` without `--assembly-from-deposited` instead fetches the archive-generated assembly file.

```powershell
& $py -m bioadk pdb-prepare 4AKE --cache $cache --assembly 1 --assembly-from-deposited --chain A --download --output "$run\prepared-4AKE-assembly1.json"
& $py -m bioadk pdb-validation 4AKE --cache $cache |
    Set-Content -Encoding utf8NoBOM "$run\validation-4AKE.json"
& $py -c "import json,sys,pathlib; a=json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8')); pathlib.Path(sys.argv[2]).write_text(json.dumps(next(x for x in a if x['accession']=='4AKE')),encoding='utf-8')" "$run\metadata.json" "$run\candidate-4AKE.json"
& $py -m bioadk pdb-assess "$run\candidate-4AKE.json" --prepared "$run\prepared-4AKE-assembly1.json" --validation "$run\validation-4AKE.json" --requirements examples\rcsb-adk\requirements-4ake.json --output "$run\assessment-4AKE.json"
```

Prepare the deposited asymmetric unit without `--assembly` for mappings and comparison inputs. Use `--model` to select an explicit model when needed. The assessment reports method-specific validation metrics, local trace coverage, component checks, warnings and unresolved questions. Missing validation values remain unavailable. A generated assembly may have a different hash from its deposited source and cannot be bound to the deposited comparison by assuming they are equivalent.

## Map residues

```powershell
foreach ($id in @('4AKE', '1AKE')) {
    & $py -m bioadk pdb-prepare $id --cache $cache --chain A --download --output "$run\asu-$id.json"
    & $py -m bioadk pdb-sequence-map $id 1 --cache $cache |
        Set-Content -Encoding utf8NoBOM "$run\sequence-$id.json"
}
& $py -m bioadk pdb-map "$run\asu-4AKE.json" "$run\asu-1AKE.json" --source-chain A --target-chain A --source-reference "$run\sequence-4AKE.json" --target-reference "$run\sequence-1AKE.json" --fit --output "$run\map-and-fit.json"
```

The mapping preserves label and author numbering, insertion codes, missing coordinates and chain identity. The fit includes parameters, residuals and excluded pairs. An ambiguous mapping cannot be fitted. The sequence-coordinate service may not support extended-only IDs, in which case the documented sequence-alignment fallback remains available.

## Reproduce the complete offline pilot

This command uses only the pinned example caches and Pass 2 coordinate assets. The pilot blocks network requests, creates the comparison twice, checks that the manifests agree and writes an unapproved selection draft. Supply a new output directory.

```powershell
$example = "$w\examples\rcsb-adk"
$out = 'D:\projects\molecular-animation\bioadk-rcsb-evidence\my-adk-pilot'
$molstar = 'D:\projects\molecular-animation\pass1\repositories\mol-view-stories\node_modules\molstar'
& $py tools\rcsb_adk_pilot.py --assets "$base\assets" --metadata-cache "$example\live-check-cache" --sequence-cache "$example\sequence-cache" --quality-cache "$example\quality-cache" --output $out --molstar-package $molstar
$mv = 'D:\projects\molecular-animation\pass1\environments\molviewspec\Scripts\python.exe'
& $mv -m bioadk pdb-validate-views "$out\comparison"
& $py -m http.server 8765 --bind 127.0.0.1 --directory "$out\comparison"
```

For the validation command, use the Python environment containing MolViewSpec 1.8.1 if it is separate from the scientific environment. Open [the local viewer](http://127.0.0.1:8765/). Stop the local server with Control+C when finished. If Mol* is unavailable, omit `--molstar-package`, install or locate the pinned package separately and use `pdb-viewer-assets` on the generated comparison.

The pilot writes `intent.json`, `candidates.json`, `assessments.json`, `mappings.json` and `selection-draft.json`. To record a real decision after scientific and visual review, use `select` with these files, the same pinned metadata, the comparison manifest, an explicit choice, assembly, reviewer and reason. Use `--entity` when multiple matching entities exist. The example intentionally leaves the decision open.

```powershell
& $py -m bioadk pdb-candidates "$example\ids.json" --cache "$example\live-check-cache" --offline --output "$out\metadata.json"
# After review, set these to the actual reviewer's name and reason.
$reviewer = 'Reviewer name'
$reason = 'Document the reviewed biological state and selection evidence'
& $py -m bioadk select "$out\intent.json" "$out\candidates.json" --metadata "$out\metadata.json" --assessments "$out\assessments.json" --mappings "$out\mappings.json" --comparison "$out\comparison\comparison.json" --record "$out\selection-reviewed.json" --choose 4AKE --assembly 1 --entity 1 --reviewer $reviewer --reason $reason
```

## Recovery

Offline cache misses, invalid hashes and unavailable reports are reported explicitly. Keep failed snapshots and prior decisions for inspection. Refresh into a new cache directory, compare the new records and regenerate affected assessments, mappings, views and selections. Reuse an existing pinned bundle only after its hashes validate. A network outage leaves local preparation and the offline pilot usable.

The direct RCSB API remains the production path. The optional MCP evaluation is documented in [MCP_EVALUATION.md](MCP_EVALUATION.md). Advanced similarity and motif searches remain deferred.
