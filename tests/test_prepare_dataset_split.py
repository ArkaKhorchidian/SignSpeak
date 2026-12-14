"""prepare_dataset must give a reproducible, leak-free split."""

import importlib.util
import os
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "prepare_dataset", ROOT / "training" / "dataset" / "prepare_dataset.py")
prep = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(prep)


def _make_raw(root: Path, names):
    d = root / "A"
    d.mkdir(parents=True)
    for n in names:
        Image.new("L", (8, 8), color=len(n)).save(d / n)
    return root


def _split_of(out: Path):
    return {split: sorted(p.name for p in (out / split / "A").glob("*.png"))
            for split in ("train", "val", "test")}


def test_split_independent_of_directory_listing_order(tmp_path, monkeypatch):
    names = [f"A{i}.jpg" for i in range(40)]
    raw = _make_raw(tmp_path / "raw", names)

    prep.prepare(raw, tmp_path / "out1", 8)

    real_iterdir = Path.iterdir
    real_glob = Path.glob
    monkeypatch.setattr(Path, "iterdir",
                        lambda self: iter(sorted(real_iterdir(self), reverse=True)))
    monkeypatch.setattr(Path, "glob",
                        lambda self, pat: iter(sorted(real_glob(self, pat), reverse=True)))
    prep.prepare(raw, tmp_path / "out2", 8)

    assert _split_of(tmp_path / "out1") == _split_of(tmp_path / "out2")


def test_no_image_in_two_splits_with_case_insensitive_glob(tmp_path, monkeypatch):
    names = [f"A{i}.jpg" for i in range(20)] + [f"B{i}.JPG" for i in range(20)]
    raw = _make_raw(tmp_path / "raw", names)

    # Emulate case-insensitive globbing (Windows): '*.jpg' and '*.JPG'
    # both match every jpg/JPG file.
    real_glob = Path.glob

    def ci_glob(self, pat):
        if pat.lower() == "*.jpg":
            return iter(list(real_glob(self, "*.jpg")) + list(real_glob(self, "*.JPG")))
        return real_glob(self, pat)

    monkeypatch.setattr(Path, "glob", ci_glob)
    prep.prepare(raw, tmp_path / "out", 8)

    splits = _split_of(tmp_path / "out")
    seen = [n for files in splits.values() for n in files]
    assert len(seen) == len(set(seen)) == 40
