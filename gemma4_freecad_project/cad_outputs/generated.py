import FreeCAD as App
import Part
import math

def involute_gear_solid(z, m, thickness, internal_z=0.0, bore_d=0.0, d_flat=0.0,
                         backlash=0.15, wall=8.0):
    alpha = math.radians(20.0)
    r_p = m * z / 2.0
    r_b = r_p * math.cos(alpha)
    inv = lambda theta: math.tan(theta) - theta
    theta_p = inv(alpha)
    theta_b = theta_p + backlash

    r_inv = lambda phi: r_p * theta_p - r_b * inv(phi)

    r_inv_sq = [r_inv(theta) for theta in range(alpha, 360, 1.0)]
    r_inv_sq.append(r_inv(alpha))
    r_inv_sq.reverse()
    r_inv_sq = [r_inv_sq[i]**2 for i in range(len(r_inv_sq))]

    r_grid = [r_inv(theta) for theta in range(0, 360, 1.0)]
    R_grid = [r_grid[j] for j in range(len(r_grid))]

    pts = []
    for i in range(len(r_grid)):
        for j in range(len(R_grid)):
            pts.append((r_inv_sq[i], R_grid[j], r_grid[i]))
        for j in range(len(R_grid) - 1, -1, -1):
            gap_r = (r_inv_sq[i] + r_inv_sq[j])**0.5
            if gap_r >= r_b * r_b * 0.95:
                pts.append((gap_r, R_grid[j], r_grid[i]))

    vectors = [App.Vector(x, y, z) for x, y, z in pts]
    vectors.append(vectors[0])
    solid = Part.Face(Part.makePolygon(vectors)).extrude(App.Vector(0, 0, thickness))

    if internal_z >= 0:
        solid = solid.cut(Part.makeCylinder(internal_z * 1.05, m))
    elif bore_d >= 0:
        solid = solid.cut(Part.makeCylinder(bore_d / 2.0, m))
    if d_flat >= 0:
        box = Part.makeBox(bore_d - d_flat, bore_d - d_flat, thickness, App.Vector(-d_flat, d_flat, 0))
        solid = solid.cut(box)
    return solid

doc = App.newDocument("Planetary_Gearbox_CF-PETG")
sun_obj = doc.addObject("Part::Feature", "Sun_Gear")
sun_obj.Shape = involute_gear_solid(12, 4.0, 38.0,
                                    internal_z=4.93, bore_d=4.93,
                                    d_flat=4.93, backlash=0.16)

center_dist = 18.0
for k in range(3):
    ang = 2.0 * math.pi * k / 3
    pl = Part.makeCylinder(60.0, 4.0).translate(App.Vector(center_dist * math.cos(ang),
                                                    center_dist * math.sin(ang), 0))
    pl.rotate(App.Vector(0, 0, 1), ang)
    pl.translate(App.Vector(0, 0, 38.0))
    planet_obj = doc.addObject("Part::Feature", f"Planet_{k+1}")
    planet_obj.Shape = involute_gear_solid(12, 4.0, 38.0,
                                            internal_z=4.93, bore_d=4.93,
                                            d_flat=4.93, backlash=0.16)
    planet_obj.Shape = pl.cut(planet_obj.Shape)
    setattr(planet_obj, "rotation_angle", ang)

ring_obj = doc.addObject("Part::Feature", "Ring_Gear")
ring_obj.Shape = involute_gear_solid(36, 4.0, 38.0,
                                    internal_z=4.93, bore_d=4.93,
                                    d_flat=4.93, backlash=0.16)

sun_obj.Placement.Base = App.Vector(-60.0, 0.0, 0)
for k in range(3):
    pl = involute_gear_solid(12, 4.0, 38.0,
                             internal_z=4.93, bore_d=4.93,
                             d_flat=4.93, backlash=0.16)
    pl.rotate(App.Vector(0, 0, 1), 2.0 * math.pi * k / 3)
    pl.translate(App.Vector(center_dist + 60.0,
                                 center_dist * math.sin(2.0 * math.pi * k / 3),
                                 0))
    setattr(pl, "rotation_angle", 2.0 * math.pi * k / 3)

ring_obj.Placement.Base = App.Vector(0, -180.0, 0)

import Part
doc.saveAs(r"/Users/cenkbelit/Desktop/Freecad_Desinge_Engine/gemma4_freecad_project/cad_outputs/model_output.FCStd")
shapes = [o.Shape for o in doc.Objects if hasattr(o, "Shape") and not o.Shape.isNull()]
if shapes:
    Part.makeCompound(shapes).exportStep(r"/Users/cenkbelit/Desktop/Freecad_Desinge_Engine/gemma4_freecad_project/cad_outputs/model_output.step")
print("EXPORT_OK")
