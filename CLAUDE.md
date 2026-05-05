# CLAUDE.md — SignSpeak: Real-Time ASL Fingerspelling Recognition on ESP32S3

## Project Overview

SignSpeak is an embedded AI system that recognizes ASL fingerspelling letters (A–Z) plus SPACE, DELETE, and NOTHING gestures in real time on a Seeed Studio XIAO ESP32S3 Sense microcontroller. All inference runs on-device with no cloud dependency. Recognized letters are displayed on an OLED screen and streamed over BLE to a Flutter companion app.

**Authors:** Peter Sayegh, Arka Khorchidian (Columbia University)

---

## Repository Structure

```
SignSpeak/
├── CLAUDE.md                    # This file — autonomous build spec
├── README.md                    # Project overview, setup instructions, demo
├── training/                    # PyTorch model training pipeline
│   ├── requirements.txt         # Python dependencies (torch, torchvision, onnx, etc.)
│   ├── config.yaml              # Hyperparameters, paths, training settings
│   ├── dataset/
│   │   ├── download_kaggle.py   # Script to download ASL Alphabet dataset from Kaggle
│   │   ├── prepare_dataset.py   # Resize to 96×96 grayscale, train/val/test split
│   │   └── augmentation.py      # Data augmentation pipeline (rotation, brightness, noise)
│   ├── models/
│   │   ├── signspeak_cnn.py     # Lightweight CNN (depthwise-separable convolutions)
│   │   ├── mobilenet_tiny.py    # MobileNet-v2 variant (backup architecture)
│   │   └── __init__.py
│   ├── train.py                 # Main training script
│   ├── evaluate.py              # Evaluation: confusion matrix, per-class accuracy, F1
│   ├── compression/
│   │   ├── ptq.py               # Post-training quantization (INT8 via TFLite)
│   │   ├── qat.py               # Quantization-aware training (PyTorch native)
│   │   ├── pruning.py           # Structured/unstructured pruning experiments
│   │   └── compare.py           # Side-by-side comparison: accuracy vs. size vs. latency
│   ├── export/
│   │   ├── to_onnx.py           # PyTorch → ONNX export
│   │   ├── to_tflite.py         # ONNX → TFLite INT8 conversion with calibration dataset
│   │   └── to_c_header.py       # TFLite → C array header (xxd) for firmware embedding
│   └── finetune/
│       ├── finetune.py          # Fine-tune last 1–2 layers on on-device captured data
│       └── README.md            # Instructions for collecting on-device calibration data
├── firmware/                    # ESP32S3 PlatformIO firmware
│   ├── platformio.ini           # PlatformIO config (board: seeed_xiao_esp32s3)
│   ├── src/
│   │   ├── main.cpp             # Entry point, setup/loop, module orchestration
│   │   ├── camera.h / camera.cpp        # OV2640 initialization, frame capture at 15 fps
│   │   ├── preprocessing.h / .cpp       # Downscale to 96×96 grayscale, background subtraction ROI
│   │   ├── model.h / model.cpp          # TFLite Micro interpreter, inference runner
│   │   ├── model_data.h                 # Auto-generated C array from to_c_header.py
│   │   ├── smoothing.h / smoothing.cpp  # Majority vote over 5 consecutive predictions
│   │   ├── display.h / display.cpp      # SSD1306 OLED driver, letter + word buffer rendering
│   │   ├── ble_comm.h / ble_comm.cpp    # BLE GATT server, character streaming
│   │   ├── imu_wake.h / imu_wake.cpp    # MPU6050 wake-on-motion, light sleep management
│   │   └── config.h                     # Pin definitions, thresholds, buffer sizes
│   ├── lib/
│   │   └── tfmicro/             # TensorFlow Lite Micro library (ESP32 build)
│   └── test/
│       ├── test_preprocessing.cpp       # Unit tests for image pipeline
│       ├── test_smoothing.cpp           # Unit tests for temporal voting
│       └── test_ble.cpp                 # BLE characteristic read/write tests
├── app/                         # Flutter BLE companion app
│   ├── pubspec.yaml             # Dependencies (flutter_reactive_ble)
│   ├── lib/
│   │   ├── main.dart            # App entry point
│   │   ├── ble_manager.dart     # BLE scanning, connection, characteristic subscription
│   │   ├── text_display.dart    # Large text display widget, word history
│   │   └── settings.dart        # Connection settings, font size, clear history
│   ├── android/                 # Android-specific config (BLE permissions)
│   └── ios/                     # iOS-specific config (BLE background modes)
├── hardware/
│   ├── wiring_diagram.png       # Fritzing or KiCad wiring schematic
│   ├── bom.md                   # Bill of materials with part numbers and costs
│   ├── assembly.md              # Step-by-step assembly instructions with photos
│   └── 3d_print/               # STL files for desk mount / hand positioning guide
├── docs/
│   ├── architecture.md          # Detailed system architecture writeup
│   ├── model_comparison.md      # PTQ vs. QAT vs. pruning results table
│   └── demo.md                  # Demo instructions, expected behavior
└── scripts/
    ├── benchmark_latency.py     # Serial-based latency measurement from host PC
    ├── collect_data.py          # Serial frame capture for on-device dataset collection
    └── flash_model.sh           # One-command build + flash script
```

