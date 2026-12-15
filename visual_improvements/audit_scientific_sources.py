"""Recheck the recorded fixture identities and F02/F06 source mapping."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from Bio.PDB import MMCIFParser, PDBParser, Superimposer
from Bio.SeqUtils import seq1
import MDAnalysis as mda
from MDAnalysis.lib.distances import minimize_vectors


def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--run",type=Path,required=True)
    a=p.parse_args()
    provenance=json.loads((a.root/"manifests/fixture-provenance.json").read_text(encoding="utf-8-sig"))
    files={}
    for key, entry in provenance.items():
        files[key]=[]
        for item in entry["files"]:
            f=a.root/Path(item["path"].replace("\\","/"))
            actual=sha(f)
            assert actual.lower()==item["sha256"].lower(), f"Hash mismatch {f}"
            files[key].append({"path":item["path"],"sha256":actual,"bytes":f.stat().st_size})
    parser=MMCIFParser(QUIET=True)
    chains=[parser.get_structure(str(i),str(a.root/"assets"/name))[0]["A"]
            for i,name in enumerate(("4AKE.cif","1AKE.cif"))]
    def atoms(chain):
        return {(r.id[1],x.name):x for r in chain if r.id[0]==" " for x in r
                if x.element not in ("H","D") and x.is_disordered()!=2}
    A,B=map(atoms,chains)
    keys=sorted(set(A)&set(B))
    for k in keys:
        assert A[k].get_parent().resname==B[k].get_parent().resname, k
    core=[k for k in keys if k[1]=="CA" and
          (1<=k[0]<=29 or 60<=k[0]<=121 or 160<=k[0]<=214)]
    sup=Superimposer()
    sup.set_atoms([A[k] for k in core],[B[k] for k in core])
    rot,trans=sup.rotran
    x=np.array([A[k].coord for k in keys])
    y=np.array([B[k].coord@rot+trans for k in keys])
    src=np.load(a.root/"assets/adk_relaxed_heavy.npz",allow_pickle=False)
    assert list(zip(src["residue"].tolist(),src["atom"].tolist()))==keys
    z=src["coordinates"]
    endpoint_error=float(max(np.max(abs(z[0]-x)),np.max(abs(z[-1]-y))))
    assert endpoint_error<1e-4,endpoint_error
    q=np.load(a.run/"data/adk_display_refined.npz",allow_pickle=False)["coordinates"]
    index={k:i for i,k in enumerate(keys)}
    domains={}
    for label,lo,hi in [("core",1,214),("NMP",30,59),("LID",122,159)]:
        ks=[k for k in core] if label=="core" else [k for k in keys if k[1]=="CA" and lo<=k[0]<=hi]
        ix=[index[k] for k in ks]
        domains[label]={"sites":len(ix),"endpoint_rms_displacement_A":
                        float(np.sqrt(np.mean(np.sum((y[ix]-x[ix])**2,axis=1))))}
    linkers={}
    for r in (29,59,121,159):
        i,j=index[(r,"C")],index[(r+1,"N")]
        lengths=np.linalg.norm(q[:,i]-q[:,j],axis=1)
        linkers[str(r)]= {"reference_A":float(lengths[0]),"min_A":float(lengths.min()),
                         "max_A":float(lengths.max()),"max_change_fraction":
                         float(np.max(abs(lengths-lengths[0])/lengths[0]))}
    ca=[index[k] for k in keys if k[1]=="CA"]
    f02={"matched_heavy_atoms":len(keys),"core_alignment_sites":len(core),
         "core_rmsd_A":float(sup.rms),"rotation_row_vector":rot.tolist(),
         "translation_A":trans.tolist(),"endpoint_coordinate_max_error_A":endpoint_error,
         "unmatched_open":len(set(A)-set(B)),"unmatched_bound":len(set(B)-set(A)),
         "disordered_open":sum(x.is_disordered()!=0 for x in A.values()),
         "disordered_bound":sum(x.is_disordered()!=0 for x in B.values()),
         "domains":domains,"linker_peptide_bonds":linkers,
         "max_adjacent_CA_A":float(np.linalg.norm(np.diff(q[:,ca],axis=0),axis=2).max()),
         "exclusions":"Chain A standard residues, shared heavy atom names, no ligands or hydrogens. Alternate conformers use Biopython selected atom."}
    folder=a.root/"assets/chignolin"
    u=mda.Universe(str(folder/"nvt_prod_2.tpr"),str(folder/"nvt_prod_2.xtc"))
    ca=u.select_atoms("protein and name CA")
    ref=next(iter(PDBParser(QUIET=True).get_structure("ref",folder/"5awl.pdb")))
    rr=[r for r in next(ref.get_chains()) if "CA" in r]
    assert "".join(seq1(r.resname) for r in ca.residues)=="".join(seq1(r.resname) for r in rr)
    R=np.array([r["CA"].coord for r in rr],dtype=float)
    pairs=[(i,j) for i in range(len(R)) for j in range(i+3,len(R)) if np.linalg.norm(R[i]-R[j])<8]
    values=[]
    for frame in np.rint(np.linspace(0,150,24)).astype(int):
        ts=u.trajectory[int(frame)]
        pos=ca.positions.astype(float)
        dx=minimize_vectors(np.diff(pos,axis=0),ts.dimensions)
        pos=np.vstack((pos[0],pos[0]+np.cumsum(dx,axis=0)))
        centered=pos-pos.mean(0)
        U,S,V=np.linalg.svd(centered.T@(R-R.mean(0)))
        D=np.eye(3);D[-1,-1]=np.linalg.det(U@V)
        aligned=centered@(U@D@V)+R.mean(0)
        values.append({"frame":int(frame),"time_ps":float(ts.time),
             "rmsd_A":float(np.sqrt(np.mean(np.sum((aligned-R)**2,axis=1)))),
             "native_contacts":int(sum(np.linalg.norm(pos[i]-pos[j])<8 for i,j in pairs))})
    stored=json.loads((a.root/"reports/chignolin-segment.json").read_text(encoding="utf-8-sig"))
    assert max(abs(v["rmsd_A"]-s["rmsd_A"]) for v,s in zip(values,stored["samples"]))<1e-5
    assert max(abs(v["native_contacts"]/len(pairs)-s["native_contact_fraction"])
               for v,s in zip(values,stored["samples"]))<1e-8
    result={"fixture_hashes":files,"F02":f02,"F06":{"reference_contacts":len(pairs),
             "samples":values,"source_frame_spacing":"See time_ps per sample",
             "limits":"One selected event, ten C-alpha sites, no general folding rate."}}
    (a.run/"scientific-source-audit.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print("Source hashes, F02 mapping and F06 source samples verified")


if __name__=="__main__":
    main()
