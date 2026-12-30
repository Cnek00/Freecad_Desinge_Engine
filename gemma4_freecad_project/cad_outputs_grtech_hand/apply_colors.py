# FreeCAD Python Konsolunda çalıştır:
# exec(open(r"/Users/cenkbelit/Desktop/Freecad_Desinge_Engine/gemma4_freecad_project/cad_outputs_grtech_hand/apply_colors.py").read())
import FreeCADGui as Gui

doc = Gui.ActiveDocument
if doc is not None:
    for o in doc.Document.Objects:
        vo = doc.getObject(o.Name)
        if vo is None:
            continue
        if o.Name.startswith("Armor_"):
            vo.ShapeColor = (0.87, 0.88, 0.90)   # Satin beyaz/açık gri zırh
        elif o.Name.startswith("Accent_"):
            vo.ShapeColor = (0.72, 0.50, 0.24)   # Fırçalanmış bronz/bakır halka
        elif o.Name.startswith("Frame_"):
            vo.ShapeColor = (0.16, 0.17, 0.19)   # Koyu titanyum/gunmetal mekanik iç yapı
        vo.LineColor = (0.08, 0.09, 0.10)
        vo.DisplayMode = "Shaded"
    doc.ActiveView.fitAll()
    print("[✓] GR-TECH iki tonlu materyal renkleri uygulandı.")
