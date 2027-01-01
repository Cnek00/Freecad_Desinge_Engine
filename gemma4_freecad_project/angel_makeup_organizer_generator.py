#!/usr/bin/env python3
"""Angel-themed organic multi-tier makeup organizer generator for FreeCAD 1.0+ / 26.x.

Inspired by the sculpted cream ceramic tiered organizer reference:
- Organic peanut/cloud base tray with recessed front jewelry wells
- 6 stepped rounded oval/stadium compartments (brush cup, serum cup, perfume tray,
  stepped mid-left tray, lipstick oval pod, cream jar pod)
- Sculpted angel details (3D-printable with no floating parts):
    * Left & right layered curved angel wings (7 overlapping feather plumes each)
    * Champagne-gold angel halo on a slender rear support arch
    * Front winged angel crest medallion on the center lipstick pod
    * Champagne-gold trim ring accents on the tall brush cup & halo

Exports:
- cad_outputs_angel_organizer/angel_makeup_organizer.FCStd
- cad_outputs_angel_organizer/angel_makeup_organizer.step
- cad_outputs_angel_organizer/angel_makeup_organizer.stl   (3D-print ready!)
- cad_outputs_angel_organizer/apply_colors.py
"""
import subprocess
from pathlib import Path

FREECAD_CMD = "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd"