---

## Design Decisions (Locked)

These decisions are finalized and should not be revisited during implementation:

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Training framework | PyTorch | Full control for compression ablations (PTQ/QAT/pruning comparison deliverable) |
| Model architecture | Custom lightweight CNN with depthwise-separable convolutions | MobileNet-style blocks, 3–4 conv layers, target <100 KB INT8 |
| Number of classes | 29 (A–Z + SPACE + DELETE + NOTHING) | SPACE/DELETE enable word buffer UX; NOTHING serves as idle gate |
| Input resolution | 96×96 grayscale | Balances detail vs. compute; fits ESP32S3 SRAM comfortably |
| Hand detection | Background subtraction (reference frame on boot/button) | Lighting/skin-tone agnostic, near-zero compute cost |
| Dataset strategy | Kaggle ASL Alphabet pretrain → fine-tune on OV2640-captured data | Closes domain gap between studio images and real camera |
| Temporal smoothing | Majority vote over 5 consecutive predictions | Suppresses flicker without adding latency |
| IMU role | Wake-on-motion trigger only (not model input) | Simplifies firmware; IMU data doesn't help static pose classification |
| Quantization export | PyTorch → ONNX → TFLite INT8 (with representative calibration set) | Well-documented path, scriptable for reproducibility |
| Inference runtime | TensorFlow Lite Micro | First-class ESP32 support, C++ integration with PlatformIO |
| BLE companion app | Flutter (flutter_reactive_ble) | Single codebase iOS/Android, simple GATT text streaming |
| Build system | PlatformIO (Arduino framework) | Better dependency management than Arduino IDE, CLI-friendly |
| On-device data collection | Edge Impulse serial pipeline OR custom serial frame capture script | Use EI if convenient, but training stays in PyTorch |

---

## Phase 1: Training Pipeline (Python/PyTorch)

### 1.1 Environment Setup

```
Python 3.10+
PyTorch >= 2.0
torchvision
onnx
onnxruntime
tensorflow >= 2.15 (for TFLite converter only)
numpy, matplotlib, scikit-learn, pyyaml, tqdm
```

### 1.2 Dataset Preparation (`training/dataset/`)

**Source:** Kaggle ASL Alphabet Dataset (~87,000 images, 29 classes: A–Z, SPACE, DELETE, NOTHING)
- Download via Kaggle API: `kaggle datasets download -d grassknoted/asl-alphabet`
- Images are 200×200 RGB; resize to 96×96 grayscale
- Train/val/test split: 80/10/10, stratified by class
- Store as flat directory structure: `data/{split}/{class_label}/{image_id}.png`

