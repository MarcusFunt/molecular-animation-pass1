"""Exercise dependency identities with camera and chain changes on real shots."""

import argparse
import json
from pathlib import Path

from .contracts import stage_identities
from .production import SHOT_IDS
from .worker import atomic_json, sha256_file


def identities(spec, profile):
    assets = {s["id"]:s["sha256"] for s in spec["sources"]}
    # Keep structural mapping and motion distinct from presentation settings.
    mapping = [{k:v for k,v in obj.items() if k not in {"color","radius_angstrom"}}
               for obj in spec["objects"]]
    camera = {k:spec.get(k) for k in ("camera_direction","camera_follow","resolution","background",
                                     "title","subtitle","display_note","annotations")}
    camera["appearance"] = [(obj.get("color"),obj.get("radius_angstrom")) for obj in spec["objects"]]
    return stage_identities(asset_hashes=assets,selected_assets=sorted(assets),mapping=mapping,
        preparation={"context":spec["context"],"scale":spec["angstrom_to_scene_units"]},
        motion={k:spec[k] for k in ("controllers","frame_start","frame_end","fps","claims")},
        camera=camera,render=profile,tools={"blender":"5.2.4","renderer":"cycles-optix"})


def check(root, profile):
    rows = {}
    for shot in SHOT_IDS:
        path = Path(root)/shot/"scene-spec.json"
        spec = json.loads(path.read_text(encoding="utf-8"))
        baseline = identities(spec,profile)
        camera = dict(spec,camera_direction=[spec["camera_direction"][0]+0.01,*spec["camera_direction"][1:]])
        objects = list(spec["objects"])
        objects[0] = dict(objects[0],label_asym_id=objects[0]["label_asym_id"]+":negative-control")
        mapping = dict(spec,objects=objects)
        camera_ids,mapping_ids = identities(camera,profile),identities(mapping,profile)
        checks = {"camera_preserves_science":all(baseline[k]==camera_ids[k] for k in
                  ("source","prepared","motion","scientific_review")),
                  "camera_invalidates_visual":all(baseline[k]!=camera_ids[k] for k in
                  ("scene","render","visual_review")),
                  "mapping_preserves_source":baseline["source"]==mapping_ids["source"],
                  "mapping_invalidates_dependents":all(baseline[k]!=mapping_ids[k] for k in
                  ("prepared","motion","scene","render","scientific_review","visual_review"))}
        rows[shot] = {"scene_spec_sha256":sha256_file(path),"baseline":baseline,
                      "camera_variant":camera_ids,"mapping_variant":mapping_ids,"checks":checks}
    return {"schema_version":1,"passed":all(all(r["checks"].values()) for r in rows.values()),"shots":rows,
            "scope":"Logical dependency identities using real shot data and deliberate changes; no scene is modified."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",default="deliverables/pass2")
    parser.add_argument("--output",required=True)
    args = parser.parse_args(argv)
    profiles = json.loads((Path(__file__).resolve().parents[1]/"manifests/pass2-render-profiles.json")
                          .read_text(encoding="utf-8"))
    result = check(args.root,profiles["profiles"]["candidate"])
    atomic_json(args.output,result)
    if not result["passed"]:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
