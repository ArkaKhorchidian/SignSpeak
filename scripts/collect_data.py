#!/usr/bin/env python3
"""Capture on-device images from the OV2640 camera via serial for fine-tuning.

Sends 'c' over serial to trigger a single preprocessed 96x96 frame capture,
saves it as a PNG, and organizes by class for fine-tuning.

Usage:
    python scripts/collect_data.py \
        --port /dev/cu.usbmodem1101 \
        --output-dir ./training/device_data \
        --images-per-class 75
"""

import argparse
import sys
import time
from pathlib import Path

import serial
import serial.tools.list_ports

try:
    import numpy as np
    from PIL import Image
    import cv2
except ImportError:
    print("Install dependencies: pip3 install --break-system-packages numpy pillow pyserial opencv-python")
    sys.exit(1)

CLASS_LABELS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ") + ["space", "del", "nothing"]
FRAME_SIZE = 96 * 96
FRAME_START = b"FRAME_START"
FRAME_END = b"FRAME_END"


def find_port():
    for p in serial.tools.list_ports.comports():
        if "usbmodem" in p.device or "usbserial" in p.device:
            return p.device
    return None


def capture_frame(ser, timeout=5.0):
    ser.reset_input_buffer()
    ser.write(b"c")
    ser.flush()

    # Wait for FRAME_START
    t0 = time.time()
    while time.time() - t0 < timeout:
        line = ser.readline().strip()
        if line == FRAME_START:
            break
    else:
        return None

    # Read exactly FRAME_SIZE bytes
    raw = b""
    t0 = time.time()
    while len(raw) < FRAME_SIZE and time.time() - t0 < timeout:
        raw += ser.read(FRAME_SIZE - len(raw))

    # Consume FRAME_END line
    ser.readline()

    if len(raw) != FRAME_SIZE:
        return None
    return raw


def save_frame(raw: bytes, out_dir: Path, index: int) -> Path:
    arr = np.frombuffer(raw, dtype=np.uint8).reshape(96, 96)
    img = Image.fromarray(arr, mode="L")
    path = out_dir / f"frame_{index:04d}.png"
    img.save(path)
    return path


def preview_frame(raw: bytes, label: str, index: int, total: int):
    arr = np.frombuffer(raw, dtype=np.uint8).reshape(96, 96)
    display = cv2.resize(arr, (384, 384), interpolation=cv2.INTER_NEAREST)
    display = cv2.cvtColor(display, cv2.COLOR_GRAY2BGR)
    cv2.putText(display, f"{label}  [{index}/{total}]", (8, 370),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 100), 2, cv2.LINE_AA)
    cv2.putText(display, "ENTER=keep  r=retake", (8, 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 200, 255), 1, cv2.LINE_AA)
    cv2.imshow("SignSpeak Capture Preview", display)
    cv2.waitKey(1)


def collect_class(ser, label: str, out_dir: Path, n: int) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    existing = len(list(out_dir.glob("*.png")))
    print(f"\n{'='*50}")
    print(f"Class: '{label}' — need {n} frames (have {existing})")
    print(f"Sign '{label}', hold steady, press ENTER to capture.")
    print(f"Press 's' + ENTER to skip this class.")

    count = 0
    while count < n:
        user = input(f"  [{count+1}/{n}] ENTER=capture  s=skip  b=recapture bg: ").strip().lower()
        if user == "s":
            print(f"  Skipping '{label}'.")
            return count
        if user == "b":
            ser.write(b"b")
            ser.flush()
            time.sleep(0.5)
            print("  Background recaptured.")
            continue

        raw = capture_frame(ser)
        if raw:
            preview_frame(raw, label, count + 1, n)
            decision = input("  Keep? ENTER=yes  r=retake: ").strip().lower()
            if decision == "r":
                print("  Retaking...")
                continue
            path = save_frame(raw, out_dir, existing + count)
            print(f"  Saved: {path.name}")
            count += 1
        else:
            print("  Capture failed — try again.")
    return count


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default=None)
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--output-dir", default="./training/device_data")
    parser.add_argument("--images-per-class", type=int, default=75)
    parser.add_argument("--classes", nargs="*", default=None,
                        help="Subset of classes e.g. A B C (default: all 29)")
    args = parser.parse_args()

    port = args.port or find_port()
    if not port:
        print("No serial port found. Use --port /dev/cu.usbmodemXXXX")
        sys.exit(1)

    classes = args.classes if args.classes else CLASS_LABELS
    out_dir = Path(args.output_dir)

    print(f"SignSpeak data collector")
    print(f"Port: {port} | Classes: {len(classes)} | Per class: {args.images_per_class}")
    print(f"Output: {out_dir.resolve()}")
    print(f"\nTip: press 'b' at any prompt to recapture the background reference.")

    ser = serial.Serial(port, args.baud, timeout=3)
    time.sleep(1)
    ser.reset_input_buffer()

    total = 0
    for label in classes:
        total += collect_class(ser, label, out_dir / label, args.images_per_class)

    ser.close()
    cv2.destroyAllWindows()
    print(f"\nDone. Total images collected: {total}")
    print(f"Dataset saved to: {out_dir.resolve()}")
    print(f"\nNext step — fine-tune the model:")
    print(f"  cd training")
    print(f"  source .venv/bin/activate   # or your venv path")
    print(f"  python finetune/finetune.py \\")
    print(f"      --checkpoint checkpoints/best.pth \\")
    print(f"      --device-data-dir {out_dir.resolve()}")


if __name__ == "__main__":
    main()
