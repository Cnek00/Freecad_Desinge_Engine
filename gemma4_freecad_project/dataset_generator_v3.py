import json, math, random, os
from multiprocessing import Pool, cpu_count
from tqdm import tqdm

G = 9.81
STANDARD_MODULES = [0.5, 0.8, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0, 4.0, 5.0]

# ------------------------------------------------------------------------------
# 1. MALZEME & MOTOR HAVUZLARI
# ------------------------------------------------------------------------------
MATERIALS = {
    "PLA": dict(density=1240, E_gpa=3.5, yield_mpa=50, tensile_mpa=60,
                contact_allow_mpa=35, mu=0.35, max_temp_c=55, cond=0.13,
                cte=68e-6, process="3D Baskı (FDM)", backlash_mm=0.20,
                min_wall_mm=1.2, fatigue_factor=0.25, basquin_b=0.12, nu=0.36, cost=1),
    "PETG": dict(density=1270, E_gpa=2.2, yield_mpa=50, tensile_mpa=55,
                 contact_allow_mpa=40, mu=0.30, max_temp_c=70, cond=0.20,
                 cte=65e-6, process="3D Baskı (FDM)", backlash_mm=0.18,
                 min_wall_mm=1.2, fatigue_factor=0.25, basquin_b=0.12, nu=0.36, cost=2),
    "ABS": dict(density=1040, E_gpa=2.3, yield_mpa=40, tensile_mpa=45,
                contact_allow_mpa=30, mu=0.32, max_temp_c=80, cond=0.17,
                cte=90e-6, process="3D Baskı (FDM)", backlash_mm=0.18,
                min_wall_mm=1.2, fatigue_factor=0.22, basquin_b=0.13, nu=0.36, cost=2),
    "PA12_Nylon": dict(density=1010, E_gpa=1.7, yield_mpa=48, tensile_mpa=55,
                       contact_allow_mpa=38, mu=0.28, max_temp_c=110, cond=0.25,
                       cte=100e-6, process="SLS 3D Baskı", backlash_mm=0.12,
                       min_wall_mm=1.5, fatigue_factor=0.30, basquin_b=0.11, nu=0.38, cost=4),
    "POM": dict(density=1410, E_gpa=2.8, yield_mpa=60, tensile_mpa=65,
                contact_allow_mpa=50, mu=0.20, max_temp_c=90, cond=0.31,
                cte=110e-6, process="Enjeksiyon / CNC", backlash_mm=0.08,
                min_wall_mm=1.0, fatigue_factor=0.30, basquin_b=0.11, nu=0.35, cost=3),
    "Nylon66": dict(density=1140, E_gpa=2.5, yield_mpa=80, tensile_mpa=85,
                    contact_allow_mpa=55, mu=0.25, max_temp_c=100, cond=0.25,
                    cte=80e-6, process="Enjeksiyon", backlash_mm=0.10,
                    min_wall_mm=1.0, fatigue_factor=0.30, basquin_b=0.11, nu=0.38, cost=3),
    "Al6061": dict(density=2700, E_gpa=69, yield_mpa=276, tensile_mpa=310,
                   contact_allow_mpa=220, mu=0.20, max_temp_c=150, cond=167,
                   cte=23e-6, process="CNC İşleme", backlash_mm=0.06,
                   min_wall_mm=1.0, fatigue_factor=0.35, basquin_b=0.09, nu=0.33, cost=6),
    "C45_Steel": dict(density=7850, E_gpa=210, yield_mpa=490, tensile_mpa=700,
                      contact_allow_mpa=500, mu=0.15, max_temp_c=300, cond=50,
                      cte=11.5e-6, process="CNC / Taşlama", backlash_mm=0.05,
                      min_wall_mm=1.5, fatigue_factor=0.45, basquin_b=0.085, nu=0.30, cost=8),
    "SS304": dict(density=8000, E_gpa=193, yield_mpa=215, tensile_mpa=505,
                  contact_allow_mpa=250, mu=0.18, max_temp_c=400, cond=16,
                  cte=17e-6, process="CNC İşleme", backlash_mm=0.05,
                  min_wall_mm=1.5, fatigue_factor=0.40, basquin_b=0.09, nu=0.30, cost=9),
    "Bronze": dict(density=8800, E_gpa=110, yield_mpa=250, tensile_mpa=300,
                   contact_allow_mpa=180, mu=0.12, max_temp_c=200, cond=60,
                   cte=18e-6, process="Döküm / CNC", backlash_mm=0.06,
                   min_wall_mm=1.5, fatigue_factor=0.35, basquin_b=0.09, nu=0.34, cost=7),
}

