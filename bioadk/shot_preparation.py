"""Prepare the six structural review shots from verified, local PDB files.

Run in the scientific Python environment.  The transforms here are display
models; the source coordinates and the assumptions are recorded separately.
"""

import argparse
import json
import math
from pathlib import Path

import numpy as np

from .mmcif import prepare_mmcif
from .pdb_ids import normalize_pdb_id
from .rcsb import RCSBClient
from .structure_mapping import align_trace, sequence_pairs
from .worker import atomic_json


CATALOG = {
    "va_rigor": ("7PLT", "1"), "va_post": ("7PMD", "1"),
    "actin": ("6C1D", "1"), "cardiac": ("8EFH", "1"),
    "cardiac_pre": ("9I8P", None), "atp": ("8H9T", "1"),
    "pol": ("1Y77", "1"), "rib_pre": ("7ST6", "1"),
    "rib_post": ("7ST2", "1"), "resp": ("5GUP", "1"),
}
SHOT_SOURCES = {
    "myosin-v": ("va_rigor", "va_post", "actin"),
    "myosin-ii": ("cardiac", "cardiac_pre"),
    "atp-synthase": ("atp",),
    "transcription": ("pol",),
    "translation": ("rib_pre", "rib_post"),
    "mitochondria": ("resp", "atp"),
}
COLORS = {
    "track": (0.10, 0.61, 0.59), "motor": (0.92, 0.40, 0.13),
    "second": (0.32, 0.57, 0.95), "lever": (0.98, 0.68, 0.20),
    "stator": (0.27, 0.55, 0.72), "rotor": (0.98, 0.48, 0.15),
    "dna": (0.18, 0.70, 0.63), "rna": (0.96, 0.46, 0.19),
    "large": (0.27, 0.51, 0.68), "small": (0.21, 0.67, 0.62),
    "protein": (0.38, 0.48, 0.62), "gold": (0.98, 0.72, 0.28),
}
ZERO = [0.0, 0.0, 0.0]
IDENTITY = (np.eye(3), np.zeros(3))


def points(chain):
    return np.asarray([r["coordinate_angstrom"] for r in chain["residues"]], dtype=float)


def fitted(fit):
    return np.asarray(fit["rotation_row_vector"]), np.asarray(fit["translation_angstrom"])


def apply(x, transform):
    return np.asarray(x) @ transform[0] + transform[1]


def basis(normal, direction=None):
    z = np.asarray(normal, dtype=float)
    z /= np.linalg.norm(z)
    x = np.asarray(direction if direction is not None else [1, 0, 0], dtype=float)
    x = x - z * np.dot(x, z)
    if np.linalg.norm(x) < 1e-6:
        x = np.array([0., 1., 0.]) - z * z[1]
    x /= np.linalg.norm(x)
    return np.column_stack((x, np.cross(z, x), z))


def transform_chain(chain, transform):
    return {**chain, "residues": [{**r, "coordinate_angstrom": p.tolist()}
            for r, p in zip(chain["residues"], apply(points(chain), transform))]}


def source(client, key):
    accession, assembly = CATALOG[key]
    record = client.fetch(accession, assembly=assembly, offline=True)
    lock = json.loads((Path(__file__).resolve().parents[1]/"manifests"/"pass2-pdb-lock.json").read_text(encoding="utf-8"))
    if normalize_pdb_id(record["accession"]).canonical != normalize_pdb_id(lock[key]["accession"]).canonical:
        raise ValueError(f"{accession} does not match the pinned Pass 2 source identity")
    if record["sha256"] != lock[key]["sha256"]:
        raise ValueError(f"{accession} does not match the pinned Pass 2 source hash")
    data = prepare_mmcif(record["path"], accession=accession, assembly=assembly)
    return {"record": record, "chains": data["chains"],"metadata":data["metadata"]}


def trace(src, chains, *, name, role, color, transform=IDENTITY, stride=3, radius=1.5,
          controller=None, component=None, pivot=None, evidence="experimental structure"):
    """Make one editable trace with separate segments for observed chain gaps."""
    coords, segments, authors = [], [], []
    for chain_id in chains:
        chain = src["chains"][chain_id]
        authors.append(chain["author_asym_id"])
        xyz = apply(points(chain), transform)
        residues = chain["residues"]
        nucleotide = "nucleotide" in chain["polymer_type"]
        max_gap = 9.5 if nucleotide else 4.8
        runs, run = [], []
        for i, residue in enumerate(residues):
            if run and (int(residue["label_seq_id"]) != int(residues[i-1]["label_seq_id"]) + 1
                        or np.linalg.norm(xyz[i] - xyz[i-1]) > max_gap):
                runs.append(run)
                run = []
            run.append(i)
        if run:
            runs.append(run)
        for run in runs:
            if len(run) < 2:
                continue
            # Smooth the display centerline before sampling. Source coordinates
            # remain in the preparation input and are used for all fits.
            raw = xyz[run]
            smooth = raw.copy()
            for j in range(1,len(raw)-1):
                lo,hi = max(0,j-2),min(len(raw),j+3)
                weights = np.array([3-abs(k-j) for k in range(lo,hi)],dtype=float)
                smooth[j] = np.average(raw[lo:hi],axis=0,weights=weights)
            step = min(stride, 3 if nucleotide else 4)
            sample = list(range(0,len(run),step))
            if sample[-1] != len(run)-1:
                sample.append(len(run)-1)
            control = smooth[sample]
            display = []
            for j in range(len(control)-1):
                p0,p1,p2,p3 = control[max(0,j-1)],control[j],control[j+1],control[min(len(control)-1,j+2)]
                for t in (0.,1/3,2/3):
                    display.append(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t
                                       +(-p0+3*p1-3*p2+p3)*t*t*t))
            display.append(control[-1])
            segment = []
            for p in display:
                segment.append(len(coords))
                coords.append(p.tolist())
            segments.append(segment)
    if not segments:
        raise ValueError(f"{name} has no connected backbone segments")
    record = src["record"]
    return {"id": name, "source_id": "pdb:" + record["accession"],
        "source_sha256": record["sha256"], "label_asym_id": ",".join(chains),
        "author_asym_id": ",".join(authors), "entity": role, "role": role,
        "color": list(COLORS.get(color, color)), "coordinates_angstrom": coords,
        "segments": segments, "radius_angstrom": radius, "states": [],
        "controller_id": controller, "component": component,
        "pivot_angstrom": list(pivot) if pivot is not None else ZERO[:],
        "evidence": evidence + "; smoothed display centerline"}


