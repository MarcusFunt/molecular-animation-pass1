"""Screen prepared scene geometry and controller motion in scientific Python."""

import argparse
import json
import math
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from .motion import evaluate_controller, validate_controller
from .worker import atomic_json, sha256_file


def rotation_xyz(degrees):
    x,y,z = np.radians(degrees)
    cx,cy,cz,sx,sy,sz = math.cos(x),math.cos(y),math.cos(z),math.sin(x),math.sin(y),math.sin(z)
    return (np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]]) @
            np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]]) @
            np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]])).T


def moved(item, controllers, frame):
    coords = np.asarray(item["coordinates_angstrom"],dtype=float)
    if item["controller_id"] is None:
        return coords
    change = evaluate_controller(controllers[item["controller_id"]],frame)["transforms"][item["component"]]
    pivot = np.asarray(item["pivot_angstrom"])
    return (coords-pivot) @ rotation_xyz(change["rotation_degrees"]) + pivot + change["translation_angstrom"]


def mechanism_screens(spec, objects, controllers):
    """Check declared roles and controller relationships in the display frame."""
    checks = {}
    def check(name, passed, **details):
        checks[name] = {"passed":bool(passed), **details}
    def chains(name):
        return set(objects[name]["label_asym_id"].split(","))
    def delta(ctrl, component, field="translation_angstrom"):
        c = controllers[ctrl]
        a = evaluate_controller(c,c["frame_start"])["transforms"][component][field]
        b = evaluate_controller(c,c["frame_end"])["transforms"][component][field]
        return np.asarray(b)-a
    for name,c in controllers.items():
        if c["cycles"] > 1:
            seams = []
            for n in range(1,c["cycles"]):
                last = c["frame_start"]+n*c["cycle_frames"]-1
                a,b = (evaluate_controller(c,f)["transforms"] for f in (last,last+1))
                seams.extend(float(np.linalg.norm(np.asarray(a[k][field])-b[k][field]))
                    for k in a for field in ("translation_angstrom","rotation_degrees"))
            check(name+"_seam",max(seams,default=0)<=1e-6,
                  max_transform_difference=max(seams,default=0),tolerance=1e-6)
    if spec["id"] == "myosin-v":
        linkage = objects.get("dimer_linkage", {})
        states = {s["frame"]: np.asarray(s["coordinates_angstrom"], dtype=float)
                  for s in linkage.get("states", [])}
        frames = range(spec["frame_start"], spec["frame_end"]+1)
        if set(states) != set(frames) or any(p.shape != (18,3) for p in states.values()):
            check("dimer_linkage", False, issue="missing or invalid linkage states")
        else:
            track = cKDTree(objects["actin_track"]["coordinates_angstrom"])
            head_clearance, track_clearance, anchor_error, length_error, joint_error = [],[],[],[],[]
            for frame in frames:
                lead = moved(objects["lead_motor"],controllers,frame)
                trail = moved(objects["trail_motor"],controllers,frame)
                points = states[frame]
                head_clearance.append(float(cKDTree(lead).query(trail)[0].min()))
                track_clearance.append(float(track.query(points)[0].min()))
                anchor_error.extend((float(np.linalg.norm(points[0]-lead[-1])),
                                     float(np.linalg.norm(points[7]-trail[-1]))))
                for branch, length in ((points[:7],200.),(points[7:14],200.),(points[14:],70.)):
                    length_error.append(abs(float(np.linalg.norm(np.diff(branch,axis=0),axis=1).sum())-length))
                joint_error.extend((float(np.linalg.norm(points[6]-points[13])),
                                    float(np.linalg.norm(points[6]-points[14]))))
            check("head_clearance",min(head_clearance)>=20.,
                  minimum_display_trace_distance_angstrom=min(head_clearance),threshold_angstrom=20.)
            check("dimer_linkage",max(anchor_error+length_error+joint_error)<1e-5 and min(track_clearance)>=12.,
                  maximum_anchor_error_angstrom=max(anchor_error),maximum_length_error_angstrom=max(length_error),
                  maximum_joint_error_angstrom=max(joint_error),minimum_track_distance_angstrom=min(track_clearance),
                  track_threshold_angstrom=12.,evidence="illustrative constant length linkage")
    elif spec["id"] == "atp-synthase":
        rotor = {"D","E","F","G","H","I","J","K","L","M","Y"}
        check("rotor_stator_roles",chains("rotor")==rotor and not chains("stator")&rotor
              and objects["rotor"]["controller_id"]=="rotation" and objects["stator"]["controller_id"] is None,
              expected_rotor=sorted(rotor),actual_rotor=sorted(chains("rotor")))
        angle = delta("rotation","rotor","rotation_degrees")
        check("rotor_rotation",abs(angle[2]-360)<1e-6 and np.linalg.norm(angle[:2])<1e-6,
              degrees=angle.tolist())
        proton = delta("protons","ion")
        check("proton_direction",proton[2]>0 and np.linalg.norm(proton[:2])<1e-6,
              displacement_angstrom=proton.tolist())
    elif spec["id"] == "transcription":
        check("strand_roles",chains("template_dna")=={"A"} and chains("non_template_dna")=={"B"}
              and chains("rna")=={"C"})
        coords = np.asarray(objects["template_dna"]["coordinates_angstrom"])
        travel = delta("elongation","dna")
        projection = float(np.dot(coords[-1]-coords[0],travel))
        check("template_travel",projection>0,axis_dot_displacement=projection)
    elif spec["id"] == "translation":
        expected = {"fmet":"KA","pro":"D","mrna":"JA"}
        check("pre_site_identities",all(chains(k)=={v} for k,v in expected.items()),expected=expected)
        shifts = {k:float(np.linalg.norm(delta("translocate",k))) for k in expected}
        check("translocation",all(v>3 for v in shifts.values()),shift_angstrom=shifts)
    elif spec["id"] == "mitochondria":
        out,inside = delta("flow","out"),delta("flow","in")
        check("opposed_proton_paths",out[2]<0 and inside[2]>0,
              pump_displacement_angstrom=out.tolist(),return_displacement_angstrom=inside.tolist())
        check("membrane_context",any(x.get("role")=="schematic membrane" for x in spec["context"]))
        context = {item["id"]:item for item in spec["context"]}
        front_y = min((p[1] for obj in objects.values() for p in obj["coordinates_angstrom"]),default=0)
        guides = {}
        for name,component,displacement in (("pump_0","out",out),("pump_1","out",out),
                                            ("pump_2","out",out),("return","in",inside)):
            marker,shaft = context.get(name+"_marker",{}),context.get(name+"_shaft",{})
            start = marker.get("position_angstrom",[])
            line = shaft.get("coordinates_angstrom",[])
            guides[name] = bool(len(start)==3 and len(line)==2
                and marker.get("controller_id")=="flow" and marker.get("component")==component
                and start[1] < front_y-5 and np.allclose(line[0],start)
                and np.allclose(line[1],np.asarray(start)+displacement))
        check("visible_flow_guides",all(guides.values()),guides=guides,
              front_structure_y_angstrom=front_y,minimum_foreground_offset_angstrom=5)
    return checks


