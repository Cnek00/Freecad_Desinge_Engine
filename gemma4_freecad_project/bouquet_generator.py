#!/usr/bin/env python3
"""Sculpted multi-flower bouquet generator for FreeCAD 1.0+ / 26.x.

Creates a balanced 7-flower bouquet:
- 3 layered roses (3 concentric whorls = 18 cupped petals each + sepal calyx)
- 2 cupped tulips (6 overlapping curved petals + golden center)
- 2 blooming daisies (12 radiating curved petals + domed yellow center)
- 7 gracefully arcing B-spline stems converging through the ribbon waist
- 8 arched tapered foliage leaves
- Flared ruffled bouquet wrap + waist ribbon collar & bow loops

Exports:
- cad_outputs_bouquet/flower_bouquet.FCStd
- cad_outputs_bouquet/flower_bouquet.step
- cad_outputs_bouquet/apply_colors.py
"""
import subprocess
from pathlib import Path

FREECAD_CMD = "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd"


def build_bouquet_script(fcstd_file: Path, step_file: Path) -> str:
    return f"""import FreeCAD as App
import Part
import math

doc = App.newDocument("Flower_Bouquet")

parts_info = []  # (name, obj, group)


def add_part(name, shape, group):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    parts_info.append((name, o, group))
    return o


def make_petal(length, max_w, thick, cup_depth, flare_deg, droop=0.0):
    \"\"\"Lokal +Z ekseni yukarı bakacak şekilde, +X yönünde eğimli kavisli taç yaprak katısı.\"\"\"
    def cross(t, z, r_off, w, cup):
        hw = w / 2.0
        # Yaprağın dış yüzü ve iç yüzü (hafif kalınlık + çanak eğimi)
        pts = [
            App.Vector(r_off - cup, -hw, z),
            App.Vector(r_off, 0.0, z),
            App.Vector(r_off - cup, hw, z),
            App.Vector(r_off - cup + thick, hw, z),
            App.Vector(r_off + thick, 0.0, z),
            App.Vector(r_off - cup + thick, -hw, z),
        ]
        pts.append(pts[0])
        return Part.Wire(Part.makePolygon(pts))

    flare_rad = math.radians(flare_deg)
    sections = []
    steps = [
        (0.00, 0.28, 0.10),
        (0.30, 0.82, 0.65),
        (0.65, 1.00, 1.00),
        (0.90, 0.78, 0.70),
        (1.00, 0.34, 0.20),
    ]
    for t, w_fac, c_fac in steps:
        z = length * t * math.cos(flare_rad * (0.45 + 0.55 * t))
        r_off = length * t * math.sin(flare_rad * (0.35 + 0.65 * t)) + droop * (t ** 2.2)
        sections.append(cross(t, z, r_off, max_w * w_fac, cup_depth * c_fac))
    return Part.makeLoft(sections, True, False)


def build_rose(prefix, base_pos, rot, group):
    \"\"\"3 katmanlı (18 taç yapraklı) gül + yeşil çanak yaprak.\"\"\"
    whorls = [
        # (n, base_r, length, max_w, thick, cup, flare_deg, droop, phase_deg)
        (5, 2.2, 18.0, 13.0, 1.1, 2.8, 16.0, 0.4,  0.0),
        (6, 4.6, 22.0, 16.5, 1.1, 3.6, 30.0, 1.5, 30.0),
        (7, 7.2, 25.0, 19.0, 1.0, 4.0, 46.0, 3.2, 15.0),
    ]
    petals = []
    for wi, (n, br, L, mw, th, cup, fl, dr, ph) in enumerate(whorls):
        for i in range(n):
            ang = math.radians(ph + 360.0 * i / n)
            p = make_petal(L, mw, th, cup, fl, dr)
            p.Placement = App.Placement(
                App.Vector(br * math.cos(ang), br * math.sin(ang), wi * 0.6),
                App.Rotation(App.Vector(0, 0, 1), math.degrees(ang)),
            )
            petals.append(p)
    comp = Part.makeCompound(petals)
    comp.Placement = App.Placement(base_pos, rot)
    add_part(f"{{prefix}}_Petals", comp, group)

    # Çanak (calyx) + 5 küçük yeşil sepal
    cup_s = Part.makeCone(2.6, 6.2, 7.5, App.Vector(0, 0, -5.0))
    sepals = [cup_s]
    for i in range(5):
        ang = math.radians(360.0 * i / 5.0)
        sp = make_petal(11.0, 4.2, 0.9, 0.8, 62.0, 1.2)
        sp.Placement = App.Placement(
            App.Vector(4.5 * math.cos(ang), 4.5 * math.sin(ang), -1.0),
            App.Rotation(App.Vector(0, 0, 1), math.degrees(ang)),
        )
        sepals.append(sp)
    calyx = Part.makeCompound(sepals)
    calyx.Placement = App.Placement(base_pos, rot)
    add_part(f"{{prefix}}_Calyx", calyx, "stem")


def build_tulip(prefix, base_pos, rot, group):
    \"\"\"6 çanak şeklinde üst üste binen yapraklı lale + sarı merkez.\"\"\"
    petals = []
    for ring, (br, L, mw, fl, ph) in enumerate([
        (2.8, 25.0, 14.5, 18.0,  0.0),
        (4.0, 26.5, 15.5, 22.0, 60.0),
    ]):
        for i in range(3):
            ang = math.radians(ph + 120.0 * i)
            p = make_petal(L, mw, 1.1, 3.8, fl, -1.5)
            p.Placement = App.Placement(
                App.Vector(br * math.cos(ang), br * math.sin(ang), 0.0),
                App.Rotation(App.Vector(0, 0, 1), math.degrees(ang)),
            )
            petals.append(p)
    comp = Part.makeCompound(petals)
    comp.Placement = App.Placement(base_pos, rot)
    add_part(f"{{prefix}}_Petals", comp, group)

    center = Part.makeSphere(3.4, App.Vector(0, 0, 8.0))
    center.Placement = App.Placement(base_pos, rot)
    add_part(f"{{prefix}}_Center", center, "daisy_center")

    calyx = Part.makeCone(2.4, 5.2, 6.0, App.Vector(0, 0, -4.5))
    calyx.Placement = App.Placement(base_pos, rot)
    add_part(f"{{prefix}}_Calyx", calyx, "stem")


def build_daisy(prefix, base_pos, rot):
    \"\"\"12 ince taç yapraklı papatya + kubbeli sarı göbek.\"\"\"
    petals = []
    for i in range(12):
        ang = math.radians(360.0 * i / 12.0)
        p = make_petal(18.5, 5.6, 0.9, 0.6, 78.0, 1.2)
        p.Placement = App.Placement(
            App.Vector(5.2 * math.cos(ang), 5.2 * math.sin(ang), 1.0),
            App.Rotation(App.Vector(0, 0, 1), math.degrees(ang)),
        )
        petals.append(p)
    comp = Part.makeCompound(petals)
    comp.Placement = App.Placement(base_pos, rot)
    add_part(f"{{prefix}}_Petals", comp, "daisy_white")

    # Kubbeli papatya göbeği
    disk = Part.makeSphere(7.2, App.Vector(0, 0, 0.0))
    scale = App.Matrix()
    scale.scale(1.0, 1.0, 0.52)
    disk = disk.transformGeometry(scale)
    disk.translate(App.Vector(0, 0, 1.6))
    disk.Placement = App.Placement(base_pos, rot)
    add_part(f"{{prefix}}_Center", disk, "daisy_center")

    calyx = Part.makeCone(2.0, 4.5, 4.5, App.Vector(0, 0, -3.5))
    calyx.Placement = App.Placement(base_pos, rot)
    add_part(f"{{prefix}}_Calyx", calyx, "stem")


def make_curved_stem(p_top, p_waist, p_bot, radius=2.1):
    curve = Part.BSplineCurve()
    p_mid = p_top.add(p_waist).multiply(0.5)
    p_mid.z += 8.0
    curve.interpolate([p_bot, p_waist, p_mid, p_top])
    wire = Part.Wire([curve.toShape()])
    circ = Part.Wire([Part.makeCircle(radius, p_bot, curve.tangent(curve.FirstParameter)[0])])
    return wire.makePipeShell([circ], True, True)


def make_leaf(length, max_w):
    return make_petal(length, max_w, 1.0, 1.6, 56.0, 4.5)


# =========================================================
# 1) 7 ÇİÇEK YERLEŞİMİ (doğal kubbe formu)
# =========================================================
flowers = [
    # (tip, isim, konum, eğim_ekseni, eğim_açısı, renk_grubu)
    ("rose",  "Rose_Red_Center",    App.Vector(  0.0,   0.0, 134.0), App.Vector(1, 0, 0),  4.0, "rose_red"),
    ("rose",  "Rose_Pink_Left",     App.Vector(-26.0,  14.0, 121.0), App.Vector(-0.4, -0.9, 0), 22.0, "rose_pink"),
    ("rose",  "Rose_Coral_Right",   App.Vector( 27.0,  12.0, 119.0), App.Vector(-0.4,  0.9, 0), 24.0, "rose_coral"),
    ("tulip", "Tulip_Yellow_Front", App.Vector( -8.0, -28.0, 116.0), App.Vector( 0.9, -0.2, 0), 26.0, "tulip_yellow"),
    ("tulip", "Tulip_Purple_Back",  App.Vector(  8.0,  31.0, 122.0), App.Vector(-0.9,  0.2, 0), 24.0, "tulip_purple"),
    ("daisy", "Daisy_Right_Front",  App.Vector( 29.0, -20.0, 108.0), App.Vector( 0.6,  0.8, 0), 34.0, "daisy_white"),
    ("daisy", "Daisy_Left_Front",   App.Vector(-30.0, -16.0, 109.0), App.Vector( 0.5, -0.85, 0), 33.0, "daisy_white"),
]

stems = []
for ftype, name, pos, axis, ang_deg, grp in flowers:
    rot = App.Rotation(axis, ang_deg)
    if ftype == "rose":
        build_rose(name, pos, rot, grp)
    elif ftype == "tulip":
        build_tulip(name, pos, rot, grp)
    else:
        build_daisy(name, pos, rot)

    # Sap: çiçek tabanından buket beline (z=38) ve alta (z=0)
    waist = App.Vector(pos.x * 0.16, pos.y * 0.16, 38.0)
    bot = App.Vector(-pos.x * 0.18, -pos.y * 0.18, -2.0)
    stem_top = pos.add(rot.multVec(App.Vector(0, 0, -4.0)))
    stems.append(make_curved_stem(stem_top, waist, bot, radius=2.0))

add_part("Stems_Bundle", Part.makeCompound(stems), "stem")

# =========================================================
# 2) 8 ZARİF DIŞA AÇILAN YAPRAK
# =========================================================
leaves = []
for i in range(8):
    ang_deg = 22.5 + 45.0 * i
    ang = math.radians(ang_deg)
    lf = make_leaf(42.0 if i % 2 == 0 else 36.0, 13.5 if i % 2 == 0 else 11.5)
    lf.Placement = App.Placement(
        App.Vector(22.0 * math.cos(ang), 22.0 * math.sin(ang), 78.0 + (i % 2) * 8.0),
        App.Rotation(App.Vector(0, 0, 1), ang_deg),
    )
    leaves.append(lf)
add_part("Foliage_Leaves", Part.makeCompound(leaves), "leaf")

# =========================================================
# 3) KIVRIMLI BUKET KAĞIDI / KONİ SARGI + KURDELE & FİYONK
# =========================================================
def ruffle_ring(z, base_r, amp, lobes=10):
    pts = []
    n = 48
    for i in range(n):
        a = 2.0 * math.pi * i / n
        r = base_r + amp * math.sin(lobes * a)
        pts.append(App.Vector(r * math.cos(a), r * math.sin(a), z))
    pts.append(pts[0])
    return Part.Wire(Part.makePolygon(pts))

wrap_outer = Part.makeLoft([
    ruffle_ring( 4.0, 19.0, 1.0, 10),
    ruffle_ring(38.0, 14.5, 0.8, 10),
    ruffle_ring(76.0, 34.0, 3.2, 10),
    ruffle_ring(106.0, 56.0, 5.5, 10),
], True, False)

wrap_inner = Part.makeLoft([
    ruffle_ring( 2.0, 16.5, 0.8, 10),
    ruffle_ring(38.0, 12.2, 0.6, 10),
    ruffle_ring(76.0, 31.2, 3.0, 10),
    ruffle_ring(108.0, 53.0, 5.2, 10),
], True, False)
wrap_shell = wrap_outer.cut(wrap_inner)
add_part("Bouquet_Paper_Wrap", wrap_shell, "wrap")

# Bel kurdelesi + fiyonk halkaları (Z = 38 mm)
ribbon_band = Part.makeTorus(15.6, 2.2, App.Vector(0, 0, 38.0))
ribbon_band = ribbon_band.fuse(Part.makeCylinder(16.6, 7.5, App.Vector(0, 0, 34.25)).cut(
    Part.makeCylinder(14.0, 9.0, App.Vector(0, 0, 33.5))
))
add_part("Ribbon_Band", ribbon_band, "ribbon")

# Ön fiyonk (2 döngü + düğüm + 2 kuyruk)
knot = Part.makeSphere(4.2, App.Vector(0, -17.5, 38.0))
loop_l = Part.makeTorus(7.0, 2.0, App.Vector(-7.5, -18.0, 39.5), App.Vector(0, 1, 0))
loop_r = Part.makeTorus(7.0, 2.0, App.Vector( 7.5, -18.0, 39.5), App.Vector(0, 1, 0))
tail_l = Part.makeBox(4.2, 1.4, 24.0, App.Vector(-7.0, -19.5, 14.0))
tail_l.rotate(App.Vector(-5.0, -19.0, 38.0), App.Vector(0, 1, 0), 16.0)
tail_r = Part.makeBox(4.2, 1.4, 24.0, App.Vector( 2.8, -19.5, 14.0))
tail_r.rotate(App.Vector( 5.0, -19.0, 38.0), App.Vector(0, 1, 0), -16.0)
bow = knot.fuse(loop_l).fuse(loop_r).fuse(tail_l).fuse(tail_r)
add_part("Ribbon_Bow", bow, "ribbon")

# =========================================================
# DOĞRULAMA & DIŞA AKTARIM
# =========================================================
doc.recompute()
invalid = [name for name, o, _ in parts_info if not o.Shape.isValid()]
print(f"=== FLOWER BOUQUET VALIDITY: {{len(parts_info)}} parts, invalid={{len(invalid)}} ===")
if invalid:
    print("INVALID:", invalid)

doc.saveAs(r"{fcstd_file}")
Part.makeCompound([o.Shape for _, o, _ in parts_info]).exportStep(r"{step_file}")
print("EXPORT_OK")
"""


