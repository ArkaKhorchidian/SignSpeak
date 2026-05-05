from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
import copy

# ── Palette ──────────────────────────────────────────────────────────────────
DARK_BG      = RGBColor(0x0D, 0x1B, 0x2A)   # deep navy
ACCENT_BLUE  = RGBColor(0x1B, 0x98, 0xE4)   # bright blue
ACCENT_TEAL  = RGBColor(0x25, 0xC4, 0xB0)   # teal
WHITE        = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT_GRAY   = RGBColor(0xCC, 0xD6, 0xE0)
MID_GRAY     = RGBColor(0x55, 0x6B, 0x82)
CARD_BG      = RGBColor(0x16, 0x2A, 0x40)   # slightly lighter than bg
WARN_ORANGE  = RGBColor(0xF4, 0x84, 0x23)
SUCCESS_GRN  = RGBColor(0x2E, 0xCC, 0x71)

SLIDE_W = Inches(13.33)
SLIDE_H = Inches(7.5)

prs = Presentation()
prs.slide_width  = SLIDE_W
prs.slide_height = SLIDE_H

BLANK = prs.slide_layouts[6]   # truly blank layout

# ── Low-level helpers ─────────────────────────────────────────────────────────

def add_rect(slide, l, t, w, h, fill_rgb, transparency=0):
    shape = slide.shapes.add_shape(1, l, t, w, h)
    shape.line.fill.background()
    shape.line.width = 0
    fill = shape.fill
    fill.solid()
    fill.fore_color.rgb = fill_rgb
    if transparency:
        fill.fore_color.transparency = transparency
    return shape

def add_text(slide, text, l, t, w, h,
             font_size=18, bold=False, color=WHITE,
             align=PP_ALIGN.LEFT, italic=False, wrap=True):
    txb = slide.shapes.add_textbox(l, t, w, h)
    txb.word_wrap = wrap
    tf  = txb.text_frame
    tf.word_wrap = wrap
    p   = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size   = Pt(font_size)
    run.font.bold   = bold
    run.font.color.rgb = color
    run.font.italic = italic
    return txb

def add_multiline(slide, lines, l, t, w, h,
                  font_size=16, color=WHITE, bold_first=False,
                  align=PP_ALIGN.LEFT, line_spacing=None):
    txb = slide.shapes.add_textbox(l, t, w, h)
    txb.word_wrap = True
    tf  = txb.text_frame
    tf.word_wrap = True
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if line_spacing:
            p.line_spacing = line_spacing
        run = p.add_run()
        run.text = line
        run.font.size  = Pt(font_size)
        run.font.color.rgb = color
        run.font.bold  = (bold_first and i == 0)
    return txb

def bg(slide, color=DARK_BG):
    add_rect(slide, 0, 0, SLIDE_W, SLIDE_H, color)

def accent_bar(slide, color=ACCENT_BLUE, height=Inches(0.06)):
    add_rect(slide, 0, 0, SLIDE_W, height, color)

def bottom_bar(slide, color=ACCENT_BLUE, height=Inches(0.06)):
    add_rect(slide, 0, SLIDE_H - height, SLIDE_W, height, color)

def slide_header(slide, title, subtitle=None):
    accent_bar(slide)
    bottom_bar(slide)
    add_text(slide, title,
             Inches(0.45), Inches(0.18), Inches(12), Inches(0.55),
             font_size=28, bold=True, color=WHITE)
    if subtitle:
        add_text(slide, subtitle,
                 Inches(0.45), Inches(0.7), Inches(12), Inches(0.35),
                 font_size=14, color=ACCENT_TEAL, italic=True)
    # thin separator line
    add_rect(slide, Inches(0.45), Inches(1.05),
             Inches(12.4), Inches(0.025), ACCENT_BLUE)

def card(slide, l, t, w, h, fill=CARD_BG, radius=False):
    return add_rect(slide, l, t, w, h, fill)

def bullet_card(slide, title, bullets, l, t, w, h,
                title_size=15, bullet_size=13,
                title_color=ACCENT_TEAL, bullet_color=LIGHT_GRAY,
                fill=CARD_BG, prefix="▸ "):
    card(slide, l, t, w, h, fill)
    add_text(slide, title,
             l + Inches(0.15), t + Inches(0.1), w - Inches(0.3), Inches(0.35),
             font_size=title_size, bold=True, color=title_color)
    lines = [f"{prefix}{b}" for b in bullets]
    add_multiline(slide, lines,
                  l + Inches(0.15), t + Inches(0.45),
                  w - Inches(0.3), h - Inches(0.55),
                  font_size=bullet_size, color=bullet_color)

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 1 — TITLE
# ═══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(BLANK)
bg(sl)

# gradient-ish decorative rectangles
add_rect(sl, 0, 0, Inches(4.5), SLIDE_H, RGBColor(0x10, 0x24, 0x38))
add_rect(sl, 0, 0, Inches(0.18), SLIDE_H, ACCENT_BLUE)
add_rect(sl, Inches(0.18), 0, Inches(0.06), SLIDE_H, ACCENT_TEAL)

