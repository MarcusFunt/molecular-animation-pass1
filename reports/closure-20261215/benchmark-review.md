# Renderer benchmark review

Measurements come from the final matched-source catalogue. Timings are wall-clock render times per frame. GPU memory is sampled system-wide every 0.5 seconds and includes other applications. Blender working set is reported separately.

| Scene | Engine | Resolution | Frames | First | Warm median |
|---|---|---:|---:|---:|---:|
| 1UBQ cartoon, camera orbit | BLENDER_WORKBENCH | 640 × 360 | 48 | 0.726 s | 0.039 s |
| 1UBQ cartoon, camera orbit | BLENDER_EEVEE | 960 × 540 | 48 | 0.343 s | 0.177 s |
| 1UBQ cartoon, camera orbit | CYCLES | 1920 × 1080 | 3 | 5.004 s | 4.843 s |
| 8H9T biological assembly 1, cartoon camera orbit | BLENDER_WORKBENCH | 640 × 360 | 3 | 0.744 s | 0.070 s |
| 8H9T biological assembly 1, cartoon camera orbit | BLENDER_EEVEE | 960 × 540 | 3 | 0.291 s | 0.223 s |
| 8H9T biological assembly 1, cartoon camera orbit | CYCLES | 1920 × 1080 | 3 | 5.283 s | 5.387 s |
| 1UBQ cartoon, camera orbit | CYCLES | 1920 × 1080 | 24 | 4.723 s | 4.880 s |

The 24-frame production segment used Cycles, OptiX, denoising, 128 samples and half-float RGB EXR. Its sampled system-wide GPU peak was 11400 MiB. Blender's peak working set was 2967 MiB.
The larger 8H9T scene reached 11499 MiB system-wide GPU usage and 3491 MiB Blender working set. Its three-frame measurements are a limited complexity check.

The engines use different resolutions and settings. The numbers describe operational profiles. They do not measure equal-quality performance. Warm medians exclude the first frame. Future shots require a new benchmark with their own geometry, lighting, samples and memory headroom.

The tested preview choices are Workbench for rapid geometry review and EEVEE for material and lighting review. Cycles with OptiX is the quality-first production candidate. See the JSON records for per-frame times and exact settings.
