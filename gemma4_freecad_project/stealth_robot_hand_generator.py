#!/usr/bin/env python3
"""High-detail stealth matte-charcoal bionic robotic hand generator for FreeCAD 1.0+.

Inspired by the open-palm dark prosthetic reference (no flimsy cables):
- Tapered dark inner wrist sleeve + faceted trapezoidal armored wrist cuff with side vents
- Recessed wrist joint gap with metallic ribs
- Multi-panel sculpted palm armor:
    * Lower palm shield with U-shaped central cutout exposing inner core
    * Slatted mid-palm vent with 3 visible silver roller ribs
    * V-flared upper palm shield & central rounded manifold block
- 4 dramatically splayed, sleek faceted fingers (3 phalanges each):
    * Rounded brushed-titanium tactile fingertip pads
    * Metallic insert pads at PIP/DIP joints
    * Dark MCP knuckle cups with thin silver rim accents
- Sculpted curved opposable thumb nestled along the left side

Exports:
- cad_outputs_stealth_hand/stealth_robot_hand.FCStd
- cad_outputs_stealth_hand/stealth_robot_hand.step
- cad_outputs_stealth_hand/apply_colors.py
"""
import subprocess
from pathlib import Path

FREECAD_CMD = "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd"


def build_stealth_hand_script(fcstd_file: Path, step_file: Path) -> str:
    return f"""import FreeCAD as App
import Part
import math

doc = App.newDocument("Stealth_Bionic_Hand")

armor_objs = []
pad_objs = []
frame_objs = []


def add_part(name, shape, group="armor"):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    if group == "armor":
        armor_objs.append(o)
    elif group == "pad":
        pad_objs.append(o)
    else:
        frame_objs.append(o)
    return o


def place_shape(shape, pos, rot):
    s = shape.copy()
    s.Placement = App.Placement(pos, rot)
    return s


def beveled_section_yz(x, width, thickness, top_bevel=0.22, bot_bevel=0.18, crown=0.0):
    \"\"\"YZ düzleminde keskin endüstriyel pahlı sekizgen kesit (+Y: ön/avuç yüzü, Z: genişlik).\"\"\"
    hw = width / 2.0
    ht = thickness / 2.0
    tw = hw * (1.0 - top_bevel)
    bw = hw * (1.0 - bot_bevel)
    pts = [
        App.Vector(x, -ht, -bw),
        App.Vector(x, -ht * 0.35, -hw),
        App.Vector(x,  ht * 0.45, -hw),
        App.Vector(x,  ht + crown, -tw),
        App.Vector(x,  ht + crown,  tw),
        App.Vector(x,  ht * 0.45,  hw),
        App.Vector(x, -ht * 0.35,  hw),
        App.Vector(x, -ht,  bw),
    ]
    pts.append(pts[0])
    return Part.Wire(Part.makePolygon(pts))


def make_sleek_phalanx(length, w0, w1, t0, t1, crown=0.9, rounded_tip=False):
    \"\"\"X:[0,length] boyunca zarifçe daralan, keskin pahlı koyu zırh falanksı.\"\"\"
    if not rounded_tip:
        wires = [
            beveled_section_yz(0.0, w0, t0, 0.24, 0.20, crown * 0.7),
            beveled_section_yz(length * 0.30, (w0 * 0.7 + w1 * 0.3) * 1.03, (t0 * 0.7 + t1 * 0.3) * 1.04, 0.20, 0.18, crown),
            beveled_section_yz(length * 0.78, (w0 * 0.2 + w1 * 0.8) * 1.02, (t0 * 0.2 + t1 * 0.8) * 1.02, 0.22, 0.20, crown * 0.85),
            beveled_section_yz(length, w1 * 0.94, t1 * 0.92, 0.28, 0.24, crown * 0.45),
        ]
    else:
        wires = [
            beveled_section_yz(0.0, w0, t0, 0.24, 0.20, crown * 0.85),
            beveled_section_yz(length * 0.45, w0 * 0.94, t0 * 0.94, 0.25, 0.22, crown * 0.9),
            beveled_section_yz(length * 0.82, w0 * 0.74, t0 * 0.72, 0.32, 0.28, crown * 0.5),
            beveled_section_yz(length, w0 * 0.46, t0 * 0.44, 0.40, 0.36, 0.15),
        ]
    return Part.makeLoft(wires, True, False)


def make_rounded_pad(length, width, thick, radius=2.5):
    \"\"\"Ön yüzde (+Y) fırçalanmış titanyum yuvarlatılmış dokunsal/eklem pedi.\"\"\"
    b = Part.makeBox(length, thick, width, App.Vector(-length / 2.0, 0.0, -width / 2.0))
    y_edges = [
        e for e in b.Edges
        if abs(e.Vertexes[0].Point.x - e.Vertexes[1].Point.x) < 1e-4
        and abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) < 1e-4
    ]
    r = min(radius, length / 2.0 - 0.15, width / 2.0 - 0.15)
    return b.makeFillet(r, y_edges)


def palm_cross_wire(z, width, y_front, y_back, bevel=0.14):
    \"\"\"Z seviyesinde avuç zırhı kesiti (X: genişlik, +Y: ön avuç yüzü).\"\"\"
    hw = width / 2.0
    bw = hw * (1.0 - bevel)
    ym = (y_front + y_back) / 2.0
    pts = [
        App.Vector(-bw, y_back, z),
        App.Vector(-hw, ym, z),
        App.Vector(-bw, y_front, z),
        App.Vector( bw, y_front, z),
        App.Vector( hw, ym, z),
        App.Vector( bw, y_back, z),
    ]
    pts.append(pts[0])
    return Part.Wire(Part.makePolygon(pts))


# =========================================================
# 1) BİLEK MANŞETİ VE KOYU İÇ KOL (Z: aşağıdan yukarıya)
# =========================================================
# 1a) Siyah iç bilek manşeti (en alt silindir)
inner_sleeve = Part.makeCylinder(24.5, 22.0, App.Vector(0, 0, -76.0), App.Vector(0, 0, 1))
inner_sleeve = inner_sleeve.cut(Part.makeCylinder(19.0, 26.0, App.Vector(0, 0, -78.0), App.Vector(0, 0, 1)))
add_part("Frame_Wrist_Inner_Sleeve", inner_sleeve, "frame")

# 1b) Koyu antrasit trapez bilek zırhı (Z = -60 .. -24)
cuff_outer = Part.makeLoft([
    palm_cross_wire(-60.0, 62.0, 19.5, -18.5, 0.18),
    palm_cross_wire(-42.0, 58.0, 19.0, -18.0, 0.18),
    palm_cross_wire(-24.0, 52.0, 17.5, -16.5, 0.18),
], True, False)
cuff_hole = Part.makeCylinder(19.5, 42.0, App.Vector(0, 0, -63.0), App.Vector(0, 0, 1))
cuff = cuff_outer.cut(cuff_hole)
# Yan havalandırma pencereleri
vent_l = Part.makeBox(12.0, 14.0, 16.0, App.Vector(-34.0, -7.0, -50.0))
vent_r = Part.makeBox(12.0, 14.0, 16.0, App.Vector( 22.0, -7.0, -50.0))
cuff = cuff.cut(vent_l).cut(vent_r)
# Alt ortada küçük kilit çıkıntısı (referans fotodaki detay)
tab = Part.makeBox(16.0, 4.0, 4.0, App.Vector(-8.0, 17.5, -62.0))
cuff = cuff.fuse(tab).removeSplitter()
add_part("Armor_Wrist_Cuff", cuff, "armor")

# Bilek köşelerindeki 4 minik metal vida başı
for sx in (-20.0, 20.0):
    for sz in (-55.0, -29.0):
        screw = Part.makeCylinder(1.2, 1.2, App.Vector(sx, 17.6, sz), App.Vector(0, 1, 0))
        add_part(f"Pad_Wrist_Bolt_{{int(sx)}}_{{int(sz)}}", screw, "pad")

# 1c) Bilek–avuç arası koyu mekanik boyun + 3 gümüş diş/nervür
neck = Part.makeCylinder(19.5, 22.0, App.Vector(0, 0, -26.0), App.Vector(0, 0, 1))
add_part("Frame_Wrist_Neck", neck, "frame")
for rx in (-14.0, 0.0, 14.0):
    rib = Part.makeBox(3.8, 2.5, 6.0, App.Vector(rx - 1.9, 17.8, -19.0))
    add_part(f"Pad_Wrist_Rib_{{int(rx)}}", rib, "pad")

# =========================================================
# 2) ÇOK PANELLİ AVUÇ İÇİ ZIRHI (Referansın imza bölümü!)
# =========================================================
# 2a) Koyu iç yapısal çekirdek
palm_core = Part.makeLoft([
    palm_cross_wire(-12.0, 50.0, 14.5, -14.5, 0.16),
    palm_cross_wire( 12.0, 68.0, 16.0, -14.5, 0.16),
    palm_cross_wire( 42.0, 82.0, 15.0, -13.5, 0.15),
    palm_cross_wire( 66.0, 78.0, 12.5, -11.5, 0.14),
], True, False)
add_part("Frame_Palm_Core", palm_core, "frame")

# 2b) Ön zırh alt kalkanı (merkezde U-kemerli açıklık)
lower_shield = Part.makeLoft([
    palm_cross_wire(-14.0, 54.0, 20.5, 11.5, 0.16),
    palm_cross_wire( 12.0, 66.0, 21.8, 12.5, 0.16),
    palm_cross_wire( 28.0, 78.0, 22.0, 13.0, 0.15),
], True, False)
# Merkezdeki U-kesiti (alt kenardan yukarı)
u_box = Part.makeBox(26.0, 12.0, 22.0, App.Vector(-13.0, 12.5, -16.0))
u_cyl = Part.makeCylinder(13.0, 12.0, App.Vector(0, 12.5, 6.0), App.Vector(0, 1, 0))
lower_shield = lower_shield.cut(u_box.fuse(u_cyl)).removeSplitter()
add_part("Armor_Palm_Lower_Shield", lower_shield, "armor")

# U-boşluğu içinde görünen gümüş/titanyum çekirdek detayı
inner_badge = make_rounded_pad(8.0, 12.0, 2.2, 2.5)
inner_badge = place_shape(inner_badge, App.Vector(0, 14.2, 6.0), App.Rotation(App.Vector(0, 0, 1), 90.0))
add_part("Pad_Palm_Center_Insert", inner_badge, "pad")

# 2c) Orta yatay yarıkta görünen 3 gümüş mekanik rulo / diş
for mx in (-15.0, 0.0, 15.0):
    roller = Part.makeBox(4.8, 2.8, 4.5, App.Vector(mx - 2.4, 17.8, 28.5))
    add_part(f"Pad_Palm_Roller_{{int(mx)}}", roller, "pad")

# 2d) Üst V-kanatlı zırh plakası (işaret ve serçeye doğru açılır)
upper_shield = Part.makeLoft([
    palm_cross_wire(33.5, 76.0, 21.8, 13.0, 0.16),
    palm_cross_wire(50.0, 88.0, 21.0, 12.0, 0.18),
    palm_cross_wire(64.0, 68.0, 19.2, 10.8, 0.22),
], True, False)
# Yanlarda V-tipi stilize yarıklar (referans görseldeki keskin çizgiler!)
v_slot_l = Part.makeBox(4.2, 12.0, 26.0, App.Vector(-2.1, 12.5, 0.0))
v_slot_l.Placement = App.Placement(App.Vector(-28.0, 0.0, 34.0), App.Rotation(App.Vector(0, 1, 0), -26.0))
v_slot_r = Part.makeBox(4.2, 12.0, 26.0, App.Vector(-2.1, 12.5, 0.0))
v_slot_r.Placement = App.Placement(App.Vector( 28.0, 0.0, 34.0), App.Rotation(App.Vector(0, 1, 0),  26.0))
upper_shield = upper_shield.cut(v_slot_l).cut(v_slot_r).removeSplitter()
add_part("Armor_Palm_Upper_Shield", upper_shield, "armor")

# 2e) Merkez dağıtım bloğu (kablo manifoldu formu — ince kablolarsız temiz endüstriyel kütle)
manifold = make_rounded_pad(10.0, 34.0, 7.5, 3.0)
manifold = place_shape(manifold, App.Vector(0, 18.8, 39.0), App.Rotation(App.Vector(0, 0, 1), 90.0))
add_part("Armor_Palm_Manifold", manifold, "armor")

# 2f) Avuç sırtı koruma plakası (arka taraftan bakınca da eksiksiz olsun!)
back_plate = Part.makeLoft([
    palm_cross_wire( -8.0, 52.0, -11.5, -19.5, 0.16),
    palm_cross_wire( 24.0, 74.0, -12.0, -20.5, 0.16),
    palm_cross_wire( 56.0, 78.0, -11.0, -19.0, 0.16),
    palm_cross_wire( 68.0, 70.0,  -9.5, -16.5, 0.18),
], True, False)
add_part("Armor_Palm_Back_Plate", back_plate, "armor")

# =========================================================
# 3) 4 GENİŞ AÇILMIŞ PARMAK (Referans pozisyon: güçlü yelpaze açılımı!)
# =========================================================
# (isim, taban_xyz, splay_yaw_deg, [L1, L2, L3], w0, t0, [hafif kıvrım açıları])
fingers = [
    ("Index",  App.Vector(-28.0, 2.0, 68.0), -17.0, [37.0, 25.0, 23.0], 16.0, 14.0, [4.0, 5.0, 5.0]),
    ("Middle", App.Vector( -7.5, 2.8, 73.0),  -2.5, [42.0, 28.5, 25.0], 16.8, 14.6, [3.0, 4.0, 4.0]),
    ("Ring",   App.Vector( 13.0, 2.2, 69.5),   9.0, [38.0, 26.0, 23.5], 15.8, 13.8, [4.0, 5.0, 5.0]),
    ("Pinky",  App.Vector( 31.5, 0.5, 59.0),  25.0, [29.0, 20.5, 19.5], 14.0, 12.2, [6.0, 7.0, 6.0]),
]

for fname, start_pos, yaw_deg, lengths, w0, t0, curls in fingers:
    rot_base = App.Rotation(App.Vector(0, 1, 0), -90.0)
    rot_yaw = App.Rotation(App.Vector(0, 1, 0), yaw_deg)
    cur_pos = start_pos
    cum_curl = 0.0

    for idx, (L, curl_deg) in enumerate(zip(lengths, curls), 1):
        cum_curl += curl_deg
        rot_curl = App.Rotation(App.Vector(1, 0, 0), cum_curl)
        rot = rot_yaw.multiply(rot_curl).multiply(rot_base)

        seg_w0 = w0 * (0.91 ** (idx - 1))
        seg_w1 = seg_w0 * 0.90
        seg_t0 = t0 * (0.91 ** (idx - 1))
        seg_t1 = seg_t0 * 0.90

        # A) Koyu mekanik eklem tamburu
        jr = seg_t0 * 0.50
        drum = Part.makeCylinder(jr, seg_w0 + 0.6, App.Vector(0, 0, -(seg_w0 + 0.6) / 2.0), App.Vector(0, 0, 1))
        add_part(f"Frame_{{fname}}_Joint_{{idx}}", place_shape(drum, cur_pos, rot), "frame")

        # MCP taban ekleminde ince gümüş çerçeve vurgusu (referans fotodaki parlak yarım halka)
        if idx == 1:
            rim = Part.makeCylinder(jr * 1.06, seg_w0 * 0.80,
                                    App.Vector(0, 1.5, -seg_w0 * 0.40), App.Vector(0, 0, 1)).cut(
                Part.makeCylinder(jr * 0.84, seg_w0 * 0.90,
                                  App.Vector(0, 1.5, -seg_w0 * 0.45), App.Vector(0, 0, 1))
            )
            add_part(f"Pad_{{fname}}_MCP_Rim", place_shape(rim, cur_pos, rot), "pad")

        # B) Koyu antrasit fasetli zırh falanksı
        gap = jr * 0.55 if idx > 1 else jr * 0.72
        shell_len = L - gap * 1.35
        if idx < 3:
            shell = make_sleek_phalanx(shell_len, seg_w0, seg_w1, seg_t0, seg_t1, crown=1.0, rounded_tip=False)
        else:
            shell = make_sleek_phalanx(shell_len + 2.0, seg_w0, seg_w1, seg_t0, seg_t1, crown=0.9, rounded_tip=True)
        shell_pos = cur_pos.add(rot.multVec(App.Vector(gap, 0, 0)))
        add_part(f"Armor_{{fname}}_Phalanx_{{idx}}", place_shape(shell, shell_pos, rot), "armor")

        # C) Fırçalanmış titanyum eklem ve parmak ucu pedleri (imza görsel detay!)
        if idx == 2:
            # PIP ekleminde kompakt metalik ara ped
            j_pad = make_rounded_pad(7.2, seg_w0 * 0.66, 2.2, 2.0)
            p_pos = cur_pos.add(rot.multVec(App.Vector(3.2, seg_t0 * 0.48, 0)))
            add_part(f"Pad_{{fname}}_Mid", place_shape(j_pad, p_pos, rot), "pad")
        elif idx == 3:
            # DIP küçük ara ped + büyük dokunsal parmak ucu pedi
            j_pad = make_rounded_pad(6.2, seg_w0 * 0.64, 2.1, 1.8)
            p_pos = cur_pos.add(rot.multVec(App.Vector(2.8, seg_t0 * 0.46, 0)))
            add_part(f"Pad_{{fname}}_Dip", place_shape(j_pad, p_pos, rot), "pad")

            tip_pad = make_rounded_pad(11.5, seg_w0 * 0.72, 2.4, 3.0)
            t_pos = cur_pos.add(rot.multVec(App.Vector(shell_len * 0.62, seg_t0 * 0.44, 0)))
            add_part(f"Pad_{{fname}}_Tip", place_shape(tip_pad, t_pos, rot), "pad")

        cur_pos = cur_pos.add(rot.multVec(App.Vector(L, 0, 0)))

# =========================================================
# 4) SOL KENARDA KIVRILAN ŞIK BAŞPARMAK (Referanstaki profil!)
# =========================================================
t_base_rot = App.Rotation(App.Vector(0, 1, 0), -118.0).multiply(App.Rotation(App.Vector(1, 0, 0), 18.0))
t_base_pos = App.Vector(-30.0, 2.0, 20.0)
t_thenar = make_sleek_phalanx(34.0, 22.0, 17.5, 16.5, 14.5, crown=1.2, rounded_tip=False)
add_part("Armor_Thumb_Thenar", place_shape(t_thenar, t_base_pos, t_base_rot), "armor")

t_cur = t_base_pos.add(t_base_rot.multVec(App.Vector(32.0, 0.0, 0.0)))
t_rot_0 = App.Rotation(App.Vector(0, 1, 0), -102.0).multiply(App.Rotation(App.Vector(1, 0, 0), 14.0))
for idx, (L, w0, t0, yaw_add) in enumerate([
    (28.0, 16.5, 14.2, 8.0),
    (24.0, 14.8, 12.6, 12.0),
], 1):
    t_rot = App.Rotation(App.Vector(0, 1, 0), yaw_add).multiply(t_rot_0)
    jr = t0 * 0.50
    drum = Part.makeCylinder(jr, w0 + 0.6, App.Vector(0, 0, -(w0 + 0.6) / 2.0), App.Vector(0, 0, 1))
    add_part(f"Frame_Thumb_Joint_{{idx}}", place_shape(drum, t_cur, t_rot), "frame")

    gap = jr * 0.55
    seg = make_sleek_phalanx(L - gap * 1.2, w0, w0 * 0.88, t0, t0 * 0.88, crown=1.0, rounded_tip=(idx == 2))
    add_part(f"Armor_Thumb_Phalanx_{{idx}}", place_shape(seg, t_cur.add(t_rot.multVec(App.Vector(gap, 0, 0))), t_rot), "armor")

    if idx == 2:
        t_pad = make_rounded_pad(11.0, w0 * 0.70, 2.2, 2.8)
        add_part("Pad_Thumb_Tip", place_shape(t_pad, t_cur.add(t_rot.multVec(App.Vector(L * 0.55, t0 * 0.42, 0))), t_rot), "pad")
    t_cur = t_cur.add(t_rot.multVec(App.Vector(L, 0, 0)))

# =========================================================
# DOĞRULAMA & DIŞA AKTARIM
# =========================================================
doc.recompute()
all_objs = armor_objs + pad_objs + frame_objs
invalid = [o.Name for o in all_objs if not o.Shape.isValid()]
print(f"=== STEALTH HAND VALIDITY: {{len(all_objs)}} parts (armor={{len(armor_objs)}}, pad={{len(pad_objs)}}, frame={{len(frame_objs)}}), invalid={{len(invalid)}} ===")
if invalid:
    print("INVALID:", invalid)

doc.saveAs(r"{fcstd_file}")
Part.makeCompound([o.Shape for o in all_objs]).exportStep(r"{step_file}")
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
        if o.Name.startswith("Armor_"):
            vo.ShapeColor = (0.24, 0.25, 0.27)   # Mat antrasit / koyu gunmetal zırh
        elif o.Name.startswith("Pad_"):
            vo.ShapeColor = (0.64, 0.67, 0.71)   # Fırçalanmış gümüş/titanyum pedler
        elif o.Name.startswith("Frame_"):
            vo.ShapeColor = (0.09, 0.10, 0.11)   # Mat siyah iç şasi ve eklemler
        vo.LineColor = (0.04, 0.04, 0.05)
        vo.DisplayMode = "Shaded"
    doc.ActiveView.viewRear()
    doc.ActiveView.fitAll()
    print("[✓] Stealth 3 tonlu titanyum/antrasit materyal renkleri uygulandı.")
''',
        encoding="utf-8",
    )


def main():
    out_dir = Path(__file__).parent / "cad_outputs_stealth_hand"
    out_dir.mkdir(parents=True, exist_ok=True)
    script_file = out_dir / "stealth_hand.py"
    fcstd_file = out_dir / "stealth_robot_hand.FCStd"
    step_file = out_dir / "stealth_robot_hand.step"
    color_macro = out_dir / "apply_colors.py"

    script_file.write_text(build_stealth_hand_script(fcstd_file, step_file), encoding="utf-8")
    write_color_macro(color_macro)

    res = subprocess.run([FREECAD_CMD, str(script_file)], capture_output=True, text=True)
    print(res.stdout)
    if res.stderr.strip():
        print("STDERR:", res.stderr.strip())
    if "EXPORT_OK" in res.stdout:
        print(f"[✓] Stealth robot eli hazır: {fcstd_file} ve {step_file}")
        print(f"[i] Renkleri uygulamak için FreeCAD Python Konsolunda:")
        print(f'    exec(open(r"{color_macro}").read())')


if __name__ == "__main__":
    main()