def synthetic_material():
    cat = random.choice(["Polimer", "Kompozit", "Alaşım", "Seramik", "Karbon Fiber"])
    prefix = {"Polimer": "Polimer", "Kompozit": "Kompozit", "Alaşım": "Alaşım",
              "Seramik": "Seramik", "Karbon Fiber": "KF"}[cat]
    name = f"{prefix}-{random.choice('ABCDEFGHJKLMNPRSTVYZ')}{random.choice('ABCDEFGHJKLMNPRSTVYZ')}{random.randint(1,99):02d}"
    if cat == "Polimer":
        d = dict(density=random.randint(900,1450), E_gpa=round(random.uniform(1.4,3.6),2),
                 yield_mpa=random.randint(28,85), tensile_mpa=None,
                 contact_allow_mpa=random.randint(22,60), mu=round(random.uniform(0.24,0.40),2),
                 max_temp_c=random.randint(55,120), cond=round(random.uniform(0.1,0.35),2),
                 cte=round(random.uniform(60,120),1)*1e-6, process="3D Baskı (FDM)",
                 backlash_mm=round(random.uniform(0.15,0.25),2), min_wall_mm=round(random.uniform(1.2,2.5),1),
                 fatigue_factor=round(random.uniform(0.20,0.30),2), basquin_b=round(random.uniform(0.11,0.13),3),
                 nu=round(random.uniform(0.34,0.40),2), cost=random.randint(1,3))
    elif cat == "Kompozit":
        d = dict(density=random.randint(1200,1700), E_gpa=round(random.uniform(5,25),1),
                 yield_mpa=random.randint(80,300), tensile_mpa=None,
                 contact_allow_mpa=random.randint(70,250), mu=round(random.uniform(0.18,0.30),2),
                 max_temp_c=random.randint(100,180), cond=round(random.uniform(0.3,3.0),2),
                 cte=round(random.uniform(10,50),1)*1e-6, process="3D Baskı (Karbon takviyeli)",
                 backlash_mm=round(random.uniform(0.12,0.22),2), min_wall_mm=round(random.uniform(1.4,2.2),1),
                 fatigue_factor=round(random.uniform(0.30,0.40),2), basquin_b=round(random.uniform(0.09,0.11),3),
                 nu=round(random.uniform(0.28,0.34),2), cost=random.randint(4,7))
    else:
        d = dict(density=random.randint(2700,8200), E_gpa=random.choice([69,110,193,210]),
                 yield_mpa=random.randint(150,600), tensile_mpa=None,
                 contact_allow_mpa=random.randint(150,550), mu=round(random.uniform(0.12,0.22),2),
                 max_temp_c=random.randint(150,350), cond=round(random.uniform(16,170),1),
                 cte=round(random.uniform(10,24),1)*1e-6, process="CNC İşleme",
                 backlash_mm=round(random.uniform(0.04,0.10),2), min_wall_mm=round(random.uniform(1.0,2.0),1),
                 fatigue_factor=round(random.uniform(0.35,0.50),2), basquin_b=round(random.uniform(0.08,0.09),3),
                 nu=round(random.uniform(0.28,0.34),2), cost=random.randint(5,9))
    d["tensile_mpa"] = int(d["yield_mpa"] * random.uniform(1.1, 1.4))
    d["name"] = name
    return d

MOTORS = [
    dict(name="MG996R servo", rpm=55, torque_nm=0.8, efficiency=0.55, max_temp_c=70,
         R_th=5.0, weight_g=55, shaft="D-şaft 5.8mm", shaft_d_mm=5.8),
    dict(name="NEMA17 step motor", rpm=300, torque_nm=0.4, efficiency=0.70, max_temp_c=90,
         R_th=4.0, weight_g=280, shaft="D-şaft 5.0mm", shaft_d_mm=5.0),
    dict(name="NEMA23 step motor", rpm=600, torque_nm=1.2, efficiency=0.72, max_temp_c=100,
         R_th=3.0, weight_g=1000, shaft="D-şaft 8.0mm", shaft_d_mm=8.0),
    dict(name="BLDC 400W fırçasız motor", rpm=3000, torque_nm=1.27, efficiency=0.88, max_temp_c=120,
         R_th=2.0, weight_g=900, shaft="D-şaft 8.0mm", shaft_d_mm=8.0),
    dict(name="RS-485 akıllı servo", rpm=300, torque_nm=2.5, efficiency=0.80, max_temp_c=95,
         R_th=2.5, weight_g=600, shaft="D-şaft 8.0mm", shaft_d_mm=8.0),
]

def synthetic_motor():
    idx = random.randint(1, 99)
    name = f"Özel Motor X{idx}"
    rpm = random.choice([500, 1000, 1500, 3000, 6000])
    torque = round(random.uniform(0.2, 4.5), 2)
    shaft_d = random.choice([5.0, 6.0, 8.0, 10.0])
    return dict(
        name=name, rpm=rpm, torque_nm=torque,
        efficiency=round(random.uniform(0.75, 0.92), 2),
        max_temp_c=random.randint(85, 140), R_th=round(random.uniform(1.8, 7.0), 1),
        weight_g=random.randint(120, 1100), shaft=f"D-şaft {shaft_d:.1f}mm", shaft_d_mm=shaft_d
    )

