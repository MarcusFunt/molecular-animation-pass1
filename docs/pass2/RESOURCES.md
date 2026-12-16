# Render resources

The versioned [profiles](../../manifests/pass2-render-profiles.json) define Workbench inspection, EEVEE visual review, a 1080p 32 sample Cycles candidate and a 1080p 128 sample target. Cycles uses OptiX when requested; CPU must be explicitly selected. Masters are half float linear EXR and the review display uses AgX. Videos preserve the display sRGB transfer with BT.709 primaries and matrix, limited range YUV 4:2:0.

Each render checks estimated output size, free disk and GPU headroom before starting. The caller can set maximum output GiB, minimum free disk and VRAM, and timeout. BIOADK_THREADS sets the Blender thread count from 1 to 64. Frame checkpoints verify PNG structure and hashes and EXR signatures and hashes. Interrupted work can resume after the stale lock procedure in the runbook.

During a guarded render the worker checks disk, job output size, available RAM and GPU headroom every 15 seconds. The default runtime reserves are 512 MiB RAM and 128 MiB GPU memory; use `--min-free-ram-mib` and `--min-runtime-vram-mib` to change them. A breach stops the owned Blender worker and preserves completed frames. GPU measurements cover the whole workstation. Unknown RAM telemetry is recorded as unavailable; missing OptiX telemetry stops the job.

Target benchmarks render a still and three consecutive frames. Each shot's benchmark records cold and warm times, sampled process working set, selected device, estimated storage and system wide GPU memory. GPU readings include other applications. The 32 sample 1080p myosin II comparison against 128 samples measured mean absolute RGB error 0.378/255 and PSNR 42.7 dB on the sampled image. Quality can vary by frame.

The [dense benchmark](../../manifests/pass2-dense-benchmark.json) uses six linked copies of the illustrative mitochondrial context. It measures resource cost and does not establish a biological packing density. The minimal scene has its own shot benchmark.

The [quality comparison](../../manifests/pass2-quality-comparison.json) and each shot’s `target-benchmark.json` retain the measured evidence, including the folding benchmark.
