import json, re
from pathlib import Path

BASE_DIR = Path(__file__).parent
MATERIALS_DB = json.loads((BASE_DIR / "materials.json").read_text(encoding="utf-8"))
MOTORS_DB = json.loads((BASE_DIR / "motors.json").read_text(encoding="utf-8"))

def normalize_radius(text: str):
    """Yalnızca çap/yarıçap ifadelerini mm cinsinden yarıçapa çevirir."""
    pattern = r"(?:(dış\s*)?(yarıçap[ıi]?|çap[ıi]?)\s*[:=]?\s*)?(\d+(?:[\.,]\d+)?)\s*(mm|cm|m)\b(?:\s*(yarıçap\w*|çap\w*))?"
    for m in re.finditer(pattern, text, re.I):
        prefix_type = (m.group(2) or "").lower()
        suffix_type = (m.group(5) or "").lower()
        if not prefix_type and not suffix_type:
            continue
        val = float(m.group(3).replace(",", "."))
        unit = m.group(4).lower()
        if unit == "cm":
            val *= 10.0
        elif unit == "m":
            val *= 1000.0
        is_diameter = ("çap" in prefix_type or "çap" in suffix_type) and (
            "yarıçap" not in prefix_type and "yarıçap" not in suffix_type
        )
        return round(val / 2.0, 2) if is_diameter else round(val, 2)
    return None

def find_entry(text: str, db: dict):
    # Longer keys first so e.g. "CF-PETG" matches before "PETG"
    for key, val in sorted(db.items(), key=lambda kv: len(kv[0]), reverse=True):
        if re.search(rf"\b{re.escape(key)}\b", text, re.I) or re.search(re.escape(val["name"]), text, re.I):
            return val
    return None

def enrich_prompt(user_text: str) -> str:
    mat = find_entry(user_text, MATERIALS_DB)
    motor = find_entry(user_text, MOTORS_DB)
    r_mm = normalize_radius(user_text)

    rule_data = {}
    if mat:
        rule_data["material"] = mat
    if motor:
        rule_data["motor"] = motor
    if r_mm is not None:
        rule_data["normalized_target_radius_mm"] = r_mm

    if not rule_data:
        return user_text

    return (
        f"Kullanıcı İsteği: {user_text}\n"
        f"Kural Tablosu Verisi: {json.dumps(rule_data, ensure_ascii=False)}\n"
        f"Tablodaki değerleri birebir kullanarak tüm mühendislik hesabını yap ve FreeCAD kodunu üret."
    )

if __name__ == "__main__":
    ornek = "Robot kolu için 16 cm çaplı, 4:1 torklu, CF-PETG ve MG996R kullanan gezegen dişli çiz."
    print(enrich_prompt(ornek))