**Augmentation (training only):**
- Random rotation: ±15°
- Random brightness/contrast jitter: ±20%
- Random horizontal flip: NO (ASL letters are NOT flip-invariant — J/Z are directional)
- Gaussian noise: σ = 0.01–0.03 (simulates OV2640 sensor noise)
- Random crop + resize: crop 80–100% of frame, resize back to 96×96
- Random perspective warp: ±10% (simulates hand angle variation)

### 1.3 Model Architecture (`training/models/signspeak_cnn.py`)

```
SignSpeakCNN:
  Input: 1×96×96 (grayscale)
  
  Block 1: Conv2d(1, 16, 3, stride=2, pad=1) → BN → ReLU6      # 48×48×16
  Block 2: DepthwiseSeparable(16, 32, stride=2)                   # 24×24×32
  Block 3: DepthwiseSeparable(32, 64, stride=2)                   # 12×12×64
  Block 4: DepthwiseSeparable(64, 128, stride=2)                  # 6×6×128
  
  Global Average Pooling                                           # 128
  Dropout(0.2)
  Linear(128, 29)                                                  # 29 classes
  
  DepthwiseSeparable(in, out, stride):
    DepthwiseConv2d(in, in, 3, stride, pad=1, groups=in) → BN → ReLU6
    PointwiseConv2d(in, out, 1) → BN → ReLU6
```

**Target metrics:**
- Parameter count: <200K
- INT8 model size: <100 KB
- FP32 validation accuracy: ≥92%
- INT8 validation accuracy: ≥88%

**Backup architecture:** If the custom CNN underperforms, fall back to `training/models/mobilenet_tiny.py` — a width-multiplier=0.25 MobileNet-v2 with the same input/output spec.

### 1.4 Training (`training/train.py`)

**Hyperparameters (in `config.yaml`):**
```yaml
training:
  epochs: 50
  batch_size: 64
  optimizer: adam
  learning_rate: 0.001
  lr_scheduler: cosine_annealing
  weight_decay: 1e-4
  early_stopping_patience: 10
  
model:
  architecture: signspeak_cnn  # or mobilenet_tiny
  input_size: 96
  num_classes: 29
  dropout: 0.2

paths:
  data_dir: ./data
  checkpoint_dir: ./checkpoints
  export_dir: ./exports
```

**Training loop requirements:**
- Save best model checkpoint by validation accuracy
- Log training/validation loss and accuracy per epoch (CSV + matplotlib plots)
- Generate confusion matrix on test set after training completes
- Report per-class precision, recall, F1-score
- Track peak GPU memory usage

### 1.5 Model Compression Comparison (`training/compression/`)

This is a key deliverable. Run all three methods on the same trained base model and produce a comparison table.

**Post-Training Quantization (`ptq.py`):**
- Export PyTorch → ONNX → TFLite
- Apply INT8 quantization with representative dataset (1000 random training images)
- Measure: accuracy drop, model size (bytes), simulated inference time

**Quantization-Aware Training (`qat.py`):**
- Insert fake quantization nodes into the PyTorch model
- Fine-tune for 10 additional epochs with quantization simulation
- Export the QAT model to TFLite INT8
- Measure same metrics

**Pruning (`pruning.py`):**
- Apply L1-norm structured pruning at 30%, 50%, 70% sparsity levels
- Fine-tune pruned model for 10 epochs
- Export each pruned model to TFLite INT8
- Measure same metrics

**Comparison output (`compare.py`):**
- Markdown table and bar chart comparing all variants
- Columns: Method, Sparsity (if applicable), Test Accuracy (%), Model Size (KB), Est. Inference Time (ms)
- Select the best variant for deployment (optimize for accuracy at <100 KB constraint)

### 1.6 Export Pipeline (`training/export/`)

