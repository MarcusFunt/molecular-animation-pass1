"""Register local NIH 3D meshes and cellPACK result placements for Blender.

The importer never downloads assets or executes recipe code. Rights and unit
conventions are explicit inputs because they vary by asset and export.
"""

import argparse
import json
import math
import os
from pathlib import Path
import struct

from .worker import atomic_json, sha256_file


def _vector(values, length, name):
    if (not isinstance(values,list) or len(values) != length or
            any(type(x) not in (int,float) or not math.isfinite(x) for x in values)):
        raise ValueError(f"{name} must contain {length} finite numbers")
    return [float(x) for x in values]


def _mesh_format(path):
    path = Path(path)
    if path.suffix.lower() == ".glb":
        with path.open("rb") as stream:
            header = stream.read(20)
            if len(header) != 20:
                raise ValueError("truncated GLB header")
            magic,version,size,chunk_size,chunk_type = struct.unpack("<4sIIII",header)
            if (magic != b"glTF" or version != 2 or size != path.stat().st_size
                    or chunk_type != 0x4e4f534a or chunk_size > size-20):
                raise ValueError("invalid GLB 2.0 container")
            document = json.loads(stream.read(chunk_size))
            for entry in document.get("buffers",[]) + document.get("images",[]):
                uri = entry.get("uri")
                if uri and not uri.startswith("data:"):
                    raise ValueError("GLB must embed all buffers and images")
            if not document.get("meshes"):
                raise ValueError("GLB has no meshes")
        return "glb"
    if path.suffix.lower() == ".stl":
        with path.open("rb") as stream:
            header = stream.read(84)
        binary = len(header) == 84 and 84+50*struct.unpack_from("<I",header,80)[0] == path.stat().st_size
        if not binary and not header.lstrip().lower().startswith(b"solid"):
            raise ValueError("invalid STL header")
        return "stl"
    raise ValueError("only self contained GLB and STL meshes are supported")


def _asset(name, path, angstrom_per_unit, output):
    path, output = Path(path).resolve(), Path(output).resolve()
    if not isinstance(name,str) or not name or not path.is_file():
        raise ValueError("asset requires a name and an existing local file")
    if type(angstrom_per_unit) not in (int,float) or not math.isfinite(angstrom_per_unit) or angstrom_per_unit <= 0:
        raise ValueError("angstrom_per_unit must be positive and finite")
    return {"id":name,"path":os.path.relpath(path,output.parent),"format":_mesh_format(path),
            "sha256":sha256_file(path),"angstrom_per_unit":angstrom_per_unit}


def _source(provider, url, license_name, attribution):
    if any(not isinstance(s,str) or not s.strip() for s in (url,license_name,attribution)):
        raise ValueError("source URL, license and attribution are required")
    if not url.startswith("https://"):
        raise ValueError("source URL must use HTTPS")
    return {"provider":provider,"url":url,"license":license_name,"attribution":attribution}


def register_nih3d(mesh, output, *, url, license_name, attribution, angstrom_per_unit):
    asset = _asset("model",mesh,angstrom_per_unit,output)
    record = {"schema_version":1,"id":"nih3d-model","source":_source("nih3d",url,license_name,attribution),
        "assets":[asset],"instances":[{"asset_id":"model","position_angstrom":[0,0,0],
                                       "rotation_wxyz":[1,0,0,0]}]}
    atomic_json(output,record)
    return record