def build_organizer_script(fcstd_file: Path, step_file: Path, stl_file: Path) -> str:
    return f"""import FreeCAD as App
import Part
import MeshPart
import math

doc = App.newDocument("Angel_Makeup_Organizer")

ceramic_objs = []
gold_objs = []


def add_part(name, shape, group="ceramic"):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    if group == "gold":
        gold_objs.append(o)
    else:
        ceramic_objs.append(o)
    return o


def stadium_wire(cx, cy, z, rx, ry, rot_deg=0.0, n=48):
    \"\"\"Yumuşak yuvarlatılmış organik elips/stadyum konturu.\"\"\"
    rad = math.radians(rot_deg)
    c, s = math.cos(rad), math.sin(rad)
    pts = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        # Hafif dolgun süperelips (p=2.2) — seramik organizer estetiği
        ct = math.cos(a)
        st = math.sin(a)
        lx = math.copysign(abs(ct) ** 0.88, ct) * rx
        ly = math.copysign(abs(st) ** 0.88, st) * ry
        wx = cx + lx * c - ly * s
        wy = cy + lx * s + ly * c
        pts.append(App.Vector(wx, wy, z))
    pts.append(pts[0])
    return Part.Wire(Part.makePolygon(pts))


def make_organic_cup(cx, cy, z0, rx, ry, height, wall=4.2, rot_deg=0.0, floor_t=4.5, flare=1.03):
    \"\"\"Kalın duvarlı, yumuşak genişleyen seramik görünümlü bölme.\"\"\"
    outer = Part.makeLoft([
        stadium_wire(cx, cy, z0, rx, ry, rot_deg),
        stadium_wire(cx, cy, z0 + height * 0.55, rx * (1.0 + (flare - 1.0) * 0.6), ry * (1.0 + (flare - 1.0) * 0.6), rot_deg),
        stadium_wire(cx, cy, z0 + height, rx * flare, ry * flare, rot_deg),
    ], True, False)
    inner = Part.makeLoft([
        stadium_wire(cx, cy, z0 + floor_t, rx - wall, ry - wall, rot_deg),
        stadium_wire(cx, cy, z0 + height + 2.0, rx * flare - wall, ry * flare - wall, rot_deg),
    ], True, False)
    return outer.cut(inner)


def make_peanut_wire(z, scale=1.0):
    \"\"\"Ön takı tepsisi için yumuşak bulut / fıstık konturu.\"\"\"
    pts = []
    n = 72
    for i in range(n):
        a = 2.0 * math.pi * i / n
        # Ön kısımda 2 yumuşak lob, arkada geniş destek
        r_mod = 1.0 + 0.14 * math.cos(2.0 * a) - 0.06 * math.sin(a)
        x = 128.0 * scale * math.cos(a) * (0.94 + 0.08 * math.cos(2.0 * a))
        y = 84.0 * scale * math.sin(a) * r_mod
        # Ön ortadaki zarif girinti
        if y < -15.0:
            y += 14.0 * scale * math.exp(-((x / (46.0 * scale)) ** 2))
        pts.append(App.Vector(x, y, z))
    pts.append(pts[0])
    return Part.Wire(Part.makePolygon(pts))


# =========================================================
# 1) ORGANİK TAKI TEPSİSİ TABANI (Z = 0 .. 18 mm)
# =========================================================
base_outer = Part.makeLoft([
    make_peanut_wire(0.0, 0.985),
    make_peanut_wire(8.0, 1.015),
    make_peanut_wire(18.0, 1.000),
], True, False)
base_inner = Part.makeLoft([
    make_peanut_wire(5.0, 0.930),
    make_peanut_wire(20.0, 0.945),
], True, False)
base_tray = base_outer.cut(base_inner)
add_part("Ceramic_Base_Jewelry_Tray", base_tray, "ceramic")

# =========================================================
# 2) 6 KADEMELİ ORGANİK BÖLME (Referans fotoğraf yerleşimi)
# =========================================================
z_floor = 4.5

# (isim, cx, cy, rx, ry, yükseklik, dönüş_açısı)
compartments = [
    ("Ceramic_Cup_Brush_Tall",     64.0,  34.0, 34.0, 30.0, 96.0,  -8.0),  # Sağ arka: uzun fırçalık
    ("Ceramic_Cup_Serum_Mid",      -6.0,  36.0, 31.0, 26.0, 74.0,   6.0),  # Orta arka: serum/fondöten
    ("Ceramic_Cup_Perfume_Back",  -68.0,  26.0, 44.0, 27.0, 52.0,  10.0),  # Sol arka: parfüm tepsisi
    ("Ceramic_Cup_Serum_FrontL",  -64.0, -16.0, 39.0, 23.0, 32.0,   8.0),  # Sol orta: küçük şişeler
    ("Ceramic_Cup_Lipstick_Ctr",    6.0, -14.0, 40.0, 25.0, 44.0,  -4.0),  # Orta ön: ruj bölmesi
    ("Ceramic_Cup_Cream_Right",    78.0, -24.0, 29.0, 23.0, 38.0, -10.0),  # Sağ ön: krem kavanozları
]

for cname, cx, cy, rx, ry, h, ang in compartments:
    cup = make_organic_cup(cx, cy, z_floor, rx, ry, h, wall=4.2, rot_deg=ang, floor_t=4.0, flare=1.035)
    add_part(cname, cup, "ceramic")

# Altın ince kenar halkası — uzun fırçalık ağzı
brush_rim_outer = Part.makeLoft([
    stadium_wire(64.0, 34.0, z_floor + 94.0, 34.0 * 1.04, 30.0 * 1.04, -8.0),
    stadium_wire(64.0, 34.0, z_floor + 97.2, 34.0 * 1.045, 30.0 * 1.045, -8.0),
], True, False)
brush_rim_inner = Part.makeLoft([
    stadium_wire(64.0, 34.0, z_floor + 93.0, 34.0 * 1.035 - 4.3, 30.0 * 1.035 - 4.3, -8.0),
    stadium_wire(64.0, 34.0, z_floor + 98.2, 34.0 * 1.045 - 4.3, 30.0 * 1.045 - 4.3, -8.0),
], True, False)
add_part("Gold_Brush_Cup_Rim", brush_rim_outer.cut(brush_rim_inner), "gold")

# =========================================================
# 3) MELEK KANATLARI (Sol ve Sağ arka yanlarda 7 katmanlı kavisli tüy!)
# =========================================================
def make_feather(length, max_w, thick=4.0, curve=12.0):
    \"\"\"Yumuşak kavisli, uca doğru incelen melek tüyü (X:[0,length], kalınlık Y boyunca).\"\"\"
    sections = []
    for t, w_fac, th_fac in [
        (0.00, 0.45, 1.00),
        (0.28, 0.92, 0.95),
        (0.62, 1.00, 0.80),
        (0.86, 0.68, 0.58),
        (1.00, 0.22, 0.35),
    ]:
        x = length * t
        y_off = curve * (t ** 1.8)
        hw = (max_w * w_fac) / 2.0
        ht = (thick * th_fac) / 2.0
        pts = [
            App.Vector(x, y_off - ht, -hw * 0.55),
            App.Vector(x, y_off,      -hw),
            App.Vector(x, y_off + ht, -hw * 0.55),
            App.Vector(x, y_off + ht,  hw * 0.55),
            App.Vector(x, y_off,       hw),
            App.Vector(x, y_off - ht,  hw * 0.55),
        ]
        pts.append(pts[0])
        sections.append(Part.Wire(Part.makePolygon(pts)))
    return Part.makeLoft(sections, True, False)


def build_wing(side=1.0):
    \"\"\"side=-1 (sol kanat), side=+1 (sağ kanat).\"\"\"
    feathers = []
    # 7 kademeli melek tüyü (en uzun en üstte dışarı kıvrılır)
    specs = [
        (78.0, 20.0, 62.0,  0.0,  6.0),
        (70.0, 19.0, 48.0, -3.0,  4.5),
        (60.0, 18.0, 35.0, -5.0,  3.5),
        (51.0, 17.0, 22.0, -6.5,  2.5),
        (42.0, 16.0, 10.0, -8.0,  1.5),
        (34.0, 14.5, -2.0, -9.0,  0.5),
        (26.0, 12.5,-13.0,-10.0,  0.0),
    ]
    base_pos = App.Vector(side * 94.0, 46.0, 44.0)
    for L, w, pitch_deg, y_off, z_off in specs:
        f = make_feather(L, w, thick=4.6, curve=14.0)
        # Tüyleri Z-düzleminde yelpaze gibi yukarı/dışarı aç ve hafif arkaya kıvır
        rot_fan = App.Rotation(App.Vector(0, 1, 0), -pitch_deg)
        rot_back = App.Rotation(App.Vector(0, 0, 1), 22.0)
        rot_x = App.Rotation(App.Vector(1, 0, 0), 90.0)
        if side < 0:
            # Sol kanat için simetri
            m = App.Matrix()
            m.scale(-1.0, 1.0, 1.0)
            f.Placement = App.Placement(App.Vector(0, y_off, z_off), rot_back.multiply(rot_fan).multiply(rot_x))
            f = f.transformGeometry(m)
            f.translate(base_pos)
        else:
            f.Placement = App.Placement(
                base_pos.add(App.Vector(0, y_off, z_off)),
                rot_back.multiply(rot_fan).multiply(rot_x),
            )
        feathers.append(f)

    # Kanat kökünü tabana bağlayan yumuşak destek sütunu (3D baskıda kopmaması için!)
    root_pillar = Part.makeCylinder(9.5, 48.0, App.Vector(side * 94.0, 46.0, 4.0))
    wing_shape = Part.makeCompound(feathers + [root_pillar])
    return wing_shape


add_part("Ceramic_Angel_Wing_Left",  build_wing(-1.0), "ceramic")
add_part("Ceramic_Angel_Wing_Right", build_wing( 1.0), "ceramic")

# =========================================================
# 4) ALTIN MELEK HALESİ (Arkada ince kemerli destekli — havada asılı değil!)
# =========================================================
halo_center = App.Vector(-6.0, 46.0, 114.0)
halo = Part.makeTorus(28.0, 2.6, halo_center, App.Vector(0, 0.12, 1.0))
add_part("Gold_Angel_Halo", halo, "gold")

# Haleyi orta arka kaba bağlayan zarif ince altın destek yayı
halo_post = Part.makeCylinder(2.2, 42.0, App.Vector(-6.0, 62.5, 74.0))
halo_arm = Part.makeCylinder(2.0, 16.0, App.Vector(-6.0, 62.5, 113.5), App.Vector(0, -1, 0))
add_part("Gold_Halo_Support", halo_post.fuse(halo_arm), "gold")

# =========================================================
# 5) ÖN YÜZDE MİNİ MELEK KANADI ARMA / MADALYON (Ruj bölmesi önü)
# =========================================================
emblem_pos = App.Vector(6.0, -40.5, 29.0)
medallion = Part.makeCylinder(6.5, 3.2, emblem_pos, App.Vector(0, -1, 0))
mini_wl = make_feather(17.0, 7.5, thick=2.8, curve=3.0)
mini_wl.Placement = App.Placement(emblem_pos.add(App.Vector(-4.5, -1.5, 0.0)),
                                  App.Rotation(App.Vector(0, 1, 0), -18.0).multiply(App.Rotation(App.Vector(0, 0, 1), 180.0)))
mini_wr = make_feather(17.0, 7.5, thick=2.8, curve=3.0)
mini_wr.Placement = App.Placement(emblem_pos.add(App.Vector( 4.5, -1.5, 0.0)),
                                  App.Rotation(App.Vector(0, 1, 0),  18.0))
add_part("Gold_Front_Angel_Crest", medallion.fuse(mini_wl).fuse(mini_wr), "gold")

# =========================================================
# DOĞRULAMA & DIŞA AKTARIM (FCStd + STEP + STL)
# =========================================================
doc.recompute()
all_objs = ceramic_objs + gold_objs
invalid = [o.Name for o in all_objs if not o.Shape.isValid()]
print(f"=== ANGEL ORGANIZER VALIDITY: {{len(all_objs)}} parts (ceramic={{len(ceramic_objs)}}, gold={{len(gold_objs)}}), invalid={{len(invalid)}} ===")
if invalid:
    print("INVALID:", invalid)

doc.saveAs(r"{fcstd_file}")
compound = Part.makeCompound([o.Shape for o in all_objs])
compound.exportStep(r"{step_file}")

# 3D baskı için STL dışa aktarımı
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
        if o.Name.startswith("Gold_"):
            vo.ShapeColor = (0.86, 0.72, 0.42)   # Şampanya altını vurgular
            vo.LineColor = (0.55, 0.44, 0.22)
        else:
            vo.ShapeColor = (0.94, 0.91, 0.87)   # Sıcak inci kremi seramik
            vo.LineColor = (0.62, 0.58, 0.53)
        vo.DisplayMode = "Shaded"
    doc.ActiveView.viewIsometric()
    doc.ActiveView.fitAll()
    print("[✓] Melekli makyaj organizeri renkleri uygulandı (inci kremi + şampanya altını)!")
''',
        encoding="utf-8",
    )


def main():
    out_dir = Path(__file__).parent / "cad_outputs_angel_organizer"
    out_dir.mkdir(parents=True, exist_ok=True)
    script_file = out_dir / "angel_organizer.py"
    fcstd_file = out_dir / "angel_makeup_organizer.FCStd"
    step_file = out_dir / "angel_makeup_organizer.step"
    stl_file = out_dir / "angel_makeup_organizer.stl"
    color_macro = out_dir / "apply_colors.py"

    script_file.write_text(build_organizer_script(fcstd_file, step_file, stl_file), encoding="utf-8")
    write_color_macro(color_macro)

    res = subprocess.run([FREECAD_CMD, str(script_file)], capture_output=True, text=True)
    print(res.stdout)
    if res.stderr.strip():
        print("STDERR:", res.stderr.strip())
    if "EXPORT_OK" in res.stdout:
        print(f"[✓] Melekli organizer hazır: {fcstd_file}, {step_file}, {stl_file}")
        print(f"[i] Renkleri uygulamak için FreeCAD Python Konsolunda:")
        print(f'    exec(open(r"{color_macro}").read())')


if __name__ == "__main__":
    main()
