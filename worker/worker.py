#!/usr/bin/env python3
"""Production headless FreeCAD queue worker.

Designed to run as 6–10+ parallel Docker containers sharing a mounted /data volume.
Uses atomic os.rename() job claiming so two workers never process the same part.

Job directory layout under DATA_DIR (/data):
  /data/jobs/pending/<job_id>.json      -> queued jobs
  /data/jobs/processing/<worker>-<job>  -> actively claimed
  /data/jobs/done/<job_id>.json         -> completed jobs (with result report)
  /data/jobs/failed/<job_id>.json       -> failed jobs (with error traceback)
  /data/outputs/<job_id>/               -> .FCStd, .step, .stl, generated.py, report.json

Supported job types:
  - "planetary_gear": deterministic, phase-aligned involute planetary gearbox
  - "housing":        parametric NEMA17/NEMA23 gearbox outer housing & M5 flange
  - "llm_prompt":     calls OLLAMA_URL with rule_engine_01 enrichment (+ fallback)
  - "python_script":  executes custom FreeCAD Python source passed in job["script"]
"""
import json
import os
import re
import socket
import subprocess
import sys
import time
import traceback
from pathlib import Path

APP_DIR = Path("/app")
sys.path.insert(0, str(APP_DIR))

import freecad_mcp_bridge_03 as bridge  # noqa: E402
from housing_generator import build_housing_script  # noqa: E402
from rule_engine_01 import enrich_prompt  # noqa: E402

DATA_DIR = Path(os.environ.get("DATA_DIR", "/data"))
FREECAD_CMD = os.environ.get("FREECAD_CMD", bridge.FREECAD_CMD)
OLLAMA_URL = os.environ.get("OLLAMA_URL", bridge.OLLAMA_URL)
MODEL_NAME = os.environ.get("MODEL_NAME", bridge.MODEL_NAME)
POLL_INTERVAL = float(os.environ.get("POLL_INTERVAL", "1.0"))
WORKER_ID = f"{socket.gethostname()}-{os.getpid()}"

# Override bridge defaults with container environment variables
bridge.FREECAD_CMD = FREECAD_CMD
bridge.OLLAMA_URL = OLLAMA_URL
bridge.MODEL_NAME = MODEL_NAME

PENDING_DIR = DATA_DIR / "jobs" / "pending"
PROCESSING_DIR = DATA_DIR / "jobs" / "processing"
DONE_DIR = DATA_DIR / "jobs" / "done"
FAILED_DIR = DATA_DIR / "jobs" / "failed"
OUTPUTS_DIR = DATA_DIR / "outputs"


def ensure_dirs():
    for d in (PENDING_DIR, PROCESSING_DIR, DONE_DIR, FAILED_DIR, OUTPUTS_DIR):
        d.mkdir(parents=True, exist_ok=True)


def claim_next_job():
    """Atomically claim one pending JSON job (safe across many concurrent workers)."""
    for candidate in sorted(PENDING_DIR.glob("*.json")):
        claimed = PROCESSING_DIR / f"{WORKER_ID}__{candidate.name}"
        try:
            os.rename(candidate, claimed)
            return claimed
        except FileNotFoundError:
            # Another worker claimed it first
            continue
        except OSError:
            continue
    return None


def run_freecad(script_path: Path, timeout_s: int = 300) -> subprocess.CompletedProcess:
    return subprocess.run(
        [FREECAD_CMD, str(script_path)],
        capture_output=True,
        text=True,
        timeout=timeout_s,
    )


def handle_planetary_gear(job: dict, out_dir: Path) -> dict:
    p = job["params"]
    z_sun = int(p.get("z_sun", 12))
    z_planet = int(p.get("z_planet", 12))
    z_ring = int(p.get("z_ring", z_sun + 2 * z_planet))
    m = float(p.get("m", 2.0))
    wall = round(float(p.get("wall", 4.0)), 2)
    thickness = float(p.get("thickness", 12.0))
    backlash = float(p.get("backlash", 0.16))
    n_planets = int(p.get("n_planets", 3))
    shaft_d = float(p.get("shaft_d", 8.0))
    params = {
        "z_sun": z_sun,
        "z_planet": z_planet,
        "z_ring": z_ring,
        "m": m,
        "thickness": thickness,
        "backlash": backlash,
        "wall": wall,
        "n_planets": n_planets,
        "shaft_d": shaft_d,
        "bore_d": round(float(p.get("bore_d", shaft_d + 0.15)), 2),
        "d_flat": round(float(p.get("d_flat", shaft_d * 0.85)), 2),
    }
    fcstd = out_dir / "model_output.FCStd"
    step = out_dir / "model_output.step"
    script = out_dir / "generated.py"
    script.write_text(bridge.build_deterministic_planetary_script(params, fcstd, step), encoding="utf-8")
    res = run_freecad(script)
    ok = "EXPORT_OK" in res.stdout and fcstd.exists() and step.exists()
    return {
        "ok": ok,
        "mode": "planetary_gear",
        "params": params,
        "fcstd": str(fcstd) if fcstd.exists() else None,
        "step": str(step) if step.exists() else None,
        "stdout_tail": res.stdout[-1000:],
        "stderr_tail": res.stderr[-1000:],
    }


