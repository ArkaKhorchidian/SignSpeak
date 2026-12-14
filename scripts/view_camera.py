#!/usr/bin/env python3
"""Live camera viewer for SignSpeak — enhanced UI.

Usage:
    python scripts/view_camera.py [--port /dev/cu.usbmodem1101] [--baud 115200]

Keys:
    Q — quit
    B — recapture background reference
"""

import argparse
import collections
import sys
import time

import cv2
import numpy as np
import serial
import serial.tools.list_ports

# Model output order (ImageFolder sorts class dirs): A-Z, del, nothing, space
CLASS_LABELS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ") + ["DEL", "NOTHING", "SPACE"]
FRAME_SIZE   = 96 * 96

# Layout
CAM_PX   = 480          # camera feed square
PANEL_W  = 220          # right info panel width
WIN_W    = CAM_PX + PANEL_W
WIN_H    = CAM_PX

# Palette (BGR)
C_BG      = (28,  28,  28)
C_PANEL   = (38,  38,  38)
C_DIVIDER = (60,  60,  60)
C_ACCENT  = (0,  190, 255)   # amber-orange
C_WHITE   = (235, 235, 235)
C_GRAY    = (110, 110, 110)
C_GREEN   = (80,  200,  80)
C_YELLOW  = (50,  200, 220)
C_RED     = (70,   70, 210)


def find_port():
    for p in serial.tools.list_ports.comports():
        if any(k in p.device for k in ("usbmodem", "usbserial", "SLAB")):
            return p.device
    return None


def conf_color(c: float):
    if c >= 0.75:
        return C_GREEN
    if c >= 0.50:
        return C_YELLOW
    return C_RED


