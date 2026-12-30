#!/usr/bin/env python3
"""High-detail GR-TECH inspired bionic robotic hand generator for FreeCAD 1.0+.

Creates multi-layer industrial design assemblies:
- Stepped rotary wrist flange + bronze accent collar
- Sculpted white forearm wrist cuff with arched knuckle cutouts
- Exposed dark gunmetal wrist gimbal actuator drum + side yokes
- Dark structural palm chassis + faceted/lofted white dorsal armor plates
- 4 articulated fingers with exposed MCP/PIP/DIP dark rotary drums, bronze caps,
  inner structural links, and lofted/tapered white armor shells with fingertip pads
- Opposable thumb with sculpted thenar housing, dark CMC joint, and tapered shells

Exports:
- cad_outputs_grtech_hand/grtech_robot_hand.FCStd
- cad_outputs_grtech_hand/grtech_robot_hand.step
- cad_outputs_grtech_hand/apply_colors.py  (optional 1-line color macro for FreeCAD GUI)
"""
import subprocess
from pathlib import Path

FREECAD_CMD = "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd"


def build_grtech_hand_script(fcstd_file: Path, step_file: Path) -> str:
    return f"""import FreeCAD as App
import Part
import math

doc = App.newDocument("GRTECH_Bionic_Hand")

armor_objs = []
frame_objs = []
accent_objs = []


def add_part(name, shape, group="frame"):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    if group == "armor":
        armor_objs.append(o)
    elif group == "accent":
        accent_objs.append(o)
    else:
        frame_objs.append(o)
    return o


def oct_profile(x, width, thickness, top_bevel=0.28, bot_bevel=0.22, arch=0.0):
    \"\"\"YZ düzleminde pahlı/kubbeli sekizgen kesit (zırh kabukları için loft profili).\"\"\"
    hw = width / 2.0
    ht = thickness / 2.0
    tw = hw * (1.0 - top_bevel)
    bw = hw * (1.0 - bot_bevel)
    # Üst (+Y) el sırtı, Alt (-Y) avuç içi, Genişlik Z ekseni boyunca
    pts = [
        App.Vector(x, -ht, -bw),
        App.Vector(x, -ht * 0.45, -hw),
        App.Vector(x,  ht * 0.45, -hw),
        App.Vector(x,  ht + arch, -tw),
        App.Vector(x,  ht + arch,  tw),
        App.Vector(x,  ht * 0.45,  hw),
        App.Vector(x, -ht * 0.45,  hw),
        App.Vector(x, -ht,  bw),
    ]
    pts.append(pts[0])
    return Part.Wire(Part.makePolygon(pts))


def make_armor_shell(length, w0, w1, t0, t1, arch=1.1):
    \"\"\"X:[0,length] boyunca konikleşen, üst yüzü sırtlı ve yanları pahlı zırh kabuğu.\"\"\"
    w_mid = (w0 + w1) * 0.51
    t_mid = (t0 + t1) * 0.52
    wires = [
        oct_profile(0.0, w0, t0, top_bevel=0.30, bot_bevel=0.24, arch=arch * 0.8),
        oct_profile(length * 0.35, w_mid, t_mid, top_bevel=0.26, bot_bevel=0.22, arch=arch),
        oct_profile(length * 0.78, w1 * 1.04, t1 * 1.03, top_bevel=0.32, bot_bevel=0.25, arch=arch * 0.85),
        oct_profile(length, w1 * 0.90, t1 * 0.88, top_bevel=0.38, bot_bevel=0.30, arch=arch * 0.4),
    ]
    shell = Part.makeLoft(wires, True, False)
    return shell


def make_fingertip_shell(length, w0, t0, arch=1.0):
    \"\"\"Uç boğum (distal phalanx): uca doğru zarifçe daralan dokunsal parmak ucu zırhı.\"\"\"
    wires = [
        oct_profile(0.0, w0, t0, top_bevel=0.30, bot_bevel=0.24, arch=arch),
        oct_profile(length * 0.42, w0 * 0.92, t0 * 0.90, top_bevel=0.34, bot_bevel=0.28, arch=arch * 0.8),
        oct_profile(length * 0.82, w0 * 0.68, t0 * 0.64, top_bevel=0.40, bot_bevel=0.34, arch=arch * 0.4),
        oct_profile(length, w0 * 0.38, t0 * 0.38, top_bevel=0.42, bot_bevel=0.38, arch=0.1),
    ]
    return Part.makeLoft(wires, True, False)


def make_rotary_joint(r, width, pin_r=None):
    \"\"\"Koyu metalik döner eklem tamburu (eksen Z boyunca, origin merkezde).\"\"\"
    if pin_r is None:
        pin_r = r * 0.56
    drum = Part.makeCylinder(r, width, App.Vector(0, 0, -width / 2.0), App.Vector(0, 0, 1))
    # Yan clevis / rulman halkaları
    flange_l = Part.makeCylinder(r * 0.84, 1.2, App.Vector(0, 0, -width / 2.0 - 0.6), App.Vector(0, 0, 1))
    flange_r = Part.makeCylinder(r * 0.84, 1.2, App.Vector(0, 0,  width / 2.0 - 0.6), App.Vector(0, 0, 1))
    core = drum.fuse(flange_l).fuse(flange_r).removeSplitter()

    # Bronz vurgu halkası / pim kapakları
    cap_l = Part.makeCylinder(pin_r, 0.9, App.Vector(0, 0, -width / 2.0 - 1.0), App.Vector(0, 0, 1))
    cap_r = Part.makeCylinder(pin_r, 0.9, App.Vector(0, 0,  width / 2.0 + 0.1), App.Vector(0, 0, 1))
    caps = cap_l.fuse(cap_r)
    return core, caps


def place_shape(shape, pos, rot):
    s = shape.copy()
    s.Placement = App.Placement(pos, rot)
    return s


# =========================================================
# 1) BİLEK DÖNER AKTUATÖRÜ VE ÖN KOL MANŞETİ (Z ekseni: el uzunluğu, +Z parmak yönü)
#    +Y: el sırtı (beyaz zırh üst yüzeyi), -Y: avuç içi, X: el genişliği
# =========================================================

# 1a) Üst bağlantı metalik bileziği (Z = -68 .. -50)
collar_outer = Part.makeCylinder(23.5, 16.0, App.Vector(0, 0, -66.0), App.Vector(0, 0, 1))
collar_step = Part.makeCylinder(20.5, 6.0, App.Vector(0, 0, -71.0), App.Vector(0, 0, 1))
collar_bore = Part.makeCylinder(14.5, 26.0, App.Vector(0, 0, -73.0), App.Vector(0, 0, 1))
collar = collar_outer.fuse(collar_step).cut(collar_bore).removeSplitter()
# Çevresel oluk
groove = Part.makeCylinder(24.0, 2.2, App.Vector(0, 0, -60.5), App.Vector(0, 0, 1)).cut(
    Part.makeCylinder(21.2, 3.0, App.Vector(0, 0, -61.0), App.Vector(0, 0, 1))
)
collar = collar.cut(groove)
add_part("Frame_Wrist_Collar", collar, "frame")

# 1b) Bronz ince vurgu halkası (bilek girişi)
wrist_ring_in = Part.makeCylinder(23.8, 1.8, App.Vector(0, 0, -56.5), App.Vector(0, 0, 1)).cut(
    Part.makeCylinder(21.8, 2.4, App.Vector(0, 0, -56.8), App.Vector(0, 0, 1))
)
add_part("Accent_Wrist_Input_Ring", wrist_ring_in, "accent")

# 1c) Beyaz heykelsi ön kol manşeti (Z = -52 .. -12) — lofted profillerle organik form
def cuff_wire(z, rx, ry, flat_top=0.0):
    pts = []
    n = 16
    for i in range(n):
        a = 2.0 * math.pi * i / n
        x = rx * math.cos(a)
        y = ry * math.sin(a)
        if y > 0 and flat_top > 0:
            y = min(y, ry * (1.0 - flat_top))
        pts.append(App.Vector(x, y, z))
    pts.append(pts[0])
    return Part.Wire(Part.makePolygon(pts))

cuff_outer = Part.makeLoft([
    cuff_wire(-52.0, 25.0, 22.0, 0.05),
    cuff_wire(-38.0, 28.5, 24.5, 0.14),
    cuff_wire(-22.0, 31.0, 22.0, 0.18),
    cuff_wire(-10.0, 29.0, 18.5, 0.12),
], True, False)

# Manşetin avuç içi/el sırtındaki V-tipi açıklık (bilek tamburunu görünür bırakır!)
cut_top = Part.makeCylinder(19.0, 50.0, App.Vector(0, 8.0, -10.0), App.Vector(0, 1, 0))
cut_bot = Part.makeCylinder(19.0, 50.0, App.Vector(0, -58.0, -10.0), App.Vector(0, 1, 0))
cuff_inner = Part.makeCylinder(19.0, 48.0, App.Vector(0, 0, -54.0), App.Vector(0, 0, 1))
cuff_shell = cuff_outer.cut(cuff_inner).cut(cut_top).cut(cut_bot)

# Yanlarda mekanik tasarım olukları
slot_l = Part.makeBox(8.0, 6.0, 22.0, App.Vector(-32.0, -3.0, -40.0))
slot_r = Part.makeBox(8.0, 6.0, 22.0, App.Vector( 24.0, -3.0, -40.0))
cuff_shell = cuff_shell.cut(slot_l).cut(slot_r).removeSplitter()
add_part("Armor_Forearm_Cuff", cuff_shell, "armor")

# 1d) Bilek mafsalındaki büyük koyu döner tambur (Y ekseni boyunca)
gimbal_drum = Part.makeCylinder(16.0, 26.0, App.Vector(0, -13.0, -6.0), App.Vector(0, 1, 0))
gimbal_yoke = Part.makeBox(52.0, 14.0, 14.0, App.Vector(-26.0, -7.0, -13.0))
gimbal_side_l = Part.makeCylinder(8.5, 6.0, App.Vector(-28.0, 0, -6.0), App.Vector(1, 0, 0))
gimbal_side_r = Part.makeCylinder(8.5, 6.0, App.Vector( 22.0, 0, -6.0), App.Vector(1, 0, 0))
gimbal = gimbal_drum.fuse(gimbal_yoke).fuse(gimbal_side_l).fuse(gimbal_side_r).removeSplitter()
add_part("Frame_Wrist_Gimbal", gimbal, "frame")

# Tambur üstündeki bronz halka (referans görseldeki imza detay!)
gimbal_ring = Part.makeCylinder(13.2, 1.8, App.Vector(0, 12.2, -6.0), App.Vector(0, 1, 0)).cut(
    Part.makeCylinder(10.8, 2.6, App.Vector(0, 11.8, -6.0), App.Vector(0, 1, 0))
)
gimbal_ring_bot = Part.makeCylinder(13.2, 1.8, App.Vector(0, -14.0, -6.0), App.Vector(0, 1, 0)).cut(
    Part.makeCylinder(10.8, 2.6, App.Vector(0, -14.4, -6.0), App.Vector(0, 1, 0))
)
add_part("Accent_Wrist_Gimbal_Ring", gimbal_ring.fuse(gimbal_ring_bot), "accent")

# =========================================================
# 2) ÇOK KATMANLI AVUÇ İÇİ ŞASİSİ (Koyu iskelet + Beyaz fasetli zırh plakası)
# =========================================================
def palm_wire(z, width, thick, back_arch=0.0):
    hw = width / 2.0
    ht = thick / 2.0
    pts = [
        App.Vector(-hw * 0.78, -ht, z),
        App.Vector(-hw, -ht * 0.25, z),
        App.Vector(-hw * 0.92,  ht * 0.55, z),
        App.Vector(-hw * 0.45,  ht + back_arch, z),
        App.Vector( hw * 0.45,  ht + back_arch, z),
        App.Vector( hw * 0.92,  ht * 0.55, z),
        App.Vector( hw, -ht * 0.25, z),
        App.Vector( hw * 0.78, -ht, z),
    ]
    pts.append(pts[0])
    return Part.Wire(Part.makePolygon(pts))

# 2a) Koyu iç iskelet (eklem köprüsü dahil)
palm_frame = Part.makeLoft([
    palm_wire( 4.0, 50.0, 18.0, 0.0),
    palm_wire(24.0, 68.0, 19.0, 0.5),
    palm_wire(54.0, 78.0, 17.0, 0.5),
    palm_wire(74.0, 76.0, 14.0, 0.0),
], True, False)
# Hafif kemer / tendon boşlukları (üst eklem bölgesi)
for gx in (-27.0, -9.0, 9.0, 27.0):
    pocket = Part.makeCylinder(7.2, 24.0, App.Vector(gx, -12.0, 71.0), App.Vector(0, 1, 0))
    palm_frame = palm_frame.cut(pocket)
add_part("Frame_Palm_Chassis", palm_frame, "frame")

# 2b) Beyaz üst sırt zırh plakası (fasetli, keskin endüstriyel çizgiler)
def armor_plate_wire(z, width, y_base, height, ridge=0.0):
    hw = width / 2.0
    pts = [
        App.Vector(-hw, y_base, z),
        App.Vector(-hw * 0.86, y_base + height * 0.82, z),
        App.Vector(-hw * 0.28, y_base + height + ridge, z),
        App.Vector( hw * 0.28, y_base + height + ridge, z),
        App.Vector( hw * 0.86, y_base + height * 0.82, z),
        App.Vector( hw, y_base, z),
    ]
    pts.append(pts[0])
    return Part.Wire(Part.makePolygon(pts))

dorsal_plate = Part.makeLoft([
    armor_plate_wire( 2.0, 48.0, 5.5, 6.2, 1.0),
    armor_plate_wire(22.0, 66.0, 6.0, 7.6, 1.8),
    armor_plate_wire(52.0, 76.0, 5.8, 7.4, 2.0),
    armor_plate_wire(70.0, 72.0, 5.2, 5.8, 1.2),
], True, False)
# Merkezdeki ince panel oyuğu / kesiti
panel_cut = Part.makeBox(18.0, 1.4, 3.0, App.Vector(-9.0, 12.6, 66.0))
side_cut_l = Part.makeBox(10.0, 4.0, 12.0, App.Vector(-40.0, 6.0, 58.0))
side_cut_r = Part.makeBox(10.0, 4.0, 12.0, App.Vector( 30.0, 6.0, 58.0))
dorsal_plate = dorsal_plate.cut(panel_cut).cut(side_cut_l).cut(side_cut_r).removeSplitter()
add_part("Armor_Palm_Dorsal_Plate", dorsal_plate, "armor")

# 2c) Beyaz alt avuç içi plakası (ergonomik kavrama yüzeyi)
palmar_plate = Part.makeLoft([
    armor_plate_wire( 8.0, 46.0, -6.5, -5.5, -0.5),
    armor_plate_wire(28.0, 62.0, -7.2, -6.5, -1.0),
    armor_plate_wire(54.0, 70.0, -6.6, -5.8, -0.8),
    armor_plate_wire(68.0, 66.0, -5.8, -4.5, -0.3),
], True, False)
add_part("Armor_Palm_Palmar_Plate", palmar_plate, "armor")

# 2d) Yan koruma zırh kanatları (bilek-avuç geçişi)
cheek_r = make_armor_shell(32.0, 12.0, 10.0, 9.0, 7.5, arch=1.2)
cheek_r = place_shape(cheek_r, App.Vector(34.0, 1.0, 18.0), App.Rotation(App.Vector(0, 1, 0), -90.0))
add_part("Armor_Palm_Side_Right", cheek_r, "armor")

# =========================================================
# 3) 4 EKLEMLİ PARMAK (İşaret, Orta, Yüzük, Serçe)
#    Her eklemde koyu tambur + bronz pim kapağı, her falanksta koyu iç iskelet + beyaz konik zırh
# =========================================================
# (isim, taban_xyz, splay_yaw_deg, [L1, L2, L3], w0, t0, [açı1, açı2, açı3])
fingers = [
    ("Index",  App.Vector(-27.0, 0.5, 76.0),  -7.0, [34.0, 23.0, 20.0], 14.2, 12.2, [10.0, 16.0, 20.0]),
    ("Middle", App.Vector( -9.0, 1.2, 78.5),  -1.5, [38.0, 25.5, 21.5], 14.8, 12.8, [ 8.0, 14.0, 18.0]),
    ("Ring",   App.Vector(  9.0, 0.8, 76.5),   4.0, [35.0, 23.5, 20.0], 14.0, 12.0, [11.0, 18.0, 22.0]),
    ("Pinky",  App.Vector( 27.0,-0.4, 71.5),  11.0, [28.0, 19.0, 17.0], 12.2, 10.6, [14.0, 22.0, 26.0]),
]

for fname, start_pos, yaw_deg, lengths, w0, t0, curls in fingers:
    # Lokal +X -> +Z (el uzunluğu), Lokal +Y -> +Y (el sırtı), Lokal +Z -> -X (eklem ekseni)
    rot_base = App.Rotation(App.Vector(0, 1, 0), -90.0)
    rot_yaw = App.Rotation(App.Vector(0, 1, 0), yaw_deg)
    cur_pos = start_pos
    cum_curl = 0.0

    for idx, (L, curl_deg) in enumerate(zip(lengths, curls), 1):
        cum_curl += curl_deg
        # X ekseni etrafında +curl_deg döndürmek parmağı -Y (avuç içi) yönüne kıvırır
        rot_curl = App.Rotation(App.Vector(1, 0, 0), cum_curl)
        rot = rot_yaw.multiply(rot_curl).multiply(rot_base)

        seg_w0 = w0 * (0.87 ** (idx - 1))
        seg_w1 = seg_w0 * 0.88
        seg_t0 = t0 * (0.88 ** (idx - 1))
        seg_t1 = seg_t0 * 0.89

        # A) Eklem koyu tamburu + bronz pim kapağı
        jr = seg_t0 * 0.56
        drum, caps = make_rotary_joint(jr, seg_w0 + 1.2)
        add_part(f"Frame_{{fname}}_Joint_{{idx}}", place_shape(drum, cur_pos, rot), "frame")
        add_part(f"Accent_{{fname}}_Cap_{{idx}}", place_shape(caps, cur_pos, rot), "accent")

        # B) Koyu iç iskelet / tendon bağlantısı (eklemler arası görünür mekanik gövde)
        core_len = L - 2.0
        core = Part.makeBox(core_len, seg_t0 * 0.58, seg_w0 * 0.62,
                            App.Vector(1.0, -seg_t0 * 0.36, -seg_w0 * 0.31))
        add_part(f"Frame_{{fname}}_Core_{{idx}}", place_shape(core, cur_pos, rot), "frame")

        # C) Beyaz fasetli / konik dış zırh kabuğu
        gap = jr * 0.90
        shell_len = L - gap * 1.65
        if idx < 3:
            shell = make_armor_shell(shell_len, seg_w0, seg_w1, seg_t0 * 0.84, seg_t1 * 0.82, arch=1.4)
        else:
            shell = make_fingertip_shell(shell_len + 2.5, seg_w0, seg_t0 * 0.86, arch=1.2)
        shell_pos = cur_pos.add(rot.multVec(App.Vector(gap, seg_t0 * 0.08, 0)))
        add_part(f"Armor_{{fname}}_Phalanx_{{idx}}", place_shape(shell, shell_pos, rot), "armor")

        # Bir sonraki mafsal merkezi
        cur_pos = cur_pos.add(rot.multVec(App.Vector(L, 0, 0)))

# =========================================================
# 4) KARŞIYA BAKAN DETAYLI BAŞPARMAK (Thenar zırh + 2 eksenli eklem + 2 konik falanks)
# =========================================================
# 4a) Beyaz başparmak tabanı (thenar) zırh yuvası
thenar_rot = App.Rotation(App.Vector(0, 0, 1), -38.0).multiply(App.Rotation(App.Vector(0, 1, 0), -58.0))
thenar_armor = make_armor_shell(34.0, 22.0, 17.5, 16.5, 14.0, arch=1.8)
thenar_pos = App.Vector(-24.0, -2.5, 22.0)
add_part("Armor_Thumb_Thenar", place_shape(thenar_armor, thenar_pos, thenar_rot), "armor")

# 4b) Başparmak CMC döner aktüatörü
t_start = thenar_pos.add(thenar_rot.multVec(App.Vector(34.0, 0.0, 0.0)))
t_rot_base = App.Rotation(App.Vector(0, 0, 1), -28.0).multiply(App.Rotation(App.Vector(0, 1, 0), -62.0))
t_cur = t_start
t_cum = 0.0

for idx, (L, curl_deg, w0, t0) in enumerate([
    (28.0, 18.0, 15.2, 13.0),
    (24.0, 24.0, 13.6, 11.8),
], 1):
    t_cum += curl_deg
    t_rot = App.Rotation(App.Vector(1, 0, 0), t_cum).multiply(t_rot_base)
    jr = t0 * 0.56
    drum, caps = make_rotary_joint(jr, w0 + 1.2)
    add_part(f"Frame_Thumb_Joint_{{idx}}", place_shape(drum, t_cur, t_rot), "frame")
    add_part(f"Accent_Thumb_Cap_{{idx}}", place_shape(caps, t_cur, t_rot), "accent")

    core = Part.makeBox(L - 2.0, t0 * 0.58, w0 * 0.62, App.Vector(1.0, -t0 * 0.36, -w0 * 0.31))
    add_part(f"Frame_Thumb_Core_{{idx}}", place_shape(core, t_cur, t_rot), "frame")

    gap = jr * 0.90
    if idx == 1:
        shell = make_armor_shell(L - gap * 1.6, w0, w0 * 0.89, t0 * 0.84, t0 * 0.78, arch=1.4)
    else:
        shell = make_fingertip_shell(L - gap + 2.5, w0, t0 * 0.86, arch=1.2)
    add_part(f"Armor_Thumb_Phalanx_{{idx}}", place_shape(shell, t_cur.add(t_rot.multVec(App.Vector(gap, t0 * 0.08, 0))), t_rot), "armor")

    t_cur = t_cur.add(t_rot.multVec(App.Vector(L, 0, 0)))

# =========================================================
# DOĞRULAMA & DIŞA AKTARIM
# =========================================================
doc.recompute()
all_objs = armor_objs + frame_objs + accent_objs
invalid = [o.Name for o in all_objs if not o.Shape.isValid()]
print(f"=== GR-TECH HAND VALIDITY: {{len(all_objs)}} parts (armor={{len(armor_objs)}}, frame={{len(frame_objs)}}, accent={{len(accent_objs)}}), invalid={{len(invalid)}} ===")
if invalid:
    print("INVALID:", invalid)

doc.saveAs(r"{fcstd_file}")
Part.makeCompound([o.Shape for o in all_objs]).exportStep(r"{step_file}")
print("EXPORT_OK")
"""


