#!/usr/bin/env python3
"""Stage A: STEP -> XCAF -> assembly.json + raw.glb (+ stats.json). OpenCASCADE via OCP only; never imports bpy.

Run with the Stage-A interpreter (Blender's bundled python with cadquery-ocp installed, or any python with OCP):
  python step_to_gltf.py --step X.stp --aux-dir X.step2blend --raw-glb X.step2blend/raw.glb [--linear-deflection 0.25]
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TOOL_VERSION, assign_object_names, dump_json, log, rss_mb, sha256_file  # noqa: E402

from OCP.BRep import BRep_Tool
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.Bnd import Bnd_Box
from OCP.IFSelect import IFSelect_ReturnStatus
from OCP.IMeshTools import IMeshTools_Parameters
from OCP.Interface import Interface_Static
from OCP.Message import Message_ProgressRange
from OCP.Quantity import Quantity_ColorRGBA
from OCP.RWGltf import RWGltf_CafWriter
from OCP.RWMesh import RWMesh_CoordinateSystem, RWMesh_NameFormat
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TCollection import TCollection_AsciiString, TCollection_ExtendedString
from OCP.TDF import TDF_Label, TDF_Tool
from OCP.TDataStd import TDataStd_Name
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_ShapeEnum
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from OCP.XCAFApp import XCAFApp_Application
from OCP.XCAFDoc import XCAFDoc_ColorType, XCAFDoc_DocumentTool, XCAFDoc_ShapeTool

try:
    from OCP.TDF import TDF_LabelSequence
except ImportError:  # OCP >= 7.9 moved sequences
    from OCP.collections import Sequence_TDF_Label as TDF_LabelSequence
try:
    from OCP.TColStd import TColStd_IndexedDataMapOfStringString as StrMap
except ImportError:
    from OCP.collections import IndexedDataMap_TCollection_AsciiString_TCollection_AsciiString as StrMap

IDENTITY4 = [[1.0, 0, 0, 0], [0, 1.0, 0, 0], [0, 0, 1.0, 0], [0, 0, 0, 1.0]]


def label_entry(lab: TDF_Label) -> str:
    s = TCollection_AsciiString()
    TDF_Tool.Entry_s(lab, s)
    return s.ToCString()


def label_name(lab: TDF_Label) -> str:
    n = TDataStd_Name()
    if lab.FindAttribute(TDataStd_Name.GetID_s(), n):
        return str(n.Get().ToExtString())
    return ""


def trsf_to_mat4(t) -> list[list[float]]:
    return [[t.Value(r, c) for c in range(1, 5)] for r in range(1, 4)] + [[0.0, 0.0, 0.0, 1.0]]


def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def read_step(path: Path, colors: bool) -> TDocStd_Document:
    Interface_Static.SetCVal_s("xstep.cascade.unit", "MM")
    r = STEPCAFControl_Reader()
    r.SetColorMode(colors)
    r.SetNameMode(True)
    r.SetLayerMode(False)
    for m in ("SetGDTMode", "SetMatMode", "SetViewMode", "SetSHUOMode", "SetPropsMode"):
        if hasattr(r, m):
            getattr(r, m)(False)
    if r.ReadFile(str(path)) != IFSelect_ReturnStatus.IFSelect_RetDone:
        raise RuntimeError(f"STEP read failed: {path}")
    log("file parsed; transferring to XCAF", "read")
    app = XCAFApp_Application.GetApplication_s()
    doc = TDocStd_Document(TCollection_ExtendedString("BinXCAF"))
    app.InitDocument(doc)
    if not r.Transfer(doc):
        raise RuntimeError("STEPCAF transfer failed")
    return doc


def shape_color(ct, shape):
    q = Quantity_ColorRGBA()
    if ct.GetColor(shape, XCAFDoc_ColorType.XCAFDoc_ColorSurf, q) or ct.GetColor(shape, XCAFDoc_ColorType.XCAFDoc_ColorGen, q):
        c = q.GetRGB()
        return [round(c.Red(), 4), round(c.Green(), 4), round(c.Blue(), 4)]
    return None


def walk_assembly(st, ct):
    nodes, products, roots, labels = [], {}, [], {}
    free = TDF_LabelSequence()
    st.GetFreeShapes(free)

    def product_of(lab):
        ref = TDF_Label()
        return ref if XCAFDoc_ShapeTool.GetReferredShape_s(lab, ref) else lab

    def visit(lab, parent_path, parent_world, depth):
        prod = product_of(lab)
        pe, e = label_entry(prod), label_entry(lab)
        path = e if parent_path is None else f"{parent_path}/{e}"
        loc = XCAFDoc_ShapeTool.GetLocation_s(lab)
        t = loc.Transformation()
        local = trsf_to_mat4(t)
        world = mat_mul(parent_world, local)
        is_asm = bool(XCAFDoc_ShapeTool.IsAssembly_s(prod))
        p = products.get(pe)
        if p is None:
            p = products[pe] = {"name": label_name(prod), "is_assembly": is_asm, "instances": 0,
                                "solids": 0, "faces": 0, "faces_unmeshed": 0, "triangles": 0,
                                "vertices": 0, "bbox_mm": None, "color": None}
            labels[pe] = prod
        p["instances"] += 1
        nodes.append({"path": path, "parent_path": parent_path, "depth": depth, "entry": e, "product": pe,
                      "part_number": p["name"], "instance_name": label_name(lab), "is_assembly": is_asm,
                      "local_trsf_mm": local, "world_trsf_mm": world, "is_mirrored": bool(t.IsNegative())})
        if is_asm:
            comps = TDF_LabelSequence()
            XCAFDoc_ShapeTool.GetComponents_s(prod, comps, False)
            for i in range(1, comps.Length() + 1):
                visit(comps.Value(i), path, world, depth + 1)

    for i in range(1, free.Length() + 1):
        roots.append(label_entry(free.Value(i)))
        visit(free.Value(i), None, IDENTITY4, 0)
    assign_object_names(nodes)
    return nodes, products, roots, labels, free


def mesh_params(lin: float, ang: float, min_size: float, parallel: bool) -> IMeshTools_Parameters:
    p = IMeshTools_Parameters()
    p.Deflection = lin
    p.Angle = ang
    p.Relative = False
    p.InParallel = parallel
    p.MinSize = min_size
    p.ControlSurfaceDeflection = True
    return p


def count_product(shape, ct):
    faces = unmeshed = tris = verts = solids = 0
    ex = TopExp_Explorer(shape, TopAbs_ShapeEnum.TopAbs_FACE)
    while ex.More():
        faces += 1
        tr = BRep_Tool.Triangulation_s(TopoDS.Face_s(ex.Current()), TopLoc_Location())
        if tr is None:
            unmeshed += 1
        else:
            tris += tr.NbTriangles()
            verts += tr.NbNodes()
        ex.Next()
    ex = TopExp_Explorer(shape, TopAbs_ShapeEnum.TopAbs_SOLID)
    while ex.More():
        solids += 1
        ex.Next()
    b = Bnd_Box()
    bbox = None
    try:
        BRepBndLib.AddOptimal_s(shape, b, True, False)
        if not b.IsVoid():
            mn, mx = b.CornerMin(), b.CornerMax()
            bbox = [round(v, 4) for v in (mn.X(), mn.Y(), mn.Z(), mx.X(), mx.Y(), mx.Z())]
    except Exception:  # noqa
        pass
    return faces, unmeshed, tris, verts, solids, bbox, shape_color(ct, shape)


def write_glb(doc, out: Path, parallel: bool) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    w = RWGltf_CafWriter(TCollection_AsciiString(str(tmp)), True)
    c = w.ChangeCoordinateSystemConverter()
    c.SetInputLengthUnit(0.001)
    c.SetOutputLengthUnit(1.0)
    c.SetInputCoordinateSystem(RWMesh_CoordinateSystem.RWMesh_CoordinateSystem_Zup)
    c.SetOutputCoordinateSystem(RWMesh_CoordinateSystem.RWMesh_CoordinateSystem_glTF)
    w.SetCoordinateSystemConverter(c)
    w.SetNodeNameFormat(RWMesh_NameFormat.RWMesh_NameFormat_ProductAndInstanceAndOcaf)
    w.SetMeshNameFormat(RWMesh_NameFormat.RWMesh_NameFormat_Product)
    for m, v in (("SetMergeFaces", True), ("SetParallel", parallel), ("SetSplitIndices16", False)):
        if hasattr(w, m):
            getattr(w, m)(v)
    if not w.Perform(doc, StrMap(), Message_ProgressRange()):
        raise RuntimeError("RWGltf_CafWriter.Perform returned False")
    if not tmp.exists() or tmp.stat().st_size < 100:
        raise RuntimeError("glTF writer produced no output")
    os.replace(tmp, out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", required=True, type=Path)
    ap.add_argument("--aux-dir", required=True, type=Path)
    ap.add_argument("--raw-glb", required=True, type=Path)
    ap.add_argument("--linear-deflection", type=float, default=0.25)
    ap.add_argument("--angular-deflection", type=float, default=0.35)
    ap.add_argument("--min-size", type=float, default=0.05)
    ap.add_argument("--no-colors", action="store_true")
    ap.add_argument("--no-parallel", action="store_true")
    a = ap.parse_args(argv)
    sys.setrecursionlimit(10000)
    t0 = time.time()
    timings = {}
    a.aux_dir.mkdir(parents=True, exist_ok=True)

    log(f"step2blend {TOOL_VERSION} stage A: {a.step} ({a.step.stat().st_size/1e6:.1f} MB)", "read")
    sha = sha256_file(a.step)
    doc = read_step(a.step, not a.no_colors)
    timings["read"] = round(time.time() - t0, 1)
    log(f"XCAF document ready in {timings['read']}s", "read")

    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    t1 = time.time()
    nodes, products, roots, labels, free = walk_assembly(st, ct)
    timings["walk"] = round(time.time() - t1, 1)
    n_asm = sum(1 for p in products.values() if p["is_assembly"])
    log(f"assembly walked: {len(nodes)} nodes, {len(products)} unique products ({n_asm} assemblies), {len(roots)} roots", "walk")

    t2 = time.time()
    params = mesh_params(a.linear_deflection, a.angular_deflection, a.min_size, not a.no_parallel)
    for i in range(1, free.Length() + 1):
        shape = XCAFDoc_ShapeTool.GetShape_s(free.Value(i))
        log(f"meshing free shape {i}/{free.Length()} (deflection {a.linear_deflection} mm, angle {a.angular_deflection} rad)", "mesh")
        BRepMesh_IncrementalMesh(shape, params)
    timings["mesh"] = round(time.time() - t2, 1)
    log(f"meshing done in {timings['mesh']}s", "mesh")

    t3 = time.time()
    errors = []
    done = 0
    for pe, p in products.items():
        if p["is_assembly"]:
            continue
        try:
            shape = XCAFDoc_ShapeTool.GetShape_s(labels[pe])
            (p["faces"], p["faces_unmeshed"], p["triangles"], p["vertices"], p["solids"], p["bbox_mm"], p["color"]) = count_product(shape, ct)
        except Exception as e:  # noqa
            p["mesh_error"] = f"{type(e).__name__}: {e}"
            errors.append(pe)
        done += 1
        if done % 200 == 0:
            log(f"stats {done} products", "stats")
    bbox = None
    for i in range(1, free.Length() + 1):
        b = Bnd_Box()
        BRepBndLib.AddOptimal_s(XCAFDoc_ShapeTool.GetShape_s(free.Value(i)), b, True, False)
        if b.IsVoid():
            continue
        mn, mx = b.CornerMin(), b.CornerMax()
        cur = [mn.X(), mn.Y(), mn.Z(), mx.X(), mx.Y(), mx.Z()]
        bbox = cur if bbox is None else [min(bbox[0], cur[0]), min(bbox[1], cur[1]), min(bbox[2], cur[2]),
                                         max(bbox[3], cur[3]), max(bbox[4], cur[4]), max(bbox[5], cur[5])]
    timings["stats"] = round(time.time() - t3, 1)
    tri_unique = sum(p["triangles"] for p in products.values())
    tri_inst = sum(products[n["product"]]["triangles"] for n in nodes)
    log(f"triangles: {tri_unique} unique, {tri_inst} instanced; bbox_mm={[round(v,1) for v in bbox] if bbox else None}", "stats")

    t4 = time.time()
    write_glb(doc, a.raw_glb, not a.no_parallel)
    timings["write"] = round(time.time() - t4, 1)
    log(f"raw GLB written: {a.raw_glb.stat().st_size/1e6:.1f} MB in {timings['write']}s", "write")

    counts = {"nodes": len(nodes),
              "assemblies": sum(1 for n in nodes if n["is_assembly"]),
              "parts": sum(1 for n in nodes if not n["is_assembly"]),
              "parts_with_geometry": sum(1 for n in nodes if not n["is_assembly"] and products[n["product"]]["triangles"] > 0),
              "unique_products": len(products),
              "unique_products_with_geometry": sum(1 for p in products.values() if p["triangles"] > 0)}
    assembly = {"tool_version": TOOL_VERSION, "source_step": a.step.name, "source_sha256": sha,
                "source_bytes": a.step.stat().st_size, "length_unit_m": 0.001,
                "bbox_mm": [round(v, 4) for v in bbox] if bbox else None, "roots": roots,
                "products": products, "nodes": nodes, "counts": counts}
    dump_json(assembly, a.aux_dir / "assembly.json")
    heaviest = sorted(((p["name"], p["triangles"], p["instances"]) for p in products.values() if not p["is_assembly"]),
                      key=lambda x: -x[1] * x[2])[:20]
    timings["total"] = round(time.time() - t0, 1)
    stats = {"tool_version": TOOL_VERSION, "timings_s": timings, "max_rss_mb": round(rss_mb()),
             "params": {"linear_deflection_mm": a.linear_deflection, "angular_deflection_rad": a.angular_deflection,
                        "min_size_mm": a.min_size, "colors": not a.no_colors},
             "triangles_unique": tri_unique, "triangles_instanced": tri_inst,
             "vertices_unique": sum(p["vertices"] for p in products.values()),
             "faces_unmeshed_total": sum(p["faces_unmeshed"] for p in products.values()),
             "products_with_errors": errors, "heaviest_products": heaviest,
             "mirrored_instances": sum(1 for n in nodes if n["is_mirrored"]),
             "raw_glb_bytes": a.raw_glb.stat().st_size, "counts": counts}
    dump_json(stats, a.aux_dir / "stats.json")
    log(f"stage A done in {timings['total']}s", "done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
