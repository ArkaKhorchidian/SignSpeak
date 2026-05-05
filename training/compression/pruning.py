#!/usr/bin/env python3
"""Structured/unstructured pruning experiments for SignSpeak model.

Applies L1-norm unstructured pruning at multiple sparsity levels,
fine-tunes the pruned model, and exports each variant to TFLite INT8.

Usage:
    python compression/pruning.py --checkpoint checkpoints/best.pth
    python compression/pruning.py --checkpoint checkpoints/best.pth --sparsity 0.3 0.5 0.7
"""

import argparse
import copy
import json
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.utils.prune as prune
import torch.optim as optim
from torch.utils.data import DataLoader
from torchvision.datasets import ImageFolder
from tqdm import tqdm

from dataset.augmentation import get_train_transforms, get_val_transforms
from models import build_model


def get_prunable_modules(model) -> list:
    """Return list of (module, 'weight') tuples for all Conv2d and Linear layers."""
    modules = []
    for name, module in model.named_modules():
        if isinstance(module, (nn.Conv2d, nn.Linear)):
            modules.append((module, "weight"))
    return modules


def apply_global_l1_pruning(model, sparsity: float):
    """Apply global L1-norm unstructured pruning across all Conv2d + Linear layers."""
    prunable = get_prunable_modules(model)
    prune.global_unstructured(
        prunable,
        pruning_method=prune.L1Unstructured,
        amount=sparsity,
    )
    return model


def remove_pruning_masks(model):
    """Make pruning permanent (replace weight_orig + mask → weight)."""
    for module, _ in get_prunable_modules(model):
        try:
            prune.remove(module, "weight")
        except ValueError:
            pass
    return model


def actual_sparsity(model) -> float:
    total, zeros = 0, 0
    for module, _ in get_prunable_modules(model):
        w = module.weight
        total += w.numel()
        zeros += (w == 0).sum().item()
    return zeros / total if total > 0 else 0.0


def finetune(model, train_loader, val_loader, epochs: int, lr: float, device):
    criterion = nn.CrossEntropyLoss(label_smoothing=0.05)
    optimizer = optim.Adam(
        [p for p in model.parameters() if p.requires_grad], lr=lr
    )
    scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs, eta_min=1e-6)

    best_val_acc = 0.0
    best_state = None
    for epoch in range(1, epochs + 1):
        model.train()
        total_loss, correct, total = 0.0, 0, 0
        for images, labels in tqdm(train_loader, desc=f"  Epoch {epoch:2d}", leave=False):
            images, labels = images.to(device), labels.to(device)
            optimizer.zero_grad()
            loss = criterion(model(images), labels)
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * images.size(0)
            correct += (model(images).argmax(1) == labels).sum().item()
            total += images.size(0)

        model.eval()
        val_correct, val_total = 0, 0
        with torch.no_grad():
            for images, labels in val_loader:
                images, labels = images.to(device), labels.to(device)
                val_correct += (model(images).argmax(1) == labels).sum().item()
                val_total += images.size(0)
        val_acc = val_correct / val_total
        scheduler.step()
        print(f"    Epoch {epoch:2d}: loss={total_loss/total:.4f} val_acc={val_acc:.4f}")
        if val_acc > best_val_acc:
            best_val_acc = val_acc
            best_state = copy.deepcopy(model.state_dict())

    model.load_state_dict(best_state)
    return model, best_val_acc


def export_pruned_tflite(model, input_size: int, out_path: Path) -> float:
    """Export pruned FP32 model to TFLite INT8 with representative calibration."""
    import tensorflow as tf
    import numpy as np
    import subprocess

    onnx_path = out_path.with_suffix(".onnx")
    model.eval()
    dummy = torch.zeros(1, 1, input_size, input_size)
    torch.onnx.export(model, dummy, str(onnx_path), opset_version=13,
                      input_names=["input"], output_names=["output"])

    try:
        import onnx
        from onnx_tf.backend import prepare
        onnx_model = onnx.load(str(onnx_path))
        saved_model_dir = out_path.parent / f"_saved_{out_path.stem}"
        tf_rep = prepare(onnx_model)
        tf_rep.export_graph(str(saved_model_dir))

        converter = tf.lite.TFLiteConverter.from_saved_model(str(saved_model_dir))
        converter.optimizations = [tf.lite.Optimize.DEFAULT]
        converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
        converter.inference_input_type = tf.int8
        converter.inference_output_type = tf.int8

        def rep_dataset():
            rng = np.random.default_rng(42)
            for _ in range(200):
                yield [rng.standard_normal((1, 1, input_size, input_size)).astype(np.float32)]

        converter.representative_dataset = rep_dataset
        tflite_model = converter.convert()
        out_path.write_bytes(tflite_model)
        size_kb = len(tflite_model) / 1024
        print(f"  TFLite: {out_path} ({size_kb:.1f} KB)")
        return size_kb
    except Exception as e:
        print(f"  TFLite export failed: {e}")
        return onnx_path.stat().st_size / 1024


