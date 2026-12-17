# Distribution permissions

This register covers the current Pass 2 scenes, previews, production videos and masters in [the delivery folder](../../deliverables/pass2/). Source identities and hashes are pinned in the [PDB lock](../../manifests/pass2-pdb-lock.json), [source assessment](../../manifests/pass2-source-assessment.json) and each shot's preparation records.

## Current Pass 2 sources

| Material | Permission and required credit |
|---|---|
| PDB coordinates and derived structural displays | [RCSB's usage policy](https://www.rcsb.org/pages/usage-policy) identifies PDB archive data as [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Credit the entry authors and cite the source entries. The current shots use 7PLT, 7PMD, 6C1D, 8EFH, 9I8P, 8H9T, 1Y77, 7ST6, 7ST2, 5GUP and the folding reference 5AWL. The ATP comparison also uses 8H9S, 8H9U and 8H9V. The shot mappings and modeled changes are described in the [scientific evidence review](SCIENTIFIC_EVIDENCE.md). |
| Chignolin trajectory and derived display | Shinji Iida, *Molecular dynamics trajectories of protein folding*, v0.2, [Zenodo 6349893](https://doi.org/10.5281/zenodo.6349893), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit Iida and link the license with distributed media. The display selects 0 to 11.9 ns, reconstructs periodic images, aligns C-alpha positions and adds interpolated poses. Mark those changes and retain the credit in accompanying descriptions. |

The source-specific permissions above support redistribution of these Pass 2 outputs with the stated credits. They do not grant rights to unrelated third-party material, software or trademarks. No blanket license is asserted for the repository as a whole.

## Historical Pass 1 material

The two [MDAnalysisTests fixtures](../../assets/source_fixtures/mdanalysis/) match the upstream files at [05c822d](https://github.com/MDAnalysis/mdanalysis/tree/05c822d67c9dd351a11edae32eb618c98b529e57/testsuite/MDAnalysisTests/data). The [upstream test-data register](https://github.com/MDAnalysis/mdanalysis/wiki/UnitTests#data) identifies `adk.psf` and `adk_dims.dcd` with Beckstein et al., [J. Mol. Biol. 2009](https://doi.org/10.1016/j.jmb.2009.09.009), and states that simulation data use the MDAnalysis license or are public domain. Preserve the [included license notice](../../third_party_notices/MDAnalysisTests_LICENSE) and citation when redistributing the fixtures. The [upstream license](https://github.com/MDAnalysis/mdanalysis/blob/develop/LICENSE) identifies LGPLv3 or later for the library and LGPLv2.1 or later for developer contributions. Apply the retained terms conservatively to the fixtures.

The [legacy audit](../../reports/closure-20261215/license-and-distribution.md) records the original findings. The following source checks clarify the terms for the historical examples.

| Material | Distribution scope |
|---|---|
| AmadeusBio tests | The [pinned Apache 2.0 license](https://github.com/AmadeusBio-ai/Molecular_Animation/blob/14bf9e49026446aa850ca190d4bf5c69a3f2b43a/LICENSE) and [NOTICE](../../third_party_notices/AmadeusBio_NOTICE.txt) are retained. The channelrhodopsin example uses PDB 9GO1 and 9GO2. The local morph compares 4AKE and 1AKE, the hinge and cycle use 4AKE, and the F03 display uses the MDAnalysis data above. Retain the notice and source credits with redistributed examples. |
| ProteinMotion tests | The [pinned MIT license](../../third_party_notices/ProteinMotion_LICENSE.txt) covers the original software. Its [third-party register](https://github.com/pdpppd/proteinmotion/blob/171dc5eab41a9e42fa8d63ef4d54272e67415387/THIRD_PARTY.md) identifies separate data and font terms. The local hinge and cycle use 4AKE and 1UBQ respectively, and F03 uses the MDAnalysis data above. Retain their source credits. No upstream application or font files are bundled. |
| ProteinBlender | The [pinned extension manifest](https://github.com/Animation-Lab/ProteinBlender/blob/2aa7acbd674d449827f117864ed494fbcb7521a6/proteinblender/blender_manifest.toml) and [README](https://github.com/Animation-Lab/ProteinBlender/blob/2aa7acbd674d449827f117864ed494fbcb7521a6/README.md#license) declare GPL-3.0-or-later. The extension is excluded. Review its included assets and notices before redistributing software. |
| ChimeraX and other software | ChimeraX has [separate noncommercial terms](https://github.com/RBVI/ChimeraX/blob/develop/License.md). Installed applications, extension archives and environments are excluded. Review the applicable terms for any additional material before a new distribution. |

These source checks cover the locally generated examples and their identified inputs. Review any other third-party assets individually before including them in a new distribution.
