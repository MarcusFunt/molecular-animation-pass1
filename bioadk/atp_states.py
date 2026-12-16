"""Compare ATP synthase snapshots in a common stator frame.

This is a coarse C-alpha comparison. Symmetry alternatives are retained; the
result does not turn the snapshots into a time ordered trajectory.
"""

import argparse
from functools import lru_cache
from itertools import permutations
import json
import math
from pathlib import Path

import numpy as np

from .mmcif import prepare_mmcif
from .rcsb import RCSBClient
from .structure_mapping import sequence_pairs
from .worker import atomic_json

LOCK = Path(__file__).resolve().parents[1]/"manifests/pass2-atp-state-lock.json"


def xyz(chain):
    return np.asarray([r["coordinate_angstrom"] for r in chain["residues"]],dtype=float)


def roles(chains):
    prefixes = {"alpha":"ATP synthase subunit alpha,", "beta":"ATP synthase subunit beta,",
                "gamma":"ATP synthase subunit gamma,", "ring":"ATP synthase F(0) complex subunit C1,",
                "a":"ATP synthase subunit a", "b":"ATP synthase F(0) complex subunit B1,"}
    result = {role:sorted(k for k,c in chains.items() if c["description"].lower().startswith(prefix.lower()))
              for role,prefix in prefixes.items()}
    result["a"] = sorted(k for k,c in chains.items()
                         if c["description"].lower().split(",")[0].strip() == "atp synthase subunit a")
    if any(len(result[k]) != n for k,n in (("alpha",3),("beta",3),("gamma",1),("ring",8),("a",1),("b",1))):
        raise ValueError(f"unexpected ATP synthase roles: {result}")
    return result


@lru_cache(maxsize=256)
def pairs(seq_a, seq_b):
    return sequence_pairs({"sequence":seq_a,"polymer_type":"polypeptide"},
                          {"sequence":seq_b,"polymer_type":"polypeptide"})


def paired(a,b):
    indices = pairs(a["sequence"],b["sequence"])
    if len(indices) < 20:
        raise ValueError("insufficient shared backbone residues")
    ia,ib = zip(*indices)
    return xyz(a)[list(ia)],xyz(b)[list(ib)]


def fit(a,b):
    ca,cb = a.mean(axis=0),b.mean(axis=0)
    u,_,vh = np.linalg.svd((a-ca).T @ (b-cb))
    correction = np.eye(3)
    correction[-1,-1] = 1 if np.linalg.det(u @ vh) >= 0 else -1
    rot = u @ correction @ vh
    shift = cb-ca @ rot
    rms = float(np.sqrt(np.mean(np.sum((a @ rot+shift-b)**2,axis=1))))
    return rot,shift,rms


def axial(reference, moving):
    cross = np.sum(reference[:,0]*moving[:,1]-reference[:,1]*moving[:,0])
    dot = np.sum(reference[:,0]*moving[:,0]+reference[:,1]*moving[:,1])
    angle = math.atan2(float(cross),float(dot))
    c,s = math.cos(angle),math.sin(angle)
    rotation = np.array([[c,s,0],[-s,c,0],[0,0,1]])
    rms = float(np.sqrt(np.mean(np.sum((reference @ rotation-moving)**2,axis=1))))
    return math.degrees(angle),rms


def circular_distance(a,b):
    return abs((a-b+180)%360-180)


def stator_mappings(reference_roles, moving_roles):
    """Enumerate the threefold alpha/beta assignments with a and b anchored."""
    for role, count in (("alpha", 3), ("beta", 3), ("a", 1), ("b", 1)):
        if any(len(set(roles_[role])) != count or len(roles_[role]) != count
               for roles_ in (reference_roles, moving_roles)):
            raise ValueError(f"unexpected number of {role} chain instances")
    for alpha in permutations(moving_roles["alpha"]):
        for beta in permutations(moving_roles["beta"]):
            mapping = list(zip(reference_roles["alpha"], alpha)) + list(zip(reference_roles["beta"], beta))
            yield mapping + [(reference_roles[k][0], moving_roles[k][0]) for k in ("a", "b")]


def _copy_identity(chains, label):
    chain = chains[label]
    return {key: chain.get(key) for key in ("entry_id", "entity_id", "label_asym_id", "author_asym_id",
                                            "assembly_id", "model_id", "chain_instance_id")} | {"label_asym_id": label}


