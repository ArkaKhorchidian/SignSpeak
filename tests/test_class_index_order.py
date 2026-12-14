"""Firmware/host class indices must match the order the model was trained in.

train.py, evaluate.py and finetune.py load data with torchvision's
ImageFolder, which numbers classes by *sorted* directory name.  The
directories are named A..Z, "del", "nothing", "space"
(prepare_dataset.py / collect_data.py), so the model's output index is
A-Z = 0-25, del = 26, nothing = 27, space = 28.
"""

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIR_NAMES = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ") + ["space", "del", "nothing"]


def _model_order():
    try:  # use the real implementation when torchvision is available
        from torchvision.datasets.folder import find_classes
        import tempfile

        with tempfile.TemporaryDirectory() as d:
            for name in DIR_NAMES:
                (Path(d) / name).mkdir()
            classes, _ = find_classes(d)
            return classes
    except ImportError:
        return sorted(DIR_NAMES)  # what ImageFolder does


def _firmware_labels():
    text = (ROOT / "firmware/src/config.h").read_text()
    body = re.search(r"CLASS_LABELS\[NUM_CLASSES\]\s*=\s*\{(.*?)\};", text, re.S).group(1)
    body = re.sub(r"//[^\n]*", "", body)
    chars = [ast.literal_eval(tok.strip()) for tok in body.split(",") if tok.strip()]
    defines = {k: int(v) for k, v in re.findall(r"#define\s+(CLASS_\w+)\s+(\d+)", text)}
    return chars, defines


def test_firmware_special_class_indices():
    order = _model_order()
    _, d = _firmware_labels()
    assert d["CLASS_DELETE"] == order.index("del")
    assert d["CLASS_NOTHING"] == order.index("nothing")
    assert d["CLASS_SPACE"] == order.index("space")


def test_firmware_label_table():
    order = _model_order()
    chars, _ = _firmware_labels()
    special = {"del": "\b", "nothing": "_", "space": " "}
    expected = [special.get(name, name) for name in order]
    assert chars == expected


def test_view_camera_labels():
    tree = ast.parse((ROOT / "scripts/view_camera.py").read_text())
    node = next(n for n in tree.body if isinstance(n, ast.Assign)
                and getattr(n.targets[0], "id", None) == "CLASS_LABELS")
    labels = eval(compile(ast.Expression(node.value), "view_camera", "eval"))
    assert [l.lower() for l in labels] == [c.lower() for c in _model_order()]
