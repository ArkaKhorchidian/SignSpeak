# Demo Instructions

## Hardware Required
- Seeed Studio XIAO ESP32S3 Sense (flashed with SignSpeak firmware)
- SSD1306 0.96" I2C OLED display
- MPU6050 IMU module
- Wiring per `hardware/assembly.md`
- iOS or Android phone with SignSpeak app installed

---

## Setup (one-time)

1. **Flash firmware** (see `scripts/flash_model.sh`):
   ```bash
   ./scripts/flash_model.sh --monitor
   ```

2. **Background capture:**
   - On power-up, the OLED shows "Clear hand! Then press"
   - Remove your hand from the camera frame
   - Wait 3 seconds (or press BOOT button) — the device captures the background
   - OLED shows "Ready!"

3. **Connect the app:**
   - Open the SignSpeak Flutter app
   - Tap **Scan** — the device should appear as "SignSpeak"
   - Tap **Connect**
   - You should see the display screen

---

## Recognition Demo

### Basic Spelling
1. Hold your hand ~20–30 cm from the camera
2. Form a letter hand shape — hold it still for ~0.5s
3. The OLED displays the predicted letter + confidence %
4. The letter appears on the app screen

### Word Formation
- Sign letters sequentially to build a word
- Sign **SPACE** (flat hand, fingers together) to commit the word
- The word appears in the history list on the app
- Sign **DELETE** (D hand shape) to erase the last letter

### Demo Script (suggested)
Spell these words to demonstrate all 26 letters:

| Word | Letters covered |
|------|----------------|
| PACK | P, A, C, K |
| JIVED | J, I, V, E, D |
| BLOT | B, L, O, T |
| FROG | F, R, O, G |
| SHUN | S, H, U, N |
| WHIZ | W, H, I, Z |
| QUAY | Q, U, A, Y |
| FOXES | F, O, X, E, S |
| MYTH | M, Y, T, H |

---

## Expected Behavior

| Input | OLED | BLE App |
|-------|------|---------|
| No hand in frame | `_` (NOTHING) | — |
| Hand → letter A | `A` (large) + confidence | `A` appended |
| SPACE gesture | ` ` | Word committed to history |
| DELETE gesture | `⌫` | Last char removed |
| Idle 2s | "Sleeping..." | — |
| Motion detected | Resume inference | — |

---

## Lighting Conditions Tested

| Condition | Expected Accuracy |
|-----------|-------------------|
| Bright desk lamp | ≥90% |
| Dim room (50 lux) | ≥85% |
| Natural window light | ≥88% |

---

## Troubleshooting

| Symptom | Likely Cause | Fix |
|---------|-------------|-----|
| OLED shows only `_` | Hand not detected | Ensure BG_THRESHOLD is low enough; recapture background (BOOT button) |
| Letters flicker rapidly | Low confidence predictions | Wait for smoother to stabilize; ensure good lighting |
| Wrong letters frequently | Domain gap | Fine-tune model on on-device data (see finetune/) |
| BLE not found in app | Device not advertising | Check serial monitor for BLE init errors |
| App connects but no text | UUID mismatch | Verify SERVICE_UUID matches in firmware and app |
| Device crashes | Memory overrun | Check serial monitor; tensor arena may be too large for available PSRAM |

---

## Serial Debug Output

While connected via USB, the serial monitor (115200 baud) shows:
```
[Main] pred=A(0) conf=0.94 infer=45ms total=62ms area=2341 ble=Y
[Main] pred=A(0) conf=0.96 infer=44ms total=61ms area=2389 ble=Y
[Main] pred=_(28) conf=1.00 infer=0ms total=15ms area=142 ble=Y
```

Fields: `pred` = class label (index), `conf` = model confidence,
`infer` = TFLite inference time, `total` = full frame time,
`area` = foreground pixel count (hand detection), `ble` = connection status.
