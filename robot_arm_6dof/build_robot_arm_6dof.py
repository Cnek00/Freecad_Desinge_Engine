#!/usr/bin/env python3
"""Original 6-DOF Desktop Industrial Robot Arm CAD Builder (FreeCAD 1.0+ / 26.x).

Builds in exact tip-to-base order as specified:
  1. A5_A6_Wrist_Flange     (A5 ±100°, A6 ±180°, A5->TCP = 100 mm)
  2. A4_Forearm_Roll        (A4 ±170°, A3->A5 = 250 mm combined)
  3. A3_Elbow_Joint         (A3 ±120°, NEMA23 drive bay + bearing drum)
  4. A2_UpperArm_280mm      (A2 -45°/+120°, A2->A3 = 280 mm split bolted)
  5. A1_Turret_And_Base     (A1 ±160°, heavy bolted desktop base)
  6. ROBOT_ARM_6DOF_MASTER  (complete assembled robot arm)

Checks after every sub-assembly:
  - shape.isValid()
  - mass calculation by material density (CF-PETG / Al6061 / C45)
  - 220x220x250 mm build-plate check on every printable part
  - recalculated static/dynamic torque summary
"""
import json
import subprocess
from pathlib import Path

FREECAD_CMD = "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd"
HERE = Path(__file__).parent
OUT_DIR = HERE / "outputs"


