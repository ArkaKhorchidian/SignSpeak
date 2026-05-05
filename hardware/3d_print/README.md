# 3D Print Files

This directory contains STL files for the SignSpeak desk mount.

## Files

- `mount_body.stl` — Main enclosure body with camera aperture, OLED window, and MCU slot
- `lid.stl` — Top cover with ventilation slots
- `hand_guide.stl` — Optional positioning guide (shows where to hold your hand)

## Print Settings

| Setting | Value |
|---------|-------|
| Material | PLA or PETG |
| Layer height | 0.2 mm |
| Infill | 20% |
| Supports | Required for camera aperture overhang |
| Estimated print time | ~3 hours |

## Notes

- STL files will be added after physical prototype is validated
- Tolerances designed for generic SSD1306 modules (27mm × 27mm PCB)
- XIAO ESP32S3 footprint: 21mm × 17.5mm
- Camera aperture: 8mm × 8mm centered on front face
