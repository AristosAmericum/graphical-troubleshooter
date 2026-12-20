#!/usr/bin/env python3
"""OCP API probe for step2blend. Run with the Stage-A interpreter (Blender's python + cadquery-ocp).

Builds a tiny XCAF assembly (ROOT -> BOX at +100 mm X), exercises every OCP call the pipeline
relies on, writes probe.glb and reports what the glTF writer actually emitted (node names, scale, axes).
Exit 1 if any critical call fails.
"""
import json, os, struct, sys, tempfile

crit_fail = []
def check(name, fn, critical=True):
    try:
        v = fn()
        print(f"PASS {name}: {v!r}"[:200])
        return v
    except Exception as e:  # noqa
        print(f"FAIL {name}: {type(e).__name__}: {e}"[:300])
        if critical: crit_fail.append(name)
        return None

from OCP.TCollection import TCollection_ExtendedString, TCollection_AsciiString
from OCP.TDocStd import TDocStd_Document
from OCP.XCAFApp import XCAFApp_Application
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ShapeTool, XCAFDoc_ColorType
from OCP.TDF import TDF_Label, TDF_Tool
from OCP.TDataStd import TDataStd_Name
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.gp import gp_Trsf, gp_Vec, gp_Pnt
from OCP.TopLoc import TopLoc_Location
from OCP.Quantity import Quantity_Color, Quantity_TypeOfColor, Quantity_ColorRGBA
from OCP.IMeshTools import IMeshTools_Parameters
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_ShapeEnum
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.RWGltf import RWGltf_CafWriter
from OCP.RWMesh import RWMesh_CoordinateSystem, RWMesh_NameFormat
from OCP.Message import Message_ProgressRange
from OCP.STEPCAFControl import STEPCAFControl_Writer, STEPCAFControl_Reader
from OCP.STEPControl import STEPControl_StepModelType
from OCP.IFSelect import IFSelect_ReturnStatus

def labelseq():
    try:
        from OCP.TDF import TDF_LabelSequence
        return TDF_LabelSequence()
    except ImportError:
        from OCP.collections import Sequence_TDF_Label
        return Sequence_TDF_Label()
def strmap():
    try:
        from OCP.TColStd import TColStd_IndexedDataMapOfStringString
        return TColStd_IndexedDataMapOfStringString()
    except ImportError:
        from OCP.collections import IndexedDataMap_TCollection_AsciiString_TCollection_AsciiString as M
        return M()

# ---- build doc
app = XCAFApp_Application.GetApplication_s()
doc = TDocStd_Document(TCollection_ExtendedString("BinXCAF"))
check("app.InitDocument", lambda: app.InitDocument(doc), critical=False)
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
box = BRepPrimAPI_MakeBox(1000.0, 500.0, 200.0).Shape()
root = st.NewShape(); TDataStd_Name.Set_s(root, TCollection_ExtendedString("ROOT"))
part = st.AddShape(box, False); TDataStd_Name.Set_s(part, TCollection_ExtendedString("BOX"))
t = gp_Trsf(); t.SetTranslation(gp_Vec(100, 0, 0))
comp = st.AddComponent(root, part, TopLoc_Location(t))
TDataStd_Name.Set_s(comp, TCollection_ExtendedString("BOX-inst"))
ct.SetColor(part, Quantity_Color(0.2, 0.7, 0.2, Quantity_TypeOfColor.Quantity_TOC_RGB), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
st.UpdateAssemblies()

# ---- traversal calls
free = labelseq(); st.GetFreeShapes(free)
check("GetFreeShapes.Length", lambda: free.Length())
top = free.Value(1)
def entry(l):
    s = TCollection_AsciiString(); TDF_Tool.Entry_s(l, s); return s.ToCString()
check("TDF_Tool.Entry_s", lambda: entry(top))
def name(l):
    n = TDataStd_Name()
    return n.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(), n) else ""
check("TDataStd_Name read", lambda: name(top))
check("IsAssembly_s(top)", lambda: XCAFDoc_ShapeTool.IsAssembly_s(top))
comps = labelseq(); check("GetComponents_s", lambda: XCAFDoc_ShapeTool.GetComponents_s(top, comps, False))
c0 = comps.Value(1)
ref = TDF_Label()
check("GetReferredShape_s", lambda: (XCAFDoc_ShapeTool.GetReferredShape_s(c0, ref), not ref.IsNull(), name(ref)))
check("IsReference_s", lambda: XCAFDoc_ShapeTool.IsReference_s(c0))
check("IsSimpleShape_s(ref)", lambda: XCAFDoc_ShapeTool.IsSimpleShape_s(ref))
loc = check("GetLocation_s", lambda: XCAFDoc_ShapeTool.GetLocation_s(c0))
check("Trsf.Value(1,4)", lambda: loc.Transformation().Value(1, 4))
check("Trsf.IsNegative", lambda: loc.Transformation().IsNegative())
shp = check("GetShape_s(ref)", lambda: XCAFDoc_ShapeTool.GetShape_s(ref))
check("ColorTool.GetColor(shape)", lambda: (lambda q: (ct.GetColor(shp, XCAFDoc_ColorType.XCAFDoc_ColorSurf, q), q.GetRGB().Red()))(Quantity_ColorRGBA()), critical=False)
check("SetLengthUnit_s", lambda: XCAFDoc_DocumentTool.SetLengthUnit_s(doc, 0.001), critical=False)