```bash
# Full pipeline from trained checkpoint to firmware-ready header
python export/to_onnx.py --checkpoint checkpoints/best.pth --output exports/signspeak.onnx
python export/to_tflite.py --onnx exports/signspeak.onnx --output exports/signspeak.tflite \
    --calibration-dir data/train --num-calibration 1000
python export/to_c_header.py --tflite exports/signspeak.tflite --output ../firmware/src/model_data.h \
    --array-name signspeak_model_data
```

**to_tflite.py must:**
- Load ONNX model
- Convert via `tf.lite.TFLiteConverter`
- Set `optimizations = [tf.lite.Optimize.DEFAULT]`
- Provide representative dataset generator for full INT8 quantization
- Set input/output types to INT8
- Verify output tensor shape is (1, 29)
- Print final model size in KB

**to_c_header.py must:**
- Read .tflite binary
- Output C header with `const unsigned char signspeak_model_data[] PROGMEM = { ... };`
- Include `const unsigned int signspeak_model_data_len = ...;`
- Add model metadata comment (date, source checkpoint, accuracy)

### 1.7 Fine-Tuning on Device Data (`training/finetune/`)

After collecting ~50–100 images per class from the actual OV2640 camera:
- Freeze all layers except Block 4 + classifier head
- Fine-tune for 20 epochs with lr=0.0001
- Re-run export pipeline with fine-tuned checkpoint
- Compare accuracy before/after fine-tuning on device-captured test set

---

## Phase 2: Firmware (C++/PlatformIO)

### 2.1 PlatformIO Configuration (`firmware/platformio.ini`)

```ini
[env:xiao_esp32s3]
platform = espressif32
board = seeed_xiao_esp32s3
framework = arduino
board_build.partitions = no_ota.csv
board_build.flash_mode = qio
board_build.f_flash = 80000000L
board_build.arduino.memory_type = qio_opi
monitor_speed = 115200
lib_deps =
    adafruit/Adafruit SSD1306
    adafruit/Adafruit GFX Library
    adafruit/Adafruit MPU6050
    tensorflow/TensorFlowLite_ESP32
build_flags =
    -DTF_LITE_STATIC_MEMORY
    -DBOARD_HAS_PSRAM
    -mfix-esp32-psram-cache-issue
```

### 2.2 Main Loop (`firmware/src/main.cpp`)

```
setup():
  1. Initialize serial (115200 baud) for debugging
  2. Initialize I2C bus (SDA/SCL for OLED + IMU)
  3. Initialize SSD1306 OLED display → show "SignSpeak" splash
  4. Initialize MPU6050 → configure wake-on-motion interrupt (threshold: 2g)
  5. Initialize OV2640 camera (640×480, YUV422, 15 fps)
  6. Capture background reference frame (prompt user: "Clear hand from frame")
  7. Initialize TFLite Micro interpreter → allocate tensor arena (50 KB from PSRAM)
  8. Initialize BLE GATT server (service UUID, char UUID for text streaming)
  9. Display "Ready" on OLED

loop():
  1. Check IMU interrupt flag
     - If no motion for >2s AND last prediction was NOTHING for 30 frames:
       Enter light sleep, wake on IMU interrupt
  2. Capture camera frame (640×480 YUV422)
  3. Downscale to 96×96 grayscale
  4. Run background subtraction → extract hand ROI bounding box
     - If no significant foreground detected → classify as NOTHING, skip inference
  5. Copy ROI pixels to model input tensor (quantized INT8: pixel/255.0 → scale+zero_point)
  6. Run TFLite Micro inference
  7. Read output tensor → get predicted class index + confidence score
  8. Feed prediction into temporal smoother (5-frame majority vote)
  9. If smoothed prediction changed:
     a. If NOTHING → do nothing (idle)
     b. If DELETE → remove last char from word buffer
     c. If SPACE → commit word buffer, transmit over BLE, clear buffer
     d. If A–Z → append to word buffer
  10. Update OLED display: current letter (large) + word buffer (small)
  11. If BLE connected → send character notification
  12. Print debug info to serial: prediction, confidence, latency_ms
```

