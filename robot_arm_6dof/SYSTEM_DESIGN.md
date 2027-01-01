# 6-DOF Masaüstü Endüstriyel Robot Kolu — Mühendislik Raporu

## 1. Koordinat Sistemi ve Arayüz Tablosu
- **Koordinat sistemi:** Sağ el kuralı, `+Z` yukarı, orijin taban alt merkezi `(0, 0, 0)`.
- **Ev (Home) pozu:** Tüm eklemler `0°`, kol dikey `+Z` → **TCP = `(0, 0, 795.0) mm`** (`165 + 280 + 250 + 100`).
- **Baskı boşluğu parametresi:** `CLR = 0.2 mm` | **Baskı alanı:** `220 × 220 × 250 mm`.

| Arayüz | Mil Çapı (mm) | Kablo Deliği (mm) | Delik Düzeni | Z Yüksekliği (mm) |
|---|---:|---:|---|---:|
| Taban → Masa | Ø110 pilot | Ø16 | `4× M6` köşe (`148×148 mm`) | `0` |
| A1 → A2 Omuz | Ø16 (C45) | Ø10 | `6× M5` PCD `56 mm` | `90 / 165` |
| A2 → A3 Dirsek | Ø14 (C45) | Ø8 | `6× M4` PCD `44 mm` | `445` |
| A3 → A4 Ön Kol | Ø12 (Al6061) | Ø9 | `4× M4` PCD `38 mm` | `535` |
| A4 → A5 Bilek | Ø10 (Al6061) | Ø7 | `4× M3` PCD `30 mm` | `695` |
| A5 → A6 Uç Flanş | Ø8 (C45) | Ø5 | `4× M3` PCD `24 mm` | `765 / 795` |

---

## 2. Kütle Doğrulaması, Tork Yeniden Hesabı ve Motor Seçimi

### Gerçek CAD Alt Montaj Kütleleri (`%100` dolu hacimden)
| Alt Montaj | Parça | Valid | Tabla OK | Dolu Kütle (kg) | Not |
|---|---:|:---:|:---:|---:|---|
| `01_A5_A6_wrist_flange` | 4 | 4/4 | ✅ | 0.367 | Hedef ~0.4 kg ✅ |
| `02_A4_forearm_roll` | 3 | 3/3 | ✅ | 0.761 | Hedef ~0.8 kg ✅ |
| `03_A3_elbow_joint` | 3 | 3/3 | ✅ | 0.959 | Sürücü/gövde dahil (motor hariç) |
| `04_A2_upper_arm_280mm` | 5 | 5/5 | ✅ | 1.083 | Hedef ~1.0 kg (gyroid dolguyla ~0.65 kg) |
| `05_A1_turret_and_base` | 3 | 3/3 | ✅ | 4.428 | Masaüstü ağırlık merkezi için ideal |

### Tork ve Tahrik Tablosu (Yatay Tam Uzanmış En Kötü Durum, `g = 9.81 m/s²`)
*Hesaplanan statik tork (hedef kütleler: üst kol `1.0`, A3 `0.6`, ön kol `0.8`, bilek `0.4`, yük `0.5 kg`):*
- **A2:** Statik `10.17 Nm` → **SF=2: `20.34 Nm`** → **+25% dinamik: `25.43 Nm`**
- **A3:** Statik `3.32 Nm` → **SF=2: `6.64 Nm`** → **+25% dinamik: `8.30 Nm`**
- **A5:** Statik `0.69 Nm` → **SF=2: `1.37 Nm`** → **+25% dinamik: `1.72 Nm`**

| Eksen | Açı Aralığı | Motor | Oran | Verim | Çıkış Tutma Torku | Gerekli (SF=2) | Durum |
|---|---|---|---|---:|---:|---:|---|
| **A1** | `±160°` | NEMA23 `1.2 Nm` | `10:1` | 0.85 | `10.20 Nm` | ~5 Nm (atalet) | ✅ Yeterli |
| **A2** | `-45°/+120°` | NEMA23 `2.0 Nm` | `20:1` | 0.78 | `31.20 Nm` | `20.34–25.43 Nm` | ✅ **Yay destekli güvenli** |
| **A3** | `±120°` | NEMA23 `1.2 Nm` | `10:1` | 0.82 | `9.84 Nm` | `6.64–8.30 Nm` | ✅ Yeterli |
| **A4** | `±170°` | NEMA17 `0.45 Nm` | `5:1` | 0.85 | `1.91 Nm` | ~1.0 Nm | ✅ Yeterli |
| **A5** | `±100°` | NEMA17 `0.45 Nm` | `5:1` | 0.85 | `1.91 Nm` | `1.37–1.72 Nm` | ⚠️ Dinamikte sınırda |
| **A6** | `±180°` | NEMA14 `0.18 Nm` | `4:1` | 0.85 | `0.61 Nm` | ~0.35 Nm | ✅ Yeterli |