def transform(t=ZERO, r=ZERO):
    return {"translation_angstrom": list(map(float, t)), "rotation_degrees": list(map(float, r))}


def controller(name, period, cycles, keys, shifts, reference, evidence="illustrative"):
    """Keys contain fraction, component transforms, and contacts for the next phase."""
    phases = []
    for left, right in zip(keys, keys[1:]):
        phases.append({"name": left[3], "start_fraction": left[0], "end_fraction": right[0],
            "components": {c: {"from": left[1][c], "to": right[1][c]} for c in shifts},
            "contacts": left[2]})
    return {"schema_version": 1, "id": name, "frame_start": 1, "frame_end": period * cycles,
        "cycle_frames": period, "cycles": cycles, "evidence": evidence,
        "reference_frame": reference, "phases": phases, "cycle_displacement": shifts}


def scene(shot_id, title, subtitle, note, sources, frames=144, direction=(0.25, -0.85, 0.48)):
    return {"schema_version": 1, "id": shot_id, "title": title, "subtitle": subtitle,
        "display_note": note, "frame_start": 1, "frame_end": frames, "fps": 24,
        "angstrom_to_scene_units": 0.1, "background": [0.012, 0.020, 0.035],
        "camera_direction": list(direction), "resolution": [640, 360], "camera_follow": None,
        "objects": [], "context": [], "controllers": {}, "annotations": [],
        "sources": [{"id": "pdb:" + s["record"]["accession"], "sha256": s["record"]["sha256"],
                     "assembly": s["record"]["assembly"], "url": s["record"]["url"]}
                    for s in sources.values()],
        "claims": []}


def label(text, x, y, color="gold", size=0.024):
    return {"text": text, "x": x, "y": y, "size": size, "color": list(COLORS[color])}


def cutaway(item, focus, camera_direction, radius):
    """Remove foreground display traces in a cylindrical view window."""
    xyz = np.asarray(item["coordinates_angstrom"])
    direction = np.asarray(camera_direction,dtype=float)
    direction /= np.linalg.norm(direction)
    rel = xyz-np.asarray(focus)
    depth = rel @ direction
    lateral = np.linalg.norm(rel-depth[:,None]*direction,axis=1)
    keep = ~((depth > 0) & (lateral < radius))
    coords,segments = [],[]
    for segment in item["segments"]:
        run = []
        for i in segment+[None]:
            if i is not None and keep[i]:
                run.append(i)
            else:
                if len(run)>1:
                    segments.append(list(range(len(coords),len(coords)+len(run))))
                    coords.extend(xyz[run].tolist())
                run = []
    if not segments:
        raise ValueError("cutaway removed the entire context")
    item.update(coordinates_angstrom=coords,segments=segments,
                evidence=item["evidence"]+"; foreground cutaway")


def add_membrane(spec, xmin, xmax, ymin, ymax, z=0, step=24):
    """Schematic membrane boundaries; no lipid molecules are asserted."""
    for side in (-1, 1):
        zz = z + side * 13
        for y in np.arange(ymin, ymax + 0.01, step):
            spec["context"].append({"kind": "polyline", "id": f"membrane_{side}_{y:.0f}",
                "coordinates_angstrom": [[xmin, float(y), zz], [xmax, float(y), zz]],
                "radius_angstrom": 0.7, "color": [0.10, 0.24, 0.31], "role": "schematic membrane"})
        for x in np.arange(xmin, xmax + 0.01, step):
            spec["context"].append({"kind": "polyline", "id": f"membrane_cross_{side}_{x:.0f}",
                "coordinates_angstrom": [[float(x), ymin, zz], [float(x), ymax, zz]],
                "radius_angstrom": 0.7, "color": [0.10, 0.24, 0.31], "role": "schematic membrane"})


def sphere(spec, name, pos, radius, color, component=None, pivot=None, controller_id=None):
    item = {"kind": "sphere", "id": name, "position_angstrom": list(map(float, pos)),
            "radius_angstrom": radius, "color": list(COLORS.get(color, color)), "role": "illustrative marker"}
    if component is not None:
        item.update(controller_id=controller_id, component=component, pivot_angstrom=list(map(float, pivot)))
    spec["context"].append(item)


