# ATP synthase: preliminary source review

This is the initial feasibility record. The current scene uses a labeled illustrative rotor and stator model; see [status](STATUS.md) and the [shot](../../deliverables/pass2/atp-synthase/).

RCSB metadata retrieved on 15 December 2026 identifies [8H9S](https://www.rcsb.org/structure/8H9S), [8H9T](https://www.rcsb.org/structure/8H9T), [8H9U](https://www.rcsb.org/structure/8H9U) and [8H9V](https://www.rcsb.org/structure/8H9V) as human combined states 1, 2, 3a and 3b. Each entry lists assembly 1. Their reported resolutions are 2.53, 2.77, 2.61 and 3.02 Å respectively. These are candidate structural snapshots, not a continuous trajectory or a timing model.

The [entity snapshot](atp-synthase-entity-snapshot.json) preserves the returned entity descriptions, label and author chain IDs, and sequence hashes. The following are **label asym IDs** from the metadata, not approved rotor/stator mappings:

| Entry | c-ring C1 labels | gamma label | alpha labels | beta labels |
|---|---|---|---|---|
| 8H9S | M, N, O, P, Q, R, S, T | J | D, E, F | G, H, I |
| 8H9T | D, E, F, G, H, I, J, K | Y | T, U, V | AA, W, X |
| 8H9U | L, M, N, O, P, Q, R, S | G | A, B, C | D, E, F |
| 8H9V | A, B, C, D, E, F, G, H | Z | T, U, V | W, X, Y |

The label IDs change substantially across states: using the same chain letter in each entry would select different molecules. Repeated alpha, beta and c subunits also require explicit correspondence and symmetry handling. The entries have different entity counts, and the inhibitor appears in the retrieved descriptions for 8H9S and 8H9U but not 8H9T or 8H9V. That observation alone does not establish a mechanistic transition.

Before animating, compare sequences and residue coverage, retain author and label mappings, align validated stationary subunits into a common membrane frame, resolve c-ring symmetry, inspect rotor and shaft motion, assign catalytic sites, and check membrane orientation. Review the [underlying structural study](https://pubmed.ncbi.nlm.nih.gov/37244256/) and entry-specific rights. Proton movement, catalytic chemistry, intermediate poses and timing must be supported or explicitly labeled schematic. The ATP synthase shot is **blocked** pending that work and scientific review.
