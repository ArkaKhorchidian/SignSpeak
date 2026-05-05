# Bill of Materials

| # | Component | Part Number / SKU | Qty | Unit Cost (USD) | Notes |
|---|-----------|-------------------|-----|-----------------|-------|
| 1 | MCU + Camera | Seeed Studio XIAO ESP32S3 Sense | 1 | $13.99 | Includes OV2640 camera |
| 2 | OLED Display | 0.96" SSD1306 I2C 128×64 | 1 | $3.50 | Any generic SSD1306 module |
| 3 | IMU | MPU6050 GY-521 breakout | 1 | $1.50 | |
| 4 | LiPo Battery | 3.7V 500mAh JST 1.25mm | 1 | $6.00 | Optional; USB powers for bench use |
| 5 | Jumper wires | Female-Female 10cm | 1 pkg | $2.00 | For prototyping |
| 6 | Breadboard | 400-tie half-size | 1 | $2.50 | For prototyping |
| 7 | M2×5mm screws | — | 4 | $0.50 | For 3D-printed mount |
| 8 | M2 heat inserts | — | 4 | $0.50 | Optional, for mount |

**Total (approximate): ~$30 USD**

---

## Wiring Summary

| Signal | XIAO ESP32S3 Pin | Peripheral Pin |
|--------|-----------------|----------------|
| I2C SDA | GPIO 5 | OLED SDA, MPU6050 SDA |
| I2C SCL | GPIO 6 | OLED SCL, MPU6050 SCL |
| IMU INT | GPIO 3 | MPU6050 INT |
| 3.3V | 3.3V | OLED VCC, MPU6050 VCC |
| GND | GND | OLED GND, MPU6050 GND |
| Camera | Onboard (flex cable) | OV2640 (built-in) |

*Note: The OLED and MPU6050 share the same I2C bus.*
*OLED address: 0x3C | MPU6050 address: 0x68*

---

## Procurement Links (reference only)

- XIAO ESP32S3 Sense: [seeedstudio.com](https://www.seeedstudio.com/XIAO-ESP32S3-Sense-p-5639.html)
- SSD1306 OLED: Available on Amazon, AliExpress, Adafruit (#326)
- MPU6050 GY-521: Available on Amazon, AliExpress, SparkFun (#11028)
