#!/usr/bin/env python3
"""Generate the small synthetic assembly STEP used by the tests (run with the Stage-A interpreter).

ROOT-ASM
  SUB-ASM            @ identity
    BOX-A            box 100x50x20 mm, green
    BOX-B  @ T(150,0,0)  box 40x40x40 mm, grey, +Z face red
  SUB-ASM#2          @ T(500,0,0) . Rz(+90 deg)
  PLATE-C @ T(0,0,300) box 200x200x10 mm, blue

Usage: make_synthetic_step.py OUT.step [--check]
"""
import math
import sys

from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.gp import gp_Trsf, gp_Vec, gp_Ax1, gp_Pnt, gp_Dir
from OCP.IFSelect import IFSelect_ReturnStatus
from OCP.Interface import Interface_Static
from OCP.Quantity import Quantity_Color, Quantity_TypeOfColor
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_StepModelType
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_ShapeEnum
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.XCAFApp import XCAFApp_Application
from OCP.XCAFDoc import XCAFDoc_ColorType, XCAFDoc_DocumentTool
from OCP.BRep import BRep_Tool
from OCP.TopoDS import TopoDS


def _name(label, s):
    TDataStd_Name.Set_s(label, TCollection_ExtendedString(s))


def _color(r, g, b):
    return Quantity_Color(r, g, b, Quantity_TypeOfColor.Quantity_TOC_RGB)


def build_doc():
    app = XCAFApp_Application.GetApplication_s()
    doc = TDocStd_Document(TCollection_ExtendedString("BinXCAF"))
    app.InitDocument(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())

    box_a = BRepPrimAPI_MakeBox(100.0, 50.0, 20.0).Shape()
    box_b = BRepPrimAPI_MakeBox(40.0, 40.0, 40.0).Shape()
    plate = BRepPrimAPI_MakeBox(200.0, 200.0, 10.0).Shape()

    lab_a = st.AddShape(box_a, False); _name(lab_a, "BOX-A")
    lab_b = st.AddShape(box_b, False); _name(lab_b, "BOX-B")
    lab_p = st.AddShape(plate, False); _name(lab_p, "PLATE-C")
    ct.SetColor(lab_a, _color(0.2, 0.7, 0.2), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
    ct.SetColor(lab_b, _color(0.6, 0.6, 0.6), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
    ct.SetColor(lab_p, _color(0.2, 0.4, 0.9), XCAFDoc_ColorType.XCAFDoc_ColorSurf)

    # red +Z face on BOX-B (face whose centre has max z)
    ex = TopExp_Explorer(box_b, TopAbs_ShapeEnum.TopAbs_FACE)
    top_face, top_z = None, -1e9
    while ex.More():
        f = TopoDS.Face_s(ex.Current())
        surf = BRep_Tool.Surface_s(f)
        p = surf.Value(20.0, 20.0)
        if p.Z() > top_z:
            top_z, top_face = p.Z(), f
        ex.Next()
    sub = st.AddSubShape(lab_b, top_face)
    _name(sub, "BOX-B-TOP")
    ct.SetColor(sub, _color(1.0, 0.0, 0.0), XCAFDoc_ColorType.XCAFDoc_ColorSurf)

    sub_asm = st.NewShape(); _name(sub_asm, "SUB-ASM")
    c = st.AddComponent(sub_asm, lab_a, TopLoc_Location()); _name(c, "BOX-A")
    t = gp_Trsf(); t.SetTranslation(gp_Vec(150, 0, 0))
    c = st.AddComponent(sub_asm, lab_b, TopLoc_Location(t)); _name(c, "BOX-B")

    root = st.NewShape(); _name(root, "ROOT-ASM")
    c = st.AddComponent(root, sub_asm, TopLoc_Location()); _name(c, "SUB-ASM")
    t2 = gp_Trsf(); t2.SetRotation(gp_Ax1(gp_Pnt(0, 0, 0), gp_Dir(0, 0, 1)), math.radians(90))
    t3 = gp_Trsf(); t3.SetTranslation(gp_Vec(500, 0, 0))
    c = st.AddComponent(root, sub_asm, TopLoc_Location(t3.Multiplied(t2))); _name(c, "SUB-ASM")
    t4 = gp_Trsf(); t4.SetTranslation(gp_Vec(0, 0, 300))
    c = st.AddComponent(root, lab_p, TopLoc_Location(t4)); _name(c, "PLATE-C")
    grid = int(__import__("os").environ.get("S2B_GRID", "0"))
    if grid:
        # scale test: grid x grid instances of a 20 mm box (8 unique products cycled) under one sub-assembly
        big = st.NewShape(); _name(big, "GRID-ASM")
        prods = []
        for k in range(8):
            lab = st.AddShape(BRepPrimAPI_MakeBox(20.0 + k, 20.0, 20.0).Shape(), False)
            _name(lab, f"G{k:03d}")
            ct.SetColor(lab, _color(0.3 + 0.08 * k, 0.5, 0.9 - 0.1 * k), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
            prods.append(lab)
        for i in range(grid):
            for j in range(grid):
                tt = gp_Trsf(); tt.SetTranslation(gp_Vec(30.0 * i, 30.0 * j, 400.0))
                c = st.AddComponent(big, prods[(i * grid + j) % 8], TopLoc_Location(tt)); _name(c, f"G{(i * grid + j) % 8:03d}")
        c = st.AddComponent(root, big, TopLoc_Location()); _name(c, "GRID-ASM")
    st.UpdateAssemblies()
    return doc


def write_step(doc, path):
    Interface_Static.SetCVal_s("write.step.schema", "AP214")
    w = STEPCAFControl_Writer()
    w.SetColorMode(True)
    w.SetNameMode(True)
    w.Transfer(doc, STEPControl_StepModelType.STEPControl_AsIs)
    return w.Write(str(path)) == IFSelect_ReturnStatus.IFSelect_RetDone


if __name__ == "__main__":
    out = sys.argv[1]
    ok = write_step(build_doc(), out)
    print("written" if ok else "FAILED", out)
    sys.exit(0 if ok else 1)