# ------------------------------------------------------------------------------
# 2. GEOMETRİ & FİZİK ÇÖZÜCÜSÜ
# ------------------------------------------------------------------------------
def solve_planetary_geometry(R_target, ratio, N, mat, motor):
    ratio_z = max(0.8, ratio - 1.0)
    D_approx = 2.0 * R_target
    min_wall = mat.get("min_wall_mm", 2.0)
    wall = min(max(round(max(min_wall, R_target * 0.10) * 2) / 2.0, 2.0), 12.0)
    D_ring_pitch_approx = D_approx - 2.0 * wall

    all_cands = []
    for z_sun in range(10, 181):
        z_ring = int(round(z_sun * ratio_z))
        if abs(z_sun * ratio_z - z_ring) > max(0.8, 0.08 * z_sun): continue
        if z_ring <= z_sun + 20 or (z_ring - z_sun) % 2 != 0: continue
        z_planet = (z_ring - z_sun) // 2
        if z_planet < 10 or (z_sun + z_ring) % N != 0: continue
        if (z_sun + z_planet) * math.sin(math.pi / N) <= (z_planet + 2.5): continue
        m = min(STANDARD_MODULES, key=lambda x: abs(x - (D_ring_pitch_approx / z_ring)))
        R_act = (m * z_ring) / 2.0 + wall + m
        err = abs(R_act - R_target)
        ratio_err = abs((1.0 + z_ring / z_sun) - ratio)
        all_cands.append((err + ratio_err * 20.0, ratio_err, z_sun, z_planet, z_ring, m, R_act, wall))

    if not all_cands:
        z_sun, z_planet, z_ring, N, m, wall = 24, 24, 72, 3, 2.0, max(min_wall, 8.0)
        ratio_err = abs(4.0 - ratio)
    else:
        all_cands.sort(key=lambda x: x[0])
        _, ratio_err, z_sun, z_planet, z_ring, m, _, wall = all_cands[0]

    D_sun, D_planet, D_ring = m * z_sun, m * z_planet, m * z_ring
    D_ring_outer = D_ring + 2.0 * (m + wall)
    shaft_d = motor.get("shaft_d_mm", 8.0)
    return dict(
        i_target=ratio, i_actual=round(1.0 + z_ring / z_sun, 3),
        z_sun=z_sun, z_planet=z_planet, z_ring=z_ring, num_planets=N,
        module_m=m, D_sun=D_sun, D_planet=D_planet, D_ring=D_ring,
        D_ring_outer=round(D_ring_outer, 2), R_actual=round(D_ring_outer / 2.0, 2),
        R_target=R_target, wall_thickness_mm=wall,
        face_width_mm=round(max(8.0, m * random.uniform(8.0, 10.5)), 1),
        backlash_mm=mat.get("backlash_mm", 0.15),
        shaft_hole_str=motor.get("shaft", "D-şaft 8mm"),
        shaft_d_mm=shaft_d, d_flat_mm=round(shaft_d * 0.85, 2),
        carrier_radius_mm=round((D_sun + D_planet) / 2.0, 2),
        assembly_check=((z_sun + z_ring) % N == 0),
        coaxial_check=(z_ring == z_sun + 2 * z_planet),
        adjacency_margin=round((z_sun + z_planet) * math.sin(math.pi / N) - (z_planet + 2.5), 2),
        ratio_err=round(ratio_err, 3)
    )

