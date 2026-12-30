#!/usr/bin/env python3
"""Parametric articulated 5-finger robotic hand generator for FreeCAD 1.0+."""
import subprocess
from pathlib import Path

FREECAD_CMD = "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd"


def build_robot_hand_script(fcstd_file: Path, step_file: Path) -> str:
    return f"""import FreeCAD as App
import Part
import math

doc = App.newDocument("Robotic_Hand_Assembly")


def make_rounded_box(length, width, height, radius):
    \"\"\"XY düzleminde köşeleri yuvarlatılmış, X:[0,length], Y:[-width/2,width/2], Z:[-height/2,height/2] kutu.\"\"\"
    r = min(radius, length / 2.0 - 0.1, width / 2.0 - 0.1)
    b = Part.makeBox(length, width, height, App.Vector(0, -width / 2.0, -height / 2.0))
    edges = []
    for e in b.Edges:
        if abs(e.Vertexes[0].Point.x - e.Vertexes[1].Point.x) < 1e-4 and abs(e.Vertexes[0].Point.y - e.Vertexes[1].Point.y) < 1e-4:
            edges.append(e)
    return b.makeFillet(r, edges)


def make_phalanx(length, width, thickness, pin_d=3.2):
    \"\"\"Eklemli parmak segmenti (başlangıç eklem merkezi: origin (0,0,0), +X yönüne uzar).\"\"\"
    # Ana gövde
    body = Part.makeBox(length, thickness, width, App.Vector(0, -thickness / 2.0, -width / 2.0))
    # Başlangıç ve bitiş mafsal silindirleri (Y ekseni boyunca)
    j0 = Part.makeCylinder(width / 2.0, thickness, App.Vector(0, -thickness / 2.0, 0), App.Vector(0, 1, 0))
    j1 = Part.makeCylinder(width / 2.0, thickness, App.Vector(length, -thickness / 2.0, 0), App.Vector(0, 1, 0))
    seg = body.fuse(j0).fuse(j1).removeSplitter()

    # Pim delikleri
    h0 = Part.makeCylinder(pin_d / 2.0, thickness + 2.0, App.Vector(0, -thickness / 2.0 - 1.0, 0), App.Vector(0, 1, 0))
    h1 = Part.makeCylinder(pin_d / 2.0, thickness + 2.0, App.Vector(length, -thickness / 2.0 - 1.0, 0), App.Vector(0, 1, 0))
    seg = seg.cut(h0).cut(h1)

    # Hafif kablo kanalı (iç yüzde tendon geçidi)
    groove = Part.makeBox(length - 4.0, 2.2, 3.0, App.Vector(2.0, -thickness / 2.0 - 0.1, -1.5))
    seg = seg.cut(groove)
    return seg


def add_pin(name, pos, rotation_mat, length, pin_d=3.0):
    pin = Part.makeCylinder(pin_d / 2.0, length, App.Vector(0, -length / 2.0, 0), App.Vector(0, 1, 0))
    pin.Placement = App.Placement(pos, rotation_mat)
    o = doc.addObject("Part::Feature", name)
    o.Shape = pin
    return o


# ---------------------------------------------------------
# 1) AVUÇ İÇİ (PALM) — +Z parmak yönü, +X genişlik, +Y el sırtı
# ---------------------------------------------------------
palm_w = 82.0   # X
palm_h = 86.0   # Z (bilekten eklemlere)
palm_t = 16.0   # Y (kalınlık)

palm_box = Part.makeBox(palm_w, palm_t, palm_h, App.Vector(-palm_w / 2.0, -palm_t / 2.0, 0))
# Köşe yuvarlatma (Y ekseni boyunca uzanan 4 kenar)
y_edges = [
    e for e in palm_box.Edges
    if abs(e.Vertexes[0].Point.x - e.Vertexes[1].Point.x) < 1e-4
    and abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) < 1e-4
]
palm = palm_box.makeFillet(10.0, y_edges)

# Avuç içi hafif oyuntu (ergonomi ve ağırlık azaltma)
pocket = Part.makeBox(52.0, 4.0, 50.0, App.Vector(-26.0, -palm_t / 2.0 - 0.1, 18.0))
pocket_edges = [
    e for e in pocket.Edges
    if abs(e.Vertexes[0].Point.x - e.Vertexes[1].Point.x) < 1e-4
    and abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) < 1e-4
]
pocket = pocket.makeFillet(8.0, pocket_edges)
palm = palm.cut(pocket)

# Bilek bağlantı flanşı (Z = -10..0)
wrist = Part.makeCylinder(24.0, 12.0, App.Vector(0, 0, -12.0), App.Vector(0, 0, 1))
wrist_bore = Part.makeCylinder(9.0, 16.0, App.Vector(0, 0, -13.0), App.Vector(0, 0, 1))
wrist = wrist.cut(wrist_bore)
for k in range(4):
    ang = math.radians(45.0 + 90.0 * k)
    hx = 16.5 * math.cos(ang)
    hy = 16.5 * math.sin(ang)
    wrist = wrist.cut(Part.makeCylinder(2.25, 16.0, App.Vector(hx, hy, -13.0), App.Vector(0, 0, 1)))
palm = palm.fuse(wrist).removeSplitter()

palm_obj = doc.addObject("Part::Feature", "Palm_Body")
palm_obj.Shape = palm

# ---------------------------------------------------------
# 2) 4 PARMAK (İşaret, Orta, Yüzük, Serçe) — hafif kavrama açısıyla
# ---------------------------------------------------------
fingers_spec = [
    # (isim, x_offset, z_offset, [L1, L2, L3], genişlik, kalınlık, [açı1, açı2, açı3] derece)
    ("Index",  -28.0, palm_h - 1.0, [34.0, 22.0, 17.0], 13.5, 11.5, [12.0, 22.0, 28.0]),
    ("Middle",  -9.5, palm_h + 1.0, [38.0, 25.0, 18.0], 14.0, 12.0, [10.0, 20.0, 26.0]),
    ("Ring",     9.5, palm_h - 0.5, [35.0, 23.0, 17.0], 13.2, 11.2, [14.0, 24.0, 30.0]),
    ("Pinky",   28.0, palm_h - 4.5, [27.0, 18.0, 14.0], 11.5, 10.0, [18.0, 28.0, 34.0]),
]

all_objs = [palm_obj]

for fname, x0, z0, lengths, fw, ft, angles in fingers_spec:
    # Parmak lokal +X ekseni yukarı (+Z) bakacak ve X-etrafında kıvrılacak şekilde baz dönüş:
    # (Lokal +X -> +Z, Lokal +Y -> +X, Lokal +Z -> +Y)
    # Böylece segmentin genişliği (pin ekseni) X boyunca durur ve kıvrım -Y (avuç içi) yönüne olur!
    cur_pos = App.Vector(x0, 0.0, z0)
    cum_pitch = 0.0
    for idx, (L, ang_deg) in enumerate(zip(lengths, angles), 1):
        cum_pitch += ang_deg
        # Başlangıç rotasyonu: lokal +X -> +Z (Y etrafında -90°), sonra X etrafında -cum_pitch (avuç içine -Y kıvrılma)
        rot_base = App.Rotation(App.Vector(0, 1, 0), -90.0)
        rot_local = App.Rotation(App.Vector(1, 0, 0), 90.0)
        rot_curl = App.Rotation(App.Vector(1, 0, 0), cum_pitch)
        rot = rot_curl.multiply(rot_local).multiply(rot_base)

        seg_w = fw * (0.92 ** (idx - 1))
        seg_t = ft * (0.93 ** (idx - 1))
        seg = make_phalanx(L, seg_w, seg_t, pin_d=3.0)
        seg.Placement = App.Placement(cur_pos, rot)
        obj = doc.addObject("Part::Feature", f"{{fname}}_Phalanx_{{idx}}")
        obj.Shape = seg
        all_objs.append(obj)

        # Eklem pimi
        pin = Part.makeCylinder(1.4, seg_t + 3.0, App.Vector(cur_pos.x - (seg_t + 3.0) / 2.0, cur_pos.y, cur_pos.z), App.Vector(1, 0, 0))
        p_obj = doc.addObject("Part::Feature", f"{{fname}}_Pin_{{idx}}")
        p_obj.Shape = pin
        all_objs.append(p_obj)

        # Bir sonraki mafsal noktası
        dir_vec = rot.multVec(App.Vector(L, 0, 0))
        cur_pos = cur_pos.add(dir_vec)

# ---------------------------------------------------------
# 3) KARŞIYA BAKAN BAŞPARMAK (OPPOSABLE THUMB)
# ---------------------------------------------------------
# Avuç sol kenarından (-X) öne doğru (-Y) ve yukarı (+Z) çıkan başparmak tabanı
thumb_mount = Part.makeCylinder(10.5, 16.0, App.Vector(-palm_w / 2.0 + 4.0, -2.0, 26.0), App.Vector(-0.7, -0.5, 0.5))
tm_obj = doc.addObject("Part::Feature", "Thumb_Mount")
tm_obj.Shape = thumb_mount
all_objs.append(tm_obj)

t_pos = App.Vector(-palm_w / 2.0 - 6.0, -10.0, 34.0)
t_lengths = [30.0, 24.0]
t_angles = [25.0, 28.0]
t_rot_yaw = App.Rotation(App.Vector(0, 0, 1), -42.0)  # Avuç içine karşı dönük
t_cum = 0.0
for idx, (L, ang_deg) in enumerate(zip(t_lengths, t_angles), 1):
    t_cum += ang_deg
    rot_base = App.Rotation(App.Vector(0, 1, 0), -90.0)
    rot_local = App.Rotation(App.Vector(1, 0, 0), 90.0)
    rot_curl = App.Rotation(App.Vector(1, 0, 0), t_cum)
    rot = t_rot_yaw.multiply(rot_curl).multiply(rot_local).multiply(rot_base)

    seg = make_phalanx(L, 14.5 * (0.90 ** (idx - 1)), 12.5 * (0.92 ** (idx - 1)), pin_d=3.0)
    seg.Placement = App.Placement(t_pos, rot)
    obj = doc.addObject("Part::Feature", f"Thumb_Phalanx_{{idx}}")
    obj.Shape = seg
    all_objs.append(obj)
    t_pos = t_pos.add(rot.multVec(App.Vector(L, 0, 0)))

doc.recompute()
invalid = [o.Name for o in all_objs if not o.Shape.isValid()]
print(f"=== ROBOT HAND VALIDITY: {{len(all_objs)}} parts, invalid={{len(invalid)}} ===")
if invalid:
    print("INVALID:", invalid)

doc.saveAs(r"{fcstd_file}")
Part.makeCompound([o.Shape for o in all_objs]).exportStep(r"{step_file}")
print("EXPORT_OK")
"""


def main():
    out_dir = Path(__file__).parent / "cad_outputs_robot_hand"
    out_dir.mkdir(parents=True, exist_ok=True)
    script_file = out_dir / "robot_hand.py"
    fcstd_file = out_dir / "robot_hand.FCStd"
    step_file = out_dir / "robot_hand.step"

    script_file.write_text(build_robot_hand_script(fcstd_file, step_file), encoding="utf-8")
    res = subprocess.run([FREECAD_CMD, str(script_file)], capture_output=True, text=True)
    print(res.stdout)
    if res.stderr.strip():
        print("STDERR:", res.stderr.strip())
    if "EXPORT_OK" in res.stdout:
        print(f"[✓] Robot eli hazır: {fcstd_file} ve {step_file}")


if __name__ == "__main__":
    main()
