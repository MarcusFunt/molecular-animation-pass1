"""Render a saved independent Pass 1 scene, retaining per-frame timings."""
import json
import sys
import time
from pathlib import Path
import bpy

scene_path, output_path, mode = sys.argv[sys.argv.index("--")+1:]
out = Path(output_path)
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=scene_path)
scene = bpy.context.scene
frames = [1] if mode == "smoke" else list(range(scene.frame_start, scene.frame_end+1))
times = []
for frame in frames:
    scene.frame_set(frame)
    scene.render.filepath = str(out / f"frame_{frame:04d}.png")
    start = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    times.append(time.perf_counter()-start)
report = {"scene":scene_path,"engine":scene.render.engine,"frames":frames,
          "resolution":[scene.render.resolution_x, scene.render.resolution_y],
          "fps":scene.render.fps,"times_s":times,
          "samples":scene.eevee.taa_render_samples}
(out / f"render-{mode}.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print("RENDER_DONE", mode, len(frames), flush=True)
