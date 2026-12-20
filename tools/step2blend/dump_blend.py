"""Dump the open .blend's scene as JSON (for tests/debugging).
  blender -b X.blend --python dump_blend.py -- --json [--out FILE]
"""
import json
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out = argv[argv.index("--out") + 1] if "--out" in argv else None


def props(idb):
    return {k: (list(v) if hasattr(v, "__len__") and not isinstance(v, str) else v)
            for k, v in idb.items() if not k.startswith("_")}


objs = []
for o in bpy.data.objects:
    d = {"name": o.name, "type": o.type, "parent": o.parent.name if o.parent else None,
         "location": [round(v, 6) for v in o.matrix_world.translation],
         "rotation_quaternion_world": [round(v, 6) for v in o.matrix_world.to_quaternion()],
         "collections": sorted(c.name for c in o.users_collection), "props": props(o)}
    if o.type == "MESH":
        d.update({"mesh": o.data.name, "polygons": len(o.data.polygons), "vertices": len(o.data.vertices),
                  "materials": [m.name if m else None for m in o.data.materials],
                  "bbox_world": [[round(v, 6) for v in (o.matrix_world @ __import__("mathutils").Vector(b))] for b in o.bound_box]})
    objs.append(d)
res = {"objects": objs, "meshes": [{"name": m.name, "users": m.users, "props": props(m)} for m in bpy.data.meshes],
       "materials": [m.name for m in bpy.data.materials], "collections": [c.name for c in bpy.data.collections],
       "scene_props": props(bpy.context.scene)}
text = json.dumps(res, indent=1, sort_keys=True, default=str)
if out:
    open(out, "w").write(text)
else:
    print("S2B_JSON_BEGIN"); print(text); print("S2B_JSON_END")
