# FreeCAD Python Konsolunda çalıştır:
# exec(open(r"/Users/cenkbelit/Desktop/Freecad_Desinge_Engine/humanoid_right_arm/outputs/full_arm/apply_colors.py").read())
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
