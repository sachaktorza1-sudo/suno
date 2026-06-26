#!/bin/bash
# Lance le pipeline VOHRA (venv + ffmpeg moviepy inclus).
set -e
cd "$(dirname "$0")"
source .venv/bin/activate
python vohra_clip_pipeline.py "$@"
