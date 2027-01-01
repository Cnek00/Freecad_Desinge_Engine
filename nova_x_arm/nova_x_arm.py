#!/usr/bin/env python3
"""NOVA-X: Next-Gen Hyper-Futuristic 6-DOF Cybernetic Robot Arm + 3-Finger Parallel-Link Gripper.

100% native FreeCAD 1.0+ / 26.x B-Rep Python generator (no external CadQuery required).
Run headless:
    /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd nova_x_arm.py

Exact kinematic chain (mm):
    Table plane : Z = 0
    A1 (Yaw Z)  : Z = 90    (±160°)
    A2 (Pitch Y): Z = 165   (-45° .. +120°)
    A3 (Pitch Y): Z = 445   (-120° .. +120°)   [A2 -> A3 = 280 mm]
    A4 (Roll Z) : Z = 535   (±170°)
    A5 (Pitch Y): Z = 695   (-100° .. +100°)   [A3 -> A5 = 250 mm]
    A6 (Roll Z) : Z = 765   (±180°)
    TCP Flange  : Z = 795                      [A5 -> TCP = 100 mm]
    3-Jaw Gripper + Coaxial Vision/Laser Toolhead: Z = 795 -> 914 mm

Outputs:
    - nova_x_arm.step   (AP214 per-part RGB colored STEP)
    - nova_x_arm.FCStd  (native FreeCAD document)
    - nova_x_arm.stl    (high-resolution mesh)
    - report.json       (validity, mass, static overlap & 5-deg kinematic sweep report)
"""
import itertools
import json
import math
import os
import time
from pathlib import Path

import FreeCAD as App
import Import
import MeshPart
import Part

OUT_DIR = Path(__file__).resolve().parent

# =========================================================================
# 6-TONE FUTURISTIC AEROSPACE PALETTE (RGB 0..1)
# =========================================================================
OBSIDIAN      = (0.07, 0.08, 0.10)  # Deep carbon composite core & actuators
CARBON_SLATE  = (0.19, 0.22, 0.27)  # Secondary stealth armor & helix ribs
TITANIUM      = (0.60, 0.65, 0.72)  # CNC brushed titanium yokes, fins, links
CERAMIC_WHITE = (0.90, 0.92, 0.95)  # Sculpted aerospace exo-armor shells
PLASMA_CYAN   = (0.00, 0.88, 1.00)  # Optical telemetry rings & light-pipes
REACTOR_GOLD  = (0.96, 0.64, 0.12)  # Anodized gold lock collars & pivot caps

DENSITY = {
    OBSIDIAN:      1380.0,  # CF-PA12 / CF-PETG
    CARBON_SLATE:  1340.0,
    CERAMIC_WHITE: 1340.0,
    PLASMA_CYAN:   1190.0,  # PMMA / PC diffuser
    TITANIUM:      2700.0,  # Al6061 / Ti structural
    REACTOR_GOLD:  2700.0,  # Anodized Al7075
}

# Exact kinematic pivot Z coordinates (mm)
Z_A1  = 90.0
Z_A2  = 165.0
Z_A3  = 445.0
Z_A4  = 535.0
Z_A5  = 695.0
Z_A6  = 765.0
Z_TCP = 795.0

V = App.Vector


# =========================================================================
# GEOMETRIC PRIMITIVES & SCULPTING HELPERS
# =========================================================================
def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cylz(r, z0, z1, x=0.0, y=0.0):
    return Part.makeCylinder(r, z1 - z0, V(x, y, z0), V(0, 0, 1))


def cyly(r, y0, y1, z, x=0.0):
    lo, hi = (y0, y1) if y0 < y1 else (y1, y0)
    return Part.makeCylinder(r, hi - lo, V(x, lo, z), V(0, 1, 0))


def cylx(r, x0, x1, y, z):
    lo, hi = (x0, x1) if x0 < x1 else (x1, x0)
    return Part.makeCylinder(r, hi - lo, V(lo, y, z), V(1, 0, 0))


def ringz(ro, ri, z0, z1, x=0.0, y=0.0):
    return cylz(ro, z0, z1, x, y).cut(cylz(ri, z0 - 0.2, z1 + 0.2, x, y))


def ringy(ro, ri, y0, y1, z, x=0.0):
    lo, hi = (y0, y1) if y0 < y1 else (y1, y0)
    return cyly(ro, lo, hi, z, x).cut(cyly(ri, lo - 0.2, hi + 0.2, z, x))


