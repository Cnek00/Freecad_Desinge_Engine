# FreeCAD Python Konsolunda çalıştır:
# exec(open(r"/Users/cenkbelit/Desktop/Freecad_Desinge_Engine/gemma4_freecad_project/cad_outputs_art_nouveau_wave/apply_colors.py").read())
import FreeCADGui as Gui

doc = Gui.ActiveDocument
if doc is not None:
    for o in doc.Document.Objects:
        vo = doc.getObject(o.Name)
        if vo is None:
            continue
        vo.ShapeColor = (0.94, 0.91, 0.85)   # Mat fildişi / kemik seramik
        vo.LineColor = (0.68, 0.64, 0.58)
        vo.DisplayMode = "Shaded"
    doc.ActiveView.viewFront()
    doc.ActiveView.fitAll()
    print("[✓] Mat fildişi Art Nouveau görünümü uygulandı!")
