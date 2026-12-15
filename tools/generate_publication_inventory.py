"""Generate or check the publication inventory against the Git index.

The manifest excludes itself to avoid a self-referential digest. Hashes and
sizes describe canonical Git blob bytes, independent of checkout line endings.
Stage all intended publication changes before generating the inventory.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "PUBLISH_INVENTORY.json"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def build_inventory():
    entries = []
    for record in git("ls-files", "--stage", "-z").split(b"\0"):
        if not record:
            continue
        header, raw_path = record.split(b"\t", 1)
        mode, oid, stage = header.decode("ascii").split()
        path = raw_path.decode("utf-8")
        if stage != "0":
            raise ValueError(f"Unmerged index entry: {path}")
        if path == MANIFEST:
            continue
        if mode not in ("100644", "100755", "120000"):
            raise ValueError(f"Unsupported Git entry {mode}: {path}")
        entries.append((path, mode, oid))
    entries.sort()
    files = []
    with subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        for path, mode, oid in entries:
            proc.stdin.write((oid + "\n").encode("ascii"))
            proc.stdin.flush()
            header = proc.stdout.readline().decode("ascii").split()
            if len(header) != 3 or header[1] != "blob":
                raise ValueError(f"Expected a Git blob for {path}")
            size = int(header[2])
            remaining = size
            digest = hashlib.sha256()
            while remaining:
                chunk = proc.stdout.read(min(1024 * 1024, remaining))
                if not chunk:
                    raise EOFError(f"Incomplete Git blob for {path}")
                digest.update(chunk)
                remaining -= len(chunk)
            if proc.stdout.read(1) != b"\n":
                raise ValueError(f"Invalid Git blob separator for {path}")
            files.append({"path": path, "bytes": size, "sha256": digest.hexdigest(),
                          "git_mode": mode})
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("git cat-file failed")
    canonical = json.dumps(files, ensure_ascii=False, sort_keys=True,
                           separators=(",", ":")).encode("utf-8")
    return {
        "schema_version": 2,
        "scope": "All stage-zero Git index entries except this manifest",
        "hash_basis": "SHA-256 of canonical Git blob bytes; symlinks use link text",
        "self_excluded": MANIFEST,
        "file_count": len(files),
        "total_bytes": sum(f["bytes"] for f in files),
        "inventory_sha256": hashlib.sha256(canonical).hexdigest(),
        "files": files,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify without writing")
    args = parser.parse_args()
    expected = build_inventory()
    path = ROOT / MANIFEST
    if args.check:
        actual = json.loads(path.read_text(encoding="utf-8-sig"))
        if actual != expected:
            raise SystemExit("Publication inventory does not match the Git index")
        print(f"Verified {expected['file_count']} files ({expected['inventory_sha256']})")
    else:
        path.write_text(json.dumps(expected, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8", newline="\n")
        print(f"Wrote {expected['file_count']} files ({expected['inventory_sha256']})")


if __name__ == "__main__":
    main()
