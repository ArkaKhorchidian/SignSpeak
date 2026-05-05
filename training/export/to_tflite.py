#!/usr/bin/env python3
"""Convert ONNX model to TFLite INT8 with representative dataset calibration.

Uses onnx2tf which converts ONNX → TFLite directly with INT8 quantization.

Usage:
    python export/to_tflite.py \
        --onnx exports/signspeak.onnx \
        --output exports/signspeak.tflite \
        --calibration-dir data/train \
        --num-calibration 1000
"""

import argparse
import random
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np


def build_calib_npy(calibration_dir: str, num_samples: int, input_size: int,
                    npy_path: str):
    """Save calibration images as a numpy file (NCHW float32) for onnx2tf."""
    from PIL import Image

    cal_dir = Path(calibration_dir)
    image_paths = list(cal_dir.rglob("*.png")) + list(cal_dir.rglob("*.jpg"))
    if not image_paths:
        raise FileNotFoundError(f"No images found in {calibration_dir}")

    random.shuffle(image_paths)
    selected = image_paths[:num_samples]
    print(f"  Calibration: {len(selected)} images from {calibration_dir}")

    arrays = []
    for path in selected:
        img = Image.open(path).convert("L").resize((input_size, input_size))
        arr = np.array(img, dtype=np.float32) / 255.0
        arr = (arr - 0.5) / 0.5           # [-1, 1], matches training
        arr = arr[np.newaxis, np.newaxis]  # (1, 1, H, W) NCHW
        arrays.append(arr)

    calib = np.concatenate(arrays, axis=0)  # (N, 1, H, W)
    np.save(npy_path, calib)
    print(f"  Saved calibration array: {calib.shape} → {npy_path}")


def convert_to_tflite(onnx_path: str, output_path: str,
                      calibration_dir: str, num_calibration: int,
                      input_size: int = 96):
    import onnx2tf
    import tensorflow as tf

    out_dir = Path(output_path).parent
    out_dir.mkdir(parents=True, exist_ok=True)

    tmp_dir = out_dir / "_tmp_onnx2tf"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)

    # Save calibration data as numpy file (onnx2tf reads it for INT8 calibration)
    calib_npy = str(out_dir / "_calib.npy")
    build_calib_npy(calibration_dir, num_calibration, input_size, calib_npy)

    print("Converting ONNX → TFLite (INT8 weights) via onnx2tf ...")
    onnx2tf.convert(
        input_onnx_file_path=str(onnx_path),
        output_folder_path=str(tmp_dir),
        quant_type="per-channel",           # INT8 weights; supported in flatbuffer_direct mode
        custom_input_op_name_np_data_path=[
            ["input", calib_npy, None, None]
        ],
        copy_onnx_input_output_names_to_tflite=True,
        non_verbose=True,
    )

    # onnx2tf names quantized output *_integer_quant.tflite or similar; take smallest
    tflite_files = sorted(tmp_dir.glob("*.tflite"), key=lambda p: p.stat().st_size)
    if not tflite_files:
        raise RuntimeError(f"No .tflite file found in {tmp_dir}")
    # Prefer integer-quantized variant if present
    int8_files = [f for f in tflite_files if "quant" in f.name]
    int8_files = int8_files if int8_files else tflite_files

    tflite_src = int8_files[-1]  # largest = most complete quantized variant
    shutil.copy(tflite_src, output_path)
    size_kb = Path(output_path).stat().st_size / 1024

    # Verify with TFLite interpreter
    with open(output_path, "rb") as f:
        tflite_model = f.read()
    interpreter = tf.lite.Interpreter(model_content=tflite_model)
    interpreter.allocate_tensors()
    inp = interpreter.get_input_details()[0]
    out = interpreter.get_output_details()[0]

    print(f"\nTFLite INT8 model: {output_path}")
    print(f"  Size:              {size_kb:.2f} KB")
    print(f"  Input shape:       {inp['shape']} dtype={inp['dtype']}")
    print(f"  Output shape:      {out['shape']} dtype={out['dtype']}")
    print(f"  Input  scale/zero: {inp['quantization']}")
    print(f"  Output scale/zero: {out['quantization']}")

    if size_kb > 100:
        print(f"\nWARNING: {size_kb:.1f} KB exceeds 100 KB constraint! Consider pruning.")
    else:
        print(f"\nSize constraint (≤100 KB): PASS ({size_kb:.1f} KB)")

    return size_kb


def main():
    parser = argparse.ArgumentParser(description="Convert ONNX to TFLite INT8")
    parser.add_argument("--onnx", required=True)
    parser.add_argument("--output", default="exports/signspeak.tflite")
    parser.add_argument("--calibration-dir", default="./data/train")
    parser.add_argument("--num-calibration", type=int, default=1000)
    parser.add_argument("--input-size", type=int, default=96)
    args = parser.parse_args()

    convert_to_tflite(
        args.onnx, args.output,
        args.calibration_dir, args.num_calibration,
        args.input_size,
    )


if __name__ == "__main__":
    main()
