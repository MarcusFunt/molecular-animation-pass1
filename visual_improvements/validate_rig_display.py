"""Compare extracted display boundary distances against independent evaluated rig checks."""
import argparse
import json
from pathlib import Path
import numpy as np

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--display", type=Path, required=True)
p.add_argument("--controls", type=Path, required=True)
p.add_argument("--output", type=Path, required=True)
a = p.parse_args()
data = json.loads(a.display.read_text(encoding="utf-8-sig"))
ref = json.loads(a.controls.read_text(encoding="utf-8-sig"))
q = np.asarray(data["xyz"])
ids = data["residue"]
assert q.shape == (47, 214, 3) and np.isfinite(q).all()
assert data["source_frame_map"] == [1 + f/2 for f in range(47)]
errors = []
for sample in ref["linker_CA_distances_A"]:
    frame = sample["frame"]
    for left, right in ((29, 30), (59, 60)):
        actual = np.linalg.norm(q[(frame-1)*2, ids.index(left)] - q[(frame-1)*2, ids.index(right)])
        errors.append(abs(float(actual) - sample[f"CA_{left}_{right}"]))
maximum = max(errors)
assert maximum < 0.0001, maximum
result = {"status": "passed", "integer_frames_checked": 24, "boundary_measurements": len(errors),
          "max_distance_error_A": maximum, "tolerance_A": 0.0001,
          "limits": "Boundary agreement checks extraction fidelity. The rig has unconstrained linkers."}
a.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print("RIG_DISPLAY_VALIDATION", json.dumps(result))
