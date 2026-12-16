# RCSB discovery follow-up baseline

The follow-up worktree is `D:\\projects\\molecular-animation\\bioadk-rcsb-discovery` on
branch `bioadk-rcsb-discovery`. Its base is
`384f3c9ea72d4216081fe737e8347e2838e960f3`, also observed at
`origin/bioadk-pass2` on 16 December 2026. The original Pass 2 worktree was clean.
The new checkout used Git LFS skip-smudge to avoid downloading or duplicating
production masters. The original Pass 2 checkout and its evidence remain untouched.

The existing client provided full-text search, entry metadata, immutable
coordinate caching and a basic generated-assembly check. Preparation extracted
observed backbone traces. The mapping code aligned observed sequences and
performed rigid fitting. Selection required explicit molecule, organism and
mechanism strings and could bind a source lock and comparison file.
MolViewSpec serialization and a separate viewer smoke test already existed.
The Pass 2 status and runbook distinguish preliminary review from approval.

The baseline command was
`python -m unittest discover -s bioadk_tests -v` using the pinned
`bioadk-pass2/pass2_outputs/clean-science/Scripts/python.exe`, Python 3.11.15.
It ran 41 tests with 6 skips and exited successfully. Three Blender tests,
two folding integration tests and one recovery integration test require
explicit executable or input configuration. The baseline log is in the
Windows temporary directory `bioadk-rcsb-evidence/baseline-stderr.txt`.

The follow-up keeps live discovery optional and retains old source locks,
review decisions and deliverables. Scientific suitability, experimental
validation and visual approval remain separate decisions.
