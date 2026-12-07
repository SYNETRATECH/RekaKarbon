#!/usr/bin/env sh
set -eu

# Seed persistent ML model volume on first boot if empty
if [ ! -f /app/ml/models/anomaly_pipeline.onnx ] && [ -d /app/ml/models-seed ]; then
  echo "[entrypoint] Seeding initial ML model artifacts into /app/ml/models..."
  mkdir -p /app/ml/models
  cp -a /app/ml/models-seed/. /app/ml/models/
fi

mkdir -p /app/ml/data/production

exec "$@"
