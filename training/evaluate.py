#!/usr/bin/env python3
"""Evaluation script: confusion matrix, per-class accuracy, precision, recall, F1.

Usage:
    python evaluate.py --checkpoint checkpoints/best.pth
    python evaluate.py --checkpoint checkpoints/best.pth --data-dir ./data --split test
"""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import torch
from sklearn.metrics import classification_report, confusion_matrix
from torch.utils.data import DataLoader
from torchvision.datasets import ImageFolder
from tqdm import tqdm

from dataset.augmentation import get_val_transforms
from models import build_model


CLASS_LABELS = (
    list("ABCDEFGHIJKLMNOPQRSTUVWXYZ") + ["space", "del", "nothing"]
)


def load_model(checkpoint_path: str, device: torch.device):
    ckpt = torch.load(checkpoint_path, map_location=device)
    cfg = ckpt["config"]
    model = build_model(
        cfg["model"]["architecture"],
        num_classes=cfg["model"]["num_classes"],
        dropout=0.0,  # no dropout at eval time
    ).to(device)
    model.load_state_dict(ckpt["model"])
    model.eval()
    return model, cfg


@torch.no_grad()
def collect_predictions(model, loader, device):
    all_preds, all_targets = [], []
    for images, labels in tqdm(loader, desc="Evaluating"):
        images = images.to(device)
        logits = model(images)
        preds = logits.argmax(1).cpu().numpy()
        all_preds.extend(preds)
        all_targets.extend(labels.numpy())
    return np.array(all_preds), np.array(all_targets)


def plot_confusion_matrix(cm: np.ndarray, class_names: list, out_path: Path):
    fig, ax = plt.subplots(figsize=(26, 24))
    im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Blues)
    plt.colorbar(im, ax=ax)

    ax.set_xticks(range(len(class_names)))
    ax.set_yticks(range(len(class_names)))
    ax.set_xticklabels(class_names, rotation=45, ha="right", fontsize=12)
    ax.set_yticklabels(class_names, fontsize=12)
    ax.set_xlabel("Predicted", fontsize=14)
    ax.set_ylabel("True", fontsize=14)
    ax.set_title("Confusion Matrix", fontsize=16)

    thresh = cm.max() / 2.0
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, str(cm[i, j]),
                    ha="center", va="center", fontsize=16,
                    color="white" if cm[i, j] > thresh else "black")

    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    print(f"Confusion matrix saved to {out_path}")


def plot_per_class_accuracy(per_class_acc: np.ndarray, class_names: list, out_path: Path):
    fig, ax = plt.subplots(figsize=(14, 5))
    colors = ["#2196F3" if a >= 0.9 else "#FF9800" if a >= 0.8 else "#F44336" for a in per_class_acc]
    bars = ax.bar(class_names, per_class_acc * 100, color=colors)
    ax.set_xlabel("Class")
    ax.set_ylabel("Accuracy (%)")
    ax.set_title("Per-Class Accuracy")
    ax.set_ylim(0, 105)
    ax.axhline(90, color="green", linestyle="--", alpha=0.5, label="90%")
    ax.legend()
    plt.xticks(rotation=45, ha="right", fontsize=8)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    print(f"Per-class accuracy plot saved to {out_path}")


def main():
    parser = argparse.ArgumentParser(description="Evaluate SignSpeak model")
    parser.add_argument("--checkpoint", required=True, help="Path to .pth checkpoint")
    parser.add_argument("--data-dir", default="./data", help="Dataset root directory")
    parser.add_argument("--split", default="test", choices=["train", "val", "test"])
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--output-dir", default=None, help="Where to save plots (default: checkpoint dir)")
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else
                          "mps" if torch.backends.mps.is_available() else "cpu")
    print(f"Device: {device}")

    ckpt_path = Path(args.checkpoint)
    out_dir = Path(args.output_dir) if args.output_dir else ckpt_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    model, cfg = load_model(str(ckpt_path), device)
    print(f"Loaded model: {cfg['model']['architecture']}")

    data_dir = Path(args.data_dir) / args.split
    dataset = ImageFolder(
        root=str(data_dir),
        transform=get_val_transforms(cfg["model"]["input_size"]),
    )
    loader = DataLoader(dataset, batch_size=args.batch_size, shuffle=False,
                        num_workers=4, pin_memory=True)
    class_names = dataset.classes

    preds, targets = collect_predictions(model, loader, device)
    overall_acc = (preds == targets).mean()
    print(f"\nOverall accuracy ({args.split}): {overall_acc:.4f} ({overall_acc:.2%})")

    # Per-class accuracy
    cm = confusion_matrix(targets, preds)
    per_class_acc = cm.diagonal() / cm.sum(axis=1)

    print(f"\n{'Class':<12} {'Accuracy':>10}")
    print("-" * 24)
    for name, acc in zip(class_names, per_class_acc):
        flag = " ⚠" if acc < 0.85 else ""
        print(f"{name:<12} {acc:>10.4f}{flag}")

    # Classification report
    report = classification_report(targets, preds, target_names=class_names, digits=4)
    print(f"\n{report}")
    (out_dir / "classification_report.txt").write_text(report)

    # Normalize confusion matrix for plotting
    cm_norm = cm.astype(float) / cm.sum(axis=1, keepdims=True)

    plot_confusion_matrix(cm, class_names, out_dir / "confusion_matrix.png")
    plot_per_class_accuracy(per_class_acc, class_names, out_dir / "per_class_accuracy.png")

    # Flag weak classes
    weak = [(name, acc) for name, acc in zip(class_names, per_class_acc) if acc < 0.85]
    if weak:
        print(f"\nWeak classes (<85% accuracy): {[(n, f'{a:.2%}') for n, a in weak]}")
        print("Consider: more training data for these classes, or per-class augmentation.")
    else:
        print("\nAll classes above 85% accuracy.")

    # Summary
    print(f"\nEvaluation summary saved to {out_dir}")


if __name__ == "__main__":
    main()
