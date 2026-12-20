#!/usr/bin/env python3
"""Stage A2: rewrite the GLB's JSON chunk so node names are the deterministic Blender object names from
assembly.json and every node/mesh/scene carries provenance in `extras` (Blender imports extras as custom
properties). Stdlib only; the BIN chunk is streamed, never loaded.

  python annotate_glb.py --raw raw.glb --assembly assembly.json --out X.glb [--meta '{...}']
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import struct
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TOOL_VERSION, load_json, log  # noqa: E402

GLB_MAGIC = 0x46546C67
CHUNK_JSON = 0x4E4F534A
ENTRY_RE = re.compile(r"\[(\d+(?::\d+)+)\]\s*$")


class MappingError(RuntimeError):
    pass


def read_glb_header(fp):
    magic, version, _total = struct.unpack("<III", fp.read(12))
    if magic != GLB_MAGIC or version != 2:
        raise ValueError("not a glTF 2.0 binary")
    ln, ctype = struct.unpack("<II", fp.read(8))
    if ctype != CHUNK_JSON:
        raise ValueError("first chunk is not JSON")
    j = json.loads(fp.read(ln).decode("utf-8"))
    return j, 20 + ln


def write_glb(out_path: Path, j: dict, src_fp, bin_start: int) -> None:
    body = json.dumps(j, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    body += b" " * (-len(body) % 4)
    src_fp.seek(0, 2)
    rest = src_fp.tell() - bin_start
    src_fp.seek(bin_start)
    tmp = out_path.with_name(out_path.name + ".tmp")
    with open(tmp, "wb") as o:
        o.write(struct.pack("<III", GLB_MAGIC, 2, 12 + 8 + len(body) + rest))
        o.write(struct.pack("<II", len(body), CHUNK_JSON))
        o.write(body)
        shutil.copyfileobj(src_fp, o, 8 << 20)
    os.replace(tmp, out_path)


def _accessor_bytes(gltf: dict, fp, bin_start: int, acc_idx: int) -> bytes:
    acc = gltf["accessors"][acc_idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    comp = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}[acc["componentType"]]
    n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[acc["type"]]
    length = acc["count"] * comp * n
    fp.seek(bin_start + 8 + bv.get("byteOffset", 0) + acc.get("byteOffset", 0))  # +8 skips the BIN chunk header
    return fp.read(length)


def dedupe_meshes(gltf: dict, fp, bin_start: int, report: dict) -> None:
    """OCC writes one glTF mesh per node even for repeated products; merge meshes that belong to the same
    product and have byte-identical POSITION/indices data so importers share mesh data (true instancing)."""
    nodes, meshes = gltf.get("nodes", []), gltf.get("meshes", [])
    canon: dict[str, int] = {}
    remap: dict[int, int] = {}
    sig_cache: dict[int, bytes] = {}

    def signature(mi: int) -> bytes:
        if mi not in sig_cache:
            h = __import__("hashlib").sha1()
            for prim in meshes[mi].get("primitives", []):
                for key in ("POSITION", "NORMAL"):
                    if key in prim.get("attributes", {}):
                        h.update(_accessor_bytes(gltf, fp, bin_start, prim["attributes"][key]))
                if "indices" in prim:
                    h.update(_accessor_bytes(gltf, fp, bin_start, prim["indices"]))
                h.update(str(prim.get("material")).encode())
            sig_cache[mi] = h.digest()
        return sig_cache[mi]

    for gn in nodes:
        if "mesh" not in gn or "extras" not in gn or "product_entry" not in gn["extras"]:
            continue
        pe, mi = gn["extras"]["product_entry"], gn["mesh"]
        if pe in canon and canon[pe] != mi:
            if signature(canon[pe]) == signature(mi):
                remap[mi] = canon[pe]
            else:
                report.setdefault("dedupe_mismatch", []).append([pe, canon[pe], mi])
        else:
            canon.setdefault(pe, mi)
    if not remap:
        report["meshes_merged"] = 0
        return
    keep = [i for i in range(len(meshes)) if i not in remap]
    new_index = {old: new for new, old in enumerate(keep)}
    for gn in nodes:
        if "mesh" in gn:
            gn["mesh"] = new_index[remap.get(gn["mesh"], gn["mesh"])]
    gltf["meshes"] = [meshes[i] for i in keep]
    report["meshes_merged"] = len(remap)
    report["meshes"] = len(gltf["meshes"])


def annotate(gltf: dict, assembly: dict, meta: dict) -> dict:
    nodes = gltf.get("nodes", [])
    by_path = {n["path"]: n for n in assembly["nodes"]}
    products = assembly["products"]
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get("children", []):
            parent[c] = i
    entry_cache: dict[int, str | None] = {}

    def entry_of(i):
        if i not in entry_cache:
            m = ENTRY_RE.search(nodes[i].get("name", ""))
            entry_cache[i] = m.group(1) if m else None
        return entry_cache[i]

    path_cache: dict[int, str | None] = {}

    def path_of(i):
        if i in path_cache:
            return path_cache[i]
        e = entry_of(i)
        if e is None:
            path_cache[i] = None
        elif i in parent and path_of(parent[i]) is not None:
            path_cache[i] = f"{path_of(parent[i])}/{e}"
        else:
            path_cache[i] = e
        return path_cache[i]

    report = {"nodes": len(nodes), "mapped": 0, "synthetic": 0, "unmapped": [], "meshes": len(gltf.get("meshes", [])),
              "missing_mesh_paths": [], "instancing_conflicts": []}
    mesh_product: dict[int, str] = {}
    for i, gn in enumerate(nodes):
        p = path_of(i)
        an = by_path.get(p) if p else None
        if an is None:
            if "mesh" not in gn and entry_of(i) is None:
                gn["extras"] = {"synthetic": True}
                report["synthetic"] += 1
                continue
            report["unmapped"].append(gn.get("name"))
            continue
        gn["name"] = an["object_name"]
        gn["extras"] = {"object_name": an["object_name"], "part_number": an["part_number"],
                        "instance_name": an["instance_name"], "xcaf_path": an["path"], "xcaf_entry": an["entry"],
                        "product_entry": an["product"], "instance_index": an["instance_index"], "depth": an["depth"],
                        "kind": "assembly" if an["is_assembly"] else "part"}
        report["mapped"] += 1
        prod = products[an["product"]]
        if "mesh" in gn:
            m = gn["mesh"]
            prev = mesh_product.get(m)
            if prev is None:
                mesh_product[m] = an["product"]
            elif prev != an["product"]:
                report["instancing_conflicts"].append([m, prev, an["product"]])
        elif not an["is_assembly"] and prod["triangles"] > 0:
            report["missing_mesh_paths"].append(an["path"])
    for m, pe in mesh_product.items():
        gm = gltf["meshes"][m]
        gm["name"] = products[pe]["name"]
        gm["extras"] = {"part_number": products[pe]["name"], "product_entry": pe}
    scenes = gltf.setdefault("scenes", [{}])
    scenes[0]["extras"] = {"step2blend": TOOL_VERSION, **meta}
    asset = gltf.setdefault("asset", {"version": "2.0"})
    asset["generator"] = (asset.get("generator", "") + f" + step2blend {TOOL_VERSION}").strip(" +")
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True, type=Path)
    ap.add_argument("--assembly", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--meta", default="{}")
    a = ap.parse_args(argv)
    assembly = load_json(a.assembly)
    meta = json.loads(a.meta)
    meta.setdefault("source_step", assembly["source_step"])
    meta.setdefault("source_sha256", assembly["source_sha256"])
    with open(a.raw, "rb") as fp:
        j, bin_start = read_glb_header(fp)
        rep = annotate(j, assembly, meta)
        dedupe_meshes(j, fp, bin_start, rep)
        log(f"instancing: merged {rep.get('meshes_merged', 0)} duplicate meshes -> {rep['meshes']} unique"
            + (f"; {len(rep['dedupe_mismatch'])} same-product meshes differed (kept separate)" if rep.get("dedupe_mismatch") else ""), "annotate")
        log(f"annotate: {rep['mapped']}/{rep['nodes']} nodes mapped, {rep['meshes']} meshes, "
            f"{len(rep['unmapped'])} unmapped, {len(rep['missing_mesh_paths'])} parts missing mesh, "
            f"{len(rep['instancing_conflicts'])} instancing conflicts", "annotate")
        if rep["unmapped"]:
            log(f"unmapped node names (first 10): {rep['unmapped'][:10]}", "annotate")
            raise MappingError("glTF nodes could not be mapped to assembly.json")
        if rep["missing_mesh_paths"]:
            log(f"missing meshes (first 10): {rep['missing_mesh_paths'][:10]}", "annotate")
            raise MappingError("parts with triangles have no glTF mesh")
        write_glb(a.out, j, fp, bin_start)
    log(f"annotated GLB written: {a.out} ({a.out.stat().st_size/1e6:.1f} MB)", "annotate")
    return 0


if __name__ == "__main__":
    sys.exit(main())
