"""Stage B: annotated GLB -> .blend with one object per part instance. bpy only; never imports OCP.

  blender -b --factory-startup -noaudio --python-exit-code 1 --python gltf_to_blend.py -- \
      --glb X.glb --assembly A.json --stats S.json --out X.blend --aux-dir DIR [--origin bbox|keep] \
      [--collection-depth 2] [--merge-vertices] [--no-preview] [--meta JSON]
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TOOL_VERSION, OutputPaths, dump_json, load_json, log  # noqa: E402
import verify_blend  # noqa: E402


def fresh_scene(name: str):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = name
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    sc.unit_settings.length_unit = "METERS"
    try:
        bpy.context.preferences.filepaths.save_version = 0
    except Exception:  # noqa
        pass
    try:
        bpy.ops.preferences.addon_enable(module="io_scene_gltf2")
    except Exception:  # noqa
        pass
    return sc


def import_glb(path: str, merge_vertices: bool):
    props = set(bpy.ops.import_scene.gltf.get_rna_type().properties.keys())
    want = dict(filepath=path, merge_vertices=merge_vertices, import_shading="NORMALS",
                import_scene_as_collection=False, import_select_created_objects=False,
                guess_original_bind_pose=False, import_pack_images=False, import_scene_extras=True)
    kw = {k: v for k, v in want.items() if k in props}
    before = set(bpy.data.objects)
    res = bpy.ops.import_scene.gltf(**kw)
    if res != {"FINISHED"}:
        raise RuntimeError(f"glTF import returned {res}")
    return [o for o in bpy.data.objects if o not in before]


def rename_objects(objs):
    named = [o for o in objs if "object_name" in o]
    for i, o in enumerate(named):
        o.name = f"__s2b_{i}"
    for o in named:
        o.name = o["object_name"]
        if o.name != o["object_name"]:
            raise RuntimeError(f"object name clash: {o.name!r} vs {o['object_name']!r}")
    return named


def rename_meshes_and_materials():
    for i, me in enumerate(bpy.data.meshes):
        me.name = f"__s2b_mesh_{i}"
    for me in bpy.data.meshes:
        me.name = str(me.get("part_number", me.name))

    def base_rgb(mat):
        try:
            if mat.use_nodes and mat.node_tree:
                for n in mat.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        c = n.inputs["Base Color"].default_value
                        return (c[0], c[1], c[2], c[3])
        except Exception:  # noqa
            pass
        c = mat.diffuse_color
        return (c[0], c[1], c[2], c[3])

    mats = list(bpy.data.materials)
    for i, m in enumerate(mats):
        m.name = f"__s2b_mat_{i}"
    for m in mats:
        r, g, b, a = base_rgb(m)
        m.diffuse_color = (r, g, b, a)
        m.name = "C_%02x%02x%02x" % tuple(int(round(min(max(v, 0.0), 1.0) * 255)) for v in (r, g, b))


def ensure_materials() -> int:
    """Parts (or individual faces) with no colour in the STEP arrive without a material; give them one default
    grey so every part shades consistently and VR engines always get a material. Returns meshes touched."""
    default = None
    n = 0

    def get_default():
        nonlocal default
        if default is None:
            default = bpy.data.materials.get("C_cccccc") or bpy.data.materials.new("C_cccccc")
            default.use_nodes = True
            default.diffuse_color = (0.8, 0.8, 0.8, 1.0)
            for node in default.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED":
                    node.inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1.0)
        return default

    for me in bpy.data.meshes:
        if len(me.polygons) == 0:
            continue
        touched = False
        if len(me.materials) == 0:
            me.materials.append(get_default())
            touched = True
        for i, m in enumerate(me.materials):
            if m is None:
                me.materials[i] = get_default()
                touched = True
        n += touched
    return n


def apply_props(objs, meta: dict):
    sc = bpy.context.scene
    for o in objs:
        o["source_step"] = meta.get("source_step", "")
        if o.type == "EMPTY":
            if "kind" not in o:
                o["kind"] = "assembly"
            o.empty_display_type = "PLAIN_AXES"
            o.empty_display_size = 0.05
    sc["step2blend"] = json.dumps({"tool_version": TOOL_VERSION, **meta,
                                   "runtime": {"blender": bpy.app.version_string}})


def recenter_origins(objs) -> int:
    """Move each mesh's origin to its bbox centre without changing world geometry.
    Before: vertex v renders at W*v.  After: mesh shifted by -c, object basis post-multiplied by T(c):
    (W*T(c))*(v-c) = W*v.  Instances share the mesh, hence the same c, so all stay consistent."""
    import numpy as np
    by_mesh = {}
    for o in objs:
        if o.type == "MESH":
            by_mesh.setdefault(o.data, []).append(o)
    shifted = 0
    for me, users in by_mesh.items():
        if len(me.vertices) == 0:
            continue
        co = np.empty(len(me.vertices) * 3, dtype=np.float32)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        c = Vector(((co.min(0) + co.max(0)) / 2).tolist())
        if c.length < 1e-7:
            continue
        me.transform(Matrix.Translation(-c))
        me.update()
        for o in users:
            o.matrix_basis = o.matrix_basis @ Matrix.Translation(c)
            for ch in o.children:
                ch.matrix_parent_inverse = Matrix.Translation(-c) @ ch.matrix_parent_inverse
        shifted += 1
    bpy.context.view_layer.update()
    return shifted


def build_collections(objs, assembly: dict, depth_limit: int, stem: str):
    sc = bpy.context.scene
    nodes = assembly["nodes"]
    by_path = {n["path"]: n for n in nodes}
    root = bpy.data.collections.new(stem)
    sc.collection.children.link(root)
    coll_for_path = {}
    for n in nodes:
        if n["is_assembly"] and n["depth"] == 0:
            coll_for_path[n["path"]] = root          # the root assembly IS the top collection (no duplicate)
        elif n["is_assembly"] and n["depth"] <= depth_limit:
            parent = coll_for_path.get(n["parent_path"], root) if n["parent_path"] else root
            c = bpy.data.collections.new(n["object_name"])
            parent.children.link(c)
            coll_for_path[n["path"]] = c

    def coll_of(n):
        p = n["path"]
        while p is not None:
            if p in coll_for_path:
                return coll_for_path[p]
            p = by_path[p]["parent_path"]
        return root

    name_to_node = {n["object_name"]: n for n in nodes}
    out = {}
    for o in objs:
        n = name_to_node.get(o.name)
        target = coll_of(n) if n else root
        for c in list(o.users_collection):
            c.objects.unlink(o)
        target.objects.link(o)
        out[o.name] = target.name
    return out


def write_parts_csv(path: str, objs, assembly: dict, coll_of: dict):
    products = assembly["products"]
    by_name = {o.name: o for o in objs}
    cols = ["object_name", "kind", "part_number", "instance_index", "product_entry", "xcaf_path", "parent_object",
            "depth", "collection", "instances_of_product", "triangles", "vertices", "materials",
            "bbox_min_x", "bbox_min_y", "bbox_min_z", "bbox_max_x", "bbox_max_y", "bbox_max_z"]
    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for n in assembly["nodes"]:
            o = by_name.get(n["object_name"])
            if o is None:
                continue
            row = [o.name, "assembly" if n["is_assembly"] else "part", n["part_number"], n["instance_index"],
                   n["product"], n["path"], o.parent.name if o.parent else "", n["depth"], coll_of.get(o.name, ""),
                   products[n["product"]]["instances"]]
            if o.type == "MESH":
                pts = [o.matrix_world @ Vector(b) for b in o.bound_box]
                mn = [round(min(p[i] for p in pts), 6) for i in range(3)]
                mx = [round(max(p[i] for p in pts), 6) for i in range(3)]
                row += [len(o.data.polygons), len(o.data.vertices), len(o.data.materials)] + mn + mx
            else:
                row += [""] * 9
            w.writerow(row)
    os.replace(tmp, path)


def save_blend(out: str):
    tmp = str(OutputPaths.tmp(__import__("pathlib").Path(out)))
    bpy.ops.wm.save_as_mainfile(filepath=tmp, compress=True, check_existing=False, copy=False)
    os.replace(tmp, out)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--glb", required=True)
    ap.add_argument("--assembly", required=True)
    ap.add_argument("--stats", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--aux-dir", required=True)
    ap.add_argument("--origin", choices=["bbox", "keep"], default="bbox")
    ap.add_argument("--collection-depth", type=int, default=2)
    ap.add_argument("--merge-vertices", action="store_true")
    ap.add_argument("--no-preview", action="store_true")
    ap.add_argument("--meta", default="{}")
    a = ap.parse_args(argv)
    t0 = time.time()
    assembly = load_json(a.assembly)
    stats = load_json(a.stats)
    meta = json.loads(a.meta)
    meta.setdefault("source_step", assembly["source_step"])
    meta.setdefault("source_sha256", assembly["source_sha256"])
    stem = os.path.splitext(os.path.basename(a.out))[0]
    os.makedirs(a.aux_dir, exist_ok=True)

    log(f"step2blend {TOOL_VERSION} stage B: {a.glb} -> {a.out} (Blender {bpy.app.version_string})", "import")
    fresh_scene(stem)
    objs = import_glb(a.glb, a.merge_vertices)
    log(f"imported {len(objs)} objects, {len(bpy.data.meshes)} meshes, {len(bpy.data.materials)} materials "
        f"in {time.time()-t0:.1f}s", "import")
    # drop synthetic wrapper nodes the writer may add (no extras.object_name, no mesh): reparent children to None
    synthetic = [o for o in objs if "object_name" not in o]
    for s in synthetic:
        for ch in list(s.children):
            mw = ch.matrix_world.copy()
            ch.parent = None
            ch.matrix_world = mw
        bpy.data.objects.remove(s)
    objs = [o for o in objs if "object_name" in o]
    named = rename_objects(objs)
    rename_meshes_and_materials()
    n_default = ensure_materials()
    apply_props(named, meta)
    log(f"renamed {len(named)} objects; {len(synthetic)} synthetic wrapper nodes removed; "
        f"{n_default} colourless meshes given default material", "rename")
    if a.origin == "bbox":
        n = recenter_origins(named)
        log(f"origins recentred on {n} meshes", "origin")
    coll_of = build_collections(named, assembly, a.collection_depth, stem)
    log(f"collections built: {len(bpy.data.collections)}", "collections")

    save_blend(a.out)
    log(f"saved {a.out} ({os.path.getsize(a.out)/1e6:.1f} MB)", "save")
    write_parts_csv(os.path.join(a.aux_dir, "parts.csv"), named, assembly, coll_of)

    checks = verify_blend.run(named, assembly, stats)
    for k, v in checks.items():
        log(f"{'ok  ' if v['ok'] else 'FAIL'} {k}: {v['actual']} (expected {v['expected']})", "verify")
    dump_json(checks, os.path.join(a.aux_dir, "checks.json"))
    if not a.no_preview:
        verify_blend.render_preview(os.path.join(a.aux_dir, "preview.png"), named)
    log(f"stage B done in {time.time()-t0:.1f}s; all checks {'OK' if verify_blend.all_ok(checks) else 'FAILED'}", "done")
    if not verify_blend.all_ok(checks):
        raise SystemExit(3)


if __name__ == "__main__":
    main()
