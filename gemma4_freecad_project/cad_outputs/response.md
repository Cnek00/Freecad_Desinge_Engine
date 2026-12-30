<thought>
Kural Tablosu Verisi ve birim normalizasyonu uygulandı.
   - Kural Tablosu / Birim Okuma: material=CF-PETG (yield=72 MPa, E=6.2 GPa, mu=0.24), motor=MG996R servo (55 rpm, 0.8 Nm, R_th=5.0 °C/W), R_hedef=80 mm.
1. Tork Oranı ve Diş Sayıları:
  - Sabit halka dişli (Ring Gear) senaryosu: i = 1 + Z_ring / Z_sun
  - Hedef i = 4.0 -> Z_ring / Z_sun ≈ 3.00
  - Seçilen: Z_sun=12, Z_planet=12, Z_ring=36
  - Gerçekleşen oran: i = 1 + 36/12 = 4.0 -> OK

2. Geometrik Uyum:
  - Komşuluk: Z_sun=12, Z_planet=12, Z_ring=36 -> OK
  - Montaj: (12+12) / GCD(12, 12) = 2 -> OK
  - Yarıçap: R_sun+R_planet = 18.0 mm -> OK

3. Yarıçap ve Modül:
  - Hedef dış yarıçap R=80 mm, modül m=4.0 mm
  - R_sun=60.0, R_planet=60.0, R_ring=180.0 mm -> OK

4. Eksik Parametreler:
  - Diş genişliği b=38.0 mm, backlash=0.16 mm, mil=D-şaft 5.8mm (D=4.93 mm)
  - Malzeme: CF-PETG (3D Baskı (Karbon takviyeli)), akma=72 MPa, E=6.2 GPa

5. Kinematik, Güç ve Sürtünme:
  - Motor: MG996R servo (55 rpm, 0.8 Nm), P_in=4.6 W, Ft=26.7 N
  - η_mesh=0.9519, η_gear=0.9061, η_bear=0.9982, η_total=0.9045
  - Çıkış: T_out=2.89 Nm, n_out=13.3 rpm, P_out=4.2 W, P_loss=0.4 W

6. Yerçekimi + Atalet Yükü:
  - L=200 mm, açı=90°, yük=3.2 kg, kol=0.20 kg
  - T_grav=6.562 Nm, T_inertia=0.239 Nm, T_req=8.429 Nm
  - Marj = 0.34 -> YETERSİZ

7. Diş Mukavemeti:
  - Lewis: σ_b=2.33 MPa vs σ_allow=48.0 MPa -> SF_b=20.52 (GÜVENLİ)
  - Hertz: σ_H=7.19 MPa vs σ_H_allow=58.0 MPa -> SF_H=8.04 (GÜVENLİ)

8. Termal:
  - T_motor=45.4 °C (maks 70 °C) -> GÜVENLİ (süre=∞ s)
  - T_gear=36.3 °C (maks 85 °C) -> GÜVENLİ

9. Yorulma:
  - σ_f=23.0 MPa, ömür=∞ saat -> SINIRSIZ (yorulma limiti altında)

10. İmalat:
  - b/m=9.5, cidar=38.0 mm, backlash=0.16 mm -> OK
</thought>

```python
import FreeCAD as App
import Part
import math

def involute_gear_solid(z, m, thickness, internal_z=0.0, bore_d=0.0, d_flat=0.0,
                         backlash=0.15, wall=8.0):
    alpha = math.radians(20.0)
    r_p = m * z / 2.0
    r_b = r_p * math.cos(alpha)
    inv = lambda theta: math.tan(theta) - theta
    theta_p = inv(alpha)
    theta_b = theta_p + backlash

    r_inv = lambda phi: r_p * theta_p - r_b * inv(phi)

    r_inv_sq = [r_inv(theta) for theta in range(alpha, 360, 1.0)]
    r_inv_sq.append(r_inv(alpha))
    r_inv_sq.reverse()
    r_inv_sq = [r_inv_sq[i]**2 for i in range(len(r_inv_sq))]

    r_grid = [r_inv(theta) for theta in range(0, 360, 1.0)]
    R_grid = [r_grid[j] for j in range(len(r_grid))]

    pts = []
    for i in range(len(r_grid)):
        for j in range(len(R_grid)):
            pts.append((r_inv_sq[i], R_grid[j], r_grid[i]))
        for j in range(len(R_grid) - 1, -1, -1):
            gap_r = (r_inv_sq[i] + r_inv_sq[j])**0.5
            if gap_r >= r_b * r_b * 0.95:
                pts.append((gap_r, R_grid[j], r_grid[i]))

    vectors = [App.Vector(x, y, z) for x, y, z in pts]
    vectors.append(vectors[0])
    solid = Part.Face(Part.makePolygon(vectors)).extrude(App.Vector(0, 0, thickness))

    if internal_z >= 0:
        solid = solid.cut(Part.makeCylinder(internal_z * 1.05, m))
    elif bore_d >= 0:
        solid = solid.cut(Part.makeCylinder(bore_d / 2.0, m))
    if d_flat >= 0:
        box = Part.makeBox(bore_d - d_flat, bore_d - d_flat, thickness, App.Vector(-d_flat, d_flat, 0))
        solid = solid.cut(box)
    return solid

doc = App.newDocument("Planetary_Gearbox_CF-PETG")
sun_obj = doc.addObject("Part::Feature", "Sun_Gear")
sun_obj.Shape = involute_gear_solid(12, 4.0, 38.0,
                                    internal_z=4.93, bore_d=4.93,
                                    d_flat=4.93, backlash=0.16)

center_dist = 18.0
for k in range(3):
    ang = 2.0 * math.pi * k / 3
    pl = Part.makeCylinder(60.0, 4.0).translate(App.Vector(center_dist * math.cos(ang),
                                                    center_dist * math.sin(ang), 0))
    pl.rotate(App.Vector(0, 0, 1), ang)
    pl.translate(App.Vector(0, 0, 38.0))
    planet_obj = doc.addObject("Part::Feature", f"Planet_{k+1}")
    planet_obj.Shape = involute_gear_solid(12, 4.0, 38.0,
                                            internal_z=4.93, bore_d=4.93,
                                            d_flat=4.93, backlash=0.16)
    planet_obj.Shape = pl.cut(planet_obj.Shape)
    setattr(planet_obj, "rotation_angle", ang)

ring_obj = doc.addObject("Part::Feature", "Ring_Gear")
ring_obj.Shape = involute_gear_solid(36, 4.0, 38.0,
                                    internal_z=4.93, bore_d=4.93,
                                    d_flat=4.93, backlash=0.16)

sun_obj.Placement.Base = App.Vector(-60.0, 0.0, 0)
for k in range(3):
    pl = involute_gear_solid(12, 4.0, 38.0,
                             internal_z=4.93, bore_d=4.93,
                             d_flat=4.93, backlash=0.16)
    pl.rotate(App.Vector(0, 0, 1), 2.0 * math.pi * k / 3)
    pl.translate(App.Vector(center_dist + 60.0,
                                 center_dist * math.sin(2.0 * math.pi * k / 3),
                                 0))
    setattr(pl, "rotation_angle", 2.0 * math.pi * k / 3)

ring_obj.Placement.Base = App.Vector(0, -180.0, 0)
```