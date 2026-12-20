"""Checks + preview render for a converted scene. bpy only. Imported by gltf_to_blend.py; also standalone:
  blender -b X.blend --python verify_blend.py -- --assembly A.json --stats S.json [--preview P.png] [--report R.json]
"""
from __future__ import annotations

import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import dump_json, load_json, log  # noqa: E402


def world_bbox(objs):
    import numpy as np
    mn = np.array([np.inf] * 3)
    mx = np.array([-np.inf] * 3)
    for o in objs:
        if o.type != "MESH" or len(o.data.vertices) == 0:
            continue
        co = np.empty(len(o.data.vertices) * 3, dtype=np.float64)
        o.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        m = np.array(o.matrix_world)
        w = co @ m[:3, :3].T + m[:3, 3]
        mn = np.minimum(mn, w.min(0))
        mx = np.maximum(mx, w.max(0))
    return mn.tolist(), mx.tolist()


def run(objs, assembly, stats, tol_m=1e-4) -> dict:
    nodes = assembly["nodes"]
    products = assembly["products"]
    exp_mesh = sum(1 for n in nodes if not n["is_assembly"] and products[n["product"]]["triangles"] > 0)
    exp_empty = len(nodes) - exp_mesh
    exp_unique = sum(1 for p in products.values() if p["triangles"] > 0)
    meshes = [o for o in objs if o.type == "MESH"]
    empties = [o for o in objs if o.type == "EMPTY"]
    checks = {}

    def c(name, ok, actual, expected):
        checks[name] = {"ok": bool(ok), "actual": actual, "expected": expected}

    c("mesh_object_count", len(meshes) == exp_mesh, len(meshes), exp_mesh)
    c("empty_count", len(empties) == exp_empty, len(empties), exp_empty)
    uniq = len({o.data for o in meshes})
    c("unique_meshes", uniq == exp_unique, uniq, exp_unique)
    bad_types = sorted({o.type for o in objs} - {"MESH", "EMPTY"})
    c("object_types_only_mesh_or_empty", not bad_types, bad_types, [])
    missing = [o.name for o in objs if any(k not in o for k in ("part_number", "xcaf_path", "object_name", "kind"))]
    c("props_present", not missing, missing[:10], [])
    names_bl = {o.name for o in objs}
    names_exp = {n["object_name"] for n in nodes}
    diff = sorted(names_bl ^ names_exp)
    c("names_match_assembly", not diff, diff[:10], [])
    tris = sum(len(o.data.polygons) for o in meshes)
    exp_tris = stats.get("triangles_instanced", 0)
    c("triangle_count", tris == exp_tris, tris, exp_tris)
    if assembly.get("bbox_mm") and meshes:
        mn, mx = world_bbox(objs)
        exp = [v / 1000.0 for v in assembly["bbox_mm"]]
        tol = tol_m + 2 * stats.get("params", {}).get("linear_deflection_mm", 0.25) / 1000.0
        got = mn + mx
        c("bbox_m", all(abs(g - e) <= tol for g, e in zip(got, exp)), [round(v, 5) for v in got], [round(v, 5) for v in exp])
    nomat = [o.name for o in meshes if len(o.data.materials) == 0]
    c("materials_present", not nomat, nomat[:10], [])
    by_name = {n["object_name"]: n for n in nodes}
    by_path = {n["path"]: n for n in nodes}
    badp = []
    for o in objs:
        n = by_name.get(o.name)
        if n is None:
            continue
        exp_parent = by_path[n["parent_path"]]["object_name"] if n["parent_path"] else None
        got_parent = o.parent.name if o.parent else None
        if exp_parent != got_parent:
            badp.append([o.name, got_parent, exp_parent])
    c("parent_links", not badp, badp[:10], [])
    return checks


def all_ok(checks: dict) -> bool:
    return all(v["ok"] for v in checks.values())


def render_preview(out_png: str, objs, size=(1600, 1200)) -> bool:
    sc = bpy.context.scene
    try:
        mn, mx = world_bbox(objs)
    except Exception as e:  # noqa
        log(f"preview skipped (bbox failed: {e})", "preview")
        return False
    centre = Vector([(a + b) / 2 for a, b in zip(mn, mx)])
    diag = max((Vector(mx) - Vector(mn)).length, 1e-3)
    cam = bpy.data.cameras.new("s2b_preview")
    cam.type = "ORTHO"
    cam.ortho_scale = diag * 1.15
    cam.clip_end = diag * 10
    camobj = bpy.data.objects.new("s2b_preview_cam", cam)
    sc.collection.objects.link(camobj)
    camobj.location = centre + Vector((1.0, -1.0, 0.8)).normalized() * diag * 2
    camobj.rotation_euler = (centre - camobj.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = camobj
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    tmp = out_png + ".tmp.png"
    sc.render.filepath = tmp
    ok = False
    for engine in ("BLENDER_WORKBENCH", "CYCLES"):
        try:
            sc.render.engine = engine
            if engine == "BLENDER_WORKBENCH":
                sc.display.shading.light = "STUDIO"
                sc.display.shading.color_type = "MATERIAL"
                sc.display.shading.show_cavity = True
            else:
                sc.cycles.device = "CPU"
                sc.cycles.samples = 16
                sc.cycles.use_denoising = False
            bpy.ops.render.render(write_still=True)
            os.replace(tmp, out_png)
            ok = True
            log(f"preview rendered with {engine}: {out_png}", "preview")
            break
        except Exception as e:  # noqa
            log(f"preview with {engine} failed: {e}", "preview")
    bpy.data.objects.remove(camobj)
    bpy.data.cameras.remove(cam)
    return ok


def _standalone():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--assembly", required=True)
    ap.add_argument("--stats", required=True)
    ap.add_argument("--preview")
    ap.add_argument("--report")
    a = ap.parse_args(argv)
    objs = [o for o in bpy.data.objects if o.name != "s2b_preview_cam"]
    checks = run(objs, load_json(a.assembly), load_json(a.stats))
    for k, v in checks.items():
        log(f"{'ok  ' if v['ok'] else 'FAIL'} {k}: {v['actual']} (expected {v['expected']})", "verify")
    if a.report:
        dump_json(checks, a.report)
    if a.preview:
        render_preview(a.preview, objs)
    sys.exit(0 if all_ok(checks) else 1)


if __name__ == "__main__":
    _standalone()