def register_cellpack(result, asset_map, output, *, url, license_name, attribution, angstrom_per_unit):
    """Read cellPACK serializedRecipe results with WXYZ quaternions.

    The caller must confirm a right handed, non transposed quaternion export.
    Fibers and matrix rotations are rejected instead of silently reinterpreted.
    """
    result = Path(result).resolve()
    if type(angstrom_per_unit) not in (int,float) or not math.isfinite(angstrom_per_unit) or angstrom_per_unit <= 0:
        raise ValueError("position angstrom_per_unit must be positive and finite")
    data = json.loads(result.read_text(encoding="utf-8"))
    assets, instances, used = [], [], set()
    def visit(node):
        if isinstance(node,dict):
            if "results" in node and "name" in node:
                name = node["name"]
                if node.get("nbCurve",0):
                    raise ValueError("cellPACK fibers require a separate curve importer")
                if name not in asset_map:
                    raise ValueError(f"missing mesh mapping for cellPACK ingredient {name}")
                if name not in used:
                    entry = asset_map[name]
                    mesh = Path(entry["path"])
                    if not mesh.is_absolute():
                        mesh = result.parent/mesh
                    assets.append(_asset(name,mesh,entry["angstrom_per_unit"],output))
                    used.add(name)
                for row in node["results"]:
                    if not isinstance(row,list) or len(row) != 2:
                        raise ValueError("cellPACK placement must be [position, quaternion]")
                    p = _vector(row[0],3,"position")
                    q = _vector(row[1],4,"WXYZ quaternion")
                    norm = math.sqrt(sum(x*x for x in q))
                    if abs(norm-1) > 1e-3:
                        raise ValueError("cellPACK quaternion must have unit length")
                    instances.append({"asset_id":name,"position_angstrom":[x*angstrom_per_unit for x in p],
                                      "rotation_wxyz":[x/norm for x in q]})
                return
            for value in node.values():
                visit(value)
        elif isinstance(node,list):
            for value in node:
                visit(value)
    visit(data)
    if not instances:
        raise ValueError("no cellPACK ingredient placements found")
    source = _source("cellpack",url,license_name,attribution)
    source["result_sha256"] = sha256_file(result)
    source["convention"] = "right handed WXYZ quaternions; Blender local mesh coordinates"
    record = {"schema_version":1,"id":"cellpack-placement","source":source,
              "assets":assets,"instances":instances}
    atomic_json(output,record)
    return record


def load_import_manifest(path, expected_sha256):
    path = Path(path).resolve()
    if not path.is_file() or sha256_file(path) != expected_sha256:
        raise ValueError("import manifest is missing or hash mismatched")
    data = json.loads(path.read_text(encoding="utf-8"))
    if set(data) != {"schema_version","id","source","assets","instances"} or data["schema_version"] != 1:
        raise ValueError("unsupported import manifest")
    assets = {}
    for asset in data["assets"]:
        if set(asset) != {"id","path","format","sha256","angstrom_per_unit"} or asset["id"] in assets:
            raise ValueError("invalid import asset")
        p = (path.parent/asset["path"]).resolve()
        if not p.is_file() or sha256_file(p) != asset["sha256"] or _mesh_format(p) != asset["format"]:
            raise ValueError("import mesh is missing or hash mismatched")
        scale = asset["angstrom_per_unit"]
        if type(scale) not in (int,float) or not math.isfinite(scale) or scale <= 0:
            raise ValueError("invalid import scale")
        assets[asset["id"]] = {**asset,"path":str(p)}
    for instance in data["instances"]:
        if set(instance) != {"asset_id","position_angstrom","rotation_wxyz"} or instance["asset_id"] not in assets:
            raise ValueError("invalid import instance")
        _vector(instance["position_angstrom"],3,"position")
        q = _vector(instance["rotation_wxyz"],4,"quaternion")
        if abs(sum(x*x for x in q)-1) > .003:
            raise ValueError("invalid import quaternion")
    if not assets or not data["instances"]:
        raise ValueError("empty import manifest")
    return {**data,"assets":assets}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command",required=True)
    for kind in ("nih3d","cellpack"):
        p = sub.add_parser(kind)
        p.add_argument("--input",required=True)
        p.add_argument("--output",required=True)
        p.add_argument("--url",required=True)
        p.add_argument("--license",required=True)
        p.add_argument("--attribution",required=True)
        p.add_argument("--angstrom-per-unit",type=float,required=True)
        if kind == "cellpack":
            p.add_argument("--assets",required=True,help="JSON map of ingredient names to path and angstrom_per_unit")
            p.add_argument("--confirm-wxyz-right-handed",action="store_true",required=True)
    a = parser.parse_args(argv)
    kw = dict(url=a.url,license_name=a.license,attribution=a.attribution,angstrom_per_unit=a.angstrom_per_unit)
    if a.command == "nih3d":
        register_nih3d(a.input,a.output,**kw)
    else:
        register_cellpack(a.input,json.loads(Path(a.assets).read_text(encoding="utf-8")),a.output,**kw)
    print(a.output)


if __name__ == "__main__":
    main()
