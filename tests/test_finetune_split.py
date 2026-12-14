"""Fine-tuning must augment the training split but not the validation split."""

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("torchvision")
from PIL import Image  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "training"))
_spec = importlib.util.spec_from_file_location(
    "signspeak_finetune", ROOT / "training" / "finetune" / "finetune.py")
finetune = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(finetune)


@pytest.fixture
def device_dir(tmp_path):
    rng = np.random.default_rng(0)
    for cls in ["A", "B", "C"]:
        (tmp_path / cls).mkdir()
        for i in range(10):
            arr = rng.integers(0, 256, (120, 120), dtype=np.uint8)
            Image.fromarray(arr, mode="L").save(tmp_path / cls / f"{i}.png")
    return tmp_path


def test_train_split_is_augmented_and_val_is_not(device_dir):
    train_ds, val_ds, _ = finetune.split_device_data(str(device_dir), 96, 0.2)
    torch.manual_seed(0)
    a, b = train_ds[0][0], train_ds[0][0]
    assert not torch.equal(a, b), "training samples are not augmented"
    c, d = val_ds[0][0], val_ds[0][0]
    assert torch.equal(c, d), "validation samples must be deterministic"


def test_split_sizes_and_disjoint(device_dir):
    train_ds, val_ds, full = finetune.split_device_data(str(device_dir), 96, 0.2)
    assert len(train_ds) == 24 and len(val_ds) == 6
    assert not set(train_ds.indices) & set(val_ds.indices)
    assert full.classes == ["A", "B", "C"]


def test_main_does_not_mutate_shared_transform():
    src = (ROOT / "training" / "finetune" / "finetune.py").read_text()
    assert "val_ds.dataset.transform" not in src