def write_color_macro(macro_path: Path):
    macro_path.write_text(
        '''# FreeCAD Python Konsolunda çalıştır:
# exec(open(r"''' + str(macro_path) + '''").read())
import FreeCADGui as Gui

COLORS = {
    "Rose_Red": (0.78, 0.10, 0.18),      # Koyu kırmızı gül
    "Rose_Pink": (0.94, 0.56, 0.66),     # Pudra pembe gül
    "Rose_Coral": (0.95, 0.44, 0.34),    # Mercan gül
    "Tulip_Yellow": (0.96, 0.80, 0.16),  # Altın sarısı lale
    "Tulip_Purple": (0.56, 0.34, 0.78),  # Lavanta moru lale
    "Daisy_Right_Front_Petals": (0.97, 0.97, 0.98),
    "Daisy_Left_Front_Petals": (0.97, 0.97, 0.98),
    "_Center": (0.96, 0.72, 0.08),       # Güneş sarısı çiçek göbeği
    "_Calyx": (0.16, 0.42, 0.20),        # Koyu yeşil çanak
    "Stems_Bundle": (0.17, 0.45, 0.22),  # Doğal yeşil saplar
    "Foliage_Leaves": (0.22, 0.54, 0.26),# Canlı yaprak yeşili
    "Bouquet_Paper_Wrap": (0.92, 0.86, 0.76),  # Kraft / krem buket kağıdı
    "Ribbon_": (0.64, 0.12, 0.24),       # Bordo saten kurdele ve fiyonk
}

doc = Gui.ActiveDocument
if doc is not None:
    for o in doc.Document.Objects:
        vo = doc.getObject(o.Name)
        if vo is None:
            continue
        for key, color in COLORS.items():
            if key in o.Name:
                vo.ShapeColor = color
                break
        vo.LineColor = (0.18, 0.18, 0.20)
        vo.DisplayMode = "Shaded"
    doc.ActiveView.viewIsometric()
    doc.ActiveView.fitAll()
    print("[✓] Buket renkleri uygulandı!")
''',
        encoding="utf-8",
    )


def main():
    out_dir = Path(__file__).parent / "cad_outputs_bouquet"
    out_dir.mkdir(parents=True, exist_ok=True)
    script_file = out_dir / "flower_bouquet.py"
    fcstd_file = out_dir / "flower_bouquet.FCStd"
    step_file = out_dir / "flower_bouquet.step"
    color_macro = out_dir / "apply_colors.py"

    script_file.write_text(build_bouquet_script(fcstd_file, step_file), encoding="utf-8")
    write_color_macro(color_macro)

    res = subprocess.run([FREECAD_CMD, str(script_file)], capture_output=True, text=True)
    print(res.stdout)
    if res.stderr.strip():
        print("STDERR:", res.stderr.strip())
    if "EXPORT_OK" in res.stdout:
        print(f"[✓] Çiçek buketi hazır: {fcstd_file} ve {step_file}")
        print(f"[i] Renkleri uygulamak için FreeCAD Python Konsolunda:")
        print(f'    exec(open(r"{color_macro}").read())')


if __name__ == "__main__":
    main()
