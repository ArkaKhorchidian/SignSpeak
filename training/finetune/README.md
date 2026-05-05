# Fine-Tuning on Device-Captured Data

After the initial model is trained on the Kaggle ASL Alphabet dataset, there is
typically a domain gap between studio images and real OV2640 camera output.
This fine-tuning step closes that gap.

## Data Collection

Collect ~50–100 images per class (29 classes = 1450–2900 images total) from
the actual ESP32S3 camera using one of two methods:

### Option A: Edge Impulse Data Collection (Recommended)
1. Install Edge Impulse CLI: `npm install -g edge-impulse-cli`
2. Flash the Edge Impulse firmware stub (see EI docs for ESP32S3)
3. Run: `edge-impulse-data-forwarder`
4. Upload images via the EI web dashboard
5. Export as a flat folder dataset: `edge-impulse-data-exporter --format png`

### Option B: Custom Serial Frame Capture
```bash
# Flash the firmware with serial preview enabled, then:
python scripts/collect_data.py \
    --port /dev/tty.usbserial-* \
    --output-dir ./device_data \
    --images-per-class 75
```

The capture script prompts you to sign each letter, then saves the frame.

## Expected Directory Structure

```
device_data/
├── A/
│   ├── frame_0001.png
│   ├── frame_0002.png
│   └── ...
├── B/
│   └── ...
...
└── nothing/
    └── ...
```

Each image should be 96×96 grayscale (the script handles resizing).

## Running Fine-Tuning

```bash
cd training
python finetune/finetune.py \
    --checkpoint checkpoints/best.pth \
    --device-data-dir ./device_data \
    --output-dir ./checkpoints/finetuned
```

Default: 20 epochs, lr=1e-4, freeze block1+block2+block3 (only block4 + classifier trained).

## Re-Export After Fine-Tuning

```bash
python export/to_onnx.py \
    --checkpoint checkpoints/finetuned/finetuned_best.pth \
    --output exports/signspeak_finetuned.onnx

python export/to_tflite.py \
    --onnx exports/signspeak_finetuned.onnx \
    --output exports/signspeak_finetuned.tflite \
    --calibration-dir device_data

python export/to_c_header.py \
    --tflite exports/signspeak_finetuned.tflite \
    --output ../firmware/src/model_data.h
```

Then re-flash the firmware with the updated `model_data.h`.

## Tips

- Collect data under the same lighting conditions where the device will be deployed
- Vary hand position slightly (angle, distance) within each class
- Include ~50 "nothing" frames with empty background — critical for the idle gate
- If accuracy drops significantly on certain letters after fine-tuning, collect more samples for those classes