def draw_panel(canvas, label: str, conf: float, roi_w: int, roi_h: int, fps: float):
    x0 = CAM_PX

    # Panel background
    canvas[:, x0:] = C_PANEL

    # ── Title ──────────────────────────────────────────────────────────────
    cv2.putText(canvas, "SignSpeak", (x0 + 14, 32),
                cv2.FONT_HERSHEY_DUPLEX, 0.75, C_ACCENT, 1, cv2.LINE_AA)
    cv2.line(canvas, (x0 + 10, 42), (WIN_W - 10, 42), C_DIVIDER, 1)

    # ── Big prediction letter / word ────────────────────────────────────────
    is_single = len(label) == 1
    font_scale = 4.5 if is_single else 1.1
    thickness  = 7   if is_single else 2
    (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, thickness)
    tx = x0 + (PANEL_W - tw) // 2
    ty = 170
    cv2.putText(canvas, label, (tx, ty),
                cv2.FONT_HERSHEY_SIMPLEX, font_scale, C_WHITE, thickness, cv2.LINE_AA)

    # ── Confidence bar ─────────────────────────────────────────────────────
    bar_x  = x0 + 16
    bar_y  = 210
    bar_w  = PANEL_W - 32
    bar_h  = 16
    color  = conf_color(conf)

    cv2.rectangle(canvas, (bar_x, bar_y),
                  (bar_x + bar_w, bar_y + bar_h), (55, 55, 55), -1)
    filled = max(1, int(bar_w * conf))
    cv2.rectangle(canvas, (bar_x, bar_y),
                  (bar_x + filled, bar_y + bar_h), color, -1)
    cv2.rectangle(canvas, (bar_x, bar_y),
                  (bar_x + bar_w, bar_y + bar_h), C_DIVIDER, 1)

    # Confidence percentage centred under bar
    pct_text = f"{conf * 100:.0f}%"
    (pw, _), _ = cv2.getTextSize(pct_text, cv2.FONT_HERSHEY_SIMPLEX, 1.0, 2)
    cv2.putText(canvas, pct_text,
                (x0 + (PANEL_W - pw) // 2, bar_y + 50),
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, 2, cv2.LINE_AA)

    # ── Stats ──────────────────────────────────────────────────────────────
    cv2.line(canvas, (x0 + 10, bar_y + 68), (WIN_W - 10, bar_y + 68), C_DIVIDER, 1)
    stats = [
        f"ROI  {roi_w} x {roi_h} px",
        f"FPS  {fps:.1f}",
    ]
    sy = bar_y + 90
    for s in stats:
        cv2.putText(canvas, s, (x0 + 16, sy),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, C_GRAY, 1, cv2.LINE_AA)
        sy += 22

    # ── Key hints ──────────────────────────────────────────────────────────
    cv2.line(canvas, (x0 + 10, WIN_H - 70), (WIN_W - 10, WIN_H - 70), C_DIVIDER, 1)
    hints = [("Q", "quit"), ("B", "recapture bg")]
    hy = WIN_H - 48
    for key, desc in hints:
        cv2.putText(canvas, key, (x0 + 16, hy),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, C_ACCENT, 1, cv2.LINE_AA)
        cv2.putText(canvas, f"  {desc}", (x0 + 16, hy),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, C_GRAY, 1, cv2.LINE_AA)
        hy += 22


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port",  default=None)
    parser.add_argument("--baud",  type=int, default=115200)
    args = parser.parse_args()

    port = args.port or find_port()
    if not port:
        print("No ESP32 serial port found. Use --port /dev/cu.usbmodemXXXX")
        sys.exit(1)

    print(f"Connecting to {port} @ {args.baud} baud ...")
    ser = serial.Serial(port, args.baud, timeout=2)
    time.sleep(0.5)

    print("Enabling view mode ...")
    ser.write(b"v\n")
    ser.flush()
    print("Press Q to quit  |  B to recapture background")

    window = "SignSpeak"
    cv2.namedWindow(window, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(window, WIN_W, WIN_H)

    fps_buf = collections.deque(maxlen=20)
    label, conf, roi_x, roi_y, roi_w, roi_h = "?", 0.0, 0, 0, 0, 0

    try:
        while True:
            t0 = time.time()

            line = ser.readline().decode("ascii", errors="ignore").strip()
            if not line.startswith(">>>FRAME,"):
                continue

            parts = line.split(",")
            if len(parts) != 7:
                continue

            pred_idx = int(parts[1])
            conf     = float(parts[2])
            roi_x, roi_y = int(parts[3]), int(parts[4])
            roi_w, roi_h = int(parts[5]), int(parts[6])
            label = CLASS_LABELS[pred_idx] if 0 <= pred_idx < len(CLASS_LABELS) else "?"

            raw = ser.read(FRAME_SIZE)
            ser.read(1)  # trailing newline

            if len(raw) != FRAME_SIZE:
                print(f"Short frame ({len(raw)} B), skipping")
                continue

            fps_buf.append(time.time() - t0)
            fps = len(fps_buf) / sum(fps_buf) if fps_buf else 0.0

            # ── Build camera image ─────────────────────────────────────────
            frame   = np.frombuffer(raw, dtype=np.uint8).reshape(96, 96)
            cam     = cv2.resize(frame, (CAM_PX, CAM_PX), interpolation=cv2.INTER_NEAREST)
            cam     = cv2.cvtColor(cam, cv2.COLOR_GRAY2BGR)

            # ROI box coloured by confidence
            if roi_w > 0 and roi_h > 0:
                scale = CAM_PX / 96
                bx1, by1 = int(roi_x * scale), int(roi_y * scale)
                bx2, by2 = int((roi_x + roi_w) * scale), int((roi_y + roi_h) * scale)
                color = conf_color(conf)
                cv2.rectangle(cam, (bx1, by1), (bx2, by2), color, 2)

                # Label chip above box
                chip_label = label
                (cw, ch), _ = cv2.getTextSize(
                    chip_label, cv2.FONT_HERSHEY_SIMPLEX, 0.65, 2)
                chip_x1 = bx1
                chip_y1 = max(0, by1 - ch - 10)
                chip_x2 = bx1 + cw + 10
                chip_y2 = by1
                cv2.rectangle(cam, (chip_x1, chip_y1), (chip_x2, chip_y2), color, -1)
                cv2.putText(cam, chip_label,
                            (chip_x1 + 5, chip_y2 - 4),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.65, (20, 20, 20), 2, cv2.LINE_AA)

            # ── Compose full canvas ────────────────────────────────────────
            canvas = np.full((WIN_H, WIN_W, 3), C_BG, dtype=np.uint8)
            canvas[:CAM_PX, :CAM_PX] = cam
            draw_panel(canvas, label, conf, roi_w, roi_h, fps)

            cv2.imshow(window, canvas)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            elif key == ord("b"):
                ser.write(b"b\n")
                ser.flush()
                print("Background recapture requested.")

    except KeyboardInterrupt:
        pass
    finally:
        print("Disabling view mode ...")
        ser.write(b"v\n")
        ser.flush()
        ser.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
