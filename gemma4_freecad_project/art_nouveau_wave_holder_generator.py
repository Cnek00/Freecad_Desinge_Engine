#!/usr/bin/env python3
"""Art Nouveau flowing-wave figure brush holder for FreeCAD 1.0+ / 26.x.

Captures the iconic silhouette of the reference photo:
- Flat sculptural base with coiled bottom scrolls
- Sweeping S-curved fluted wave body arcing up the right side into a top-right curl
- Deep recessed inner pen/brush cavity with an open dramatic front-side arch window
- Graceful stylized figure silhouette along the left flank:
    * Flowing skirt sweeping seamlessly into the right wave
    * Tapered waist, torso, raised left arm & diagonal sweeping right arm
    * Smooth stylized head & flowing wavy hair ribbons merging into the wave crest
- High-res exports: .FCStd, .step, and fine-mesh .stl for 3D printing

Note: Stylized FreeCAD parametric sculpture (not fine-art digital sculpting).
"""
import subprocess
from pathlib import Path

FREECAD_CMD = "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd"


def build_wave_holder_script(fcstd_file: Path, step_file: Path, stl_file: Path) -> str:
    return f"""import FreeCAD as App
import Part
import MeshPart
import math

doc = App.newDocument("Art_Nouveau_Wave_Holder")

parts = []


def add_part(name, shape):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    parts.append(o)
    return o


# =========================================================
# 1) ANA S-KIVRIMLI DALGA GÖVDESİ (Z = 0 .. 158 mm)
#    Alt taban oval -> sağa açılan dalga -> daralan boyun -> sağ üstte kıvrılan tepe!
# =========================================================
def wave_ring(z, cx, cy, rx, ry, ridge_amp=2.6, ridge_count=10, twist=0.0, n=64):
    pts = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        r_mod = ridge_amp * (0.65 * math.sin(ridge_count * a + twist) + 0.35 * math.cos((ridge_count // 2) * a - twist * 0.6))
        x = cx + (rx + r_mod) * math.cos(a)
        y = cy + (ry + r_mod * 0.75) * math.sin(a)
        pts.append(App.Vector(x, y, z))
    pts.append(pts[0])
    return Part.Wire(Part.makePolygon(pts))


# Ana dalga kabuğu (sağa ve yukarı zarif S-eğrisi)
outer_sections = [
    wave_ring(  0.0,  2.0, 0.0, 34.0, 26.0, 2.0, 10, 0.0),
    wave_ring( 18.0,  8.0, 0.0, 42.0, 30.0, 3.8, 12, 0.5),
    wave_ring( 42.0, 14.0, 0.0, 44.0, 30.0, 4.2, 12, 1.0),
    wave_ring( 68.0, 20.0, 0.0, 37.0, 26.0, 3.6, 12, 1.5),
    wave_ring( 94.0, 14.0, 0.0, 31.0, 23.0, 2.8, 10, 1.9),
    wave_ring(122.0, 24.0, 0.0, 34.0, 23.0, 3.0, 10, 2.3),
    wave_ring(146.0, 38.0, 0.0, 30.0, 20.0, 2.8, 10, 2.7),
    wave_ring(158.0, 44.0, 0.0, 21.0, 15.0, 2.2,  8, 3.0),
]
wave_outer = Part.makeLoft(outer_sections, True, False)

# İç fırça/kalem haznesi (taban et kalınlığı ~6 mm)
inner_sections = [
    wave_ring(  6.0,  2.0, 0.0, 24.0, 17.5, 0.0),
    wave_ring( 40.0,  9.0, 0.0, 33.0, 21.5, 0.0),
    wave_ring( 82.0, 10.0, 0.0, 27.0, 18.5, 0.0),
    wave_ring(124.0, 18.0, 0.0, 26.0, 17.5, 0.0),
    wave_ring(162.0, 38.0, 0.0, 22.0, 14.5, 0.0),
]
wave_inner = Part.makeLoft(inner_sections, True, False)
wave_shell = wave_outer.cut(wave_inner)

# Ön yüzde kalemlerin göründüğü karakteristik kemerli açıklık (Z = 48 .. 110 mm)
window_cut = Part.makeCylinder(24.0, 80.0, App.Vector(-2.0, -52.0, 74.0), App.Vector(0, 1, 0))
scale_w = App.Matrix()
scale_w.scale(0.88, 1.0, 1.25)
window_cut = window_cut.transformGeometry(scale_w)
window_cut.translate(App.Vector(0.0, 0.0, -18.0))
wave_shell = wave_shell.cut(window_cut)

# Arka duvarın sağlam kalması için arka destek bandı (açıklık sadece ön-sol yüzde kalsın)
back_wall = Part.makeLoft([
    wave_ring( 12.0,  8.0, 14.0, 30.0, 10.0, 1.8, 8, 0.2),
    wave_ring( 64.0, 18.0, 16.0, 28.0,  9.5, 2.2, 8, 0.9),
    wave_ring(116.0, 22.0, 14.0, 26.0,  9.0, 2.0, 8, 1.6),
], True, False)
wave_body = wave_shell.fuse(back_wall).removeSplitter()
add_part("Wave_Main_Body", wave_body)

# =========================================================
# 2) AKIŞKAN KIYAFET / SAÇ DALGA KABARTMALARI (Sarmal şeritler)
# =========================================================
def make_scroll_ribbon(points, r_start, r_end):
    curve = Part.BSplineCurve()
    curve.interpolate(points)
    wire = Part.Wire([curve.toShape()])
    t0 = curve.tangent(curve.FirstParameter)[0]
    t1 = curve.tangent(curve.LastParameter)[0]
    c0 = Part.Wire([Part.makeCircle(r_start, points[0], t0)])
    c1 = Part.Wire([Part.makeCircle(r_end, points[-1], t1)])
    return wire.makePipeShell([c0, c1], True, True)


scrolls = [
    # Alt tabandaki kıvrımlı Art Nouveau kıvrımları
    make_scroll_ribbon([
        App.Vector(-26.0, -18.0, 10.0),
        App.Vector(-12.0, -28.0,  6.0),
        App.Vector( 12.0, -30.0, 14.0),
        App.Vector( 34.0, -22.0, 26.0),
    ], 6.5, 4.5),
    make_scroll_ribbon([
        App.Vector(-22.0, -16.0, 24.0),
        App.Vector(  0.0, -29.0, 18.0),
        App.Vector( 28.0, -26.0, 32.0),
        App.Vector( 46.0, -14.0, 56.0),
    ], 5.8, 3.8),
    # Sağ dış kenardaki yükselen dalga sarmalı
    make_scroll_ribbon([
        App.Vector( 42.0, -10.0, 48.0),
        App.Vector( 48.0,  -8.0, 74.0),
        App.Vector( 38.0,  -6.0, 106.0),
        App.Vector( 48.0,  -4.0, 138.0),
        App.Vector( 58.0,   0.0, 152.0),
    ], 6.2, 4.0),
    # Tepe kıvrımı (scroll crest)
    make_scroll_ribbon([
        App.Vector( 36.0, -12.0, 150.0),
        App.Vector( 52.0,  -6.0, 158.0),
        App.Vector( 62.0,   0.0, 150.0),
        App.Vector( 56.0,   4.0, 142.0),
    ], 5.2, 3.2),
]
add_part("Wave_Art_Nouveau_Scrolls", Part.makeCompound(scrolls))

# =========================================================
# 3) SOL KENARDA YÜKSELEN STİLİZE FİGÜR (Etek -> Bel -> Kollar -> Baş)
# =========================================================
def fig_ring(z, cx, cy, rx, ry, n=36):
    pts = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        pts.append(App.Vector(cx + rx * math.cos(a), cy + ry * math.sin(a), z))
    pts.append(pts[0])
    return Part.Wire(Part.makePolygon(pts))


torso = Part.makeLoft([
    fig_ring( 12.0, -24.0, -14.0, 20.0, 12.0),  # Alt etek -> dalgaya karışır
    fig_ring( 36.0, -26.0, -18.0, 17.5, 11.5),  # Kalça kıvrımı
    fig_ring( 62.0, -27.5, -18.5, 12.5, 10.0),  # Uyluk/alt bel
    fig_ring( 82.0, -26.0, -17.5,  8.8,  8.2),  # İnce bel
    fig_ring( 98.0, -26.5, -19.5, 11.8,  9.5),  # Göğüs
    fig_ring(109.0, -27.0, -18.0, 13.5,  7.8),  # Omuzlar
    fig_ring(116.0, -27.0, -17.5,  4.8,  4.8),  # Boyun
], True, False)

# Baş (yüzeyi pürüzsüz stilize form — saçlarla bütünleşir)
head = Part.makeSphere(8.2, App.Vector(-27.0, -17.5, 124.0))
hair_cap = Part.makeSphere(9.0, App.Vector(-24.0, -14.5, 125.0))

# Sol kol: yukarı doğru zarifçe kıvrılır
arm_l = make_scroll_ribbon([
    App.Vector(-38.0, -17.0, 108.0),
    App.Vector(-43.0, -16.0, 124.0),
    App.Vector(-36.0, -12.0, 140.0),
    App.Vector(-24.0,  -6.0, 148.0),
], 4.2, 2.8)

# Sağ kol: diyagonal olarak yukarı-sağa uzanıp dalga tepesine bağlanır!
arm_r = make_scroll_ribbon([
    App.Vector(-16.0, -17.0, 108.0),
    App.Vector( -2.0, -14.0, 120.0),
    App.Vector( 14.0, -10.0, 134.0),
    App.Vector( 28.0,  -6.0, 148.0),
], 4.2, 2.8)

figure = torso.fuse(head).fuse(hair_cap).fuse(arm_l).fuse(arm_r).removeSplitter()
add_part("Sculpted_Figure_Silhouette", figure)

# =========================================================
# 4) AKAN SAÇ ŞERİTLERİ (Baştan sağ dalga tepesine süzülen 5 dalgalı saç tutamı)
# =========================================================
hair_ribbons = []
for idx, (z_end, y_off, r0, r1) in enumerate([
    (148.0, -10.0, 4.4, 2.6),
    (142.0, -12.0, 4.0, 2.4),
    (132.0, -13.0, 3.8, 2.2),
    (120.0, -12.5, 3.6, 2.0),
    (108.0, -11.0, 3.4, 1.8),
]):
    h_curve = make_scroll_ribbon([
        App.Vector(-22.0, -14.5 + y_off * 0.1, 124.0 - idx * 2.5),
        App.Vector( -8.0, y_off, 122.0 + (idx % 2) * 3.0 - idx * 2.5),
        App.Vector(  8.0, y_off + 2.0, z_end - 12.0),
        App.Vector( 26.0, y_off + 5.0, z_end),
    ], r0, r1)
    hair_ribbons.append(h_curve)
add_part("Sculpted_Hair_Waves", Part.makeCompound(hair_ribbons))

# =========================================================
# DOĞRULAMA & YÜKSEK ÇÖZÜNÜRLÜKLÜ DIŞA AKTARIM
# =========================================================
doc.recompute()
invalid = [o.Name for o in parts if not o.Shape.isValid()]
print(f"=== ART NOUVEAU WAVE HOLDER: {{len(parts)}} parts, invalid={{len(invalid)}} ===")
if invalid:
    print("INVALID:", invalid)

doc.saveAs(r"{fcstd_file}")
compound = Part.makeCompound([o.Shape for o in parts])
compound.exportStep(r"{step_file}")

mesh = MeshPart.meshFromShape(Shape=compound, LinearDeflection=0.22, AngularDeflection=0.35, Relative=False)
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
        vo.ShapeColor = (0.94, 0.91, 0.85)   # Mat fildişi / kemik seramik
        vo.LineColor = (0.68, 0.64, 0.58)
        vo.DisplayMode = "Shaded"
    doc.ActiveView.viewFront()
    doc.ActiveView.fitAll()
    print("[✓] Mat fildişi Art Nouveau görünümü uygulandı!")
''',
        encoding="utf-8",
    )


def main():
    out_dir = Path(__file__).parent / "cad_outputs_art_nouveau_wave"
    out_dir.mkdir(parents=True, exist_ok=True)
    script_file = out_dir / "art_nouveau_wave.py"
    fcstd_file = out_dir / "art_nouveau_wave_holder.FCStd"
    step_file = out_dir / "art_nouveau_wave_holder.step"
    stl_file = out_dir / "art_nouveau_wave_holder.stl"
    color_macro = out_dir / "apply_colors.py"

    script_file.write_text(build_wave_holder_script(fcstd_file, step_file, stl_file), encoding="utf-8")
    write_color_macro(color_macro)

    res = subprocess.run([FREECAD_CMD, str(script_file)], capture_output=True, text=True)
    print(res.stdout)
    if res.stderr.strip():
        print("STDERR:", res.stderr.strip())
    if "EXPORT_OK" in res.stdout:
        print(f"[✓] Art Nouveau dalga fırçalık hazır: {fcstd_file}, {step_file}, {stl_file}")
        print(f"[i] Renkleri uygulamak için FreeCAD Python Konsolunda:")
        print(f'    exec(open(r"{color_macro}").read())')


if __name__ == "__main__":
    main()
