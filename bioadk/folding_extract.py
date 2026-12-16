"""Extract a real Chignolin folding interval in an external science environment.

Run with the recorded MDAnalysis, NumPy, Biopython and Matplotlib environment.
The core and Blender worker do not import these scientific dependencies.
"""

import argparse
from contextlib import ExitStack
import json
import math
from pathlib import Path
import shutil
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import MDAnalysis as mda
from MDAnalysis.lib.distances import minimize_vectors
import numpy as np
from Bio.PDB import PDBParser
from Bio.SeqUtils import seq1
from threadpoolctl import threadpool_limits

from .worker import atomic_json, sha256_file
from .trajectory_display import resample_display


def extract(source_dir, output):
    source_dir, output = Path(source_dir).resolve(), Path(output).resolve()
    inputs = {"topology": source_dir / "nvt_prod_2.tpr", "trajectory": source_dir / "nvt_prod_2.xtc",
              "reference": source_dir / "5awl.pdb"}
    if any(not path.is_file() for path in inputs.values()):
        raise ValueError("Chignolin topology, trajectory and reference PDB are required")
    if output.exists():
        raise ValueError("folding output already exists")
    output.mkdir(parents=True)
    hashes = {name: sha256_file(path) for name, path in inputs.items()}
    # MDAnalysis may write trajectory offset indices alongside the XTC. Work on
    # a temporary copy so even its indexing side effects cannot alter the source.
    with tempfile.TemporaryDirectory(prefix="source-view-", dir=output) as temp, ExitStack() as cleanup:
        temporary = Path(temp).resolve()
        if not temporary.is_relative_to(output):
            raise RuntimeError("temporary source view escaped the output directory")
        topology, trajectory = temporary / "input.tpr", temporary / "input.xtc"
        shutil.copyfile(inputs["topology"], topology)
        shutil.copyfile(inputs["trajectory"], trajectory)
        with threadpool_limits(limits=1):
            universe = mda.Universe(str(topology), str(trajectory))
            cleanup.callback(universe.trajectory.close)
            atoms = universe.select_atoms("protein and name CA")
            reference = PDBParser(QUIET=True).get_structure("reference", str(inputs["reference"]))
            ref_residues = [residue for residue in reference[0]["A"] if "CA" in residue]
            expected_sequence = "".join(seq1(res.resname) for res in ref_residues)
            actual_sequence = "".join(seq1(res.resname) for res in atoms.residues)
            if expected_sequence != "YYDPETGTWY" or actual_sequence != expected_sequence or len(atoms) != 10:
                raise ValueError("trajectory topology and 5AWL chain A sequence do not match Chignolin")
            source_atom_indices = [int(index) for index in atoms.indices]
            ref = np.array([res["CA"].coord for res in ref_residues], dtype=float)
            native_pairs = [(i, j) for i in range(len(ref)) for j in range(i + 3, len(ref))
                            if np.linalg.norm(ref[i] - ref[j]) < 8.0]
            if not native_pairs:
                raise ValueError("no native reference contacts")
            indices = list(range(151))
            if len(universe.trajectory) <= 150:
                raise ValueError("trajectory does not contain the expected source interval")
            frames, samples, coordinate_mappings, previous = [], [], [], None
            distances, steps, continuity_warnings = [], [], []
            for frame in indices:
                timestep = universe.trajectory[frame]
                raw = atoms.positions.astype(float)
                displacement = minimize_vectors(np.diff(raw, axis=0), timestep.dimensions)
                xyz = np.vstack((raw[0], raw[0] + np.cumsum(displacement, axis=0)))
                if not np.isfinite(xyz).all() or not np.isfinite(timestep.time):
                    raise ValueError("trajectory has non-finite coordinates or time")
                adjacent = np.linalg.norm(displacement, axis=1)
                distances.extend(float(value) for value in adjacent)
                if np.any(adjacent < 3.4) or np.any(adjacent > 4.2):
                    raise ValueError("C-alpha distance outside 3.4–4.2 angstrom; check topology and imaging")
                a, b = xyz - xyz.mean(0), ref - ref.mean(0)
                u, _, v = np.linalg.svd(a.T @ b)
                handed = np.eye(3)
                handed[-1, -1] = np.linalg.det(u @ v)
                rotation = u @ handed @ v
                translation = ref.mean(0) - xyz.mean(0) @ rotation
                aligned = xyz @ rotation + translation
                rmsd = float(np.sqrt(np.mean(np.sum((aligned - ref) ** 2, axis=1))))
                q = sum(np.linalg.norm(xyz[i] - xyz[j]) < 8.0 for i, j in native_pairs) / len(native_pairs)
                if previous is not None:
                    frame_steps = np.linalg.norm(aligned - previous, axis=1)
                    steps.extend(float(x) for x in frame_steps)
                    maximum = float(frame_steps.max())
                    if maximum > 4.0:
                        continuity_warnings.append({"from_source_frame": frame - 1, "to_source_frame": frame,
                            "max_displacement_angstrom": maximum, "residue_index": int(np.argmax(frame_steps)) + 1})
                previous = aligned.copy()
                frames.append(aligned.tolist())
                coordinate_mappings.append({"source_frame": frame,
                    "source_coordinates_angstrom": raw.tolist(),
                    "periodic_corrections_angstrom": (xyz - raw).tolist(),
                    "rotation_row_vector": rotation.tolist(),
                    "translation_angstrom": translation.tolist()})
                samples.append({"source_frame": frame, "time_ps": float(timestep.time),
                                "rmsd_angstrom": rmsd, "native_contact_fraction": float(q)})
    times = [sample["time_ps"] for sample in samples]
    if any(a >= b for a, b in zip(times, times[1:])):
        raise ValueError("trajectory times are not strictly increasing")
    if not (samples[0]["rmsd_angstrom"] > 4 and samples[-1]["rmsd_angstrom"] < 2
            and samples[-1]["native_contact_fraction"] >= 0.75):
        raise ValueError("selected interval does not meet the declared endpoint folding screen")
    if any(sha256_file(path) != hashes[name] for name, path in inputs.items()):
        raise ValueError("a source file changed during extraction")
    residues = [{"chain": "A", "residue": int(res.id[1]), "insertion_code": res.id[2].strip(),
                 "name": res.resname, "atom": "CA"} for res in ref_residues]
    prepared = {"schema_version": 1, "source_sha256": hashes["trajectory"], "chain": "A",
                "units": "angstrom", "evidence": "simulated", "physical_times_ps": times,
                "source_frame_indices": indices, "model_numbers": list(range(1, len(frames) + 1)),
                "source_atom_indices": source_atom_indices, "coordinate_mappings": coordinate_mappings,
                "residues": residues, "coordinates": frames,
                "diagnostics": {"frame_count": len(frames), "residue_count": 10,
                                "ca_neighbor_range_angstrom": [min(distances), max(distances)],
                                "ca_neighbor_threshold_angstrom": [3.4, 4.2],
                                "max_adjacent_displacement_angstrom": max(steps),
                                "continuity_warning_threshold_angstrom": 4.0,
                                "continuity_warnings": continuity_warnings},
                "limitations": ["One deposited simulated Chignolin folding event; not a general folding rate.",
                                "All 151 source frames are shown at 24 fps; original times are retained and display time is retimed. Blender interpolates at subframes.",
                                "Adjacent reference-aligned displacements over 4 angstrom are flagged for visual review; alignment may contribute to the displacement.",
                                "C-alpha geometry and endpoint screens do not replace scientific review."]}
    atomic_json(output / "prepared.json", prepared)
    # Frame 119 is the first source sample meeting the declared folded screen.
    # The full source interval and its analysis remain available above.
    if not (samples[119]["rmsd_angstrom"] < 2 and samples[119]["native_contact_fraction"] >= 0.75):
        raise ValueError("selected display endpoint no longer meets the folded screen")
    display, continuity = resample_display(prepared, first_source_frame=0, last_source_frame=119,
                                            substeps=2, adaptive=True)
    if continuity["display_continuity_warnings"] or not continuity["nonlocal_screen_passed"]:
        raise ValueError("modeled display interpolation failed its continuity or proximity screen")
    continuity["source_endpoint_metrics"] = [samples[0], samples[119]]
    atomic_json(output / "display-prepared.json", display)
    atomic_json(output / "display-continuity.json", continuity)
    analysis = {"schema_version": 1, "source": "Iida v0.2: https://doi.org/10.5281/zenodo.6349893",
                "input_paths": {name: str(path) for name, path in inputs.items()}, "input_sha256": hashes,
                "source_interval": [0, 150], "sampling": "all 151 source frames; no interpolation at rendered integer frames",
                "reference": "5AWL chain A; C-alpha Kabsch alignment", "rmsd": "unscaled C-alpha RMSD in angstrom",
                "native_contacts": "reference C-alpha pairs <8 angstrom with sequence separation >=3",
                "native_pair_count": len(native_pairs), "endpoint_thresholds": {"initial_rmsd_gt": 4,
                    "final_rmsd_lt": 2, "final_native_contact_fraction_gte": 0.75},
                "sampled_times_unit": "ps", "display_fps": 24, "samples": samples,
                "continuity_warning_threshold_angstrom": 4.0, "continuity_warnings": continuity_warnings,
                "software": {"MDAnalysis": mda.__version__, "numpy": np.__version__,
                             "matplotlib": matplotlib.__version__}}
    atomic_json(output / "analysis.json", analysis)
    fig, axis = plt.subplots(figsize=(8, 4.5), constrained_layout=True)
    rmsd_line = axis.plot([t / 1000 for t in times], [s["rmsd_angstrom"] for s in samples], color="#225e9b", label="C-alpha RMSD")
    axis.set(xlabel="Source simulation time (ns)", ylabel="RMSD to 5AWL (angstrom)",
             title="Chignolin: deposited trajectory interval")
    contact_axis = axis.twinx()
    contact_line = contact_axis.plot([t / 1000 for t in times], [s["native_contact_fraction"] for s in samples],
                                     color="#b25436", label="Native contact fraction")
    contact_axis.set_ylabel("Native contact fraction")
    contact_axis.set_ylim(0, 1.05)
    axis.legend(handles=rmsd_line + contact_line, loc="upper right")
    fig.savefig(output / "analysis.png", dpi=140)
    plt.close(fig)
    return {"status": "passed", "prepared": str(output / "prepared.json"),
            "display_prepared": str(output / "display-prepared.json"),
            "display_continuity": str(output / "display-continuity.json"),
            "analysis": str(output / "analysis.json"), "source_frames": [indices[0], indices[-1]],
            "display_frames": len(frames), "source_time_ps": [times[0], times[-1]]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-dir", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    print(json.dumps(extract(args.source_dir, args.output), indent=2))


if __name__ == "__main__":
    main()