def write_color_macro(macro_path: Path):
    """FreeCAD GUI'de renkleri tek satırda uygulamak için yardımcı script."""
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
        if o.Name.startswith("Armor_"):
            vo.ShapeColor = (0.87, 0.88, 0.90)   # Satin beyaz/açık gri zırh
        elif o.Name.startswith("Accent_"):
            vo.ShapeColor = (0.72, 0.50, 0.24)   # Fırçalanmış bronz/bakır halka
        elif o.Name.startswith("Frame_"):
            vo.ShapeColor = (0.16, 0.17, 0.19)   # Koyu titanyum/gunmetal mekanik iç yapı
        vo.LineColor = (0.08, 0.09, 0.10)
        vo.DisplayMode = "Shaded"
    doc.ActiveView.fitAll()
    print("[✓] GR-TECH iki tonlu materyal renkleri uygulandı.")
''',
        encoding="utf-8",
    )


def main():
    out_dir = Path(__file__).parent / "cad_outputs_grtech_hand"
    out_dir.mkdir(parents=True, exist_ok=True)
    script_file = out_dir / "grtech_hand.py"
    fcstd_file = out_dir / "grtech_robot_hand.FCStd"
    step_file = out_dir / "grtech_robot_hand.step"
    color_macro = out_dir / "apply_colors.py"

    script_file.write_text(build_grtech_hand_script(fcstd_file, step_file), encoding="utf-8")
    write_color_macro(color_macro)

    res = subprocess.run([FREECAD_CMD, str(script_file)], capture_output=True, text=True)
    print(res.stdout)
    if res.stderr.strip():
        print("STDERR:", res.stderr.strip())
    if "EXPORT_OK" in res.stdout:
        print(f"[✓] GR-TECH robot eli hazır: {fcstd_file} ve {step_file}")
        print(f"[i] Renkleri uygulamak için FreeCAD Python Konsolunda:")
        print(f'    exec(open(r"{color_macro}").read())')


if __name__ == "__main__":
    main()
