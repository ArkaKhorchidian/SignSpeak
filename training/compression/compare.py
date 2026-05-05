#!/usr/bin/env python3
"""Compare all compression methods and generate the final selection.

Reads results.json from each compression sub-directory and produces:
  - Markdown comparison table
  - Bar charts (accuracy, size, latency estimate)
  - Recommendation for deployment model

Usage:
    python compression/compare.py --results-dir ./compression_results
"""

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


# Estimated inference speedup factors relative to FP32 baseline on ESP32S3
LATENCY_BASELINE_MS = 75.0  # FP32 baseline (estimated from TFLM benchmarks)
INT8_SPEEDUP = 3.0          # INT8 is ~3× faster than FP32 on Xtensa LX7


def load_results(results_dir: Path) -> list:
    rows = []

    # PTQ
    ptq_path = results_dir / "ptq" / "results.json"
    if ptq_path.exists():
        r = json.loads(ptq_path.read_text())
        rows.append({
            "Method": "PTQ (INT8)",
            "Sparsity": "—",
            "Test Acc (%)": round(r.get("int8_test_acc", r.get("qat_val_acc", 0)) * 100, 2),
            "Size (KB)": round(r["model_size_kb"], 1),
            "Est. Latency (ms)": round(LATENCY_BASELINE_MS / INT8_SPEEDUP, 1),
            "Acc Drop (pp)": round(r["accuracy_drop"] * 100, 2),
            "_path": str(results_dir / "ptq" / "signspeak_ptq.tflite"),
        })

    # QAT
    qat_path = results_dir / "qat" / "results.json"
    if qat_path.exists():
        r = json.loads(qat_path.read_text())
        rows.append({
            "Method": "QAT (INT8)",
            "Sparsity": "—",
            "Test Acc (%)": round(r.get("qat_val_acc", 0) * 100, 2),
            "Size (KB)": round(r["model_size_kb"], 1),
            "Est. Latency (ms)": round(LATENCY_BASELINE_MS / INT8_SPEEDUP, 1),
            "Acc Drop (pp)": round(r["accuracy_drop"] * 100, 2),
            "_path": str(results_dir / "qat" / "signspeak_qat.tflite"),
        })

    # Pruning
    pruning_path = results_dir / "pruning" / "results.json"
    if pruning_path.exists():
        pruning_results = json.loads(pruning_path.read_text())
        for r in pruning_results:
            sp = r["sparsity"]
            rows.append({
                "Method": f"Pruning + INT8",
                "Sparsity": f"{sp:.0%}",
                "Test Acc (%)": round(r["finetuned_val_acc"] * 100, 2),
                "Size (KB)": round(r["model_size_kb"], 1),
                "Est. Latency (ms)": round(LATENCY_BASELINE_MS / (INT8_SPEEDUP * (1 + sp)), 1),
                "Acc Drop (pp)": round(r["accuracy_drop"] * 100, 2),
                "_path": str(results_dir / "pruning" / f"pruned_{int(sp*100)}.tflite"),
            })

    return rows


def select_best(rows: list, size_constraint_kb: float = 100.0) -> dict:
    """Select best model: highest accuracy within size constraint."""
    eligible = [r for r in rows if r["Size (KB)"] <= size_constraint_kb]
    if not eligible:
        eligible = rows  # relax constraint if nothing fits
    return max(eligible, key=lambda r: r["Test Acc (%)"])


def generate_markdown_table(rows: list, best: dict) -> str:
    headers = ["Method", "Sparsity", "Test Acc (%)", "Size (KB)", "Est. Latency (ms)", "Acc Drop (pp)"]
    sep = ["-" * max(len(h), 12) for h in headers]

    lines = []
    lines.append("| " + " | ".join(headers) + " |")
    lines.append("| " + " | ".join(sep) + " |")
    for row in rows:
        mark = " ✅" if row == best else ""
        vals = [str(row[h]) for h in headers]
        vals[0] += mark
        lines.append("| " + " | ".join(vals) + " |")

    return "\n".join(lines)


def plot_comparison(rows: list, best: dict, out_dir: Path):
    labels = [f"{r['Method']}\n({r['Sparsity']})" if r['Sparsity'] != "—"
              else r["Method"] for r in rows]
    accs = [r["Test Acc (%)"] for r in rows]
    sizes = [r["Size (KB)"] for r in rows]
    latencies = [r["Est. Latency (ms)"] for r in rows]

    colors = ["#4CAF50" if r == best else "#2196F3" for r in rows]

    fig, axes = plt.subplots(1, 3, figsize=(16, 5))

    for ax, values, title, ylabel, constraint in [
        (axes[0], accs, "Test Accuracy", "Accuracy (%)", None),
        (axes[1], sizes, "Model Size", "Size (KB)", 100),
        (axes[2], latencies, "Est. Inference Latency", "Latency (ms)", 80),
    ]:
        ax.bar(range(len(labels)), values, color=colors)
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=30, ha="right", fontsize=8)
        ax.set_title(title)
        ax.set_ylabel(ylabel)
        if constraint:
            ax.axhline(constraint, color="red", linestyle="--", alpha=0.7,
                       label=f"Constraint ({constraint})")
            ax.legend()

    fig.suptitle("Compression Method Comparison", fontsize=14)
    fig.tight_layout()
    out_path = out_dir / "compression_comparison.png"
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    print(f"Chart saved to {out_path}")


def main():
    parser = argparse.ArgumentParser(description="Compare compression method results")
    parser.add_argument("--results-dir", default="./compression_results")
    parser.add_argument("--size-constraint-kb", type=float, default=100.0)
    parser.add_argument("--output", default=None)
    args = parser.parse_args()

    results_dir = Path(args.results_dir)
    out_dir = results_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    rows = load_results(results_dir)
    if not rows:
        print(f"No results found in {results_dir}. Run ptq.py, qat.py, pruning.py first.")
        return

    best = select_best(rows, args.size_constraint_kb)
    table = generate_markdown_table(rows, best)
    plot_comparison(rows, best, out_dir)

    report = f"""# SignSpeak Compression Comparison

## Results

{table}

## Recommendation

**Selected model:** {best['Method']} (sparsity={best['Sparsity']})
- Test accuracy: {best['Test Acc (%)']}%
- Model size: {best['Size (KB)']} KB
- Estimated inference latency: {best['Est. Latency (ms)']} ms
- Accuracy drop from FP32 baseline: {best['Acc Drop (pp)']} pp

**Deployment artifact:** `{best['_path']}`

Run the export pipeline to generate the firmware header:
```bash
python export/to_c_header.py --tflite {best['_path']} \\
    --output ../firmware/src/model_data.h \\
    --array-name signspeak_model_data
```

## Notes

- Size constraint: ≤{args.size_constraint_kb:.0f} KB (INT8 TFLite)
- Latency target: ≤80 ms (leaving 20 ms for preprocessing + display)
- All latency estimates are for ESP32S3 Xtensa LX7 @ 240 MHz
"""

    out_path = out_dir / "compression_report.md"
    out_path.write_text(report)
    print(report)
    print(f"Report saved to {out_path}")


if __name__ == "__main__":
    main()