def dimer_linkage(spec, arm_length=200., tail_length=70.):
    """Model a constant length Y linkage between the two displayed motor tips.

    The unresolved coiled coil is illustrative. Its junction lies on the +Z
    side of the tip axis, away from the actin track.
    """
    from .shot_validation import moved
    objects = {o["id"]: o for o in spec["objects"]}
    lead, trail = objects["lead_motor"], objects["trail_motor"]
    states = []
    for frame in range(spec["frame_start"], spec["frame_end"] + 1):
        a = moved(lead, spec["controllers"], frame)[-1]
        b = moved(trail, spec["controllers"], frame)[-1]
        axis = a-b
        distance = np.linalg.norm(axis)
        if not 0 < distance < 2*arm_length:
            raise ValueError("myosin dimer tips exceed the modeled linkage reach")
        axis /= distance
        normal = np.array([0., 0., 1.]) - axis*axis[2]
        if np.linalg.norm(normal) < .1:
            raise ValueError("myosin dimer linkage direction is undefined")
        normal /= np.linalg.norm(normal)
        joint = (a+b)/2 + normal*math.sqrt(arm_length**2-distance**2/4)
        tail = joint + normal*tail_length
        # Separate segments share the junction and follow the same vertex map.
        coords = np.vstack([np.linspace(a, joint, 7), np.linspace(b, joint, 7),
                            np.linspace(joint, tail, 4)]).tolist()
        states.append({"frame": frame, "coordinates_angstrom": coords})
    return {"id": "dimer_linkage", "source_id": lead["source_id"],
        "source_sha256": lead["source_sha256"], "label_asym_id": lead["label_asym_id"],
        "author_asym_id": lead["author_asym_id"], "entity": "illustrative dimer linkage",
        "role": "illustrative dimer linkage", "color": list(COLORS["lever"]),
        "coordinates_angstrom": states[0]["coordinates_angstrom"],
        "segments": [list(range(0,7)), list(range(7,14)), list(range(14,18))],
        "radius_angstrom": 3., "states": states, "controller_id": None, "component": None,
        "pivot_angstrom": ZERO[:], "evidence": "illustrative linkage anchored to modeled motor tips"}


def myosin_v(s):
    a, rig, post = s["actin"], s["va_rigor"], s["va_post"]
    # Register the actin-bound myosin V against the central actin protomer.
    fit = align_trace(rig["chains"]["B"], a["chains"]["C"])
    rigid = fitted(fit)
    centers = [points(a["chains"][c]).mean(axis=0) for c in "ABCDE"]
    raw_step = align_trace(a["chains"]["C"],a["chains"]["D"])
    sr,st = fitted(raw_step)
    _,_,vh = np.linalg.svd(sr-np.eye(3))
    axis = vh[-1]
    if np.dot(axis,centers[-1]-centers[0]) < 0:
        axis *= -1
    rise = float(st @ axis)
    screw_center = np.linalg.lstsq(np.eye(3)-sr.T,st-rise*axis,rcond=None)[0]
    origin = screw_center + axis*np.dot(centers[2]-screw_center,axis)
    orient = basis(axis, [0, 1, 0])
    orient = orient[:, [2, 0, 1]]
    world = (orient, -origin @ orient)
    rig_world = (rigid[0] @ world[0], rigid[1] @ world[0] + world[1])
    spec = scene("myosin-v", "Myosin V | processive stepping",
        "Two heads coordinate binding on an actin filament",
        "Illustrative two-head gait · structural templates 7PLT / 7PMD", s)
    # Extend the observed actin protomers along the measured filament axis.
    # Repeat the fitted protomer step, including its helical rotation.
    c_world = transform_chain(a["chains"]["C"], world)
    d_world = transform_chain(a["chains"]["D"], world)
    step_fit = align_trace(c_world, d_world)
    sr, st = fitted(step_fit)
    step = np.eye(4)
    step[:3,:3], step[3,:3] = sr, st
    track = None
    for i in range(-24, 76):
        power = np.linalg.matrix_power(step, i)
        shifted = (world[0] @ power[:3,:3], world[1] @ power[:3,:3] + power[3,:3])
        part = trace(a, ["C"], name="actin_track", role="actin track", color="track",
                     transform=shifted, stride=10, radius=1.8)
        if track is None:
            track = part
        else:
            offset = len(track["coordinates_angstrom"])
            track["coordinates_angstrom"].extend(part["coordinates_angstrom"])
            track["segments"].extend([[j+offset for j in seg] for seg in part["segments"]])
    spec["objects"].append(track)
    for name, offset, color in (("lead", 0, "motor"), ("trail", -13, "second")):
        power = np.linalg.matrix_power(step,offset)
        t = (rig_world[0] @ power[:3,:3], rig_world[1] @ power[:3,:3]+power[3,:3])
        spec["objects"].append(trace(rig, ["A"], name=name+"_motor", role=name+" motor head",
            color=color, transform=t, stride=3, radius=2.2, controller="gait", component=name))
        spec["objects"].append(trace(rig, ["D"], name=name+"_light", role=name+" lever light chain",
            color="lever", transform=t, stride=2, radius=2.2, controller="gait", component=name))
    distance = 26*float(st[0])
    twist = math.atan2(float(sr.T[2,1]),float(sr.T[1,1]))
    turn = math.degrees(math.atan2(math.sin(26*twist),math.cos(26*twist)))
    def pose(lead, trail, ly=0, ty=0):
        return {"lead": transform([lead*distance, ly, 0],[lead*turn,0,0]),
                "trail": transform([trail*distance, ty, 0],[trail*turn,0,0])}
    both = {"lead": True, "trail": True}
    keys = [(0, pose(0,0), both, "both_bound"),
        (.10, pose(0,0), {"lead":True,"trail":False}, "trail_release"),
        (.17, pose(0,0,0,120), {"lead":True,"trail":False}, "trail_swing"),
        (.36, pose(0,1,0,120), {"lead":True,"trail":False}, "trail_rebind"),
        (.43, pose(0,1), both, "both_bound_2"),
        (.50, pose(0,1), {"lead":False,"trail":True}, "lead_release"),
        (.57, pose(0,1,120,0), {"lead":False,"trail":True}, "lead_swing"),
        (.78, pose(1,1,120,0), {"lead":False,"trail":True}, "lead_rebind"),
        (.86, pose(1,1), both, "settle"), (1, pose(1,1), both, "end")]
    # Follow the midpoint of the heads while retaining some steady track travel.
    keys = [(f,{**p,"camera":transform([.2*f*distance + .4*(p["lead"]["translation_angstrom"][0]
            + p["trail"]["translation_angstrom"][0]),0,0])},{**c,"camera":False},n) for f,p,c,n in keys]
    spec["controllers"]["gait"] = controller("gait", 72, 2, keys,
        {"lead":[distance,0,0], "trail":[distance,0,0], "camera":[distance,0,0]}, "actin filament screw axis; Å")
    spec["controllers"]["gait"]["cycle_rotation_degrees"] = {"lead":[turn,0,0],
        "trail":[turn,0,0],"camera":ZERO[:]}
    spec["objects"].append(dimer_linkage(spec))
    spec["camera_follow"] = {"controller_id":"gait","component":"camera",
                              "bounds_angstrom":[[-410,-95,-30],[150,200,395]]}
    spec["annotations"] = [label("Actin track", .055, .15, "track"),
                           label("Orange / blue: motor heads", .58, .15, "lever")]
    spec["claims"] = ["Two-head hand-over-hand gait and track polarity are schematic.",
        "7PLT supplies a bound motor and light chain; 7PMD is a post-rigor comparison, not a timed step.",
        "The second head, track extension and constant length Y linkage are illustrative.",
        "Bound endpoints follow the fitted actin screw repeat; the swing path is illustrative."]
    return spec, {"actin_registration": fit, "actin_step_fit":step_fit, "actin_rise_angstrom": rise,
        "cycle_displacement_angstrom":distance,"cycle_rotation_degrees":turn,
        "post_rigor_core_fit": align_trace(post["chains"]["A"], rig["chains"]["A"],
                                           source_limit=600, target_limit=600),
        "limits": spec["claims"]}


