"""Independent coordinate checks for the Pass 1 display evidence."""
import argparse
import json
from pathlib import Path
import traceback
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
import MDAnalysis as mda


def check_openmm(root, display):
    universe = mda.Universe(str(root/"assets/1ubq_openmm_topology.pdb"),
                            str(root/"assets/1ubq_openmm_short.dcd"))
    atoms = universe.select_atoms("protein and name CA")
    raw = np.array([atoms.positions.copy() for _ in universe.trajectory], dtype=np.float64)
    assert raw.shape == (10, 76, 3) and np.isfinite(raw).all(), raw.shape
    ref = raw[0]
    target = ref - ref.mean(axis=0)
    aligned = []
    for q in raw:
        rot, _ = Rotation.align_vectors(target, q - q.mean(axis=0))
        aligned.append(rot.apply(q - q.mean(axis=0)) + ref.mean(axis=0))
    aligned = np.asarray(aligned)
    amplified = aligned[0] + 5 * (aligned - aligned[0])
    t = np.linspace(0, len(amplified)-1, 47)
    expected = np.stack([np.interp(t, np.arange(len(amplified)), x)
                         for x in amplified.reshape(len(amplified), -1).T], axis=1)
    expected = expected.reshape(47, 76, 3)
    ids=[f'{a.segid}:{a.resid}:{a.resname}:{a.name}' for a in atoms]
    if display['openmm'].get('units') != 'angstrom' or display['openmm'].get('atom_ids') != ids:
        raise ValueError('OpenMM atom identity or unit mismatch')
    actual = np.asarray(display["openmm"]["xyz"], dtype=float)
    assert actual.shape == expected.shape and np.isfinite(actual).all()
    error = float(np.max(np.abs(actual - expected)))
    assert error <= 1e-8, f"OpenMM source mapping differs by {error} angstrom"
    assert np.allclose(actual[0], amplified[0], rtol=0, atol=1e-8)
    assert np.allclose(actual[-1], amplified[-1], rtol=0, atol=1e-8)
    steps = np.linalg.norm(np.diff(actual, axis=0), axis=2)
    expected_steps = np.linalg.norm(np.diff(expected, axis=0), axis=2)
    assert np.allclose(steps, expected_steps, rtol=0, atol=1e-8)
    return {"source_frames":10, "sites":76, "display_frames":47, "scale":5,
            "max_coordinate_error_A":error, "max_step_A":float(steps.max()),
            "last_step_A":float(steps[-1].max()), "tolerance_A":1e-8}


def check_adk(root, data, display):
    src = np.load(root/"assets/adk_relaxed_heavy.npz", allow_pickle=False)
    z, res, names = src["coordinates"], src["residue"], src["atom"]
    refined = np.load(data/"adk_display_refined.npz", allow_pickle=False)["coordinates"]
    assert z.shape == (24, len(res), 3) and refined.shape == (47, len(res), 3)
    assert np.isfinite(refined).all() and np.array_equal(refined[::2], z)
    lookup = {(int(r), str(n)): i for i,(r,n) in enumerate(zip(res,names))}
    bonds = []
    for r in sorted(set(res.tolist())):
        for a,b in [((r,"N"),(r,"CA")),((r,"CA"),(r,"C")),
                    ((r,"C"),(r,"O")),((r,"C"),(r+1,"N"))]:
            if a in lookup and b in lookup:
                bonds.append((lookup[a],lookup[b]))
    bonds = np.asarray(bonds)
    ca = np.flatnonzero(names == "CA")
    assert len(bonds) == 855 and len(ca) == 214
    def lengths(q):
        return np.linalg.norm(q[:, bonds[:,0]] - q[:, bonds[:,1]], axis=2)
    base = lengths(z[:1])[0]
    lens = lengths(refined)
    rel = np.abs(lens - base) / base
    flagged = int(np.sum((rel > .2) | (lens > 2)))
    assert flagged == 0, f"{flagged} flagged backbone bond frames"
    clashes = []
    for q in refined:
        pairs = cKDTree(q).query_pairs(2, output_type="ndarray")
        clashes.append(int(np.sum(np.abs(res[pairs[:,0]] - res[pairs[:,1]]) > 1)) if len(pairs) else 0)
    assert max(clashes) == 0, f"Nonlocal heavy pairs: {max(clashes)}"
    shown = np.asarray(display["constrained"])
    assert np.allclose(shown, refined[:,ca], rtol=0, atol=1e-10)
    stored = json.loads((data/"geometry-screen.json").read_text(encoding="utf-8"))
    metrics = stored["metrics"]["constrained"]
    assert metrics["flagged_backbone_bond_frames"] == flagged
    assert abs(metrics["max_backbone_relative_change"] - float(rel.max())) < 1e-10
    return {"original_samples_preserved":24, "display_frames":47, "backbone_bonds":len(bonds),
            "max_relative_backbone_change":float(rel.max()), "flagged_bond_frames":flagged,
            "max_nonlocal_heavy_pairs_under_2A":max(clashes),
            "limits":"Backbone and nonlocal heavy-atom screen only. Hydrogens, ligands and nonstandard bonds excluded."}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = {}
    try:
        display = json.loads((args.data/"display.json").read_text(encoding="utf-8"))
        report["openmm"] = check_openmm(args.root, display)
        report["adk"] = check_adk(args.root, args.data, display)
        report["status"] = "passed"
    except Exception:
        report["status"] = "failed"
        report["error"] = traceback.format_exc()
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
