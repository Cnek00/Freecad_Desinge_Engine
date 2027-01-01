#!/usr/bin/env python3
"""Detailed Futuristic 7-DOF Humanoid Right Arm — Full Modular Build & Master Assembly.

Aesthetic inspired by sleek matte-obsidian interlocking muscular robotics:
- Matte Obsidian CF-PETG interlocking sculpted muscle armor shells (removable, non-load-bearing)
- Satin Titanium / Al6061 anatomical exposed joint spheres, condyles, radius/ulna struts & hubs
- Gunmetal C45 steel bearings, pivot drums, and torque collars

Dimensions (matching arm_spec.json):
- Shoulder center: (0, 0, 0)
- Upper arm:       300 mm (Z =    0 -> -300 mm)
- Forearm:         260 mm (Z = -300 -> -560 mm)
- Hand:            180 mm (Z = -560 -> -740 mm)

Exports:
- humanoid_right_arm/outputs/full_arm/01_shoulder_futuristic.{FCStd,step}
- humanoid_right_arm/outputs/full_arm/02_upper_arm_300mm.{FCStd,step}
- humanoid_right_arm/outputs/full_arm/03_elbow_joint.{FCStd,step}
- humanoid_right_arm/outputs/full_arm/04_forearm_260mm.{FCStd,step}
- humanoid_right_arm/outputs/full_arm/05_wrist_and_hand_180mm.{FCStd,step}
- humanoid_right_arm/outputs/full_arm/FULL_7DOF_FUTURISTIC_RIGHT_ARM.{FCStd,step,stl}
- humanoid_right_arm/outputs/full_arm/apply_colors.py
- humanoid_right_arm/outputs/full_arm/full_report.json
"""
import json
import subprocess
from pathlib import Path

FREECAD_CMD = "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd"
HERE = Path(__file__).parent
OUT_DIR = HERE / "outputs" / "full_arm"


