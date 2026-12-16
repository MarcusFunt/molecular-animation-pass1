"""Stateless evaluators for repeatable, evidence-labelled shot controllers."""

import math


def _vector3(value, name):
    if (not isinstance(value, (list, tuple)) or len(value) != 3
            or any(not isinstance(x, (int, float)) or not math.isfinite(x) for x in value)):
        raise ValueError(f"{name} must be a finite three-vector")
    return [float(x) for x in value]


def validate_controller(controller):
    required = {"schema_version", "id", "frame_start", "frame_end", "cycle_frames", "cycles",
                "evidence", "reference_frame", "phases", "cycle_displacement"}
    if not isinstance(controller, dict) or set(controller) not in (required, required|{"cycle_rotation_degrees"}):
        raise ValueError("controller has missing or unknown fields")
    if type(controller["schema_version"]) is not int or controller["schema_version"] != 1:
        raise ValueError("unsupported controller schema")
    if (not isinstance(controller["id"], str) or not controller["id"].strip()
            or not isinstance(controller["reference_frame"], str) or not controller["reference_frame"].strip()):
        raise ValueError("controller ID and reference frame must be nonempty strings")
    start, end, period, cycles = (controller[k] for k in ("frame_start", "frame_end", "cycle_frames", "cycles"))
    if any(type(x) is not int for x in (start, end, period, cycles)) or start < 1 or period < 2 or cycles < 1 or end != start + period * cycles - 1:
        raise ValueError("controller frame range must contain the declared whole cycles")
    if controller["evidence"] not in {"experimental", "simulated", "modeled", "reconstructed", "illustrative"}:
        raise ValueError("invalid evidence label")
    phases = controller["phases"]
    if not isinstance(phases, list) or not phases:
        raise ValueError("controller requires named phases")
    previous_end = 0.0
    components = None
    for phase in phases:
        if not isinstance(phase, dict) or set(phase) != {"name", "start_fraction", "end_fraction", "components", "contacts"}:
            raise ValueError("phase has missing or unknown fields")
        if (not isinstance(phase["name"], str) or not phase["name"].strip()
                or not isinstance(phase["start_fraction"], (int, float))
                or not isinstance(phase["end_fraction"], (int, float))):
            raise ValueError("phase name and interval are required")
        a, b = float(phase["start_fraction"]), float(phase["end_fraction"])
        if not (math.isfinite(a) and math.isfinite(b) and abs(a - previous_end) <= 1e-9 and b > a and b <= 1.0):
            raise ValueError("phases must partition [0, 1] without gaps or overlap")
        if not isinstance(phase["components"], dict) or not isinstance(phase["contacts"], dict):
            raise ValueError("phase components and contacts must be objects")
        if components is None:
            components = set(phase["components"])
        if set(phase["components"]) != components or set(phase["contacts"]) != components:
            raise ValueError("all phases must define the same motion and contact components")
        for component, change in phase["components"].items():
            if not isinstance(component, str) or not isinstance(change, dict) or set(change) != {"from", "to"}:
                raise ValueError("component motion requires from and to transforms")
            for endpoint in (change["from"], change["to"]):
                if not isinstance(endpoint, dict) or set(endpoint) != {"translation_angstrom", "rotation_degrees"}:
                    raise ValueError("transform requires translation_angstrom and rotation_degrees")
                _vector3(endpoint["translation_angstrom"], "translation_angstrom")
                _vector3(endpoint["rotation_degrees"], "rotation_degrees")
            if not isinstance(phase["contacts"][component], bool):
                raise ValueError("contact state must be boolean")
        previous_end = b
    if abs(previous_end - 1.0) > 1e-9:
        raise ValueError("phase intervals must end at one")
    displacement = controller["cycle_displacement"]
    if not isinstance(displacement, dict) or set(displacement) != components:
        raise ValueError("cycle displacement must be declared for each moving component")
    for component, value in displacement.items():
        _vector3(value, f"cycle_displacement.{component}")
    rotations = controller.get("cycle_rotation_degrees", {})
    if not isinstance(rotations,dict) or (rotations and set(rotations) != components):
        raise ValueError("cycle rotations must cover all components")
    for component,value in rotations.items():
        _vector3(value, f"cycle_rotation_degrees.{component}")
    for left,right in zip(phases,phases[1:]):
        if left["components"] and any(left["components"][c]["to"] != right["components"][c]["from"]
                                      for c in components):
            raise ValueError("controller transforms must be continuous between phases")
    if cycles > 1:
        for component in components:
            first,last = phases[0]["components"][component]["from"],phases[-1]["components"][component]["to"]
            for field,shift in (("translation_angstrom",displacement[component]),
                                ("rotation_degrees",rotations.get(component,[0,0,0]))):
                if any(abs(last[field][i]-first[field][i]-shift[i]) > 1e-6 for i in range(3)):
                    raise ValueError("cycle endpoints must match the declared displacement and rotation")
    return controller


