#!/usr/bin/env python3
"""Serial-based latency measurement from host PC.

Connects to the ESP32S3 via serial, parses the debug output format:
  [Main] pred=A(0) conf=0.92 infer=45ms total=62ms area=1234 ble=Y

and reports per-frame timing statistics over 500 frames.

Usage:
    python scripts/benchmark_latency.py --port /dev/tty.usbserial-*
    python scripts/benchmark_latency.py --port COM3 --frames 1000
"""

import argparse
import re
import statistics
import time

import serial


LOG_PATTERN = re.compile(
    r'\[Main\] pred=.+? conf=[\d.]+\s+'
    r'infer=(\d+)ms\s+total=(\d+)ms\s+'
    r'area=(\d+)\s+ble=([YN])'
)


def collect_samples(port: str, baud: int, num_frames: int, timeout: float = 30.0):
    samples = []
    print(f"Connecting to {port} @ {baud} baud ...")
    with serial.Serial(port, baud, timeout=1) as ser:
        print(f"Connected. Collecting {num_frames} frames (timeout={timeout}s per frame)...\n")
        t_start = time.time()
        while len(samples) < num_frames:
            if time.time() - t_start > timeout * num_frames:
                print(f"Timeout after {len(samples)} frames.")
                break
            line = ser.readline().decode("utf-8", errors="ignore").strip()
            if not line:
                continue
            match = LOG_PATTERN.search(line)
            if match:
                infer_ms = int(match.group(1))
                total_ms = int(match.group(2))
                area     = int(match.group(3))
                samples.append((infer_ms, total_ms, area))
                if len(samples) % 50 == 0:
                    print(f"  Collected {len(samples)}/{num_frames} frames ...")
    return samples


def report(samples):
    if not samples:
        print("No samples collected.")
        return

    infer_times = [s[0] for s in samples]
    total_times = [s[1] for s in samples]
    areas       = [s[2] for s in samples]

    def stats(data, label):
        print(f"\n{label} (ms):")
        print(f"  Mean:   {statistics.mean(data):.1f}")
        print(f"  Median: {statistics.median(data):.1f}")
        print(f"  Stdev:  {statistics.stdev(data):.1f}")
        print(f"  P50:    {sorted(data)[len(data)//2]:.1f}")
        print(f"  P95:    {sorted(data)[int(len(data)*0.95)]:.1f}")
        print(f"  P99:    {sorted(data)[int(len(data)*0.99)]:.1f}")
        print(f"  Max:    {max(data):.1f}")
        print(f"  Min:    {min(data):.1f}")

    print(f"\n{'='*50}")
    print(f"SignSpeak Latency Benchmark — {len(samples)} frames")
    print('='*50)
    stats(infer_times, "Inference Latency")
    stats(total_times, "Total Frame Latency")

    # Constraint check
    p95_total = sorted(total_times)[int(len(total_times)*0.95)]
    ok = p95_total < 100
    print(f"\nConstraint (P95 total < 100 ms): {'PASS' if ok else 'FAIL'} ({p95_total:.1f} ms)")

    print(f"\nAvg hand area (pixels): {statistics.mean(areas):.0f}")
    print(f"Estimated FPS: {1000 / statistics.mean(total_times):.1f}")


def main():
    parser = argparse.ArgumentParser(description="Serial latency benchmarking")
    parser.add_argument("--port", required=True, help="Serial port (e.g. /dev/tty.usbserial-*)")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--frames", type=int, default=500)
    args = parser.parse_args()

    samples = collect_samples(args.port, args.baud, args.frames)
    report(samples)


if __name__ == "__main__":
    main()