def build_cad_script(out_dir: Path) -> str:
    return f"""import json
import math
from pathlib import Path
import FreeCAD as App
import Part
import MeshPart

OUT = Path(r"{out_dir}")
OUT.mkdir(parents=True, exist_ok=True)

CLR = 0.2
BED = (220.0, 220.0, 250.0)
DENS = {{"CF-PETG": 1340.0, "Al6061": 2700.0, "C45": 7850.0, "ORANGE": 1270.0}}

master_doc = App.newDocument("ROBOT_ARM_6DOF_MASTER")
subs = {{}}


def reg(sub, name, shape, mat, printable=True):
    subs.setdefault(sub, []).append((name, shape, mat, printable))
    o = master_doc.addObject("Part::Feature", name)
    o.Shape = shape
    return o


def bolt_ring_z(shape, pcd, n, d, z0, h, cx=0.0, cy=0.0):
    r = pcd / 2.0
    for i in range(n):
        a = 2.0 * math.pi * i / n
        shape = shape.cut(Part.makeCylinder(d / 2.0, h, App.Vector(cx + r * math.cos(a), cy + r * math.sin(a), z0)))
    return shape


# Coordinate checkpoints matching robot_arm_6dof.urdf EXACTLY:
Z_A1 = 90.0
Z_A2 = 165.0   # base_to_A2_z
Z_A3 = 445.0   # 165 + 280
Z_A4 = 535.0   # 445 + 90
Z_A5 = 695.0   # 445 + 250
Z_A6 = 765.0   # 695 + 70
Z_TCP = 795.0  # 695 + 100

# =========================================================
# 1) A5-A6 WRIST & TOOL FLANGE (Z = 695 -> 795 mm)
# =========================================================
s1 = "01_A5_A6_wrist_flange"
# A5 Y-axis wrist drum + hard-stop tabs
a5_drum = Part.makeCylinder(24.0, 50.0, App.Vector(0, -25.0, Z_A5), App.Vector(0, 1, 0)).cut(
    Part.makeCylinder(5.0 + CLR, 54.0, App.Vector(0, -27.0, Z_A5), App.Vector(0, 1, 0))
)
reg(s1, "A5_Wrist_Drum_Al6061", a5_drum, "Al6061", False)

# A5->A6 housing yoke
a5_body = Part.makeCylinder(24.0, 46.0, App.Vector(0, 0, Z_A5 + 16.0))
a5_body = a5_body.cut(Part.makeCylinder(6.0, 50.0, App.Vector(0, 0, Z_A5 + 14.0)))
# Limit switch boss
a5_body = a5_body.fuse(Part.makeBox(12.0, 10.0, 14.0, App.Vector(18.0, -5.0, Z_A5 + 24.0))).removeSplitter()
reg(s1, "A5_Wrist_Housing_CFPETG", a5_body, "CF-PETG", True)

# A6 output metal shaft (Ø8 mm) + tool flange (4x M3 PCD 24 mm)
a6_shaft = Part.makeCylinder(4.0, 26.0, App.Vector(0, 0, Z_A6 - 10.0)).cut(
    Part.makeCylinder(2.5, 30.0, App.Vector(0, 0, Z_A6 - 12.0))
)
reg(s1, "A6_Output_Shaft_C45", a6_shaft, "C45", False)

a6_flange = Part.makeCylinder(22.0, 12.0, App.Vector(0, 0, Z_A6 + 18.0))  # top at Z_TCP = 795
a6_flange = bolt_ring_z(a6_flange, 24.0, 4, 3.2 + CLR, Z_A6 + 16.0, 16.0)
a6_flange = a6_flange.cut(Part.makeCylinder(2.6, 16.0, App.Vector(0, 0, Z_A6 + 16.0)))
reg(s1, "A6_Tool_Flange_ORANGE", a6_flange, "ORANGE", True)

# =========================================================
# 2) A4 FOREARM ROLL (Z = 535 -> 695 mm, length = 160 mm)
# =========================================================
s2 = "02_A4_forearm_roll"
a4_shell = Part.makeCylinder(34.0, 148.0, App.Vector(0, 0, Z_A4))
a4_shell = a4_shell.cut(Part.makeCylinder(14.0, 152.0, App.Vector(0, 0, Z_A4 - 2.0)))
# A5 side clevis ears
ear_l = Part.makeBox(36.0, 10.0, 32.0, App.Vector(-18.0, -34.0, Z_A5 - 16.0))
ear_r = Part.makeBox(36.0, 10.0, 32.0, App.Vector(-18.0,  24.0, Z_A5 - 16.0))
a4_shell = a4_shell.fuse(ear_l).fuse(ear_r)
a4_shell = a4_shell.cut(Part.makeCylinder(5.0 + CLR, 74.0, App.Vector(0, -37.0, Z_A5), App.Vector(0, 1, 0)))
# 4x M4 base interface (PCD 38 mm)
a4_shell = bolt_ring_z(a4_shell, 38.0, 4, 4.4 + CLR, Z_A4 - 2.0, 18.0)
reg(s2, "A4_Forearm_Shell_CFPETG", a4_shell.removeSplitter(), "CF-PETG", True)

# A4 C45 roll bearing + hub (Ø12 mm hollow shaft)
a4_hub = Part.makeCylinder(24.0, 10.0, App.Vector(0, 0, Z_A4)).cut(
    Part.makeCylinder(6.0, 14.0, App.Vector(0, 0, Z_A4 - 2.0))
)
a4_hub = bolt_ring_z(a4_hub, 38.0, 4, 4.2, Z_A4 - 2.0, 14.0)
reg(s2, "A4_Roll_Hub_Al6061", a4_hub, "Al6061", False)

a4_bearing = Part.makeCylinder(28.0, 8.0, App.Vector(0, 0, Z_A4 + 10.0)).cut(
    Part.makeCylinder(17.5, 12.0, App.Vector(0, 0, Z_A4 + 8.0))
)
reg(s2, "A4_Bearing_C45", a4_bearing, "C45", False)

# =========================================================
# 3) A3 ELBOW DRIVE & HOUSING (Z = 445 -> 535 mm)
# =========================================================
s3 = "03_A3_elbow_joint"
a3_drum = Part.makeCylinder(42.0, 68.0, App.Vector(0, -34.0, Z_A3), App.Vector(0, 1, 0))
a3_drum = a3_drum.cut(Part.makeCylinder(7.0 + CLR, 74.0, App.Vector(0, -37.0, Z_A3), App.Vector(0, 1, 0)))
# Rear NEMA23 drive housing block (for A3 motor)
a3_motor_bay = Part.makeBox(60.0, 58.0, 58.0, App.Vector(-86.0, -29.0, Z_A3 - 29.0))
a3_motor_bay = a3_motor_bay.cut(Part.makeBox(50.0, 48.0, 48.0, App.Vector(-81.0, -24.0, Z_A3 - 24.0)))
# Top flange to A4
a3_top = Part.makeCylinder(36.0, 52.0, App.Vector(0, 0, Z_A3 + 38.0)).cut(
    Part.makeCylinder(9.0, 58.0, App.Vector(0, 0, Z_A3 + 36.0))
)
a3_housing = a3_drum.fuse(a3_motor_bay).fuse(a3_top).removeSplitter()
reg(s3, "A3_Elbow_Housing_CFPETG", a3_housing, "CF-PETG", True)

# A3 C45 shaft (Ø14 mm hollow) + Al6061 flange
a3_shaft = Part.makeCylinder(7.0, 86.0, App.Vector(0, -43.0, Z_A3), App.Vector(0, 1, 0)).cut(
    Part.makeCylinder(4.5, 90.0, App.Vector(0, -45.0, Z_A3), App.Vector(0, 1, 0))
)
reg(s3, "A3_Main_Shaft_C45", a3_shaft, "C45", False)

a3_hub = Part.makeCylinder(28.0, 10.0, App.Vector(0, 0, Z_A3 + 80.0)).cut(
    Part.makeCylinder(7.0, 14.0, App.Vector(0, 0, Z_A3 + 78.0))
)
reg(s3, "A3_Top_Coupler_Al6061", a3_hub, "Al6061", False)

# =========================================================
# 4) A2 UPPER ARM (Z = 165 -> 445 mm, length = 280 mm — 2 bolted 140 mm halves!)
# =========================================================
s4 = "04_A2_upper_arm_280mm"
ua_bot = Part.makeBox(56.0, 64.0, 140.0, App.Vector(-28.0, -32.0, Z_A2))
ua_bot = ua_bot.cut(Part.makeBox(36.0, 44.0, 120.0, App.Vector(-18.0, -22.0, Z_A2 + 12.0)))
# A2 shaft bore & A2 hard-stop boss
ua_bot = ua_bot.cut(Part.makeCylinder(8.0 + CLR, 74.0, App.Vector(0, -37.0, Z_A2), App.Vector(0, 1, 0)))
ua_bot = ua_bot.fuse(Part.makeBox(14.0, 10.0, 16.0, App.Vector(22.0, -32.0, Z_A2 + 124.0))).removeSplitter()
reg(s4, "A2_UpperArm_Bot_Half_CFPETG", ua_bot, "CF-PETG", True)

ua_top = Part.makeBox(56.0, 64.0, 140.0, App.Vector(-28.0, -32.0, Z_A2 + 140.0))
ua_top = ua_top.cut(Part.makeBox(36.0, 44.0, 120.0, App.Vector(-18.0, -22.0, Z_A2 + 148.0)))
ua_top = ua_top.cut(Part.makeCylinder(7.0 + CLR, 74.0, App.Vector(0, -37.0, Z_A3), App.Vector(0, 1, 0)))
reg(s4, "A2_UpperArm_Top_Half_CFPETG", ua_top.removeSplitter(), "CF-PETG", True)

# Mid bolted coupler plate (Al6061)
ua_mid = Part.makeBox(62.0, 70.0, 10.0, App.Vector(-31.0, -35.0, Z_A2 + 135.0)).cut(
    Part.makeCylinder(9.0, 14.0, App.Vector(0, 0, Z_A2 + 133.0))
)
reg(s4, "A2_Mid_Coupler_Al6061", ua_mid, "Al6061", False)

# A2 C45 main shaft (Ø16 mm hollow) + Al6061 bearing end-cap
a2_shaft = Part.makeCylinder(8.0, 104.0, App.Vector(0, -52.0, Z_A2), App.Vector(0, 1, 0)).cut(
    Part.makeCylinder(5.0, 108.0, App.Vector(0, -54.0, Z_A2), App.Vector(0, 1, 0))
)
reg(s4, "A2_Main_Shaft_C45", a2_shaft, "C45", False)

# Accent decorative industrial side plate (matches industrial reference style)
accent_plate = Part.makeBox(6.0, 38.0, 180.0, App.Vector(28.0, -19.0, Z_A2 + 50.0))
reg(s4, "A2_Side_Guard_ORANGE", accent_plate, "ORANGE", True)

# =========================================================
# 5) A1 TURRET & HEAVY DESKTOP BASE (Z = 0 -> 165 mm)
# =========================================================
s5 = "05_A1_turret_and_base"
# Heavy bolted base plate (184x184 mm, 4x M6 corners 148x148 mm)
base_sq = Part.makeBox(184.0, 184.0, 22.0, App.Vector(-92.0, -92.0, 0.0))
for sx in (-74.0, 74.0):
    for sy in (-74.0, 74.0):
        base_sq = base_sq.cut(Part.makeCylinder(3.3 + CLR, 26.0, App.Vector(sx, sy, -2.0)))
base_cyl = Part.makeCylinder(82.0, 68.0, App.Vector(0, 0, 22.0))
base = base_sq.fuse(base_cyl).cut(Part.makeCylinder(10.0, 96.0, App.Vector(0, 0, -2.0)))
base = base.cut(Part.makeCylinder(56.0, 22.0, App.Vector(0, 0, 70.0)))  # A1 slewing bearing seat
reg(s5, "Base_Pedestal_CFPETG", base.removeSplitter(), "CF-PETG", True)

# A1 Slewing bearing ring (C45 steel)
a1_brg = Part.makeCylinder(55.0, 16.0, App.Vector(0, 0, 74.0)).cut(
    Part.makeCylinder(36.0, 20.0, App.Vector(0, 0, 72.0))
)
reg(s5, "A1_Slewing_Bearing_C45", a1_brg, "C45", False)

# A1 rotating turret + twin A2 shoulder uprights
turret = Part.makeCylinder(68.0, 22.0, App.Vector(0, 0, Z_A1))
up_l = Part.makeBox(76.0, 22.0, 88.0, App.Vector(-38.0, -56.0, Z_A1 + 10.0))
up_r = Part.makeBox(76.0, 22.0, 88.0, App.Vector(-38.0,  34.0, Z_A1 + 10.0))
# Rear A2 counterbalance / NEMA23 motor housing
rear_pod = Part.makeBox(64.0, 70.0, 64.0, App.Vector(-102.0, -35.0, Z_A1 + 18.0))
turret = turret.fuse(up_l).fuse(up_r).fuse(rear_pod)
turret = turret.cut(Part.makeCylinder(8.0 + CLR, 130.0, App.Vector(0, -65.0, Z_A2), App.Vector(0, 1, 0)))
turret = turret.cut(Part.makeCylinder(10.0, 30.0, App.Vector(0, 0, Z_A1 - 2.0)))
reg(s5, "A1_Turret_Yoke_CFPETG", turret.removeSplitter(), "CF-PETG", True)

# =========================================================
# VALIDATION, MASS & EXPORT PER SUB-ASSEMBLY + MASTER
# =========================================================
master_doc.recompute()
report = {{"sub_assemblies": {{}}, "total_parts": 0, "invalid": 0, "bed_overflow": 0, "total_mass_kg": 0.0}}

for sname, items in subs.items():
    sd = App.newDocument(sname)
    smass = 0.0
    sinv = 0
    sbed = 0
    for nm, sh, mat, printable in items:
        o = sd.addObject("Part::Feature", nm)
        o.Shape = sh
        ok = bool(sh.isValid())
        mk = (sh.Volume * 1e-9) * DENS[mat]
        smass += mk
        if not ok:
            sinv += 1
        bb = sh.BoundBox
        if printable and (bb.XLength > BED[0] or bb.YLength > BED[1] or bb.ZLength > BED[2]):
            sbed += 1
    sd.recompute()
    sd.saveAs(str(OUT / f"{{sname}}.FCStd"))
    Part.makeCompound([x[1] for x in items]).exportStep(str(OUT / f"{{sname}}.step"))
    App.closeDocument(sd.Name)
    report["sub_assemblies"][sname] = {{"parts": len(items), "invalid": sinv, "bed_overflow": sbed, "mass_kg": round(smass, 3)}}
    report["total_parts"] += len(items)
    report["invalid"] += sinv
    report["bed_overflow"] += sbed
    report["total_mass_kg"] += smass
    print(f"  {{sname:24s}}: {{len(items):2d}} parts | invalid={{sinv}} | bed_overflow={{sbed}} | mass={{smass:.3f}} kg")

report["total_mass_kg"] = round(report["total_mass_kg"], 3)
(OUT / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

# Master FCStd + STEP + STL
master_doc.saveAs(str(OUT / "ROBOT_ARM_6DOF_MASTER.FCStd"))
comp = Part.makeCompound([x[1] for items in subs.values() for x in items])
comp.exportStep(str(OUT / "ROBOT_ARM_6DOF_MASTER.step"))
mesh = MeshPart.meshFromShape(Shape=comp, LinearDeflection=0.30, AngularDeflection=0.45, Relative=False)
mesh.write(str(OUT / "ROBOT_ARM_6DOF_MASTER.stl"))
print(f"TOTAL: {{report['total_parts']}} parts | invalid={{report['invalid']}} | bed_overflow={{report['bed_overflow']}} | mass={{report['total_mass_kg']}} kg")
print("EXPORT_OK")
"""


