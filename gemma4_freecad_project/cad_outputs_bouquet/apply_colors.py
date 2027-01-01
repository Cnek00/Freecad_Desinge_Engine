# FreeCAD Python Konsolunda çalıştır:
# exec(open(r"/Users/cenkbelit/Desktop/Freecad_Desinge_Engine/gemma4_freecad_project/cad_outputs_bouquet/apply_colors.py").read())
import FreeCADGui as Gui

COLORS = {
    "Rose_Red": (0.78, 0.10, 0.18),      # Koyu kırmızı gül
    "Rose_Pink": (0.94, 0.56, 0.66),     # Pudra pembe gül
    "Rose_Coral": (0.95, 0.44, 0.34),    # Mercan gül
    "Tulip_Yellow": (0.96, 0.80, 0.16),  # Altın sarısı lale
    "Tulip_Purple": (0.56, 0.34, 0.78),  # Lavanta moru lale
    "Daisy_Right_Front_Petals": (0.97, 0.97, 0.98),
    "Daisy_Left_Front_Petals": (0.97, 0.97, 0.98),
    "_Center": (0.96, 0.72, 0.08),       # Güneş sarısı çiçek göbeği
    "_Calyx": (0.16, 0.42, 0.20),        # Koyu yeşil çanak
    "Stems_Bundle": (0.17, 0.45, 0.22),  # Doğal yeşil saplar
    "Foliage_Leaves": (0.22, 0.54, 0.26),# Canlı yaprak yeşili
    "Bouquet_Paper_Wrap": (0.92, 0.86, 0.76),  # Kraft / krem buket kağıdı
    "Ribbon_": (0.64, 0.12, 0.24),       # Bordo saten kurdele ve fiyonk
}

doc = Gui.ActiveDocument
if doc is not None:
    for o in doc.Document.Objects:
        vo = doc.getObject(o.Name)
        if vo is None:
            continue
        for key, color in COLORS.items():
            if key in o.Name:
                vo.ShapeColor = color
                break
        vo.LineColor = (0.18, 0.18, 0.20)
        vo.DisplayMode = "Shaded"
    doc.ActiveView.viewIsometric()
    doc.ActiveView.fitAll()
    print("[✓] Buket renkleri uygulandı!")