def copy_assignment_report(combos, reference_chains, moving_chains, *, tolerance_angstrom=0.1):
    """Expose all ranked assignments and retain near ties for scientific review."""
    if (type(tolerance_angstrom) not in (int, float) or not math.isfinite(tolerance_angstrom)
            or tolerance_angstrom < 0 or not combos):
        raise ValueError("a finite nonnegative tolerance and at least one assignment are required")
    ordered = sorted(combos, key=lambda row: (row[0], row[1]))
    best = ordered[0][0]
    assignments = []
    for rank, (rmsd, mapping, _, _) in enumerate(ordered, 1):
        if not math.isfinite(rmsd) or rmsd < 0:
            raise ValueError("assignment RMSD must be finite and nonnegative")
        delta = float(rmsd - best)
        assignments.append({"rank": rank, "rmsd_angstrom": float(rmsd), "delta_rmsd_angstrom": delta,
            "within_tolerance": delta <= tolerance_angstrom,
            "mapping": [{"reference": _copy_identity(reference_chains, ref),
                         "moving": _copy_identity(moving_chains, mov)} for ref, mov in mapping]})
    near = sum(row["within_tolerance"] for row in assignments)
    return {"scope": "ATP synthase stator alpha/beta assignments with a and b anchored",
            "tolerance_angstrom": tolerance_angstrom, "near_best_count": near,
            "ambiguous_within_tolerance": near > 1, "assignments": assignments,
            "interpretation": "The tolerance flags close fits for review and does not establish biological identity."}


def ligand_sites(path, chains, role_map):
    """Report deposited nucleotide positions near alpha/beta backbone traces."""
    from Bio.PDB.MMCIF2Dict import MMCIF2Dict

    cif = MMCIF2Dict(str(path))
    columns = [cif["_atom_site."+key] for key in
               ("label_comp_id","label_asym_id","auth_seq_id","Cartn_x","Cartn_y","Cartn_z")]
    groups = {}
    for comp,chain,seq,x,y,z in zip(*columns):
        if comp in {"ATP","ADP","AMP","ANP","ACP"}:
            groups.setdefault((comp,chain,seq),[]).append([float(x),float(y),float(z)])
    sites = []
    for (comp,chain,seq),coordinates in sorted(groups.items()):
        center = np.asarray(coordinates).mean(axis=0)
        nearby = []
        for role in ("alpha","beta"):
            for label in role_map[role]:
                distance = float(np.linalg.norm(xyz(chains[label])-center,axis=1).min())
                nearby.append({"role":role,"chain":label,"nearest_ca_angstrom":distance})
        nearby.sort(key=lambda row:(row["nearest_ca_angstrom"],row["chain"]))
        sites.append({"component":comp,"label_asym_id":chain,"author_seq_id":seq,
                      "atom_count":len(coordinates),"centroid_angstrom":center.tolist(),
                      "closest_alpha_beta_chains":nearby[:3]})
    return sites