def physics(p, mat, motor, load):
    m, zs, zp, zr = p["module_m"], p["z_sun"], p["z_planet"], p["z_ring"]
    face_b, wall, D_sun = p["face_width_mm"], p["wall_thickness_mm"], p["D_sun"]
    T_m, n_m, i = motor["torque_nm"], motor["rpm"], p["i_actual"]
    omega_m = 2 * math.pi * n_m / 60.0
    P_in = T_m * omega_m
    Ft = 2.0 * T_m * 1000.0 / D_sun

    mu_eff = mat["mu"] * (0.7 if load.get("lubricated", True) else 1.0)
    eta_mesh = min(max(1.0 - mu_eff * math.pi * (1.0 / zs + 1.0 / zp) * 0.5, 0.88), 0.995)
    eta_gear = eta_mesh ** 2
    m_arm, m_payload = load.get("arm_mass_kg", 1.0), load.get("payload_kg", 2.0)
    Fr = (m_arm + m_payload) * G + Ft * math.tan(math.radians(20.0))
    T_b = min((0.003 if load.get("lubricated", True) else 0.008) * Fr * (motor.get("shaft_d_mm", 8.0) / 2000.0), 0.05 * T_m)
    eta_bear = max(0.90, 1.0 - T_b / (T_m + 1e-9))
    eta_total = eta_gear * eta_bear

    T_out = T_m * i * eta_total
    n_out = n_m / i
    omega_out = 2 * math.pi * n_out / 60.0
    P_out = T_out * omega_out
    P_loss = P_in - P_out

    L_mm = load.get("arm_len_mm", 200.0)
    L = L_mm / 1000.0
    angle_deg = load.get("angle_deg", 90.0)
    T_grav = (m_payload + m_arm / 2.0) * G * L * math.sin(math.radians(angle_deg))
    J = (1.0 / 3.0) * m_arm * L ** 2 + m_payload * L ** 2
    T_inertia = J * (omega_out / max(load.get("accel_time_s", 1.0), 1e-3))
    T_req = (T_grav + T_inertia) * load.get("dyn_factor", 1.3)
    margin = T_out / (T_req + 1e-9)
    verdict_torque = "YETERLİ" if margin >= 1.5 else "SINIRDA" if margin >= 1.0 else "YETERSİZ"

    y_s, y_p = max(0.25, 0.484 - 2.87 / zs), max(0.25, 0.484 - 2.87 / zp)
    sigma_b_s = Ft / (face_b * m * y_s)
    nu, E = mat.get("nu", 0.3), mat["E_gpa"] * 1000.0
    Ze = math.sqrt(1.0 / (math.pi * (2.0 * (1 - nu ** 2) / E)))
    u = zp / zs
    sigma_H = Ze * math.sqrt(Ft / (face_b * D_sun) * (u + 1.0) / u)
    sigma_allow_b, sigma_allow_H = mat["yield_mpa"] / 1.5, mat["contact_allow_mpa"]
    SF_b, SF_H = sigma_allow_b / (sigma_b_s + 1e-9), sigma_allow_H / (sigma_H + 1e-9)
    vd = lambda sf: "GÜVENLİ" if sf >= 1.5 else "SINIRDA" if sf >= 1.0 else "DAYANMAZ"

    P_loss_m = P_in * (1.0 - motor.get("efficiency", 0.85))
    P_loss_g = P_in * motor.get("efficiency", 0.85) * (1.0 - eta_gear)
    T_amb = load.get("ambient_c", 25.0)
    dT_m = P_loss_m * motor.get("R_th", 3.0)
    T_motor = T_amb + dT_m
    tau = (motor.get("weight_g", 300) / 1000.0) * 500.0 * motor.get("R_th", 3.0)
    t_lim = float("inf") if dT_m <= (motor["max_temp_c"] - T_amb) else -tau * math.log(max(1e-9, 1.0 - (motor["max_temp_c"] - T_amb) / dT_m))
    T_gear = T_amb + P_loss_g * (8.0 if "3D" in mat["process"] else 3.0)

    sigma_f = mat["fatigue_factor"] * mat["yield_mpa"]
    if sigma_b_s <= sigma_f:
        N_cycles, life_h, verdict_fatigue = float("inf"), float("inf"), "SINIRSIZ (yorulma limiti altında)"
    else:
        N_cycles = max(1.0, (sigma_f / sigma_b_s) ** (1.0 / mat["basquin_b"]))
        life_h = N_cycles / (60.0 * n_out) if n_out > 0 else float("inf")
        verdict_fatigue = "GÜVENLİ" if life_h > load.get("target_life_h", 1000) else "YORULMA RİSKİ (ÖMÜR KISA)"

    tol_stack = mat["backlash_mm"] + (0.3 if "3D" in mat["process"] else 0.05) + 0.1
    return dict(
        P_in=P_in, Ft=Ft, mu_eff=mu_eff, eta_mesh=eta_mesh, eta_gear=eta_gear,
        T_b=T_b, eta_bear=eta_bear, eta_total=eta_total, T_out=T_out, n_out=n_out,
        P_out=P_out, P_loss=P_loss, L_mm=L_mm, angle_deg=angle_deg, m_payload=m_payload,
        m_arm=m_arm, T_grav=T_grav, T_inertia=T_inertia, T_req=T_req, margin=margin,
        verdict_torque=verdict_torque, y_s=y_s, y_p=y_p, sigma_b_s=sigma_b_s,
        sigma_allow_b=sigma_allow_b, SF_b=SF_b, verdict_b=vd(SF_b), Ze=Ze, u=u,
        sigma_H=sigma_H, sigma_allow_H=sigma_allow_H, SF_H=SF_H, verdict_H=vd(SF_H),
        P_loss_m=P_loss_m, P_loss_g=P_loss_g, dT_m=dT_m, T_motor=T_motor, tau=tau,
        t_lim=t_lim, verdict_thermal="GÜVENLİ" if T_motor <= motor["max_temp_c"] else "LİMİT AŞILIYOR",
        T_gear=T_gear, verdict_gear_temp="GÜVENLİ" if T_gear <= mat["max_temp_c"] else "DİŞLİ SICAKLIĞI LİMİT ÜSTÜ",
        sigma_f=sigma_f, N_cycles=N_cycles, life_h=life_h, verdict_fatigue=verdict_fatigue,
        bm_ratio=face_b / m, wall_ok=(wall >= mat["min_wall_mm"]), tol_stack=tol_stack, tol_ok=(tol_stack <= 0.7)
    )

# ------------------------------------------------------------------------------
# 3. v3 BİRİM VARYASYONU VE KURAL TABLOSU FORMATLAYICILAR
# ------------------------------------------------------------------------------
def format_size_phrase(R_mm):
    D = 2.0 * R_mm
    if random.random() < 0.55:
        return random.choice([
            f"yarıçapı {R_mm} mm", f"yarıçapı {R_mm/10:g} cm",
            f"{R_mm/10:g} cm yarıçaplı", f"dış yarıçapı {R_mm} mm", f"{R_mm} mm yarıçapında"
        ])
    return random.choice([
        f"çapı {D:g} mm", f"çapı {D/10:g} cm",
        f"{D/10:g} cm çaplı", f"dış çapı {D:g} mm", f"{D:g} mm çapında"
    ])

def format_rule_table_block(mat, motor):
    data = {
        "material": {
            "name": mat["name"], "density_kgm3": mat["density"], "E_gpa": mat["E_gpa"],
            "yield_mpa": mat["yield_mpa"], "contact_allow_mpa": mat["contact_allow_mpa"],
            "mu": mat["mu"], "max_temp_c": mat["max_temp_c"], "process": mat["process"],
            "backlash_mm": mat["backlash_mm"], "min_wall_mm": mat["min_wall_mm"],
            "fatigue_factor": mat["fatigue_factor"], "basquin_b": mat["basquin_b"], "nu": mat.get("nu", 0.3)
        },
        "motor": {
            "name": motor["name"], "rpm": motor["rpm"], "torque_nm": motor["torque_nm"],
            "efficiency": motor["efficiency"], "max_temp_c": motor["max_temp_c"],
            "R_th": motor["R_th"], "weight_g": motor["weight_g"],
            "shaft": motor["shaft"], "shaft_d_mm": motor["shaft_d_mm"]
        }
    }
    return json.dumps(data, ensure_ascii=False)

# ------------------------------------------------------------------------------
# 4. <thought>, FREECAD (EVOLVENT) VE MCP ÇIKTI ÜRETİCİLERİ
# ------------------------------------------------------------------------------
def fmt(x, n=2):
    return "∞" if (isinstance(x, float) and (math.isinf(x) or math.isnan(x))) else f"{x:.{n}f}"