def rigid_fit(a, b, pivot=None):
    a, b = np.asarray(a), np.asarray(b)
    if len(a) < 3 or a.shape != b.shape:
        raise ValueError("rigid fit needs at least three matched points")
    ca, cb = (a.mean(axis=0), b.mean(axis=0)) if pivot is None else (pivot, pivot)
    u, _, vh = np.linalg.svd((a-ca).T @ (b-cb))
    fix = np.eye(3)
    fix[2, 2] = np.linalg.det(u @ vh)
    r = u @ fix @ vh
    t = cb - ca @ r
    error = np.sqrt(np.mean(np.sum((a @ r + t - b)**2, axis=1)))
    return r, t, float(error)


def euler_degrees(row_rotation):
    r = row_rotation.T
    y = math.asin(max(-1., min(1., -float(r[2, 0]))))
    if abs(math.cos(y)) > 1e-7:
        x, z = math.atan2(r[2, 1], r[2, 2]), math.atan2(r[1, 0], r[0, 0])
    else:
        x, z = math.atan2(-r[1, 2], r[1, 1]), 0.
    return np.degrees([x, y, z]).tolist()


def subset_chain(chain, indices):
    return {**chain, "sequence": "".join(chain["sequence"][i] for i in indices),
            "residues": [chain["residues"][i] for i in indices]}


def with_chain(src, name, chain):
    return {**src, "chains": {**src["chains"], name: chain}}


def myosin_ii(s):
    cardiac, pre = s["cardiac"], s["cardiac_pre"]
    fit = align_trace(pre["chains"]["A"], cardiac["chains"]["A"], source_limit=600, target_limit=600)
    registered = transform_chain(pre["chains"]["A"], fitted(fit))
    actin = [points(cardiac["chains"][c]).mean(axis=0) for c in "BCDEF"]
    axis = actin[1] - actin[2]
    orient = basis(axis, [0, 1, 0])[:, [2, 0, 1]]
    origin = actin[0]
    world = (orient, -origin @ orient)
    registered = transform_chain(registered, world)
    target = transform_chain(cardiac["chains"]["A"], world)
    split = 640
    pivot = points(registered)[split-1]
    pairs = [(a,b) for a,b in sequence_pairs(registered, target) if a >= split]
    ra, _, rms = rigid_fit([points(registered)[a] for a,b in pairs],
                            [points(target)[b] for a,b in pairs], pivot=pivot)
    angle = euler_degrees(ra)
    spec = scene("myosin-ii", "Cardiac myosin II | power stroke",
        "A motor domain and lever move relative to the actin track",
        "Modeled lever rotation and reset · 9I8P / 8EFH", s, direction=(.2,-.9,.45))
    spec["objects"].append(trace(cardiac, list("BCDEF"), name="actin", role="actin track",
        color="track", transform=world, stride=9, radius=2.0))
    spec["objects"].append(trace(cardiac, ["G","H"], name="tropomyosin", role="regulatory track",
        color="second", transform=world, stride=4, radius=1.6))
    for name, indices, color, component, pivot_point in (
        ("motor_core", list(range(0, split)), "motor", "core", ZERO),
        ("lever", list(range(split-1, len(registered["residues"]))), "lever", "lever", pivot.tolist())):
        temporary = with_chain(pre, "A", subset_chain(registered, indices))
        spec["objects"].append(trace(temporary, ["A"], name=name, role=name, color=color,
            stride=3, radius=2.2, controller="stroke", component=component,
            pivot=pivot_point, evidence="modeled rigid domain"))
    def pose(x, y, rot):
        return {"core":transform([x,y,0]), "lever":transform([x,y,0],rot)}
    both = {"core":True,"lever":True}
    free = {"core":False,"lever":False}
    keys = [(0,pose(0,0,ZERO),both,"bound_pre"),
        (.14,pose(0,0,ZERO),both,"stroke"),
        (.43,pose(25,0,angle),both,"release"),
        (.53,pose(25,0,angle),free,"detach"),
        (.64,pose(25,32,angle),free,"recovery"),
        (.83,pose(0,32,ZERO),free,"rebind"),
        (.96,pose(0,0,ZERO),both,"settle"),(1,pose(0,0,ZERO),both,"end")]
    spec["controllers"]["stroke"] = controller("stroke",144,1,keys,
        {"core":ZERO,"lever":ZERO}, "actin track; rigid core and pivoted lever")
    spec["annotations"] = [label("Actin",.055,.15,"track"),label("Lever",.72,.15,"lever")]
    spec["claims"] = ["The pre-stroke structure is registered to the actin-bound cardiac motor core.",
        "Lever rotation is fitted about a chosen C-alpha pivot; the 25 Å stroke and timing are illustrative.",
        "The chosen split is a display rig; linker strain, nucleotide chemistry and light chains are omitted."]
    return spec, {"core_fit":fit, "lever_fit_rmsd_angstrom":rms, "lever_euler_degrees":angle,
                  "pivot_angstrom":pivot.tolist(), "split_observed_index":split, "limits":spec["claims"]}