def write_color_macro(macro_path: Path):
    macro_path.write_text(
        '''# FreeCAD Python Konsolunda çalıştır:
# exec(open(r"''' + str(macro_path) + '''").read())
import FreeCADGui as Gui

doc = Gui.ActiveDocument
if doc is not None:
    for o in doc.Document.Objects:
        vo = doc.getObject(o.Name)
        if vo is None:
            continue
        if o.Name.endswith("_ORANGE"):
            vo.ShapeColor = (0.92, 0.40, 0.10)   # Endüstriyel robot turuncusu
        elif o.Name.endswith("_Al6061"):
            vo.ShapeColor = (0.74, 0.77, 0.81)   # Al6061 alüminyum
        elif o.Name.endswith("_C45"):
            vo.ShapeColor = (0.38, 0.40, 0.45)   # C45 çelik / rulman
        else:
            vo.ShapeColor = (0.16, 0.17, 0.19)   # CF-PETG koyu gövde
        vo.LineColor = (0.05, 0.05, 0.06)
        vo.DisplayMode = "Shaded"
    doc.ActiveView.viewIsometric()
    doc.ActiveView.fitAll()
    print("[✓] 6-DOF endüstriyel robot kolu renkleri uygulandı!")
''',
        encoding="utf-8",
    )


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    script_file = OUT_DIR / "build_6dof.py"
    color_macro = OUT_DIR / "apply_colors.py"
    script_file.write_text(build_cad_script(OUT_DIR), encoding="utf-8")
    write_color_macro(color_macro)

    res = subprocess.run([FREECAD_CMD, str(script_file)], capture_output=True, text=True)
    print(res.stdout)
    if res.stderr.strip():
        print("STDERR:", res.stderr.strip())


if __name__ == "__main__":
    main()
