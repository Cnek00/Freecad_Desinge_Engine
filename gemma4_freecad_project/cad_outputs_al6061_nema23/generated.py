import FreeCAD as App
import Part
import math

def involute_gear_solid(z, m, thickness, internal_z=0, bore_d=0.0, d_flat=0.0,
                         backlash=0.15, wall=8.0):
    alpha = math.radians(20.0)
    r_p = m * z / 2.0
    r_b = r_p * math.cos(alpha)
    inv = lambda theta: math.tan(theta) - theta
    theta_p = inv(alpha)
    theta_b = theta_p + backlash

    r_theta = lambda theta: r_p * theta / theta_p
    r_inv = lambda phi: r_theta(theta_b + phi)

    r_tip, r_root = r_inv(0), r_inv(alpha)
    r_gap = r_root - r_tip

    r_vec = lambda theta: (r_inv(theta), r_theta(theta))
    pts = [r_vec(t) for t in np.linspace(0, 2*math.pi, 36)]
    vectors = [App.Vector(x, y, z).FromCartesian(r, r_inv) for r_inv, r in zip(pts, pts)]
    solid_pts = [vectors[i] + vectors[i+1]]
    solid_pts.append(solid_pts[0])
    solid = Part.Face(Part.makePolygon(solid_pts)).extrude(App.Vector(0, 0, thickness))

    if internal_z > 0:
        solid = Part.cut(solid, Part.makeCylinder(internal_z * z / 2.0, thickness))
    elif bore_d > 0:
        solid = Part.cut(solid, Part.makeCylinder(bore_d / 2.0, thickness))
    elif d_flat > 0:
        box = Part.makeBox(r_tip + r_gap, r_tip + r_gap, thickness, App.Vector(-d_flat, 0, 0))
        solid = Part.cut(solid, box)
    return solid

doc = App.newDocument("Planetary_Gearbox")

sun_obj = doc.addObject("Part::Feature", "Sun_Gear")
sun_obj.Shape = involute_gear_solid(24, 1.25, 12.0,
                                    internal_z=0, bore_d=6.8,
                                    d_flat=6.8, backlash=0.06)

center_dist = (33.0 + 45.0) / 2.0
pl_obj = doc.addObject("Part::Feature", "Planet_Gear")
pl_obj.Shape = involute_gear_solid(36, 1.25, 12.0,
                                    internal_z=0, bore_d=1.25,
                                    d_flat=1.0, backlash=0.06)

ring_obj = doc.addObject("Part::Feature", "Ring_Gear")
ring_obj.Shape = involute_gear_solid(96, 1.25, 12.0,
                                    internal_z=13.8, bore_d=2.0,
                                    d_flat=1.6, backlash=0.06)

all_gears = [sun_obj.Shape, pl_obj.Shape, ring_obj.Shape]
solid_gears = Part.makeBox(center_dist - (33.0 + 45.0) / 2.0,
                          center_dist - (33.0 + 45.0) / 2.0,
                          33.0,
                          all_gears[0].BoundBox.Min,
                          all_gears[0].BoundBox.Max)
solid_gears = solid_gears.cut(sun_obj.Shape)
solid_gears = solid_gears.cut(pl_obj.Shape)
solid_gears = solid_gears.cut(ring_obj.Shape)

arr = [sun_obj, pl_obj, ring_obj]
for i, obj in enumerate(arr):
    solid_gears = solid_gears.cut(obj.Shape)
    obj.Shape = solid_gears

doc.recompute()

import Part
doc.saveAs(r"/Users/cenkbelit/Desktop/Freecad_Desinge_Engine/gemma4_freecad_project/cad_outputs_al6061_nema23/model_output.FCStd")
shapes = [o.Shape for o in doc.Objects if hasattr(o, "Shape") and not o.Shape.isNull()]
if shapes:
    Part.makeCompound(shapes).exportStep(r"/Users/cenkbelit/Desktop/Freecad_Desinge_Engine/gemma4_freecad_project/cad_outputs_al6061_nema23/model_output.step")
print("EXPORT_OK")
