#!/usr/bin/env python3
"""Main training script for SignSpeak ASL fingerspelling recognition.

Usage:
    python train.py --config config.yaml
    python train.py --config config.yaml --architecture mobilenet_tiny
    python train.py --config config.yaml --resume checkpoints/last.pth
"""

import argparse
import csv
import os
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
import yaml
from torch.utils.data import DataLoader
from torchvision.datasets import ImageFolder
from tqdm import tqdm

from dataset.augmentation import get_train_transforms, get_val_transforms
from models import build_model


CLASS_LABELS = (
    list("ABCDEFGHIJKLMNOPQRSTUVWXYZ") + ["space", "del", "nothing"]
)


def load_config(path: str) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def make_dataloaders(cfg: dict, batch_size: int):
    data_dir = Path(cfg["paths"]["data_dir"])
    size = cfg["model"]["input_size"]
    aug_cfg = cfg.get("augmentation", {})

    train_ds = ImageFolder(
        root=str(data_dir / "train"),
        transform=get_train_transforms(size, **{k: v for k, v in aug_cfg.items() if k != "horizontal_flip"}),
    )
    val_ds = ImageFolder(
        root=str(data_dir / "val"),
        transform=get_val_transforms(size),
    )
    test_ds = ImageFolder(
        root=str(data_dir / "test"),
        transform=get_val_transforms(size),
    )

    num_workers = min(8, os.cpu_count() or 4)
    pin = torch.cuda.is_available()  # pin_memory only works on CUDA, not MPS
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True,
                              num_workers=num_workers, pin_memory=pin)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False,
                            num_workers=num_workers, pin_memory=pin)
    test_loader = DataLoader(test_ds, batch_size=batch_size, shuffle=False,
                             num_workers=num_workers, pin_memory=pin)

    print(f"Train: {len(train_ds):,} images | Val: {len(val_ds):,} | Test: {len(test_ds):,}")
    print(f"Classes ({len(train_ds.classes)}): {train_ds.classes}")
    return train_loader, val_loader, test_loader, train_ds.classes


def train_epoch(model, loader, criterion, optimizer, device, scaler):
    model.train()
    total_loss, correct, total = 0.0, 0, 0
    for images, labels in tqdm(loader, desc="  train", leave=False):
        images, labels = images.to(device), labels.to(device)
        optimizer.zero_grad()
        with torch.amp.autocast("cuda", enabled=scaler is not None):
            logits = model(images)
            loss = criterion(logits, labels)
        if scaler is not None:
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
        else:
            loss.backward()
            optimizer.step()
        total_loss += loss.item() * images.size(0)
        correct += (logits.argmax(1) == labels).sum().item()
        total += images.size(0)
    return total_loss / total, correct / total


@torch.no_grad()
def evaluate(model, loader, criterion, device):
    model.eval()
    total_loss, correct, total = 0.0, 0, 0
    for images, labels in tqdm(loader, desc="  eval ", leave=False):
        images, labels = images.to(device), labels.to(device)
        logits = model(images)
        loss = criterion(logits, labels)
        total_loss += loss.item() * images.size(0)
        correct += (logits.argmax(1) == labels).sum().item()
        total += images.size(0)
    return total_loss / total, correct / total


def save_plots(history: dict, out_dir: Path):
    epochs = range(1, len(history["train_loss"]) + 1)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4))

    ax1.plot(epochs, history["train_loss"], label="train")
    ax1.plot(epochs, history["val_loss"], label="val")
    ax1.set_xlabel("Epoch"); ax1.set_ylabel("Loss"); ax1.set_title("Loss")
    ax1.legend()

    ax2.plot(epochs, history["train_acc"], label="train")
    ax2.plot(epochs, history["val_acc"], label="val")
    ax2.set_xlabel("Epoch"); ax2.set_ylabel("Accuracy"); ax2.set_title("Accuracy")
    ax2.legend()

    fig.tight_layout()
    fig.savefig(out_dir / "training_curves.png", dpi=150)
    plt.close(fig)


