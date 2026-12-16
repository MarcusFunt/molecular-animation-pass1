# Chignolin continuity

The [delivered continuity report](../../deliverables/pass2/folding/display-continuity.json) records the current result. The source interval covers frames 0 to 119, or 0 to 11900 ps. The full 151 source samples and unscaled [analysis plot](../../deliverables/pass2/folding/analysis.png) are retained.

The reference aligned source has a maximum adjacent C-alpha displacement of 7.265 Å. Sparse linear interpolation distorted neighboring distances, so the display now retains every selected sample and inserts poses by interpolating C-alpha lengths, angles and wrapped torsions, followed by rigid alignment.

`prepared.json` and `analysis.json` describe the full source interval. Their original full interval display notes refer to that source analysis. The delivered animation uses `display-prepared.json` and the selected interval described here.

The 240 display frames have a maximum adjacent displacement of 3.764 Å against a 4 Å threshold. The nearest nonlocal C-alpha pair is 4.381 Å against a 3 Å threshold. Neighbor distances span 3.655 to 4.035 Å. The display has no continuity warnings.

The source endpoints change from 8.35 to 1.81 Å RMSD and from 0 to 0.833 native-contact fraction. Native contacts use reference C-alpha pairs within 8 Å and sequence separation of at least three. Inserted poses and their times are estimates for display. A C-alpha screen cannot establish atomistic validity or a general folding rate.

The earlier [investigation](folding-continuity-investigation.json) is historical. Scientific and visual decisions are recorded separately in the [folding package](../../deliverables/pass2/folding/).

The [reproduction report](../../manifests/pass2-folding-reproducibility.json) verifies the display and continuity results against the retained source. Recompute it with the science environment:

    & $BioScience -m bioadk.folding_reproducibility --folder deliverables/pass2/folding --output pass2_outputs/folding-repro.json