### 2.3 Module Specifications

**camera.h/cpp:**
- `bool camera_init()` — configure OV2640 for 640×480 YUV422 @ 15 fps
- `camera_fb_t* camera_capture()` — non-blocking frame grab, return framebuffer pointer
- `void camera_release(camera_fb_t* fb)` — release framebuffer back to driver
- Use `esp_camera` library (included in ESP32 Arduino core)
- Pin mapping per Seeed XIAO ESP32S3 Sense schematic

**preprocessing.h/cpp:**
- `void preprocess_init()` — allocate 96×96 grayscale buffers in PSRAM
- `void preprocess_capture_background()` — store reference frame (call once on boot/button)
- `bool preprocess_extract_hand(const camera_fb_t* frame, uint8_t* output_96x96)`:
  1. Downscale 640×480 → 96×96 using bilinear interpolation (or nearest-neighbor if too slow)
  2. Convert to grayscale (Y channel from YUV)
  3. Compute absolute difference from background reference
  4. Binary threshold (configurable, default: 25/255)
  5. Find largest connected component (simple flood fill or bounding box of thresholded pixels)
  6. If foreground area < MIN_HAND_AREA (configurable, default: 500 pixels) → return false
  7. Crop to bounding box, resize to 96×96, write to output buffer
  8. Return true

**model.h/cpp:**
- `bool model_init()` — load model from `model_data.h`, create interpreter, allocate tensors
- `int model_predict(const uint8_t* input_96x96, float* confidence)`:
  1. Quantize input: `int8_val = (pixel_float / scale) + zero_point`
  2. Copy to input tensor
  3. Invoke interpreter
  4. Read output tensor, find argmax
  5. Return class index (0–28), set confidence = softmax probability of winner
  6. Report inference time via serial
- Tensor arena size: 50 KB (allocated in PSRAM via `ps_malloc`)
- Target inference latency: <80 ms (leaving 20 ms budget for preprocessing + display)

**smoothing.h/cpp:**
- `void smoother_init()` — zero out history buffer
- `int smoother_feed(int prediction) → int smoothed_prediction`:
  1. Push prediction into circular buffer (size 5)
  2. Return mode (most frequent value in buffer)
  3. On tie → return most recent prediction
- `void smoother_reset()` — call when entering sleep or on user reset

**display.h/cpp:**
- `void display_init()` — initialize SSD1306 via I2C (address 0x3C)
- `void display_splash(const char* text)` — centered text, used for boot messages
- `void display_update(char current_letter, const char* word_buffer, float confidence)`:
  1. Clear display buffer
  2. Top half: current letter in 32px font, confidence percentage
  3. Bottom half: word buffer in 12px font (scroll if >21 chars)
  4. Send buffer to display
- Refresh rate: match inference rate (~10–15 fps), not faster

**ble_comm.h/cpp:**
- `void ble_init(const char* device_name)` — create GATT server
  - Service UUID: `4fafc201-1fb5-459e-8fcc-c5c9c331914b` (or similar custom UUID)
  - Characteristic: UTF-8 text, NOTIFY property
- `void ble_send_char(char c)` — notify connected client with single character
- `void ble_send_word(const char* word)` — notify with complete word string
- `bool ble_is_connected()` — return connection state
- Use NimBLE stack (lighter than Bluedroid, better for ESP32S3)

**imu_wake.h/cpp:**
- `void imu_init()` — configure MPU6050, set wake-on-motion threshold (2g)
- `void imu_enable_interrupt(gpio_num_t pin)` — attach ISR to GPIO interrupt
- `bool imu_motion_detected()` — return and clear interrupt flag
- `void imu_enter_sleep()` — put MPU6050 in low-power wake-on-motion mode
- Motion threshold tuning: 2g default, adjustable in `config.h`