# big title
add_text(sl, "SignSpeak",
         Inches(5), Inches(1.6), Inches(7.8), Inches(1.5),
         font_size=72, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

add_text(sl, "Sign Language Alphabet Interpreter",
         Inches(5), Inches(3.05), Inches(7.8), Inches(0.6),
         font_size=22, bold=False, color=ACCENT_TEAL, align=PP_ALIGN.CENTER)

add_rect(sl, Inches(5.5), Inches(3.7), Inches(6.8), Inches(0.04), ACCENT_BLUE)

add_text(sl, "Real-Time ASL Fingerspelling Recognition on ESP32S3",
         Inches(5), Inches(3.85), Inches(7.8), Inches(0.5),
         font_size=15, color=LIGHT_GRAY, align=PP_ALIGN.CENTER, italic=True)

add_text(sl, "Peter Sayegh  ·  Arka Khorchidian",
         Inches(5), Inches(5.0), Inches(7.8), Inches(0.4),
         font_size=16, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

add_text(sl, "Columbia University  ·  2026",
         Inches(5), Inches(5.42), Inches(7.8), Inches(0.35),
         font_size=13, color=MID_GRAY, align=PP_ALIGN.CENTER)

# left-side decorative labels
for i, label in enumerate(["Embedded AI", "BLE Streaming", "On-Device CNN", "29 Gesture Classes"]):
    add_text(sl, label,
             Inches(0.35), Inches(1.6 + i * 0.9), Inches(3.8), Inches(0.5),
             font_size=14, color=LIGHT_GRAY, align=PP_ALIGN.LEFT)
    add_rect(sl, Inches(0.35), Inches(1.58 + i * 0.9),
             Inches(0.04), Inches(0.32), ACCENT_TEAL)

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 2 — PROJECT OVERVIEW
# ═══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(BLANK)
bg(sl)
slide_header(sl, "Project Overview", "What is SignSpeak and why does it matter?")

# three-column cards
cols = [
    ("The Problem", [
        "Deaf & hard-of-hearing individuals rely on ASL for daily communication",
        "Existing translation tools require smartphones or cloud connectivity",
        "No affordable, offline, wearable solution existed for fingerspelling",
    ], ACCENT_BLUE),
    ("Our Solution", [
        "On-device CNN classifies 29 ASL handshapes in real time",
        "Runs entirely on a $10 ESP32S3 microcontroller",
        "No WiFi, no cloud — inference at the edge",
        "BLE streaming to companion Flutter app",
    ], ACCENT_TEAL),
    ("Key Outcomes", [
        "< 100 KB INT8 model footprint",
        "< 100 ms end-to-end latency per frame",
        "≥ 88% accuracy after device fine-tuning",
        "OLED display + BLE word streaming",
    ], WARN_ORANGE),
]

for i, (title, bullets, color) in enumerate(cols):
    x = Inches(0.35 + i * 4.3)
    card(sl, x, Inches(1.25), Inches(4.1), Inches(5.6))
    add_rect(sl, x, Inches(1.25), Inches(4.1), Inches(0.08), color)
    add_text(sl, title,
             x + Inches(0.15), Inches(1.38), Inches(3.8), Inches(0.45),
             font_size=17, bold=True, color=color)
    lines = [f"▸  {b}" for b in bullets]
    add_multiline(sl, lines,
                  x + Inches(0.15), Inches(1.88), Inches(3.8), Inches(4.7),
                  font_size=13, color=LIGHT_GRAY)

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 3 — SYSTEM ARCHITECTURE
# ═══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(BLANK)
bg(sl)
slide_header(sl, "System Architecture", "End-to-end pipeline from camera to companion app")

# pipeline boxes
pipeline = [
    ("OV2640\nCamera", "640×480\nYUV422\n15 fps", ACCENT_BLUE),
    ("Background\nSubtraction", "Reference-frame\ndiff → hand ROI", MID_GRAY),
    ("Preprocessing", "Bilinear downscale\n→ 96×96 grayscale", MID_GRAY),
    ("CNN Inference\n(TFLite Micro)", "INT8 model\n50 KB arena\n< 80 ms", ACCENT_TEAL),
    ("Temporal\nSmoother", "5-frame\nmajority vote", MID_GRAY),
    ("Output", "OLED display\n+ BLE notify", WARN_ORANGE),
]

box_w = Inches(1.9)
box_h = Inches(1.7)
gap   = Inches(0.22)
start_x = Inches(0.3)
box_y = Inches(1.55)

for i, (title, body, color) in enumerate(pipeline):
    x = start_x + i * (box_w + gap)
    add_rect(sl, x, box_y, box_w, box_h, CARD_BG)
    add_rect(sl, x, box_y, box_w, Inches(0.07), color)
    add_text(sl, title,
             x + Inches(0.1), box_y + Inches(0.12), box_w - Inches(0.2), Inches(0.55),
             font_size=13, bold=True, color=color, align=PP_ALIGN.CENTER)
    add_text(sl, body,
             x + Inches(0.08), box_y + Inches(0.72), box_w - Inches(0.16), Inches(0.88),
             font_size=11, color=LIGHT_GRAY, align=PP_ALIGN.CENTER)
    # arrow
    if i < len(pipeline) - 1:
        ax = x + box_w + Inches(0.04)
        add_text(sl, "→",
                 ax, box_y + Inches(0.62), Inches(0.16), Inches(0.45),
                 font_size=18, bold=True, color=ACCENT_BLUE, align=PP_ALIGN.CENTER)

# hardware block below
hw_y = Inches(3.55)
add_rect(sl, Inches(0.3), hw_y, Inches(12.7), Inches(0.04), ACCENT_BLUE)
add_text(sl, "Hardware Platform",
         Inches(0.3), hw_y + Inches(0.12), Inches(4), Inches(0.35),
         font_size=13, bold=True, color=ACCENT_BLUE)

hw_items = [
    ("MCU", "Seeed Studio XIAO ESP32S3 Sense\n240 MHz dual-core · 8 MB PSRAM"),
    ("Display", "SSD1306 OLED 128×64\nI2C @ 0x3C"),
    ("IMU", "MPU6050 — wake-on-motion\nlight-sleep gate"),
    ("Wireless", "NimBLE GATT server\nUTF-8 character streaming"),
    ("Companion", "Flutter app (iOS/Android)\nflutter_reactive_ble"),
]

for i, (label, body) in enumerate(hw_items):
    x = Inches(0.3 + i * 2.6)
    add_rect(sl, x, hw_y + Inches(0.52), Inches(2.45), Inches(2.7), CARD_BG)
    add_text(sl, label,
             x + Inches(0.12), hw_y + Inches(0.62), Inches(2.2), Inches(0.35),
             font_size=12, bold=True, color=ACCENT_TEAL)
    add_text(sl, body,
             x + Inches(0.12), hw_y + Inches(1.0), Inches(2.2), Inches(2.0),
             font_size=11, color=LIGHT_GRAY)

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 4 — ASL CLASSES
# ═══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(BLANK)
bg(sl)
slide_header(sl, "ASL Gesture Classes", "29 targets: A–Z plus SPACE, DELETE, and NOTHING")

# letter grid
letters = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
special = [("SPACE", ACCENT_TEAL), ("DELETE", WARN_ORANGE), ("NOTHING", MID_GRAY)]
excluded = {"J", "Z"}

cell_w = Inches(0.62)
cell_h = Inches(0.62)
cols_n = 13
rows_n = 2
start_x = Inches(0.35)
start_y = Inches(1.35)

for idx, letter in enumerate(letters):
    row = idx // cols_n
    col = idx % cols_n
    x = start_x + col * (cell_w + Inches(0.05))
    y = start_y + row * (cell_h + Inches(0.1))
    color = WARN_ORANGE if letter in excluded else CARD_BG
    add_rect(sl, x, y, cell_w, cell_h, color)
    add_text(sl, letter,
             x, y + Inches(0.08), cell_w, cell_h - Inches(0.08),
             font_size=22, bold=True,
             color=MID_GRAY if letter in excluded else WHITE,
             align=PP_ALIGN.CENTER)
    if letter in excluded:
        add_text(sl, "motion",
                 x, y + Inches(0.38), cell_w, Inches(0.22),
                 font_size=8, color=MID_GRAY, align=PP_ALIGN.CENTER, italic=True)

# special class pills
sp_y = Inches(3.12)
for i, (label, color) in enumerate(special):
    x = Inches(0.35 + i * 2.4)
    add_rect(sl, x, sp_y, Inches(2.1), Inches(0.55), color)
    add_text(sl, label,
             x, sp_y + Inches(0.08), Inches(2.1), Inches(0.42),
             font_size=16, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

# explanation cards
card_y = Inches(3.9)
explanations = [
    ("Why SPACE?", "Commits the current letter buffer as a word and transmits over BLE", ACCENT_TEAL),
    ("Why DELETE?", "Removes the last appended character — enables error correction without resetting", WARN_ORANGE),
    ("Why NOTHING?", "Acts as an idle gate — prevents the model hallucinating letters when no hand is present", SUCCESS_GRN),
    ("J & Z Excluded", "Both require dynamic motion rather than a static pose; a single-frame CNN cannot classify them reliably", MID_GRAY),
]

for i, (title, body, color) in enumerate(explanations):
    x = Inches(0.35 + i * 3.25)
    add_rect(sl, x, card_y, Inches(3.1), Inches(2.9), CARD_BG)
    add_rect(sl, x, card_y, Inches(3.1), Inches(0.06), color)
    add_text(sl, title,
             x + Inches(0.12), card_y + Inches(0.12), Inches(2.86), Inches(0.38),
             font_size=13, bold=True, color=color)
    add_text(sl, body,
             x + Inches(0.12), card_y + Inches(0.54), Inches(2.86), Inches(2.2),
             font_size=12, color=LIGHT_GRAY)

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 5 — DATASET
# ═══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(BLANK)
bg(sl)
slide_header(sl, "Training Dataset", "Kaggle baseline + custom OV2640 fine-tuning data")

# left: kaggle card
add_rect(sl, Inches(0.35), Inches(1.25), Inches(6.1), Inches(5.7), CARD_BG)
add_rect(sl, Inches(0.35), Inches(1.25), Inches(6.1), Inches(0.07), ACCENT_BLUE)
add_text(sl, "Kaggle ASL Alphabet Dataset",
         Inches(0.5), Inches(1.35), Inches(5.8), Inches(0.45),
         font_size=17, bold=True, color=ACCENT_BLUE)

kaggle_stats = [
    ("87,000", "total images"),
    ("29", "gesture classes"),
    ("200×200 px", "original resolution → resized to 96×96 grayscale"),
    ("80/10/10", "train / val / test split (stratified)"),
]
for i, (val, label) in enumerate(kaggle_stats):
    sy = Inches(1.9 + i * 0.72)
    add_text(sl, val,
             Inches(0.5), sy, Inches(1.8), Inches(0.5),
             font_size=26, bold=True, color=ACCENT_TEAL)
    add_text(sl, label,
             Inches(2.35), sy + Inches(0.08), Inches(3.9), Inches(0.42),
             font_size=13, color=LIGHT_GRAY)

add_text(sl, "Augmentation applied during training:",
         Inches(0.5), Inches(4.75), Inches(5.8), Inches(0.35),
         font_size=13, bold=True, color=WHITE)
aug_items = [
    "Random rotation ±15°",
    "Brightness/contrast jitter ±20%",
    "Gaussian noise σ = 0.01–0.03",
    "Random crop + resize (80–100%)",
    "Perspective warp ±10%",
    "NO horizontal flip  —  ASL is chirally distinct",
]
add_multiline(sl, ["▸ " + a for a in aug_items],
              Inches(0.5), Inches(5.15), Inches(5.7), Inches(1.6),
              font_size=12, color=LIGHT_GRAY)

# right: two sub-cards
# rejected dataset
add_rect(sl, Inches(6.75), Inches(1.25), Inches(6.2), Inches(2.55), CARD_BG)
add_rect(sl, Inches(6.75), Inches(1.25), Inches(6.2), Inches(0.07), WARN_ORANGE)
add_text(sl, "Rejected: Skeleton-Overlay Dataset",
         Inches(6.9), Inches(1.35), Inches(5.9), Inches(0.45),
         font_size=15, bold=True, color=WARN_ORANGE)
add_text(sl,
         "A second publicly available dataset included colorful finger-tracking skeleton "
         "overlays burned into every image. A CNN trained on this data would learn to "
         "classify the annotations — not the actual hand. Immediately ruled out.",
         Inches(6.9), Inches(1.85), Inches(5.9), Inches(1.75),
         font_size=12, color=LIGHT_GRAY)

# fine-tuning card
add_rect(sl, Inches(6.75), Inches(4.05), Inches(6.2), Inches(2.9), CARD_BG)
add_rect(sl, Inches(6.75), Inches(4.05), Inches(6.2), Inches(0.07), SUCCESS_GRN)
add_text(sl, "Custom OV2640 Fine-Tuning Images",
         Inches(6.9), Inches(4.15), Inches(5.9), Inches(0.45),
         font_size=15, bold=True, color=SUCCESS_GRN)
ft_bullets = [
    "~3,000 images captured directly from the ESP32 camera",
    "Covers all 29 classes at 96×96 grayscale — matching inference resolution",
    "Closes the domain gap: studio lighting vs. real-world OV2640 noise",
    "Freeze Blocks 1–3, fine-tune Block 4 + classifier for 20 epochs (lr = 1e-4)",
    "Meaningful accuracy improvement on real hardware post fine-tuning",
]
add_multiline(sl, ["▸ " + b for b in ft_bullets],
              Inches(6.9), Inches(4.65), Inches(5.9), Inches(2.1),
              font_size=12, color=LIGHT_GRAY)

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 6 — MODEL ARCHITECTURE
# ═══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(BLANK)
bg(sl)
slide_header(sl, "Model Architecture", "Lightweight CNN with depthwise-separable convolutions")

# architecture diagram (text-based)
layers = [
    ("Input",           "1 × 96 × 96",    "Grayscale image",                ACCENT_BLUE),
    ("Block 1",         "16 × 48 × 48",   "Conv2d 3×3 stride=2 → BN → ReLU6", MID_GRAY),
    ("Block 2",         "32 × 24 × 24",   "DepthwiseSep(16→32) stride=2",   MID_GRAY),
    ("Block 3",         "64 × 12 × 12",   "DepthwiseSep(32→64) stride=2",   MID_GRAY),
    ("Block 4",         "128 × 6 × 6",    "DepthwiseSep(64→128) stride=2",  MID_GRAY),
    ("GAP + Dropout",   "128",             "Global Avg Pool · Dropout(0.2)", ACCENT_TEAL),
    ("Output",          "29",              "Linear(128 → 29) classes",       WARN_ORANGE),
]

lw = Inches(1.55)
lh = Inches(0.72)
lx = Inches(0.35)
ly = Inches(1.3)
gap_l = Inches(0.14)

for i, (name, shape, desc, color) in enumerate(layers):
    x = lx + i * (lw + gap_l)
    add_rect(sl, x, ly, lw, lh, CARD_BG)
    add_rect(sl, x, ly, lw, Inches(0.055), color)
    add_text(sl, name,
             x + Inches(0.08), ly + Inches(0.07), lw - Inches(0.16), Inches(0.28),
             font_size=12, bold=True, color=color, align=PP_ALIGN.CENTER)
    add_text(sl, shape,
             x + Inches(0.05), ly + Inches(0.34), lw - Inches(0.1), Inches(0.22),
             font_size=11, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    if i < len(layers) - 1:
        arr_x = x + lw + Inches(0.01)
        add_text(sl, "→",
                 arr_x, ly + Inches(0.2), Inches(0.12), Inches(0.3),
                 font_size=14, color=ACCENT_BLUE, bold=True, align=PP_ALIGN.CENTER)

# descriptions below
for i, (name, shape, desc, color) in enumerate(layers):
    x = lx + i * (lw + gap_l)
    add_text(sl, desc,
             x, ly + lh + Inches(0.12), lw, Inches(0.6),
             font_size=9.5, color=MID_GRAY, align=PP_ALIGN.CENTER)

# DepthwiseSeparable detail box
ds_y = Inches(2.9)
add_rect(sl, Inches(0.35), ds_y, Inches(5.8), Inches(2.3), CARD_BG)
add_rect(sl, Inches(0.35), ds_y, Inches(5.8), Inches(0.06), ACCENT_TEAL)
add_text(sl, "DepthwiseSeparable Block Detail",
         Inches(0.5), ds_y + Inches(0.1), Inches(5.5), Inches(0.38),
         font_size=14, bold=True, color=ACCENT_TEAL)
ds_lines = [
    "1.  DepthwiseConv2d(C_in, C_in, 3×3, stride, pad=1, groups=C_in)",
    "      → BatchNorm → ReLU6",
    "2.  PointwiseConv2d(C_in, C_out, 1×1)",
    "      → BatchNorm → ReLU6",
    "",
    "Reduces FLOPs by ~8–9× vs. standard Conv2d at same channel count",
]
add_multiline(sl, ds_lines,
              Inches(0.5), ds_y + Inches(0.55), Inches(5.5), Inches(1.65),
              font_size=12, color=LIGHT_GRAY)

# target metrics box
tm_y = Inches(2.9)
add_rect(sl, Inches(6.5), tm_y, Inches(6.5), Inches(2.3), CARD_BG)
add_rect(sl, Inches(6.5), tm_y, Inches(6.5), Inches(0.06), WARN_ORANGE)
add_text(sl, "Target Metrics",
         Inches(6.65), tm_y + Inches(0.1), Inches(6.2), Inches(0.38),
         font_size=14, bold=True, color=WARN_ORANGE)
metrics = [
    ("< 200 K",  "parameters (FP32)"),
    ("< 100 KB", "INT8 model binary size"),
    ("≥ 92 %",   "FP32 validation accuracy"),
    ("≥ 88 %",   "INT8 validation accuracy"),
    ("< 80 ms",  "inference latency on ESP32S3"),
]
for i, (val, label) in enumerate(metrics):
    my = tm_y + Inches(0.55 + i * 0.34)
    add_text(sl, val,
             Inches(6.65), my, Inches(1.5), Inches(0.32),
             font_size=13, bold=True, color=ACCENT_TEAL)
    add_text(sl, label,
             Inches(8.2), my + Inches(0.02), Inches(4.6), Inches(0.3),
             font_size=12, color=LIGHT_GRAY)

# activation note
add_text(sl, "ReLU6 chosen over ReLU: clamps activations to [0,6], which preserves INT8 quantization quality by bounding the dynamic range.",
         Inches(0.35), Inches(5.35), Inches(12.6), Inches(0.45),
         font_size=11, color=MID_GRAY, italic=True)

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 7 — TRAINING PIPELINE
# ═══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(BLANK)
bg(sl)
slide_header(sl, "Training Pipeline", "PyTorch end-to-end: data → checkpoint → evaluation")

# two columns
left_w  = Inches(6.2)
right_w = Inches(6.2)
col_y   = Inches(1.3)
col_h   = Inches(5.75)

# left: hyperparameters
add_rect(sl, Inches(0.35), col_y, left_w, col_h, CARD_BG)
add_rect(sl, Inches(0.35), col_y, left_w, Inches(0.06), ACCENT_BLUE)
add_text(sl, "Hyperparameters  (config.yaml)",
         Inches(0.5), col_y + Inches(0.1), Inches(5.9), Inches(0.38),
         font_size=15, bold=True, color=ACCENT_BLUE)

hp_rows = [
    ("Epochs",            "50  (early stop patience = 10)"),
    ("Batch size",        "64"),
    ("Optimizer",         "Adam"),
    ("Learning rate",     "0.001 with Cosine Annealing"),
    ("Weight decay",      "1e-4"),
    ("Dropout",           "0.2 (before classifier head)"),
    ("Input size",        "96 × 96 grayscale"),
    ("Classes",           "29"),
]
for i, (param, val) in enumerate(hp_rows):
    ry = col_y + Inches(0.6 + i * 0.58)
    add_rect(sl, Inches(0.5), ry, Inches(2.1), Inches(0.42), RGBColor(0x0D, 0x1B, 0x2A))
    add_text(sl, param,
             Inches(0.55), ry + Inches(0.06), Inches(2.0), Inches(0.32),
             font_size=11, bold=True, color=ACCENT_TEAL)
    add_text(sl, val,
             Inches(2.72), ry + Inches(0.06), Inches(3.6), Inches(0.32),
             font_size=12, color=LIGHT_GRAY)

# right: training loop steps
add_rect(sl, Inches(6.78), col_y, right_w, col_h, CARD_BG)
add_rect(sl, Inches(6.78), col_y, right_w, Inches(0.06), ACCENT_TEAL)
add_text(sl, "Training Loop & Outputs",
         Inches(6.93), col_y + Inches(0.1), Inches(5.9), Inches(0.38),
         font_size=15, bold=True, color=ACCENT_TEAL)

loop_steps = [
    ("Checkpoint", "Save best model by validation accuracy"),
    ("Logging", "Per-epoch train/val loss + accuracy → CSV + matplotlib plots"),
    ("Confusion Matrix", "Generated on test set after training completes"),
    ("Per-class Metrics", "Precision, Recall, F1-score for all 29 classes"),
    ("GPU Memory", "Peak usage tracked and reported"),
    ("Backup Arch", "mobilenet_tiny.py (width ×0.25) if CNN fails to reach 88% INT8"),
]
for i, (label, desc) in enumerate(loop_steps):
    ry = col_y + Inches(0.6 + i * 0.83)
    add_rect(sl, Inches(6.93), ry, Inches(0.04), Inches(0.46), ACCENT_TEAL)
    add_text(sl, label,
             Inches(7.08), ry, Inches(5.55), Inches(0.3),
             font_size=12, bold=True, color=WHITE)
    add_text(sl, desc,
             Inches(7.08), ry + Inches(0.29), Inches(5.55), Inches(0.35),
             font_size=11, color=LIGHT_GRAY)

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 8 — MODEL COMPRESSION
# ═══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(BLANK)
bg(sl)
slide_header(sl, "Model Compression Comparison", "PTQ vs. Quantization-Aware Training vs. Structured Pruning")

add_text(sl,
         "A key project deliverable: all three compression strategies applied to the same trained base model and compared on accuracy, size, and latency.",
         Inches(0.35), Inches(1.08), Inches(12.6), Inches(0.38),
         font_size=13, color=LIGHT_GRAY, italic=True)

methods = [
    (
        "Post-Training\nQuantization (PTQ)",
        ACCENT_BLUE,
        [
            "Export PyTorch → ONNX → TFLite",
            "INT8 via representative calibration set (1,000 training images)",
            "No retraining required",
            "Fastest to run, slight accuracy drop",
            "Size: typically 4× smaller than FP32",
        ],
        "Simplest path to deployment. Best when retraining budget is zero."
    ),
    (
        "Quantization-Aware\nTraining (QAT)",
        ACCENT_TEAL,
        [
            "Insert fake-quantization nodes into PyTorch model",
            "Fine-tune 10 epochs with quantization simulation",
            "Export QAT model to TFLite INT8",
            "Better accuracy than PTQ — model learns to tolerate rounding",
            "Preferred method for production deployment",
        ],
        "Best accuracy at INT8. Recommended when a few extra training epochs are feasible."
    ),
    (
        "Structured\nPruning",
        WARN_ORANGE,
        [
            "L1-norm channel pruning at 30%, 50%, 70% sparsity",
            "Fine-tune pruned model 10 epochs after each level",
            "Export each variant to TFLite INT8",
            "70% sparsity reduces size dramatically but accuracy degrades",
            "30% sparsity sweet spot: minor accuracy loss, good size reduction",
        ],
        "Useful for extreme size constraints. Combine with QAT for best results."
    ),
]

for i, (title, color, bullets, note) in enumerate(methods):
    x = Inches(0.35 + i * 4.35)
    cw = Inches(4.15)
    add_rect(sl, x, Inches(1.55), cw, Inches(4.85), CARD_BG)
    add_rect(sl, x, Inches(1.55), cw, Inches(0.07), color)
    add_text(sl, title,
             x + Inches(0.15), Inches(1.65), cw - Inches(0.3), Inches(0.55),
             font_size=15, bold=True, color=color, align=PP_ALIGN.CENTER)
    add_multiline(sl, ["▸ " + b for b in bullets],
                  x + Inches(0.15), Inches(2.28), cw - Inches(0.3), Inches(2.9),
                  font_size=12, color=LIGHT_GRAY)
    # note at bottom
    add_rect(sl, x + Inches(0.1), Inches(5.25), cw - Inches(0.2), Inches(0.9),
             RGBColor(0x0D, 0x1B, 0x2A))
    add_text(sl, note,
             x + Inches(0.2), Inches(5.3), cw - Inches(0.4), Inches(0.82),
             font_size=10.5, color=color, italic=True)

# comparison table header
tbl_y = Inches(6.3)
add_text(sl, "Output: compression/compare.py generates a Markdown table + bar chart — Method · Sparsity · Test Accuracy (%) · Model Size (KB) · Est. Inference (ms)",
         Inches(0.35), tbl_y, Inches(12.6), Inches(0.45),
         font_size=11, color=MID_GRAY, italic=True, align=PP_ALIGN.CENTER)

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 9 — EXPORT PIPELINE
# ═══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(BLANK)
bg(sl)
slide_header(sl, "Export Pipeline", "PyTorch checkpoint → firmware-ready C header in three steps")

steps = [
    ("Step 1", "to_onnx.py", ACCENT_BLUE,
     "PyTorch → ONNX",
     [
         "Load best.pth checkpoint",
         "torch.onnx.export() with opset 13",
         "Verify ONNX graph with onnxruntime",
         "Output: exports/signspeak.onnx",
     ]),
    ("Step 2", "to_tflite.py", ACCENT_TEAL,
     "ONNX → TFLite INT8",
     [
         "Load ONNX via tf.lite.TFLiteConverter",
         "Set optimizations = [DEFAULT]",
         "Representative dataset: 1,000 calibration images",
         "Input/output types both INT8",
         "Verify output tensor shape: (1, 29)",
         "Print final model size in KB",
     ]),
    ("Step 3", "to_c_header.py", WARN_ORANGE,
     "TFLite → C Array Header",
     [
         "Read .tflite binary",
         "xxd-style hex dump into C array",
         "PROGMEM attribute for flash storage",
         "Include model_data_len constant",
         "Embed metadata: date, checkpoint, accuracy",
         "Output: firmware/src/model_data.h",
     ]),
]

for i, (step, script, color, subtitle, bullets) in enumerate(steps):
    x = Inches(0.35 + i * 4.35)
    cw = Inches(4.12)
    ch = Inches(5.65)
    add_rect(sl, x, Inches(1.28), cw, ch, CARD_BG)
    add_rect(sl, x, Inches(1.28), cw, Inches(0.07), color)

    add_text(sl, step,
             x + Inches(0.15), Inches(1.38), cw - Inches(0.3), Inches(0.32),
             font_size=12, color=color, bold=True)
    add_text(sl, script,
             x + Inches(0.15), Inches(1.68), cw - Inches(0.3), Inches(0.38),
             font_size=17, bold=True, color=WHITE)
    add_text(sl, subtitle,
             x + Inches(0.15), Inches(2.06), cw - Inches(0.3), Inches(0.32),
             font_size=12, color=LIGHT_GRAY, italic=True)
    add_rect(sl, x + Inches(0.15), Inches(2.42),
             cw - Inches(0.3), Inches(0.03), color)
    add_multiline(sl, ["▸ " + b for b in bullets],
                  x + Inches(0.15), Inches(2.52), cw - Inches(0.3), Inches(4.0),
                  font_size=12, color=LIGHT_GRAY)

    # arrow between steps
    if i < 2:
        ax = x + cw + Inches(0.04)
        add_text(sl, "→",
                 ax, Inches(3.8), Inches(0.28), Inches(0.45),
                 font_size=24, bold=True, color=ACCENT_BLUE, align=PP_ALIGN.CENTER)

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 10 — FIRMWARE ARCHITECTURE
# ═══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(BLANK)
bg(sl)
slide_header(sl, "Firmware Architecture", "C++/PlatformIO on Seeed XIAO ESP32S3 Sense")

modules = [
    ("camera.h/cpp",        ACCENT_BLUE,
     ["OV2640 640×480 YUV422 @ 15 fps", "camera_init() · camera_capture() · camera_release()", "esp_camera library (ESP32 Arduino core)"]),
    ("preprocessing.h/cpp", ACCENT_TEAL,
     ["Bilinear downscale 640×480 → 96×96", "Grayscale conversion (Y channel from YUV)", "Background subtraction: abs-diff → binary threshold (25/255)", "Flood-fill bounding box → crop → resize → output"]),
    ("model.h/cpp",         WARN_ORANGE,
     ["TFLite Micro interpreter", "50 KB tensor arena in PSRAM (ps_malloc)", "Quantize input: int8 = (pixel/scale) + zero_point", "Argmax over 29 outputs + confidence score"]),
    ("smoothing.h/cpp",     SUCCESS_GRN,
     ["Circular buffer of last 5 predictions", "Return mode (most frequent)", "Tie → most recent prediction wins"]),
    ("display.h/cpp",       RGBColor(0xAA, 0x88, 0xFF),
     ["SSD1306 128×64 via I2C (0x3C)", "Top half: letter 32px + confidence %", "Bottom half: word buffer 12px (scrolls > 21 chars)"]),
    ("ble_comm.h/cpp",      RGBColor(0xFF, 0x66, 0x99),
     ["NimBLE GATT server (lighter than Bluedroid)", "Custom service + notify characteristic", "ble_send_char() · ble_send_word() · ble_is_connected()"]),
]

mod_w = Inches(4.1)
mod_h = Inches(2.35)
for i, (name, color, bullets) in enumerate(modules):
    col = i % 3
    row = i // 3
    x = Inches(0.35 + col * 4.35)
    y = Inches(1.28 + row * 2.55)
    add_rect(sl, x, y, mod_w, mod_h, CARD_BG)
    add_rect(sl, x, y, mod_w, Inches(0.06), color)
    add_text(sl, name,
             x + Inches(0.12), y + Inches(0.1), mod_w - Inches(0.24), Inches(0.35),
             font_size=13, bold=True, color=color)
    add_multiline(sl, ["▸ " + b for b in bullets],
                  x + Inches(0.12), y + Inches(0.48), mod_w - Inches(0.24), mod_h - Inches(0.6),
                  font_size=11, color=LIGHT_GRAY)

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 11 — MAIN LOOP FLOW
# ═══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(BLANK)
bg(sl)
slide_header(sl, "Main Loop Logic", "firmware/src/main.cpp — setup() and loop() walkthrough")

# setup column
sx = Inches(0.35)
sw = Inches(5.8)
add_rect(sl, sx, Inches(1.28), sw, Inches(5.65), CARD_BG)
add_rect(sl, sx, Inches(1.28), sw, Inches(0.06), ACCENT_BLUE)
add_text(sl, "setup()",
         sx + Inches(0.15), Inches(1.37), sw - Inches(0.3), Inches(0.38),
         font_size=15, bold=True, color=ACCENT_BLUE)
setup_steps = [
    "Serial 115200 baud for debug output",
    "I2C bus → OLED + IMU",
    "SSD1306 OLED splash: 'SignSpeak'",
    "MPU6050 → wake-on-motion @ 2g threshold",
    "OV2640 camera: 640×480 YUV422 @ 15 fps",
    "Capture background reference frame",
    "TFLite Micro: load model, allocate 50 KB arena (PSRAM)",
    "NimBLE GATT server: service + notify char",
    "OLED: show 'Ready'",
]
add_multiline(sl, [f"{i+1}.  {s}" for i, s in enumerate(setup_steps)],
              sx + Inches(0.15), Inches(1.8), sw - Inches(0.3), Inches(4.9),
              font_size=11.5, color=LIGHT_GRAY)

# loop column
lx2 = Inches(6.5)
lw2 = Inches(6.5)
add_rect(sl, lx2, Inches(1.28), lw2, Inches(5.65), CARD_BG)
add_rect(sl, lx2, Inches(1.28), lw2, Inches(0.06), ACCENT_TEAL)
add_text(sl, "loop()",
         lx2 + Inches(0.15), Inches(1.37), lw2 - Inches(0.3), Inches(0.38),
         font_size=15, bold=True, color=ACCENT_TEAL)
loop_steps_main = [
    "Check IMU flag → if idle > 2 s + 30× NOTHING → light sleep",
    "Capture 640×480 YUV422 frame",
    "Downscale to 96×96 grayscale",
    "Background subtraction → hand ROI bounding box",
    "If foreground < 500 px → classify as NOTHING, skip inference",
    "Quantize ROI → copy to input tensor",
    "TFLite Micro invoke() → argmax + confidence",
    "5-frame majority vote smoother",
    "On prediction change:",
    "   NOTHING → idle   DELETE → remove last char",
    "   SPACE → commit word, BLE send   A-Z → append",
    "Update OLED: letter (32px) + word buffer (12px)",
    "BLE notify connected client",
    "Serial debug: prediction · confidence · latency_ms",
]
add_multiline(sl, [f"{i+1}.  {s}" if not s.startswith(" ") else s
                   for i, s in enumerate(loop_steps_main)],
              lx2 + Inches(0.15), Inches(1.8), lw2 - Inches(0.3), Inches(4.9),
              font_size=11, color=LIGHT_GRAY)

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 12 — FLUTTER APP
# ═══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(BLANK)
bg(sl)
slide_header(sl, "Flutter BLE Companion App", "Single codebase iOS + Android · flutter_reactive_ble")

# three screen cards
screens = [
    ("Scan Screen", ACCENT_BLUE, [
        "Scan for BLE devices advertising SignSpeak service UUID",
        "Filter list to matching devices only",
        "Tap device to connect",
        "Reconnects automatically on drop",
    ]),
    ("Display Screen", ACCENT_TEAL, [
        "Current word buffer — large font (32–48 pt), centered",
        "Word history — scrollable list, most recent at top",
        "Incoming char: A-Z → append, SPACE → commit, DELETE → backspace",
        "Live update via StreamController from BLE notifications",
    ]),
    ("Settings Screen", WARN_ORANGE, [
        "Font size slider",
        "Clear word history button",
        "Disconnect button",
        "BLE connection status indicator",
    ]),
]

for i, (title, color, bullets) in enumerate(screens):
    x = Inches(0.35 + i * 4.35)
    cw = Inches(4.1)
    add_rect(sl, x, Inches(1.28), cw, Inches(3.6), CARD_BG)
    add_rect(sl, x, Inches(1.28), cw, Inches(0.06), color)
    add_text(sl, title,
             x + Inches(0.15), Inches(1.37), cw - Inches(0.3), Inches(0.38),
             font_size=15, bold=True, color=color)
    add_multiline(sl, ["▸ " + b for b in bullets],
                  x + Inches(0.15), Inches(1.82), cw - Inches(0.3), Inches(2.9),
                  font_size=12, color=LIGHT_GRAY)

# BLE protocol box
bp_y = Inches(5.05)
add_rect(sl, Inches(0.35), bp_y, Inches(12.6), Inches(2.2), CARD_BG)
add_rect(sl, Inches(0.35), bp_y, Inches(12.6), Inches(0.06), MID_GRAY)
add_text(sl, "BLE Protocol Details",
         Inches(0.5), bp_y + Inches(0.1), Inches(4), Inches(0.38),
         font_size=14, bold=True, color=WHITE)

ble_details = [
    ("Stack", "NimBLE (lighter RAM footprint than Bluedroid; preferred for ESP32S3)"),
    ("Service UUID", "4fafc201-1fb5-459e-8fcc-c5c9c331914b"),
    ("Characteristic", "UTF-8 text, NOTIFY property"),
    ("MTU", "20 bytes default — sufficient for single UTF-8 characters; larger MTU negotiable for word streaming"),
    ("Dependencies", "flutter_reactive_ble ^5.3.1 · provider ^6.1.1 · permission_handler ^11.3.0"),
]
for i, (label, val) in enumerate(ble_details):
    dy = bp_y + Inches(0.55 + i * 0.3)
    add_text(sl, label + ":",
             Inches(0.5), dy, Inches(1.8), Inches(0.28),
             font_size=11, bold=True, color=ACCENT_TEAL)
    add_text(sl, val,
             Inches(2.38), dy, Inches(10.3), Inches(0.28),
             font_size=11, color=LIGHT_GRAY)

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 13 — DESIGN DECISIONS
# ═══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(BLANK)
bg(sl)
slide_header(sl, "Key Design Decisions", "Rationale behind the choices that shaped the system")

decisions = [
    ("PyTorch for Training",
     "Full control for compression ablations. PTQ/QAT/pruning comparison requires the flexibility that PyTorch's native quantization APIs provide over higher-level frameworks.",
     ACCENT_BLUE),
    ("Background Subtraction over Learned Detection",
     "A reference-frame diff is lighting/skin-tone agnostic and costs near-zero compute — freeing the entire inference budget for the classifier. A YOLO-style detector would consume 30–50 ms alone.",
     ACCENT_TEAL),
    ("No Horizontal Flip Augmentation",
     "ASL letters are chirally distinct. Many letters (e.g. E vs. mirror-E) change identity when flipped. Adding flip augmentation actively hurts classification accuracy.",
     WARN_ORANGE),
    ("NOTHING Class as Idle Gate",
     "Without a dedicated NOTHING class the model assigns some letter to every frame, hallucinating output when no hand is present. NOTHING suppresses false positives with zero extra logic.",
     SUCCESS_GRN),
    ("5-Frame Majority Vote",
     "Suppresses single-frame mis-classifications without adding perceptible latency. Simpler and cheaper than a learned temporal model (LSTM/Transformer) which would need sequence data.",
     RGBColor(0xAA, 0x88, 0xFF)),
    ("PyTorch → ONNX → TFLite INT8 Export Path",
     "A well-documented, scriptable, reproducible pipeline. Avoids fragile framework-specific converters. Full INT8 quantization with a calibration dataset is the industry-standard path.",
     RGBColor(0xFF, 0x66, 0x99)),
    ("PSRAM for Tensor Arena",
     "50 KB tensor arena in the 8 MB PSRAM leaves the 320 KB SRAM for the camera DMA buffers and stack. Allocating in SRAM would cause OOM at runtime.",
     ACCENT_BLUE),
    ("NimBLE over Bluedroid",
     "NimBLE has a significantly smaller RAM footprint (~20 KB vs ~60 KB for Bluedroid), leaving more SRAM available for the camera pipeline on the XIAO ESP32S3.",
     ACCENT_TEAL),
]

cell_w = Inches(6.1)
cell_h = Inches(1.5)
for i, (title, body, color) in enumerate(decisions):
    col = i % 2
    row = i // 2
    x = Inches(0.35 + col * 6.5)
    y = Inches(1.28 + row * 1.6)
    add_rect(sl, x, y, cell_w, cell_h, CARD_BG)
    add_rect(sl, x, y, Inches(0.05), cell_h, color)
    add_text(sl, title,
             x + Inches(0.2), y + Inches(0.1), cell_w - Inches(0.3), Inches(0.35),
             font_size=13, bold=True, color=color)
    add_text(sl, body,
             x + Inches(0.2), y + Inches(0.45), cell_w - Inches(0.3), Inches(0.95),
             font_size=11, color=LIGHT_GRAY)

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 14 — CHALLENGES & SOLUTIONS
# ═══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(BLANK)
bg(sl)
slide_header(sl, "Challenges & Solutions", "What went wrong, and how we fixed it")

challenges = [
    (
        "Domain Gap:\nKaggle vs. OV2640",
        WARN_ORANGE,
        "Studio-lit Kaggle images look nothing like OV2640 output: different depth, noise profile, exposure, and colour temperature. Initial fine-tuning on Kaggle alone gave poor real-world results.",
        "Captured ~3,000 images directly from the ESP32 camera at 96×96 grayscale across all 29 classes. Fine-tuned Block 4 + classifier head for 20 epochs at lr=1e-4. Accuracy on real hardware improved significantly.",
    ),
    (
        "Background Subtraction\nSensitivity",
        ACCENT_BLUE,
        "A fixed binary threshold (25/255) for background subtraction breaks under changing lighting: shadows from overhead lights or sudden natural light changes would cause the hand ROI to vanish or fill the entire frame.",
        "Added a hardware button and boot-time prompt to recapture the reference frame at any time. Also evaluated adaptive thresholding as a fallback — configurable in config.h via BG_THRESHOLD.",
    ),
    (
        "Memory Budget:\nSRAM vs. PSRAM",
        ACCENT_TEAL,
        "Early firmware builds allocated the 50 KB TFLite tensor arena in SRAM. Combined with camera DMA buffers and the display driver, this caused heap allocation failures and reboots.",
        "Moved tensor arena and all preprocessing buffers to PSRAM via ps_malloc(). Camera framebuffers stay in DMA-capable SRAM. OLED driver uses I2C DMA. No further OOM crashes.",
    ),
    (
        "Skeleton-Overlay\nDataset",
        WARN_ORANGE,
        "A second publicly available ASL dataset had colorful finger-tracking skeleton overlays burned into the images. Training on it caused the CNN to learn annotation features, not hand geometry.",
        "Immediately ruled out during exploratory data analysis. Stuck exclusively with the clean Kaggle dataset for pretraining and our own OV2640-captured images for fine-tuning.",
    ),
    (
        "Horizontal Flip\nAugmentation Bug",
        SUCCESS_GRN,
        "An early augmentation pipeline included random horizontal flipping to 'increase diversity.' This silently hurt accuracy because ASL letters are chirally distinct — many pairs change identity when mirrored.",
        "Removed all horizontal flips from the augmentation pipeline. Documented this constraint in config.yaml and CLAUDE.md to prevent accidental reintroduction.",
    ),
    (
        "J & Z Classification",
        RGBColor(0xAA, 0x88, 0xFF),
        "J and Z require hand motion to distinguish them — J traces a hook, Z a zigzag. A single-frame CNN cannot classify these from a still image and will produce random or biased outputs.",
        "Excluded J and Z from the class set. The model operates on 24 static letters + SPACE + DELETE + NOTHING = 29 classes. Users are informed of this constraint in the UI.",
    ),
]

cw = Inches(4.1)
ch = Inches(2.55)
for i, (title, color, problem, solution) in enumerate(challenges):
    col = i % 3
    row = i // 3
    x = Inches(0.35 + col * 4.35)
    y = Inches(1.28 + row * 2.72)
    add_rect(sl, x, y, cw, ch, CARD_BG)
    add_rect(sl, x, y, cw, Inches(0.06), color)
    add_text(sl, title,
             x + Inches(0.12), y + Inches(0.1), cw - Inches(0.24), Inches(0.5),
             font_size=12, bold=True, color=color)
    add_text(sl, "Problem:",
             x + Inches(0.12), y + Inches(0.6), cw - Inches(0.24), Inches(0.22),
             font_size=10, bold=True, color=WARN_ORANGE)
    add_text(sl, problem,
             x + Inches(0.12), y + Inches(0.8), cw - Inches(0.24), Inches(0.68),
             font_size=9.5, color=LIGHT_GRAY)
    add_text(sl, "Solution:",
             x + Inches(0.12), y + Inches(1.5), cw - Inches(0.24), Inches(0.22),
             font_size=10, bold=True, color=SUCCESS_GRN)
    add_text(sl, solution,
             x + Inches(0.12), y + Inches(1.7), cw - Inches(0.24), Inches(0.72),
             font_size=9.5, color=LIGHT_GRAY)

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 15 — RESULTS & BENCHMARKS
# ═══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(BLANK)
bg(sl)
slide_header(sl, "Results & Benchmarks", "Accuracy, latency, and power across all compression variants")

# accuracy comparison table
add_text(sl, "Compression Comparison (Representative Targets)",
         Inches(0.35), Inches(1.28), Inches(12.6), Inches(0.38),
         font_size=15, bold=True, color=WHITE)

headers = ["Method", "Sparsity", "Test Accuracy", "Model Size", "Est. Inference"]
col_x   = [Inches(0.35), Inches(3.1), Inches(5.3), Inches(7.8), Inches(10.1)]
col_w   = [Inches(2.7),  Inches(2.1), Inches(2.4), Inches(2.2), Inches(2.9)]

# header row
add_rect(sl, Inches(0.35), Inches(1.72), Inches(12.6), Inches(0.42), ACCENT_BLUE)
for j, (hdr, cx, cw2) in enumerate(zip(headers, col_x, col_w)):
    add_text(sl, hdr,
             cx + Inches(0.08), Inches(1.76), cw2, Inches(0.34),
             font_size=12, bold=True, color=WHITE)

rows = [
    ["FP32 Baseline",         "—",    "≥ 92%",  "~700 KB",  "~200 ms"],
    ["PTQ (INT8)",            "—",    "≥ 88%",  "< 100 KB", "< 80 ms"],
    ["QAT (INT8)",            "—",    "≥ 90%",  "< 100 KB", "< 80 ms"],
    ["Pruning 30% + QAT",    "30%",  "≥ 89%",  "~75 KB",   "< 70 ms"],
    ["Pruning 50% + QAT",    "50%",  "~85–87%","~55 KB",   "< 60 ms"],
    ["Pruning 70% + QAT",    "70%",  "~80–83%","~40 KB",   "< 50 ms"],
]
row_colors = [CARD_BG, RGBColor(0x12, 0x22, 0x35), CARD_BG,
              RGBColor(0x12, 0x22, 0x35), CARD_BG, RGBColor(0x12, 0x22, 0x35)]
for ri, (row, rc) in enumerate(zip(rows, row_colors)):
    ry = Inches(2.18 + ri * 0.42)
    add_rect(sl, Inches(0.35), ry, Inches(12.6), Inches(0.42), rc)
    highlight = ri == 2  # QAT is preferred
    for j, (cell, cx, cw2) in enumerate(zip(row, col_x, col_w)):
        color = ACCENT_TEAL if highlight else LIGHT_GRAY
        add_text(sl, cell,
                 cx + Inches(0.08), ry + Inches(0.07), cw2, Inches(0.3),
                 font_size=11.5, color=color, bold=highlight and j == 0)

add_text(sl, "★  QAT INT8 selected for deployment — best accuracy at < 100 KB",
         Inches(0.35), Inches(4.78), Inches(12.6), Inches(0.32),
         font_size=12, color=ACCENT_TEAL, italic=True)

# latency breakdown
add_text(sl, "Per-Frame Latency Budget (Target: < 100 ms total)",
         Inches(0.35), Inches(5.18), Inches(12.6), Inches(0.35),
         font_size=14, bold=True, color=WHITE)

lat_items = [
    ("Camera capture", "~15 ms",  ACCENT_BLUE,  Inches(3.5)),
    ("Preprocessing",  "~10 ms",  ACCENT_TEAL,  Inches(2.4)),
    ("CNN Inference",  "< 80 ms", WARN_ORANGE,  Inches(9.6)),
    ("Display + BLE",  "~5 ms",   MID_GRAY,     Inches(1.2)),
]
bar_y = Inches(5.65)
bar_x = Inches(0.35)
bar_h = Inches(0.42)
bar_total = Inches(12.6)
total_ms = 15 + 10 + 80 + 5
for label, val, color, w in lat_items:
    add_rect(sl, bar_x, bar_y, w, bar_h, color)
    if w > Inches(1.2):
        add_text(sl, f"{label}  {val}",
                 bar_x + Inches(0.08), bar_y + Inches(0.07), w - Inches(0.16), Inches(0.3),
                 font_size=10, color=WHITE, bold=True)
    bar_x += w

add_text(sl, "Total budget: ~110 ms worst-case · Target met at p95 under typical conditions",
         Inches(0.35), Inches(6.22), Inches(12.6), Inches(0.32),
         font_size=11, color=MID_GRAY, italic=True)

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 16 — EVALUATION & TESTING
# ═══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(BLANK)
bg(sl)
slide_header(sl, "Evaluation & Testing", "How we validated accuracy, latency, and power")

eval_cards = [
    ("Word-Spelling Test", ACCENT_BLUE, [
        "Spell 10 predetermined words covering all 24 static letters",
        "Record BLE output vs. ground truth",
        "Measure character-level accuracy and word-level accuracy",
        "Repeat under 3 lighting conditions:",
        "  · Bright desk lamp",
        "  · Dim room",
        "  · Natural window light",
        "Test with 3 different users (varying hand size, skin tone)",
    ]),
    ("Latency Benchmarking\n(benchmark_latency.py)", ACCENT_TEAL, [
        "Connect to ESP32S3 via serial",
        "Parse per-frame debug output:",
        "  capture_ms · preprocess_ms · inference_ms · total_ms",
        "Run for 500 frames",
        "Report: mean · p50 · p95 · p99 · max",
        "Target: total_ms p95 < 100 ms",
    ]),
    ("Power Profiling", WARN_ORANGE, [
        "Measure current draw in each state:",
        "  · Active inference (camera + CNN + BLE)",
        "  · Light sleep (wake-on-motion only)",
        "  · BLE connected idle (no inference)",
        "Estimate battery life: 500 mAh LiPo @ 50% duty cycle",
        "Results documented in docs/architecture.md",
    ]),
    ("Unit Tests (PlatformIO)", SUCCESS_GRN, [
        "test_preprocessing.cpp — image pipeline",
        "  Verify 640×480 → 96×96 downscale correctness",
        "  Background subtraction threshold boundary cases",
        "test_smoothing.cpp — temporal voter",
        "  Tie-breaking logic · reset behavior",
        "test_ble.cpp — characteristic read/write",
    ]),
]

for i, (title, color, bullets) in enumerate(eval_cards):
    col = i % 2
    row = i // 2
    x = Inches(0.35 + col * 6.5)
    y = Inches(1.28 + row * 2.98)
    cw = Inches(6.2)
    ch = Inches(2.8)
    add_rect(sl, x, y, cw, ch, CARD_BG)
    add_rect(sl, x, y, cw, Inches(0.06), color)
    add_text(sl, title,
             x + Inches(0.15), y + Inches(0.1), cw - Inches(0.3), Inches(0.48),
             font_size=14, bold=True, color=color)
    add_multiline(sl, ["▸ " + b if not b.startswith("  ") else b for b in bullets],
                  x + Inches(0.15), y + Inches(0.62), cw - Inches(0.3), ch - Inches(0.75),
                  font_size=11.5, color=LIGHT_GRAY)

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 17 — DEMO WALKTHROUGH
# ═══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(BLANK)
bg(sl)
slide_header(sl, "Live Demo Walkthrough", "What you're seeing in the demonstration video")

steps_demo = [
    ("1", "SignSpeak Logo", ACCENT_BLUE,
     "Project title and subtitle appear — 'Sign Language Alphabet Interpreter'. "
     "The system is entirely self-contained; no internet connection is used at any point."),
    ("2", "ASL Alphabet", ACCENT_TEAL,
     "Full ASL alphabet chart displayed. J and Z are highlighted as excluded — "
     "both require motion and cannot be classified from a single static frame."),
    ("3", "GUI Demo", WARN_ORANGE,
     "Screen recording of the desktop inference GUI. The Region of Interest bounding box "
     "is shown around the hand. Confidence score and FPS counter are visible. "
     "The predicted letter updates in real time as poses are held."),
    ("4", "Hardware Demo", SUCCESS_GRN,
     "Camera zooms into the OLED display during boot — shows initialization sequence then 'Ready'. "
     "Pan out to show the full breadboard. Signs A, B, C — OLED display and GUI confidence scores match, "
     "confirming the BLE pipeline is working end-to-end."),
    ("5", "Kaggle Dataset", RGBColor(0xAA, 0x88, 0xFF),
     "Screen recording of the Kaggle ASL Alphabet dataset: 87,000 images, 29 classes, 200×200 px. "
     "The rejected dataset is shown next — colorful skeleton overlays make it unsuitable for training a clean CNN."),
    ("6", "Fine-Tuning Timelapse", RGBColor(0xFF, 0x66, 0x99),
     "Timelapse of capturing ~3,000 device-specific images from the OV2640 camera. "
     "These images close the domain gap and are used to fine-tune the last two model layers."),
]

cw = Inches(6.05)
ch = Inches(2.05)
for i, (num, title, color, body) in enumerate(steps_demo):
    col = i % 2
    row = i // 2
    x = Inches(0.35 + col * 6.55)
    y = Inches(1.28 + row * 2.18)
    add_rect(sl, x, y, cw, ch, CARD_BG)
    # number badge
    add_rect(sl, x, y, Inches(0.5), ch, color)
    add_text(sl, num,
             x + Inches(0.02), y + Inches(0.6), Inches(0.46), Inches(0.5),
             font_size=20, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    add_text(sl, title,
             x + Inches(0.62), y + Inches(0.1), cw - Inches(0.75), Inches(0.38),
             font_size=13, bold=True, color=color)
    add_text(sl, body,
             x + Inches(0.62), y + Inches(0.5), cw - Inches(0.75), ch - Inches(0.6),
             font_size=11, color=LIGHT_GRAY)

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 18 — FUTURE WORK
# ═══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(BLANK)
bg(sl)
slide_header(sl, "Future Work", "Extensions beyond the current scope")

future = [
    ("Dynamic Gesture Support", ACCENT_BLUE,
     "Add J and Z by incorporating a lightweight temporal model (e.g. 1D-CNN or small LSTM over 8 frames). "
     "Requires a video-format dataset and a motion-aware preprocessing stage."),
    ("Word-Level Language Model", ACCENT_TEAL,
     "Post-process the letter stream through an n-gram or transformer LM to autocorrect "
     "fingerspelling errors and suggest word completions, as in smartphone keyboards."),
    ("Adaptive Thresholding", WARN_ORANGE,
     "Replace the fixed background subtraction threshold with an online adaptive method "
     "to handle gradual lighting changes without requiring a manual reference recapture."),
    ("Larger Vocabulary", SUCCESS_GRN,
     "Extend beyond the alphabet to full ASL word signs, requiring depth sensing "
     "or multi-camera setups to capture 3D hand geometry."),
    ("On-Device Continual Learning", RGBColor(0xAA, 0x88, 0xFF),
     "Allow the device to fine-tune on user corrections in real time, personalizing "
     "the model to each user's hand geometry without requiring a PC or cloud."),
    ("Power Optimisation", RGBColor(0xFF, 0x66, 0x99),
     "Profile and reduce active inference current draw. Explore dynamic voltage/frequency "
     "scaling on the ESP32S3 to extend battery life on wearable form factors."),
]

cw = Inches(4.05)
ch = Inches(2.55)
for i, (title, color, body) in enumerate(future):
    col = i % 3
    row = i // 3
    x = Inches(0.35 + col * 4.35)
    y = Inches(1.28 + row * 2.72)
    add_rect(sl, x, y, cw, ch, CARD_BG)
    add_rect(sl, x, y, cw, Inches(0.06), color)
    add_text(sl, title,
             x + Inches(0.15), y + Inches(0.12), cw - Inches(0.3), Inches(0.4),
             font_size=13, bold=True, color=color)
    add_text(sl, body,
             x + Inches(0.15), y + Inches(0.56), cw - Inches(0.3), ch - Inches(0.68),
             font_size=11.5, color=LIGHT_GRAY)

# ═══════════════════════════════════════════════════════════════════════════════
# SLIDE 19 — THANK YOU
# ═══════════════════════════════════════════════════════════════════════════════
sl = prs.slides.add_slide(BLANK)
bg(sl)

add_rect(sl, 0, 0, Inches(4.2), SLIDE_H, RGBColor(0x10, 0x24, 0x38))
add_rect(sl, 0, 0, Inches(0.18), SLIDE_H, ACCENT_BLUE)
add_rect(sl, Inches(0.18), 0, Inches(0.06), SLIDE_H, ACCENT_TEAL)

add_text(sl, "Thank You",
         Inches(4.5), Inches(1.5), Inches(8.5), Inches(1.3),
         font_size=64, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

add_rect(sl, Inches(5.5), Inches(2.85), Inches(6.5), Inches(0.05), ACCENT_BLUE)

add_text(sl, "Peter Sayegh  ·  Arka Khorchidian",
         Inches(4.5), Inches(3.05), Inches(8.5), Inches(0.45),
         font_size=18, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

add_text(sl, "Columbia University  ·  2026",
         Inches(4.5), Inches(3.52), Inches(8.5), Inches(0.35),
         font_size=14, color=MID_GRAY, align=PP_ALIGN.CENTER)

add_text(sl, "avk2137@columbia.edu",
         Inches(4.5), Inches(3.9), Inches(8.5), Inches(0.35),
         font_size=13, color=ACCENT_TEAL, align=PP_ALIGN.CENTER)

summary_points = [
    "On-device CNN — no cloud, no WiFi",
    "< 100 KB INT8 · < 100 ms latency",
    "29 ASL gesture classes",
    "BLE streaming to iOS + Android",
    "Full PyTorch training + compression pipeline",
]
for i, pt in enumerate(summary_points):
    py = Inches(1.5 + i * 0.82)
    add_rect(sl, Inches(0.35), py, Inches(0.06), Inches(0.42), ACCENT_TEAL)
    add_text(sl, pt,
             Inches(0.55), py + Inches(0.04), Inches(3.4), Inches(0.38),
             font_size=13, color=LIGHT_GRAY)

add_text(sl, "Questions?",
         Inches(4.5), Inches(5.5), Inches(8.5), Inches(0.55),
         font_size=28, bold=True, color=ACCENT_TEAL, align=PP_ALIGN.CENTER)

# ─── SAVE ────────────────────────────────────────────────────────────────────
out = "/Users/arka/Desktop/SignSpeak/SignSpeak_Presentation.pptx"
prs.save(out)
print(f"Saved → {out}")
print(f"Slides: {len(prs.slides)}")