def build_thought(p, mat, motor, load, ph, extra_intro="", comparison=None):
    if "Kural Tablosu" in extra_intro or "normalize" in extra_intro:
        extra_intro += (
            f"\n   - Kural Tablosu / Birim Okuma: material={mat['name']} (yield={mat['yield_mpa']} MPa, "
            f"E={mat['E_gpa']} GPa, mu={mat['mu']}), motor={motor['name']} "
            f"({motor['rpm']} rpm, {motor['torque_nm']} Nm, R_th={motor['R_th']} °C/W), R_hedef={p['R_target']} mm."
        )
    s = f"""<thought>
{extra_intro}
1. Tork Oranı ve Diş Sayıları:
  - Sabit halka dişli (Ring Gear) senaryosu: i = 1 + Z_ring / Z_sun
  - Hedef i = {p["i_target"]} -> Z_ring / Z_sun ≈ {p["i_target"] - 1:.2f}
  - Seçilen: Z_sun={p["z_sun"]}, Z_planet={p["z_planet"]}, Z_ring={p["z_ring"]}, N={p["num_planets"]}
  - Gerçekleşen oran: i = 1 + {p["z_ring"]}/{p["z_sun"]} = {p["i_actual"]}:1 (hata {p["ratio_err"]})

2. Geometrik Uyum:
  - Eş eksenlilik: Z_ring = Z_sun + 2*Z_planet -> {p["z_sun"]+2*p["z_planet"]} ({p["coaxial_check"]})
  - Montaj: (Z_sun+Z_ring)/N = {(p["z_sun"]+p["z_ring"])//p["num_planets"]} tam sayı ({p["assembly_check"]})
  - Komşuluk payı: {p["adjacency_margin"]} mm > 0

3. Yarıçap ve Modül:
  - Hedef dış yarıçap R={p["R_target"]} mm, cidar={p["wall_thickness_mm"]} mm, modül m={p["module_m"]} mm
  - D_sun={fmt(p["D_sun"],1)}, D_planet={fmt(p["D_planet"],1)}, D_ring={fmt(p["D_ring"],1)} mm, R_gerçek={p["R_actual"]} mm

4. Eksik Parametreler:
  - Diş genişliği b={p["face_width_mm"]} mm, backlash={p["backlash_mm"]} mm, mil={p["shaft_hole_str"]} (D={p["d_flat_mm"]} mm)
  - Malzeme: {mat["name"]} ({mat["process"]}), akma={mat["yield_mpa"]} MPa, E={mat["E_gpa"]} GPa

5. Kinematik, Güç ve Sürtünme:
  - Motor: {motor["name"]} ({motor["rpm"]} rpm, {motor["torque_nm"]} Nm), P_in={fmt(ph["P_in"],1)} W, Ft={fmt(ph["Ft"],1)} N
  - η_mesh={fmt(ph["eta_mesh"],4)}, η_gear={fmt(ph["eta_gear"],4)}, η_bear={fmt(ph["eta_bear"],4)}, η_total={fmt(ph["eta_total"],4)}
  - Çıkış: T_out={fmt(ph["T_out"],2)} Nm, n_out={fmt(ph["n_out"],1)} rpm, P_out={fmt(ph["P_out"],1)} W, P_loss={fmt(ph["P_loss"],1)} W

6. Yerçekimi + Atalet Yükü:
  - L={ph["L_mm"]} mm, açı={ph["angle_deg"]}°, yük={ph["m_payload"]} kg, kol={fmt(ph["m_arm"],2)} kg
  - T_grav={fmt(ph["T_grav"],3)} Nm, T_inertia={fmt(ph["T_inertia"],3)} Nm, T_req={fmt(ph["T_req"],3)} Nm
  - Marj = {fmt(ph["margin"],2)} -> {ph["verdict_torque"]}

7. Diş Mukavemeti:
  - Lewis: σ_b={fmt(ph["sigma_b_s"],2)} MPa vs σ_allow={fmt(ph["sigma_allow_b"],1)} MPa -> SF_b={fmt(ph["SF_b"],2)} ({ph["verdict_b"]})
  - Hertz: σ_H={fmt(ph["sigma_H"],2)} MPa vs σ_H_allow={fmt(ph["sigma_allow_H"],1)} MPa -> SF_H={fmt(ph["SF_H"],2)} ({ph["verdict_H"]})

8. Termal:
  - T_motor={fmt(ph["T_motor"],1)} °C (maks {motor["max_temp_c"]} °C) -> {ph["verdict_thermal"]} (süre={fmt(ph["t_lim"],0)} s)
  - T_gear={fmt(ph["T_gear"],1)} °C (maks {mat["max_temp_c"]} °C) -> {ph["verdict_gear_temp"]}

9. Yorulma:
  - σ_f={fmt(ph["sigma_f"],1)} MPa, N={fmt(ph["N_cycles"],0)} çevrim, ömür={fmt(ph["life_h"],1)} saat -> {ph["verdict_fatigue"]}

10. İmalat:
  - b/m={fmt(ph["bm_ratio"],1)}, cidar={p["wall_thickness_mm"]} mm, tolerans yığını={fmt(ph["tol_stack"],2)} mm -> {"OK" if ph["tol_ok"] else "FAZLA BOŞLUK"}
</thought>"""
    if comparison is not None:
        mat2, ph2 = comparison
        s = s.replace("</thought>", f"""
11. Malzeme Karşılaştırması ({mat["name"]} vs {mat2["name"]}):
  - {mat["name"]}: SF_b={fmt(ph["SF_b"],2)} ({ph["verdict_b"]}), SF_H={fmt(ph["SF_H"],2)} ({ph["verdict_H"]})
  - {mat2["name"]}: SF_b={fmt(ph2["SF_b"],2)} ({ph2["verdict_b"]}), SF_H={fmt(ph2["SF_H"],2)} ({ph2["verdict_H"]})
</thought>""")
    return s

