<thought>
Kural Tablosu Verisi prompt içinden okunacak.
   - Kural Tablosu / Birim Okuma: material=Al6061 (yield=276 MPa, E=69.0 GPa, mu=0.2), motor=NEMA23 step motor (600 rpm, 1.2 Nm, R_th=3.0 °C/W), R_hedef=60.0 mm.
1. Tork Oranı ve Diş Sayıları:
  - Sabit halka dişli (Ring Gear) senaryosu: i = 1 + Z_ring / Z_sun
  - Hedef i = 5 -> Z_ring / Z_sun ≈ 4 tam sayı
  - Seçilen: Z_sun=24, Z_planet=36, Z_ring=96
  - Gerçekleşen oran: i = 1 + 96 / 24 = 5:1 (hata 0.0)

2. Geometrik Uyum:
  - Komşuluk: 1 (True)
  - Yarı toplam: Z_sun+Z_planet+Z_ring / 2 = 84 tam sayı (True)
  - Boşluk: 13.8 mm > 0

3. Yarıçap ve Modül:
  - Hedef dış yarıçap R=60 mm, modül m=1.25 mm
  - R_sun=33.0 mm, R_planet=45.0 mm, R_ring=55.0 mm
  - Komşuluk payı: 11.3 mm

4. Eksik Parametreler:
  - Diş genişliği b=12.0 mm, backlash=0.06 mm, mil=D-şaft 8.0mm (D=6.8 mm)
  - Malzeme: Al6061 (CNC İşleme), akma=276 MPa, E=69.0 GPa

5. Kinematik, Güç ve Sürtünme:
  - Motor: NEMA23 step motor (600 rpm, 1.2 Nm), P_in=75.4 W, Ft=72.0 N
  - η_mesh=0.9853, η_gear=0.9708, η_bear=0.9996, η_total=0.9704
  - Çıkış: T_out=5.82 Nm, n_out=119.9 rpm, P_out=73.2 W, P_loss=2.2 W

6. Yerçekimi + Atalet Yükü:
  - L=200 mm, açı=60°, yük=3.5 kg, kol=0.20 kg
  - T_grav=6.098 Nm, T_inertia=1.924 Nm, T_req=10.226 Nm
  - Marj = 0.57 -> YETERSİZ

7. Diş Mukavemeti:
  - Lewis: σ_b=16.02 MPa vs σ_allow=184.0 MPa -> SF_b=11.50 (GÜVENLİ)
  - Hertz: σ_H=80.29 MPa vs σ_H_allow=220.0 MPa -> SF_H=2.74 (GÜVENLİ)

8. Termal:
  - T_motor=84.3 °C (maks 100 °C) -> GÜVENLİ (süre=∞ s)
  - T_gear=40.6 °C (maks 150 °C) -> GÜVENLİ

9. Yorulma:
  - σ_f=96.6 MPa, N=∞ çevrim, ömür=∞ saat -> SINIRSIZ (yorulma limiti altında)

10. İmalat:
  - b/m=9.6, cidar=12.0 mm, backlash=0.06 mm -> OK
</thought>

```python
import FreeCAD as App
import Part
import math

def involute_gear_solid(z, m, thickness, internal_z=0, bore_d=0.0, d_flat=0.0,
                         backlash=0.15, wall=8.0):
    alpha = math.radians(20.0)
    r_p = m * z / 2.0
    r_b = r_p * math.cos(alpha)
    inv = lambda theta: math.tan(theta) - theta
    theta_p = inv(alpha)
    theta_b = theta_p + backlash

    r_theta = lambda theta: r_p * theta / theta_p
    r_inv = lambda phi: r_theta(theta_b + phi)

    r_tip, r_root = r_inv(0), r_inv(alpha)
    r_gap = r_root - r_tip

    r_vec = lambda theta: (r_inv(theta), r_theta(theta))
    pts = [r_vec(t) for t in np.linspace(0, 2*math.pi, 36)]
    vectors = [App.Vector(x, y, z).FromCartesian(r, r_inv) for r_inv, r in zip(pts, pts)]
    solid_pts = [vectors[i] + vectors[i+1]]
    solid_pts.append(solid_pts[0])
    solid = Part.Face(Part.makePolygon(solid_pts)).extrude(App.Vector(0, 0, thickness))

    if internal_z > 0:
        solid = Part.cut(solid, Part.makeCylinder(internal_z * z / 2.0, thickness))
    elif bore_d > 0:
        solid = Part.cut(solid, Part.makeCylinder(bore_d / 2.0, thickness))
    elif d_flat > 0:
        box = Part.makeBox(r_tip + r_gap, r_tip + r_gap, thickness, App.Vector(-d_flat, 0, 0))
        solid = Part.cut(solid, box)
    return solid

doc = App.newDocument("Planetary_Gearbox")

sun_obj = doc.addObject("Part::Feature", "Sun_Gear")
sun_obj.Shape = involute_gear_solid(24, 1.25, 12.0,
                                    internal_z=0, bore_d=6.8,
                                    d_flat=6.8, backlash=0.06)

center_dist = (33.0 + 45.0) / 2.0
pl_obj = doc.addObject("Part::Feature", "Planet_Gear")
pl_obj.Shape = involute_gear_solid(36, 1.25, 12.0,
                                    internal_z=0, bore_d=1.25,
                                    d_flat=1.0, backlash=0.06)

ring_obj = doc.addObject("Part::Feature", "Ring_Gear")
ring_obj.Shape = involute_gear_solid(96, 1.25, 12.0,
                                    internal_z=13.8, bore_d=2.0,
                                    d_flat=1.6, backlash=0.06)

all_gears = [sun_obj.Shape, pl_obj.Shape, ring_obj.Shape]
solid_gears = Part.makeBox(center_dist - (33.0 + 45.0) / 2.0,
                          center_dist - (33.0 + 45.0) / 2.0,
                          33.0,
                          all_gears[0].BoundBox.Min,
                          all_gears[0].BoundBox.Max)
solid_gears = solid_gears.cut(sun_obj.Shape)
solid_gears = solid_gears.cut(pl_obj.Shape)
solid_gears = solid_gears.cut(ring_obj.Shape)

arr = [sun_obj, pl_obj, ring_obj]
for i, obj in enumerate(arr):
    solid_gears = solid_gears.cut(obj.Shape)
    obj.Shape = solid_gears

doc.recompute()
```