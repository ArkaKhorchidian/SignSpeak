# Assembly Instructions

## Prerequisites
- All components from BOM in hand
- Soldering iron (optional — breadboard prototype uses jumper wires)
- PlatformIO installed (`pip install platformio` or VS Code extension)
- Firmware flashed (see `scripts/flash_model.sh`)

---

## Step 1: I2C Bus Wiring

Both the SSD1306 OLED and MPU6050 share a single I2C bus.

```
XIAO ESP32S3          SSD1306 OLED        MPU6050
──────────────        ────────────        ───────
3.3V ────────────────► VCC ◄─────────────── VCC
GND  ────────────────► GND ◄─────────────── GND
GPIO5 (SDA) ─────────► SDA ◄─────────────── SDA
GPIO6 (SCL) ─────────► SCL ◄─────────────── SCL
GPIO3 ─────────────────────────────────────── INT
```

**Check:** Both devices have different I2C addresses (OLED=0x3C, IMU=0x68)
so there is no conflict on the shared bus.

---

## Step 2: Physical Placement

For bench prototyping:
1. Place the XIAO ESP32S3 Sense on the breadboard
2. Wire OLED to rows adjacent to the XIAO
3. Wire MPU6050 to another set of rows
4. The OV2640 camera is already onboard (attached via flex cable from factory)

For the 3D-printed mount:
1. Print the STL files in `hardware/3d_print/`
2. Mount the XIAO in the MCU slot using M2 screws
3. Clip the OLED into the display slot (faces up)
4. The camera angles forward through the camera aperture
5. Route the flex cable gently — do not kink

---

## Step 3: Camera Orientation

The OV2640 camera lens should face the **user's signing hand**.
For best results:
- Mount the device at desktop level, facing slightly upward
- Camera-to-hand distance: 20–35 cm
- Ensure the signing area has uniform, diffuse lighting (avoid strong backlighting)

---

## Step 4: Power

**USB (bench use):**
- Connect USB-C to a PC or USB charger
- The XIAO draws ~180 mA during active inference

**Battery (portable use):**
- Connect a 3.7V LiPo (JST 1.25mm connector) to the XIAO battery header
- Runtime: ~2.5 hours continuous inference; ~5 hours with sleep enabled

---

## Step 5: First Power-On Verification

1. Open serial monitor: `pio device monitor -b 115200`
2. Expected boot sequence:
   ```
   === SignSpeak v1.0 ===
   [Display] SSD1306 initialized
   [IMU] MPU6050 initialized, wake-on-motion threshold: 2g
   [Camera] OV2640 initialized: 96x96 grayscale @ 15 fps
   [Preprocess] Buffers allocated in PSRAM
   [Preprocess] Background reference captured
   [Model] Loaded: 50 KB arena, input INT8 [1,1,96,96], output [1,29]
   [BLE] Advertising as 'SignSpeak'
   SignSpeak ready. Starting inference loop.
   ```
3. OLED should show "Ready!"
4. Scan for "SignSpeak" BLE device in the Flutter app

---

## Troubleshooting Assembly

| Problem | Likely Cause | Fix |
|---------|-------------|-----|
| OLED blank | I2C wiring error or wrong address | Check SDA/SCL connections; try `i2cscanner` sketch |
| Camera fails | Flex cable not seated | Reseat the camera connector |
| IMU not found | I2C address conflict | Verify AD0 pin on MPU6050 is LOW (for 0x68) |
| Device not charging | JST polarity reversed | Flip the battery connector |
| BLE not advertising | Firmware not flashed | Re-run `flash_model.sh` |
