# Production Docker Deployment (6–10+ Parallel CAD Workers)

Run **1,000–1,200+ parametric FreeCAD parts** reliably across **6–10 parallel headless FreeCAD containers** sharing an atomic job queue.

## Architecture

```text
./data/jobs/pending/*.json  -->  [6–10x freecad-worker containers]  -->  ./data/outputs/<job_id>/
                                            |                                 ├── model_output.FCStd
                                            v                                 ├── model_output.step
                                  [1x shared Ollama GPU]                      └── report.json
                               (host or --profile gpu server)
```

- **Zero race conditions:** Workers claim jobs atomically via `os.rename()` from `pending/` to `processing/<worker_id>__<job>.json`.
- **Fault isolation:** If one part crashes or times out, only that job moves to `data/jobs/failed/` with its full traceback — all other workers keep running.
- **Enterprise-ready:** Replace the filesystem queue with Redis/Celery/RabbitMQ/SQS without changing any FreeCAD geometry handlers.

## 1. Start the Worker Pool

**On a Linux / Cloud GPU server (Ollama + 6 FreeCAD workers):**
```bash
OLLAMA_URL=http://ollama:11434/api/chat docker compose --profile gpu up --build -d --scale freecad-worker=6
```

**On macOS / Local dev (uses host Ollama with Apple Silicon GPU + 6 FreeCAD workers):**
```bash
docker compose up --build -d --scale freecad-worker=6
```

**Scale up to 10 workers for large batches (1,000–1,200 parts):**
```bash
docker compose up -d --scale freecad-worker=10
```

## 2. Enqueue Jobs

Generate a sample batch:
```bash
python3 worker/enqueue_demo.py --count 10
```

Supported JSON job types in `./data/jobs/pending/<id>.json`:
- `planetary_gear` — deterministic, phase-aligned involute planetary gearbox
- `housing` — parametric NEMA17/NEMA23 outer housing & M5 flange
- `llm_prompt` — sends natural-language prompt through `rule_engine_01.py` + Ollama (`MODEL_NAME`) with deterministic fallback
- `python_script` — runs an arbitrary FreeCAD Python script (`doc` is automatically exported to `.FCStd` and `.step`)

## 3. Monitor Progress

```bash
echo "pending: $(ls data/jobs/pending | wc -l)"
echo "processing: $(ls data/jobs/processing | wc -l)"
echo "done: $(ls data/jobs/done | wc -l)"
echo "failed: $(ls data/jobs/failed | wc -l)"
```

View worker logs:
```bash
docker compose logs -f freecad-worker
```

## 4. Stop

```bash
docker compose down
```
