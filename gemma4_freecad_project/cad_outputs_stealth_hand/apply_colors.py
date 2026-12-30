# FreeCAD Python Konsolunda çalıştır:
# exec(open(r"/Users/cenkbelit/Desktop/Freecad_Desinge_Engine/gemma4_freecad_project/cad_outputs_stealth_hand/apply_colors.py").read())
import FreeCADGui as Gui

doc = Gui.ActiveDocument
if doc is not None:
    for o in doc.Document.Objects:
        vo = doc.getObject(o.Name)
        if vo is None:
            continue
        if o.Name.startswith("Armor_"):
            vo.ShapeColor = (0.24, 0.25, 0.27)   # Mat antrasit / koyu gunmetal zırh
        elif o.Name.startswith("Pad_"):
            vo.ShapeColor = (0.64, 0.67, 0.71)   # Fırçalanmış gümüş/titanyum pedler
        elif o.Name.startswith("Frame_"):
            vo.ShapeColor = (0.09, 0.10, 0.11)   # Mat siyah iç şasi ve eklemler
        vo.LineColor = (0.04, 0.04, 0.05)
        vo.DisplayMode = "Shaded"
    doc.ActiveView.viewRear()
    doc.ActiveView.fitAll()
    print("[✓] Stealth 3 tonlu titanyum/antrasit materyal renkleri uygulandı.")