def save_history_csv(history: dict, out_dir: Path):
    csv_path = out_dir / "training_history.csv"
    keys = list(history.keys())
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["epoch"] + keys)
        writer.writeheader()
        for i, vals in enumerate(zip(*history.values())):
            row = {"epoch": i + 1}
            row.update(dict(zip(keys, vals)))
            writer.writerow(row)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.yaml")
    parser.add_argument("--architecture", default=None, help="Override model architecture")
    parser.add_argument("--resume", default=None, help="Resume from checkpoint")
    args = parser.parse_args()

    cfg = load_config(args.config)
    if args.architecture:
        cfg["model"]["architecture"] = args.architecture

    device = torch.device("cuda" if torch.cuda.is_available() else
                          "mps" if torch.backends.mps.is_available() else "cpu")
    print(f"Device: {device}")

    # Directories
    ckpt_dir = Path(cfg["paths"]["checkpoint_dir"])
    ckpt_dir.mkdir(parents=True, exist_ok=True)

    # Data
    train_cfg = cfg["training"]
    train_loader, val_loader, test_loader, classes = make_dataloaders(cfg, train_cfg["batch_size"])

    # Model
    model = build_model(
        cfg["model"]["architecture"],
        num_classes=cfg["model"]["num_classes"],
        dropout=cfg["model"]["dropout"],
    ).to(device)
    print(f"Model: {cfg['model']['architecture']} | Params: {model.count_parameters():,}")

    # Loss, optimizer, scheduler
    criterion = nn.CrossEntropyLoss(label_smoothing=0.05)
    optimizer = optim.Adam(
        model.parameters(),
        lr=train_cfg["learning_rate"],
        weight_decay=train_cfg["weight_decay"],
    )
    scheduler = optim.lr_scheduler.CosineAnnealingLR(
        optimizer, T_max=train_cfg["epochs"], eta_min=1e-6
    )
    scaler = torch.cuda.amp.GradScaler() if device.type == "cuda" else None

    start_epoch = 0
    best_val_acc = 0.0
    patience_counter = 0

    if args.resume:
        ckpt = torch.load(args.resume, map_location=device)
        model.load_state_dict(ckpt["model"])
        optimizer.load_state_dict(ckpt["optimizer"])
        scheduler.load_state_dict(ckpt["scheduler"])
        start_epoch = ckpt["epoch"]
        best_val_acc = ckpt.get("best_val_acc", 0.0)
        print(f"Resumed from epoch {start_epoch}")

    history = {"train_loss": [], "train_acc": [], "val_loss": [], "val_acc": []}

    peak_mem_mb = 0.0
    for epoch in range(start_epoch + 1, train_cfg["epochs"] + 1):
        t0 = time.time()
        train_loss, train_acc = train_epoch(model, train_loader, criterion, optimizer, device, scaler)
        val_loss, val_acc = evaluate(model, val_loader, criterion, device)
        scheduler.step()

        if device.type == "cuda":
            peak_mem_mb = max(peak_mem_mb, torch.cuda.max_memory_allocated() / 1e6)

        elapsed = time.time() - t0
        lr = optimizer.param_groups[0]["lr"]
        print(
            f"Epoch {epoch:3d}/{train_cfg['epochs']} "
            f"| loss {train_loss:.4f}/{val_loss:.4f} "
            f"| acc {train_acc:.4f}/{val_acc:.4f} "
            f"| lr {lr:.2e} | {elapsed:.1f}s"
        )

        for k, v in [("train_loss", train_loss), ("train_acc", train_acc),
                     ("val_loss", val_loss), ("val_acc", val_acc)]:
            history[k].append(v)

        # Save last checkpoint
        torch.save({
            "epoch": epoch,
            "model": model.state_dict(),
            "optimizer": optimizer.state_dict(),
            "scheduler": scheduler.state_dict(),
            "best_val_acc": best_val_acc,
            "val_acc": val_acc,
            "config": cfg,
        }, ckpt_dir / "last.pth")

        # Save best checkpoint
        if val_acc > best_val_acc:
            best_val_acc = val_acc
            patience_counter = 0
            torch.save({
                "epoch": epoch,
                "model": model.state_dict(),
                "val_acc": val_acc,
                "config": cfg,
                "classes": classes,
            }, ckpt_dir / "best.pth")
            print(f"  ✓ New best val accuracy: {val_acc:.4f}")
        else:
            patience_counter += 1
            if patience_counter >= train_cfg["early_stopping_patience"]:
                print(f"Early stopping at epoch {epoch} (no improvement for {patience_counter} epochs)")
                break

    print(f"\nTraining complete. Best val accuracy: {best_val_acc:.4f}")
    if peak_mem_mb > 0:
        print(f"Peak GPU memory: {peak_mem_mb:.1f} MB")

    save_plots(history, ckpt_dir)
    save_history_csv(history, ckpt_dir)
    print(f"Plots and history saved to {ckpt_dir}")

    # Final test evaluation
    print("\nEvaluating on test set with best checkpoint ...")
    best_ckpt = torch.load(ckpt_dir / "best.pth", map_location=device)
    model.load_state_dict(best_ckpt["model"])
    test_loss, test_acc = evaluate(model, test_loader, criterion, device)
    print(f"Test accuracy: {test_acc:.4f} | Test loss: {test_loss:.4f}")

    constraint_ok = test_acc >= cfg["constraints"]["min_fp32_accuracy"]
    status = "PASS" if constraint_ok else "FAIL"
    print(f"Accuracy constraint (≥{cfg['constraints']['min_fp32_accuracy']:.0%}): {status}")

    print(f"\nNext: python evaluate.py --checkpoint {ckpt_dir}/best.pth")


if __name__ == "__main__":
    main()
