#!/usr/bin/env python3
"""Sub-Assembly 01: 3-DOF Humanoid Right Shoulder Gimbal.

DOF:
  - J1 Shoulder Flexion:  -45° / +150°  (X-axis at origin)
  - J2 Shoulder Abduction:  0° / +120°  (Y-axis)
  - J3 Humeral Rotation:  -70° /  +70°  (Z-axis downward along upper arm)

Design rules enforced:
  - All structural brackets in CF-PETG; all torque-carrying shafts/hubs in Al6061 / C45
  - Zero direct plastic-to-metal torque transfer (bolted metal hub flanges)
  - Bearing seats + mechanical hard-stop lugs + internal hollow cable bore
  - Print clearance parameter (default 0.2 mm)
  - Every printable part verified inside 220x220x250 mm build envelope
"""
import json
import subprocess
from pathlib import Path

FREECAD_CMD = "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd"
HERE = Path(__file__).parent
SPEC = json.loads((HERE / "arm_spec.json").read_text(encoding="utf-8"))
OUT_DIR = HERE / "outputs" / "01_shoulder_assembly"


def calc_torques():
    g = 9.81
    L_u, L_f, L_h = 0.300, 0.260, 0.180
    m_u, m_f, m_h, m_p = 0.90, 0.70, 0.35, 0.50
    sf = 2.0

    # Worst-case horizontal static torques (Nm)
    t_sh_static = g * (m_u * 0.5 * L_u + m_f * (L_u + 0.5 * L_f) + m_h * (L_u + L_f + 0.5 * L_h) + m_p * (L_u + L_f + L_h))
    t_el_static = g * (m_f * 0.5 * L_f + m_h * (L_f + 0.5 * L_h) + m_p * (L_f + L_h))
    t_wr_static = g * (m_h * 0.5 * L_h + m_p * L_h)

    return {
        "shoulder_static_nm": round(t_sh_static, 2),
        "shoulder_sf2_nm": round(t_sh_static * sf, 2),
        "shoulder_dyn25_nm": round(t_sh_static * sf * 1.25, 2),
        "elbow_static_nm": round(t_el_static, 2),
        "elbow_sf2_nm": round(t_el_static * sf, 2),
        "elbow_dyn25_nm": round(t_el_static * sf * 1.25, 2),
        "wrist_static_nm": round(t_wr_static, 2),
        "wrist_sf2_nm": round(t_wr_static * sf, 2),
        "wrist_dyn25_nm": round(t_wr_static * sf * 1.25, 2),
    }


