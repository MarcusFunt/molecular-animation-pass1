"""Collect PDB entry metadata from original asymmetric unit files."""

import argparse
from io import StringIO
import json
from pathlib import Path

from .rcsb import RCSBClient
from .worker import atomic_json


def assess(cache, lock_path, output, *, download=False):
    from Bio.PDB.MMCIF2Dict import MMCIF2Dict
    lock = json.loads(Path(lock_path).read_text(encoding="utf-8"))
    client, entries = RCSBClient(cache), {}
    for key, row in lock.items():
        accession = row["accession"]
        if accession in entries:
            continue
        record = client.fetch(accession,offline=not download)
        text = Path(record["path"]).read_text(encoding="utf-8")
        atom = text.find("\n_atom_site.")
        start = text.rfind("\nloop_",0,atom)
        if atom < 0 or start < 0:
            raise ValueError(f"{accession}: cannot isolate mmCIF metadata")
        cif = MMCIF2Dict(StringIO(text[:start]+"\n"))
        keys = {k.lower():k for k in cif}
        def values(name):
            v = cif.get(keys.get(name.lower(),name),[])
            return v if isinstance(v,list) else [v]
        def clean(name):
            return [x for x in values(name) if x not in (".","?")]
        organisms = {}
        for prefix,field in (("_entity_src_gen","pdbx_gene_src_scientific_name"),
                             ("_entity_src_nat","pdbx_organism_scientific"),
                             ("_pdbx_entity_src_syn","organism_scientific")):
            for entity,organism in zip(values(prefix+".entity_id"),values(prefix+"."+field)):
                if organism not in (".","?"):
                    organisms.setdefault(entity,[]).append(organism)
        descriptions = dict(zip(values("_entity.id"),values("_entity.pdbx_description")))
        entries[accession] = {"title":clean("_struct.title"),"methods":clean("_exptl.method"),
            "resolution_angstrom":clean("_refine.ls_d_res_high")+clean("_em_3d_reconstruction.resolution"),
            "citation_title":clean("_citation.title")[:1],"citation_doi":clean("_citation.pdbx_database_id_DOI")[:1],
            "entities":[{"id":e,"description":descriptions.get(e,""),"organisms":sorted(set(org))}
                        for e,org in sorted(organisms.items())],
            "metadata_source_url":record["url"],"metadata_source_sha256":record["sha256"],
            "rights_url":"https://www.rcsb.org/pages/usage-policy"}
    result = {"schema_version":1,"entries":entries,
        "note":"Metadata comes from asymmetric unit files; shot coordinates may use generated biological assemblies."}
    atomic_json(output,result)
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache",required=True)
    p.add_argument("--lock",default="manifests/pass2-pdb-lock.json")
    p.add_argument("--output",required=True)
    p.add_argument("--download",action="store_true")
    a = p.parse_args(argv)
    assess(a.cache,a.lock,a.output,download=a.download)


if __name__ == "__main__":
    main()
