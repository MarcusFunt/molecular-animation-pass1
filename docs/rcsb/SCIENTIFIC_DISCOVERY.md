# Scientific discovery and selection

## Run a discovery

From the repository root, install the pinned CPU dependencies from
`.github/requirements/bioadk-ci.txt` and run the following command. The output
directory must be new.

```powershell
python -m pip install -r .github/requirements/bioadk-ci.txt
python -m bioadk pdb-discover examples/rcsb-discovery/request.json --cache D:/BioADK/rcsb-cache --output D:/BioADK/discovery-run-001
```

The request contains a structured RCSB query, the intended molecule, organism
and mechanism, scientific requirements, and explicit search limits. The
example thresholds illustrate the format. Choose limits appropriate to the
experimental method and shot. An unavailable or inapplicable metric remains
unverified. Search hits are rechecked for molecule and organism on the same
polymer entity.

The run writes the request, search pages, metadata, validation reports,
prepared traces, assessments and a summary report into the new directory.
Keep the cache alongside the run because raw source files and their hashes
are stored there. A candidate may meet the configured checks, be excluded,
or require review. The report flags truncated searches and assemblies.
Nonidentity or unresolved assembly operations require review.

Discovery never selects a structure. Mechanism, ligand interpretation,
biological state and visual suitability still need a reviewer.

## Record a verified choice

For each shortlisted candidate, prepare the chosen deposited assembly chains
and assess them with shot-specific requirements. The requirements can include
the following fields.

```json
{
  "assembly_id": "1",
  "required_chain_ids": ["A"],
  "required_residue_ranges": {"A": [[10, 25], [70, 76]]},
  "required_component_ids": ["ADP"],
  "minimum_observed_fraction": 0.9,
  "minimum_mapped_fraction": 0.85,
  "minimum_sequence_identity": 0.9,
  "validation_limits": {
    "resolution": {"max": 3.0},
    "r_free": {"max": 0.3}
  }
}
```

Ranges use one-based mmCIF label sequence positions and require every
position to have a backbone coordinate. Set the chains, ranges, components
and bounds from the actual shot. The mapped fraction is the number of
positions observed in both structures divided by each chain's declared
position count. The lower fraction is used. Verified selection requires
complete declared sequences and checks identity across observed pairs,
excluding X, ? and - from matches.

Use the existing `pdb-prepare`, `pdb-validation`, `pdb-assess`, `pdb-map`
and `pdb-compare` commands to produce the evidence files. Pass the resulting
metadata, assessments, mappings and comparison manifest to `select` with
`--verified`, an explicit `--choose`, `--assembly`, `--reason` and
`--reviewer`. The selection rechecks the prepared traces, assembly
operations and residue mappings against the pinned coordinates. It requires
passed validation limits, observed local ranges and explicit identity
assembly operations. A residue mapping must cover the required region.
Existing nonverified selection records remain readable.

## ATP synthase copy diagnostics

Run the pinned ATP synthase comparison with `--copy-diagnostics` to include
all ranked alpha/beta assignments, chain identities, near ties and the
eight c-ring alternatives. Use `--copy-tolerance-angstrom` to set the
stator RMSD difference used to flag near ties.

```powershell
python -m bioadk.atp_states --cache D:/BioADK/atp-cache --output D:/BioADK/atp-diagnostics.json --copy-diagnostics --copy-tolerance-angstrom 0.1
```

The command uses the source lock in `manifests/pass2-atp-state-lock.json`.
Add `--download` to fetch missing locked assemblies. The diagnostic tolerance
is a review aid. The snapshots do not establish rotation direction or timing.
General expansion of arbitrary symmetry operators remains outside this
comparison.

## Continuous integration

The BioADK CPU workflow runs the Python regression suite with pinned
scientific dependencies and FFmpeg. Blender, real folding and render
recovery integration tests need their external assets and are reported as
skipped on hosted runners. On a configured workstation, set the documented
integration environment variables and run
`python -B tools/run_bioadk_ci.py --require-integrations` to reject any skip.
