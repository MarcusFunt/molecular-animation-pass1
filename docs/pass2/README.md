# BioADK Pass 2

This branch contains an incremental implementation of the [Pass 2 specification](SPECIFICATION.md), based on the Pass 1 publication revision `43ebf636f7efdc9a1c9e0943046b8c67842d7d22`. The original Pass 1 checkout and its evidence remain untouched. This is not a full Pass 2 release.

- [Current status, blocked shots and limitations](STATUS.md)
- [Setup, commands and recovery](RUNBOOK.md)
- [Record and worker contracts](SCHEMAS.md)
- [ATP synthase source feasibility](ATP_SYNTHASE_FEASIBILITY.md)
- [Implementation record](PROGRESS.md)

The Python core uses the standard library. The Chignolin extraction runs separately with the recorded Pass 1 scientific environment, and Blender consumes only prepared JSON files. Generated outputs and the local PDB cache are excluded from Git. Scientific and visual decisions are separate records and remain unreviewed until a person makes them.