def compare(reference, moving, *, copy_diagnostics=False, copy_tolerance_angstrom=0.1):
    ref,src = reference["chains"],moving["chains"]
    rr,sr = roles(ref),roles(src)
    # The unique membrane and stalk subunits anchor the near threefold ring.
    combos = []
    for mapping in stator_mappings(rr, sr):
        arrays = [paired(ref[r],src[s]) for r,s in mapping]
        x,y = np.concatenate([p[1] for p in arrays]),np.concatenate([p[0] for p in arrays])
        rot,shift,rms = fit(x,y)
        combos.append((rms,mapping,rot,shift))
    combos.sort(key=lambda row:(row[0],row[1]))
    rms,mapping,rot,shift = combos[0]
    ring_ref = np.asarray([xyz(ref[c]).mean(axis=0) for c in rr["ring"]])
    center = ring_ref.mean(axis=0)
    _,_,vh = np.linalg.svd(ring_ref-center)
    z = vh[-1]
    if np.dot(xyz(ref[rr["gamma"][0]]).mean(axis=0)-center,z) < 0:
        z = -z
    x = ring_ref[0]-center
    x -= z*np.dot(x,z)
    x /= np.linalg.norm(x)
    basis = np.column_stack((x,np.cross(z,x),z))

    def common(a,b):
        r,m = paired(ref[a],src[b])
        return (r-center) @ basis,(m @ rot+shift-center) @ basis

    gr,gm = common(rr["gamma"][0],sr["gamma"][0])
    gamma_angle,gamma_rms = axial(gr,gm)
    def ring_order(chains,ids,transform):
        def phi(k):
            p = (transform(xyz(chains[k]).mean(axis=0))-center) @ basis
            return math.atan2(float(p[1]),float(p[0]))
        return sorted(ids,key=phi)
    ro = ring_order(ref,rr["ring"],lambda p:p)
    so = ring_order(src,sr["ring"],lambda p:p @ rot+shift)
    alternatives = []
    for offset in range(8):
        pairs_ring = [(r,so[(i+offset)%8]) for i,r in enumerate(ro)]
        coords = [common(r,s) for r,s in pairs_ring]
        angle,error = axial(np.concatenate([p[0] for p in coords]),np.concatenate([p[1] for p in coords]))
        alternatives.append({"mapping":pairs_ring,"angle_degrees":angle,"rmsd_angstrom":error,
                             "distance_to_gamma_degrees":circular_distance(angle,gamma_angle)})
    alternatives.sort(key=lambda row:row["distance_to_gamma_degrees"])
    result = {"stator_mapping_reference_to_state":mapping,"stator_rmsd_angstrom":rms,
            "stator_alternative_rmsd_angstrom":[row[0] for row in combos[1:4]],
            "stator_rotation_row_vector":rot.tolist(),"stator_translation_angstrom":shift.tolist(),
            "gamma_mapping":[rr["gamma"][0],sr["gamma"][0]],"gamma_axial_angle_degrees":gamma_angle,
            "gamma_axial_rmsd_angstrom":gamma_rms,"ring_symmetry_alternatives":alternatives,
            "ring_selection":"closest to gamma axial angle; repeated c subunits remain ambiguous",
            "beta_chain_mapping":[[a,b] for a,b in mapping if a in rr["beta"]]}
    if copy_diagnostics:
        diagnostics = copy_assignment_report(combos, ref, src, tolerance_angstrom=copy_tolerance_angstrom)
        diagnostics["ring_alternatives"] = [
            {"angle_degrees": row["angle_degrees"], "rmsd_angstrom": row["rmsd_angstrom"],
             "distance_to_gamma_degrees": row["distance_to_gamma_degrees"],
             "mapping": [{"reference": _copy_identity(ref, a), "moving": _copy_identity(src, b)}
                         for a, b in row["mapping"]]} for row in alternatives]
        result["assembly_copy_diagnostics"] = diagnostics
    return result


def prepare(cache, *, download=False, copy_diagnostics=False, copy_tolerance_angstrom=0.1):
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    client = RCSBClient(cache)
    states, records = {}, {}
    for accession,expected in lock["sha256"].items():
        record = client.fetch(accession,assembly=lock["assembly"],offline=not download)
        if record["sha256"] != expected:
            raise ValueError(f"{accession}: source hash changed")
        states[accession] = prepare_mmcif(record["path"],accession=accession,assembly=lock["assembly"])
        role_map = roles(states[accession]["chains"])
        records[accession] = {"url":record["url"],"sha256":expected,"metadata":states[accession]["metadata"],
                              "roles":role_map,"nucleotide_sites":ligand_sites(record["path"],states[accession]["chains"],role_map)}
    reference = states[lock["reference"]]
    comparisons = {key:compare(reference,state,copy_diagnostics=copy_diagnostics,
                                copy_tolerance_angstrom=copy_tolerance_angstrom)
                   for key,state in states.items() if key != lock["reference"]}
    if copy_diagnostics:
        for key, comparison in comparisons.items():
            comparison["assembly_copy_diagnostics"]["source_sha256"] = {
                lock["reference"]: records[lock["reference"]]["sha256"], key: records[key]["sha256"]}
    return {"schema_version":1,"reference":lock["reference"],"sources":records,"comparisons":comparisons,
            "limitations":["C-alpha fits use modeled residues and a fixed stator frame from alpha, beta, a and b.",
                "Threefold and eightfold symmetry leave alternative mappings; c-ring choices use gamma as a guide.",
                "Axial angles describe differences between snapshots, not observed rotation, direction or timing.",
                "The production shot uses the single 8H9T structure with illustrative motion.",
                "Nucleotide proximity uses deposited ligand centroids and nearest C-alpha atoms; it does not establish catalysis."]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache",required=True)
    parser.add_argument("--output",required=True)
    parser.add_argument("--download",action="store_true")
    parser.add_argument("--copy-diagnostics", action="store_true", help="include ranked ATP synthase copy assignments")
    parser.add_argument("--copy-tolerance-angstrom", type=float, default=0.1,
                        help="RMSD difference used to flag near ties")
    args = parser.parse_args(argv)
    atomic_json(args.output,prepare(args.cache,download=args.download,copy_diagnostics=args.copy_diagnostics,
                                    copy_tolerance_angstrom=args.copy_tolerance_angstrom))


if __name__ == "__main__":
    main()
