#!/usr/bin/env python3
"""step2blend orchestrator: convert every STEP assembly in a directory into per-part Blender scenes.

  python3 step2blend.py --dir DIR [--only STEM] [--force] [--stage all|a|b] [--preset vr|fine|coarse]
                        [--linear-deflection MM] [--angular-deflection RAD] [--min-size MM] [--lod MM]
                        [--no-colors] [--merge-vertices] [--origin bbox|keep] [--collection-depth N]
                        [--blender PATH] [--python PATH] [--timeout-hours H] [--keep-raw] [--no-preview] [--dry-run]

Runtime discovery: --blender / $STEP2BLEND_BLENDER / ~/opt/blender/blender / /Applications/Blender.app / PATH.
Stage-A interpreter: --python / $STEP2BLEND_PYTHON / Blender's bundled python (needs cadquery-ocp installed).
Outputs next to each STEP: <stem>.blend, <stem>.glb (+ <stem>_lod1.glb) and <stem>.step2blend/ (manifest, logs, stats).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import shutil
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import TOOL_VERSION, OutputPaths, dump_json, is_step_file, load_json, sha256_file  # noqa: E402

PRESETS = {"vr": (0.5, 0.35, 0.1), "fine": (0.1, 0.2, 0.05), "coarse": (2.0, 0.6, 0.5)}


def find_blender(cli: str | None) -> Path:
    cands = [cli, os.environ.get("STEP2BLEND_BLENDER"), Path.home() / "opt/blender/blender",
             "/Applications/Blender.app/Contents/MacOS/Blender", shutil.which("blender")]
    for c in cands:
        if c and Path(c).exists():
            return Path(c)
    sys.exit("error: Blender not found. Run setup_runtime.sh or pass --blender / set STEP2BLEND_BLENDER (exit 2)") or 2


def find_python(cli: str | None, blender: Path) -> Path:
    for c in (cli, os.environ.get("STEP2BLEND_PYTHON")):
        if c and Path(c).exists():
            return Path(c)
    r = subprocess.run([str(blender), "-b", "--factory-startup", "-noaudio", "--python-expr",
                        "import sys;print('S2B_PREFIX='+sys.prefix)"], capture_output=True, text=True, timeout=120)
    prefix = next((l.split("=", 1)[1].strip() for l in r.stdout.splitlines() if l.startswith("S2B_PREFIX=")), None)
    if prefix:
        for p in sorted(Path(prefix, "bin").glob("python3*")):
            if p.name.replace("python", "").replace(".", "").isdigit():
                return p
    sys.exit("error: Stage-A python not found; pass --python or set STEP2BLEND_PYTHON (exit 2)")


def runtime_info(blender: Path, py: Path) -> dict:
    info = {"blender": str(blender), "python": str(py), "platform": platform.platform(), "host": socket.gethostname()}
    snippet = ("import sys; print(sys.version.split()[0]); import OCP; v='?'\n"
               "try:\n from OCP.Standard import Standard_Version; v=Standard_Version.String_s()\n"
               "except Exception:\n v=getattr(OCP,'__version__','?')\n"
               "print(v)")
    try:
        r = subprocess.run([str(py), "-c", snippet], capture_output=True, text=True, timeout=120,
                           env={**os.environ, "PYTHONNOUSERSITE": "1"})
        lines = r.stdout.split()
        info["python_version"] = lines[0] if lines else "?"
        info["occt"] = lines[1] if len(lines) > 1 else "?"
        info["ocp_ok"] = r.returncode == 0
        if r.returncode != 0:
            info["ocp_error"] = r.stderr.strip()[-300:]
    except Exception as e:  # noqa
        info["ocp_ok"] = False
        info["ocp_error"] = str(e)
    try:
        r = subprocess.run([str(blender), "--version"], capture_output=True, text=True, timeout=60)
        info["blender_version"] = r.stdout.splitlines()[0].strip() if r.stdout else "?"
    except Exception:  # noqa
        info["blender_version"] = "?"
    return info


def find_steps(d: Path, only: str | None) -> list[Path]:
    steps = sorted(p for p in d.iterdir() if p.is_file() and is_step_file(p))
    if only:
        steps = [p for p in steps if p.stem == only]
    stems = {}
    for p in steps:
        stems.setdefault(p.stem, []).append(p)
    dup = {k: v for k, v in stems.items() if len(v) > 1}
    if dup:
        sys.exit(f"error: same stem with different extensions would clobber outputs: {dup} (exit 2)")
    return steps


def needs_run(op: OutputPaths, sha: str, params: dict, force: bool, stage: str):
    if force:
        return True, "forced"
    if stage == "b":
        return True, "stage-b-requested"
    if not op.manifest.exists():
        return True, "no-manifest"
    try:
        m = load_json(op.manifest)
    except Exception:  # noqa
        return True, "manifest-unreadable"
    if m.get("status") != "ok":
        return True, f"status-{m.get('status')}"
    if m.get("source", {}).get("sha256") != sha:
        return True, "sha-changed"
    if m.get("params") != params:
        return True, "params-changed"
    if m.get("tool_version", "0").split(".")[0] != TOOL_VERSION.split(".")[0]:
        return True, "tool-major-changed"
    if not op.blend.exists() or not op.glb.exists():
        return True, "outputs-missing"
    return False, "up-to-date"


def run_stage(name: str, cmd: list[str], log_fp, timeout_s: float, env: dict | None = None) -> dict:
    t0 = time.time()
    log_fp.write(f"\n### stage {name} @ {dt.datetime.now().isoformat(timespec='seconds')}\n$ {' '.join(cmd)}\n")
    log_fp.flush()
    tail: list[str] = []
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                         start_new_session=True, env=env)
    try:
        assert p.stdout is not None
        deadline = t0 + timeout_s
        for line in p.stdout:
            print(f"  [{name}] {line.rstrip()}", flush=True)
            log_fp.write(line)
            tail.append(line.rstrip())
            tail = tail[-30:]
            if time.time() > deadline:
                raise TimeoutError
        rc = p.wait(timeout=max(1.0, deadline - time.time()))
    except (TimeoutError, subprocess.TimeoutExpired):
        os.killpg(os.getpgid(p.pid), signal.SIGKILL)
        rc = -9
        tail.append(f"TIMEOUT after {timeout_s/3600:.1f} h")
    log_fp.flush()
    return {"rc": rc, "seconds": round(time.time() - t0, 1), "tail": tail}


def convert_one(step: Path, a, blender: Path, py: Path, rt: dict, params: dict) -> str:
    op = OutputPaths(step)
    op.aux_dir.mkdir(parents=True, exist_ok=True)
    sha = sha256_file(step)
    run, reason = needs_run(op, sha, params, a.force, a.stage)
    if not run:
        print(f"{step.name}: skipped ({reason})")
        return "skipped"
    if a.dry_run:
        print(f"{step.name}: would convert ({reason})")
        return "dry-run"
    for junk in list(op.aux_dir.glob("*.tmp")) + [op.dir / f"{op.stem}.tmp.blend"]:
        if junk.exists():
            junk.unlink()
    manifest = {"tool_version": TOOL_VERSION, "status": "running", "reason": reason,
                "source": {"path": str(step), "bytes": step.stat().st_size, "sha256": sha,
                           "mtime": dt.datetime.fromtimestamp(step.stat().st_mtime).isoformat(timespec="seconds")},
                "params": params, "runtime": rt, "stages": {},
                "outputs": {"blend": str(op.blend), "glb": str(op.glb), "aux_dir": str(op.aux_dir)}}
    dump_json(manifest, op.manifest)
    env = {**os.environ, "PYTHONNOUSERSITE": "1", "PYTHONUNBUFFERED": "1"}
    timeout_s = a.timeout_hours * 3600
    meta = json.dumps({"source_step": step.name, "source_sha256": sha, "params": params})
    status = "ok"
    with open(op.log, "a", encoding="utf-8") as lf:
        lf.write(f"\n===== step2blend {TOOL_VERSION} run {dt.datetime.now().isoformat(timespec='seconds')} ({reason}) =====\n")

        def fail(stage: str, res: dict):
            manifest.update(status="failed", failed_stage=stage, error_tail=res["tail"])
            dump_json(manifest, op.manifest)
            print(f"{step.name}: FAILED in stage {stage} (rc={res['rc']}); see {op.log}")

        if a.stage in ("all", "a"):
            cmd = [str(py), str(HERE / "step_to_gltf.py"), "--step", str(step), "--aux-dir", str(op.aux_dir),
                   "--raw-glb", str(op.raw_glb), "--linear-deflection", str(params["linear_deflection_mm"]),
                   "--angular-deflection", str(params["angular_deflection_rad"]), "--min-size", str(params["min_size_mm"])]
            if not params["colors"]:
                cmd.append("--no-colors")
            res = run_stage("A", cmd, lf, timeout_s, env)
            manifest["stages"]["a"] = res
            if res["rc"] != 0:
                fail("a", res)
                return "failed"
            res = run_stage("A2", [str(py), str(HERE / "annotate_glb.py"), "--raw", str(op.raw_glb),
                                   "--assembly", str(op.assembly_json), "--out", str(op.glb), "--meta", meta], lf, timeout_s, env)
            manifest["stages"]["annotate"] = res
            if res["rc"] != 0:
                fail("a2", res)
                return "failed"
            if not a.keep_raw and op.raw_glb.exists():
                op.raw_glb.unlink()
            if a.lod:
                lod_raw = op.aux_dir / "raw_lod1.glb"
                cmd_lod = [str(py), str(HERE / "step_to_gltf.py"), "--step", str(step), "--aux-dir", str(op.aux_dir / "lod1"),
                           "--raw-glb", str(lod_raw), "--linear-deflection", str(a.lod),
                           "--angular-deflection", str(max(params["angular_deflection_rad"], 0.5)), "--min-size", str(max(params["min_size_mm"], a.lod / 4))]
                if not params["colors"]:
                    cmd_lod.append("--no-colors")
                res = run_stage("A-lod", cmd_lod, lf, timeout_s, env)
                manifest["stages"]["a_lod"] = res
                if res["rc"] == 0:
                    res = run_stage("A2-lod", [str(py), str(HERE / "annotate_glb.py"), "--raw", str(lod_raw),
                                               "--assembly", str(op.aux_dir / "lod1" / "assembly.json"),
                                               "--out", str(op.dir / f"{op.stem}_lod1.glb"), "--meta", meta], lf, timeout_s, env)
                    manifest["stages"]["annotate_lod"] = res
                    if lod_raw.exists() and not a.keep_raw:
                        lod_raw.unlink()
                if res["rc"] != 0:
                    print(f"{step.name}: LOD generation failed (non-fatal)")
                    manifest["lod_failed"] = True
        if a.stage in ("all", "b"):
            for need in (op.glb, op.assembly_json, op.stats_json):
                if not need.exists():
                    res = {"rc": 1, "seconds": 0, "tail": [f"missing {need}"]}
                    fail("b", res)
                    return "failed"
            cmd = [str(blender), "-b", "--factory-startup", "-noaudio", "--python-exit-code", "1",
                   "--python", str(HERE / "gltf_to_blend.py"), "--", "--glb", str(op.glb), "--assembly", str(op.assembly_json),
                   "--stats", str(op.stats_json), "--out", str(op.blend), "--aux-dir", str(op.aux_dir),
                   "--origin", a.origin, "--collection-depth", str(a.collection_depth), "--meta", meta]
            if a.merge_vertices:
                cmd.append("--merge-vertices")
            if a.no_preview:
                cmd.append("--no-preview")
            res = run_stage("B", cmd, lf, timeout_s, env)
            manifest["stages"]["b"] = res
            checks = load_json(op.checks_json) if op.checks_json.exists() else {}
            manifest["checks"] = checks
            if res["rc"] != 0 or not checks or not all(v["ok"] for v in checks.values()):
                fail("b", res)
                return "failed"
    manifest["status"] = status
    manifest["finished"] = dt.datetime.now().isoformat(timespec="seconds")
    if op.stats_json.exists():
        st = load_json(op.stats_json)
        manifest["summary"] = {"nodes": st["counts"]["nodes"], "parts": st["counts"]["parts"],
                               "triangles_instanced": st["triangles_instanced"],
                               "blend_mb": round(op.blend.stat().st_size / 1e6, 1) if op.blend.exists() else None,
                               "glb_mb": round(op.glb.stat().st_size / 1e6, 1) if op.glb.exists() else None}
    dump_json(manifest, op.manifest)
    s = manifest.get("summary", {})
    tA = manifest["stages"].get("a", {}).get("seconds", 0)
    tB = manifest["stages"].get("b", {}).get("seconds", 0)
    print(f"{step.name}: ok  A {tA}s  B {tB}s  {s.get('parts')} parts  {s.get('triangles_instanced')} tris  "
          f"blend {s.get('blend_mb')} MB  glb {s.get('glb_mb')} MB")
    return "ok"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path)
    ap.add_argument("--file", type=Path)
    ap.add_argument("--only")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--stage", choices=["all", "a", "b"], default="all")
    ap.add_argument("--preset", choices=sorted(PRESETS), default="vr")
    ap.add_argument("--linear-deflection", type=float)
    ap.add_argument("--angular-deflection", type=float)
    ap.add_argument("--min-size", type=float)
    ap.add_argument("--lod", type=float, help="also write <stem>_lod1.glb at this linear deflection (mm)")
    ap.add_argument("--no-colors", action="store_true")
    ap.add_argument("--merge-vertices", action="store_true")
    ap.add_argument("--origin", choices=["bbox", "keep"], default="bbox")
    ap.add_argument("--collection-depth", type=int, default=2)
    ap.add_argument("--blender")
    ap.add_argument("--python")
    ap.add_argument("--timeout-hours", type=float, default=6.0)
    ap.add_argument("--keep-raw", action="store_true")
    ap.add_argument("--no-preview", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--version", action="version", version=f"step2blend {TOOL_VERSION}")
    a = ap.parse_args(argv)
    if not a.dir and not a.file:
        ap.error("--dir or --file required")
    lin, ang, mins = PRESETS[a.preset]
    params = {"preset": a.preset,
              "linear_deflection_mm": a.linear_deflection if a.linear_deflection is not None else lin,
              "angular_deflection_rad": a.angular_deflection if a.angular_deflection is not None else ang,
              "min_size_mm": a.min_size if a.min_size is not None else mins,
              "colors": not a.no_colors, "merge_vertices": a.merge_vertices, "origin": a.origin,
              "collection_depth": a.collection_depth, "lod_mm": a.lod}
    steps = [a.file.resolve()] if a.file else find_steps(a.dir.resolve(), a.only)
    if not steps:
        print("no STEP files found")
        return 0
    blender = find_blender(a.blender)
    py = find_python(a.python, blender)
    rt = runtime_info(blender, py)
    print(f"step2blend {TOOL_VERSION}: blender={blender} python={py} occt={rt.get('occt')} ocp_ok={rt.get('ocp_ok')}")
    if not rt.get("ocp_ok") and a.stage != "b" and not a.dry_run:
        print("error: OCP not importable with the Stage-A python; run setup_runtime.sh (exit 2)")
        return 2
    results = {}
    for s in steps:
        try:
            results[s.name] = convert_one(s, a, blender, py, rt, params)
        except KeyboardInterrupt:
            print("interrupted")
            return 1
    print("\nsummary: " + ", ".join(f"{k}={v}" for k, v in results.items()))
    return 1 if any(v == "failed" for v in results.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
