#!/usr/bin/env python3
"""Fine-tune SignSpeak on on-device OV2640-captured data.

After collecting ~50–100 images per class from the actual camera,
this script freezes all layers except Block4 + classifier and
fine-tunes for 20 epochs to close the domain gap.

Usage:
    python finetune/finetune.py \
        --checkpoint checkpoints/best.pth \
        --device-data-dir ./device_data \
        --output-dir ./checkpoints/finetuned
"""

import argparse
import csv
import time
from pathlib import Path

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, Subset, random_split
from torchvision.datasets import ImageFolder
from tqdm import tqdm

from dataset.augmentation import get_train_transforms, get_val_transforms
from models import build_model


def freeze_backbone(model, freeze=True):
    """Optionally freeze all layers except Block4 and classifier."""
    if not freeze:
        for param in model.parameters():
            param.requires_grad = True
    else:
        for name, param in model.named_parameters():
            if any(name.startswith(p) for p in ["block1", "block2", "block3"]):
                param.requires_grad = False
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    total = sum(p.numel() for p in model.parameters())
    print(f"Trainable params: {trainable:,} / {total:,} ({100*trainable/total:.1f}%)")
    return model


def split_device_data(root, input_size: int, val_split: float, seed: int = 42):
    """Split device-captured images into augmented train / plain val subsets.

    Two ImageFolder views of the same directory are used so that each
    subset keeps its own transform.  (Assigning a transform to
    ``val_ds.dataset`` after ``random_split`` changes the *shared* dataset,
    which silently turned off augmentation for the training subset too.)
    The split itself is the same as random_split(..., manual_seed(seed)).
    """
    train_view = ImageFolder(root=root, transform=get_train_transforms(input_size))
    val_view = ImageFolder(root=root, transform=get_val_transforms(input_size))
    n_val = int(len(train_view) * val_split)
    n_train = len(train_view) - n_val
    train_idx, val_idx = random_split(range(len(train_view)), [n_train, n_val],
                                      generator=torch.Generator().manual_seed(seed))
    return Subset(train_view, list(train_idx)), Subset(val_view, list(val_idx)), train_view


def train_epoch(model, loader, criterion, optimizer, device):
    model.train()
    total_loss, correct, total = 0.0, 0, 0
    for images, labels in tqdm(loader, desc="  train", leave=False):
        images, labels = images.to(device), labels.to(device)
        optimizer.zero_grad()
        loss = criterion(model(images), labels)
        loss.backward()
        optimizer.step()
        with torch.no_grad():
            logits = model(images)
        total_loss += loss.item() * images.size(0)
        correct += (logits.argmax(1) == labels).sum().item()
        total += images.size(0)
    return total_loss / total, correct / total


@torch.no_grad()
def evaluate(model, loader, device):
    model.eval()
    correct, total = 0, 0
    for images, labels in loader:
        images, labels = images.to(device), labels.to(device)
        correct += (model(images).argmax(1) == labels).sum().item()
        total += images.size(0)
    return correct / total


def main():
    parser = argparse.ArgumentParser(description="Fine-tune on on-device OV2640 data")
    parser.add_argument("--checkpoint", required=True, help="Pre-trained checkpoint")
    parser.add_argument("--device-data-dir", required=True,
                        help="Directory with device-captured images (class subdirs)")
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--val-split", type=float, default=0.15)
    parser.add_argument("--kaggle-data-dir", default=None,
                        help="Optional: mix with Kaggle data to prevent forgetting")
    parser.add_argument("--kaggle-weight", type=float, default=0.3,
                        help="Fraction of each batch from Kaggle data (default 0.3)")
    parser.add_argument("--unfreeze-all", action="store_true", default=True,
                        help="Unfreeze all layers (default: True)")
    parser.add_argument("--output-dir", default="./checkpoints/finetuned")
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else
                          "mps" if torch.backends.mps.is_available() else "cpu")
    print(f"Device: {device}")

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Load base model
    ckpt = torch.load(args.checkpoint, map_location=device)
    cfg = ckpt["config"]
    input_size = cfg["model"]["input_size"]
    base_val_acc = ckpt.get("val_acc", 0.0)

    model = build_model(cfg["model"]["architecture"], cfg["model"]["num_classes"], dropout=0.2)
    model.load_state_dict(ckpt["model"])
    model = freeze_backbone(model, freeze=not args.unfreeze_all).to(device)

    # Device-captured dataset (augmented train split, plain val split)
    train_ds, val_ds, device_dataset = split_device_data(
        args.device_data_dir, input_size, args.val_split, seed=42)
    n_val = len(val_ds)
    n_train = len(train_ds)

    # Optionally mix in Kaggle data to prevent catastrophic forgetting
    if args.kaggle_data_dir:
        from torch.utils.data import ConcatDataset
        kaggle_dataset = ImageFolder(
            root=args.kaggle_data_dir,
            transform=get_train_transforms(input_size),
        )
        # Sample a subset of Kaggle data proportional to kaggle_weight
        n_kaggle = int(n_train * args.kaggle_weight / (1 - args.kaggle_weight))
        n_kaggle = min(n_kaggle, len(kaggle_dataset))
        kaggle_sub, _ = random_split(kaggle_dataset, [n_kaggle, len(kaggle_dataset) - n_kaggle],
                                     generator=torch.Generator().manual_seed(42))
        train_ds = ConcatDataset([train_ds, kaggle_sub])
        print(f"Mixed training: {n_train} device + {n_kaggle} Kaggle = {len(train_ds)} total")

    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, num_workers=4)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=4)

    print(f"Device data: {n_train} train / {n_val} val | Classes: {device_dataset.classes}")
    print(f"Kaggle baseline val accuracy: {base_val_acc:.4f}")

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(
        [p for p in model.parameters() if p.requires_grad], lr=args.lr
    )
    scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs, eta_min=1e-6)

    best_val_acc = 0.0
    history = []
    for epoch in range(1, args.epochs + 1):
        train_loss, train_acc = train_epoch(model, train_loader, criterion, optimizer, device)
        val_acc = evaluate(model, val_loader, device)
        scheduler.step()
        print(f"Epoch {epoch:2d}/{args.epochs} | loss={train_loss:.4f} train={train_acc:.4f} val={val_acc:.4f}")
        history.append({"epoch": epoch, "train_acc": train_acc, "val_acc": val_acc})

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            torch.save({
                "epoch": epoch,
                "model": model.state_dict(),
                "val_acc": val_acc,
                "config": cfg,
                "finetuned_on": args.device_data_dir,
            }, out_dir / "finetuned_best.pth")
            print(f"  ✓ New best: {val_acc:.4f}")

    print(f"\nFine-tuning complete. Best device-data val accuracy: {best_val_acc:.4f}")
    print(f"Improvement over Kaggle baseline: {best_val_acc - base_val_acc:+.4f}")

    # Save history
    csv_path = out_dir / "finetune_history.csv"
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["epoch", "train_acc", "val_acc"])
        writer.writeheader()
        writer.writerows(history)

    print(f"\nNext: re-run the export pipeline with {out_dir}/finetuned_best.pth")
    print("  python export/to_onnx.py --checkpoint checkpoints/finetuned/finetuned_best.pth \\")
    print("      --output exports/signspeak_finetuned.onnx")


if __name__ == "__main__":
    main()
