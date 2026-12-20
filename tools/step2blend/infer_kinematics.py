#!/usr/bin/env python3
"""Infer kinematic candidates from a STEP assembly (OCP only): clustered cylinder axes across parts,
bbox contact graph, fastener candidates, and group suggestions from the assembly tree.

  python infer_kinematics.py --step X.stp --assembly X.step2blend/assembly.json --out X.step2blend/kinematics-candidates.json

Output coordinates: metres, glTF frame (Y up): (x, y, z)_gltf = (x_mm, z_mm, -y_mm) / 1000.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import dump_json, load_json, log  # noqa: E402

from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepGProp import BRepGProp
from OCP.Bnd import Bnd_Box
from OCP.GProp import GProp_GProps
from OCP.GeomAbs import GeomAbs_SurfaceType
from OCP.TopAbs import TopAbs_ShapeEnum
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ShapeTool

from step_to_gltf import TDF_LabelSequence, label_entry, read_step  # noqa: E402

MIN_RADIUS_MM = 3.0
MIN_AREA_MM2 = 60.0
ANG_TOL = math.radians(1.0)
LINE_TOL_MM = 2.0


def to_gltf(v_mm):
    return [v_mm[0] / 1000.0, v_mm[2] / 1000.0, -v_mm[1] / 1000.0]


def to_gltf_dir(d):
    return [d[0], d[2], -d[1]]


def mat_apply(m, p):
    return [m[i][0] * p[0] + m[i][1] * p[1] + m[i][2] * p[2] + m[i][3] for i in range(3)]


def mat_rot(m, d):
    return [m[i][0] * d[0] + m[i][1] * d[1] + m[i][2] * d[2] for i in range(3)]


def norm(v):
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


def product_axes(shape):
    """Cylindrical faces of one product shape (product-local mm): list of dicts with axis point/dir, radius, area, t-extent."""
    out = []
    ex = TopExp_Explorer(shape, TopAbs_ShapeEnum.TopAbs_FACE)
    while ex.More():
        face = TopoDS.Face_s(ex.Current())
        ex.Next()
        try:
            ad = BRepAdaptor_Surface(face)
            if ad.GetType() != GeomAbs_SurfaceType.GeomAbs_Cylinder:
                continue
            cyl = ad.Cylinder()
            r = cyl.Radius()
            if r < MIN_RADIUS_MM:
                continue
            props = GProp_GProps()
            BRepGProp.SurfaceProperties_s(face, props)
            area = props.Mass()
            if area < MIN_AREA_MM2:
                continue
            ax = cyl.Axis()
            p = ax.Location()
            d = ax.Direction()
            p = [p.X(), p.Y(), p.Z()]
            d = [d.X(), d.Y(), d.Z()]
            b = Bnd_Box()
            BRepBndLib.Add_s(face, b, False)
            mn, mx = b.CornerMin(), b.CornerMax()
            corners = [[x, y, z] for x in (mn.X(), mx.X()) for y in (mn.Y(), mx.Y()) for z in (mn.Z(), mx.Z())]
            ts = [sum((c[i] - p[i]) * d[i] for i in range(3)) for c in corners]
            out.append({"p": p, "d": d, "r": r, "area": area, "t0": min(ts), "t1": max(ts)})
        except Exception:  # noqa
            continue
    # merge coaxial faces inside the product
    merged = []
    for a in out:
        for m in merged:
            if _coaxial(a["p"], a["d"], m["p"], m["d"]) and abs(a["r"] - m["r"]) < 0.05 * max(a["r"], 1):
                m["area"] += a["area"]
                m["t0"], m["t1"] = min(m["t0"], a["t0"]), max(m["t1"], a["t1"])
                m["faces"] += 1
                break
        else:
            merged.append({**a, "faces": 1})
    return merged


def _coaxial(p1, d1, p2, d2):
    dot = abs(sum(a * b for a, b in zip(d1, d2)))
    if dot < math.cos(ANG_TOL):
        return False
    w = [p2[i] - p1[i] for i in range(3)]
    t = sum(w[i] * d1[i] for i in range(3))
    dist = math.sqrt(sum((w[i] - t * d1[i]) ** 2 for i in range(3)))
    return dist < LINE_TOL_MM


def canonical(p, d):
    d = norm(d)
    # sign-normalise direction
    for c in d:
        if abs(c) > 1e-9:
            if c < 0:
                d = [-x for x in d]
            break
    t = sum(p[i] * d[i] for i in range(3))
    p0 = [p[i] - t * d[i] for i in range(3)]
    return p0, d


def cluster_world_axes(axes):
    clusters = []
    for a in axes:
        p0, d = canonical(a["p"], a["d"])
        for c in clusters:
            if _coaxial(p0, d, c["p0"], c["d"]):
                c["members"].append(a)
                break
        else:
            clusters.append({"p0": p0, "d": d, "members": [a]})
    out = []
    for c in clusters:
        parts = sorted({m["part"] for m in c["members"]})
        prods = sorted({m["product"] for m in c["members"]})
        area = sum(m["area"] for m in c["members"])
        rmax = max(m["r"] for m in c["members"])
        # extent along axis (world t relative to p0)
        ts = []
        for m in c["members"]:
            base = sum((m["p"][i] - c["p0"][i]) * c["d"][i] for i in range(3))
            sgn = 1 if sum(m["d"][i] * c["d"][i] for i in range(3)) > 0 else -1
            ts += [base + sgn * m["t0"], base + sgn * m["t1"]]
        t0, t1 = min(ts), max(ts)
        mid = [c["p0"][i] + (t0 + t1) / 2 * c["d"][i] for i in range(3)]
        vertical = abs(c["d"][2]) > 0.985
        out.append({"origin_m": to_gltf(mid), "axis": to_gltf_dir(c["d"]), "vertical": vertical,
                    "length_m": round((t1 - t0) / 1000, 4), "radius_max_m": round(rmax / 1000, 4),
                    "area_m2": round(area / 1e6, 5), "parts": parts, "products": prods,
                    "radii_mm": sorted({round(m["r"], 1) for m in c["members"]})[:8],
                    "score": round(len(parts) * area / 1e6 * (1 + rmax / 100), 4)})
    out.sort(key=lambda x: -x["score"])
    return out


def world_bboxes(assembly):
    prods = assembly["products"]
    boxes = {}
    for n in assembly["nodes"]:
        if n["is_assembly"]:
            continue
        bb = prods[n["product"]]["bbox_mm"]
        if not bb:
            continue
        corners = [[x, y, z] for x in (bb[0], bb[3]) for y in (bb[1], bb[4]) for z in (bb[2], bb[5])]
        w = [mat_apply(n["world_trsf_mm"], c) for c in corners]
        boxes[n["object_name"]] = [min(c[i] for c in w) for i in range(3)] + [max(c[i] for c in w) for i in range(3)]
    return boxes


def contacts(boxes, tol=1.0):
    items = sorted(boxes.items(), key=lambda kv: kv[1][0])
    edges = []
    for i, (na, a) in enumerate(items):
        for nb, b in items[i + 1:]:
            if b[0] > a[3] + tol:
                break
            if a[1] - tol <= b[4] and b[1] - tol <= a[4] and a[2] - tol <= b[5] and b[2] - tol <= a[5]:
                edges.append([na, nb])
    return edges


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", required=True, type=Path)
    ap.add_argument("--assembly", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--top", type=int, default=120)
    a = ap.parse_args(argv)
    t0 = time.time()
    assembly = load_json(a.assembly)
    prods = assembly["products"]
    doc = read_step(a.step, False)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    log(f"STEP read in {time.time()-t0:.0f}s; scanning cylindrical faces", "axes")
    # map product entry -> label via GetShapes
    seq = TDF_LabelSequence()
    st.GetShapes(seq)
    labels = {label_entry(seq.Value(i)): seq.Value(i) for i in range(1, seq.Length() + 1)}
    per_product = {}
    n_faces = 0
    for pe, p in prods.items():
        if p["is_assembly"] or p["triangles"] == 0 or pe not in labels:
            continue
        axes = product_axes(XCAFDoc_ShapeTool.GetShape_s(labels[pe]))
        n_faces += sum(x["faces"] for x in axes)
        per_product[pe] = axes
    log(f"{n_faces} cylindrical faces on {sum(1 for v in per_product.values() if v)} products", "axes")
    world_axes = []
    for n in assembly["nodes"]:
        if n["is_assembly"] or n["product"] not in per_product:
            continue
        m = n["world_trsf_mm"]
        for ax in per_product[n["product"]]:
            world_axes.append({"p": mat_apply(m, ax["p"]), "d": norm(mat_rot(m, ax["d"])), "r": ax["r"], "area": ax["area"],
                               "t0": ax["t0"], "t1": ax["t1"], "part": n["object_name"], "product": n["part_number"]})
    clusters = cluster_world_axes(world_axes)
    log(f"{len(world_axes)} world axes -> {len(clusters)} clusters", "axes")
    boxes = world_bboxes(assembly)
    edges = contacts(boxes)
    deg = defaultdict(int)
    for x, y in edges:
        deg[x] += 1
        deg[y] += 1
    log(f"contact graph: {len(edges)} edges over {len(boxes)} parts", "contacts")
    fasteners = []
    for n in assembly["nodes"]:
        if n["is_assembly"]:
            continue
        p = prods[n["product"]]
        bb = p["bbox_mm"]
        if not bb or p["instances"] < 6:
            continue
        size = max(bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2])
        if size <= 40 and p["triangles"] <= 3000:
            fasteners.append(n["object_name"])
    suggestions = []
    for n in assembly["nodes"]:
        if n["is_assembly"] and 1 <= n["depth"] <= 3:
            members = [m["object_name"] for m in assembly["nodes"] if m["path"].startswith(n["path"] + "/") and not m["is_assembly"]]
            if len(members) >= 5:
                bbs = [boxes[m] for m in members if m in boxes]
                wb = [min(b[i] for b in bbs) for i in range(3)] + [max(b[i] for b in bbs) for i in range(3)] if bbs else None
                suggestions.append({"group": n["object_name"], "depth": n["depth"], "parts": len(members),
                                    "bbox_m": [round(v / 1000, 3) for v in wb] if wb else None})
    out = {"model": assembly["source_step"], "frame": "gltf_Yup_metres",
           "axes": clusters[:a.top], "axes_total": len(clusters),
           "contacts": edges, "fastener_candidates": sorted(set(fasteners)),
           "group_suggestions": suggestions, "elapsed_s": round(time.time() - t0, 1)}
    dump_json(out, a.out)
    log(f"written {a.out} ({a.out.stat().st_size/1e6:.1f} MB) in {time.time()-t0:.0f}s", "done")
    print("top axes:")
    for c in clusters[:12]:
        print(f"  score={c['score']:8.3f} vert={c['vertical']!s:5s} r_max={c['radius_max_m']:.3f} m len={c['length_m']:.3f} m parts={len(c['parts'])} "
              f"origin={[round(v,3) for v in c['origin_m']]} first={c['parts'][:3]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
