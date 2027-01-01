# FreeCAD Python Konsolunda çalıştır:
# exec(open(r"/Users/cenkbelit/Desktop/Freecad_Desinge_Engine/robot_arm_6dof/outputs/apply_colors.py").read())
import FreeCADGui as Gui

doc = Gui.ActiveDocument
if doc is not None:
    for o in doc.Document.Objects:
        vo = doc.getObject(o.Name)
        if vo is None:
            continue
        if o.Name.endswith("_ORANGE"):
            vo.ShapeColor = (0.92, 0.40, 0.10)   # Endüstriyel robot turuncusu
        elif o.Name.endswith("_Al6061"):
            vo.ShapeColor = (0.74, 0.77, 0.81)   # Al6061 alüminyum
        elif o.Name.endswith("_C45"):
            vo.ShapeColor = (0.38, 0.40, 0.45)   # C45 çelik / rulman
        else:
            vo.ShapeColor = (0.16, 0.17, 0.19)   # CF-PETG koyu gövde
        vo.LineColor = (0.05, 0.05, 0.06)
        vo.DisplayMode = "Shaded"
    doc.ActiveView.viewIsometric()
    doc.ActiveView.fitAll()
    print("[✓] 6-DOF endüstriyel robot kolu renkleri uygulandı!")
