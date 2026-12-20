# step2blend — STEP assembly → per-part Blender scene (VR-ready)

Converts CAD assemblies exported as STEP (AP203/AP214) into:

- `<stem>.blend` — one Blender **object per part instance**, assembly nesting preserved as parented Empties,
  instances share mesh data, per-face CAD colours as material slots, part numbers as names, provenance as
  custom properties, origins at each part's bounding-box centre (clean removal / explode animations).
- `<stem>.glb` — the same scene as glTF 2.0 binary (metres, Y-up): drop straight into Unity / Unreal / Godot /
  three.js / WebXR. Optional `<stem>_lod1.glb` at a coarser tessellation.
- `<stem>.step2blend/` — `manifest.json` (status, params, timings, checks), `assembly.json` (full XCAF tree),
  `stats.json`, `parts.csv`, `preview.png`, `log.txt`.

Everything is written **next to the source STEP**. Re-running skips up-to-date files (`--force` to redo).

## Pipeline

```
STEP ──(A: OpenCASCADE/OCP, Blender's python)──▶ raw.glb + assembly.json + stats.json
     ──(A2: stdlib)──▶ <stem>.glb   node names = deterministic object names, extras = provenance,
                                    duplicate meshes of the same product merged (true instancing)
     ──(B: blender -b)──▶ <stem>.blend + parts.csv + checks.json + preview.png
```

Stage A never imports `bpy`; Stage B never imports `OCP` (they run as separate processes on purpose).

## Runtime setup (no root)

```bash
# Linux (msi): downloads a portable Blender to ~/opt/blender and pip-installs cadquery-ocp into its python
bash tools/step2blend/setup_runtime.sh
export STEP2BLEND_BLENDER=~/opt/blender/blender          # printed by the script

# macOS with /Applications/Blender.app: keep Blender's site-packages clean with a venv
PY=/Applications/Blender.app/Contents/Resources/5.0/python/bin/python3.11
$PY -m venv ~/opt/step2blend-venv && ~/opt/step2blend-venv/bin/pip install "cadquery-ocp==7.9.3.1.1"
export STEP2BLEND_BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
export STEP2BLEND_PYTHON=~/opt/step2blend-venv/bin/python
```

Verify the OCP API once per runtime: `$STEP2BLEND_PYTHON tools/step2blend/probe_ocp.py` (all critical rows PASS).

## Usage

```bash
python3 tools/step2blend/step2blend.py --dir "/path/to/06_CAD"            # every *.stp / *.step in the folder
python3 tools/step2blend/step2blend.py --file X.stp --lod 1.0             # plus a coarse X_lod1.glb
python3 tools/step2blend/step2blend.py --dir D --preset fine --force      # re-tessellate finer
python3 tools/step2blend/step2blend.py --dir D --stage b                  # redo only the Blender stage from X.glb
python3 tools/step2blend/step2blend.py --dir D --dry-run                  # what would run and why
```

| Option | Default | Meaning |
|---|---|---|
| `--preset vr\|fine\|coarse` | `vr` = 0.5 mm / 0.35 rad / min 0.1 mm | tessellation (linear deflection, angular deflection, min edge) |
| `--linear-deflection MM` etc. | preset | override individual tessellation params |
| `--lod MM` | off | also write `<stem>_lod1.glb` at this deflection |
| `--origin bbox\|keep` | `bbox` | part origins at bbox centre, or leave CAD origins |
| `--collection-depth N` | 2 | one Blender Collection per assembly node down to this depth |
| `--merge-vertices` | off | let the glTF importer weld vertices (smaller, slower) |
| `--no-colors` | off | skip STEP colour transfer (much faster on files with 10k+ STYLED_ITEMs) |
| `--timeout-hours H` | 6 | per-stage watchdog |
| `--keep-raw`, `--no-preview` | | debugging / headless boxes without GL |

Exit codes: 0 all ok/skipped, 1 a conversion failed (see `<stem>.step2blend/log.txt` and `manifest.json`),
2 runtime missing.

## What you get in Blender

- **Names**: object = STEP product name (typically the part number). Repeated parts get `#2`, `#3`… in assembly
  traversal order — stable across re-runs, so animation scripts can reference them. Names > 63 bytes are
  hash-clamped. Mesh datablock = part number; materials = `C_rrggbb`.
- **Hierarchy**: assembly nodes are Empties (`PLAIN_AXES`), parts are Meshes parented to them. World transforms
  match the STEP exactly (metres). Rotation mode is quaternion (importer default, gimbal-free).