# ---- meshing
p = IMeshTools_Parameters(); p.Deflection = 0.5; p.Angle = 0.35; p.Relative = False; p.InParallel = True; p.MinSize = 0.1
check("BRepMesh_IncrementalMesh(params)", lambda: BRepMesh_IncrementalMesh(shp, p).IsDone())
def tri_count(s):
    n = 0; ex = TopExp_Explorer(s, TopAbs_ShapeEnum.TopAbs_FACE)
    while ex.More():
        tr = BRep_Tool.Triangulation_s(ex.Current(), TopLoc_Location())
        if tr is not None: n += tr.NbTriangles()
        ex.Next()
    return n
check("triangle count", lambda: tri_count(shp))
b = Bnd_Box(); check("BRepBndLib.AddOptimal_s", lambda: (BRepBndLib.AddOptimal_s(shp, b, True, False), b.CornerMax().X()))

# ---- glTF writer
out = os.path.join(os.environ.get("STEP2BLEND_SCRATCH", tempfile.gettempdir()), "probe.glb")
w = RWGltf_CafWriter(TCollection_AsciiString(out), True)
def conv():
    c = w.ChangeCoordinateSystemConverter()
    c.SetInputLengthUnit(0.001); c.SetOutputLengthUnit(1.0)
    c.SetInputCoordinateSystem(RWMesh_CoordinateSystem.RWMesh_CoordinateSystem_Zup)
    c.SetOutputCoordinateSystem(RWMesh_CoordinateSystem.RWMesh_CoordinateSystem_glTF)
    w.SetCoordinateSystemConverter(c)
    return (c.InputLengthUnit(), c.OutputLengthUnit())
check("CoordinateSystemConverter", conv)
check("SetNodeNameFormat", lambda: w.SetNodeNameFormat(RWMesh_NameFormat.RWMesh_NameFormat_ProductAndInstanceAndOcaf), critical=False)
check("SetMeshNameFormat", lambda: w.SetMeshNameFormat(RWMesh_NameFormat.RWMesh_NameFormat_Product), critical=False)
check("SetMergeFaces", lambda: w.SetMergeFaces(True), critical=False)
check("SetParallel", lambda: w.SetParallel(True), critical=False)
check("SetSplitIndices16", lambda: w.SetSplitIndices16(False), critical=False)
check("Perform", lambda: w.Perform(doc, strmap(), Message_ProgressRange()))
check("glb size", lambda: os.path.getsize(out))

with open(out, "rb") as f:
    f.read(12); ln = struct.unpack("<I", f.read(4))[0]; f.read(4); j = json.loads(f.read(ln))
print("GLB nodes:", [(n.get("name"), n.get("translation"), n.get("mesh"), n.get("children")) for n in j["nodes"]])
print("GLB meshes:", [m.get("name") for m in j["meshes"]], "materials:", len(j.get("materials", [])))
pos = [a for a in j["accessors"] if a.get("type") == "VEC3" and "max" in a]
print("POSITION accessor min/max (expect metres, Y-up: x<=1.0, y<=0.2, z in [-0.5,0]):", pos[0]["min"], pos[0]["max"])
print("scene extras/asset:", j.get("asset"))

# ---- STEP writer/reader roundtrip
sp = os.path.join(os.path.dirname(out), "probe.step")
def write_step():
    wr = STEPCAFControl_Writer(); wr.SetColorMode(True); wr.SetNameMode(True)
    wr.Transfer(doc, STEPControl_StepModelType.STEPControl_AsIs)
    return wr.Write(sp) == IFSelect_ReturnStatus.IFSelect_RetDone
check("STEPCAFControl_Writer", write_step)
def read_step():
    r = STEPCAFControl_Reader(); r.SetColorMode(True); r.SetNameMode(True)
    assert r.ReadFile(sp) == IFSelect_ReturnStatus.IFSelect_RetDone
    d2 = TDocStd_Document(TCollection_ExtendedString("BinXCAF")); app.InitDocument(d2)
    assert r.Transfer(d2)
    st2 = XCAFDoc_DocumentTool.ShapeTool_s(d2.Main()); fs = labelseq(); st2.GetFreeShapes(fs)
    return (fs.Length(), name(fs.Value(1)), XCAFDoc_ShapeTool.IsAssembly_s(fs.Value(1)))
check("STEPCAFControl_Reader roundtrip", read_step)

print("\nCRITICAL FAILURES:", crit_fail or "none")
sys.exit(1 if crit_fail else 0)
