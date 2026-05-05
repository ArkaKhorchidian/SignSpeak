#!/usr/bin/env python3
"""Download the ASL Alphabet dataset from Kaggle.

Usage:
    python dataset/download_kaggle.py [--output-dir ./raw_data]

Prerequisites:
    - kaggle package installed: pip install kaggle
    - Kaggle API credentials in ~/.kaggle/kaggle.json
      (download from https://www.kaggle.com/settings → API → Create New Token)
"""

import argparse
import os
import subprocess
import sys
import zipfile
from pathlib import Path


DATASET_SLUG = "grassknoted/asl-alphabet"
DATASET_ZIP = "asl-alphabet.zip"
EXPECTED_CLASSES = 29  # A-Z + SPACE + DELETE + NOTHING


def check_kaggle_credentials():
    kaggle_json = Path.home() / ".kaggle" / "kaggle.json"
    if not kaggle_json.exists():
        print("ERROR: Kaggle credentials not found at ~/.kaggle/kaggle.json")
        print("  1. Go to https://www.kaggle.com/settings → API → Create New Token")
        print("  2. Move the downloaded kaggle.json to ~/.kaggle/kaggle.json")
        print("  3. Run: chmod 600 ~/.kaggle/kaggle.json")
        sys.exit(1)


def download_dataset(output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    zip_path = output_dir / DATASET_ZIP

    if zip_path.exists():
        print(f"Archive already exists at {zip_path}, skipping download.")
    else:
        print(f"Downloading {DATASET_SLUG} to {output_dir} ...")
        result = subprocess.run(
            ["kaggle", "datasets", "download", "-d", DATASET_SLUG, "-p", str(output_dir)],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            print(f"ERROR: kaggle download failed:\n{result.stderr}")
            sys.exit(1)
        print("Download complete.")

    # Extract — zip extracts directly into output_dir (no extra wrapper folder)
    print(f"Extracting {zip_path} ...")
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(output_dir)
    print("Extraction complete.")

    return output_dir


def verify_dataset(extract_dir: Path):
    train_dir = extract_dir / "asl_alphabet_train" / "asl_alphabet_train"
    if not train_dir.exists():
        train_dir = extract_dir / "asl_alphabet_train"

    if not train_dir.exists():
        print(f"ERROR: Could not find training images under {extract_dir}")
        sys.exit(1)

    classes = sorted([d.name for d in train_dir.iterdir() if d.is_dir()])
    print(f"\nFound {len(classes)} classes: {classes}")

    total_images = 0
    for cls in classes:
        cls_dir = train_dir / cls
        n = len(list(cls_dir.glob("*.jpg"))) + len(list(cls_dir.glob("*.JPG")))
        total_images += n

    print(f"Total images: {total_images:,}")
    if len(classes) != EXPECTED_CLASSES:
        print(f"WARNING: expected {EXPECTED_CLASSES} classes, found {len(classes)}")

    return train_dir


def main():
    parser = argparse.ArgumentParser(description="Download ASL Alphabet dataset from Kaggle")
    parser.add_argument("--output-dir", default="./raw_data", help="Directory to download into")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    check_kaggle_credentials()
    extract_dir = download_dataset(output_dir)
    train_dir = verify_dataset(extract_dir)
    print(f"\nDataset ready at: {train_dir}")
    print(f"Next step: python dataset/prepare_dataset.py --input-dir {train_dir} --output-dir ./data")


if __name__ == "__main__":
    main()
