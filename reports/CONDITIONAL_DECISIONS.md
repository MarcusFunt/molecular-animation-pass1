# Pass 1 conditional tool decisions

These decisions apply to the molecular-motion tests in PLAN.md. The conditional tools below were not installed or executed. Their capabilities remain unverified on this machine.

| Tool | Decision | Reason and source |
|---|---|---|
| BioExplorer, T23 | Deferred | The [upstream deployment guide](https://github.com/BlueBrain/BioExplorer) describes a server, Python SDK and web interface distributed as Docker images, with a separate source build. The tested Blender tools cover the immediate structural-motion experiments. A container deployment would add a service and a separate compatibility investigation. Native Windows and GPU operation remain unverified. Reconsider for a specific multiscale scene that exceeds the tested workflows. |
| Goo, T24 | Excluded by scope | [Goo](https://github.com/megasonlab/goo) targets cells, tissues and embryos. Cell-scale deformation was outside the selected molecular-motion tests. Reconsider when an approved shot needs deformable cells. |
| MCell / CellBlender, T25 | Excluded by scope | [MCell](https://github.com/mcellteam/mcell) and [CellBlender](https://github.com/mcellteam/cellblender) address spatial reaction and diffusion modelling. The current tests evaluate structure, motion and rendering. A reaction–diffusion model would need its own scientific inputs and validation. |
| BioScape | Deferred | [The project](https://github.com/sldyns/bioscape) is an interactive educational atlas. Its [license](https://github.com/sldyns/bioscape/blob/main/LICENSE) restricts commercial use and requests attribution for exports. No code or assets were reused. |
| Molecular Maya / Houdini | Deferred | No specific gap in the tested Blender workflows justifies adding these optional commercial environments in Pass 1. No installation or license verification was attempted. |

Sperm swimming and navigation remain outside the scope. No Pass 2 integration was started.
