#!/usr/bin/env python3
"""Prepare the ASL Alphabet dataset for training.

Resizes all images to 96×96 grayscale and creates a stratified
train/val/test split (80/10/10).

Output structure:
    data/{train,val,test}/{class_label}/{image_id}.png

Usage:
    python dataset/prepare_dataset.py \
        --input-dir ./raw_data/asl_alphabet_raw/asl_alphabet_train/asl_alphabet_train \
        --output-dir ./data \
        --size 96
"""

import argparse
import random
import shutil
from pathlib import Path

from PIL import Image
from tqdm import tqdm


SPLITS = {"train": 0.80, "val": 0.10, "test": 0.10}
SEED = 42

CLASS_LABELS = (
    list("ABCDEFGHIJKLMNOPQRSTUVWXYZ") + ["space", "del", "nothing"]
)
# Normalize label names so they match firmware CLASS_LABELS
LABEL_MAP = {
    "space": "space",
    "del": "del",
    "nothing": "nothing",
    **{c: c for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"},
}


def resize_grayscale(src: Path, dst: Path, size: int):
    img = Image.open(src).convert("L")  # grayscale
    img = img.resize((size, size), Image.BILINEAR)
    img.save(dst, format="PNG")


IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}


def list_images(cls_dir: Path):
    """Image files in *cls_dir*, each listed once, in a stable sorted order.

    Directory listing order is filesystem-dependent, so the seeded shuffle
    in stratified_split() only gives a reproducible split if its input is
    sorted.  Matching suffixes case-insensitively in one pass also avoids
    listing a file twice where '*.jpg' and '*.JPG' both match it (e.g.
    case-insensitive globbing on Windows), which put the same image into
    more than one split.
    """
    return sorted(p for p in Path(cls_dir).iterdir()
                  if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES)


def stratified_split(file_list, ratios, seed=SEED):
    rng = random.Random(seed)
    shuffled = list(file_list)
    rng.shuffle(shuffled)
    n = len(shuffled)
    n_train = int(n * ratios["train"])
    n_val = int(n * ratios["val"])
    return {
        "train": shuffled[:n_train],
        "val": shuffled[n_train : n_train + n_val],
        "test": shuffled[n_train + n_val :],
    }


def prepare(input_dir: Path, output_dir: Path, size: int):
    input_dir = Path(input_dir)
    output_dir = Path(output_dir)

    if not input_dir.exists():
        raise FileNotFoundError(f"Input directory not found: {input_dir}")

    class_dirs = sorted([d for d in input_dir.iterdir() if d.is_dir()])
    print(f"Found {len(class_dirs)} classes in {input_dir}")

    stats = {}
    for cls_dir in tqdm(class_dirs, desc="Classes"):
        label = cls_dir.name
        images = list_images(cls_dir)
        if not images:
            print(f"  WARNING: no images in {cls_dir}")
            continue

        split_files = stratified_split(images, SPLITS)
        for split, files in split_files.items():
            dst_dir = output_dir / split / label
            dst_dir.mkdir(parents=True, exist_ok=True)
            for src in files:
                dst = dst_dir / (src.stem + ".png")
                resize_grayscale(src, dst, size)

        stats[label] = {split: len(files) for split, files in split_files.items()}

    # Print summary
    print(f"\n{'Class':<12} {'Train':>8} {'Val':>8} {'Test':>8} {'Total':>8}")
    print("-" * 44)
    totals = {"train": 0, "val": 0, "test": 0}
    for label, counts in sorted(stats.items()):
        total = sum(counts.values())
        print(f"{label:<12} {counts['train']:>8} {counts['val']:>8} {counts['test']:>8} {total:>8}")
        for split in totals:
            totals[split] += counts[split]
    grand = sum(totals.values())
    print("-" * 44)
    print(f"{'TOTAL':<12} {totals['train']:>8} {totals['val']:>8} {totals['test']:>8} {grand:>8}")
    print(f"\nDataset prepared at: {output_dir}")


def main():
    parser = argparse.ArgumentParser(description="Prepare ASL dataset: resize + split")
    parser.add_argument("--input-dir", required=True, help="Raw dataset directory with class subdirs")
    parser.add_argument("--output-dir", default="./data", help="Output directory")
    parser.add_argument("--size", type=int, default=96, help="Target image size (square)")
    args = parser.parse_args()

    prepare(args.input_dir, args.output_dir, args.size)


if __name__ == "__main__":
    main()
