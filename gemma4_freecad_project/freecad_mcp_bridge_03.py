import json, math, re, subprocess, requests
from pathlib import Path
from rule_engine_01 import enrich_prompt, find_entry, MATERIALS_DB, MOTORS_DB, normalize_radius

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "gemma4-freecad:latest"
FREECAD_CMD = "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd"  # macOS yolu

SYSTEM_PROMPT = (
    "Sen Kıdemli Mekanik Tasarım, Mukavemet ve FreeCAD 1.0+ Mühendisi AI'sın. "
    "<thought> bloğunda geometri, kinematik, sürtünme, yerçekimi/atalet, Lewis eğilme, "
    "Hertz temas, termal, yorulma ve tolerans hesaplarını adım adım yap. "
    "Ardından hatasız FreeCAD Python kodu ve MCP tool-call JSON üret."
)

def extract_planetary_params(content: str, raw_user_prompt: str) -> dict:
    """Model çıktısındaki JSON veya <thought> metninden gezegen dişli parametrelerini okur."""
    params = {}

    json_match = re.search(r"```json\s*(.*?)```", content, re.S)
    if json_match:
        try:
            data = json.loads(json_match.group(1))
            args = data.get("arguments", data)
            for src, dst in (
                ("z_sun", "z_sun"), ("Z_sun", "z_sun"),
                ("z_planet", "z_planet"), ("Z_planet", "z_planet"),
                ("z_ring", "z_ring"), ("Z_ring", "z_ring"),
                ("module", "m"), ("m", "m"),
                ("thickness", "thickness"), ("b", "thickness"),
                ("backlash", "backlash"),
                ("n_planets", "n_planets"),
                ("shaft_d", "shaft_d"), ("bore_d", "shaft_d"),
                ("wall", "wall"),
            ):
                if src in args and args[src] is not None:
                    params[dst] = float(args[src])
        except Exception:
            pass

    def grab(pattern, cast=float):
        m = re.search(pattern, content, re.I)
        return cast(m.group(1).replace(",", ".")) if m else None

    params.setdefault("z_sun", grab(r"Z_sun\s*=\s*(\d+)", int))
    params.setdefault("z_planet", grab(r"Z_planet\s*=\s*(\d+)", int))
    params.setdefault("z_ring", grab(r"Z_ring\s*=\s*(\d+)", int))
    params.setdefault("m", grab(r"mod[üu]l\s*(?:m\s*)?=\s*(\d+(?:[\.,]\d+)?)"))
    params.setdefault("thickness", grab(r"di[şs]\s+geni[şs]li[ğg]i\s*(?:\(b\)\s*)?b?\s*=\s*(\d+(?:[\.,]\d+)?)"))
    params.setdefault("backlash", grab(r"backlash\s*=\s*(\d+(?:[\.,]\d+)?)"))

    mat = find_entry(raw_user_prompt, MATERIALS_DB)
    motor = find_entry(raw_user_prompt, MOTORS_DB)
    target_r = normalize_radius(raw_user_prompt)

    z_sun = int(params.get("z_sun") or 18)
    z_planet = int(params.get("z_planet") or 18)
    z_ring = int(params.get("z_ring") or (z_sun + 2 * z_planet))

    # Gezegen dişli eş eksenlilik kuralı: Z_ring = Z_sun + 2 * Z_planet
    if z_ring != z_sun + 2 * z_planet:
        if (z_ring - z_sun) > 0 and (z_ring - z_sun) % 2 == 0:
            z_planet = (z_ring - z_sun) // 2
        else:
            z_ring = z_sun + 2 * z_planet

    m_val = float(params.get("m") or 2.0)
    wall = round(float(params.get("wall") or max(4.0, (mat or {}).get("min_wall_mm", 1.5) * 3.0)), 2)
    if target_r is not None:
        # Hedef dış yarıçap: r_outer = m * (z_ring/2 + 1.25) + wall
        r_outer_est = m_val * (z_ring / 2.0 + 1.25) + wall
        if abs(r_outer_est - target_r) / target_r > 0.25:
            m_val = round(max(0.5, (target_r - wall) / (z_ring / 2.0 + 1.25)), 2)

    thickness = float(params.get("thickness") or max(8.0, min(25.0, round(m_val * 8.0, 1))))
    backlash = float(params.get("backlash") or (mat or {}).get("backlash_mm", 0.16))
    shaft_d = float(params.get("shaft_d") or (motor or {}).get("shaft_d_mm", 5.8))

    # Montaj şartı: (Z_sun + Z_ring) / n_planets tam sayı olmalı
    n_planets = 3
    if (z_sun + z_ring) % 4 == 0:
        # Komşuluk kontrolü: 2*r_tip_p < 2*center_dist*sin(pi/4)
        c_dist = m_val * (z_sun + z_planet) / 2.0
        if (z_planet + 2) * m_val < 2.0 * c_dist * math.sin(math.pi / 4.0) - 0.5:
            n_planets = 4
    elif (z_sun + z_ring) % 3 != 0:
        n_planets = 2

    return {
        "z_sun": z_sun,
        "z_planet": z_planet,
        "z_ring": z_ring,
        "m": m_val,
        "thickness": thickness,
        "backlash": backlash,
        "wall": wall,
        "n_planets": n_planets,
        "shaft_d": shaft_d,
        "bore_d": round(shaft_d + 0.15, 2),
        "d_flat": round(shaft_d * 0.85, 2),
    }


