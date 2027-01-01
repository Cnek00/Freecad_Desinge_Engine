# FreeCAD Python Konsolunda çalıştır:
# exec(open(r"/Users/cenkbelit/Desktop/Freecad_Desinge_Engine/gemma4_freecad_project/cad_outputs_angel_vase/apply_colors.py").read())
import FreeCADGui as Gui

doc = Gui.ActiveDocument
if doc is not None:
    for o in doc.Document.Objects:
        vo = doc.getObject(o.Name)
        if vo is None:
            continue
        vo.ShapeColor = (0.96, 0.95, 0.93)   # Sedefli inci beyazı seramik
        vo.LineColor = (0.72, 0.70, 0.67)
        vo.DisplayMode = "Shaded"
    doc.ActiveView.viewFront()
    doc.ActiveView.fitAll()
    print("[✓] Sedefli beyaz melek vazo görünümü uygulandı!")