def build_script(out_dir: Path) -> str:
    return f"""import json
import math
from pathlib import Path
import FreeCAD as App
import Part
import MeshPart

OUT = Path(r"{out_dir}")
OUT.mkdir(parents=True, exist_ok=True)

DENS = {{"CF-PETG": 1340.0, "Al6061": 2700.0, "C45": 7850.0}}
CLR = 0.2
BED = (220.0, 220.0, 250.0)

master_doc = App.newDocument("FULL_7DOF_FUTURISTIC_RIGHT_ARM")
all_records = []       # list of dicts
sub_shapes = {{}}        # sub_name -> list of (name, shape, mat, printable)


def register(sub_name, name, shape, mat, printable=True):
    sub_shapes.setdefault(sub_name, []).append((name, shape, mat, printable))
    o = master_doc.addObject("Part::Feature", name)
    o.Shape = shape
    return o


def faceted_ring(z, rx, ry, cx=0.0, cy=0.0, twist_deg=0.0, lobe_amp=0.0, lobe_n=2, n=24):
    \"\"\"Anatomik ama futuristik pahlı/kaslı kesit (loft profilleri için).\"\"\"
    tw = math.radians(twist_deg)
    pts = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        mod = 1.0 + lobe_amp * math.cos(lobe_n * a)
        lx = rx * mod * math.cos(a)
        ly = ry * mod * math.sin(a)
        wx = cx + lx * math.cos(tw) - ly * math.sin(tw)
        wy = cy + lx * math.sin(tw) + ly * math.cos(tw)
        pts.append(App.Vector(wx, wy, z))
    pts.append(pts[0])
    return Part.Wire(Part.makePolygon(pts))


def muscle_band(points, rx_list, ry_list, n=12):
    \"\"\"3B B-spline omurga boyunca sarmalanan futuristik kas/zırh şeridi (parallel-transport frame, bükülmez!).\"\"\"
    curve = Part.BSplineCurve()
    curve.interpolate(points)
    wires = []
    p0, p1 = curve.FirstParameter, curve.LastParameter
    count = len(rx_list)
    prev_tan = None
    prev_u = None
    for k in range(count):
        t = p0 + (p1 - p0) * k / (count - 1)
        pos = curve.value(t)
        raw_t = curve.tangent(t)[0]
        if raw_t.Length < 1e-6:
            raw_t = points[min(k + 1, len(points) - 1)] - points[max(k - 1, 0)]
        tan = raw_t * (1.0 / raw_t.Length)
        if prev_u is None:
            for cand in (App.Vector(1, 0, 0), App.Vector(0, 1, 0), App.Vector(0, 0, 1)):
                c = tan.cross(cand)
                if c.Length > 0.1:
                    u = c * (1.0 / c.Length)
                    break
        else:
            proj = prev_u - tan * prev_u.dot(tan)
            if proj.Length < 0.1:
                for cand in (App.Vector(1, 0, 0), App.Vector(0, 1, 0), App.Vector(0, 0, 1)):
                    c = tan.cross(cand)
                    if c.Length > 0.1:
                        u = c * (1.0 / c.Length)
                        break
            else:
                u = proj * (1.0 / proj.Length)
        vc = tan.cross(u)
        v = vc * (1.0 / vc.Length)
        prev_tan, prev_u = tan, u
        rx, ry = rx_list[k], ry_list[k]
        pts = []
        for i in range(n):
            a = 2.0 * math.pi * i / n
            sx = math.copysign(abs(math.cos(a)) ** 0.78, math.cos(a)) * rx
            sy = math.copysign(abs(math.sin(a)) ** 0.78, math.sin(a)) * ry
            pts.append(pos.add(u.multiply(sx)).add(v.multiply(sy)))
        pts.append(pts[0])
        wires.append(Part.Wire(Part.makePolygon(pts)))
    return wire_spine_loft(curve, points, rx_list, ry_list, wires)


def wire_spine_loft(curve, points, rx_list, ry_list, wires):
    try:
        return Part.makeLoft(wires, True, False)
    except Exception:
        # Smooth circular cross-section sweep fallback (always compatible in OCCT)
        spine = Part.Wire([curve.toShape()])
        p0, p1 = curve.FirstParameter, curve.LastParameter
        circs = []
        for idx in (0, len(rx_list) // 2, len(rx_list) - 1):
            t = p0 + (p1 - p0) * idx / (len(rx_list) - 1)
            r = 0.5 * (rx_list[idx] + ry_list[idx])
            circs.append(Part.Wire([Part.makeCircle(r, curve.value(t), curve.tangent(t)[0].normalize())]))
        return spine.makePipeShell(circs, True, True)


def oct_phalanx(length, w0, w1, t0, t1, crown=0.9, tip=False):
    def sec(x, w, t, bev=0.26, cr=0.0):
        hw, ht = w / 2.0, t / 2.0
        tw, bw = hw * (1.0 - bev), hw * (1.0 - bev * 0.85)
        pts = [
            App.Vector(x, -ht, -bw), App.Vector(x, -ht * 0.35, -hw),
            App.Vector(x,  ht * 0.45, -hw), App.Vector(x,  ht + cr, -tw),
            App.Vector(x,  ht + cr,  tw), App.Vector(x,  ht * 0.45,  hw),
            App.Vector(x, -ht * 0.35,  hw), App.Vector(x, -ht,  bw),
        ]
        pts.append(pts[0])
        return Part.Wire(Part.makePolygon(pts))
    if tip:
        ws = [sec(0.0, w0, t0, 0.28, crown), sec(length*0.45, w0*0.92, t0*0.90, 0.30, crown*0.8),
              sec(length*0.82, w0*0.70, t0*0.66, 0.36, crown*0.4), sec(length, w0*0.42, t0*0.40, 0.42, 0.1)]
    else:
        ws = [sec(0.0, w0, t0, 0.26, crown*0.7), sec(length*0.32, (w0*0.65+w1*0.35)*1.04, (t0*0.65+t1*0.35)*1.05, 0.22, crown),
              sec(length*0.78, (w0*0.2+w1*0.8)*1.02, (t0*0.2+t1*0.8)*1.02, 0.25, crown*0.8), sec(length, w1*0.93, t1*0.92, 0.30, crown*0.4)]
    return Part.makeLoft(ws, True, False)


# =========================================================
# 01) OMUZ ALT MONTAJI — ANATOMİK KÜRESEL GLENOİD + DELTOİD ZIRH
# =========================================================
s1 = "01_shoulder_futuristic"

# İç küresel titanyum omuz topuzu (gerçek insan omuz başı gibi!)
sh_sphere = Part.makeSphere(34.0, App.Vector(0, 0, 0))
# Kablo kanalı + J1 göbek kesiti
sh_sphere = sh_sphere.cut(Part.makeCylinder(8.0, 80.0, App.Vector(-40.0, 0, 0), App.Vector(1, 0, 0)))
sh_sphere = sh_sphere.cut(Part.makeCylinder(6.5, 50.0, App.Vector(0, 0, -40.0), App.Vector(0, 0, 1)))
# Parlak yan eklem yüzüğü
sh_collar = Part.makeCylinder(29.0, 10.0, App.Vector(-46.0, 0, 0), App.Vector(1, 0, 0)).cut(
    Part.makeCylinder(18.0, 14.0, App.Vector(-48.0, 0, 0), App.Vector(1, 0, 0))
)
register(s1, "SH_Glenoid_Sphere_Al6061", sh_sphere, "Al6061", False)
register(s1, "SH_Torso_Ring_C45", sh_collar, "C45", False)

# Katmanlı futuristik deltoid zırh kalkanı (omzu saran 3 kavisli kas paneli)
deltoid_outer = muscle_band([
    App.Vector(-22.0,   0.0,  32.0),
    App.Vector( 14.0,  -2.0,  38.0),
    App.Vector( 39.0,  -2.0,  10.0),
    App.Vector( 35.0,   0.0, -32.0),
    App.Vector( 24.0,   0.0, -68.0),
], [12.0, 17.0, 19.0, 15.0, 10.0], [8.0, 11.5, 13.0, 10.5, 7.0])
register(s1, "Armor_SH_Deltoid_Cap_CFPETG", deltoid_outer, "CF-PETG", True)

deltoid_front = muscle_band([
    App.Vector(-18.0, -30.0,  22.0),
    App.Vector(  8.0, -40.0,   4.0),
    App.Vector( 22.0, -34.0, -34.0),
    App.Vector( 18.0, -24.0, -76.0),
], [12.0, 16.0, 15.0, 10.0], [7.0, 9.0, 8.5, 6.0])
register(s1, "Armor_SH_Deltoid_Front_CFPETG", deltoid_front, "CF-PETG", True)

deltoid_back = muscle_band([
    App.Vector(-18.0,  30.0,  22.0),
    App.Vector(  8.0,  40.0,   4.0),
    App.Vector( 22.0,  34.0, -34.0),
    App.Vector( 18.0,  24.0, -76.0),
], [12.0, 16.0, 15.0, 10.0], [7.0, 9.0, 8.5, 6.0])
register(s1, "Armor_SH_Deltoid_Rear_CFPETG", deltoid_back, "CF-PETG", True)

# Üst kol bağlantı metal göbeği (4x M4 PCD 36 mm)
sh_ua_hub = Part.makeCylinder(24.0, 10.0, App.Vector(0, 0, -42.0), App.Vector(0, 0, 1)).cut(
    Part.makeCylinder(6.0, 14.0, App.Vector(0, 0, -44.0), App.Vector(0, 0, 1))
)
register(s1, "SH_UpperArm_Hub_Al6061", sh_ua_hub, "Al6061", False)


# =========================================================
# 02) ÜST KOL (300 mm: Z = -40 -> -300 mm) — 2 PARÇALI HUMERUS + BICEPS/TRICEPS ZIRHI
# =========================================================
s2 = "02_upper_arm_300mm"

# Üst yarı humerus iskeleti (Z = -40 -> -170 mm, ≤130 mm — tablaya rahat sığar!)
h_top = Part.makeLoft([
    faceted_ring( -40.0, 22.0, 20.0, 0, 0, 0, 0.08, 2),
    faceted_ring(-105.0, 17.5, 16.5, 0, 0, 12, 0.06, 2),
    faceted_ring(-170.0, 20.0, 18.0, 0, 0, 0, 0.06, 2),
], True, False).cut(Part.makeCylinder(7.0, 140.0, App.Vector(0, 0, -175.0), App.Vector(0, 0, 1)))
register(s2, "UA_Humerus_Top_Half_CFPETG", h_top, "CF-PETG", True)

# Alt yarı humerus iskeleti (Z = -170 -> -292 mm, cıvatalı ek yeri ile!)
h_bot = Part.makeLoft([
    faceted_ring(-170.0, 20.0, 18.0, 0, 0, 0, 0.06, 2),
    faceted_ring(-235.0, 18.5, 17.0, 0, 0, -8, 0.08, 2),
    faceted_ring(-292.0, 28.0, 20.0, 0, 0, 0, 0.12, 2),
], True, False).cut(Part.makeCylinder(7.0, 130.0, App.Vector(0, 0, -296.0), App.Vector(0, 0, 1)))
register(s2, "UA_Humerus_Bot_Half_CFPETG", h_bot, "CF-PETG", True)

# Orta cıvatalı bağlantı halkası (Al6061)
ua_ring = Part.makeCylinder(24.0, 14.0, App.Vector(0, 0, -177.0), App.Vector(0, 0, 1)).cut(
    Part.makeCylinder(15.0, 18.0, App.Vector(0, 0, -179.0), App.Vector(0, 0, 1))
)
register(s2, "UA_Mid_Coupler_Ring_Al6061", ua_ring, "Al6061", False)

# Futuristik kas panelleri (biceps, triceps, lateral brachial band)
biceps = muscle_band([
    App.Vector(  0.0, -20.0,  -62.0),
    App.Vector( -6.0, -34.0, -135.0),
    App.Vector( -2.0, -31.0, -205.0),
    App.Vector(  0.0, -19.0, -268.0),
], [9.0, 18.0, 16.0, 8.0], [6.0, 12.0, 11.0, 6.0])
register(s2, "Armor_UA_Biceps_Long_CFPETG", biceps, "CF-PETG", True)

triceps_lat = muscle_band([
    App.Vector( 16.0,  16.0,  -68.0),
    App.Vector( 24.0,  26.0, -145.0),
    App.Vector( 16.0,  24.0, -225.0),
    App.Vector(  8.0,  18.0, -278.0),
], [9.0, 15.0, 13.0, 7.0], [6.0, 11.0, 10.0, 5.5])
register(s2, "Armor_UA_Triceps_Lateral_CFPETG", triceps_lat, "CF-PETG", True)

triceps_med = muscle_band([
    App.Vector(-16.0,  16.0,  -72.0),
    App.Vector(-22.0,  25.0, -150.0),
    App.Vector(-14.0,  22.0, -230.0),
    App.Vector( -6.0,  16.0, -278.0),
], [8.5, 14.0, 12.5, 6.5], [5.5, 10.0, 9.0, 5.0])
register(s2, "Armor_UA_Triceps_Medial_CFPETG", triceps_med, "CF-PETG", True)

# Çapraz saran dış futuristik zırh bandı (görseldeki sarmal kas estetiği!)
ua_spiral = muscle_band([
    App.Vector( 24.0,   4.0,  -95.0),
    App.Vector( 14.0, -24.0, -150.0),
    App.Vector(-18.0, -18.0, -210.0),
    App.Vector(-22.0,  10.0, -258.0),
], [7.0, 10.5, 10.0, 7.0], [4.5, 6.0, 6.0, 4.5])
register(s2, "Armor_UA_Spiral_Band_CFPETG", ua_spiral, "CF-PETG", True)


# =========================================================
# 03) DİRSEK EKLEMİ (Z = -300 mm, 0–135° fleksiyon) — ANATOMİK KONDİL + TROKLEA
# =========================================================
s3 = "03_elbow_joint"

# Çift başlı titanyum dirsek tamburu (gerçek humerus kondili silüeti!)
condyle_c = Part.makeCylinder(20.0, 38.0, App.Vector(-19.0, 0, -300.0), App.Vector(1, 0, 0))
condyle_l = Part.makeSphere(21.5, App.Vector(-20.0, 0, -300.0))
condyle_r = Part.makeSphere(21.5, App.Vector( 20.0, 0, -300.0))
elbow_drum = condyle_c.fuse(condyle_l).fuse(condyle_r).cut(
    Part.makeCylinder(8.0, 90.0, App.Vector(-45.0, 0, -300.0), App.Vector(1, 0, 0))
).removeSplitter()
register(s3, "EL_Condyle_Drum_Al6061", elbow_drum, "Al6061", False)

# Çelik rulman/pim kapağı
el_pin = Part.makeCylinder(7.8, 56.0, App.Vector(-28.0, 0, -300.0), App.Vector(1, 0, 0)).cut(
    Part.makeCylinder(4.0, 60.0, App.Vector(-30.0, 0, -300.0), App.Vector(1, 0, 0))
)
register(s3, "EL_Pivot_Shaft_C45", el_pin, "C45", False)

# Arka olecranon (dirsek ucu) zırh kapağı
olecranon = muscle_band([
    App.Vector(0.0, 22.0, -278.0),
    App.Vector(0.0, 31.0, -300.0),
    App.Vector(0.0, 24.0, -326.0),
], [14.0, 18.0, 12.0], [7.0, 10.0, 7.0])
register(s3, "Armor_EL_Olecranon_Cap_CFPETG", olecranon, "CF-PETG", True)


# =========================================================
# 04) ÖN KOL (260 mm: Z = -300 -> -560 mm) — ÇİFT KEMİK + 6 SERVO YUVASI + ÇAPRAZ KASLAR
# =========================================================
s4 = "04_forearm_260mm"

# Radius & Ulna (çift kemik futuristik ön kol iskeleti — Al6061!)
radius = muscle_band([
    App.Vector(-14.0, -3.0, -310.0),
    App.Vector(-16.0, -6.0, -430.0),
    App.Vector(-11.0, -2.0, -548.0),
], [6.5, 5.5, 5.0], [6.5, 5.5, 5.0])
ulna = muscle_band([
    App.Vector( 14.0,  3.0, -310.0),
    App.Vector( 15.0,  5.0, -430.0),
    App.Vector( 10.0,  2.0, -548.0),
], [7.0, 5.5, 5.0], [7.0, 5.5, 5.0])
register(s4, "FA_Radius_Bone_Al6061", radius, "Al6061", False)
register(s4, "FA_Ulna_Bone_Al6061", ulna, "Al6061", False)

# Dirseğe yakın 6'lı el servo bloğu (tendon tahrikli 6 servo yuvası!)
servo_bay = Part.makeBox(42.0, 28.0, 76.0, App.Vector(-21.0, -14.0, -408.0))
for row in range(3):
    for col in range(2):
        sx = -15.5 + col * 18.0
        sz = -402.0 + row * 22.0
        servo_bay = servo_bay.cut(Part.makeBox(13.0, 32.0, 18.0, App.Vector(sx, -16.0, sz)))
register(s4, "FA_6Servo_Bay_CFPETG", servo_bay.removeSplitter(), "CF-PETG", True)

# Pronasyon / Supinasyon rulman halkası (-80° / +80°)
pron_ring = Part.makeCylinder(22.0, 12.0, App.Vector(0, 0, -536.0), App.Vector(0, 0, 1)).cut(
    Part.makeCylinder(14.0, 16.0, App.Vector(0, 0, -538.0), App.Vector(0, 0, 1))
)
register(s4, "FA_Pronation_Bearing_C45", pron_ring, "C45", False)

# Çapraz sarmalanan futuristik ön kol kas zırhları (görseldeki imza silüet!)
fa_m1 = muscle_band([
    App.Vector(-22.0, -12.0, -320.0),
    App.Vector( -6.0, -24.0, -405.0),
    App.Vector( 16.0, -16.0, -480.0),
    App.Vector( 12.0,  -8.0, -540.0),
], [10.0, 15.0, 11.0, 6.5], [6.0, 9.0, 6.5, 4.5])
register(s4, "Armor_FA_Flexor_Cross_A_CFPETG", fa_m1, "CF-PETG", True)

fa_m2 = muscle_band([
    App.Vector( 22.0, -12.0, -320.0),
    App.Vector(  8.0, -24.0, -405.0),
    App.Vector(-16.0, -16.0, -480.0),
    App.Vector(-12.0,  -8.0, -540.0),
], [10.0, 15.0, 11.0, 6.5], [6.0, 9.0, 6.5, 4.5])
register(s4, "Armor_FA_Flexor_Cross_B_CFPETG", fa_m2, "CF-PETG", True)

fa_ext1 = muscle_band([
    App.Vector( 18.0,  14.0, -318.0),
    App.Vector(  0.0,  26.0, -400.0),
    App.Vector(-16.0,  17.0, -485.0),
    App.Vector(-10.0,  10.0, -540.0),
], [10.0, 16.0, 11.0, 6.5], [6.0, 9.5, 7.0, 4.5])
register(s4, "Armor_FA_Extensor_Cross_A_CFPETG", fa_ext1, "CF-PETG", True)

fa_ext2 = muscle_band([
    App.Vector(-18.0,  14.0, -318.0),
    App.Vector(  0.0,  26.0, -400.0),
    App.Vector( 16.0,  17.0, -485.0),
    App.Vector( 10.0,  10.0, -540.0),
], [10.0, 16.0, 11.0, 6.5], [6.0, 9.5, 7.0, 4.5])
register(s4, "Armor_FA_Extensor_Cross_B_CFPETG", fa_ext2, "CF-PETG", True)


# =========================================================
# 05) BİLEK (2 DOF) VE 5 PARMAKLI BİYONİK SAĞ EL (180 mm: Z = -560 -> -740 mm)
# =========================================================
s5 = "05_wrist_and_hand_180mm"

# Küresel titanyum bilek eklemi (fleksiyon -60/+60°, sapma -20/+30°)
wrist_ball = Part.makeSphere(15.5, App.Vector(0, 0, -560.0))
register(s5, "WR_Gimbal_Ball_Al6061", wrist_ball, "Al6061", False)

# Avuç içi (heykelsi koyu antrasit kalkan, Z = -572 -> -652 mm)
palm = Part.makeLoft([
    faceted_ring(-572.0, 22.0, 12.0, 0, 0, 0, 0.08, 2),
    faceted_ring(-606.0, 36.0, 13.5, 0, 0, 0, 0.08, 2),
    faceted_ring(-648.0, 39.0, 11.5, 0, 0, 0, 0.06, 2),
], True, False)
register(s5, "Armor_HD_Palm_Shell_CFPETG", palm, "CF-PETG", True)

# 4 parmak (geniş futuristik yelpaze açılımı, Z aşağıya doğru -Z yönünde)
fingers = [
    ("Index",  App.Vector(-27.0, 0.0, -648.0), -11.0, [34.0, 23.0, 21.0], 13.5, 11.5, [6.0, 10.0, 12.0]),
    ("Middle", App.Vector( -9.0, 0.5, -652.0),  -1.5, [39.0, 26.0, 23.0], 14.2, 12.0, [5.0,  8.0, 10.0]),
    ("Ring",   App.Vector(  9.0, 0.0, -649.0),   7.5, [35.0, 23.5, 21.0], 13.4, 11.4, [6.0, 10.0, 12.0]),
    ("Pinky",  App.Vector( 26.5,-0.5, -641.0),  19.0, [27.0, 18.5, 17.5], 11.8, 10.0, [8.0, 12.0, 14.0]),
]

for fname, pos, yaw_deg, lens, w0, t0, curls in fingers:
    rot_down = App.Rotation(App.Vector(0, 1, 0), 90.0)   # lokal +X -> -Z
    rot_yaw = App.Rotation(App.Vector(0, 1, 0), yaw_deg)
    cur = pos
    cum = 0.0
    for idx, (L, cd) in enumerate(zip(lens, curls), 1):
        cum += cd
        rot = rot_yaw.multiply(App.Rotation(App.Vector(1, 0, 0), -cum)).multiply(rot_down)
        sw = w0 * (0.90 ** (idx - 1))
        st = t0 * (0.90 ** (idx - 1))
        # Titanyum eklem tamburu
        jr = st * 0.48
        drum = Part.makeCylinder(jr, sw + 0.8, App.Vector(0, 0, -(sw + 0.8) / 2.0), App.Vector(0, 0, 1))
        drum.Placement = App.Placement(cur, rot)
        register(s5, f"HD_{{fname}}_Joint_{{idx}}_Al6061", drum, "Al6061", False)
        # Siyah fasetli falanks zırhı
        gap = jr * 0.65
        seg = oct_phalanx(L - gap * 1.25, sw, sw * 0.90, st, st * 0.90, crown=0.9, tip=(idx == 3))
        seg.Placement = App.Placement(cur.add(rot.multVec(App.Vector(gap, 0, 0))), rot)
        register(s5, f"Armor_HD_{{fname}}_P{{idx}}_CFPETG", seg, "CF-PETG", True)
        cur = cur.add(rot.multVec(App.Vector(L, 0, 0)))

# Sağ el karşıya bakan başparmak (CMC + 2 falanks, sol iç taraftan -X öne -Y!)
t_base = App.Vector(-30.0, -4.0, -604.0)
t_rot_s = App.Rotation(App.Vector(0, 1, 0), 124.0).multiply(App.Rotation(App.Vector(1, 0, 0), -20.0))
t_thenar = oct_phalanx(32.0, 20.0, 16.0, 15.0, 13.0, crown=1.1, tip=False)
t_thenar.Placement = App.Placement(t_base, t_rot_s)
register(s5, "Armor_HD_Thumb_Thenar_CFPETG", t_thenar, "CF-PETG", True)

t_cur = t_base.add(t_rot_s.multVec(App.Vector(30.0, 0, 0)))
t_rot0 = App.Rotation(App.Vector(0, 1, 0), 110.0).multiply(App.Rotation(App.Vector(1, 0, 0), -18.0))
for idx, (L, sw, st) in enumerate([(26.0, 15.0, 13.0), (22.0, 13.5, 11.5)], 1):
    jr = st * 0.48
    drum = Part.makeCylinder(jr, sw + 0.8, App.Vector(0, 0, -(sw + 0.8) / 2.0), App.Vector(0, 0, 1))
    drum.Placement = App.Placement(t_cur, t_rot0)
    register(s5, f"HD_Thumb_Joint_{{idx}}_Al6061", drum, "Al6061", False)
    seg = oct_phalanx(L - jr * 0.9, sw, sw * 0.88, st, st * 0.88, crown=0.9, tip=(idx == 2))
    seg.Placement = App.Placement(t_cur.add(t_rot0.multVec(App.Vector(jr * 0.65, 0, 0))), t_rot0)
    register(s5, f"Armor_HD_Thumb_P{{idx}}_CFPETG", seg, "CF-PETG", True)
    t_cur = t_cur.add(t_rot0.multVec(App.Vector(L, 0, 0)))


# =========================================================
# HER ALT MONTAJI AYRI + TÜMÜNÜ MASTER MONTAJ OLARAK KAYDET
# =========================================================
master_doc.recompute()

summary = {{"sub_assemblies": {{}}, "total_parts": 0, "invalid_count": 0, "total_mass_kg": 0.0, "mass_by_material_kg": {{"CF-PETG": 0.0, "Al6061": 0.0, "C45": 0.0}}}}
for sname, items in sub_shapes.items():
    sd = App.newDocument(sname)
    s_mass = 0.0
    s_invalid = 0
    s_bed_fail = 0
    for nm, sh, mat, printable in items:
        o = sd.addObject("Part::Feature", nm)
        o.Shape = sh
        ok = bool(sh.isValid())
        m_kg = (sh.Volume * 1e-9) * DENS[mat]
        s_mass += m_kg
        summary["mass_by_material_kg"][mat] += m_kg
        if not ok:
            s_invalid += 1
        bb = sh.BoundBox
        if printable and (bb.XLength > BED[0] or bb.YLength > BED[1] or bb.ZLength > BED[2]):
            s_bed_fail += 1
    sd.recompute()
    sd.saveAs(str(OUT / f"{{sname}}.FCStd"))
    Part.makeCompound([x[1] for x in items]).exportStep(str(OUT / f"{{sname}}.step"))
    App.closeDocument(sd.Name)

    summary["sub_assemblies"][sname] = {{
        "parts": len(items),
        "invalid": s_invalid,
        "bed_overflow": s_bed_fail,
        "mass_kg": round(s_mass, 3),
    }}
    summary["total_parts"] += len(items)
    summary["invalid_count"] += s_invalid
    summary["total_mass_kg"] += s_mass
    print(f"  {{sname:26s}}: {{len(items):2d}} parts | invalid={{s_invalid}} | bed_overflow={{s_bed_fail}} | mass={{s_mass:.3f}} kg")

summary["total_mass_kg"] = round(summary["total_mass_kg"], 3)
summary["mass_by_material_kg"] = {{k: round(v, 3) for k, v in summary["mass_by_material_kg"].items()}}
(OUT / "full_report.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

# Master full arm FCStd + STEP + STL
master_fcstd = OUT / "FULL_7DOF_FUTURISTIC_RIGHT_ARM.FCStd"
master_step = OUT / "FULL_7DOF_FUTURISTIC_RIGHT_ARM.step"
master_stl = OUT / "FULL_7DOF_FUTURISTIC_RIGHT_ARM.stl"
master_doc.saveAs(str(master_fcstd))
all_comp = Part.makeCompound([x[1] for items in sub_shapes.values() for x in items])
all_comp.exportStep(str(master_step))
mesh = MeshPart.meshFromShape(Shape=all_comp, LinearDeflection=0.35, AngularDeflection=0.45, Relative=False)
mesh.write(str(master_stl))

print(f"TOTAL: {{summary['total_parts']}} parts | invalid={{summary['invalid_count']}} | mass={{summary['total_mass_kg']}} kg")
print("BY MATERIAL:", summary["mass_by_material_kg"])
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
        if o.Name.endswith("_Al6061"):
            vo.ShapeColor = (0.72, 0.75, 0.80)   # Fırçalanmış titanyum / Al6061
        elif o.Name.endswith("_C45"):
            vo.ShapeColor = (0.34, 0.36, 0.40)   # Koyu gunmetal C45 çelik
        else:
            vo.ShapeColor = (0.11, 0.12, 0.14)   # Mat obsidyen siyah CF-PETG kas zırhları
        vo.LineColor = (0.04, 0.04, 0.05)
        vo.DisplayMode = "Shaded"
    doc.ActiveView.viewFront()
    doc.ActiveView.fitAll()
    print("[✓] Futuristik mat obsidyen + titanyum renkler uygulandı!")
''',
        encoding="utf-8",
    )


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    script_file = OUT_DIR / "build_full_arm.py"
    color_macro = OUT_DIR / "apply_colors.py"
    script_file.write_text(build_script(OUT_DIR), encoding="utf-8")
    write_color_macro(color_macro)

    res = subprocess.run([FREECAD_CMD, str(script_file)], capture_output=True, text=True)
    print(res.stdout)
    if res.stderr.strip():
        print("STDERR:", res.stderr.strip())


if __name__ == "__main__":
    main()
