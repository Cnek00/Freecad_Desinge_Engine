# FreeCAD Python Konsolunda çalıştır:
# exec(open(r"/Users/cenkbelit/Desktop/Freecad_Desinge_Engine/humanoid_right_arm/outputs/01_shoulder_assembly/apply_colors.py").read())
import FreeCADGui as Gui

doc = Gui.ActiveDocument
if doc is not None:
    for o in doc.Document.Objects:
        vo = doc.getObject(o.Name)
        if vo is None:
            continue
        if o.Name.endswith("_CFPETG"):
            vo.ShapeColor = (0.14, 0.15, 0.17)   # Mat siyah CF-PETG
        elif o.Name.endswith("_Al6061"):
            vo.ShapeColor = (0.76, 0.78, 0.82)   # Fırçalanmış Al6061
        elif o.Name.endswith("_C45"):
            vo.ShapeColor = (0.42, 0.45, 0.49)   # C45 çelik / rulman
        vo.LineColor = (0.06, 0.06, 0.07)
        vo.DisplayMode = "Shaded"
    doc.ActiveView.viewIsometric()
    doc.ActiveView.fitAll()
    print("[✓] Omuz alt montajı renkleri uygulandı.")