def evaluate_controller(controller, frame, *, easing="smoothstep"):
    """Evaluate any frame without using prior frame state; return Å and degrees."""
    validate_controller(controller)
    if type(frame) is not int or not controller["frame_start"] <= frame <= controller["frame_end"]:
        raise ValueError("frame is outside the controller range")
    if easing not in {"linear", "smoothstep"}:
        raise ValueError("unsupported easing function")
    period = controller["cycle_frames"]
    cycle_index = min((frame - controller["frame_start"]) // period, controller["cycles"] - 1)
    local_index = (frame - controller["frame_start"]) % period
    fraction = local_index / (period - 1)
    phase = next((p for p in controller["phases"]
                  if p["start_fraction"] <= fraction <= p["end_fraction"]), controller["phases"][-1])
    span = phase["end_fraction"] - phase["start_fraction"]
    local = max(0.0, min(1.0, (fraction - phase["start_fraction"]) / span))
    amount = local * local * (3 - 2 * local) if easing == "smoothstep" else local
    transforms = {}
    for name, endpoints in phase["components"].items():
        start, end = endpoints["from"], endpoints["to"]
        cycle_shift = controller["cycle_displacement"][name]
        cycle_rotation = controller.get("cycle_rotation_degrees", {}).get(name, [0,0,0])
        translation = [start["translation_angstrom"][i] * (1 - amount)
            + end["translation_angstrom"][i] * amount + cycle_index * cycle_shift[i] for i in range(3)]
        rotation = [start["rotation_degrees"][i] * (1 - amount)
            + end["rotation_degrees"][i] * amount + cycle_index*cycle_rotation[i] for i in range(3)]
        transforms[name] = {"translation_angstrom": translation, "rotation_degrees": rotation,
                            "contact": phase["contacts"][name]}
    return {"frame": frame, "cycle_index": cycle_index, "cycle_fraction": fraction,
            "phase": phase["name"], "transforms": transforms}


def evaluate_transform_keyframes(keyframes, frame):
    """Interpolate sorted [frame, location, Euler-degrees] records deterministically."""
    if not isinstance(keyframes, list) or len(keyframes) < 2:
        raise ValueError("at least two transform keyframes are required")
    parsed = []
    for item in keyframes:
        if not isinstance(item, dict) or set(item) != {"frame", "location", "rotation_degrees"}:
            raise ValueError("transform keyframes require frame, location, rotation_degrees")
        if type(item["frame"]) is not int or item["frame"] < 1:
            raise ValueError("keyframe indices must be positive integers")
        parsed.append((item["frame"], _vector3(item["location"], "location"),
                       _vector3(item["rotation_degrees"], "rotation_degrees")))
    if [row[0] for row in parsed] != sorted({row[0] for row in parsed}) or not parsed[0][0] <= frame <= parsed[-1][0]:
        raise ValueError("keyframes must have unique ordered frames and include the evaluated frame")
    for left, right in zip(parsed, parsed[1:]):
        if left[0] <= frame <= right[0]:
            amount = (frame - left[0]) / (right[0] - left[0])
            values = [[left[j][i] * (1 - amount) + right[j][i] * amount for i in range(3)] for j in (1, 2)]
            return {"frame": frame, "location": values[0], "rotation_degrees": values[1]}
    return {"frame": frame, "location": parsed[-1][1], "rotation_degrees": parsed[-1][2]}
