# FreeCAD Python Konsolunda çalıştır:
# exec(open(r"/Users/cenkbelit/Desktop/Freecad_Desinge_Engine/gemma4_freecad_project/cad_outputs_angel_organizer/apply_colors.py").read())
import FreeCADGui as Gui

doc = Gui.ActiveDocument
if doc is not None:
    for o in doc.Document.Objects:
        vo = doc.getObject(o.Name)
        if vo is None:
            continue
        if o.Name.startswith("Gold_"):
            vo.ShapeColor = (0.86, 0.72, 0.42)   # Şampanya altını vurgular
            vo.LineColor = (0.55, 0.44, 0.22)
        else:
            vo.ShapeColor = (0.94, 0.91, 0.87)   # Sıcak inci kremi seramik
            vo.LineColor = (0.62, 0.58, 0.53)
        vo.DisplayMode = "Shaded"
    doc.ActiveView.viewIsometric()
    doc.ActiveView.fitAll()
    print("[✓] Melekli makyaj organizeri renkleri uygulandı (inci kremi + şampanya altını)!")