def build_freecad_code(p, mat, motor):
    return f'''```python
import FreeCAD as App
import Part
import math

def involute_gear_solid(z, m, thickness, internal=False, bore_d=0.0, d_flat=0.0,
                        backlash=0.15, wall=8.0, n_flank=6):
    alpha = math.radians(20.0)
    r_p = m * z / 2.0
    r_b = r_p * math.cos(alpha)
    inv = lambda phi: math.tan(phi) - phi
    theta_p = inv(alpha)
    half_angle_pitch = math.pi / (2.0 * z) - backlash / (2.0 * r_p)

    if internal:
        r_tip, r_root = r_p - m, r_p + 1.25 * m
        r_outer = r_root + wall
        r_start, r_end = max(r_b, r_tip), r_root
    else:
        r_tip, r_root = r_p + m, max(r_p - 1.25 * m, r_b * 0.95)
        r_outer = r_tip
        r_start, r_end = r_root, r_tip

    flank = []
    for j in range(n_flank):
        t = j / (n_flank - 1) if n_flank > 1 else 0.0
        r = r_start + (r_end - r_start) * t
        if r >= r_b:
            phi_r = math.acos(min(1.0, r_b / r))
            half_angle = half_angle_pitch + theta_p - inv(phi_r)
        else:
            half_angle = half_angle_pitch
        flank.append((r, half_angle))

    pts = []
    for i in range(z):
        base = 2 * math.pi * i / z
        for r, ha in flank:
            pts.append((r * math.cos(base + ha), r * math.sin(base + ha)))
        for r, ha in reversed(flank):
            pts.append((r * math.cos(base - ha), r * math.sin(base - ha)))
        gap_a = base + math.pi / z
        pts.append((r_root * math.cos(gap_a), r_root * math.sin(gap_a)))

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

sun_obj = doc.addObject("Part::Feature", "Sun_Gear")
sun_obj.Shape = involute_gear_solid({p["z_sun"]}, {p["module_m"]}, {p["face_width_mm"]},
                                    internal=False, bore_d={p["d_flat_mm"] + 0.2},
                                    d_flat={p["d_flat_mm"]}, backlash={p["backlash_mm"]})

center_dist = ({p["D_sun"]} + {p["D_planet"]}) / 2.0
for k in range({p["num_planets"]}):
    ang = 2.0 * math.pi * k / {p["num_planets"]}
    pl = involute_gear_solid({p["z_planet"]}, {p["module_m"]}, {p["face_width_mm"]},
                             internal=False, bore_d={p["module_m"]*2.5},
                             d_flat={p["module_m"]*2.1}, backlash={p["backlash_mm"]})
    pl.Placement.Base = App.Vector(center_dist * math.cos(ang), center_dist * math.sin(ang), 0)
    pl.Placement.Rotation = App.Rotation(App.Vector(0, 0, 1), math.degrees(ang) + 180.0 / {p["z_planet"]})
    obj = doc.addObject("Part::Feature", f"Planet_{{k+1}}")
    obj.Shape = pl

ring_obj = doc.addObject("Part::Feature", "Ring_Gear")
ring_obj.Shape = involute_gear_solid({p["z_ring"]}, {p["module_m"]}, {p["face_width_mm"]},
                                     internal=True, backlash={p["backlash_mm"]},
                                     wall={p["wall_thickness_mm"]})

carrier_th = {p["face_width_mm"]} * 0.6
carrier = Part.makeCylinder({p["carrier_radius_mm"]} + {p["module_m"]*2.5}, carrier_th)
carrier = carrier.cut(Part.makeCylinder({p["d_flat_mm"] + 0.5}, carrier_th))
c_obj = doc.addObject("Part::Feature", "Planet_Carrier")
c_obj.Shape = carrier

doc.recompute()
```'''

def build_mcp_call(p, mat, motor):
    return f'''```json
{{"tool": "freecad.create_planetary_gear", "arguments": {{"module_mm": {p["module_m"]}, "z_sun": {p["z_sun"]}, "z_planet": {p["z_planet"]}, "z_ring": {p["z_ring"]}, "num_planets": {p["num_planets"]}, "face_width_mm": {p["face_width_mm"]}, "material": "{mat["name"]}", "bore_mm": {round(p["d_flat_mm"] + 0.2, 2)}, "motor": "{motor["name"]}", "output_path": "planetary.FCStd"}}}}
```'''

