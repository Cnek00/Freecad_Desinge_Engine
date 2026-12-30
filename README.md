# FreeCAD Design Engine (Gemma 4 E4B Fine-Tuned CAD Engineer)

Natural-language mechanical engineering & **FreeCAD 1.0+ / 26.x** parametric CAD engine combining:
- A fine-tuned **Gemma 4 E4B** model (`gemma4-freecad:latest`, Q4_K_M GGUF for local Ollama on Apple Silicon)
- A deterministic **engineering rule engine** (`rule_engine_01.py`, `materials.json`, `motors.json`)
- A **FreeCAD bridge** (`freecad_mcp_bridge_03.py`) with validated parametric involute planetary gear generation (`.FCStd` & `.step`)
- Bonus standalone parametric FreeCAD generators: **NEMA23 gearbox housing**, **articulated 5-finger robot hand**, **GR-TECH bionic hand**, and **stealth open-palm bionic hand**

> **Model weights, LoRA checkpoints, and the 30k dataset** are hosted on Hugging Face Hub:
> **https://huggingface.co/cenk00/Freecad_Desinge_Engine** *(too large for GitHub)*

---

## Repository Structure

```text
Freecad_Desinge_Engine/
├── Colab Notebooks/                          # Training & dataset generation notebooks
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