def validate_scene(path):
    spec = json.loads(Path(path).read_text(encoding="utf-8"))
    controllers = {k:validate_controller(v) for k,v in spec["controllers"].items()}
    sources = {s["id"]:s["sha256"] for s in spec["sources"]}
    objects, issues, warnings = {},[],[]
    for obj in spec["objects"]:
        name,coords = obj["id"],np.asarray(obj["coordinates_angstrom"],dtype=float)
        if name in objects or coords.ndim != 2 or coords.shape[1:] != (3,) or not np.isfinite(coords).all():
            issues.append("invalid or duplicate geometry: "+name)
            continue
        objects[name] = obj
        if sources.get(obj["source_id"]) != obj["source_sha256"]:
            issues.append("source hash mismatch: "+name)
        for segment in obj["segments"]:
            if len(segment)<2 or any(type(i) is not int or not 0 <= i < len(coords) for i in segment):
                issues.append("invalid segment: "+name)
        if obj["controller_id"] is not None:
            ctrl = controllers.get(obj["controller_id"])
            if not ctrl or obj["component"] not in ctrl["cycle_displacement"]:
                issues.append("invalid controller reference: "+name)
        states = obj["states"]
        if states:
            frames = [s["frame"] for s in states]
            if frames != sorted(set(frames)) or any(np.asarray(s["coordinates_angstrom"]).shape != coords.shape
                                                    for s in states):
                issues.append("invalid mapped states: "+name)
    contacts = {}
    pair_names = {"myosin-v":[("lead_motor","actin_track"),("trail_motor","actin_track")],
                  "myosin-ii":[("motor_core","actin")]}
    for a,b in pair_names.get(spec["id"],[]):
        track = cKDTree(moved(objects[b],controllers,spec["frame_start"]))
        rows = []
        for frame in range(spec["frame_start"],spec["frame_end"]+1):
            item = objects[a]
            state = evaluate_controller(controllers[item["controller_id"]],frame)["transforms"][item["component"]]
            distance = float(track.query(moved(item,controllers,frame),k=1)[0].min())
            if state["contact"]:
                rows.append(distance)
        contacts[a] = {"bound_frames":len(rows),"minimum_display_trace_distance_angstrom":min(rows) if rows else None,
            "maximum_display_trace_distance_angstrom":max(rows) if rows else None,
            "screen_threshold_angstrom":18,"screen_passed":bool(rows) and max(rows)<=18}
        if rows and max(rows)>18:
            warnings.append(a+": declared binding exceeds coarse display proximity screen")
    mechanisms = mechanism_screens(spec,objects,controllers) if not issues else {}
    issues.extend("mechanism screen failed: "+name for name,row in mechanisms.items() if not row["passed"])
    issues.extend("contact screen failed: "+name for name,row in contacts.items() if not row["screen_passed"])
    return {"schema_version":1,"shot_id":spec["id"],"scene_spec_sha256":sha256_file(path),
        "passed":not issues,"issues":issues,"warnings":warnings,"contact_screens":contacts,
        "mechanism_screens":mechanisms,
        "object_count":len(objects),"controller_count":len(controllers),
        "limits":["Distances use smoothed backbone display traces, not atomic contacts or force fields.",
                  "Passing structural checks does not establish a biological mechanism."]}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--spec",required=True)
    p.add_argument("--output",required=True)
    a = p.parse_args(argv)
    result = validate_scene(a.spec)
    atomic_json(a.output,result)
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
