import FreeCAD as App
import Part
import math

doc = App.newDocument("Gearbox_Housing_Assembly")

ring_outer_r = 65.5625
gear_thickness = 12.0
radial_clearance = 0.25
axial_clearance = 1.5
shell_wall = 5.0
flange_width = 14.0
flange_thickness = 6.0
front_bolt_count = 6
m5_d = 5.5
output_bore_d = 28.0

inner_r = ring_outer_r + radial_clearance
outer_r = inner_r + shell_wall
flange_r = outer_r + flange_width
cavity_h = gear_thickness + 2.0 * axial_clearance
front_bolt_circle_r = outer_r + flange_width / 2.0

# 1) Ana Dış Mahfaza (Silindirik Gövde + Ön Montaj Flanşı)
shell_outer = Part.makeCylinder(outer_r, cavity_h, App.Vector(0, 0, -axial_clearance))
shell_inner = Part.makeCylinder(inner_r, cavity_h + 2.0, App.Vector(0, 0, -axial_clearance - 1.0))
shell = shell_outer.cut(shell_inner)

# Ön flanş (çıkış tarafı: z = cavity_h - axial_clearance)
flange_z = gear_thickness + axial_clearance
flange_plate = Part.makeCylinder(flange_r, flange_thickness, App.Vector(0, 0, flange_z))
flange_bore = Part.makeCylinder(output_bore_d / 2.0, flange_thickness + 2.0, App.Vector(0, 0, flange_z - 1.0))
flange = flange_plate.cut(flange_bore)

# Ön flanş M5 montaj delikleri
for k in range(front_bolt_count):
    ang = 2.0 * math.pi * k / front_bolt_count
    bx = front_bolt_circle_r * math.cos(ang)
    by = front_bolt_circle_r * math.sin(ang)
    hole = Part.makeCylinder(m5_d / 2.0, flange_thickness + 2.0, App.Vector(bx, by, flange_z - 1.0))
    flange = flange.cut(hole)

housing = shell.fuse(flange).removeSplitter()

# 2) Arka Kapak / Motor Montaj Plakası (NEMA23: 47.14 mm kare delik aralığı, Ø38.1 mm pilot)
rear_t = flange_thickness
rear_z = -axial_clearance - rear_t
rear_plate = Part.makeCylinder(flange_r, rear_t, App.Vector(0, 0, rear_z))

# NEMA23 merkez pilot deliği
pilot_d = 38.1 if "NEMA23" == "NEMA23" else 22.0
rear_plate = rear_plate.cut(Part.makeCylinder(pilot_d / 2.0, rear_t + 2.0, App.Vector(0, 0, rear_z - 1.0)))

# NEMA23 4x M5 motor bağlantı delikleri
bolt_pitch = 47.14 if "NEMA23" == "NEMA23" else 31.0
half_p = bolt_pitch / 2.0
for sx in (-1.0, 1.0):
    for sy in (-1.0, 1.0):
        hole = Part.makeCylinder(m5_d / 2.0, rear_t + 2.0, App.Vector(sx * half_p, sy * half_p, rear_z - 1.0))
        rear_plate = rear_plate.cut(hole)

# Arka kapak çevre bağlantı delikleri (gövde flanşı ile aynı M5 çemberi)
for k in range(front_bolt_count):
    ang = 2.0 * math.pi * k / front_bolt_count
    bx = front_bolt_circle_r * math.cos(ang)
    by = front_bolt_circle_r * math.sin(ang)
    hole = Part.makeCylinder(m5_d / 2.0, rear_t + 2.0, App.Vector(bx, by, rear_z - 1.0))
    rear_plate = rear_plate.cut(hole)

# Arka gövde kulakları (mahfaza ile arka kapağı cıvatalamak için arka flanş)
rear_flange = Part.makeCylinder(flange_r, rear_t, App.Vector(0, 0, -axial_clearance))
rear_flange = rear_flange.cut(Part.makeCylinder(inner_r, rear_t + 2.0, App.Vector(0, 0, -axial_clearance - 1.0)))
for k in range(front_bolt_count):
    ang = 2.0 * math.pi * k / front_bolt_count
    bx = front_bolt_circle_r * math.cos(ang)
    by = front_bolt_circle_r * math.sin(ang)
    rear_flange = rear_flange.cut(Part.makeCylinder(m5_d / 2.0, rear_t + 2.0, App.Vector(bx, by, -axial_clearance - 1.0)))

housing = housing.fuse(rear_flange).removeSplitter()

h_obj = doc.addObject("Part::Feature", "Outer_Housing_Flange")
h_obj.Shape = housing

r_obj = doc.addObject("Part::Feature", "Rear_Motor_Plate_NEMA23")
r_obj.Shape = rear_plate

doc.recompute()
print("=== HOUSING VALIDITY ===")
for o in (h_obj, r_obj):
    print(f"  {o.Name:28s}: valid={o.Shape.isValid()} volume={o.Shape.Volume:.1f} mm3")
print(f"  Inner radius : {inner_r:.2f} mm")
print(f"  Outer radius : {outer_r:.2f} mm")
print(f"  Flange radius: {flange_r:.2f} mm")
print(f"  Total height : {cavity_h + 2.0 * flange_thickness:.2f} mm")

doc.saveAs(r"/Users/cenkbelit/Desktop/Freecad_Desinge_Engine/gemma4_freecad_project/cad_outputs_al6061_nema23/housing_assembly.FCStd")
Part.makeCompound([h_obj.Shape, r_obj.Shape]).exportStep(r"/Users/cenkbelit/Desktop/Freecad_Desinge_Engine/gemma4_freecad_project/cad_outputs_al6061_nema23/housing_assembly.step")
print("EXPORT_OK")
