#!/usr/bin/env python3
"""Post-Training Quantization (PTQ) via PyTorch → ONNX → TFLite INT8.

Usage:
    python compression/ptq.py --checkpoint checkpoints/best.pth
    python compression/ptq.py --checkpoint checkpoints/best.pth \
        --calibration-dir ./data/train --num-calibration 1000
"""

import argparse
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, Subset
from torchvision.datasets import ImageFolder

from dataset.augmentation import get_val_transforms
from models import build_model


def export_to_onnx(model, input_size: int, onnx_path: Path):
    model.eval()
    dummy = torch.zeros(1, 1, input_size, input_size)
    torch.onnx.export(
        model, dummy, str(onnx_path),
        input_names=["input"],
        output_names=["output"],
        dynamic_axes={"input": {0: "batch"}, "output": {0: "batch"}},
        opset_version=13,
        do_constant_folding=True,
    )
    print(f"ONNX exported: {onnx_path} ({onnx_path.stat().st_size / 1024:.1f} KB)")


def convert_to_tflite_int8(onnx_path: Path, tflite_path: Path,
                            calibration_dir: Path, num_calibration: int,
                            input_size: int):
    import tensorflow as tf

    # ONNX → TF SavedModel via tf2onnx
    saved_model_dir = tflite_path.parent / "_saved_model_tmp"
    result = subprocess.run([
        "python", "-m", "tf2onnx.convert",
        "--onnx", str(onnx_path),
        "--output", str(saved_model_dir),
        "--opset", "13",
    ], capture_output=True, text=True)
    if result.returncode != 0:
        # Fallback: use onnx-tf
        import onnx
        from onnx_tf.backend import prepare
        onnx_model = onnx.load(str(onnx_path))
        tf_rep = prepare(onnx_model)
        tf_rep.export_graph(str(saved_model_dir))

    # Build representative dataset
    dataset = ImageFolder(
        root=str(calibration_dir),
        transform=get_val_transforms(input_size),
    )
    indices = np.random.choice(len(dataset), min(num_calibration, len(dataset)), replace=False)
    subset = Subset(dataset, indices)
    loader = DataLoader(subset, batch_size=1, shuffle=False)

    def representative_dataset():
        for images, _ in loader:
            yield [images.numpy().astype(np.float32)]

    # Convert
    converter = tf.lite.TFLiteConverter.from_saved_model(str(saved_model_dir))
    converter.optimizations = [tf.lite.Optimize.DEFAULT]
    converter.representative_dataset = representative_dataset
    converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
    converter.inference_input_type = tf.int8
    converter.inference_output_type = tf.int8

    tflite_model = converter.convert()
    tflite_path.write_bytes(tflite_model)
    size_kb = len(tflite_model) / 1024
    print(f"TFLite INT8: {tflite_path} ({size_kb:.1f} KB)")
    return size_kb


def evaluate_tflite(tflite_path: Path, data_dir: Path, input_size: int,
                    num_samples: int = 500) -> float:
    import tensorflow as tf

    interpreter = tf.lite.Interpreter(model_path=str(tflite_path))
    interpreter.allocate_tensors()
    inp = interpreter.get_input_details()[0]
    out = interpreter.get_output_details()[0]

    scale_in = inp["quantization"][0]
    zero_in = inp["quantization"][1]
    scale_out = out["quantization"][0]
    zero_out = out["quantization"][1]

    dataset = ImageFolder(root=str(data_dir), transform=get_val_transforms(input_size))
    indices = np.random.choice(len(dataset), min(num_samples, len(dataset)), replace=False)

    correct = 0
    for idx in indices:
        img, label = dataset[idx]
        img_np = img.numpy()  # (1, H, W)
        img_int8 = np.clip(
            np.round(img_np / scale_in + zero_in), -128, 127
        ).astype(np.int8)[np.newaxis]  # (1, 1, H, W)
        interpreter.set_tensor(inp["index"], img_int8)
        interpreter.invoke()
        logits_int8 = interpreter.get_tensor(out["index"])[0]
        pred = np.argmax(logits_int8)
        correct += int(pred == label)

    return correct / len(indices)


def main():
    parser = argparse.ArgumentParser(description="Post-Training Quantization (PTQ)")
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--calibration-dir", default="./data/train")
    parser.add_argument("--num-calibration", type=int, default=1000)
    parser.add_argument("--output-dir", default="./compression_results/ptq")
    args = parser.parse_args()

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    device = torch.device("cpu")
    ckpt = torch.load(args.checkpoint, map_location=device)
    cfg = ckpt["config"]
    input_size = cfg["model"]["input_size"]

    model = build_model(cfg["model"]["architecture"], cfg["model"]["num_classes"], dropout=0.0)
    model.load_state_dict(ckpt["model"])
    model.eval()

    onnx_path = out_dir / "signspeak_ptq.onnx"
    tflite_path = out_dir / "signspeak_ptq.tflite"

    print("Step 1: Export to ONNX ...")
    export_to_onnx(model, input_size, onnx_path)

    print("Step 2: Convert to TFLite INT8 ...")
    size_kb = convert_to_tflite_int8(
        onnx_path, tflite_path,
        Path(args.calibration_dir), args.num_calibration, input_size
    )

    print("Step 3: Evaluate TFLite model on test set ...")
    test_acc = evaluate_tflite(tflite_path, Path("./data/test"), input_size)
    val_acc = ckpt.get("val_acc", 0.0)

    results = {
        "method": "ptq",
        "fp32_val_acc": val_acc,
        "int8_test_acc": test_acc,
        "model_size_kb": size_kb,
        "accuracy_drop": val_acc - test_acc,
    }
    print(f"\nPTQ Results:")
    print(f"  FP32 val accuracy:  {val_acc:.4f}")
    print(f"  INT8 test accuracy: {test_acc:.4f}")
    print(f"  Accuracy drop:      {results['accuracy_drop']:.4f}")
    print(f"  Model size:         {size_kb:.1f} KB")

    (out_dir / "results.json").write_text(json.dumps(results, indent=2))
    print(f"\nResults saved to {out_dir}/results.json")


if __name__ == "__main__":
    main()