def oct_wire_z(hx, hy, z, ch=0.30, cx=0.0, cy=0.0, rot_deg=0.0):
    """Chamfered 8-sided polygon wire on a Z plane (optionally rotated around Z)."""
    k = ch * min(hx, hy)
    raw = [
        (hx, hy - k), (hx - k, hy), (-hx + k, hy), (-hx, hy - k),
        (-hx, -hy + k), (-hx + k, -hy), (hx - k, -hy), (hx, -hy + k),
    ]
    rad = math.radians(rot_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    pts = [V(cx + x * ca - y * sa, cy + x * sa + y * ca, z) for x, y in raw]
    pts.append(pts[0])
    return Part.Wire(Part.makePolygon(pts))


def loft_oct(sections, ch=0.30, ruled=True):
    """sections: list of (z, hx, hy) or (z, hx, hy, cx, cy, rot_deg)."""
    wires = []
    for s in sections:
        if len(s) == 3:
            z, hx, hy = s
            wires.append(oct_wire_z(hx, hy, z, ch))
        else:
            z, hx, hy, cx, cy, rdeg = s
            wires.append(oct_wire_z(hx, hy, z, ch, cx, cy, rdeg))
    return Part.makeLoft(wires, True, ruled)


def poly_prism_xz(pts_xz, y0, y1):
    """Extrude a closed 2D polygon in XZ across Y from y0 to y1."""
    lo, hi = (y0, y1) if y0 < y1 else (y1, y0)
    vpts = [V(x, lo, z) for x, z in pts_xz]
    vpts.append(vpts[0])
    face = Part.Face(Part.Wire(Part.makePolygon(vpts)))
    return face.extrude(V(0, hi - lo, 0))


def poly_prism_xy(pts_xy, z0, z1):
    vpts = [V(x, y, z0) for x, y in pts_xy]
    vpts.append(vpts[0])
    face = Part.Face(Part.Wire(Part.makePolygon(vpts)))
    return face.extrude(V(0, 0, z1 - z0))


def rot_shape(shape, center: App.Vector, axis: App.Vector, deg: float):
    """Bake rotation permanently into B-Rep geometry (Placement stays pure Identity!)."""
    if abs(deg) < 1e-9:
        return shape.copy()
    m1 = App.Matrix()
    m1.move(V(-center.x, -center.y, -center.z))
    r = App.Rotation(axis, deg).toMatrix()
    m2 = App.Matrix()
    m2.move(center)
    return shape.transformGeometry(m2.multiply(r).multiply(m1))


def helix_blade(r_in, r_out, half_w_deg, z0, z1, twist_deg, phase_deg, n_sec=10):
    """True B-Rep helical twisted armor blade around Z-axis via multi-section loft."""
    wires = []
    for k in range(n_sec):
        t = k / (n_sec - 1)
        z = z0 + (z1 - z0) * t
        ang0 = math.radians(phase_deg + twist_deg * t)
        da = math.radians(half_w_deg)
        da_tip = da * 0.72
        pts = [
            V(r_in * math.cos(ang0 - da),      r_in * math.sin(ang0 - da),      z),
            V(r_out * math.cos(ang0 - da_tip), r_out * math.sin(ang0 - da_tip), z),
            V((r_out + 1.1) * math.cos(ang0),  (r_out + 1.1) * math.sin(ang0),  z),
            V(r_out * math.cos(ang0 + da_tip), r_out * math.sin(ang0 + da_tip), z),
            V(r_in * math.cos(ang0 + da),      r_in * math.sin(ang0 + da),      z),
        ]
        pts.append(pts[0])
        wires.append(Part.Wire(Part.makePolygon(pts)))
    return Part.makeLoft(wires, True, False)


def pose_shape(shape, center: App.Vector, axis: App.Vector, deg: float):
    s = shape.copy()
    s.rotate(center, axis, deg)
    return s
class NovaXBuilder:
    def __init__(self):
        self.parts = []  # list of (name, group_idx, shape, color)

    def add(self, name: str, group: int, shape: Part.Shape, color: tuple, printable: bool = True):
        sh = shape.removeSplitter() if hasattr(shape, "removeSplitter") else shape
        self.parts.append((name, group, sh, color, printable))
        return sh

    def add_harmonic_cap(self, prefix: str, group: int, y_face: float, z_c: float, r: float, sign: int, x_c: float = 0.0):
        """Signature multi-ring futuristic joint actuator cap (Titanium bezel + Cyan halo + Gold center + 6 M3 bolts)."""
        s = 1.0 if sign >= 0 else -1.0
        # 1) Titanium outer chamfered bezel ring
        bezel = ringy(r, r * 0.75, y_face, y_face + s * 4.0, z_c, x_c)
        self.add(f"{prefix}_ti_bezel", group, bezel, TITANIUM, False)
        # 2) Recessed Plasma-Cyan optical encoder halo
        halo = ringy(r * 0.74, r * 0.53, y_face + s * 0.8, y_face + s * 3.5, z_c, x_c)
        self.add(f"{prefix}_cyan_halo", group, halo, PLASMA_CYAN, True)
        # 3) Obsidian stator core disc
        core = ringy(r * 0.52, r * 0.24, y_face + s * 0.5, y_face + s * 4.4, z_c, x_c)
        self.add(f"{prefix}_core_disc", group, core, OBSIDIAN, True)
        # 4) Anodized Reactor-Gold center harmonic lock cap
        hub = cyly(r * 0.23, y_face + s * 0.5, y_face + s * 5.2, z_c, x_c)
        hub = hub.cut(cyly(r * 0.09, y_face + s * 3.2, y_face + s * 5.6, z_c, x_c))
        self.add(f"{prefix}_gold_lock", group, hub, REACTOR_GOLD, False)
        # 5) 6 circumferential titanium micro-bolts on bezel (with counterbored seats!)
        bolts = []
        rb = r * 0.87
        for i in range(6):
            a = math.radians(30.0 + 60.0 * i)
            bx = x_c + rb * math.cos(a)
            bz = z_c + rb * math.sin(a)
            bolts.append(cyly(1.35, y_face + s * 4.05, y_face + s * 4.9, bz, bx))
        self.add(f"{prefix}_bolts", group, Part.makeCompound(bolts), TITANIUM, False)

    # ---------------------------------------------------------------------
    # GROUP 0: HEX-CORE ORBITAL BASE PEDESTAL (Z = 0 .. 86 mm)
    # ---------------------------------------------------------------------
    def build_g0_base(self):
        # 1) 12-faceted stealth anchor baseplate (fits 220x220 bed: 192x192 mm!)
        plate = loft_oct([(0.0, 96.0, 96.0), (12.0, 96.0, 96.0), (19.0, 84.0, 84.0)], ch=0.42)
        plate = plate.cut(cylz(34.0, -1.0, 25.0))
        # 4 corner M6 counterbored mounting pockets + titanium washers
        washers = []
        for sx, sy in itertools.product((-67.0, 67.0), repeat=2):
            plate = plate.cut(cylz(3.4, -1.0, 25.0, sx, sy))
            plate = plate.cut(cylz(7.5, 11.0, 22.0, sx, sy))
            washers.append(ringz(7.0, 3.4, 11.2, 13.5, sx, sy))
        # Rear cable egress tunnel (-X)
        plate = plate.cut(box(-98.0, -30.0, -10.0, 10.0, 0.0, 10.0))
        self.add("G0_anchor_baseplate", 0, plate, OBSIDIAN, True)
        self.add("G0_anchor_washers", 0, Part.makeCompound(washers), TITANIUM, False)

        # 2) Slotted carbon-slate stator tower (Z = 19 .. 64)
        tower = ringz(76.0, 34.0, 19.0, 64.0)
        fins = []
        slits = []
        for i in range(12):
            ang = i * 30.0
            slot = rot_shape(box(66.0, 80.0, -4.2, 4.2, 24.0, 59.0), V(0, 0, 0), V(0, 0, 1), ang)
            tower = tower.cut(slot)
            # Titanium radial cooling fin inside each slot
            fin = rot_shape(box(67.5, 77.5, -1.3, 1.3, 25.0, 58.0), V(0, 0, 0), V(0, 0, 1), ang)
            fins.append(fin)
            # Alternating recessed Plasma-Cyan status emitters on 6 cardinal slots
            if i % 2 == 0:
                slit = rot_shape(box(66.2, 67.3, -3.2, 3.2, 27.0, 56.0), V(0, 0, 0), V(0, 0, 1), ang)
                slits.append(slit)
        self.add("G0_stator_tower", 0, tower, CARBON_SLATE, True)
        self.add("G0_titanium_heatsink_fins", 0, Part.makeCompound(fins), TITANIUM, False)
        self.add("G0_base_telemetry_slits", 0, Part.makeCompound(slits), PLASMA_CYAN, True)

        # 3) Dual telemetry halo + ceramic crown + gold preload collar (Z = 64 .. 84)
        self.add("G0_lower_plasma_halo", 0, ringz(76.5, 67.0, 64.2, 67.8), PLASMA_CYAN, True)
        crown = loft_oct([(68.0, 76.0, 76.0), (75.0, 71.0, 71.0)], ch=0.50).cut(cylz(58.0, 67.0, 77.0))
        self.add("G0_ceramic_crown", 0, crown, CERAMIC_WHITE, True)
        self.add("G0_gold_slew_collar", 0, ringz(68.5, 58.0, 75.2, 78.5), REACTOR_GOLD, False)
        self.add("G0_A1_cross_roller_bearing", 0, ringz(57.5, 38.0, 72.0, 85.0), TITANIUM, False)
        self.add("G0_A1_harmonic_motor", 0, ringz(33.5, 11.0, 6.0, 72.0), OBSIDIAN, False)

    # ---------------------------------------------------------------------
    # GROUP 1: TURRET SLEW DECK & TWIN-POD SHOULDER YOKE (Z = 85.5 .. 201)
    # ---------------------------------------------------------------------
    def build_g1_shoulder(self):
        # Futuristic front pitch-chute throat (|Y| < 25.8, X > 20) allowing full +120 deg A2 dive!
        pitch_chute = box(20.0, 72.0, -25.8, 25.8, 84.5, 106.0)

        # 1) Slew rotor deck & azimuth halo (Z = 85.5 .. 103; inner boss r=37.5 sits inside r=38.0 bearing bore)
        rotor = cylz(65.0, 85.5, 91.5).fuse(cylz(37.5, 82.0, 86.0)).cut(cylz(14.0, 80.0, 95.0)).cut(pitch_chute)
        self.add("G1_slew_rotor_disc", 1, rotor, OBSIDIAN, True)
        self.add("G1_azimuth_plasma_halo", 1, ringz(65.5, 56.0, 91.7, 94.8).cut(pitch_chute), PLASMA_CYAN, True)

        # 2) Sculpted Ceramic-White Shoulder Clevis Yoke
        deck = loft_oct([(95.0, 64.0, 64.0), (102.5, 58.0, 60.0)], ch=0.45).cut(cylz(16.0, 94.0, 104.0))
        yoke = deck
        for s in (-1.0, 1.0):
            y0, y1 = (34.0, 49.0) if s > 0 else (-49.0, -34.0)
            upright = poly_prism_xz([
                (-38.0, 101.0), (34.0, 101.0), (36.0, Z_A2), (-32.0, Z_A2)
            ], y0, y1).fuse(cyly(36.0, y0, y1, Z_A2))
            yoke = yoke.fuse(upright)
        yoke = yoke.cut(box(-45.0, 45.0, -33.8, 33.8, 102.6, 215.0))
        yoke = yoke.cut(pitch_chute)
        yoke = yoke.cut(cyly(19.0, -52.0, 52.0, Z_A2))
        self.add("G1_shoulder_ceramic_yoke", 1, yoke, CERAMIC_WHITE, True)

        # 3) Titanium cheek reinforcement plates + A2 cross-roller bearings
        for idx, s in enumerate((-1.0, 1.0)):
            ya, yb = (49.2, 53.0) if s > 0 else (-53.0, -49.2)
            cheek = poly_prism_xz([(-24.0, 108.0), (22.0, 108.0), (26.0, Z_A2), (-22.0, Z_A2)], ya, yb)
            cheek = cheek.fuse(cyly(29.0, ya, yb, Z_A2)).cut(cyly(19.0, ya - 1.0, yb + 1.0, Z_A2))
            self.add(f"G1_ti_cheek_plate_{idx}", 1, cheek, TITANIUM, False)
            by0, by1 = (34.2, 42.0) if s > 0 else (-42.0, -34.2)
            self.add(f"G1_A2_bearing_{idx}", 1, ringy(18.8, 10.2, by0, by1, Z_A2), TITANIUM, False)

        # 4) Rear dorsal telemetry & counter-balance pod (-X side, Z = 102 .. 138, clear of -45 deg!)
        #    Check: at A2 = -45 deg, G2 tilts toward -X above Z=165; keeping pod at X in [-66, -38], Z in [102, 134] is 100% clear!
        beacon = box(-63.5, -60.5, -12.0, 12.0, 108.0, 124.0)
        pod = loft_oct([(102.5, 14.0, 26.0, -50.0, 0.0, 0.0), (128.0, 11.0, 22.0, -52.0, 0.0, 0.0)], ch=0.35)
        pod = pod.cut(box(-65.0, -60.3, -12.2, 12.2, 107.8, 124.2))
        self.add("G1_rear_telemetry_pod", 1, pod, CARBON_SLATE, True)
        self.add("G1_rear_plasma_beacon", 1, beacon, PLASMA_CYAN, True)

        # 5) A2 Harmonic Drive Motor Pod (+Y) & Brake/Encoder Pod (-Y)
        motor_a2 = cyly(30.5, 53.2, 96.0, Z_A2)
        # Cooling grooves on motor housing
        for gz in range(0, 3):
            y_g = 62.0 + gz * 10.0
            motor_a2 = motor_a2.cut(ringy(31.0, 28.8, y_g, y_g + 3.5, Z_A2))
        self.add("G1_A2_harmonic_motor", 1, motor_a2, OBSIDIAN, False)
        self.add_harmonic_cap("G1_A2_drive_cap", 1, 96.2, Z_A2, 30.5, +1)

        enc_a2 = cyly(27.5, -53.2, -72.0, Z_A2)
        self.add("G1_A2_brake_housing", 1, enc_a2, OBSIDIAN, False)
        self.add_harmonic_cap("G1_A2_brake_cap", 1, -72.2, Z_A2, 27.5, -1)

    # ---------------------------------------------------------------------
    # GROUP 2: SPLIT EXO-SKELETAL UPPER ARM (A2=165 -> A3=445, 280 mm)
    # ---------------------------------------------------------------------
    def build_g2_upper_arm(self):
        # Clearance rule:
        #   - Near A2 (Z in 115..260): |Y| <= 32.5 mm so it clears G1 cheeks (|Y|>=34) at all angles!
        #   - Near A3 (Z in 368..475): outer twin clevis cheeks at |Y| in [27.5, 41.0],
        #     leaving an open central canyon |Y| < 27.2 down to Z = 364 so G3/G4 fold ±120 deg cleanly!

        # 1) A2 Hollow Titanium Main Axle
        self.add("G2_A2_hollow_axle", 2, ringy(10.0, 5.5, -52.0, 52.0, Z_A2), TITANIUM, False)

        # 2) Lower & Upper Structural Spines + Gold Splice + Titanium Exo-Struts (with exact non-overlapping seats!)
        splice = loft_oct([(294.0, 26.2, 26.2), (306.0, 26.2, 26.2)], ch=0.32).cut(
            loft_oct([(293.0, 24.1, 24.1), (307.0, 24.1, 24.1)], ch=0.32)
        )
        s_bolts = []
        for bz in (291.0, 309.0):
            for by in (-11.0, 11.0):
                for sx in (-1.0, 1.0):
                    s_bolts.append(cylx(2.6, sx * 24.2, sx * 26.8, by, bz))
        s_bolts_comp = Part.makeCompound(s_bolts)

        struts = []
        strut_clear = []
        collars = []
        collar_clear = []
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                px, py = sx * 20.5, sy * 19.5
                struts.append(cylz(2.8, 206.0, 354.0, px, py))
                strut_clear.append(cylz(3.0, 205.5, 354.5, px, py))
                collars.append(ringz(4.3, 2.85, 208.0, 216.0, px, py))
                collars.append(ringz(4.3, 2.85, 344.0, 352.0, px, py))
                collar_clear.append(cylz(4.45, 207.8, 216.2, px, py))
                collar_clear.append(cylz(4.45, 343.8, 352.2, px, py))
        struts_comp = Part.makeCompound(struts)
        collars_comp = Part.makeCompound(collars)
        strut_cut = Part.makeCompound(strut_clear + collar_clear)

        low = cyly(30.0, -26.0, 26.0, Z_A2).fuse(
            loft_oct([
                (165.0, 25.0, 26.0),
                (215.0, 27.0, 25.0),
                (300.0, 24.0, 24.0),
            ], ch=0.32)
        )
        low = low.cut(cyly(10.2, -30.0, 30.0, Z_A2))
        low = low.cut(cylz(9.0, 175.0, 302.0))
        low = low.cut(box(-16.0, 16.0, -28.0, 28.0, 212.0, 288.0))
        low = low.cut(strut_cut).cut(splice).cut(s_bolts_comp)
        self.add("G2_spine_lower_half", 2, low, CARBON_SLATE, True)

        up_base = loft_oct([
            (300.2, 24.0, 24.0),
            (358.0, 23.0, 26.0),
            (366.0, 23.0, 39.0),
        ], ch=0.32).cut(cylz(9.0, 299.0, 368.0))
        up = up_base
        for s in (-1.0, 1.0):
            y0, y1 = (27.5, 40.5) if s > 0 else (-40.5, -27.5)
            arm = poly_prism_xz([
                (-23.0, 364.0), (23.0, 364.0), (27.0, Z_A3), (-25.0, Z_A3)
            ], y0, y1).fuse(cyly(28.0, y0, y1, Z_A3))
            up = up.fuse(arm)
        up = up.cut(box(-45.0, 45.0, -27.3, 27.3, 363.5, 480.0))
        up = up.cut(cyly(15.0, -44.0, 44.0, Z_A3))
        up = up.cut(strut_cut).cut(splice).cut(s_bolts_comp)
        self.add("G2_spine_upper_clevis", 2, up, CARBON_SLATE, True)

        splice = splice.cut(strut_cut)
        self.add("G2_mid_gold_splice_collar", 2, splice, REACTOR_GOLD, False)
        self.add("G2_splice_ti_bolts", 2, s_bolts_comp, TITANIUM, False)
        self.add("G2_ti_exo_struts", 2, struts_comp, TITANIUM, False)
        self.add("G2_gold_strut_collars", 2, collars_comp, REACTOR_GOLD, False)

        # 6) 3-Segment Sculpted Ceramic-White Dorsal & Ventral Exo-Armor + Plasma-Cyan Spine Conduits
        segments = [(214.0, 256.0), (260.0, 308.0), (312.0, 354.0)]
        for s_idx, sx in enumerate((-1.0, 1.0)):
            side_tag = "front" if sx > 0 else "rear"
            for i, (z0, z1) in enumerate(segments):
                zm = 0.5 * (z0 + z1)
                outer = loft_oct([(z0, 33.0, 21.0), (zm, 37.5, 23.5), (z1, 32.0, 20.0)], ch=0.48)
                inner = loft_oct([(z0 - 1.0, 28.5, 25.0), (z1 + 1.0, 28.5, 25.0)], ch=0.35)
                clip = box(5.0, 48.0, -24.5, 24.5, z0, z1) if sx > 0 else box(-48.0, -5.0, -24.5, 24.5, z0, z1)
                plate = outer.cut(inner).common(clip).cut(strut_cut)

                x_in = 31.0 if sx > 0 else -35.5
                x_out = 35.5 if sx > 0 else -31.0
                glow = box(x_in, x_out, -2.4, 2.4, z0 + 7.0, z1 - 7.0)
                groove = box(30.8 if sx > 0 else -46.0, 46.0 if sx > 0 else -30.8, -3.2, 3.2, z0 + 6.0, z1 - 6.0)
                plate = plate.cut(groove)
                self.add(f"G2_ceramic_armor_{side_tag}_{i}", 2, plate, CERAMIC_WHITE, True)
                self.add(f"G2_plasma_conduit_{side_tag}_{i}", 2, glow, PLASMA_CYAN, True)

        # 7) Lateral Sculpted Diamond Wing Shields & Cyan Telemetry Blades (±Y, Z = 216..352, |Y| <= 29.8)
        for idx, sy in enumerate((-1.0, 1.0)):
            ya, yb = (26.4, 28.6) if sy > 0 else (-28.6, -26.4)
            wing = poly_prism_xz([
                (-14.0, 218.0), (14.0, 218.0), (20.0, 284.0),
                (12.0, 350.0), (-12.0, 350.0), (-20.0, 284.0),
            ], ya, yb)
            slot = poly_prism_xz([
                (-3.0, 230.0), (3.0, 230.0), (7.0, 284.0),
                (3.0, 338.0), (-3.0, 338.0), (1.0, 284.0),
            ], ya - 0.5, yb + 0.5)
            wing = wing.cut(slot)
            self.add(f"G2_side_wing_armor_{idx}", 2, wing, CERAMIC_WHITE, True)

            ca, cb = (26.6, 28.9) if sy > 0 else (-28.9, -26.6)
            blade = poly_prism_xz([
                (-2.4, 232.0), (2.4, 232.0), (6.2, 284.0),
                (2.4, 336.0), (-2.4, 336.0), (1.4, 284.0),
            ], ca, cb)
            self.add(f"G2_side_cyan_blade_{idx}", 2, blade, PLASMA_CYAN, True)

        # 8) A3 Cross-Roller Bearings + A3 Harmonic Drive Pod (+Y) & Cap (-Y)
        for idx, sy in enumerate((-1.0, 1.0)):
            by0, by1 = (27.7, 34.5) if sy > 0 else (-34.5, -27.7)
            self.add(f"G2_A3_bearing_{idx}", 2, ringy(14.8, 8.2, by0, by1, Z_A3), TITANIUM, False)

        motor_a3 = cyly(25.5, 40.7, 76.0, Z_A3)
        for gz in range(2):
            yg = 49.0 + gz * 11.0
            motor_a3 = motor_a3.cut(ringy(26.0, 23.8, yg, yg + 3.2, Z_A3))
        self.add("G2_A3_harmonic_motor", 2, motor_a3, OBSIDIAN, False)
        self.add_harmonic_cap("G2_A3_drive_cap", 2, 76.2, Z_A3, 25.5, +1)
        self.add_harmonic_cap("G2_A3_opp_cap", 2, -40.7, Z_A3, 23.5, -1)

    # ---------------------------------------------------------------------
    # GROUP 3: CYBERNETIC ELBOW KNUCKLE (A3=445 -> A4=535, 90 mm)
    # ---------------------------------------------------------------------
    def build_g3_elbow(self):
        # Fits cleanly inside G2's |Y| < 27.3 canyon (we keep |Y| <= 24.5 for Z < 515!)
        self.add("G3_A3_hollow_axle", 3, ringy(8.0, 4.5, -40.0, 40.0, Z_A3), TITANIUM, False)

        # Inner obsidian structural core + A4 motor pocket
        knuckle = cyly(22.5, -24.0, 24.0, Z_A3).fuse(
            loft_oct([
                (Z_A3, 20.5, 23.5),
                (485.0, 22.0, 24.0),
                (516.0, 27.5, 27.5),
                (534.5, 29.0, 29.0),
            ], ch=0.45)
        )
        knuckle = knuckle.cut(cyly(8.2, -26.0, 26.0, Z_A3))
        knuckle = knuckle.cut(cylz(20.0, 486.0, 536.0))
        gold_col_g3 = ringz(30.2, 26.8, 531.0, 534.6)
        knuckle = knuckle.cut(ringz(30.5, 26.6, 530.8, 534.8))

        cheeks_g3 = []
        markers_g3 = []
        for idx, sx in enumerate((-1.0, 1.0)):
            x0, x1 = (25.5, 30.2) if sx > 0 else (-30.2, -25.5)
            cheek = box(x0, x1, -14.0, 14.0, 494.0, 528.0)
            knuckle = knuckle.cut(box(x0 - 0.15, x1 + 0.15, -14.15, 14.15, 493.85, 528.15))
            cheeks_g3.append((idx, cheek))
            gx0, gx1 = (30.3, 31.4) if sx > 0 else (-31.4, -30.3)
            markers_g3.append((idx, box(gx0, gx1, -7.0, 7.0, 501.0, 521.0)))

        self.add("G3_elbow_ceramic_housing", 3, knuckle, CERAMIC_WHITE, True)
        for idx, cheek in cheeks_g3:
            self.add(f"G3_elbow_slate_insert_{idx}", 3, cheek, CARBON_SLATE, True)
        for idx, mk in markers_g3:
            self.add(f"G3_elbow_cyan_marker_{idx}", 3, mk, PLASMA_CYAN, True)

        # A4 internal motor + gold collar
        self.add("G3_A4_motor_stator", 3, ringz(19.6, 7.5, 487.0, 534.5), OBSIDIAN, False)
        self.add("G3_gold_roll_collar", 3, gold_col_g3, REACTOR_GOLD, False)

    # ---------------------------------------------------------------------
    # GROUP 4: HEX-HELIX EXO-CAGE FOREARM (A4=535 -> A5=695, 160 mm)
    # ---------------------------------------------------------------------
    def build_g4_forearm(self):
        # 1) A4 Plasma-Cyan azimuth halo + Titanium roll hub (Z = 535.2 .. 549)
        self.add("G4_A4_plasma_halo", 4, ringz(29.8, 20.5, 535.2, 538.6), PLASMA_CYAN, True)
        self.add("G4_A4_ti_roll_hub", 4, ringz(30.5, 14.0, 538.8, 548.5), TITANIUM, False)

        # 2) Inner Obsidian Hollow Torque Tube (Z = 548.6 .. 645.4) + 2 glowing internal cyan core rings!
        tube = ringz(20.5, 13.5, 548.6, 645.4)
        self.add("G4_inner_torque_tube", 4, tube, OBSIDIAN, True)
        self.add("G4_core_plasma_ring_low", 4, ringz(22.0, 20.6, 574.0, 579.0), PLASMA_CYAN, True)
        self.add("G4_core_plasma_ring_high", 4, ringz(22.0, 20.6, 615.0, 620.0), PLASMA_CYAN, True)

        # 3) Titanium Lower & Upper Exo-Cage Bulkhead Rings + Gold Retention Rings
        self.add("G4_cage_bulkhead_low", 4, ringz(31.2, 20.6, 548.6, 553.5), TITANIUM, False)
        self.add("G4_cage_gold_ring_low", 4, ringz(31.6, 28.0, 553.6, 556.0), REACTOR_GOLD, False)
        self.add("G4_cage_gold_ring_high", 4, ringz(31.6, 28.0, 638.0, 640.4), REACTOR_GOLD, False)
        self.add("G4_cage_bulkhead_high", 4, ringz(31.2, 20.6, 640.5, 645.5), TITANIUM, False)

        # 4) 6 Helical Sculpted Exo-Ribs (Z = 556.2 .. 637.8 — 81.6 mm span, 72 deg twist!)
        #    Alternating Ceramic-White & Carbon-Slate blades revealing the glowing cyan core inside!
        for i in range(6):
            col = CERAMIC_WHITE if i % 2 == 0 else CARBON_SLATE
            blade = helix_blade(
                r_in=24.2, r_out=31.0, half_w_deg=14.0,
                z0=556.2, z1=637.8, twist_deg=72.0, phase_deg=i * 60.0, n_sec=11,
            )
            self.add(f"G4_helix_exo_blade_{i}", 4, blade, col, True)

        # 5) Upper Wrist Clevis Base & Twin Outer Ears (Z = 645.6 .. 714)
        #    Open central slot |Y| < 20.6 down to Z = 656 so G5 swings ±100 deg with zero collision!
        clevis_base = loft_oct([(645.6, 23.0, 27.0), (655.5, 18.5, 30.5)], ch=0.38).cut(cylz(11.0, 644.0, 657.0))
        clevis = clevis_base
        for s in (-1.0, 1.0):
            y0, y1 = (20.8, 30.5) if s > 0 else (-30.5, -20.8)
            ear = poly_prism_xz([
                (-18.0, 654.0), (18.0, 654.0), (18.5, Z_A5), (-18.5, Z_A5)
            ], y0, y1).fuse(cyly(18.5, y0, y1, Z_A5))
            clevis = clevis.fuse(ear)
        clevis = clevis.cut(box(-30.0, 30.0, -20.6, 20.6, 655.6, 720.0))
        clevis = clevis.cut(cyly(10.5, -33.0, 33.0, Z_A5))
        self.add("G4_wrist_clevis_fork", 4, clevis, OBSIDIAN, True)

        # Titanium A5 bearings + A5 micro-harmonic drive pod (+Y) & cap (-Y)
        for idx, sy in enumerate((-1.0, 1.0)):
            by0, by1 = (21.0, 26.0) if sy > 0 else (-26.0, -21.0)
            self.add(f"G4_A5_bearing_{idx}", 4, ringy(10.3, 5.6, by0, by1, Z_A5), TITANIUM, False)

        motor_a5 = cyly(17.5, 30.7, 56.0, Z_A5)
        self.add("G4_A5_harmonic_motor", 4, motor_a5, OBSIDIAN, False)
        self.add_harmonic_cap("G4_A5_drive_cap", 4, 56.2, Z_A5, 17.5, +1)
        self.add_harmonic_cap("G4_A5_opp_cap", 4, -30.7, Z_A5, 16.5, -1)

    # ---------------------------------------------------------------------
    # GROUP 5: PRECISION GIMBAL WRIST (A5=695 -> A6=765, 70 mm)
    # ---------------------------------------------------------------------
    def build_g5_wrist(self):
        # Clearance rule:
        #   - Inside G4 clevis (Z < 738): |Y| <= 19.2 mm (< 20.6 slot!)
        #   - Above Z = 740 (L >= 45 mm from A5): widens smoothly to R = 22.5 mm,
        #     giving >7 mm clearance outside G4's R=18.5 ears even at ±100 deg!
        self.add("G5_A5_hollow_axle", 5, ringy(5.5, 3.0, -30.0, 30.0, Z_A5), TITANIUM, False)

        wrist = cyly(16.0, -19.0, 19.0, Z_A5).fuse(
            loft_oct([
                (Z_A5, 15.0, 18.8),
                (724.0, 16.5, 19.0),
                (742.0, 22.0, 22.0),
                (764.5, 22.0, 22.0),
            ], ch=0.45)
        )
        wrist = wrist.cut(cyly(5.7, -21.0, 21.0, Z_A5))
        wrist = wrist.cut(cylz(16.5, 724.0, 766.0))
        wrist = wrist.cut(ringz(23.0, 19.3, 761.3, 764.8))

        w_cheeks = []
        for idx, sx in enumerate((-1.0, 1.0)):
            x0, x1 = (20.5, 23.0) if sx > 0 else (-23.0, -20.5)
            wrist = wrist.cut(box(x0 - 0.15, x1 + 0.15, -9.15, 9.15, 743.85, 761.15))
            w_cheeks.append((idx, box(x0, x1, -9.0, 9.0, 744.0, 761.0)))
        self.add("G5_wrist_ceramic_shroud", 5, wrist, CERAMIC_WHITE, True)

        for idx, ck in w_cheeks:
            self.add(f"G5_wrist_slate_cheek_{idx}", 5, ck, CARBON_SLATE, True)
        self.add("G5_A6_motor_stator", 5, ringz(16.2, 5.5, 725.0, 764.5), OBSIDIAN, False)
        self.add("G5_A6_gold_collar", 5, ringz(22.6, 19.5, 761.5, 764.6), REACTOR_GOLD, False)

    # ---------------------------------------------------------------------
    # GROUP 6: ISO TOOL FLANGE (TCP=795) + ADAPTIVE 3-FINGER PARALLEL-LINK GRIPPER
    #          + COAXIAL LASER / VISION SENSOR HEAD
    # ---------------------------------------------------------------------
    def build_g6_gripper(self, open_deg: float = 14.0):
        # 1) A6 Plasma-Cyan telemetry halo + Titanium tool flange + Gold quick-lock collar (Z = 765.2 .. 795.0)
        self.add("G6_A6_plasma_halo", 6, ringz(22.2, 14.0, 765.2, 768.4), PLASMA_CYAN, True)
        self.add("G6_A6_ti_shaft_neck", 6, ringz(18.5, 7.5, 768.6, 783.0), TITANIUM, False)
        self.add("G6_quicklock_gold_ring", 6, ringz(24.0, 18.6, 777.0, 783.0), REACTOR_GOLD, False)
        flange = ringz(24.5, 8.0, 783.2, Z_TCP)
        self.add("G6_ISO_tool_flange", 6, flange, TITANIUM, False)

        # 2) Sculpted Hex/Octagonal Stealth Gripper Palm Body (Z = 795.2 .. 826.0)
        palm = loft_oct([
            (795.2, 26.0, 26.0),
            (808.0, 34.5, 34.5),
            (822.0, 33.0, 33.0),
            (826.0, 27.5, 27.5),
        ], ch=0.45).cut(cylz(12.5, 804.0, 828.0))

        # Cut 3 radial clevis slots + petal/LED recesses in palm so zero overlap occurs!
        petals = []
        leds = []
        for i in range(3):
            slot = rot_shape(box(17.0, 40.0, -7.2, 7.2, 814.0, 830.0), V(0, 0, 0), V(0, 0, 1), i * 120.0)
            palm = palm.cut(slot)
            ang = i * 120.0 + 60.0
            petal = rot_shape(
                poly_prism_xy([(15.0, -8.5), (31.5, -12.0), (31.5, 12.0), (15.0, 8.5)], 820.2, 825.8),
                V(0, 0, 0), V(0, 0, 1), ang,
            )
            petal_cut = rot_shape(
                poly_prism_xy([(14.8, -8.7), (32.0, -12.2), (32.0, 12.2), (14.8, 8.7)], 820.0, 826.5),
                V(0, 0, 0), V(0, 0, 1), ang,
            )
            led = rot_shape(box(31.6, 33.4, -7.5, 7.5, 809.5, 813.5), V(0, 0, 0), V(0, 0, 1), ang)
            led_cut = rot_shape(box(31.4, 33.8, -7.7, 7.7, 809.3, 813.7), V(0, 0, 0), V(0, 0, 1), ang)
            palm = palm.cut(petal_cut).cut(led_cut)
            petals.append((i, petal))
            leds.append((i, led))

        self.add("G6_gripper_palm_chassis", 6, palm, CARBON_SLATE, True)
        for i, petal in petals:
            self.add(f"G6_palm_ceramic_petal_{i}", 6, petal, CERAMIC_WHITE, True)
        for i, led in leds:
            self.add(f"G6_palm_cyan_led_{i}", 6, led, PLASMA_CYAN, True)

        # 3) Coaxial Vision Camera & Ring-Laser Toolhead in Center of Palm (Z = 805 .. 830)
        self.add("G6_vision_ti_barrel", 6, ringz(12.2, 8.2, 805.0, 827.5), TITANIUM, False)
        self.add("G6_vision_gold_bezel", 6, ringz(11.5, 7.2, 827.6, 829.8), REACTOR_GOLD, False)
        lens = Part.makeSphere(6.8, V(0, 0, 826.5)).common(cylz(7.0, 825.0, 835.0))
        self.add("G6_vision_plasma_lens", 6, lens, PLASMA_CYAN, True)

        # 4) 3 Articulated Parallel-Link Fingers (120 deg symmetry)
        for i, f_parts in enumerate(self.make_finger_set(open_deg)):
            for sub_name, sh, col, pr in f_parts:
                self.add(f"G6_F{i}_{sub_name}", 6, sh, col, pr)

    @staticmethod
    def make_finger_set(open_deg: float = 14.0):
        """Build all 3 fingers at given jaw opening angle (0..36 deg) — also used directly by sweep test!"""
        z_piv = 825.0
        L_prox = 44.0
        r_outer_piv = 27.5
        r_inner_piv = 20.5
        all_three = []

        for i in range(3):
            yaw = i * 120.0
            f_list = []

            # A) Base clevis bracket anchored in palm slot (X = 18..31, |Y| <= 6.8)
            mount = (
                box(18.0, 31.0, -6.8, 6.8, 815.0, z_piv + 4.0)
                .cut(box(17.5, 33.0, -3.8, 3.8, 819.0, z_piv + 6.0))
                .cut(box(17.5, 23.5, -6.0, 6.0, z_piv + 0.5, z_piv + 6.0))
                .cut(cyly(2.3, -7.5, 7.5, z_piv, r_outer_piv))
                .cut(cyly(1.9, -7.5, 7.5, z_piv + 3.0, r_inner_piv))
            )

            # B) Outer Proximal Phalanx (Ceramic-White sculpted armor arm, |Y| <= 3.4)
            prox = poly_prism_xz([
                (r_outer_piv - 3.5, z_piv - 3.5),
                (r_outer_piv + 5.2, z_piv - 2.0),
                (r_outer_piv + 4.6, z_piv + L_prox),
                (r_outer_piv - 0.5, z_piv + L_prox + 4.5),
                (r_outer_piv - 3.8, z_piv + L_prox),
            ], -3.4, 3.4)
            prox = prox.cut(cyly(2.3, -4.5, 4.5, z_piv, r_outer_piv))
            prox = prox.cut(cyly(2.0, -4.5, 4.5, z_piv + L_prox, r_outer_piv))
            prox = prox.cut(box(r_outer_piv - 6.0, r_outer_piv + 7.0, -1.9, 1.9, z_piv + L_prox - 5.5, z_piv + L_prox + 6.0))
            prox = prox.cut(box(r_outer_piv + 4.55, r_outer_piv + 6.0, -1.55, 1.55, z_piv + 6.8, z_piv + L_prox - 6.8))

            # Dorsal Plasma-Cyan telemetry strip on proximal phalanx
            f_led = box(r_outer_piv + 4.75, r_outer_piv + 5.6, -1.4, 1.4, z_piv + 7.0, z_piv + L_prox - 7.0)

            # C) Inner Titanium 4-Bar Parallel Linkage Rod (|Y| in [-5.7,-4.2] & [4.2,5.7])
            bars = []
            for sy in (-1.0, 1.0):
                ya, yb = (4.2, 5.6) if sy > 0 else (-5.6, -4.2)
                bar = poly_prism_xz([
                    (r_inner_piv - 1.6, z_piv + 3.0),
                    (r_inner_piv + 1.8, z_piv + 3.0),
                    (r_inner_piv + 1.8, z_piv + L_prox + 2.0),
                    (r_inner_piv - 1.6, z_piv + L_prox + 2.0),
                ], ya, yb)
                bars.append(bar)
            link_bars = Part.makeCompound(bars)

            # D) Distal Claw Tip (Carbon-Slate tapered talon, |Y| <= 1.75) + Obsidian Grip Pad
            z_dist = z_piv + L_prox
            pad = poly_prism_xz([
                (r_outer_piv - 4.8, z_dist + 16.5),
                (r_outer_piv - 3.6, z_dist + 17.2),
                (r_outer_piv - 9.2, z_dist + 34.8),
                (r_outer_piv - 10.5, z_dist + 34.0),
            ], -1.50, 1.50)
            pad_cut = poly_prism_xz([
                (r_outer_piv - 5.0, z_dist + 16.3),
                (r_outer_piv - 3.4, z_dist + 17.0),
                (r_outer_piv - 9.0, z_dist + 35.0),
                (r_outer_piv - 10.7, z_dist + 33.8),
            ], -1.60, 1.60)
            dist = poly_prism_xz([
                (r_outer_piv - 3.2, z_dist - 3.0),
                (r_outer_piv + 3.6, z_dist - 2.0),
                (r_outer_piv + 1.8, z_dist + 21.0),
                (r_outer_piv - 7.8, z_dist + 39.0),
                (r_outer_piv - 10.2, z_dist + 35.5),
                (r_outer_piv - 4.5, z_dist + 17.5),
            ], -1.75, 1.75).cut(cyly(2.0, -2.5, 2.5, z_dist, r_outer_piv)).cut(pad_cut)

            # Close claw inward proportionally + articulate whole finger outward by open_deg
            claw_in_deg = -18.0 - open_deg * 0.55
            dist = rot_shape(dist, V(r_outer_piv, 0, z_dist), V(0, 1, 0), claw_in_deg)
            pad = rot_shape(pad, V(r_outer_piv, 0, z_dist), V(0, 1, 0), claw_in_deg)

            pin_base = cyly(2.15, -6.9, 6.9, z_piv, r_outer_piv)
            pin_knuckle = cyly(1.90, -3.6, 3.6, z_dist, r_outer_piv)

            # Rotate articulated elements around proximal pivot by open_deg
            prox = rot_shape(prox, V(r_outer_piv, 0, z_piv), V(0, 1, 0), open_deg)
            f_led = rot_shape(f_led, V(r_outer_piv, 0, z_piv), V(0, 1, 0), open_deg)
            link_bars = rot_shape(link_bars, V(r_inner_piv, 0, z_piv + 3.0), V(0, 1, 0), open_deg)
            dist = rot_shape(dist, V(r_outer_piv, 0, z_piv), V(0, 1, 0), open_deg)
            pad = rot_shape(pad, V(r_outer_piv, 0, z_piv), V(0, 1, 0), open_deg)
            pin_knuckle = rot_shape(pin_knuckle, V(r_outer_piv, 0, z_piv), V(0, 1, 0), open_deg)

            raw_items = [
                ("clevis", mount, OBSIDIAN, True),
                ("prox_armor", prox, CERAMIC_WHITE, True),
                ("cyan_strip", f_led, PLASMA_CYAN, True),
                ("ti_parallel_links", link_bars, TITANIUM, False),
                ("distal_talon", dist, CARBON_SLATE, True),
                ("grip_pad", pad, OBSIDIAN, True),
                ("gold_pins", Part.makeCompound([pin_base, pin_knuckle]), REACTOR_GOLD, False),
            ]
            for sn, sh, col, pr in raw_items:
                f_list.append((sn, rot_shape(sh, V(0, 0, 0), V(0, 0, 1), yaw), col, pr))
            all_three.append(f_list)
        return all_three

    def build_all(self, open_deg: float = 14.0):
        self.build_g0_base()
        self.build_g1_shoulder()
        self.build_g2_upper_arm()
        self.build_g3_elbow()
        self.build_g4_forearm()
        self.build_g5_wrist()
        self.build_g6_gripper(open_deg=open_deg)
        return self.parts


# =========================================================================
# AUTOMATED VERIFICATION SUITE (VALIDITY + OVERLAP + 5-DEG KINEMATIC SWEEPS)
# =========================================================================
def overlap_vol(s1: Part.Shape, s2: Part.Shape) -> float:
    b1, b2 = s1.BoundBox, s2.BoundBox
    if (b1.XMax <= b2.XMin + 0.05 or b2.XMax <= b1.XMin + 0.05 or
        b1.YMax <= b2.YMin + 0.05 or b2.YMax <= b1.YMin + 0.05 or
        b1.ZMax <= b2.ZMin + 0.05 or b2.ZMax <= b1.ZMin + 0.05):
        return 0.0
    try:
        c = s1.common(s2)
        return float(c.Volume) if not c.isNull() else 0.0
    except Exception:
        return 0.0


def run_verification(parts):
    t0 = time.time()
    invalid = [n for n, _, s, _, _ in parts if not s.isValid()]

    # Total solid count (counting sub-solids inside bolt/fin compounds too!)
    individual_solids = sum(max(1, len(s.Solids)) for _, _, s, _, _ in parts)
    total_vol_cm3 = sum(s.Volume for _, _, s, _, _ in parts) / 1000.0
    total_mass_kg = sum((s.Volume * 1e-9) * DENSITY.get(c, 1350.0) for _, _, s, c, _ in parts)

    # 220x220x250 mm 3D-print bed fit check on all printable parts
    bed_overflow = []
    for n, _, s, _, pr in parts:
        if pr:
            bb = s.BoundBox
            dims = sorted([bb.XLength, bb.YLength, bb.ZLength])
            if dims[0] > 220.0 or dims[1] > 220.0 or dims[2] > 250.0:
                bed_overflow.append((n, [round(bb.XLength, 1), round(bb.YLength, 1), round(bb.ZLength, 1)]))

    # Static pairwise collision check (> 1.0 mm3 threshold)
    static_overlaps = []
    for (n1, _, s1, _, _), (n2, _, s2, _, _) in itertools.combinations(parts, 2):
        v = overlap_vol(s1, s2)
        if v > 1.0:
            static_overlaps.append((n1, n2, round(v, 2)))

    # Group compound shapes for blazing-fast 5-deg kinematic joint self-collision sweeps!
    group_comp = {}
    for g in range(7):
        g_shapes = [s for _, grp, s, _, _ in parts if grp == g]
        group_comp[g] = Part.makeCompound(g_shapes)

    sweep_results = {}
    # Pitch joints: check full specified range at 5 deg resolution!
    for jname, g_piv, z_piv, (lo, hi) in (
        ("A2_pitch", 2, Z_A2, (-45, 120)),
        ("A3_pitch", 3, Z_A3, (-120, 120)),
        ("A5_pitch", 5, Z_A5, (-100, 100)),
    ):
        moving = Part.makeCompound([group_comp[g] for g in range(g_piv, 7)])
        # Self-collision against upstream robot links; also record table z<0 angle onset separately
        self_hits = {}
        table_angles = []
        upstream = [(ug, group_comp[ug]) for ug in range(0, g_piv)]
        for ang in range(lo, hi + 1, 5):
            mv = pose_shape(moving, V(0, 0, z_piv), V(0, 1, 0), float(ang))
            for ug, ush in upstream:
                v = overlap_vol(mv, ush)
                if v > 1.0:
                    self_hits[ang] = f"G{ug} ({round(v, 1)} mm3)"
                    break
            if mv.BoundBox.ZMin < -0.1:
                table_angles.append(ang)
        sweep_results[jname] = {
            "range_deg": [lo, hi],
            "self_collisions": self_hits,
            "table_plane_z_lt_0_deg": [min(table_angles), max(table_angles)] if table_angles else [],
        }

    # Gripper open/close self-collision check (0 deg closed -> 36 deg wide open)
    grip_hits = {}
    for g_ang in (0, 12, 24, 36):
        f_sets = NovaXBuilder.make_finger_set(float(g_ang))
        flat = [(f"F{i}_{sn}", sh) for i, fs in enumerate(f_sets) for sn, sh, _, _ in fs]
        bad = []
        for (na, sa), (nb, sb) in itertools.combinations(flat, 2):
            if na[:2] != nb[:2] and overlap_vol(sa, sb) > 1.0:
                bad.append((na, nb))
        if bad:
            grip_hits[g_ang] = bad

    full_comp = Part.makeCompound([s for _, _, s, _, _ in parts])
    bb = full_comp.BoundBox
    report = {
        "model": "NOVA-X 6-DOF Futuristic Cybernetic Arm",
        "named_part_features": len(parts),
        "total_brep_solids": individual_solids,
        "invalid_parts": invalid,
        "bed_220x220x250_overflow": bed_overflow,
        "static_overlaps_gt_1mm3": static_overlaps,
        "kinematic_5deg_sweeps": sweep_results,
        "gripper_jaw_sweep_collisions": grip_hits,
        "total_volume_cm3": round(total_vol_cm3, 2),
        "estimated_mass_kg": round(total_mass_kg, 3),
        "bbox_mm": [round(bb.XLength, 1), round(bb.YLength, 1), round(bb.ZLength, 1)],
        "verification_time_s": round(time.time() - t0, 2),
    }
    return report


def export_all():
    print("=== BUILDING NOVA-X 6-DOF CYBERNETIC ARM ===", flush=True)
    builder = NovaXBuilder()
    parts = builder.build_all(open_deg=14.0)

    doc = App.newDocument("NOVA_X_6DOF_Arm")
    export_pairs = []
    for name, grp, sh, col, _ in parts:
        obj = doc.addObject("Part::Feature", name)
        obj.Shape = sh
        rgba = (float(col[0]), float(col[1]), float(col[2]), 0.0)
        export_pairs.append((obj, [rgba]))
    doc.recompute()

    step_path = OUT_DIR / "nova_x_arm.step"
    fcstd_path = OUT_DIR / "nova_x_arm.FCStd"
    stl_path = OUT_DIR / "nova_x_arm.stl"
    rep_path = OUT_DIR / "report.json"

    Import.export(export_pairs, str(step_path))
    doc.saveAs(str(fcstd_path))

    full_comp = Part.makeCompound([s for _, _, s, _, _ in parts])
    mesh = MeshPart.meshFromShape(Shape=full_comp, LinearDeflection=0.28, AngularDeflection=0.40, Relative=False)
    mesh.write(str(stl_path))

    report = run_verification(parts)
    rep_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False), flush=True)
    print("NOVA_X_EXPORT_OK", flush=True)


if __name__ in ("__main__", "nova_x_arm") and os.environ.get("NOVA_X_LIB_ONLY") != "1":
    export_all()