def build_summary(p, mat, motor, ph, comparison=None):
    out = f"""**Mühendislik Özeti:**
- **Malzeme:** {mat["name"]} ({mat["process"]}), akma {mat["yield_mpa"]} MPa, E {mat["E_gpa"]} GPa
- **Motor:** {motor["name"]} — {motor["rpm"]} rpm, {motor["torque_nm"]} Nm
- **Çevrim Oranı:** {p["i_actual"]}:1 | **Dişler:** Z_sun={p["z_sun"]}, Z_planet={p["z_planet"]} (x{p["num_planets"]}), Z_ring={p["z_ring"]}
- **Geometri:** m={p["module_m"]} mm, dış çap={p["D_ring_outer"]} mm (R={p["R_actual"]} mm), b={p["face_width_mm"]} mm
- **Tork Analizi:** T_out={fmt(ph["T_out"],2)} Nm vs T_req={fmt(ph["T_req"],2)} Nm -> Marj={fmt(ph["margin"],2)} (**{ph["verdict_torque"]}**)
- **Mukavemet:** Eğilme SF={fmt(ph["SF_b"],2)} (**{ph["verdict_b"]}**), Temas SF={fmt(ph["SF_H"],2)} (**{ph["verdict_H"]}**)
- **Termal & Yorulma:** T_motor={fmt(ph["T_motor"],1)} °C (**{ph["verdict_thermal"]}**), Ömür={fmt(ph["life_h"],1)} saat (**{ph["verdict_fatigue"]}**)"""
    if comparison:
        mat2, ph2 = comparison
        out += f"\n- **Karşılaştırma:** {mat['name']} -> {ph['verdict_b']} (SF={fmt(ph['SF_b'],2)}) | {mat2['name']} -> {ph2['verdict_b']} (SF={fmt(ph2['SF_b'],2)})"
    return out

# ------------------------------------------------------------------------------
# 5. PROMPT ÜRETİCİ (v3)
# ------------------------------------------------------------------------------
APPS = [
    ("robot kolu eklem redüktörü", 25, 85),
    ("6 eksenli manipülatör bilek eklemi", 20, 50),
    ("mobil robot tekerlek hub redüktörü", 50, 120),
    ("CNC 4. eksen döner tabla", 50, 110),
    ("kamera gimbal pan-tilt mekanizması", 15, 45),
]

def random_load(density):
    arm_len = random.choice([150, 200, 250, 300, 400])
    arm_mass = max(0.2, round((arm_len / 1000.0) * 0.025 * 0.015 * 0.25 * density, 2))
    return dict(
        payload_kg=round(random.uniform(0.5, 7.5), 1),
        arm_len_mm=arm_len, arm_mass_kg=arm_mass,
        angle_deg=random.choice([90, 60, 45, 30]),
        accel_time_s=round(random.uniform(0.4, 1.8), 2),
        dyn_factor=random.choice([1.2, 1.3, 1.5]),
        lubricated=random.choice([True, False]),
        ambient_c=random.choice([25, 35, 45]),
        target_life_h=random.choice([1000, 2000, 5000])
    )

