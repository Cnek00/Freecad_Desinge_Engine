# FreeCAD Design Engine (Gemma 4 E4B Fine-Tuned CAD Engineer)

Natural-language mechanical engineering & **FreeCAD 1.0+ / 26.x** parametric CAD engine combining:
- A fine-tuned **Gemma 4 E4B** model (`gemma4-freecad:latest`, Q4_K_M GGUF for local Ollama on Apple Silicon)
- A deterministic **engineering rule engine** (`rule_engine_01.py`, `materials.json`, `motors.json`)
- A **FreeCAD bridge** (`freecad_mcp_bridge_03.py`) with validated parametric involute planetary gear generation (`.FCStd` & `.step`)
- Bonus standalone parametric FreeCAD generators: **NEMA23 gearbox housing**, **articulated 5-finger robot hand**, **GR-TECH bionic hand**, and **stealth open-palm bionic hand**

> **Model weights, LoRA checkpoints, and the 30k dataset** are hosted on Hugging Face Hub:
> **https://huggingface.co/cenk00/Freecad_Desinge_Engine** *(too large for GitHub)*

---

## Showcase Gallery (Rendered directly in FreeCAD 26.3.0)

| CF-PETG 4:1 Planetary Gearbox | Al6061 + NEMA23 5:1 Gearbox |
|:---:|:---:|
| ![CF-PETG Planetary Gearbox](docs/screenshots/01_planetary_gearbox_cfpetg.png) | ![Al6061 NEMA23 Gearbox](docs/screenshots/02_planetary_gearbox_al6061_nema23.png) |

| NEMA23 Outer Housing & M5 Flange | 6-DOF Desktop Industrial Robot Arm |
|:---:|:---:|
| ![NEMA23 Housing](docs/screenshots/03_nema23_housing_flange.png) | ![6-DOF Industrial Robot Arm](docs/screenshots/08_industrial_robot_arm_6dof.png) |

| GR-TECH Inspired Bionic Hand (66 Parts) | Stealth Open-Palm Bionic Hand (65 Parts) |
|:---:|:---:|
| ![GR-TECH Bionic Hand](docs/screenshots/04_grtech_bionic_hand.png) | ![Stealth Bionic Hand](docs/screenshots/05_stealth_bionic_hand.png) |

| NOVA Futuristic 6-DOF Arm + 3-Jaw Gripper (92 Solids) | Sculpted 3D Flower Bouquet (23 Parts) |
|:---:|:---:|
| ![NOVA 6-DOF Arm](docs/screenshots/09_nova_arm.png) | ![Flower Bouquet](docs/screenshots/06_flower_bouquet.png) |

| Futuristic 7-DOF Humanoid Right Arm (55 Parts) | |
|:---:|:---:|
| ![7-DOF Humanoid Arm](docs/screenshots/07_humanoid_right_arm_7dof.png) | |

| NOVA 6-DOF Arm — Standing Concept (Claude / CadQuery) | NOVA 6-DOF Arm — Bent Pose Concept (Claude / CadQuery) |
|:---:|:---:|
| ![NOVA Standing](docs/screenshots/10_nova_arm_claude_standing.jpg) | ![NOVA Bent Pose](docs/screenshots/11_nova_arm_claude_bent.jpg) |

### Comparison: Claude `nova_arm` (CadQuery) vs. Our `robot_arm_6dof` (FreeCAD Design Engine)

![Side-by-side 6-DOF Motion Comparison](docs/screenshots/nova_vs_ours_motion.gif)

- Download full video: [nova_vs_ours_motion.mp4](docs/screenshots/nova_vs_ours_motion.mp4) | Solo GIFs: [NOVA](docs/screenshots/nova_arm_motion.gif) · [Our 6-DOF Arm](docs/screenshots/robot_arm_6dof_motion.gif)

| Criterion | Claude `nova_arm` (CadQuery) | Our `robot_arm_6dof` (FreeCAD) |
|---|---|---|
| **CAD Solid Count & Detail** | **92 solids** (armor plates, cyan light rings, twisted helix forearm, 3-jaw articulated gripper) | **18 structural solids** (clean modular mechanical sub-assemblies) |
| **Visual Design** | Strong sci-fi industrial concept aesthetic (with built-in color assignment in STEP) | Functional industrial block-out (dark charcoal + orange accents) |
| **Kinematic Collision Testing** | **Included in code!** Sweeps `A2/A3/A5` every 5° + checks table (`z < 0`) and gripper jaws | Static geometry validity & bed-fit checks only (no sweep collision check yet) |
| **Exact Link Dimensions** | `A2=165`, `A3=445` (`280 mm`), `A5=695` (`250 mm`), `TCP=795` (`100 mm`) | Exact same coordinate chain (`A2=165`, `A3=445`, `A5=695`, `TCP=795`) |
| **Sub-Assembly Modularity** | Single `nova_arm.step` assembly export | 5 separate `.FCStd` / `.step` sub-assemblies + master + `.stl` |
| **Torque / Mass / Electronics / Wiring** | Not included (`motorlar zarf hacmidir` — envelopes only) | **Full `SYSTEM_DESIGN.md`:** recalculated torques, motor/gear ratios, PSU/fuse/E-stop, wiring, test plan |
| **URDF & FK/IK Software** | Not included | **Included & verified:** `robot_arm_6dof.urdf` + `kinematics_6dof.py` (`24/25` IK `<0.1 mm`, max `0.1094 mm`) |
| **Scaling / Automation** | Standalone single script | Local **Ollama LLM + rule engine + Docker 6–10× worker queue** |

