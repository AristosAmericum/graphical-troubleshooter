import io, json, struct, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import annotate_glb as ag


def make_glb(gltf: dict, bin_bytes: bytes) -> bytes:
    body = json.dumps(gltf, separators=(",", ":")).encode()
    body += b" " * (-len(body) % 4)
    bin_bytes += b"\0" * (-len(bin_bytes) % 4)
    out = struct.pack("<III", ag.GLB_MAGIC, 2, 12 + 8 + len(body) + 8 + len(bin_bytes))
    out += struct.pack("<II", len(body), ag.CHUNK_JSON) + body
    out += struct.pack("<II", len(bin_bytes), 0x004E4942) + bin_bytes
    return out


def assembly():
    nodes = [
        {"path": "0:1:1:1", "parent_path": None, "depth": 0, "entry": "0:1:1:1", "product": "0:1:1:1", "part_number": "P", "instance_name": "P", "is_assembly": True},
        {"path": "0:1:1:1/0:1:1:1:1", "parent_path": "0:1:1:1", "depth": 1, "entry": "0:1:1:1:1", "product": "0:1:1:2", "part_number": "S", "instance_name": "S", "is_assembly": True},
        {"path": "0:1:1:1/0:1:1:1:1/0:1:1:2:1", "parent_path": "0:1:1:1/0:1:1:1:1", "depth": 2, "entry": "0:1:1:2:1", "product": "0:1:1:3", "part_number": "B", "instance_name": "B", "is_assembly": False},
        {"path": "0:1:1:1/0:1:1:1:2", "parent_path": "0:1:1:1", "depth": 1, "entry": "0:1:1:1:2", "product": "0:1:1:2", "part_number": "S", "instance_name": "S", "is_assembly": True},
        {"path": "0:1:1:1/0:1:1:1:2/0:1:1:2:1", "parent_path": "0:1:1:1/0:1:1:1:2", "depth": 2, "entry": "0:1:1:2:1", "product": "0:1:1:3", "part_number": "B", "instance_name": "B", "is_assembly": False},
    ]
    from common import assign_object_names
    assign_object_names(nodes)
    products = {"0:1:1:1": {"name": "P", "is_assembly": True, "triangles": 0}, "0:1:1:2": {"name": "S", "is_assembly": True, "triangles": 0},
                "0:1:1:3": {"name": "B", "is_assembly": False, "triangles": 2}}
    return {"source_step": "t.step", "source_sha256": "abc", "nodes": nodes, "products": products}


def gltf_doc():
    # two meshes with identical POSITION bytes (instances of product B), one bufferView each
    pos = struct.pack("<9f", 0, 0, 0, 1, 0, 0, 0, 1, 0)
    return {
        "asset": {"version": "2.0", "generator": "occ"},
        "scenes": [{"nodes": [0]}],
        "nodes": [
            {"name": "P [0:1:1:1]", "children": [1, 3]},
            {"name": "S [0:1:1:1:1]", "children": [2]},
            {"name": "B [0:1:1:2:1]", "mesh": 0},
            {"name": "S [0:1:1:1:2]", "children": [4]},
            {"name": "B [0:1:1:2:1]", "mesh": 1},
        ],
        "meshes": [{"name": "B", "primitives": [{"attributes": {"POSITION": 0}, "material": 0}]},
                   {"name": "B", "primitives": [{"attributes": {"POSITION": 1}, "material": 0}]}],
        "accessors": [{"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3"},
                      {"bufferView": 1, "componentType": 5126, "count": 3, "type": "VEC3"}],
        "bufferViews": [{"buffer": 0, "byteOffset": 0, "byteLength": 36}, {"buffer": 0, "byteOffset": 36, "byteLength": 36}],
        "buffers": [{"byteLength": 72}],
        "materials": [{"name": "m"}],
    }, pos + pos


class TestAnnotate(unittest.TestCase):
    def test_names_extras_and_roundtrip(self):
        g, binb = gltf_doc()
        raw = make_glb(g, binb)
        fp = io.BytesIO(raw)
        j, bin_start = ag.read_glb_header(fp)
        rep = ag.annotate(j, assembly(), {"source_step": "t.step"})
        self.assertEqual(rep["mapped"], 5)
        self.assertEqual([n["name"] for n in j["nodes"]], ["P", "S", "B", "S#2", "B#2"])
        self.assertEqual(j["nodes"][4]["extras"]["xcaf_path"], "0:1:1:1/0:1:1:1:2/0:1:1:2:1")
        self.assertEqual(j["nodes"][4]["extras"]["kind"], "part")
        self.assertEqual(j["nodes"][1]["extras"]["kind"], "assembly")
        self.assertEqual(j["scenes"][0]["extras"]["source_step"], "t.step")
        self.assertIn("step2blend", j["asset"]["generator"])
        ag.dedupe_meshes(j, fp, bin_start, rep)
        self.assertEqual(rep["meshes_merged"], 1)
        self.assertEqual(len(j["meshes"]), 1)
        self.assertEqual([n.get("mesh") for n in j["nodes"]], [None, None, 0, None, 0])
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "o.glb"
            ag.write_glb(out, j, fp, bin_start)
            data = out.read_bytes()
            self.assertEqual(struct.unpack("<I", data[8:12])[0], len(data))
            j2, bs2 = ag.read_glb_header(io.BytesIO(data))
            self.assertEqual((20 + struct.unpack("<I", data[12:16])[0]) % 4, 0)
            self.assertEqual(data[bs2:], raw[bin_start:])  # BIN chunk byte-identical

    def test_unmapped_and_missing_mesh(self):
        g, binb = gltf_doc()
        g["nodes"][2]["name"] = "garbage"
        j, _ = ag.read_glb_header(io.BytesIO(make_glb(g, binb)))
        rep = ag.annotate(j, assembly(), {})
        self.assertTrue(rep["unmapped"])
        g, binb = gltf_doc()
        del g["nodes"][4]["mesh"]
        j, _ = ag.read_glb_header(io.BytesIO(make_glb(g, binb)))
        rep = ag.annotate(j, assembly(), {})
        self.assertEqual(rep["missing_mesh_paths"], ["0:1:1:1/0:1:1:1:2/0:1:1:2:1"])

    def test_dedupe_keeps_different_geometry(self):
        g, binb = gltf_doc()
        binb = binb[:36] + struct.pack("<9f", 0, 0, 0, 2, 0, 0, 0, 2, 0)
        fp = io.BytesIO(make_glb(g, binb))
        j, bs = ag.read_glb_header(fp)
        rep = ag.annotate(j, assembly(), {})
        ag.dedupe_meshes(j, fp, bs, rep)
        self.assertEqual(rep["meshes_merged"], 0)
        self.assertEqual(len(rep["dedupe_mismatch"]), 1)


if __name__ == "__main__":
    unittest.main()
