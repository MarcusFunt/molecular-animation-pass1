# Myosin V swing and linkage

The original swing placed the displayed motor traces within 0.42 Å of each other at frame 49. The revised lateral swing raises the minimum sampled trace distance to 52.89 Å across 144 frames. The screen requires at least 20 Å. This is a coarse display test; it does not establish atomic clearance.

The two motor tips anchor a schematic Y linkage. Its arms are 200 Å each and its shared tail is 70 Å. The [scientific check](../../deliverables/pass2/myosin-v/scientific-checks.json) measures anchor error, arm length, junction continuity and distance from the actin trace at every frame. The minimum sampled linkage distance from actin is 71.69 Å. These lengths and the junction path are display choices, not a reconstruction of the coiled coil.

The camera follows the head midpoint with a smaller contribution from steady track travel. This keeps both heads and the linkage in view. The [scientific and visual production reviews](../../deliverables/pass2/myosin-v/) record the remaining limits.

The [comparison report](../../manifests/pass2-myosin-clearance.json) can be reproduced with:

    python -m bioadk.linkage_verification --original deliverables/pass2/previous/myosin-v-v1/scene-spec.json --corrected deliverables/pass2/myosin-v/scene-spec.json --output pass2_outputs/myosin-clearance.json
