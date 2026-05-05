# SignSpeak — Real-Time ASL Fingerspelling on ESP32S3

**Authors:** Peter Sayegh, Arka Khorchidian — Columbia University

SignSpeak is an embedded AI system that recognizes ASL fingerspelling letters (A–Z) plus SPACE, DELETE, and NOTHING gestures in real time on a Seeed Studio XIAO ESP32S3 Sense. All inference runs on-device with no cloud dependency. Recognized letters are displayed on an OLED screen and streamed over BLE to a Flutter companion app.

---

## Quick Start

### 1. Train the model

```bash
cd training
pip install -r requirements.txt

# Download and prepare dataset (requires Kaggle credentials)
python dataset/download_kaggle.py
python dataset/prepare_dataset.py \
    --input-dir ./raw_data/asl_alphabet_raw/asl_alphabet_train/asl_alphabet_train \
    --output-dir ./data

# Train (~50 epochs, ~2–4 hours on GPU)
python train.py --config config.yaml

# Evaluate on test set
python evaluate.py --checkpoint checkpoints/best.pth

# Export to firmware-ready C header
python export/to_onnx.py --checkpoint checkpoints/best.pth --output exports/signspeak.onnx
python export/to_tflite.py --onnx exports/signspeak.onnx --output exports/signspeak.tflite \
    --calibration-dir data/train
python export/to_c_header.py --tflite exports/signspeak.tflite \
    --output ../firmware/src/model_data.h
```

### 2. Flash firmware

```bash
cd firmware
./scripts/flash_model.sh --monitor
# or manually:
pio run -e xiao_esp32s3 -t upload
pio device monitor
```

### 3. Run the app

```bash
cd app
flutter pub get
flutter run
```

---

## Repository Structure

```
SignSpeak/
├── training/          # PyTorch training pipeline
│   ├── dataset/       # Download + prepare ASL Alphabet dataset
│   ├── models/        # SignSpeakCNN + MobileNetTiny architectures
│   ├── compression/   # PTQ, QAT, pruning comparison
│   ├── export/        # PyTorch → ONNX → TFLite → C header
│   └── finetune/      # Domain adaptation on OV2640-captured data
├── firmware/          # ESP32S3 PlatformIO C++ firmware
│   └── src/           # camera, preprocessing, model, smoothing, display, BLE, IMU
├── app/               # Flutter BLE companion app
│   └── lib/           # BLE manager, text display, settings
├── hardware/          # BOM, assembly guide, 3D print files
├── docs/              # Architecture, model comparison, demo guide
└── scripts/           # Latency benchmarking, data collection, flash helper
```

---

## Target Specs

| Metric | Target | Status |
|--------|--------|--------|
| Classes | 29 (A–Z + SPACE + DELETE + NOTHING) | ✓ |
| Input resolution | 96×96 grayscale | ✓ |
| FP32 val accuracy | ≥92% | TBD |
| INT8 test accuracy | ≥88% | TBD |
| Model size (INT8) | <100 KB | TBD |
| Per-frame latency P95 | <100 ms | TBD |
| RAM usage | <50 KB tensor arena (PSRAM) | ✓ |
| Cloud dependency | None | ✓ |

---

## Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Training framework | PyTorch | Full control for compression ablations |
| Model architecture | Custom CNN (depthwise-separable) | <200K params, MobileNet-style efficiency |
| Hand detection | Background subtraction | Lighting/skin-tone agnostic, near-zero compute |
| Temporal smoothing | 5-frame majority vote | Suppresses flicker, no latency penalty |
| Quantization export | PyTorch→ONNX→TFLite INT8 | Scriptable, reproducible |
| Inference runtime | TFLite Micro | First-class ESP32 support |
| BLE stack | NimBLE | Lighter than Bluedroid, better ESP32S3 support |
| App framework | Flutter | Single codebase iOS/Android |
| No horizontal flip augmentation | — | ASL letters are chirally distinct |

---

## License

MIT License — see LICENSE file.

---

## Citation

If you use this work, please cite:
> P. Sayegh and A. Khorchidian, "SignSpeak: Real-Time ASL Fingerspelling on ESP32S3," Columbia University, 2026.