**config.h:**
```cpp
// Pin Definitions (per Seeed XIAO ESP32S3 Sense schematic)
#define I2C_SDA       5
#define I2C_SCL       6
#define IMU_INT_PIN   3

// Preprocessing
#define INPUT_WIDTH   96
#define INPUT_HEIGHT  96
#define BG_THRESHOLD  25      // Background subtraction binary threshold (0–255)
#define MIN_HAND_AREA 500     // Minimum foreground pixels to count as hand present

// Model
#define NUM_CLASSES       29
#define TENSOR_ARENA_SIZE 50*1024  // 50 KB

// Smoothing
#define SMOOTH_WINDOW 5

// Power Management
#define IDLE_TIMEOUT_FRAMES 30  // Frames of NOTHING before entering light sleep

// BLE
#define BLE_DEVICE_NAME "SignSpeak"

// Class Labels
static const char CLASS_LABELS[29] = {
    'A','B','C','D','E','F','G','H','I','J',
    'K','L','M','N','O','P','Q','R','S','T',
    'U','V','W','X','Y','Z',' ', '\b', '_'
    // 26=SPACE, 27=DELETE(\b), 28=NOTHING(_)
};
```

---

## Phase 3: Flutter BLE Companion App

### 3.1 Dependencies (`app/pubspec.yaml`)

```yaml
dependencies:
  flutter:
    sdk: flutter
  flutter_reactive_ble: ^5.3.1
  provider: ^6.1.1
  permission_handler: ^11.3.0
```

### 3.2 Architecture

Minimal 3-screen app:
1. **Scan Screen** — list nearby BLE devices, filter by service UUID, tap to connect
2. **Display Screen** — large text display showing current word + history of committed words
3. **Settings Screen** — font size slider, clear history button, disconnect button

**BLE Manager (`ble_manager.dart`):**
- Scan for devices advertising SignSpeak service UUID
- Connect and subscribe to text characteristic notifications
- Parse incoming bytes as UTF-8 characters
- Emit character stream via `StreamController`
- Handle reconnection on disconnect

**Text Display (`text_display.dart`):**
- Current word buffer: large font (32–48pt), centered
- Word history: scrollable list below, most recent at top
- Character received callback:
  - Regular letter → append to current word
  - SPACE → commit current word to history, clear buffer
  - DELETE → remove last character from buffer

---

## Phase 4: Integration & Testing

### 4.1 Benchmarking (`scripts/benchmark_latency.py`)

- Connect to ESP32S3 via serial
- Parse debug output for per-frame timing: capture_ms, preprocess_ms, inference_ms, total_ms
- Run for 500 frames, report: mean, p50, p95, p99, max
- Target: total_ms p95 < 100 ms

### 4.2 Accuracy Evaluation

- Spell 10 predetermined words (covering all 26 letters at least once)
- Record BLE output vs. ground truth
- Report character-level accuracy and word-level accuracy
- Test under 3 lighting conditions: bright desk lamp, dim room, natural window light
- Test with 3 different users (varying hand sizes, skin tones)

### 4.3 Power Profiling

- Measure current draw in each state: active inference, light sleep, BLE connected idle
- Estimate battery life with 500mAh LiPo at 50% duty cycle
- Report in `docs/architecture.md`

---

## Build & Flash Commands

```bash
# ========== TRAINING ==========
cd training
pip install -r requirements.txt

# Download and prepare dataset
python dataset/download_kaggle.py
python dataset/prepare_dataset.py --output-dir ./data --size 96

# Train base model
python train.py --config config.yaml

# Run compression comparison
python compression/ptq.py --checkpoint checkpoints/best.pth
python compression/qat.py --checkpoint checkpoints/best.pth
python compression/pruning.py --checkpoint checkpoints/best.pth --sparsity 0.3 0.5 0.7
python compression/compare.py --results-dir ./compression_results

# Export best model to firmware
python export/to_onnx.py --checkpoint checkpoints/best.pth --output exports/signspeak.onnx
python export/to_tflite.py --onnx exports/signspeak.onnx --output exports/signspeak.tflite
python export/to_c_header.py --tflite exports/signspeak.tflite --output ../firmware/src/model_data.h

# ========== FIRMWARE ==========
cd firmware
pio run -e xiao_esp32s3              # Build
pio run -e xiao_esp32s3 -t upload    # Flash
pio device monitor                    # Serial monitor

# ========== APP ==========
cd app
flutter pub get
flutter run                           # Run on connected device
```

