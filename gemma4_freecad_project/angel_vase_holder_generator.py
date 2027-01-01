#!/usr/bin/env python3
"""Sculpted pearlescent winged angel makeup brush holder vase for FreeCAD 1.0+ / 26.x.

Inspired by the angel-wing ceramic brush holder reference:
- Hollow tall fluted vase vessel (H=155 mm, flat stable base, deep brush cavity)
- Flowing draped gown folds sculpted parametrically along the lower body
- Sweeping upward-flaring layered angel wings cradling the left and right rim
- Stylized sculpted angel silhouette on the front face (flowing skirt, slender waist,
  shoulders, neck, and serene head/crown crest)
- Ready for 3D printing (.stl) plus .FCStd and .step

Exports:
- cad_outputs_angel_vase/angel_vase_holder.FCStd
- cad_outputs_angel_vase/angel_vase_holder.step
- cad_outputs_angel_vase/angel_vase_holder.stl
- cad_outputs_angel_vase/apply_colors.py
"""
import subprocess
from pathlib import Path

FREECAD_CMD = "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd"


def build_angel_vase_script(fcstd_file: Path, step_file: Path, stl_file: Path) -> str:
    return f"""import FreeCAD as App
import Part
import MeshPart
import math

doc = App.newDocument("Angel_Wing_Brush_Vase")

parts = []


def add_part(name, shape):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    parts.append(o)
    return o


# =========================================================
# 1) ANA DALGALI / PİLİSELİ VAZO GÖVDESİ (Z = 0 .. 128 mm)
#    Alt etek kıvrımları -> ince bel -> üstte kanatlara açılan geniş kupa
# =========================================================
def drape_ring(z, rx, ry, fold_amp=0.0, fold_count=14, swirl=0.0, front_dip=0.0, n=72):
    pts = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        # Akışkan elbise pilisi / kıvrım modülasyonu
        fold = fold_amp * (0.65 * math.sin(fold_count * a + swirl) + 0.35 * math.cos((fold_count // 2) * a - swirl * 0.7))
        # Ön orta kısımda hafif zarif silüet düzleşmesi
        x = (rx + fold) * math.cos(a)
        y = (ry + fold * 0.85) * math.sin(a)
        # Ön yüzde (y < 0) hafif figür çıkıntısı
        if front_dip != 0.0 and y < 0:
            y -= front_dip * math.exp(-((x / 20.0) ** 2))
        pts.append(App.Vector(x, y, z))
    pts.append(pts[0])
    return Part.Wire(Part.makePolygon(pts))


outer_sections = [
    drape_ring(  0.0, 29.0, 25.0, fold_amp=1.0, fold_count=12, swirl=0.0, front_dip=1.0),
    drape_ring( 18.0, 35.5, 29.0, fold_amp=3.4, fold_count=14, swirl=0.4, front_dip=3.0),
    drape_ring( 40.0, 38.5, 30.5, fold_amp=4.2, fold_count=14, swirl=0.9, front_dip=4.0),
    drape_ring( 64.0, 34.0, 26.5, fold_amp=3.2, fold_count=12, swirl=1.4, front_dip=3.5),
    drape_ring( 82.0, 29.5, 23.5, fold_amp=1.8, fold_count=10, swirl=1.7, front_dip=2.5),  # zarif bel
    drape_ring(102.0, 36.0, 26.0, fold_amp=1.6, fold_count=10, swirl=2.0, front_dip=2.0),
    drape_ring(122.0, 44.0, 28.5, fold_amp=1.2, fold_count=10, swirl=2.2, front_dip=1.2),  # kanatlara açılış
]
vase_outer = Part.makeLoft(outer_sections, True, False)

# Derin iç fırça haznesi (taban et kalınlığı 6 mm, duvar ~4.5 mm)
inner_sections = [
    drape_ring(  6.0, 22.0, 18.5, fold_amp=0.0),
    drape_ring( 40.0, 29.0, 22.0, fold_amp=0.0),
    drape_ring( 82.0, 23.5, 18.5, fold_amp=0.0),
    drape_ring(126.0, 38.5, 23.5, fold_amp=0.0),
]
vase_inner = Part.makeLoft(inner_sections, True, False)
vase_body = vase_outer.cut(vase_inner)
add_part("Angel_Vase_Body", vase_body)

# =========================================================
# 2) YUKARI KIVRILAN ÇANAK MELEK KANATLARI (Sol ve Sağ)
#    Vazo ağzından yükselip fırçaları iki yandan kucaklar!
# =========================================================
def make_sculpted_feather(length, max_w, thick=4.2, curve_out=10.0, curve_back=6.0):
    sections = []
    for t, w_fac, th_fac in [
        (0.00, 0.48, 1.00),
        (0.28, 0.92, 0.92),
        (0.60, 1.00, 0.78),
        (0.86, 0.66, 0.56),
        (1.00, 0.24, 0.34),
    ]:
        z = length * t
        x_off = curve_out * (t ** 1.7)
        y_off = curve_back * (t ** 1.9)
        hw = (max_w * w_fac) / 2.0
        ht = (thick * th_fac) / 2.0
        pts = [
            App.Vector(x_off - hw, y_off - ht * 0.5, z),
            App.Vector(x_off,      y_off - ht,       z),
            App.Vector(x_off + hw, y_off - ht * 0.5, z),
            App.Vector(x_off + hw, y_off + ht * 0.5, z),
            App.Vector(x_off,      y_off + ht,       z),
            App.Vector(x_off - hw, y_off + ht * 0.5, z),
        ]
        pts.append(pts[0])
        sections.append(Part.Wire(Part.makePolygon(pts)))
    return Part.makeLoft(sections, True, False)


def build_cupped_wing(side=1.0):
    \"\"\"side=-1 (sol), side=+1 (sağ). Vazo duvarından yukarı ve hafif dışarı/arkaya uzanan 9 tüy.\"\"\"
    feathers = []
    # (z_start, r_x, y_pos, uzunluk, genişlik, dışa_eğim_deg, dışa_kıvrım)
    specs = [
        (78.0, 27.0,  6.0, 92.0, 21.0, 26.0, 14.0),  # En yüksek ana kanat ucu
        (74.0, 29.0,  8.0, 82.0, 19.5, 34.0, 15.0),
        (70.0, 31.0,  7.0, 70.0, 18.0, 42.0, 14.0),
        (67.0, 32.0,  4.0, 58.0, 16.5, 49.0, 12.0),
        (65.0, 32.5,  1.0, 47.0, 15.0, 56.0, 10.0),
        (63.0, 32.0, -2.0, 38.0, 13.5, 62.0,  8.0),
        # Ön katman kısa iç tüyler (kabartma derinlik için)
        (82.0, 25.0, -1.5, 58.0, 15.0, 30.0,  9.0),
        (76.0, 27.0, -3.5, 48.0, 14.0, 40.0,  8.0),
        (70.0, 28.0, -5.0, 37.0, 12.5, 50.0,  7.0),
    ]
    for z0, rx, yp, L, w, tilt_deg, c_out in specs:
        f = make_sculpted_feather(L, w, thick=4.6, curve_out=c_out, curve_back=5.5)
        rot_tilt = App.Rotation(App.Vector(0, 1, 0), tilt_deg)
        rot_cup = App.Rotation(App.Vector(0, 0, 1), -22.0)
        f.Placement = App.Placement(App.Vector(rx, yp, z0), rot_cup.multiply(rot_tilt))
        if side < 0:
            m = App.Matrix()
            m.scale(-1.0, 1.0, 1.0)
            f = f.transformGeometry(m)
        feathers.append(f)

    # Kanadın arka zarif çanak bağlantısı (vazo ağzının üstüne uzanan beyaz kemer)
    return Part.makeCompound(feathers)


add_part("Angel_Wing_Left",  build_cupped_wing(-1.0))
add_part("Angel_Wing_Right", build_cupped_wing( 1.0))

# =========================================================
# 3) ÖN YÜZDE STİLİZE MELEK SİLÜETİ (Kabartma heykelcik)
# =========================================================
def figure_section(z, rx, ry, y_center):
    pts = []
    n = 36
    for i in range(n):
        a = 2.0 * math.pi * i / n
        pts.append(App.Vector(rx * math.cos(a), y_center + ry * math.sin(a), z))
    pts.append(pts[0])
    return Part.Wire(Part.makePolygon(pts))

# Akışkan elbise -> ince bel -> omuz -> boyun
figure_body = Part.makeLoft([
    figure_section( 16.0, 23.0, 11.5, -24.5),  # Geniş etek tabanı
    figure_section( 42.0, 19.0, 10.5, -27.0),  # Uyluk kıvrımı
    figure_section( 66.0, 13.5,  9.5, -25.5),  # Kalça
    figure_section( 84.0,  8.8,  7.5, -23.5),  # İnce bel
    figure_section(100.0, 12.2,  8.5, -24.5),  # Göğüs
    figure_section(110.0, 15.0,  7.2, -25.0),  # Omuzlar
    figure_section(116.0,  4.8,  4.8, -24.5),  # Boyun
], True, False)

# Zarif yukarı doğru kıvrılan kollar (kanat köklerine bağlanır)
arm_l = Part.makeCylinder(3.6, 26.0, App.Vector(-13.0, -24.0, 109.0), App.Vector(-0.72, 0.20, 0.66))
arm_r = Part.makeCylinder(3.6, 26.0, App.Vector( 13.0, -24.0, 109.0), App.Vector( 0.72, 0.20, 0.66))

# Baş & dalgalı saç hacmi (ön orta kenarın hemen üzerinde!)
head = Part.makeSphere(8.2, App.Vector(0.0, -24.5, 124.5))
hair_back = Part.makeSphere(9.0, App.Vector(0.0, -21.0, 123.0))
figure_full = figure_body.fuse(arm_l).fuse(arm_r).fuse(head).fuse(hair_back).removeSplitter()
add_part("Angel_Sculpted_Figure", figure_full)

# =========================================================
# DOĞRULAMA & DIŞA AKTARIM (FCStd + STEP + STL)
# =========================================================
doc.recompute()
invalid = [o.Name for o in parts if not o.Shape.isValid()]
print(f"=== ANGEL VASE VALIDITY: {{len(parts)}} parts, invalid={{len(invalid)}} ===")
if invalid:
    print("INVALID:", invalid)

doc.saveAs(r"{fcstd_file}")
compound = Part.makeCompound([o.Shape for o in parts])
compound.exportStep(r"{step_file}")

mesh = MeshPart.meshFromShape(Shape=compound, LinearDeflection=0.35, AngularDeflection=0.45, Relative=False)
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
        vo.ShapeColor = (0.96, 0.95, 0.93)   # Sedefli inci beyazı seramik
        vo.LineColor = (0.72, 0.70, 0.67)
        vo.DisplayMode = "Shaded"
    doc.ActiveView.viewFront()
    doc.ActiveView.fitAll()
    print("[✓] Sedefli beyaz melek vazo görünümü uygulandı!")
''',
        encoding="utf-8",
    )


def main():
    out_dir = Path(__file__).parent / "cad_outputs_angel_vase"
    out_dir.mkdir(parents=True, exist_ok=True)
    script_file = out_dir / "angel_vase.py"
    fcstd_file = out_dir / "angel_vase_holder.FCStd"
    step_file = out_dir / "angel_vase_holder.step"
    stl_file = out_dir / "angel_vase_holder.stl"
    color_macro = out_dir / "apply_colors.py"

    script_file.write_text(build_angel_vase_script(fcstd_file, step_file, stl_file), encoding="utf-8")
    write_color_macro(color_macro)

    res = subprocess.run([FREECAD_CMD, str(script_file)], capture_output=True, text=True)
    print(res.stdout)
    if res.stderr.strip():
        print("STDERR:", res.stderr.strip())
    if "EXPORT_OK" in res.stdout:
        print(f"[✓] Melek kanatlı vazo/fırçalık hazır: {fcstd_file}, {step_file}, {stl_file}")
        print(f"[i] Renkleri uygulamak için FreeCAD Python Konsolunda:")
        print(f'    exec(open(r"{color_macro}").read())')


if __name__ == "__main__":
    main()
