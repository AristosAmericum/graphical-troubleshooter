import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import OutputPaths, assign_object_names, is_step_file, safe_name


class TestNaming(unittest.TestCase):
    def test_sequence(self):
        nodes = [{"part_number": p} for p in ["A", "B", "A", "A"]]
        assign_object_names(nodes)
        self.assertEqual([n["object_name"] for n in nodes], ["A", "B", "A#2", "A#3"])
        self.assertEqual([n["instance_index"] for n in nodes], [1, 1, 2, 3])

    def test_empty_name(self):
        nodes = [{"part_number": ""}, {}]
        assign_object_names(nodes)
        self.assertEqual([n["object_name"] for n in nodes], ["unnamed", "unnamed#2"])

    def test_safe_name_clamp(self):
        long = "X" * 100 + "#12"
        s = safe_name(long)
        self.assertLessEqual(len(s.encode()), 63)
        self.assertTrue(s.endswith("#12"))
        self.assertEqual(s, safe_name(long))
        self.assertEqual(safe_name("short"), "short")


class TestPaths(unittest.TestCase):
    def test_outputs(self):
        op = OutputPaths(Path("/x/model01.stp"))
        self.assertEqual(op.blend, Path("/x/model01.blend"))
        self.assertEqual(op.glb, Path("/x/model01.glb"))
        self.assertEqual(op.aux_dir, Path("/x/model01.step2blend"))
        self.assertTrue(str(OutputPaths.tmp(op.blend)).endswith("model01.tmp.blend"))
        self.assertTrue(str(OutputPaths.tmp(op.glb)).endswith(".glb.tmp"))

    def test_is_step_file(self):
        self.assertTrue(is_step_file("/x/a.STP"))
        self.assertTrue(is_step_file("/x/a.step"))
        self.assertFalse(is_step_file("/x/a.step.tmp"))
        self.assertFalse(is_step_file("/x/model01.step2blend/raw.glb"))
        self.assertFalse(is_step_file("/x/a.glb"))


if __name__ == "__main__":
    unittest.main()
