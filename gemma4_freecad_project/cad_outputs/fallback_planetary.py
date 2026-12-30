import FreeCAD as App
import Part
import math

def involute_gear_solid(z, m, thickness, internal=False, bore_d=0.0, d_flat=0.0,
                        backlash=0.15, wall=8.0, n_flank=8):
    alpha = math.radians(20.0)
    r_p = m * z / 2.0
    r_b = r_p * math.cos(alpha)
    inv = lambda phi: math.tan(phi) - phi
    theta_p = inv(alpha)

    if internal:
        # İç dişlide kesilen poligon "boşluk (cavity)" şeklidir:
        # r_tip < r_root; boşluk yarı açısı r_tip'te en geniş, r_root'ta en dardır.
        r_tip = r_p - m
        r_root = r_p + 1.25 * m
        r_outer = r_root + wall
        r_start, r_end = max(r_b, r_tip), r_root
        half_angle_pitch = math.pi / (2.0 * z) + backlash / (2.0 * r_p)
    else:
        r_tip = r_p + m
        r_root = max(r_p - 1.25 * m, r_b * 0.95)
        r_outer = r_tip
        r_start, r_end = r_root, r_tip
        half_angle_pitch = math.pi / (2.0 * z) - backlash / (2.0 * r_p)

    # r_start -> r_end yönünde tekil yanak profili
    flank = []
    for j in range(n_flank):
        t = j / (n_flank - 1) if n_flank > 1 else 0.0
        r = r_start + (r_end - r_start) * t
        if r >= r_b:
            phi_r = math.acos(min(1.0, r_b / r))
            ha = half_angle_pitch + theta_p - inv(phi_r)
        else:
            ha = half_angle_pitch
        ha = max(0.0005, min(math.pi / z - 0.0005, ha))
        flank.append((r, ha))

    # Açısal olarak kesinlikle monoton nokta sırası (kendini kesen X şekli oluşmaz!)
    pts = []
    for i in range(z):
        base = 2.0 * math.pi * i / z
        if internal:
            # Boşluk sınırını r_tip (base-ha) -> r_root (base-ha) -> r_root (base+ha) -> r_tip (base+ha)
            # şeklinde dolaş, sonra bir sonraki diş ucuna geçmeden r_tip yayını kapat.
            for r, ha in flank:
                pts.append((r * math.cos(base - ha), r * math.sin(base - ha)))
            for r, ha in reversed(flank):
                pts.append((r * math.cos(base + ha), r * math.sin(base + ha)))
            pts.append((r_tip * math.cos(base + math.pi / z), r_tip * math.sin(base + math.pi / z)))
        else:
            # Dış diş profilini r_root (base-ha) -> r_tip (base-ha) -> r_tip (base+ha) -> r_root (base+ha)
            # şeklinde dolaş, sonra bir sonraki diş dibi ortasına geç.
            for r, ha in flank:
                pts.append((r * math.cos(base - ha), r * math.sin(base - ha)))
            for r, ha in reversed(flank):
                pts.append((r * math.cos(base + ha), r * math.sin(base + ha)))
            pts.append((r_root * math.cos(base + math.pi / z), r_root * math.sin(base + math.pi / z)))

    vectors = [App.Vector(x, y, 0) for x, y in pts]
    vectors.append(vectors[0])
    solid = Part.Face(Part.makePolygon(vectors)).extrude(App.Vector(0, 0, thickness))

    if internal:
        solid = Part.makeCylinder(r_outer, thickness).cut(solid)
    elif bore_d > 0:
        solid = solid.cut(Part.makeCylinder(bore_d / 2.0, thickness))
        if d_flat > 0:
            box = Part.makeBox(bore_d, bore_d, thickness, App.Vector(-bore_d / 2.0, d_flat / 2.0, 0))
            solid = solid.cut(box)
    return solid

doc = App.newDocument("PlanetaryGearbox")
z_sun = 12
z_planet = 12
z_ring = 36
m = 4.0
thickness = 38.0
backlash = 0.16
wall = 4.2
n_planets = 4
bore_d = 5.95
d_flat = 4.93
pin_d = max(4.0, round(m * z_planet * 0.25, 2))

sun_obj = doc.addObject("Part::Feature", "Sun_Gear")
sun_obj.Shape = involute_gear_solid(z_sun, m, thickness, internal=False,
                                    bore_d=bore_d, d_flat=d_flat, backlash=backlash)

center_dist = m * (z_sun + z_planet) / 2.0
for k in range(n_planets):
    ang = 2.0 * math.pi * k / n_planets
    pl = involute_gear_solid(z_planet, m, thickness, internal=False,
                             bore_d=pin_d + 0.2, d_flat=0.0, backlash=backlash)
    # Diş faz hizalaması (planet diş boşluğunun güneş dişine oturması için)
    phase_deg = math.degrees(ang) * (1.0 + z_sun / float(z_planet))
    if z_planet % 2 == 0:
        phase_deg += 180.0 / z_planet
    pl.Placement.Rotation = App.Rotation(App.Vector(0, 0, 1), phase_deg)
    pl.Placement.Base = App.Vector(center_dist * math.cos(ang), center_dist * math.sin(ang), 0)
    obj = doc.addObject("Part::Feature", f"Planet_{k+1}")
    obj.Shape = pl

ring_obj = doc.addObject("Part::Feature", "Ring_Gear")
ring_shape = involute_gear_solid(z_ring, m, thickness, internal=True,
                                 backlash=backlash, wall=wall)
if z_planet % 2 == 0:
    ring_shape.Placement.Rotation = App.Rotation(App.Vector(0, 0, 1), 180.0 / z_ring)
ring_obj.Shape = ring_shape

carrier_th = max(3.0, round(thickness * 0.35, 2))
carrier = Part.makeCylinder(center_dist + pin_d, carrier_th, App.Vector(0, 0, -carrier_th))
carrier = carrier.cut(Part.makeCylinder((bore_d / 2.0) + 1.0, carrier_th, App.Vector(0, 0, -carrier_th)))
for k in range(n_planets):
    ang = 2.0 * math.pi * k / n_planets
    pin = Part.makeCylinder(pin_d / 2.0, thickness + carrier_th,
                            App.Vector(center_dist * math.cos(ang), center_dist * math.sin(ang), -carrier_th))
    carrier = carrier.fuse(pin)
c_obj = doc.addObject("Part::Feature", "Planet_Carrier")
c_obj.Shape = carrier

doc.recompute()
doc.saveAs(r"/Users/cenkbelit/Desktop/Freecad_Desinge_Engine/gemma4_freecad_project/cad_outputs/model_output.FCStd")
shapes = [o.Shape for o in doc.Objects if hasattr(o, "Shape") and not o.Shape.isNull()]
if shapes:
    Part.makeCompound(shapes).exportStep(r"/Users/cenkbelit/Desktop/Freecad_Desinge_Engine/gemma4_freecad_project/cad_outputs/model_output.step")
print("EXPORT_OK")

print("=== CHECK ALL PLANETS ===")
ring = doc.getObject("Ring_Gear").Shape
sun = doc.getObject("Sun_Gear").Shape
for k in range(1, n_planets + 1):
    p = doc.getObject(f"Planet_{k}").Shape
    print(f"  Planet_{k}: valid={p.isValid()}  Sun_overlap={sun.common(p).Volume:6.2f}  Ring_overlap={ring.common(p).Volume:6.2f}")
print(f"  Ring_Gear: valid={ring.isValid()}  Sun_Gear: valid={sun.isValid()}")
