#!/bin/bash
# Script to download and setup BMO Assistant models
# This script handles downloading all required ML models for the project

set -e

MODELS_DIR="models"
mkdir -p "$MODELS_DIR"

echo "📦 Downloading BMO Assistant models..."

# OpenWakeWord models
echo "⏳ Downloading OpenWakeWord model (bmo.onnx)..."
mkdir -p "$MODELS_DIR"
# Using huggingface model - adjust URL if needed
# For now, assuming models exist locally in the repo or will be added manually
# Users can download from: https://huggingface.co/openwakeword/models

# TTS Models
echo "⏳ Downloading Piper TTS models..."
mkdir -p "$MODELS_DIR/tts/en"
mkdir -p "$MODELS_DIR/tts/es"
mkdir -p "$MODELS_DIR/tts/de"

# English TTS
wget -q -O "$MODELS_DIR/tts/en/en_GB-semaine-medium.onnx" \
  "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/semaine/medium/en_GB-semaine-medium.onnx" || \
  echo "⚠️  Could not download English voice model. Download manually from: https://huggingface.co/rhasspy/piper-voices"

wget -q -O "$MODELS_DIR/tts/en/en_GB-semaine-medium.onnx.json" \
  "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_GB/semaine/medium/en_GB-semaine-medium.onnx.json" || true

# Spanish TTS
wget -q -O "$MODELS_DIR/tts/es/es_ES-mls_10246-low.onnx" \
  "https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/mls_10246/low/es_ES-mls_10246-low.onnx" || \
  echo "⚠️  Could not download Spanish voice model. Download manually from: https://huggingface.co/rhasspy/piper-voices"

wget -q -O "$MODELS_DIR/tts/es/es_ES-mls_10246-low.onnx.json" \
  "https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_ES/mls_10246/low/es_ES-mls_10246-low.onnx.json" || true

# German TTS
wget -q -O "$MODELS_DIR/tts/de/de_DE-eva_k-x_low.onnx" \
  "https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE/eva_k/low/de_DE-eva_k-x_low.onnx" || \
  echo "⚠️  Could not download German voice model. Download manually from: https://huggingface.co/rhasspy/piper-voices"

wget -q -O "$MODELS_DIR/tts/de/de_DE-eva_k-x_low.onnx.json" \
  "https://huggingface.co/rhasspy/piper-voices/resolve/main/de/de_DE/eva_k/low/de_DE-eva_k-x_low.onnx.json" || true

echo "✅ Model setup complete!"
echo ""
echo "⚠️  Manual downloads needed:"
echo "  1. OpenWakeWord model (bmo.onnx): https://huggingface.co/openwakeword/models"
echo "     Place in: models/"
echo "  2. Whisper models are auto-downloaded on first run to: models/whisper/"
echo ""
