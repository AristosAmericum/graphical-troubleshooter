"""Build a kinematic rig in Blender from a step2blend .blend + kinematics.json (viewer overlay).

  blender -b --python-exit-code 1 --python build_rig.py -- --blend X.blend --kinematics X.kinematics.json \
      --out-blend X_rig.blend [--out-glb X_rig.glb] [--demo-frames 48]

One Empty per joint (local Z = joint axis) at the joint origin; group members (parts or whole assembly nodes)
are parented under it with their world transforms preserved; joint Empties nest according to the group chain.
Each joint Empty gets a custom property `value` (deg or m) driving rotation_euler.z / location.z, plus
Limit Rotation / Limit Location constraints. --demo-frames keyframes each joint min -> max -> home in turn
and exports the animation to GLB (sampled, so drivers bake).
Coordinates in kinematics.json are glTF (Y up, metres); converted to Blender Z up here.
"""
import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector


def g2b(v):  # glTF (x, y, z) -> Blender (x, -z, y)
    return Vector((v[0], -v[2], v[1]))


def axis_matrix(origin, axis):
    z = axis.normalized()
    up = Vector((0, 0, 1)) if abs(z.z) < 0.9 else Vector((1, 0, 0))
    x = up.cross(z).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = origin
    return m


def parent_keep(obj, parent):
    mw = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_parent_inverse = parent.matrix_world.inverted()
    obj.matrix_world = mw


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", required=True)
    ap.add_argument("--kinematics", required=True)
    ap.add_argument("--out-blend", required=True)
    ap.add_argument("--out-glb")
    ap.add_argument("--demo-frames", type=int, default=0)
    a = ap.parse_args(argv)
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    kin = json.load(open(a.kinematics))
    groups, joints = kin["groups"], kin["joints"]
    sc = bpy.context.scene
    rig_coll = bpy.data.collections.new("rig")
    sc.collection.children.link(rig_coll)

    def resolve(names):
        objs = []
        for n in names:
            o = bpy.data.objects.get(n)
            if o is None:
                print(f"warning: member {n!r} not found")
            else:
                objs.append(o)
        return objs

    empties = {}
    child_group_of = {}
    for j in joints:
        origin = g2b(j["origin_m"])
        axis = g2b(j["axis"])
        e = bpy.data.objects.new(f"J_{j['name']}", None)
        e.empty_display_type = "ARROWS"
        e.empty_display_size = 0.15
        rig_coll.objects.link(e)
        e.matrix_world = axis_matrix(origin, axis)
        e["joint_type"] = j["type"]
        e["unit"] = j.get("unit", "deg" if j["type"] == "revolute" else "m")
        e["min"], e["max"] = float(j["min"]), float(j["max"])
        e["value"] = float(j.get("home", 0.0))
        ui = e.id_properties_ui("value")
        ui.update(min=float(j["min"]), max=float(j["max"]), soft_min=float(j["min"]), soft_max=float(j["max"]),
                  description=f"{j['name']} ({e['unit']})")
        empties[j["name"]] = e
        child_group_of[j["child"]] = e
    # nest joint empties: a joint whose parent group is another joint's child group hangs under that joint
    for j in joints:
        pj = child_group_of.get(j.get("parent"))
        if pj is not None and pj is not empties[j["name"]]:
            parent_keep(empties[j["name"]], pj)
    # attach members
    for j in joints:
        e = empties[j["name"]]
        for o in resolve(groups.get(j["child"], {}).get("members", [])):
            parent_keep(o, e)
    # drivers + constraints
    for j in joints:
        e = empties[j["name"]]
        if j["type"] == "revolute":
            e.rotation_mode = "XYZ"
            fc = e.driver_add("rotation_euler", 2)
            fc.driver.type = "SCRIPTED"
            v = fc.driver.variables.new(); v.name = "v"; v.type = "SINGLE_PROP"
            v.targets[0].id = e; v.targets[0].data_path = '["value"]'
            fc.driver.expression = "radians(v)"
            c = e.constraints.new("LIMIT_ROTATION")
            c.use_limit_z = True; c.min_z = math.radians(j["min"]); c.max_z = math.radians(j["max"]); c.owner_space = "LOCAL"
        else:
            fc = e.driver_add("location", 2)
            fc.driver.type = "SCRIPTED"
            v = fc.driver.variables.new(); v.name = "v"; v.type = "SINGLE_PROP"
            v.targets[0].id = e; v.targets[0].data_path = '["value"]'
            fc.driver.expression = "v"
            c = e.constraints.new("LIMIT_LOCATION")
            c.use_min_z = c.use_max_z = True; c.min_z = j["min"]; c.max_z = j["max"]; c.owner_space = "LOCAL"
    # demo animation
    if a.demo_frames:
        f = 1
        sc.frame_start = 1
        for j in joints:
            e = empties[j["name"]]
            for val, df in ((j.get("home", 0), 0), (j["min"], a.demo_frames), (j["max"], 2 * a.demo_frames), (j.get("home", 0), a.demo_frames)):
                f += df
                e["value"] = float(val)
                e.keyframe_insert('["value"]', frame=f)
        sc.frame_end = f
        for e in empties.values():
            act = e.animation_data.action if e.animation_data else None
            if not act:
                continue
            fcurves = []
            if hasattr(act, "fcurves"):                       # Blender <= 4.x
                fcurves = list(act.fcurves)
            else:                                             # Blender 5.x layered actions
                for layer in act.layers:
                    for strip in layer.strips:
                        for cb in strip.channelbags:
                            fcurves += list(cb.fcurves)
            for fcu in fcurves:
                for kp in fcu.keyframe_points:
                    kp.interpolation = "LINEAR"
    bpy.context.view_layer.update()
    tmp = a.out_blend.replace(".blend", ".tmp.blend")
    bpy.ops.wm.save_as_mainfile(filepath=tmp, compress=True, check_existing=False)
    os.replace(tmp, a.out_blend)
    print(f"rig saved: {a.out_blend} ({len(joints)} joints, {sum(len(g.get('members', [])) for g in groups.values())} members)")
    if a.out_glb:
        bpy.ops.export_scene.gltf(filepath=a.out_glb, export_format="GLB", export_animations=bool(a.demo_frames),
                                  export_force_sampling=True, export_apply=False, export_extras=True, export_yup=True)
        print(f"glb exported: {a.out_glb} ({os.path.getsize(a.out_glb)/1e6:.1f} MB)")


if __name__ == "__main__":
    main()