def make_prompt_and_extra(sample_type):
    mat_key = random.choice(list(MATERIALS.keys()))
    mat = dict(MATERIALS[mat_key]); mat["name"] = mat_key
    motor = random.choice(MOTORS).copy()
    app, rmin, rmax = random.choice(APPS)
    R = random.randint(rmin, rmax)
    ratio = random.choice([3.0, 4.0, 5.0, 6.0, 8.0])
    N = random.choice([3, 3, 4])
    load = random_load(mat["density"])
    size_phrase = format_size_phrase(R)

    if sample_type == "material_compare":
        m1_k, m2_k = random.choice([("PLA", "C45_Steel"), ("PETG", "C45_Steel"), ("PLA", "Al6061"), ("PA12_Nylon", "C45_Steel")])
        mat = dict(MATERIALS[m1_k]); mat["name"] = m1_k
        mat2 = dict(MATERIALS[m2_k]); mat2["name"] = m2_k
        motor = random.choice([m for m in MOTORS if m["torque_nm"] >= 1.2]).copy()
        load = random_load(mat["density"])
        prompt = (f"Aynı gezegen dişli geometrisi ({size_phrase}, {ratio}:1 oran) ve aynı yük ({load['payload_kg']} kg, kol {load['arm_len_mm']} mm) "
                  f"altında {mat['name']} ile {mat2['name']} malzemelerini karşılaştır. Motor: {motor['name']} ({motor['rpm']} rpm, {motor['torque_nm']} Nm). "
                  f"Hangisi dayanır, hangisi dişleri kırar? Hesapla ve FreeCAD kodunu üret.")
        geo = solve_planetary_geometry(R, ratio, N, mat, motor)
        return prompt, f"Karşılaştırma: {mat['name']} vs {mat2['name']}.", geo, mat, motor, load, physics(geo, mat, motor, load), (mat2, physics(geo, mat2, motor, load))

    if sample_type == "custom_material":
        mat = synthetic_material()
        load = random_load(mat["density"])
        mat_def = (f"Yeni malzeme tanımı: {mat['name']} — yoğunluk {mat['density']} kg/m³, E={mat['E_gpa']} GPa, "
                   f"akma={mat['yield_mpa']} MPa, temas izni={mat['contact_allow_mpa']} MPa, μ={mat['mu']}, "
                   f"maks sıcaklık {mat['max_temp_c']}°C, işleme: {mat['process']}, backlash {mat['backlash_mm']} mm, min cidar {mat['min_wall_mm']} mm.")
        prompt = f"{mat_def} Bu malzemeyle {app} için {size_phrase}, {ratio}:1 gezegen dişli tasarla. Motor {motor['name']}, yük {load['payload_kg']} kg. Dayanır mı?"
        geo = solve_planetary_geometry(R, ratio, N, mat, motor)
        return prompt, f"Özel malzeme tanımı: {mat['name']}.", geo, mat, motor, load, physics(geo, mat, motor, load), None

    if sample_type == "custom_motor":
        motor = synthetic_motor()
        motor_def = (f"Yeni motor tanımı: {motor['name']} — {motor['rpm']} rpm, {motor['torque_nm']} Nm, "
                     f"verim %{int(motor['efficiency']*100)}, maks sargı {motor['max_temp_c']}°C, R_th={motor['R_th']} °C/W, ağırlık {motor['weight_g']} g, mil {motor['shaft']}.")
        prompt = f"{motor_def} Bu motoru {mat['name']} malzemeli, {size_phrase}, {ratio}:1 gezegen dişliyle {app} için kullanacağım. Yük {load['payload_kg']} kg. Hesapla ve çiz."
        geo = solve_planetary_geometry(R, ratio, N, mat, motor)
        return prompt, f"Özel motor tanımı: {motor['name']}.", geo, mat, motor, load, physics(geo, mat, motor, load), None

    if sample_type == "rule_table_lookup":
        rule_block = format_rule_table_block(mat, motor)
        prompt = (f"Kullanıcı İsteği: {app} için {size_phrase}, {ratio}:1 oranlı gezegen dişli çiz. Malzeme {mat['name']}, motor {motor['name']}, yük {load['payload_kg']} kg.\n"
                  f"Kural Tablosu Verisi: {rule_block}\n"
                  f"Tablodaki değerleri birebir kullanarak tüm mühendislik hesabını yap ve FreeCAD kodunu üret.")
        geo = solve_planetary_geometry(R, ratio, N, mat, motor)
        return prompt, "Kural Tablosu Verisi prompt içinden okunacak.", geo, mat, motor, load, physics(geo, mat, motor, load), None

    if sample_type == "unit_trick":
        R = random.choice([25, 40, 60, 80, 100, 120])
        D = 2 * R
        u_str = random.choice([f"çapı {D/10:g} cm", f"{D/10:g} cm çaplı", f"{R/10:g} cm yarıçaplı", f"yarıçapı {R/10:g} cm", f"dış çapı {D} mm"])
        prompt = f"Bir {app} için gezegen dişli lazım. {u_str} olsun, {ratio}:1 oranında tork artırsın, malzeme {mat['name']}, motor {motor['name']}. Uzunluğu sen belirle."
        geo = solve_planetary_geometry(R, ratio, N, mat, motor)
        return prompt, f"Birim dönüşümü normalize edildi ('{u_str}' -> R={R} mm).", geo, mat, motor, load, physics(geo, mat, motor, load), None

    # planetary_full / thermal / gravity / fatigue
    base = f"Bana bir {app} için gezegen dişli sistemi oluştur. {size_phrase}, {ratio}:1 oranında tork arttıracak, uzunluğu sen belirle. Malzeme {mat['name']}, motor {motor['name']}, yük {load['payload_kg']} kg, kol {load['arm_len_mm']} mm."
    if random.random() < 0.45:
        prompt = f"Kullanıcı İsteği: {base}\nKural Tablosu Verisi: {format_rule_table_block(mat, motor)}\nTablodaki değerleri kullanarak hesapla ve FreeCAD kodunu üret."
        intro = "Kural Tablosu Verisi ve birim normalizasyonu uygulandı."
    else:
        prompt = base
        intro = f"Tam mühendislik analizi: {mat['name']} + {motor['name']}."
    geo = solve_planetary_geometry(R, ratio, N, mat, motor)
    return prompt, intro, geo, mat, motor, load, physics(geo, mat, motor, load), None

SAMPLE_TYPES = [
    ("planetary_full", 0.34),
    ("material_compare", 0.18),
    ("rule_table_lookup", 0.18),
    ("custom_material", 0.10),
    ("custom_motor", 0.10),
    ("unit_trick", 0.10),
]

def generate_sample():
    st = random.choices([t for t, _ in SAMPLE_TYPES], weights=[w for _, w in SAMPLE_TYPES], k=1)[0]
    prompt, intro, p, mat, motor, load, ph, comp = make_prompt_and_extra(st)
    assistant = f"{build_thought(p, mat, motor, load, ph, intro, comp)}\n\n{build_freecad_code(p, mat, motor)}\n\n{build_mcp_call(p, mat, motor)}\n\n{build_summary(p, mat, motor, ph, comp)}"
    return {
        "_type": st,
        "messages": [
            {"role": "system", "content": "Sen Kıdemli Mekanik Tasarım, Mukavemet ve FreeCAD 1.0+ Mühendisi AI'sın. <thought> bloğunda geometri, kinematik, sürtünme, yerçekimi/atalet, Lewis eğilme, Hertz temas, termal, yorulma ve tolerans hesaplarını adım adım yap. Ardından hatasız FreeCAD Python kodu ve MCP tool-call JSON üret."},
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": assistant}
        ]
    }

def _worker(args):
    n, seed = args
    random.seed(seed)
    return [generate_sample() for _ in range(n)]

def main(total_samples=30000, output_file="engineering_physics_v3_30k.jsonl", batch_size=250):
    nb = math.ceil(total_samples / batch_size)
    tasks = [(batch_size, random.randint(1, 10**9) + i) for i in range(nb)]
    written = 0
    with open(output_file, "w", encoding="utf-8") as f:
        with Pool(processes=min(cpu_count(), 8)) as pool:
            for batch in tqdm(pool.imap_unordered(_worker, tasks), total=nb, desc="v3 Üretim"):
                for item in batch:
                    if written >= total_samples: break
                    f.write(json.dumps(item, ensure_ascii=False) + "\n")
                    written += 1
    print(f"[✓] Tamamlandı: {written} örnek -> {output_file}")

if __name__ == "__main__":
    main()