#!/usr/bin/env python3
"""Enqueue a sample batch of parametric CAD jobs for the Docker worker pool."""
import argparse
import json
from pathlib import Path

PENDING_DIR = Path(__file__).resolve().parent.parent / "data" / "jobs" / "pending"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=10, help="Number of demo jobs to enqueue")
    args = parser.parse_args()

    PENDING_DIR.mkdir(parents=True, exist_ok=True)
    for i in range(1, args.count + 1):
        z_sun = 12 + (i % 5) * 3
        z_planet = 12 + (i % 4) * 3
        z_ring = z_sun + 2 * z_planet
        m = round(1.0 + (i % 4) * 0.5, 2)
        job = {
            "id": f"gear_{i:04d}",
            "type": "planetary_gear",
            "params": {
                "z_sun": z_sun,
                "z_planet": z_planet,
                "z_ring": z_ring,
                "m": m,
                "thickness": round(m * 8.0, 1),
                "backlash": 0.16,
                "wall": 4.0,
                "n_planets": 3 if (z_sun + z_ring) % 3 == 0 else 2,
                "shaft_d": 8.0,
            },
        }
        (PENDING_DIR / f"{job['id']}.json").write_text(json.dumps(job, indent=2), encoding="utf-8")

    print(f"[✓] {args.count} adet iş kuyruğa eklendi -> {PENDING_DIR}")


if __name__ == "__main__":
    main()