def build_deterministic_planetary_script(p: dict, fcstd_file: Path, step_file: Path) -> str:
    return f"""import FreeCAD as App
import Part
import math

def involute_gear_solid(z, m, thickness, internal=False, bore_d=0.0, d_flat=0.0,
                        backlash=0.15, wall=8.0, n_flank=8):
    alpha = math.radians(20.0)
    r_p = m * z / 2.0
    r_b = r_p * math.cos(alpha)
    inv = lambda phi: math.tan(phi) - phi
    theta_p = inv(alpha)

    if internal:
        # İç dişlide kesilen poligon "boşluk (cavity)" şeklidir:
        # r_tip < r_root; boşluk yarı açısı r_tip'te en geniş, r_root'ta en dardır.
        r_tip = r_p - m
        r_root = r_p + 1.25 * m
        r_outer = r_root + wall
        r_start, r_end = max(r_b, r_tip), r_root
        half_angle_pitch = math.pi / (2.0 * z) + backlash / (2.0 * r_p)
    else:
        r_tip = r_p + m
        r_root = max(r_p - 1.25 * m, r_b * 0.95)
        r_outer = r_tip
        r_start, r_end = r_root, r_tip
        half_angle_pitch = math.pi / (2.0 * z) - backlash / (2.0 * r_p)

    # r_start -> r_end yönünde tekil yanak profili
    flank = []
    for j in range(n_flank):
        t = j / (n_flank - 1) if n_flank > 1 else 0.0
        r = r_start + (r_end - r_start) * t
        if r >= r_b:
            phi_r = math.acos(min(1.0, r_b / r))
            ha = half_angle_pitch + theta_p - inv(phi_r)
        else:
            ha = half_angle_pitch
        ha = max(0.0005, min(math.pi / z - 0.0005, ha))
        flank.append((r, ha))

    # Açısal olarak kesinlikle monoton nokta sırası (kendini kesen X şekli oluşmaz!)
    pts = []
    for i in range(z):
        base = 2.0 * math.pi * i / z
        if internal:
            # Boşluk sınırını r_tip (base-ha) -> r_root (base-ha) -> r_root (base+ha) -> r_tip (base+ha)
            # şeklinde dolaş, sonra bir sonraki diş ucuna geçmeden r_tip yayını kapat.
            for r, ha in flank:
                pts.append((r * math.cos(base - ha), r * math.sin(base - ha)))
            for r, ha in reversed(flank):
                pts.append((r * math.cos(base + ha), r * math.sin(base + ha)))
            pts.append((r_tip * math.cos(base + math.pi / z), r_tip * math.sin(base + math.pi / z)))
        else:
            # Dış diş profilini r_root (base-ha) -> r_tip (base-ha) -> r_tip (base+ha) -> r_root (base+ha)
            # şeklinde dolaş, sonra bir sonraki diş dibi ortasına geç.
            for r, ha in flank:
                pts.append((r * math.cos(base - ha), r * math.sin(base - ha)))
            for r, ha in reversed(flank):
                pts.append((r * math.cos(base + ha), r * math.sin(base + ha)))
            pts.append((r_root * math.cos(base + math.pi / z), r_root * math.sin(base + math.pi / z)))

    vectors = [App.Vector(x, y, 0) for x, y in pts]
    vectors.append(vectors[0])
    solid = Part.Face(Part.makePolygon(vectors)).extrude(App.Vector(0, 0, thickness))

    if internal:
        solid = Part.makeCylinder(r_outer, thickness).cut(solid)
    elif bore_d > 0:
        solid = solid.cut(Part.makeCylinder(bore_d / 2.0, thickness))
        if d_flat > 0:
            box = Part.makeBox(bore_d, bore_d, thickness, App.Vector(-bore_d / 2.0, d_flat / 2.0, 0))
            solid = solid.cut(box)
    return solid

doc = App.newDocument("PlanetaryGearbox")
z_sun = {p["z_sun"]}
z_planet = {p["z_planet"]}
z_ring = {p["z_ring"]}
m = {p["m"]}
thickness = {p["thickness"]}
backlash = {p["backlash"]}
wall = {p["wall"]}
n_planets = {p["n_planets"]}
bore_d = {p["bore_d"]}
d_flat = {p["d_flat"]}
pin_d = max(4.0, round(m * z_planet * 0.25, 2))

sun_obj = doc.addObject("Part::Feature", "Sun_Gear")
sun_obj.Shape = involute_gear_solid(z_sun, m, thickness, internal=False,
                                    bore_d=bore_d, d_flat=d_flat, backlash=backlash)

center_dist = m * (z_sun + z_planet) / 2.0
for k in range(n_planets):
    ang = 2.0 * math.pi * k / n_planets
    pl = involute_gear_solid(z_planet, m, thickness, internal=False,
                             bore_d=pin_d + 0.2, d_flat=0.0, backlash=backlash)
    # Diş faz hizalaması (planet diş boşluğunun güneş dişine oturması için)
    phase_deg = math.degrees(ang) * (1.0 + z_sun / float(z_planet))
    if z_planet % 2 == 0:
        phase_deg += 180.0 / z_planet
    pl.Placement.Rotation = App.Rotation(App.Vector(0, 0, 1), phase_deg)
    pl.Placement.Base = App.Vector(center_dist * math.cos(ang), center_dist * math.sin(ang), 0)
    obj = doc.addObject("Part::Feature", f"Planet_{{k+1}}")
    obj.Shape = pl

ring_obj = doc.addObject("Part::Feature", "Ring_Gear")
ring_shape = involute_gear_solid(z_ring, m, thickness, internal=True,
                                 backlash=backlash, wall=wall)
if z_planet % 2 == 0:
    ring_shape.Placement.Rotation = App.Rotation(App.Vector(0, 0, 1), 180.0 / z_ring)
ring_obj.Shape = ring_shape

carrier_th = max(3.0, round(thickness * 0.35, 2))
carrier = Part.makeCylinder(center_dist + pin_d, carrier_th, App.Vector(0, 0, -carrier_th))
carrier = carrier.cut(Part.makeCylinder((bore_d / 2.0) + 1.0, carrier_th, App.Vector(0, 0, -carrier_th)))
for k in range(n_planets):
    ang = 2.0 * math.pi * k / n_planets
    pin = Part.makeCylinder(pin_d / 2.0, thickness + carrier_th,
                            App.Vector(center_dist * math.cos(ang), center_dist * math.sin(ang), -carrier_th))
    carrier = carrier.fuse(pin)
c_obj = doc.addObject("Part::Feature", "Planet_Carrier")
c_obj.Shape = carrier

doc.recompute()
doc.saveAs(r"{fcstd_file}")
shapes = [o.Shape for o in doc.Objects if hasattr(o, "Shape") and not o.Shape.isNull()]
if shapes:
    Part.makeCompound(shapes).exportStep(r"{step_file}")
print("EXPORT_OK")
"""


