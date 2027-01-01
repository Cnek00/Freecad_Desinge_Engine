# Headless FreeCAD + Python production worker image
# Supports scaling to 6–10+ parallel replicas for batch CAD generation (1,000+ parts)
FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    FREECAD_CMD=/usr/bin/freecadcmd \
    DATA_DIR=/data \
    OLLAMA_URL=http://ollama:11434/api/chat \
    MODEL_NAME=gemma4-freecad:latest \
    POLL_INTERVAL=1.0

RUN apt-get update && apt-get install -y --no-install-recommends \
        freecad-python3 \
        freecad-runtime \
        python3 \
        python3-pip \
        python3-requests \
        python3-numpy \
        ca-certificates \
        curl \
    && rm -rf /var/lib/apt/lists/* \
    && ln -sf $(command -v freecadcmd || command -v FreeCADCmd || echo /usr/bin/freecadcmd) /usr/local/bin/freecadcmd

WORKDIR /app

# Copy rule engine, parametric generators, and bridge
COPY gemma4_freecad_project/rule_engine_01.py /app/
COPY gemma4_freecad_project/materials.json /app/
COPY gemma4_freecad_project/motors.json /app/
COPY gemma4_freecad_project/freecad_mcp_bridge_03.py /app/
COPY gemma4_freecad_project/housing_generator.py /app/
COPY gemma4_freecad_project/robot_hand_generator.py /app/
COPY gemma4_freecad_project/grtech_robot_hand_generator.py /app/
COPY gemma4_freecad_project/stealth_robot_hand_generator.py /app/
COPY gemma4_freecad_project/bouquet_generator.py /app/
COPY gemma4_freecad_project/angel_makeup_organizer_generator.py /app/
COPY gemma4_freecad_project/angel_vase_holder_generator.py /app/
COPY gemma4_freecad_project/art_nouveau_wave_holder_generator.py /app/
COPY worker/worker.py /app/worker.py

# Shared volume mount point for job queue & CAD outputs
RUN mkdir -p /data/jobs/pending /data/jobs/processing /data/jobs/done /data/jobs/failed /data/outputs

ENV FREECAD_CMD=/usr/local/bin/freecadcmd

CMD ["python3", "/app/worker.py"]