def atp_frame(atp):
    ring = [points(atp["chains"][c]).mean(axis=0) for c in ("D","E","F","G","H","I","J","K")]
    center = np.mean(ring, axis=0)
    _, _, vh = np.linalg.svd(np.asarray(ring)-center)
    normal = vh[-1]
    if np.dot(points(atp["chains"]["Y"]).mean(axis=0)-center, normal) < 0:
        normal *= -1
    orient = basis(normal, np.asarray(ring[0])-center)
    return orient, -center @ orient


def atp_synthase(s):
    atp = s["atp"]
    world = atp_frame(atp)
    spec = scene("atp-synthase","ATP synthase | rotary coupling",
        "H+ drives rotation; catalytic sites convert ADP + Pi to ATP",
        "Illustrative rotation, catalysis and proton path · 8H9T structure",s,
        direction=(.28,-.85,.40))
    rotor = ["D","E","F","G","H","I","J","K","L","M","Y"]
    stator = [c for c in atp["chains"] if c not in rotor]
    for name, chains, color, comp in (("rotor",rotor,"rotor","rotor"),("stator",stator,"stator",None)):
        spec["objects"].append(trace(atp,chains,name=name,role=name,color=color,transform=world,
            stride=7,radius=2.0,controller="rotation" if comp else None,component=comp))
    rotor_keys = [(0,{"rotor":transform(r=ZERO)},{"rotor":True},"dwell")]
    for n in range(3):
        start = n / 3
        rotor_keys.append((start+.045,{"rotor":transform(r=[0,0,n*120])},{"rotor":True},"rotate"))
        rotor_keys.append(((n+1)/3,{"rotor":transform(r=[0,0,(n+1)*120])},{"rotor":True},"dwell"))
    spec["controllers"]["rotation"] = controller("rotation",144,1,rotor_keys,{"rotor":ZERO},
        "c-ring axis; matrix side +Z")
    spec["controllers"]["protons"] = controller("protons",144,1,
        [(0,{"ion":transform()},{"ion":False},"inlet"),
         (1,{"ion":transform([0,0,55])},{"ion":False},"outlet")],
        {"ion":ZERO},"schematic proton passage along membrane normal")
    add_membrane(spec,-95,95,-85,85,step=24)
    for i,(x,y) in enumerate(((30,0),(-25,20),(0,-30))):
        sphere(spec,f"proton_{i}",[x,y,-28],3.2,"gold","ion",[x,y,-28],"protons")
    # A pair of enlarged markers illustrates substrate binding and product release.
    # Their position is a schematic beta-site cue, not deposited ligand coordinates.
    beta = apply(points(atp["chains"]["W"]),world).mean(axis=0)
    radial = np.array([beta[0],beta[1],0.])
    radial /= np.linalg.norm(radial)
    tangent = np.array([-radial[1],radial[0],0.])
    bound = beta+radial*5
    entry, exit = beta+radial*42+np.array([0,0,9]), beta+radial*43+tangent*22+np.array([0,0,12])
    starts = {"adp":entry-tangent*8,"phosphate":entry+tangent*8}
    targets = {"adp":bound-tangent*3,"phosphate":bound+tangent*3}
    ends = {"adp":exit-tangent*3,"phosphate":exit+tangent*3}
    def ligands(positions):
        return {key:transform(positions[key]-starts[key]) for key in starts}
    contacts = {key:False for key in starts}
    spec["controllers"]["ligands"] = controller("ligands",144,1,
        [(0,ligands(starts),contacts,"substrates"),
         (.40,ligands(targets),contacts,"bind"),
         (.57,ligands(targets),contacts,"schematic_catalysis"),
         (1,ligands(ends),contacts,"release")],
        {key:ZERO for key in starts},"schematic beta catalytic site; enlarged ligand cues")
    for key,color,radius in (("adp","dna",3.3),("phosphate","gold",2.5)):
        sphere(spec,"ligand_"+key,starts[key],radius,color,key,starts[key],"ligands")
    spec["annotations"] = [label("Rotor",.055,.15,"rotor"),label("Stator",.70,.15,"stator"),
        label("H+: intermembrane space -> matrix",.055,.21,"gold",size=.021)]
    spec["claims"] = ["8H9T supplies a single structural state; rotor and stator assignments follow subunit identities.",
        "The 120-degree steps, proton markers and paired ADP/Pi product cue are illustrative, not reconstructed kinetics or reaction chemistry.",
        "The membrane plane is inferred from the c ring; the proton paths are schematic."]
    return spec, {"registration":"c-ring centroid and least-squares plane; +Z toward gamma",
                  "rotor_chains":rotor,"stator_chains":stator,"limits":spec["claims"]}


