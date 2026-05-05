#!/usr/bin/env bash
# flash_model.sh — One-command build + flash for SignSpeak firmware
#
# Usage:
#   ./scripts/flash_model.sh                    # build + flash with auto-detected port
#   ./scripts/flash_model.sh --port /dev/tty.*  # specify port
#   ./scripts/flash_model.sh --build-only        # just build, don't flash
#   ./scripts/flash_model.sh --monitor           # flash + open serial monitor

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
FIRMWARE_DIR="$PROJECT_ROOT/firmware"
TRAINING_DIR="$PROJECT_ROOT/training"

PORT=""
BUILD_ONLY=false
MONITOR=false

# Parse args
while [[ $# -gt 0 ]]; do
    case $1 in
        --port) PORT="$2"; shift 2 ;;
        --build-only) BUILD_ONLY=true; shift ;;
        --monitor) MONITOR=true; shift ;;
        *) echo "Unknown argument: $1"; exit 1 ;;
    esac
done

echo "========================================"
echo " SignSpeak Build + Flash"
echo "========================================"

# Step 1: Check that model_data.h is not a placeholder
MODEL_HEADER="$FIRMWARE_DIR/src/model_data.h"
if grep -q "Placeholder" "$MODEL_HEADER"; then
    echo ""
    echo "WARNING: model_data.h is still a placeholder!"
    echo "Run the export pipeline first:"
    echo ""
    echo "  cd training"
    echo "  python export/to_onnx.py --checkpoint checkpoints/best.pth \\"
    echo "      --output exports/signspeak.onnx"
    echo "  python export/to_tflite.py --onnx exports/signspeak.onnx \\"
    echo "      --output exports/signspeak.tflite \\"
    echo "      --calibration-dir data/train"
    echo "  python export/to_c_header.py --tflite exports/signspeak.tflite \\"
    echo "      --output ../firmware/src/model_data.h"
    echo ""
    read -p "Continue anyway? [y/N] " confirm
    if [[ "$confirm" != "y" && "$confirm" != "Y" ]]; then
        exit 1
    fi
fi

# Step 2: Build
echo ""
echo "[1/3] Building firmware ..."
cd "$FIRMWARE_DIR"
pio run -e xiao_esp32s3

echo ""
echo "Build successful."

if $BUILD_ONLY; then
    echo "Build-only mode. Done."
    exit 0
fi

# Step 3: Flash
echo ""
echo "[2/3] Flashing ..."
if [[ -n "$PORT" ]]; then
    pio run -e xiao_esp32s3 -t upload --upload-port "$PORT"
else
    pio run -e xiao_esp32s3 -t upload
fi

echo ""
echo "Flash successful."

# Step 4: Monitor (optional)
if $MONITOR; then
    echo ""
    echo "[3/3] Opening serial monitor (Ctrl+C to exit) ..."
    sleep 1
    if [[ -n "$PORT" ]]; then
        pio device monitor --port "$PORT"
    else
        pio device monitor
    fi
fi

echo ""
echo "Done! SignSpeak is running on the device."