---

## Repository Structure

```text
Freecad_Desinge_Engine/
├── Dockerfile / docker-compose.yml / DOCKER.md  # Scalable 6–10x headless FreeCAD worker pool
├── worker/                                      # Atomic JSON job queue worker & demo enqueuer
├── docs/screenshots/                            # FreeCAD 26.3.0 renders
├── humanoid_right_arm/                          # 7-DOF humanoid arm (spec, 5 sub-assemblies, master)
├── nova_arm/                                    # NOVA 6-DOF CadQuery arm (py, STEP, FCStd, STL)
├── robot_arm_6dof/                              # 6-DOF industrial arm (CAD, URDF, FK/IK, report)
├── Colab Notebooks/                             # Training & dataset generation notebooks
└── gemma4_freecad_project/
    ├── rule_engine_01.py                     # Material/motor lookup & unit normalizer (diameter -> radius)
    ├── materials.json                        # PLA, PETG, CF-PETG, PA12_Nylon, Al6061, C45_Steel
    ├── motors.json                           # MG996R, NEMA17, NEMA23, BLDC_400W
    ├── freecad_mcp_bridge_03.py              # Ollama -> FreeCAD bridge + validated gear fallback
    ├── housing_generator.py                  # Parametric NEMA23 housing + front/rear M5 flange
    ├── robot_hand_generator.py               # 5-finger articulated robot hand (28 parts)
    ├── grtech_robot_hand_generator.py        # GR-TECH inspired two-tone bionic hand (66 parts)
    ├── stealth_robot_hand_generator.py       # Stealth open-palm bionic hand (65 parts)
    ├── dataset_generator_v3.py               # Synthetic engineering & physics dataset generator
    ├── stratified_sampler.py                 # Train/val stratified sampler
    ├── train_gemma4_colab_02.py              # Unsloth / TRL Colab fine-tuning script
    ├── cad_outputs/                          # Verified CF-PETG + MG996R 4:1 planetary gearbox
    ├── cad_outputs_al6061_nema23/            # Verified Al6061 + NEMA23 5:1 gearbox + housing
    ├── cad_outputs_robot_hand/               # Articulated robot hand (.FCStd / .step)
    ├── cad_outputs_grtech_hand/              # GR-TECH bionic hand + apply_colors.py
    └── cad_outputs_stealth_hand/             # Stealth bionic hand + apply_colors.py
```

---

## Quick Start (macOS / Apple Silicon + Ollama + FreeCAD)

1. **Pull or import the GGUF model into Ollama** (from `gemma4_e4b_freecad_gguf_gguf/`):
   ```bash
   ollama create gemma4-freecad:latest -f Modelfile
   ```
   Or directly once published on Hugging Face:
   ```bash
   ollama run hf.co/cenk00/Freecad_Desinge_Engine:Q4_K_M
   ```

2. **Run the end-to-end engineering + FreeCAD bridge:**
   ```bash
   cd gemma4_freecad_project
   python3 freecad_mcp_bridge_03.py
   ```
   Outputs are saved to `cad_outputs/`: `response.md`, `generated.py`, `model_output.FCStd`, and `model_output.step`.

3. **Run standalone parametric generators:**
   ```bash
   python3 housing_generator.py
   python3 grtech_robot_hand_generator.py
   python3 stealth_robot_hand_generator.py
   ```
   For multi-tone materials in FreeCAD GUI, open the `.FCStd` file and run the folder's `apply_colors.py` in FreeCAD's Python Console.

---

## Key Improvements & Known Notes

- **Fixed `rule_engine_01.py` longest-match ordering:** `CF-PETG` now matches before `PETG`.
- **Deterministic Ollama options (`temperature: 0.1`):** Improves structured `<thought>` engineering reports and rule-table adherence.
- **Validated involute gear fallback:** When the 4-bit E4B model hallucinates Python syntax, `freecad_mcp_bridge_03.py` parses the model's gear parameters and builds a valid, phase-aligned planetary gearbox with **non-self-intersecting internal ring gear teeth**.
- **Model scope:** The current fine-tuned checkpoint is trained specifically on planetary gearbox scenarios (design, material comparison, rule-table injection). General non-gear shapes are generated via the standalone parametric scripts.
- **Training script note:** `train_gemma4_colab_02.py` targets `gemma-4-12b-it`, while the exported GGUF/16-bit weights in this release are the lighter `gemma-4-E4B-it` variant optimized for 16 GB Apple Silicon Macs.

---

## License / Lisans

Copyright (c) 2026 **Cenk Belit**.

- **Kod, scriptler, veri setleri ve 3D CAD modelleri:** **[CC BY-NC 4.0](LICENSE)** (Atıf-TicariOlmayan 4.0 Uluslararası).
  - ✅ **Öğrenciler, araştırmacılar ve bireysel kullanıcılar** kaynak göstererek ücretsiz kullanabilir, değiştirebilir ve paylaşabilir.
  - ❌ **Şirketler ve ticari kullanım kesinlikle yasaktır** (yazılı izin olmadan ticari ürün/hizmetlerde kullanılamaz).
- **Model ağırlıkları (`gemma-4-E4B-it` fine-tune):** Ek olarak Google'ın temel [Gemma Terms of Use](https://ai.google.dev/gemma/terms) şartlarına tabidir.