def synthetic_extension(base, coords, *, name, color, states=None, controller_id=None, component=None, pivot=None):
    item = {**base, "id":name,"role":"illustrative extension","color":list(COLORS[color]),
        "coordinates_angstrom":np.asarray(coords).tolist(), "segments":[list(range(len(coords)))],
        "radius_angstrom":1.8,"states":states or [],"evidence":"illustrative, not deposited coordinates",
        "controller_id":controller_id,"component":component,"pivot_angstrom":list(pivot) if pivot is not None else ZERO[:]}
    return item


def transcription(s):
    pol = s["pol"]
    chains = pol["chains"]
    center = points(chains["D"]).mean(axis=0)
    world = (np.eye(3), -center)
    dna = apply(points(chains["A"]),world)
    direction = dna[-1]-dna[0]
    direction /= np.linalg.norm(direction)
    spec = scene("transcription","RNA polymerase II | elongation",
        "Cutaway view of DNA and nascent RNA in polymerase",
        "1Y77 scaffold · cutaway and strand travel illustrated",s,
        direction=(.25,-.9,.4))
    spec["objects"].append(trace(pol,list("DEFGHIJKLMNO"),name="polymerase",role="polymerase II",
        color=(.18,.30,.39),transform=world,stride=8,radius=2.1))
    focus = np.mean(np.concatenate([apply(points(chains[c]),world) for c in ("A","B","C")]),axis=0)
    cutaway(spec["objects"][0],focus,spec["camera_direction"],38)
    # A is antiparallel and complementary to the RNA; B is the
    # non-template fragment. Check the observed overlap before assigning roles.
    complement = str.maketrans("ACGTU","TGCAA")
    reverse_rna = chains["C"]["sequence"].translate(complement)[::-1]
    template = chains["A"]["sequence"]
    overlap = max((n for n in range(1,len(reverse_rna)+1)
                   if any(reverse_rna[i:i+n] in template for i in range(len(reverse_rna)-n+1))),default=0)
    if overlap < 7:
        raise ValueError("1Y77 template and RNA complementarity is insufficient for the role assignment")
    for chain,name,role,color in (("A","template_dna","template DNA","dna"),
                                  ("B","non_template_dna","non-template DNA","second")):
        spec["objects"].append(trace(pol,[chain],name=name,role=role,
            color=color,transform=world,stride=1,radius=2.5,controller="elongation",component="dna"))
    rna = trace(pol,["C"],name="rna",role="observed RNA",color="rna",transform=world,
        stride=1,radius=2.5,controller="elongation",component="rna")
    spec["objects"].append(rna)
    # The deposited RNA is retained; the outgoing 5' extension is explicitly schematic.
    observed = apply(points(chains["C"]),world)
    start = observed[0]
    outward = start - np.mean(apply(points(chains["D"]),world),axis=0)
    outward /= np.linalg.norm(outward)
    final = np.asarray([start + outward * 5.5*i for i in range(7)])
    initial = np.asarray([start + outward * .15*i for i in range(7)])
    extension = synthetic_extension(rna, initial, name="rna_extension",color="rna",
        controller_id="elongation",component="rna")
    extension["states"] = [{"frame":1,"coordinates_angstrom":initial.tolist()},
                            {"frame":144,"coordinates_angstrom":final.tolist()}]
    spec["objects"].append(extension)
    spec["controllers"]["elongation"] = controller("elongation",144,1,
        [(0,{"dna":transform(),"rna":transform()},{"dna":True,"rna":True},"advance"),
         (1,{"dna":transform((direction*18).tolist()),"rna":transform()},
          {"dna":True,"rna":True},"end")],
        {"dna":ZERO,"rna":ZERO},"polymerase fixed; displacement along observed DNA axis")
    spec["annotations"] = [label("Template DNA",.055,.15,"dna"),
        label("Non-template DNA",.36,.15,"second"),label("RNA",.74,.15,"rna")]
    spec["claims"] = ["1Y77 provides a Pol II elongation complex with short DNA and RNA fragments.",
        "Strand displacement and the emerging RNA extension are illustrative; no nucleotide chemistry or rate is modeled.",
        "The foreground polymerase trace is cut away to reveal the strands.",
        "Chain A is the template (antiparallel RNA complement); chain B is non-template.",
        "The transcription bubble is represented by the deposited fragments; its changing boundaries are omitted."]
    return spec, {"dna_sequences":{c:chains[c]["sequence"] for c in ("A","B")},
        "rna_sequence":chains["C"]["sequence"],"template_chain":"A","non_template_chain":"B",
        "longest_template_rna_complement_nt":overlap,"travel_axis":direction.tolist(),"limits":spec["claims"]}


