"""Draw equally scaled top and side views of the four fitted ATP synthase states."""

import argparse
import json
from pathlib import Path

import numpy as np

from .atp_states import LOCK, roles, xyz
from .mmcif import prepare_mmcif
from .rcsb import RCSBClient
from .worker import atomic_json, sha256_file


def draw(cache, comparison, output, *, download=False):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    from matplotlib.lines import Line2D

    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    report = json.loads(Path(comparison).read_text(encoding="utf-8"))
    if report["reference"] != lock["reference"]:
        raise ValueError("comparison reference does not match the state lock")
    client = RCSBClient(cache)
    states = {}
    for accession,expected in lock["sha256"].items():
        source = client.fetch(accession,assembly=lock["assembly"],offline=not download)
        if source["sha256"] != expected or report["sources"][accession]["sha256"] != expected:
            raise ValueError(f"{accession}: source hash mismatch")
        states[accession] = prepare_mmcif(source["path"],accession=accession,assembly=lock["assembly"])["chains"]
    ref = states[lock["reference"]]
    rr = roles(ref)
    ring = np.asarray([xyz(ref[c]).mean(axis=0) for c in rr["ring"]])
    center = ring.mean(axis=0)
    _,_,vh = np.linalg.svd(ring-center)
    z = vh[-1]
    if np.dot(xyz(ref[rr["gamma"][0]]).mean(axis=0)-center,z) < 0:
        z = -z
    x = ring[0]-center
    x -= z*np.dot(x,z)
    x /= np.linalg.norm(x)
    basis = np.column_stack((x,np.cross(z,x),z))
    palette = {"alpha":"#377ca4","beta":"#2c9b8e","gamma":"#e5ad38","ring":"#df693b","other":"#a7aeb7"}
    traces, bounds = {}, []
    for accession,chains in states.items():
        role_map = roles(chains)
        assigned = {c:role for role in ("alpha","beta","gamma","ring") for c in role_map[role]}
        transform = report["comparisons"].get(accession)
        rot = np.asarray(transform["stator_rotation_row_vector"]) if transform else np.eye(3)
        shift = np.asarray(transform["stator_translation_angstrom"]) if transform else np.zeros(3)
        traces[accession] = []
        for chain_id,chain in chains.items():
            if "polypeptide" not in chain["polymer_type"]:
                continue
            coords = (xyz(chain) @ rot+shift-center) @ basis
            bounds.append(coords)
            segments = []
            for i in range(len(coords)-1):
                a,b = chain["residues"][i:i+2]
                if int(b["label_seq_id"]) == int(a["label_seq_id"])+1 and np.linalg.norm(coords[i+1]-coords[i]) < 4.8:
                    segments.append([coords[i],coords[i+1]])
            if segments:
                traces[accession].append((assigned.get(chain_id,"other"),np.asarray(segments)))
    points = np.concatenate(bounds)
    extent = [(float(points[:,i].min())-8,float(points[:,i].max())+8) for i in range(3)]
    fig,axes = plt.subplots(2,4,figsize=(16,8),layout="constrained")
    for column,accession in enumerate(states):
        for row,vertical in enumerate((1,2)):
            ax = axes[row,column]
            for role,segments in traces[accession]:
                ax.add_collection(LineCollection(segments[:,:,[0,vertical]],colors=palette[role],
                                                  linewidths=0.8 if role=="other" else 1.15,alpha=.8))
            ax.set_xlim(extent[0]); ax.set_ylim(extent[vertical]); ax.set_aspect("equal")
            ax.set_title(f"{accession} · {'top' if row==0 else 'side'}",fontsize=11)
            ax.set_xlabel("X (Å)"); ax.set_ylabel(("Y" if row==0 else "Z")+" (Å)")
            ax.grid(alpha=.15)
    fig.legend([Line2D([0],[0],color=c,lw=2) for c in palette.values()],list(palette),
               loc="outside lower center",ncol=5,frameon=False)
    fig.suptitle("ATP synthase snapshots in the 8H9T stator frame",fontsize=15)
    output = Path(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(output,dpi=150)
    plt.close(fig)
    record = {"schema_version":1,"figure_sha256":sha256_file(output),
              "comparison_sha256":sha256_file(comparison),"source_sha256":lock["sha256"],
              "matplotlib":matplotlib.__version__,"view":"fixed orthographic top and side C-alpha traces",
              "limitations":"Snapshots share a fitted frame; the image does not establish a trajectory."}
    atomic_json(output.with_suffix(".json"),record)
    return record


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("cache","comparison","output"):
        p.add_argument("--"+name,required=True)
    p.add_argument("--download",action="store_true")
    a = p.parse_args(argv)
    draw(a.cache,a.comparison,a.output,download=a.download)

if __name__ == "__main__":
    main()
