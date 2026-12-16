# Candidate selection

The example starts with an ambiguous ATP synthase request and four source candidates. The [first record](selection/ambiguous.json) returns the missing organism and mechanism constraints. The [second record](selection/selected.json) resolves the intent and records the choice of 8H9T with its reason and reviewer. The records bind the intent, candidates, source hashes and [comparison image](../../deliverables/pass2/atp-synthase/state-comparison.png).

Run the same process with `python -m bioadk select INTENT.json CANDIDATES.json --record NEW.json`. Add `--source-lock`, `--comparison`, `--choose`, `--reason` and `--reviewer` to record a choice. The output must be a new file. `bioadk.selection.selection_is_current` checks whether a decision still matches its inputs.