def build_freecad_script(fcstd_file: Path, step_file: Path, stl_file: Path, report_file: Path) -> str:
    clr = float(SPEC["print_clearance_mm"])
    bed = SPEC["print_envelope_mm"]
    return f"""import json
import math
import FreeCAD as App
import Part
import MeshPart

doc = App.newDocument("Arm_01_Shoulder_Assembly")

CLR = {clr}
BED = ({bed["x"]}, {bed["y"]}, {bed["z"]})
DENS = {{
    "CF-PETG": 1340.0,
    "Al6061":  2700.0,
    "C45":     7850.0,
}}

parts = []  # (name, obj, material, printable)


def add_part(name, shape, mat, printable=True):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    parts.append((name, o, mat, printable))
    return o


def bolt_ring(shape, pcd, count, hole_d, z0, height, axis=App.Vector(0, 0, 1), base_offset=App.Vector(0, 0, 0), phase_deg=0.0):
    r = pcd / 2.0
    for i in range(count):
        ang = math.radians(phase_deg + 360.0 * i / count)
        if abs(axis.z) > 0.9:
            p = App.Vector(r * math.cos(ang), r * math.sin(ang), z0).add(base_offset)
        else:
            p = App.Vector(z0, r * math.cos(ang), r * math.sin(ang)).add(base_offset)
        shape = shape.cut(Part.makeCylinder(hole_d / 2.0, height, p, axis))
    return shape


# =========================================================
# 1) GÖVDE BAĞLANTI FLANŞI (CF-PETG) — 6x M5 PCD 80 mm, Ø44 pilot, Ø12 kablo deliği
#    Eksen: +X gövdeye doğru, (0,0,0) omuz J1 fleksiyon merkezi
# =========================================================
plate = Part.makeCylinder(50.0, 12.0, App.Vector(-54.0, 0, 0), App.Vector(1, 0, 0))
pilot = Part.makeCylinder(22.0, 6.0, App.Vector(-60.0, 0, 0), App.Vector(1, 0, 0))
plate = plate.fuse(pilot)
# 6x M5 (Ø5.5 mm geçiş) PCD 80 mm
plate = bolt_ring(plate, 80.0, 6, 5.5 + CLR, -62.0, 22.0, axis=App.Vector(1, 0, 0))
# Merkez kablo kanalı (Ø12 mm)
plate = plate.cut(Part.makeCylinder(6.0 + CLR * 0.5, 24.0, App.Vector(-62.0, 0, 0), App.Vector(1, 0, 0)))
# J1 Fleksiyon mekanik sınır tırnakları (-45° / +150° hard-stop lugs)
stop_a = Part.makeBox(8.0, 10.0, 12.0, App.Vector(-42.0, 24.0, -6.0))
stop_b = Part.makeBox(8.0, 10.0, 12.0, App.Vector(-42.0, -34.0, -6.0))
plate = plate.fuse(stop_a).fuse(stop_b).removeSplitter()
add_part("SH_01_Torso_Mount_Plate_CFPETG", plate, "CF-PETG", True)

# =========================================================
# 2) J1 ANA MİL VE METAL GÖBEK (C45 Çelik — yüksek tork aktarımı, Ø16 içi boş!)
# =========================================================
j1_shaft = Part.makeCylinder(8.0, 74.0, App.Vector(-48.0, 0, 0), App.Vector(1, 0, 0))
j1_hub = Part.makeCylinder(20.0, 8.0, App.Vector(-42.0, 0, 0), App.Vector(1, 0, 0))
j1_metal = j1_shaft.fuse(j1_hub)
# Kablo geçiş deliği Ø9 mm
j1_metal = j1_metal.cut(Part.makeCylinder(4.5, 80.0, App.Vector(-50.0, 0, 0), App.Vector(1, 0, 0)))
# 6x M4 hub bağlantı delikleri (PCD 32 mm)
j1_metal = bolt_ring(j1_metal, 32.0, 6, 4.2, -44.0, 12.0, axis=App.Vector(1, 0, 0))
add_part("SH_02_J1_Main_Shaft_Hub_C45", j1_metal.removeSplitter(), "C45", False)

# J1 Rulman yatağı (6803-2RS: 17x26x5 mm temsili)
b_j1 = Part.makeCylinder(13.0, 5.0, App.Vector(-30.0, 0, 0), App.Vector(1, 0, 0)).cut(
    Part.makeCylinder(8.5, 7.0, App.Vector(-31.0, 0, 0), App.Vector(1, 0, 0))
)
add_part("SH_03_J1_Bearing_6803_C45", b_j1, "C45", False)

# =========================================================
# 3) J1 FLEKSİYON ÇATALI / YOKE (CF-PETG) — +Y abdüksiyon eksenini taşır
# =========================================================
yoke_back = Part.makeBox(14.0, 78.0, 66.0, App.Vector(-30.0, -39.0, -33.0))
# Sağ/sol kollar (+X yönüne uzanarak abdüksiyon mafsalını tutar)
arm_top = Part.makeBox(56.0, 78.0, 12.0, App.Vector(-30.0, -39.0, 21.0))
arm_bot = Part.makeBox(56.0, 78.0, 12.0, App.Vector(-30.0, -39.0, -33.0))
yoke = yoke_back.fuse(arm_top).fuse(arm_bot)
# İç ağırlık azaltma ve J2 hareket boşluğu
yoke = yoke.cut(Part.makeBox(44.0, 52.0, 42.0, App.Vector(-16.0, -26.0, -21.0)))
# J1 rulman yuvası (Ø26 + baskı boşluğu)
yoke = yoke.cut(Part.makeCylinder(13.0 + CLR, 20.0, App.Vector(-32.0, 0, 0), App.Vector(1, 0, 0)))
# J2 (Abdüksiyon 0°/120°) Z-eksenli pim/rulman delikleri (X=10, Y=0)
yoke = yoke.cut(Part.makeCylinder(12.0 + CLR, 74.0, App.Vector(10.0, 0, -37.0), App.Vector(0, 0, 1)))
# 4x M4 metal göbek bağlantı deliği (üst ve alt)
yoke = bolt_ring(yoke, 32.0, 6, 4.5 + CLR, -32.0, 20.0, axis=App.Vector(1, 0, 0))
# Mekanik sınır bloğu (0/+120° abdüksiyon limit)
abd_stop = Part.makeBox(12.0, 8.0, 10.0, App.Vector(16.0, -34.0, 11.0))
yoke = yoke.fuse(abd_stop).removeSplitter()
add_part("SH_04_Flexion_Yoke_CFPETG", yoke, "CF-PETG", True)

# =========================================================
# 4) J2 ABDÜKSİYON GİMBAL BLOĞU (CF-PETG) + Al6061 GÖBEKLERİ
# =========================================================
# Al6061 abdüksiyon mili (Z eksenli, X=10)
j2_shaft = Part.makeCylinder(7.0, 72.0, App.Vector(10.0, 0, -36.0), App.Vector(0, 0, 1)).cut(
    Part.makeCylinder(3.8, 76.0, App.Vector(10.0, 0, -38.0), App.Vector(0, 0, 1))
)
add_part("SH_05_J2_Abduction_Shaft_Al6061", j2_shaft, "Al6061", False)

# Gimbal iç kübik/yuvarlatılmış gövde (CF-PETG)
gimbal = Part.makeBox(42.0, 44.0, 38.0, App.Vector(-11.0, -22.0, -19.0))
gimbal = gimbal.cut(Part.makeCylinder(7.0 + CLR, 44.0, App.Vector(10.0, 0, -22.0), App.Vector(0, 0, 1)))
# J3 (İç-dış dönüş) alt rulman yuvası (6804-2RS: 20x32x7 mm, X=10, Y=0, Z=-20)
gimbal = gimbal.cut(Part.makeCylinder(16.0 + CLR, 9.0, App.Vector(10.0, 0, -20.0), App.Vector(0, 0, 1)))
# Kablo geçiş kanalı (X=10, Y=0 dikey)
gimbal = gimbal.cut(Part.makeCylinder(6.5, 42.0, App.Vector(10.0, 0, -21.0), App.Vector(0, 0, 1)))
# J3 (-70°/+70°) alt mekanik sınır pimi yuvası
gimbal = gimbal.fuse(Part.makeBox(10.0, 8.0, 6.0, App.Vector(24.0, -4.0, -25.0))).removeSplitter()
add_part("SH_06_Abduction_Gimbal_CFPETG", gimbal, "CF-PETG", True)

# =========================================================
# 5) J3 HUMERAL DÖNÜŞ & ÜST KOL BAĞLANTI GÖBEĞİ (Al6061)
#    Interface -> Sub-Assembly 02: 4x M4 PCD 36 mm, Ø16 mil, Ø10 kablo deliği
# =========================================================
b_j3 = Part.makeCylinder(16.0, 7.0, App.Vector(10.0, 0, -27.0), App.Vector(0, 0, 1)).cut(
    Part.makeCylinder(10.0, 9.0, App.Vector(10.0, 0, -28.0), App.Vector(0, 0, 1))
)
add_part("SH_07_J3_Bearing_6804_C45", b_j3, "C45", False)

ua_flange = Part.makeCylinder(24.0, 10.0, App.Vector(10.0, 0, -37.0), App.Vector(0, 0, 1))
ua_shaft = Part.makeCylinder(8.0, 22.0, App.Vector(10.0, 0, -37.0), App.Vector(0, 0, 1))
ua_hub = ua_flange.fuse(ua_shaft)
# Merkez içi boş kablo kanalı (Ø10 mm)
ua_hub = ua_hub.cut(Part.makeCylinder(5.0, 30.0, App.Vector(10.0, 0, -39.0), App.Vector(0, 0, 1)))
# 4x M4 PCD 36 mm (Üst Kol alt montajı ile birebir eşleşir!)
ua_hub = bolt_ring(ua_hub, 36.0, 4, 4.2, -39.0, 14.0, axis=App.Vector(0, 0, 1), base_offset=App.Vector(10.0, 0, 0))
add_part("SH_08_UpperArm_Hub_Flange_Al6061", ua_hub.removeSplitter(), "Al6061", False)

# =========================================================
# DOĞRULAMA, KÜTLE HESABI & BASKI ALANI KONTROLÜ
# =========================================================
doc.recompute()
report = {{"parts": [], "total_mass_kg": 0.0, "all_valid": True, "all_fit_bed": True}}
for name, o, mat, printable in parts:
    sh = o.Shape
    valid = bool(sh.isValid())
    vol_cm3 = sh.Volume / 1000.0
    mass_kg = (sh.Volume * 1e-9) * DENS[mat]
    bb = sh.BoundBox
    dims = [round(bb.XLength, 1), round(bb.YLength, 1), round(bb.ZLength, 1)]
    fits_bed = (not printable) or (dims[0] <= BED[0] and dims[1] <= BED[1] and dims[2] <= BED[2])
    report["all_valid"] = report["all_valid"] and valid
    report["all_fit_bed"] = report["all_fit_bed"] and fits_bed
    report["total_mass_kg"] += mass_kg
    report["parts"].append({{
        "name": name,
        "material": mat,
        "printable": printable,
        "valid": valid,
        "volume_cm3": round(vol_cm3, 1),
        "mass_g": round(mass_kg * 1000.0, 1),
        "bbox_mm": dims,
        "fits_220x220x250": fits_bed,
    }})

report["total_mass_kg"] = round(report["total_mass_kg"], 3)
with open(r"{report_file}", "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)

print("=== SUB-ASSEMBLY 01: SHOULDER (3 DOF) ===")
for p in report["parts"]:
    print(f"  {{p['name']:36s}} {{p['material']:8s}} valid={{p['valid']}} {{p['mass_g']:6.1f}} g  bbox={{p['bbox_mm']}}  bed_ok={{p['fits_220x220x250']}}")
print(f"  TOTAL MASS: {{report['total_mass_kg']}} kg (motors excluded) | all_valid={{report['all_valid']}} | all_fit_bed={{report['all_fit_bed']}}")

doc.saveAs(r"{fcstd_file}")
comp = Part.makeCompound([o.Shape for _, o, _, _ in parts])
comp.exportStep(r"{step_file}")
mesh = MeshPart.meshFromShape(Shape=comp, LinearDeflection=0.25, AngularDeflection=0.4, Relative=False)
mesh.write(r"{stl_file}")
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
        if o.Name.endswith("_CFPETG"):
            vo.ShapeColor = (0.14, 0.15, 0.17)   # Mat siyah CF-PETG
        elif o.Name.endswith("_Al6061"):
            vo.ShapeColor = (0.76, 0.78, 0.82)   # Fırçalanmış Al6061
        elif o.Name.endswith("_C45"):
            vo.ShapeColor = (0.42, 0.45, 0.49)   # C45 çelik / rulman
        vo.LineColor = (0.06, 0.06, 0.07)
        vo.DisplayMode = "Shaded"
    doc.ActiveView.viewIsometric()
    doc.ActiveView.fitAll()
    print("[✓] Omuz alt montajı renkleri uygulandı.")
''',
        encoding="utf-8",
    )


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    torques = calc_torques()
    print("=== TORQUE RECALCULATION (horizontal, SF=2.0) ===")
    print(json.dumps(torques, indent=2))

    script_file = OUT_DIR / "build_01_shoulder.py"
    fcstd_file = OUT_DIR / "01_shoulder_assembly.FCStd"
    step_file = OUT_DIR / "01_shoulder_assembly.step"
    stl_file = OUT_DIR / "01_shoulder_assembly.stl"
    report_file = OUT_DIR / "report.json"
    color_macro = OUT_DIR / "apply_colors.py"

    script_file.write_text(build_freecad_script(fcstd_file, step_file, stl_file, report_file), encoding="utf-8")
    write_color_macro(color_macro)

    res = subprocess.run([FREECAD_CMD, str(script_file)], capture_output=True, text=True)
    print(res.stdout)
    if res.stderr.strip():
        print("STDERR:", res.stderr.strip())


if __name__ == "__main__":
    main()