---

## Implementation Order

Build in this exact sequence to maintain a working system at each stage:

1. **`training/dataset/`** — Download, prepare, verify dataset loads correctly
2. **`training/models/signspeak_cnn.py`** — Define architecture, verify forward pass with dummy input
3. **`training/train.py`** — Train to convergence, verify ≥92% val accuracy
4. **`training/evaluate.py`** — Generate confusion matrix, identify weak classes
5. **`training/export/`** — Full export pipeline to .tflite and C header
6. **`training/compression/`** — Run all three compression methods, generate comparison
7. **`firmware/src/model.h/cpp`** — TFLite Micro inference on ESP32S3 with hardcoded test input
8. **`firmware/src/camera.h/cpp`** — Camera capture, serial JPEG preview to verify
9. **`firmware/src/preprocessing.h/cpp`** — Background subtraction + downscale pipeline
10. **`firmware/src/main.cpp`** — Integrate camera → preprocessing → model, print predictions to serial
11. **`firmware/src/smoothing.h/cpp`** — Add temporal voting, verify flicker reduction
12. **`firmware/src/display.h/cpp`** — OLED output, word buffer logic
13. **`firmware/src/imu_wake.h/cpp`** — Motion-triggered wake/sleep
14. **`firmware/src/ble_comm.h/cpp`** — BLE GATT server, character streaming
15. **`app/`** — Flutter companion app, test end-to-end BLE communication
16. **`training/finetune/`** — Collect on-device data, fine-tune, re-export, re-flash
17. **`scripts/benchmark_latency.py`** — Final performance benchmarking
18. **`docs/`** — Architecture writeup, model comparison results, demo instructions
19. **`hardware/`** — Wiring diagram, BOM, assembly guide, 3D print files

---

## Key Constraints & Guardrails

- **Model binary must be <100 KB** — if the INT8 TFLite exceeds this after compression, reduce channel widths or drop Block 4 channels from 128 to 96
- **Total per-frame latency <100 ms** — if preprocessing is slow, switch from bilinear to nearest-neighbor downscaling; if inference is slow, consider smaller model or further pruning
- **RAM budget: ~320 KB SRAM + 8 MB PSRAM** — tensor arena goes in PSRAM; camera framebuffers use DMA in SRAM; preprocessing buffers go in PSRAM
- **No horizontal flip augmentation** — ASL letters are chirally distinct
- **No cloud dependencies at runtime** — WiFi is disabled in firmware; only BLE is active
- **Background subtraction reference frame must be recapturable** — provide a button or boot-time prompt; don't assume static backgrounds persist indefinitely
- **BLE MTU: 20 bytes default** — sufficient for single UTF-8 characters; negotiate higher MTU only if streaming full words
- **NOTHING class is critical** — without it, the model will hallucinate letters when no hand is present; ensure NOTHING class has strong representation in training data

---

## Open Questions (Resolve During Implementation)

- [ ] Exact pin mapping for IMU interrupt on XIAO ESP32S3 — verify against schematic during hardware setup
- [ ] NimBLE vs. Bluedroid — benchmark BLE stack RAM usage; NimBLE preferred but verify ESP32S3 Arduino core support
- [ ] Edge Impulse data collection vs. custom serial script — try EI first; fall back to `scripts/collect_data.py` if setup is painful
- [ ] Optimal background subtraction threshold — will need empirical tuning per lighting condition; consider adaptive thresholding if fixed value is insufficient
- [ ] MobileNet-v2 backup — only build `mobilenet_tiny.py` if `signspeak_cnn.py` fails to reach 88% INT8 accuracy