def translation(s):
    pre, post = s["rib_pre"], s["rib_post"]
    fit = align_trace(post["chains"]["A"],pre["chains"]["A"])
    post_world = fitted(fit)
    spec = scene("translation","Ribosome | translocation",
        "tRNA and mRNA shift relative to the ribosome",
        "Endpoint structures 7ST6 / 7ST2 · intermediate motion modeled",s,
        direction=(.35,-.85,.40))
    spec["objects"].append(trace(pre,["A"],name="small_subunit_rna",role="16S rRNA",
        color=(.13,.29,.28),stride=7,radius=2.2))
    spec["objects"].append(trace(pre,["B","C"],name="large_subunit_rna",role="23S and 5S rRNA",
        color=(.18,.28,.37),stride=7,radius=2.2))
    excluded = {"A","B","C","D","E","KA","JA"}
    proteins = [c for c in pre["chains"] if c not in excluded]
    spec["objects"].append(trace(pre,proteins,name="ribosomal_proteins",role="ribosomal proteins",
        color=(.20,.26,.34),stride=5,radius=1.8))
    focus = np.mean(np.concatenate([points(pre["chains"][c]) for c in ("D","KA","JA")]),axis=0)
    for obj in spec["objects"]:
        cutaway(obj,focus,spec["camera_direction"],58)
    # Pre E is an extra fMet tRNA at the E site. Pre KA is the P-site
    # fMet tRNA that translocates to post D; nearest-position matching would
    # incorrectly select pre E and erase its movement.
    for chain,description in (("KA","tRNA fMet"),("D","tRNA Pro")):
        if pre["chains"][chain]["description"] != description:
            raise ValueError("unexpected pre-translocation tRNA identity")
    if post["chains"]["D"]["description"] != "tRNA fMet":
        raise ValueError("unexpected post-translocation fMet identity")
    mappings, component_poses = {}, {}
    for component, a_id, b_id, color in (("fmet","KA","D","second"),
        ("pro","D","LA","rna"),("mrna","JA","KA","dna")):
        a, b = pre["chains"][a_id], transform_chain(post["chains"][b_id],post_world)
        pairs = sequence_pairs(a,b)
        aa, bb = np.asarray([points(a)[i] for i,j in pairs]), np.asarray([points(b)[j] for i,j in pairs])
        r,t,error = rigid_fit(aa,bb)
        pivot = aa.mean(axis=0)
        displacement = pivot @ r + t - pivot
        angles = euler_degrees(r)
        component_poses[component] = transform(displacement,angles)
        mappings[component] = {"pre_chain":a_id,"post_chain":b_id,"matched":len(pairs),
            "rigid_rmsd_angstrom":error,"pivot_angstrom":pivot.tolist(),
            "translation_angstrom":displacement.tolist(),"rotation_degrees":angles}
        spec["objects"].append(trace(pre,[a_id],name=component,role=component,color=color,
            stride=2,radius=2.6,controller="translocate",component=component,pivot=pivot.tolist(),
            evidence="modeled rigid mapping between structural endpoints"))
    neutral = {c:transform() for c in component_poses}
    contacts = {c:True for c in component_poses}
    spec["controllers"]["translocate"] = controller("translocate",144,1,
        [(0,neutral,contacts,"pre"),(.22,neutral,contacts,"translocation"),
         (.78,component_poses,contacts,"post"),(1,component_poses,contacts,"end")],
        {c:ZERO for c in component_poses},"16S-aligned ribosome; rigid tRNA and mRNA")
    # A short peptide marker shows growth only; it is not an atomistic peptide model.
    pro = pre["chains"]["D"]
    tip = points(pro)[-1]
    direction = tip-points(pre["chains"]["B"]).mean(axis=0)
    direction /= np.linalg.norm(direction)
    initial = np.asarray([tip + direction*.12*i for i in range(6)])
    final = np.asarray([tip + direction*3.8*i for i in range(6)])
    extension = synthetic_extension(spec["objects"][-2],initial,name="peptide_marker",color="gold",
        controller_id="translocate",component="pro",pivot=mappings["pro"]["pivot_angstrom"])
    extension["states"] = [{"frame":1,"coordinates_angstrom":initial.tolist()},
                            {"frame":144,"coordinates_angstrom":final.tolist()}]
    spec["objects"].append(extension)
    spec["annotations"] = [label("fMet: P -> E",.055,.15,"second"),
        label("Pro: A -> P",.36,.15,"rna"),label("mRNA",.72,.15,"dna")]
    spec["claims"] = ["The two E. coli structures supply pre and post translocation endpoints.",
        "Pre KA fMet moves P to E; pre D Pro moves A to P. The extra pre E fMet is omitted.",
        "The ribosome is held fixed after 16S alignment; tRNA and mRNA travel on rigid display paths.",
        "Foreground rRNA and protein traces are cut away to reveal the moving tRNAs and mRNA.",
        "The growing peptide marker is schematic; chemistry, exit tunnel and ribosome rotation are omitted."]
    return spec, {"ribosome_fit":fit,"moving_components":mappings,"limits":spec["claims"]}


