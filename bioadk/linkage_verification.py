"""Compare the original and revised myosin V display clearance."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from .shot_validation import mechanism_screens, moved
from .worker import atomic_json, sha256_file


def measure(path):
    spec = json.loads(Path(path).read_text(encoding="utf-8"))
    if spec["id"] != "myosin-v":
        raise ValueError("expected a myosin V scene")
    objects = {o["id"]: o for o in spec["objects"]}
    distances = []
    for frame in range(spec["frame_start"], spec["frame_end"] + 1):
        lead = moved(objects["lead_motor"],spec["controllers"],frame)
        trail = moved(objects["trail_motor"],spec["controllers"],frame)
        distances.append(float(cKDTree(lead).query(trail)[0].min()))
    index = int(np.argmin(distances))
    result = {"scene_spec_sha256":sha256_file(path),"minimum_distance_angstrom":distances[index],
              "minimum_frame":spec["frame_start"]+index,"threshold_angstrom":20.,
              "head_clearance_passed":distances[index]>=20.}
    if "dimer_linkage" in objects:
        result["linkage"] = mechanism_screens(spec,objects,spec["controllers"])["dimer_linkage"]
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("original","corrected","output"):
        parser.add_argument("--"+name,required=True)
    args = parser.parse_args(argv)
    original, corrected = measure(args.original), measure(args.corrected)
    passed = (not original["head_clearance_passed"] and corrected["head_clearance_passed"]
              and corrected.get("linkage",{}).get("passed",False))
    atomic_json(args.output,{"schema_version":1,"passed":passed,"original":original,"corrected":corrected,
        "limit":"Sampled display traces and schematic linkage; not an atomic clash analysis."})
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
