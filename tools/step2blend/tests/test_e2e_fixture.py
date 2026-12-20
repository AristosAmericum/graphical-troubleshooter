"""End-to-end: orchestrator on the synthetic fixture. Needs STEP2BLEND_E2E=1 plus a runtime
(STEP2BLEND_BLENDER / STEP2BLEND_PYTHON or discoverable). Run via run_tests.sh."""
import csv, json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE.parent
sys.path.insert(0, str(TOOL))


def blender():
    for c in (os.environ.get("STEP2BLEND_BLENDER"), Path.home() / "opt/blender/blender", "/Applications/Blender.app/Contents/MacOS/Blender"):
        if c and Path(c).exists():
            return str(c)
    return None


@unittest.skipUnless(os.environ.get("STEP2BLEND_E2E") == "1" and blender(), "set STEP2BLEND_E2E=1 with a runtime")
class TestE2E(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (HERE / "_out").mkdir(exist_ok=True)
        cls.tmp = Path(tempfile.mkdtemp(prefix="e2e_", dir=HERE / "_out"))
        shutil.copy(HERE / "fixtures/mini_asm.step", cls.tmp / "mini_asm.step")
        cls.run_tool(["--dir", str(cls.tmp)])
        cls.dump = cls.dump_blend(cls.tmp / "mini_asm.blend")

    @classmethod
    def run_tool(cls, args):
        r = subprocess.run([sys.executable, str(TOOL / "step2blend.py")] + args, capture_output=True, text=True)
        if r.returncode != 0:
            print(r.stdout[-4000:], r.stderr[-2000:])
        return r

    @classmethod
    def dump_blend(cls, blend):
        out = blend.with_suffix(".dump.json")
        subprocess.run([blender(), "-b", str(blend), "--python", str(TOOL / "dump_blend.py"), "--", "--json", "--out", str(out)],
                       capture_output=True, text=True, check=True)
        return json.loads(out.read_text())

    def obj(self, name):
        return next(o for o in self.dump["objects"] if o["name"] == name)

    def test_manifest_ok(self):
        m = json.loads((self.tmp / "mini_asm.step2blend/manifest.json").read_text())
        self.assertEqual(m["status"], "ok", m)
        self.assertTrue(all(v["ok"] for v in m["checks"].values()), m["checks"])
        self.assertTrue((self.tmp / "mini_asm.glb").exists())
        self.assertTrue((self.tmp / "mini_asm.step2blend/preview.png").stat().st_size > 20000)

    def test_scene(self):
        names = sorted(o["name"] for o in self.dump["objects"])
        self.assertEqual(names, sorted(["ROOT-ASM", "SUB-ASM", "SUB-ASM#2", "BOX-A", "BOX-A#2", "BOX-B", "BOX-B#2", "PLATE-C"]))
        self.assertEqual(sorted((m["name"], m["users"]) for m in self.dump["meshes"]), [("BOX-A", 2), ("BOX-B", 2), ("PLATE-C", 1)])
        s2 = self.obj("SUB-ASM#2")
        self.assertEqual(s2["type"], "EMPTY")
        for a, b in zip(s2["location"], [0.5, 0.0, 0.0]):
            self.assertAlmostEqual(a, b, 6)
        for a, b in zip(s2["rotation_quaternion_world"], [0.7071068, 0, 0, 0.7071068]):
            self.assertAlmostEqual(a, b, 5)
        self.assertEqual(self.obj("BOX-A#2")["parent"], "SUB-ASM#2")
        self.assertEqual(self.obj("BOX-A#2")["props"]["instance_index"], 2)
        self.assertEqual(self.obj("BOX-A#2")["props"]["xcaf_path"].count("/"), 2)
        self.assertEqual(sorted(self.obj("BOX-B")["materials"]), ["C_999999", "C_ff0000"])
        self.assertEqual(sum(o.get("polygons", 0) for o in self.dump["objects"]), 60)

    def test_origins_and_geometry(self):
        for a, b in zip(self.obj("BOX-A")["location"], [0.05, 0.025, 0.01]):
            self.assertAlmostEqual(a, b, 6)
        for a, b in zip(self.obj("BOX-A#2")["location"], [0.475, 0.05, 0.01]):
            self.assertAlmostEqual(a, b, 6)
        bb = self.obj("BOX-A#2")["bbox_world"]
        mn = [min(p[i] for p in bb) for i in range(3)]
        mx = [max(p[i] for p in bb) for i in range(3)]
        for a, b in zip(mn + mx, [0.45, 0, 0, 0.5, 0.1, 0.02]):
            self.assertAlmostEqual(a, b, 5)
        pc = self.obj("PLATE-C")["location"]
        for a, b in zip(pc, [0.1, 0.1, 0.305]):
            self.assertAlmostEqual(a, b, 6)

    def test_parts_csv_and_idempotency(self):
        with open(self.tmp / "mini_asm.step2blend/parts.csv", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 8)
        self.assertEqual(sum(1 for r in rows if r["kind"] == "part"), 5)
        before = (self.tmp / "mini_asm.blend").stat().st_mtime
        r = self.run_tool(["--dir", str(self.tmp)])
        self.assertIn("skipped", r.stdout)
        self.assertEqual((self.tmp / "mini_asm.blend").stat().st_mtime, before)
        csv1 = (self.tmp / "mini_asm.step2blend/parts.csv").read_bytes()
        r = self.run_tool(["--dir", str(self.tmp), "--stage", "b"])
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertEqual((self.tmp / "mini_asm.step2blend/parts.csv").read_bytes(), csv1)

    def test_failure_path(self):
        bad = Path(tempfile.mkdtemp(prefix="e2e_bad_", dir=HERE / "_out"))
        shutil.copy(HERE / "fixtures/mini_asm.step", bad / "mini_asm.step")
        r = self.run_tool(["--dir", str(bad), "--stage", "b"])
        self.assertEqual(r.returncode, 1)
        m = json.loads((bad / "mini_asm.step2blend/manifest.json").read_text())
        self.assertEqual(m["status"], "failed")
        self.assertEqual(m["failed_stage"], "b")


if __name__ == "__main__":
    unittest.main()
