#!/usr/bin/env python3
"""Quantization-Aware Training (QAT) using PyTorch native fake quantization.

Inserts fake quantization nodes into the trained model and fine-tunes
for 10 epochs to recover accuracy lost during PTQ.

Usage:
    python compression/qat.py --checkpoint checkpoints/best.pth
"""

import argparse
import json
from pathlib import Path

import torch
import torch.nn as nn
import torch.optim as optim
from torch.ao.quantization import (
    get_default_qat_qconfig,
    prepare_qat,
    convert,
    fuse_modules,
)
from torch.utils.data import DataLoader
from torchvision.datasets import ImageFolder
from tqdm import tqdm

from dataset.augmentation import get_train_transforms, get_val_transforms
from models import build_model


def fuse_model(model):
    """Fuse Conv-BN-ReLU sequences for more efficient quantization."""
    # Fuse block1: Conv → BN → ReLU6
    fuse_modules(model, ["block1.0", "block1.1", "block1.2"], inplace=True)
    # Fuse depthwise separable blocks
    for block_name in ["block2", "block3", "block4"]:
        block = getattr(model, block_name)
        fuse_modules(block.depthwise, ["0", "1", "2"], inplace=True)
        fuse_modules(block.pointwise, ["0", "1", "2"], inplace=True)
    return model


def train_epoch_qat(model, loader, criterion, optimizer, device):
    model.train()
    total_loss, correct, total = 0.0, 0, 0
    for images, labels in tqdm(loader, desc="  QAT train", leave=False):
        images, labels = images.to(device), labels.to(device)
        optimizer.zero_grad()
        logits = model(images)
        loss = criterion(logits, labels)
        loss.backward()
        optimizer.step()
        total_loss += loss.item() * images.size(0)
        correct += (logits.argmax(1) == labels).sum().item()
        total += images.size(0)
    return total_loss / total, correct / total


@torch.no_grad()
def evaluate(model, loader, device):
    model.eval()
    correct, total = 0, 0
    for images, labels in tqdm(loader, desc="  eval", leave=False):
        images, labels = images.to(device), labels.to(device)
        logits = model(images)
        correct += (logits.argmax(1) == labels).sum().item()
        total += images.size(0)
    return correct / total


def export_qat_tflite(quantized_model, input_size: int, out_dir: Path) -> float:
    """Export the quantized PyTorch model to TFLite INT8 via ONNX."""
    import subprocess
    import numpy as np
    import tensorflow as tf

    onnx_path = out_dir / "signspeak_qat.onnx"
    tflite_path = out_dir / "signspeak_qat.tflite"

    # Export quantized model to ONNX
    quantized_model.eval()
    dummy = torch.zeros(1, 1, input_size, input_size)
    torch.onnx.export(
        quantized_model, dummy, str(onnx_path),
        input_names=["input"], output_names=["output"],
        opset_version=13,
    )

    # Convert ONNX → TFLite (PTQ-style, model already has quant params)
    try:
        from dataset.augmentation import get_val_transforms
        from torchvision.datasets import ImageFolder
        from torch.utils.data import Subset
        import onnx
        from onnx_tf.backend import prepare

        onnx_model = onnx.load(str(onnx_path))
        saved_model_dir = out_dir / "_qat_saved_model"
        tf_rep = prepare(onnx_model)
        tf_rep.export_graph(str(saved_model_dir))

        converter = tf.lite.TFLiteConverter.from_saved_model(str(saved_model_dir))
        converter.optimizations = [tf.lite.Optimize.DEFAULT]
        converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
        converter.inference_input_type = tf.int8
        converter.inference_output_type = tf.int8
        tflite_model = converter.convert()
        tflite_path.write_bytes(tflite_model)
        size_kb = len(tflite_model) / 1024
        print(f"QAT TFLite: {tflite_path} ({size_kb:.1f} KB)")
        return size_kb
    except Exception as e:
        print(f"TFLite export failed: {e}")
        return onnx_path.stat().st_size / 1024  # fallback: return ONNX size


def main():
    parser = argparse.ArgumentParser(description="Quantization-Aware Training (QAT)")
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--data-dir", default="./data")
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--output-dir", default="./compression_results/qat")
    args = parser.parse_args()

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # QAT only works well on CPU or with specialized GPU support
    device = torch.device("cpu")
    print(f"QAT runs on: {device}")

    ckpt = torch.load(args.checkpoint, map_location=device)
    cfg = ckpt["config"]
    input_size = cfg["model"]["input_size"]
    val_acc_fp32 = ckpt.get("val_acc", 0.0)

    model = build_model(cfg["model"]["architecture"], cfg["model"]["num_classes"], dropout=0.0)
    model.load_state_dict(ckpt["model"])

    # Fuse and prepare for QAT
    model = fuse_model(model)
    model.qconfig = get_default_qat_qconfig("x86")
    prepare_qat(model, inplace=True)

    # Data
    train_ds = ImageFolder(str(Path(args.data_dir) / "train"), get_train_transforms(input_size))
    val_ds = ImageFolder(str(Path(args.data_dir) / "val"), get_val_transforms(input_size))
    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, num_workers=4)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=4)

    criterion = nn.CrossEntropyLoss(label_smoothing=0.05)
    optimizer = optim.Adam(model.parameters(), lr=args.lr)
    scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs, eta_min=1e-6)

    best_val_acc = 0.0
    for epoch in range(1, args.epochs + 1):
        train_loss, train_acc = train_epoch_qat(model, train_loader, criterion, optimizer, device)
        val_acc = evaluate(model, val_loader, device)
        scheduler.step()
        print(f"QAT Epoch {epoch:2d}/{args.epochs} | loss {train_loss:.4f} | acc {train_acc:.4f}/{val_acc:.4f}")
        if val_acc > best_val_acc:
            best_val_acc = val_acc
            torch.save({"model": model.state_dict(), "val_acc": val_acc, "config": cfg},
                       out_dir / "qat_best.pth")

    # Convert to fully quantized model
    model_int8 = convert(model, inplace=False)
    print(f"\nBest QAT val accuracy: {best_val_acc:.4f}")

    # Export to TFLite
    size_kb = export_qat_tflite(model_int8, input_size, out_dir)

    results = {
        "method": "qat",
        "fp32_val_acc": val_acc_fp32,
        "qat_val_acc": best_val_acc,
        "model_size_kb": size_kb,
        "accuracy_drop": val_acc_fp32 - best_val_acc,
    }
    (out_dir / "results.json").write_text(json.dumps(results, indent=2))
    print(f"QAT Results: {results}")
    print(f"Results saved to {out_dir}/results.json")


if __name__ == "__main__":
    main()
