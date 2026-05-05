# Model Compression Comparison

This document records the results of the three compression experiments
run on the SignSpeakCNN base model.

> **Note:** The table below is a template. Fill in actual values after
> running `training/compression/compare.py`.

---

## Results Table

| Method | Sparsity | Test Acc (%) | Size (KB) | Est. Latency (ms) | Acc Drop (pp) |
|--------|----------|-------------|-----------|-------------------|---------------|
| FP32 Baseline | — | _TBD_ | ~800 | ~75 | 0 |
| PTQ (INT8) ✅ | — | _TBD_ | _TBD_ | ~25 | _TBD_ |
| QAT (INT8) | — | _TBD_ | _TBD_ | ~25 | _TBD_ |
| Pruning + INT8 | 30% | _TBD_ | _TBD_ | ~20 | _TBD_ |
| Pruning + INT8 | 50% | _TBD_ | _TBD_ | ~18 | _TBD_ |
| Pruning + INT8 | 70% | _TBD_ | _TBD_ | ~15 | _TBD_ |

✅ = Selected for deployment (highest accuracy within 100 KB constraint)

---

## Methodology

### Post-Training Quantization (PTQ)
- Base FP32 model exported to ONNX, converted to TFLite INT8
- Representative calibration dataset: 1000 random training images
- Full INT8: both weights and activations quantized
- Input/output tensor type: `int8`

### Quantization-Aware Training (QAT)
- Fake quantization nodes inserted into the FP32 model
- Fine-tuned for 10 additional epochs (lr=1e-4, cosine annealing)
- Produces better activation quantization than PTQ due to training-time adaptation

### L1-Norm Unstructured Pruning
- Global pruning across all Conv2d + Linear weight tensors
- Sparsity levels: 30%, 50%, 70%
- Fine-tuned for 10 epochs after each pruning level
- Pruned model exported to TFLite INT8 (zeros compress in flatbuffer)

---

## Selection Criteria

**Constraint:** INT8 TFLite model ≤ 100 KB

**Objective:** Maximize test accuracy within the size constraint

**Tiebreaker:** Prefer lower estimated inference latency

---

## Hardware Measurement Notes

Estimated latency figures above assume:
- ESP32S3 Xtensa LX7 @ 240 MHz
- TFLite Micro CMSIS-NN kernels
- INT8 inference is ~3× faster than FP32 on this core
- Pruning reduces effective compute roughly proportional to sparsity

Actual values measured via `scripts/benchmark_latency.py` should replace estimates here.

---

## Reproduction Commands

```bash
cd training

# Ensure checkpoints/best.pth exists first (run train.py)

python compression/ptq.py --checkpoint checkpoints/best.pth
python compression/qat.py --checkpoint checkpoints/best.pth
python compression/pruning.py --checkpoint checkpoints/best.pth --sparsity 0.3 0.5 0.7
python compression/compare.py --results-dir ./compression_results
```