def handle_housing(job: dict, out_dir: Path) -> dict:
    p = job["params"]
    fcstd = out_dir / "housing_assembly.FCStd"
    step = out_dir / "housing_assembly.step"
    script = out_dir / "housing_script.py"
    code = build_housing_script(
        ring_outer_r=float(p["ring_outer_r"]),
        gear_thickness=float(p.get("gear_thickness", 12.0)),
        fcstd_file=fcstd,
        step_file=step,
        radial_clearance=float(p.get("radial_clearance", 0.25)),
        axial_clearance=float(p.get("axial_clearance", 1.5)),
        shell_wall=float(p.get("shell_wall", 5.0)),
        flange_width=float(p.get("flange_width", 14.0)),
        flange_thickness=float(p.get("flange_thickness", 6.0)),
        front_bolt_count=int(p.get("front_bolt_count", 6)),
        nema_size=str(p.get("nema_size", "NEMA23")),
    )
    script.write_text(code, encoding="utf-8")
    res = run_freecad(script)
    ok = "EXPORT_OK" in res.stdout and fcstd.exists() and step.exists()
    return {
        "ok": ok,
        "mode": "housing",
        "fcstd": str(fcstd) if fcstd.exists() else None,
        "step": str(step) if step.exists() else None,
        "stdout_tail": res.stdout[-1000:],
        "stderr_tail": res.stderr[-1000:],
    }


def handle_python_script(job: dict, out_dir: Path) -> dict:
    fcstd = out_dir / "model_output.FCStd"
    step = out_dir / "model_output.step"
    script = out_dir / "custom_script.py"
    body = job["script"] + f"""
import Part
if "doc" in globals() and doc is not None:
    doc.saveAs(r"{fcstd}")
    shapes = [o.Shape for o in doc.Objects if hasattr(o, "Shape") and not o.Shape.isNull()]
    if shapes:
        Part.makeCompound(shapes).exportStep(r"{step}")
print("EXPORT_OK")
"""
    script.write_text(body, encoding="utf-8")
    res = run_freecad(script)
    ok = "EXPORT_OK" in res.stdout
    return {
        "ok": ok,
        "mode": "python_script",
        "fcstd": str(fcstd) if fcstd.exists() else None,
        "step": str(step) if step.exists() else None,
        "stdout_tail": res.stdout[-1000:],
        "stderr_tail": res.stderr[-1000:],
    }


def handle_llm_prompt(job: dict, out_dir: Path) -> dict:
    prompt = job["prompt"]
    bridge.ask_cad_engineer(prompt, export_dir=str(out_dir))
    fcstd = out_dir / "model_output.FCStd"
    step = out_dir / "model_output.step"
    ok = fcstd.exists() and step.exists()
    return {
        "ok": ok,
        "mode": "llm_prompt",
        "fcstd": str(fcstd) if fcstd.exists() else None,
        "step": str(step) if step.exists() else None,
        "response_md": str(out_dir / "response.md") if (out_dir / "response.md").exists() else None,
    }


HANDLERS = {
    "planetary_gear": handle_planetary_gear,
    "housing": handle_housing,
    "python_script": handle_python_script,
    "llm_prompt": handle_llm_prompt,
}


def process_job(claimed_path: Path):
    t0 = time.time()
    raw_name = claimed_path.name.split("__", 1)[1]
    job_id = Path(raw_name).stem
    out_dir = OUTPUTS_DIR / job_id
    out_dir.mkdir(parents=True, exist_ok=True)

    try:
        job = json.loads(claimed_path.read_text(encoding="utf-8"))
        job_id = job.get("id", job_id)
        jtype = job.get("type", "planetary_gear")
        if jtype not in HANDLERS:
            raise ValueError(f"Unsupported job type: {jtype}")

        print(f"[{WORKER_ID}] START job={job_id} type={jtype}", flush=True)
        result = HANDLERS[jtype](job, out_dir)
        result["job_id"] = job_id
        result["worker_id"] = WORKER_ID
        result["elapsed_s"] = round(time.time() - t0, 2)

        (out_dir / "report.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        dest_dir = DONE_DIR if result.get("ok") else FAILED_DIR
        final_record = {**job, "result": result}
        (dest_dir / f"{job_id}.json").write_text(json.dumps(final_record, ensure_ascii=False, indent=2), encoding="utf-8")
        claimed_path.unlink(missing_ok=True)
        status = "DONE" if result.get("ok") else "FAILED"
        print(f"[{WORKER_ID}] {status} job={job_id} in {result['elapsed_s']}s", flush=True)

    except Exception as exc:
        err = {
            "job_id": job_id,
            "worker_id": WORKER_ID,
            "elapsed_s": round(time.time() - t0, 2),
            "ok": False,
            "error": str(exc),
            "traceback": traceback.format_exc(),
        }
        (out_dir / "report.json").write_text(json.dumps(err, ensure_ascii=False, indent=2), encoding="utf-8")
        (FAILED_DIR / f"{job_id}.json").write_text(json.dumps(err, ensure_ascii=False, indent=2), encoding="utf-8")
        claimed_path.unlink(missing_ok=True)
        print(f"[{WORKER_ID}] ERROR job={job_id}: {exc}", flush=True)


def main():
    ensure_dirs()
    print(f"[{WORKER_ID}] FreeCAD worker ready. data={DATA_DIR} ollama={OLLAMA_URL}", flush=True)
    once = os.environ.get("RUN_ONCE", "0") == "1"
    while True:
        claimed = claim_next_job()
        if claimed is None:
            if once:
                print(f"[{WORKER_ID}] Queue empty, exiting (RUN_ONCE=1).", flush=True)
                return
            time.sleep(POLL_INTERVAL)
            continue
        process_job(claimed)


if __name__ == "__main__":
    main()