def main():
    parser = argparse.ArgumentParser(description="Pruning experiments for SignSpeak")
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--sparsity", nargs="+", type=float, default=[0.3, 0.5, 0.7])
    parser.add_argument("--finetune-epochs", type=int, default=10)
    parser.add_argument("--finetune-lr", type=float, default=1e-4)
    parser.add_argument("--data-dir", default="./data")
    parser.add_argument("--output-dir", default="./compression_results/pruning")
    args = parser.parse_args()

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    device = torch.device("cuda" if torch.cuda.is_available() else
                          "mps" if torch.backends.mps.is_available() else "cpu")
    print(f"Device: {device}")

    ckpt = torch.load(args.checkpoint, map_location=device)
    cfg = ckpt["config"]
    input_size = cfg["model"]["input_size"]
    val_acc_fp32 = ckpt.get("val_acc", 0.0)

    train_ds = ImageFolder(str(Path(args.data_dir) / "train"), get_train_transforms(input_size))
    val_ds = ImageFolder(str(Path(args.data_dir) / "val"), get_val_transforms(input_size))
    train_loader = DataLoader(train_ds, batch_size=64, shuffle=True, num_workers=4)
    val_loader = DataLoader(val_ds, batch_size=64, shuffle=False, num_workers=4)

    all_results = []
    for sparsity in args.sparsity:
        print(f"\n{'='*50}")
        print(f"Pruning at sparsity={sparsity:.0%}")

        model = build_model(cfg["model"]["architecture"], cfg["model"]["num_classes"], dropout=0.0).to(device)
        model.load_state_dict(ckpt["model"])

        apply_global_l1_pruning(model, sparsity)
        actual_sp = actual_sparsity(model)
        print(f"  Actual sparsity: {actual_sp:.4f}")

        print(f"  Fine-tuning for {args.finetune_epochs} epochs ...")
        model, best_val_acc = finetune(model, train_loader, val_loader,
                                       args.finetune_epochs, args.finetune_lr, device)
        remove_pruning_masks(model)

        # Save pruned checkpoint
        ckpt_path = out_dir / f"pruned_{int(sparsity*100)}.pth"
        torch.save({"model": model.state_dict(), "val_acc": best_val_acc, "config": cfg}, ckpt_path)

        # Export to TFLite
        tflite_path = out_dir / f"pruned_{int(sparsity*100)}.tflite"
        size_kb = export_pruned_tflite(model.cpu(), input_size, tflite_path)

        result = {
            "method": "pruning",
            "sparsity": sparsity,
            "actual_sparsity": actual_sp,
            "fp32_val_acc": val_acc_fp32,
            "finetuned_val_acc": best_val_acc,
            "model_size_kb": size_kb,
            "accuracy_drop": val_acc_fp32 - best_val_acc,
        }
        all_results.append(result)
        print(f"  Result: acc={best_val_acc:.4f}, size={size_kb:.1f} KB")

    (out_dir / "results.json").write_text(json.dumps(all_results, indent=2))
    print(f"\nAll pruning results saved to {out_dir}/results.json")

    # Print summary table
    print(f"\n{'Sparsity':<12} {'Val Acc':>10} {'Size (KB)':>12} {'Acc Drop':>10}")
    print("-" * 46)
    for r in all_results:
        print(f"{r['sparsity']:<12.0%} {r['finetuned_val_acc']:>10.4f} {r['model_size_kb']:>12.1f} {r['accuracy_drop']:>10.4f}")


if __name__ == "__main__":
    main()