def run_freecad_script(script_file: Path):
    return subprocess.run([FREECAD_CMD, str(script_file)], capture_output=True, text=True)


def ask_cad_engineer(raw_user_prompt: str, export_dir: str = "./cad_outputs"):
    enriched = enrich_prompt(raw_user_prompt)
    payload = {
        "model": MODEL_NAME,
        "stream": False,
        "options": {
            "temperature": 0.1,
            "top_p": 0.9,
            "num_ctx": 4096,
        },
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": enriched},
        ],
    }
    resp = requests.post(OLLAMA_URL, json=payload, timeout=300)
    resp.raise_for_status()
    content = resp.json()["message"]["content"]
    print(content)

    out_path = Path(export_dir).resolve()
    out_path.mkdir(parents=True, exist_ok=True)
    (out_path / "response.md").write_text(content, encoding="utf-8")

    fcstd_file = out_path / "model_output.FCStd"
    step_file = out_path / "model_output.step"

    # 1) Önce modelin kendi ürettiği Python kodunu dene
    code_match = re.search(r"```python\s*(.*?)```", content, re.S)
    if code_match:
        cad_script = code_match.group(1) + f"""
import Part
doc.saveAs(r"{fcstd_file}")
shapes = [o.Shape for o in doc.Objects if hasattr(o, "Shape") and not o.Shape.isNull()]
if shapes:
    Part.makeCompound(shapes).exportStep(r"{step_file}")
print("EXPORT_OK")
"""
        script_file = out_path / "generated.py"
        script_file.write_text(cad_script, encoding="utf-8")
        res = run_freecad_script(script_file)
        if "EXPORT_OK" in res.stdout and fcstd_file.exists() and step_file.exists():
            print(f"[✓] 3D Model hazır (LLM kodu): {fcstd_file} ve {step_file}")
            return
        print(f"[!] LLM Python kodu hata verdi, deterministik builder devreye giriyor:\n", (res.stderr or res.stdout).strip())
    else:
        print("[!] Yanıtta Python kodu bulunamadı, deterministik builder devreye giriyor.")

    # 2) Deterministik parametrik gezegen dişli builder fallback
    params = extract_planetary_params(content, raw_user_prompt)
    fallback_file = out_path / "fallback_planetary.py"
    fallback_file.write_text(build_deterministic_planetary_script(params, fcstd_file, step_file), encoding="utf-8")
    res = run_freecad_script(fallback_file)
    if "EXPORT_OK" in res.stdout and fcstd_file.exists() and step_file.exists():
        print(f"[✓] Parametreler: {json.dumps(params, ensure_ascii=False)}")
        print(f"[✓] 3D Model hazır (deterministik builder): {fcstd_file} ve {step_file}")
    else:
        print(f"[!] Deterministik FreeCAD hatası ({fallback_file}):\n", res.stderr or res.stdout)

if __name__ == "__main__":
    ask_cad_engineer("Robot kolu için yarıçapı 8 cm olan, 4:1 oranında tork arttıran CF-PETG gezegen dişli sistemi oluştur, motor MG996R.")