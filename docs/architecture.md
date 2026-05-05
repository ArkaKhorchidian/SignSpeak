# SignSpeak System Architecture

**Authors:** Peter Sayegh, Arka Khorchidian — Columbia University

---

## Overview

SignSpeak is a fully on-device ASL fingerspelling recognition system. It recognizes 29 gesture classes (A–Z + SPACE + DELETE + NOTHING) in real time on a Seeed Studio XIAO ESP32S3 Sense microcontroller, with no cloud dependency. Recognized letters are displayed on an OLED screen and streamed via BLE to a Flutter companion app.

---

## System Block Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    XIAO ESP32S3 Sense                        │
│                                                              │
│  OV2640 Camera ──► Preprocessing ──► TFLite Micro Model     │
│   96×96 Gray       BG Subtraction     INT8 Inference        │
│                    ROI Extraction     <80 ms latency         │
│                         │                    │               │
│                         ▼                    ▼               │
│                   NOTHING gate     Temporal Smoother         │
│                   (skip idle)      (5-frame majority vote)   │
│                                           │                  │
│                         ┌─────────────────┘                  │
│                         ▼                                    │
│                   Word Buffer logic                          │
│                   A–Z: append | SPACE: commit | DEL: pop     │
│                         │                                    │
│               ┌─────────┴──────────┐                        │
│               ▼                    ▼                         │
│         SSD1306 OLED          NimBLE GATT                    │
│         Display               Server                         │
│                               (NOTIFY)                       │
└───────────────────────────────────┬─────────────────────────┘
                                    │ BLE
                                    ▼
                            Flutter App (iOS/Android)
                            Large text display + word history
```

---

## Hardware Components

| Component | Part | Notes |
|-----------|------|-------|
| MCU | Seeed XIAO ESP32S3 Sense | Xtensa LX7 @ 240 MHz, 8 MB PSRAM, 8 MB flash |
| Camera | OV2640 (onboard) | 200×200 → configured for 96×96 grayscale |
| Display | SSD1306 0.96" OLED | 128×64, I2C @ 0x3C |
| IMU | MPU6050 | Wake-on-motion only; data not used in model |
| Power | USB-C or 3.7V LiPo | JST connector on XIAO |

---

## Software Stack

### Training Pipeline (Host, Python/PyTorch)
- **Dataset:** Kaggle ASL Alphabet (~87K images) → 96×96 grayscale, 80/10/10 split
- **Model:** SignSpeakCNN (depthwise-separable, <200K params, <100 KB INT8)
- **Export path:** PyTorch → ONNX → TFLite INT8 (representative calibration)
- **Compression:** PTQ / QAT / L1-Norm Pruning — side-by-side comparison deliverable

### Firmware (ESP32S3, C++/PlatformIO)
| Module | Responsibility |
|--------|---------------|
| `camera.cpp` | OV2640 init, 96×96 grayscale frame capture |
| `preprocessing.cpp` | Background subtraction, ROI extraction, crop+resize |
| `model.cpp` | TFLite Micro interpreter, INT8 quantized inference |
| `smoothing.cpp` | 5-frame majority-vote temporal smoother |
| `display.cpp` | SSD1306 OLED: letter + confidence + word buffer |
| `ble_comm.cpp` | NimBLE GATT server, character NOTIFY streaming |
| `imu_wake.cpp` | MPU6050 wake-on-motion, ESP32 light sleep |

### Flutter App
- Scans BLE for SignSpeak service UUID
- Subscribes to character notifications
- Renders current word (large font) + committed word history

---

## Memory Layout

| Region | Size | Contents |
|--------|------|----------|
| Flash | 8 MB | Firmware + model_data.h (TFLite flatbuffer, ~80 KB) |
| SRAM | 320 KB | Arduino stack, BLE stack, DMA buffers |
| PSRAM | 8 MB | Tensor arena (50 KB), preprocessing buffers (2× 9 KB), camera FB |

The tensor arena is deliberately placed in PSRAM (not SRAM) to leave SRAM headroom for the NimBLE stack and camera DMA.

---

## Inference Pipeline (per frame)

```
t=0ms  Camera capture (96×96 grayscale, DMA)
t=2ms  Background subtraction (element-wise abs diff)
t=3ms  Foreground threshold + bounding box
t=4ms  ROI crop + nearest-neighbor resize to 96×96
t=5ms  Pixel quantization → INT8 tensor
t=5ms  TFLite Micro Invoke() ─────────────────────────► ~45 ms
t=50ms Output dequantize + softmax + argmax
t=51ms Temporal smoother (majority vote, O(29×5))
t=51ms Word buffer update
t=52ms OLED display_update()
t=55ms BLE notify (if connected)
       ─────────────────────────────────────────────────
total: ~60 ms/frame → ~16 fps
```

---

## Background Subtraction

The preprocessing module maintains a **reference frame** captured at boot (after prompting the user to clear the hand). Each new frame is compared pixel-by-pixel:

```
diff[i] = |frame[i] - background[i]|
fg[i]   = diff[i] >= BG_THRESHOLD (25)
```

The bounding box of foreground pixels is extracted, padded by 10%, made square, then resized to 96×96 for model input. If `foreground_count < MIN_HAND_AREA (500)`, the frame is classified as NOTHING without running inference — this is the **idle gate** that prevents hallucination when no hand is present.

The user can recapture the background at any time via the BOOT button.

---

## Power Analysis

| State | Current (est.) | Notes |
|-------|----------------|-------|
| Active inference | ~180 mA | Camera + CPU + BLE advertising |
| BLE connected idle | ~140 mA | No inference (NOTHING class) |
| Light sleep | ~8 mA | MPU6050 WoM mode, BLE paused |

**Battery life estimate (500 mAh LiPo, 50% duty cycle):**
- Active: ~2.8 hours
- 50% sleep: ~5 hours

---

## BLE Protocol

| Field | Value |
|-------|-------|
| Service UUID | `4fafc201-1fb5-459e-8fcc-c5c9c331914b` |
| Char UUID | `beb5483e-36e1-4688-b7f5-ea07361b26a8` |
| Properties | READ + NOTIFY |
| Payload encoding | UTF-8 single characters |
| Special chars | `0x20` = SPACE (word commit), `0x08` = DELETE |
| MTU | 23 bytes (default); sufficient for single-char streaming |

---

## Known Limitations & Future Work

1. **Static pose only** — J and Z involve motion; they are classified by their endpoint static pose. Full dynamic gesture support would require a sequence model (LSTM/temporal CNN).
2. **Single-hand only** — the background subtraction ROI finds the largest foreground blob. Multi-hand scenes are unsupported.
3. **Lighting sensitivity** — background subtraction is robust to slow lighting drift but fails under abrupt illumination changes. Adaptive thresholding would help.
4. **OV2640 domain gap** — studio-trained model fine-tuned on device data bridges most of the gap; remaining errors tend to concentrate on similar-looking letters (A/S/E).
5. **BLE latency** — end-to-end character latency from gesture to phone display is ~200–400 ms (inference + BLE + app rendering). Acceptable for spelling but not real-time conversation.
