#!/usr/bin/env python3
"""Export trained PyTorch checkpoint to ONNX.

Usage:
    python export/to_onnx.py --checkpoint checkpoints/best.pth --output exports/signspeak.onnx
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import torch

from models import build_model


def export_onnx(checkpoint_path: str, output_path: str, opset: int = 13):
    device = torch.device("cpu")
    ckpt = torch.load(checkpoint_path, map_location=device)
    cfg = ckpt["config"]
    input_size = cfg["model"]["input_size"]

    model = build_model(cfg["model"]["architecture"], cfg["model"]["num_classes"], dropout=0.0)
    model.load_state_dict(ckpt["model"])
    model.eval()

    dummy_input = torch.zeros(1, 1, input_size, input_size)

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    torch.onnx.export(
        model,
        dummy_input,
        output_path,
        input_names=["input"],
        output_names=["output"],
        dynamic_axes={"input": {0: "batch_size"}, "output": {0: "batch_size"}},
        opset_version=opset,
        do_constant_folding=True,
        export_params=True,
        verbose=False,
    )

    import onnx
    onnx_model = onnx.load(output_path)
    onnx.checker.check_model(onnx_model)

    size_kb = Path(output_path).stat().st_size / 1024
    print(f"ONNX model exported: {output_path}")
    print(f"  Input:  [batch, 1, {input_size}, {input_size}]")
    print(f"  Output: [batch, {cfg['model']['num_classes']}]")
    print(f"  Size:   {size_kb:.1f} KB")
    print(f"  Opset:  {opset}")
    val_acc = ckpt.get("val_acc", 0.0)
    print(f"  Source checkpoint val accuracy: {val_acc:.4f}")

    # Quick sanity check via onnxruntime
    try:
        import onnxruntime as ort
        import numpy as np
        sess = ort.InferenceSession(output_path, providers=["CPUExecutionProvider"])
        dummy_np = np.zeros((1, 1, input_size, input_size), dtype=np.float32)
        output = sess.run(None, {"input": dummy_np})
        assert output[0].shape == (1, cfg["model"]["num_classes"]), \
            f"Unexpected output shape: {output[0].shape}"
        print(f"  Sanity check: PASSED (output shape={output[0].shape})")
    except ImportError:
        print("  (install onnxruntime for sanity check)")


def main():
    parser = argparse.ArgumentParser(description="Export PyTorch model to ONNX")
    parser.add_argument("--checkpoint", required=True, help="Path to .pth checkpoint")
    parser.add_argument("--output", default="exports/signspeak.onnx")
    parser.add_argument("--opset", type=int, default=13)
    args = parser.parse_args()
    export_onnx(args.checkpoint, args.output, args.opset)


if __name__ == "__main__":
    main()