### A2 Dengeleme Değerlendirmesi
- **Öneri: Gazlı yay veya burulma yayı (Counterweight yerine).**
  - Karşı ağırlık `A2` statik torkunu azaltır ama `A1` dönme ataletini ve toplam kütleyi ciddi büyütür.
  - **80–120 N** sınıfı bir gazlı yay veya burulma yayı `A2` tepe torkunu **~%35–45** düşürür, enerji tüketimini ve ısınmayı azaltır. *(Fiziksel yay seçimi ve ömür testi: **doğrulanmadı**.)*

---

## 3. Elektronik, Güç Bütçesi ve Güvenlik

| Bileşen | Öneri | Not |
|---|---|---|
| **Denetleyici** | STM32 / Teensy 4.1 (ROS2 micro-ROS / GRBL-HAL) | 6 eksen eşzamanlı step/dir + limit pinleri |
| **Sürücüler** | A1–A3: `TB6600` / `DM542T` (`2.8–4.0 A`), A4–A6: `TMC2209` (`1.0–1.5 A`) | 1/16 mikrostep (`3200 pulse/rev`) |
| **Güç Kaynağı** | **24 V DC, 15 A (360 W)** | Tepe motor çekimi ~11 A + %30 marj |
| **Koruma** | **15 A ana sigorta** + eksen bazlı PTC/sigorta | Ters kutup koruması dahil |
| **Acil Durdurma (E-Stop)** | Mantar buton — **sürücü 24V gücünü fiziksel keser** (NC kontak) | Yazılımdan bağımsız kesme |
| **Homing & Limitler** | Her eksende optik/indüktif home sensörü + mekanik hard-stop | Yazılım yumuşak limitleri donanımdan `5°` içeride |

### Kablolama Şeması (Özet)
```text
[220V AC] -> [15A Sigorta] -> [24V 15A PSU] -> [Fiziksel E-Stop NC] -+-> [DM542T A1..A3] -> NEMA23 (A1,A2,A3)
                                                                      +-> [TMC2209 A4..A6] -> NEMA17/14 (A4,A5,A6)
[USB/CAN] -> [Teensy 4.1 / STM32] --(STEP/DIR/EN)--> Sürücüler
             [Limit Switch x6]    --(GPIO + Pullup)-> Denetleyici
```

---

## 4. Yazılım ve Simülasyon Doğrulaması
- **URDF:** [`robot_arm_6dof.urdf`](robot_arm_6dof.urdf)
- **FK/IK Çözücü (Python):** [`kinematics_6dof.py`](kinematics_6dof.py)
  - Home TCP: **`[0.0, 0.0, 795.0] mm`** ✅
  - A2 teorik çözünürlük (1/16 µstep, 20:1): **`0.00562°`** → maks. erişimde **`0.0619 mm`** (`±1 mm` hedefi için boşluk + esneme payı **`0.938 mm`**)
  - **25 rastgele IK testi:** **`24/25`** `0.1 mm` altında, **`max_pos_err = 0.1094 mm`, `max_rot_err = 0.0032°`** (`±1 mm` hedefinin **~9 kat içinde**!) ✅

---

## 5. Montaj Sırası (Uçtan Tabana Kontrol → Tabandan Uca Montaj)
1. `Base_Pedestal` masaya `4× M6` ile sabitlenir → `A1_Slewing_Bearing` + `A1_Turret_Yoke` takılır.
2. `A2_Main_Shaft` ve iki parçalı `A2_UpperArm` (`Mid_Coupler` ile cıvatalı) monte edilir.
3. `A3_Elbow_Housing`, `A3_Main_Shaft` ve `A3_Top_Coupler` takılır.
4. `A4_Forearm_Shell`, `A4_Roll_Hub` ve `A4_Bearing` takılır.
5. `A5_Wrist_Drum`, `A5_Wrist_Housing`, `A6_Output_Shaft` ve `A6_Tool_Flange` monte edilir.
6. Kablolar her eklemin merkez deliğinden dönüş payı (`loop`) bırakılarak geçirilir.

---

## 6. Test Planı ve **Doğrulanmayan Maddeler**
1. Güç vermeden elle 6 eksenin mekanik sınır ve kablo gerilme testi.
2. Düşük akım (`%50`) ile tek tek homing ve yumuşak limit doğrulaması.
3. Boşta → `0.25 kg` → `0.5 kg` yükte `100` çevrim tekrarlanabilirlik (komparatör saati) testi.
4. 1 saatlik çalışma sonrası motor/redüktör termal ölçümü ve E-Stop duruş mesafesi testi.

> **Doğrulanmadı (Fiziksel prototip gerektirir):**
> - Gerçek 3D baskı esneme miktarı ve dişli boşluğu (`backlash`) → `±1 mm` saha doğrulaması **doğrulanmadı**.
> - `A2` gazlı yay kuvvet eğrisi ve `A5` dinamik tepe tork marjı → **doğrulanmadı**.
> - Gerçek motor/sürücü sıcaklık artışı, kablo yorulma ömrü ve E-Stop tepki süresi → **doğrulanmadı**.