- **Custom properties on every object**: `part_number`, `object_name`, `instance_name`, `instance_index`,
  `xcaf_path` (unique occurrence id), `xcaf_entry`, `product_entry`, `depth`, `kind` (`part` | `assembly`),
  `source_step`. Scene carries `step2blend` JSON (tool version, source sha256, params, Blender version).
- **Instancing**: N occurrences of one product share one mesh (edit one, all change; `ob.data = ob.data.copy()`
  to detach). Per-face colours survive as material slots.
- **Animating removal**: parts are the leaves (`ob["kind"] == "part"`); keyframe `location` (origin is the
  bbox centre) and/or `hide_viewport` + `hide_render`. Sub-assemblies can be moved as a unit via their Empty.
- **Collections** mirror the top assembly levels for a navigable outliner.

`parts.csv` (one row per object, DFS order) lists kind, part number, instance index, XCAF path, parent,
collection, instance count, triangles, vertices, material count and world bbox — join `part_number` to the
Service Parts Catalog to get human names.

## Verification

Stage B runs 10 checks and fails the conversion if any fails: mesh-object / Empty / unique-mesh counts vs
`assembly.json`, only MESH/EMPTY types, custom props present, names match, triangle count == Stage A's
instanced total, world bbox == STEP bbox (±2× deflection), every mesh has a material, parent links match
the XCAF tree. Results in `checks.json` and `manifest.json`; `preview.png` is a Workbench render for eyeballing.

Tests: `bash tools/step2blend/run_tests.sh` — 13 unit tests (naming, GLB rewrite, dedupe) + 5 end-to-end
tests on `tests/fixtures/mini_asm.step` (synthetic: root → sub-assembly instanced twice with two coloured
boxes + a plate; asserts counts, names, transforms, origins, materials, idempotency, failure path).

## Tuning / large models

- Look at `stats.json → heaviest_products` (triangles × instances). Fasteners usually dominate; `--preset
  coarse` or `--min-size 0.5` tames them. Aim for ≤ ~5 M instanced triangles for PC-VR.
- Stage A memory is dominated by the STEP read (OCCT keeps the whole model); roughly 20–40× the file size.
  Stage B adds ~1 KB per triangle transiently. Stages run in separate processes so peaks don't add up.
- `--no-colors` if colour transfer dominates Stage A time.
- A future gantry STEP: run `--dry-run`, then `--stage a` first and watch `log.txt` RSS lines; if Stage A
  dies, export the gantry as several sub-assembly STEPs and convert each (the tool is per-file).

## Verified API notes (cadquery-ocp 7.9.3.1.1 / OCCT 7.9, Blender 5.0.1)

`RWGltf_CafWriter` node names are `PRODUCT [INSTANCE] [0:1:1:x]` (instance omitted when equal to product);
`ChangeCoordinateSystemConverter()` + `SetCoordinateSystemConverter()` handle mm→m and Z-up→glTF Y-up;
the writer emits one glTF mesh per node (no instancing) — `annotate_glb.py` merges byte-identical meshes of the
same product. `BRep_Tool.Triangulation_s` needs a `TopoDS.Face_s()` cast. Blender's importer maps glTF
`extras` → custom properties, shares mesh datablocks for shared glTF meshes, and converts Y-up→Z-up itself.

## Files

`step2blend.py` orchestrator · `step_to_gltf.py` stage A · `annotate_glb.py` stage A2 · `gltf_to_blend.py` stage B ·
`verify_blend.py` checks + preview · `dump_blend.py` scene→JSON · `probe_ocp.py` API probe · `setup_runtime.sh` ·
`common.py` · `tests/`

## Kinematics overlay (motion)

STEP has no joints, so motion is an overlay authored beside the model (design note:
`docs/superpowers/specs/2026-09-09-kinematics-overlay-design.md`).

1. `infer_kinematics.py --step X.stp --assembly X.step2blend/assembly.json --out X.step2blend/kinematics-candidates.json`
   — clusters cylindrical faces into world axes (turntable bearing, guide rods, lead screws), builds a bbox
   contact graph, lists fastener candidates and group suggestions from the assembly tree. ~100 s for the table.
2. Edit `X.step2blend/kinematics.json` in the viewer's **Motion** tab (groups of parts/assembly nodes, joints with
   type / parent / child / origin / axis / limits; pick an axis from the inferred list; sliders move the model
   live; Save posts to `viewer/serve.py`). Format in the design note. Coordinates: metres, glTF Y-up.
3. `blender -b --python-exit-code 1 --python build_rig.py -- --blend X.blend --kinematics X.kinematics.json
   --out-blend X_rig.blend --out-glb X_rig.glb --demo-frames 36` — one Empty per joint (`value` custom
   property drives rotation/translation, Limit constraints), members parented with world transforms kept,
   demo sweep keyframed and baked into the GLB.