def mitochondria(s):
    resp, atp = s["resp"], s["atp"]
    chains = resp["chains"]
    tm_ids = ["IA","JA","KA","LA","MA","QA","RA","WA","HB","UB","WB"]
    tm_centers = np.asarray([points(chains[c]).mean(axis=0) for c in tm_ids])
    center = tm_centers.mean(axis=0)
    _, _, vh = np.linalg.svd(tm_centers-center)
    normal = vh[-1]
    if np.dot(points(chains["B"]).mean(axis=0)-center,normal) < 0:
        normal *= -1
    lateral = points(chains["UB"]).mean(axis=0)-points(chains["B"]).mean(axis=0)
    orient = basis(normal,lateral)
    world = (orient,-center @ orient)
    groups = {"complex_i":[],"complex_iii":[],"complex_iv":[]}
    for c, chain in chains.items():
        desc = chain["description"].lower()
        if desc.startswith(("cytochrome b-c1","cytochrome b","cytochrome c1")):
            groups["complex_iii"].append(c)
        elif desc.startswith("cytochrome c oxidase"):
            groups["complex_iv"].append(c)
        else:
            groups["complex_i"].append(c)
    spec = scene("mitochondria","Mitochondria | respiratory membrane",
        "Pumps send H+ out; ATP synthase returns H+ to the matrix",
        "Composite context · membrane and offset flow guides inferred",s,
        direction=(.25,-.90,.48))
    for name,color in (("complex_i","stator"),("complex_iii","second"),("complex_iv","track")):
        spec["objects"].append(trace(resp,groups[name],name=name,role=name,color=color,
            transform=world,stride=9,radius=2.1))
    all_coords = np.concatenate([apply(points(c),world) for c in chains.values()])
    atp_x = float(all_coords[:,0].max()+140)
    ar,at = atp_frame(atp)
    atp_world = (ar,at+np.array([atp_x,0,0]))
    spec["objects"].append(trace(atp,list(atp["chains"]),name="atp_synthase",role="ATP synthase",
        color="lever",transform=atp_world,stride=8,radius=2.2))
    xmin,xmax = float(all_coords[:,0].min()-55),atp_x+105
    ymin,ymax = float(all_coords[:,1].min()-50),float(all_coords[:,1].max()+50)
    add_membrane(spec,xmin,xmax,ymin,ymax,step=65)
    spec["controllers"]["flow"] = controller("flow",144,1,
        [(0,{"out":transform(),"in":transform()},{"out":False,"in":False},"inlet"),
         (1,{"out":transform([0,0,-76]),"in":transform([0,0,76])},
          {"out":False,"in":False},"outlet")],
        {"out":ZERO,"in":ZERO},"schematic flow across inferred membrane")
    # Offset the guides toward the camera so the molecular traces do not hide
    # the schematic flow. The guides show direction, not proton channels.
    teal = (0.12,0.82,0.74)
    def flow_guide(name, x, start_z, end_z, color, component):
        y = -105.0
        tip = [float(x),y,float(end_z)]
        shoulder_z = float(end_z + (9 if end_z < start_z else -9))
        for suffix, coordinates in (("shaft",[[float(x),y,float(start_z)],tip]),
                                    ("head",[[float(x-7),y,shoulder_z],tip,
                                             [float(x+7),y,shoulder_z]])):
            spec["context"].append({"kind":"polyline", "id":name+"_"+suffix,
                "coordinates_angstrom":coordinates,"radius_angstrom":1.5,
                "color":list(COLORS.get(color,color)),"role":"offset schematic flow guide"})
        pos = [float(x),y,float(start_z)]
        sphere(spec,name+"_marker",pos,7.5,color,component,pos,"flow")
    for i in range(3):
        xyz = np.asarray(spec["objects"][i]["coordinates_angstrom"]).mean(axis=0)
        flow_guide(f"pump_{i}",float(xyz[0]),38,-38,"gold","out")
    flow_guide("return",atp_x+26,-38,38,teal,"in")
    spec["annotations"] = [label("Respiratory complexes",.055,.15,"stator"),
        label("ATP synthase",.82,.15,"lever"),
        label("Matrix (+Z)  |  Intermembrane space (-Z)",.055,.21,"gold",size=.021),
        label("Gold: H+ out  |  Teal: H+ in",.055,.105,"gold",size=.018)]
    spec["claims"] = ["5GUP provides a respiratory supercomplex; 8H9T supplies a separate ATP synthase.",
        "The assemblies are placed side by side for illustration; their relative placement is not observed.",
        "The membrane plane is estimated from selected membrane subunit centroids. Proton guides are schematic and offset toward the camera.",
        "This composite does not establish species matched organization, density or a proton transfer rate."]
    return spec, {"membrane_normal_source_coordinates":normal.tolist(),
        "membrane_plane_center_angstrom":center.tolist(),"membrane_subunits":tm_ids,
        "groups":groups,"atp_translation_angstrom":[atp_x,0,0],"limits":spec["claims"]}


BUILDERS = {"myosin-v":myosin_v,"myosin-ii":myosin_ii,"atp-synthase":atp_synthase,
    "transcription":transcription,"translation":translation,"mitochondria":mitochondria}


def prepare_shots(cache, output, shot="all", *, download=False):
    from .worker import sha256_file
    import Bio
    output = Path(output).resolve()
    output.mkdir(parents=True,exist_ok=True)
    client = RCSBClient(cache)
    chosen = list(BUILDERS) if shot == "all" else [shot]
    if any(name not in BUILDERS for name in chosen):
        raise ValueError("unknown shot")
    needed = sorted({key for name in chosen for key in SHOT_SOURCES[name]})
    if download:
        for key in needed:
            accession, assembly = CATALOG[key]
            client.fetch(accession,assembly=assembly)
    sources = {key:source(client,key) for key in needed}
    results = {}
    for name in chosen:
        folder = output/name
        folder.mkdir(parents=True,exist_ok=True)
        selected = {key:sources[key] for key in SHOT_SOURCES[name]}
        spec, report = BUILDERS[name](selected)
        spec_path = folder/"scene-spec.json"
        atomic_json(spec_path,spec)
        manifest = {"schema_version":1,"shot_id":name,"scene_spec_sha256":sha256_file(spec_path),
            "preparation_code_sha256":sha256_file(__file__),
            "software":{"numpy":np.__version__,"biopython":Bio.__version__},
            "sources":[{**{k:v["record"][k] for k in ("accession","assembly","url","sha256")},
                        "metadata":v["metadata"],"rights":"PDB archive CC0; cite original authors",
                        "rights_url":"https://www.rcsb.org/pages/usage-policy"}
                       for v in selected.values()], "analysis":report}
        atomic_json(folder/"preparation-report.json",manifest)
        results[name] = manifest["scene_spec_sha256"]
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache",required=True)
    parser.add_argument("--output",required=True)
    parser.add_argument("--shot",choices=["all",*BUILDERS],default="all")
    parser.add_argument("--download",action="store_true",help="Fetch missing RCSB inputs before preparing")
    args = parser.parse_args()
    print(prepare_shots(args.cache,args.output,args.shot,download=args.download))
