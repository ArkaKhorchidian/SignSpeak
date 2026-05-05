#!/usr/bin/env python3
"""SignSpeak Full Pinout Diagram — SVG generator."""
import math

W, H = 1800, 1020
out = []
e = out.append

# ── Helpers ──────────────────────────────────────────────────────────────────
def rect(x,y,w,h,fill,stroke="none",sw=1.5,rx=6):
    e(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" '
      f'stroke="{stroke}" stroke-width="{sw}" rx="{rx}"/>')

def txt(x,y,s,sz=12,fill="#e6edf3",anchor="middle",bold=False,ff="monospace"):
    fw="bold" if bold else "normal"
    s=s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
    e(f'<text x="{x}" y="{y}" font-size="{sz}" fill="{fill}" text-anchor="{anchor}" '
      f'font-weight="{fw}" font-family="{ff}">{s}</text>')

def poly(pts,col,w=2.5):
    p=" ".join(f"{x},{y}" for x,y in pts)
    e(f'<polyline points="{p}" stroke="{col}" stroke-width="{w}" fill="none" '
      f'stroke-linecap="round" stroke-linejoin="round"/>')

def circle(cx,cy,r,fill,stroke="none",sw=1):
    e(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

def pin_dot(x,y,col):
    circle(x,y,5,col,stroke="#0d1117",sw=1.5)

def gnd_sym(x,y,col="#777777"):
    """Draw GND symbol (3 horizontal bars tapering)."""
    e(f'<line x1="{x-14}" y1="{y}" x2="{x+14}" y2="{y}" stroke="{col}" stroke-width="2.5"/>')
    e(f'<line x1="{x-9}" y1="{y+7}" x2="{x+9}" y2="{y+7}" stroke="{col}" stroke-width="2.5"/>')
    e(f'<line x1="{x-4}" y1="{y+14}" x2="{x+4}" y2="{y+14}" stroke="{col}" stroke-width="2.5"/>')

def vcc_sym(x,y,col="#ff6b35",label="3V3"):
    e(f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y-20}" stroke="{col}" stroke-width="2.5"/>')
    e(f'<polygon points="{x},{y-32} {x-10},{y-20} {x+10},{y-20}" fill="{col}"/>')
    txt(x,y-36,label,sz=11,fill=col,bold=True)

def resistor(x,y,w=44,h=16,col="#c8a96e"):
    """Draw resistor as a filled rectangle (European style)."""
    rx_=x; ry_=y-h//2
    e(f'<rect x="{rx_}" y="{ry_}" width="{w}" height="{h}" fill="#4a3728" '
      f'stroke="{col}" stroke-width="2"/>')

def led_sym(cx,cy,col_fill,col_stroke,radius=14):
    """Draw LED as triangle + bar, centered at tip of triangle (anode=left, cathode=right)."""
    ax=cx; ay=cy          # anode side (left)
    kx=cx+radius*1.8; ky=cy  # cathode side (right)
    # Triangle body
    e(f'<polygon points="{ax},{ay-radius} {ax},{ay+radius} {kx},{ky}" '
      f'fill="{col_fill}" stroke="{col_stroke}" stroke-width="2" opacity="0.9"/>')
    # Cathode bar
    e(f'<line x1="{kx}" y1="{ky-radius}" x2="{kx}" y2="{ky+radius}" '
      f'stroke="{col_stroke}" stroke-width="3"/>')
    # Light rays (small arrows at 45°)
    for ang in [30,-15]:
        rad=math.radians(ang)
        lx1=kx+8; ly1=ky-4
        lx2=lx1+12*math.cos(rad); ly2=ly1-12*math.sin(rad)
        e(f'<line x1="{lx1}" y1="{ly1}" x2="{lx2:.1f}" y2="{ly2:.1f}" '
          f'stroke="{col_stroke}" stroke-width="1.8"/>')
        # arrowhead
        e(f'<polygon points="{lx2:.1f},{ly2:.1f} {lx2-4:.1f},{ly2+3:.1f} {lx2+3:.1f},{ly2+4:.1f}" fill="{col_stroke}"/>')

def label_box(x,y,s,fill,text_col="#e6edf3",sz=10):
    """Small rounded label chip."""
    w=len(s)*6.5+10; h=18
    e(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" fill="{fill}" rx="3"/>')
    txt(x,y+4,s,sz=sz,fill=text_col,bold=True)

def section_line(x1,y1,x2,y2,col="#30363d"):
    e(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" '
      f'stroke-width="1" stroke-dasharray="6,4"/>')

# ─── Coordinate Constants ────────────────────────────────────────────────────
# XIAO ESP32S3
XB_X, XB_Y, XB_W, XB_H = 640, 150, 240, 500
XL = XB_X          # left edge (pin exit point)
XR = XB_X + XB_W   # right edge
XCX = XB_X + XB_W//2  # center x

# Left pins: 11 pins, i=0..10
LP_Y0 = 210; LP_DY = 42
def lpy(i): return LP_Y0 + i*LP_DY

# Right pins: 6 pins, i=0..5
RP_Y0 = 210; RP_DY = 42
def rpy(i): return RP_Y0 + i*RP_DY

LEFT_PINS = [
    ("5V",          "#ff4444"),
    ("GND",         "#777777"),
    ("3V3",         "#ff6b35"),
    ("D10 / MOSI",  "#5c9bd6"),
    ("D9 / MISO",   "#5c9bd6"),
    ("D8 / SCK",    "#5c9bd6"),
    ("D7 / RX",     "#9b9b9b"),
    ("D6 / TX",     "#9b9b9b"),
    ("D5 / SCL",    "#4fc3f7"),
    ("D4 / SDA",    "#f9a825"),
    ("D3 / A3",     "#ce93d8"),
]

RIGHT_PINS = [
    ("D0 / A0",  "#ef5350"),
    ("D1 / A1",  "#ffee58"),
    ("D2 / A2",  "#66bb6a"),
    ("GND",      "#777777"),
    ("RST",      "#9b9b9b"),
    ("BAT+",     "#ff8a65"),
]

# OLED
OL_X, OL_Y, OL_W, OL_H = 50, 35, 215, 155
OL_PINS_Y = OL_Y + OL_H  # pins come off the bottom
OL_GND_X  = OL_X + 38
OL_VCC_X  = OL_X + 80
OL_SCL_X  = OL_X + 126
OL_SDA_X  = OL_X + 170

# MPU-6050
MP_X, MP_Y, MP_W, MP_H = 30, 430, 220, 320
MP_PINS_X = MP_X + MP_W  # pins come off the right
MP_PIN_LABELS = ["VCC","GND","SCL","SDA","XDA","XCL","AD0","INT"]
MP_PIN_COLS   = ["#ff6b35","#777777","#4fc3f7","#f9a825","#aaa","#aaa","#777777","#ce93d8"]
MP_PY0 = MP_Y + 40; MP_PDY = 36
def mpy(i): return MP_PY0 + i*MP_PDY

# LED section — right side
LED_RES_W = 44
LED_BODY_W = 26  # approx width of LED triangle
LED_ANODE_X  = 1000   # start of resistor
LED_RES_END  = LED_ANODE_X + LED_RES_W
LED_LED_X    = LED_RES_END + 22  # anode of LED
LED_CATH_X   = LED_LED_X + LED_BODY_W + 5
GND_RAIL_X   = 1360   # shared GND rail for LEDs
LED_YS       = [lpy(0), lpy(1), lpy(2)]  # D0, D1, D2 rows

# Battery
BAT_X, BAT_Y, BAT_W, BAT_H = 530, 790, 380, 145

# Bus columns (left routing)
BUS_GND   = 390   # GND bus x
BUS_VCC   = 408   # 3V3 bus x
BUS_SCL   = 426   # SCL bus x
BUS_SDA   = 444   # SDA bus x
BUS_INT   = 462   # INT bus x

# ═══════════════════════════════════════════════════════════════════════════════
# SVG header
# ═══════════════════════════════════════════════════════════════════════════════
e(f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<rect width="{W}" height="{H}" fill="#0d1117"/>
<defs>
  <marker id="arr" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto">
    <polygon points="0,0 7,3.5 0,7" fill="#555"/>
  </marker>
</defs>''')

# ─── Title ───────────────────────────────────────────────────────────────────
rect(0,0,W,40,"#161b22",stroke="#21262d",sw=1,rx=0)
txt(W//2,26,"SignSpeak — Full Hardware Pinout Diagram",sz=17,fill="#e6edf3",bold=True)
txt(W-16,26,"ESP32S3 · OLED · MPU-6050 · LEDs · Battery",sz=11,fill="#8b949e",anchor="end")

# ─── Wire routing (draw UNDER components) ───────────────────────────────────
# Power rails: GND and 3V3 vertical bus columns on left
e(f'<!-- Power + I2C bus lines -->')
# GND vertical bus
e(f'<line x1="{BUS_GND}" y1="100" x2="{BUS_GND}" y2="620" stroke="#555" stroke-width="2" stroke-dasharray="5,3"/>')
# 3V3 vertical bus
e(f'<line x1="{BUS_VCC}" y1="100" x2="{BUS_VCC}" y2="470" stroke="#ff6b35" stroke-width="2" stroke-dasharray="5,3"/>')
# SCL vertical bus
e(f'<line x1="{BUS_SCL}" y1="110" x2="{BUS_SCL}" y2="{mpy(2)}" stroke="#4fc3f7" stroke-width="2" stroke-dasharray="5,3"/>')
# SDA vertical bus
e(f'<line x1="{BUS_SDA}" y1="125" x2="{BUS_SDA}" y2="{mpy(3)}" stroke="#f9a825" stroke-width="2" stroke-dasharray="5,3"/>')

# ── GND: XIAO left pin 1 → bus → OLED GND + MPU GND ────────────────────────
GND_COL="#777777"
# XIAO GND → bus
poly([(XL, lpy(1)), (BUS_GND, lpy(1))], GND_COL)
# bus up → OLED GND
poly([(BUS_GND, lpy(1)), (BUS_GND, 100), (OL_GND_X, 100), (OL_GND_X, OL_PINS_Y)], GND_COL)
# bus down → MPU GND
poly([(BUS_GND, lpy(1)), (BUS_GND, mpy(1)), (MP_PINS_X, mpy(1))], GND_COL)

# ── 3V3: XIAO left pin 2 → bus → OLED VCC + MPU VCC ───────────────────────
VCC_COL="#ff6b35"
poly([(XL, lpy(2)), (BUS_VCC, lpy(2))], VCC_COL)
# bus up → OLED VCC
poly([(BUS_VCC, lpy(2)), (BUS_VCC, 112), (OL_VCC_X, 112), (OL_VCC_X, OL_PINS_Y)], VCC_COL)
# bus down → MPU VCC
poly([(BUS_VCC, lpy(2)), (BUS_VCC, mpy(0)), (MP_PINS_X, mpy(0))], VCC_COL)

# ── SCL: XIAO D5 (pin 8) → bus → OLED SCL + MPU SCL ───────────────────────
SCL_COL="#4fc3f7"
poly([(XL, lpy(8)), (BUS_SCL, lpy(8))], SCL_COL)
poly([(BUS_SCL, lpy(8)), (BUS_SCL, 120), (OL_SCL_X, 120), (OL_SCL_X, OL_PINS_Y)], SCL_COL)
poly([(BUS_SCL, mpy(2)), (MP_PINS_X, mpy(2))], SCL_COL)

# ── SDA: XIAO D4 (pin 9) → bus → OLED SDA + MPU SDA ───────────────────────
SDA_COL="#f9a825"
poly([(XL, lpy(9)), (BUS_SDA, lpy(9))], SDA_COL)
poly([(BUS_SDA, lpy(9)), (BUS_SDA, 135), (OL_SDA_X, 135), (OL_SDA_X, OL_PINS_Y)], SDA_COL)
poly([(BUS_SDA, mpy(3)), (MP_PINS_X, mpy(3))], SDA_COL)

# ── INT: XIAO D3 (pin 10) → MPU INT ────────────────────────────────────────
INT_COL="#ce93d8"
poly([(XL, lpy(10)), (BUS_INT, lpy(10)), (BUS_INT, mpy(7)), (MP_PINS_X, mpy(7))], INT_COL)

# ── MPU AD0 → GND (sets I2C address to 0x68) ───────────────────────────────
poly([(MP_PINS_X, mpy(6)), (MP_PINS_X+28, mpy(6)), (MP_PINS_X+28, mpy(6)+30)], GND_COL, w=2)
gnd_sym(MP_PINS_X+28, mpy(6)+44, GND_COL)

# ── LEDs: D0, D1, D2 → Resistor → LED → GND rail ──────────────────────────
LED_DEFS = [
    (lpy(0), "#ef5350", "#ff6666", "#ef5350", "RED",    "D0",  220),
    (lpy(1), "#b8a000", "#ffee58", "#ffdd00", "YELLOW", "D1",  220),
    (lpy(2), "#2e7d32", "#66bb6a", "#44cc55", "GREEN",  "D2",  220),
]
for ly_,fill_,stroke_,wire_col,label_,pin_,ohms in LED_DEFS:
    # Wire from XIAO right edge → resistor
    poly([(XR, ly_), (LED_ANODE_X, ly_)], wire_col)
    # Resistor
    resistor(LED_ANODE_X, ly_, w=LED_RES_W)
    txt(LED_ANODE_X + LED_RES_W//2, ly_-12, f"{ohms}Ω",sz=10,fill="#c8a96e",anchor="middle")
    # Wire resistor → LED anode
    poly([(LED_RES_END, ly_), (LED_LED_X, ly_)], wire_col)
    # LED symbol
    led_sym(LED_LED_X, ly_, fill_, stroke_, radius=13)
    # Wire LED cathode → GND rail
    poly([(LED_CATH_X, ly_), (GND_RAIL_X, ly_)], GND_COL)
    # LED label
    txt(LED_LED_X+13, ly_+28, label_,sz=11,fill=stroke_,anchor="middle",bold=True)

# GND rail for LEDs (vertical)
poly([(GND_RAIL_X, lpy(0)), (GND_RAIL_X, lpy(2)+30)], GND_COL, w=2.5)
gnd_sym(GND_RAIL_X, lpy(2)+44, GND_COL)
txt(GND_RAIL_X+20, lpy(2)+30,"GND",sz=10,fill=GND_COL,anchor="start")

# ── Battery wiring ───────────────────────────────────────────────────────────
# JST connector stub at bottom-center of XIAO
JST_X = XCX; JST_Y = XB_Y + XB_H
BAT_COL="#ff8a65"
GND_BAT_COL="#777777"

# BAT+ from XIAO right pin 5 → route right + down + left to battery
poly([(XR, rpy(5)), (XR+60, rpy(5)), (XR+60, JST_Y+80), (BAT_X+BAT_W*0.72, JST_Y+80), (BAT_X+BAT_W*0.72, BAT_Y)], BAT_COL)
# JST GND (use XIAO GND right pin)
poly([(XR, rpy(3)), (XR+80, rpy(3)), (XR+80, JST_Y+96), (BAT_X+BAT_W*0.55, JST_Y+96), (BAT_X+BAT_W*0.55, BAT_Y)], GND_BAT_COL)

# ─── OLED Component ─────────────────────────────────────────────────────────
e('<!-- OLED -->')
rect(OL_X, OL_Y, OL_W, OL_H, "#0d2a4a", stroke="#1e6fa8", sw=2)
rect(OL_X+12, OL_Y+10, OL_W-24, OL_H-40, "#000d1a", stroke="#1e6fa8", sw=1, rx=3)
txt(OL_X+OL_W//2, OL_Y+OL_H-12,"SSD1306 OLED",sz=11,fill="#4fc3f7",bold=True)
txt(OL_X+OL_W//2, OL_Y+25,"128 × 64",sz=10,fill="#8b949e")
# Pin circles + labels
for px,lbl,col in [(OL_GND_X,"GND",GND_COL),(OL_VCC_X,"VCC","#ff6b35"),(OL_SCL_X,"SCL",SCL_COL),(OL_SDA_X,"SDA",SDA_COL)]:
    pin_dot(px, OL_PINS_Y, col)
    txt(px, OL_PINS_Y+16, lbl, sz=10, fill=col)
    e(f'<line x1="{px}" y1="{OL_PINS_Y}" x2="{px}" y2="{OL_PINS_Y+8}" stroke="{col}" stroke-width="2"/>')

# ─── MPU-6050 Component ──────────────────────────────────────────────────────
e('<!-- MPU-6050 -->')
rect(MP_X, MP_Y, MP_W, MP_H, "#0d2a15", stroke="#1a7a30", sw=2)
# IC chip representation
rect(MP_X+40, MP_Y+85, 110, 90, "#111", stroke="#1a7a30", sw=1.5, rx=4)
txt(MP_X+MP_W//2, MP_Y+125,"INVENSENSE",sz=9,fill="#8b949e")
txt(MP_X+MP_W//2, MP_Y+140,"MPU-6050",sz=11,fill="#66bb6a",bold=True)
txt(MP_X+MP_W//2, MP_Y+25,"MPU-6050 IMU",sz=12,fill="#66bb6a",bold=True)
txt(MP_X+MP_W//2, MP_Y+42,"Gyro + Accelerometer",sz=10,fill="#8b949e")
txt(MP_X+MP_W//2, MP_Y+55,"I²C · Wake-on-Motion",sz=9,fill="#8b949e",bold=False)
# AD0 note
txt(MP_X+MP_W//2, MP_Y+MP_H-18,"AD0→GND  →  addr 0x68",sz=9,fill="#8b949e")
# Pins on right side
for i,(lbl,col) in enumerate(zip(MP_PIN_LABELS, MP_PIN_COLS)):
    y=mpy(i)
    pin_dot(MP_PINS_X, y, col)
    e(f'<line x1="{MP_PINS_X}" y1="{y}" x2="{MP_PINS_X+8}" y2="{y}" stroke="{col}" stroke-width="2"/>')
    txt(MP_PINS_X-8, y+4, lbl, sz=10, fill=col, anchor="end")
    if lbl in ("XDA","XCL"):
        txt(MP_PINS_X+18, y+4, "NC", sz=9, fill="#444", anchor="start")

# ─── XIAO ESP32S3 ────────────────────────────────────────────────────────────
e('<!-- XIAO ESP32S3 -->')
rect(XB_X, XB_Y, XB_W, XB_H, "#0d1a3a", stroke="#3949ab", sw=2.5)
# USB-C connector at top
rect(XCX-28, XB_Y-12, 56, 20, "#222", stroke="#555", sw=1.5, rx=4)
rect(XCX-18, XB_Y-8, 36, 12, "#111", stroke="#444", sw=1, rx=2)
# Antenna / RF area
rect(XB_X+10, XB_Y+XB_H-60, XB_W-20, 50, "#0a0f2a", stroke="#222", sw=1, rx=3)
txt(XCX, XB_Y+XB_H-32,"[ Antenna ]",sz=9,fill="#333")
# Board label
txt(XCX, XB_Y+55,"seeed studio",sz=11,fill="#8b949e")
txt(XCX, XB_Y+75,"XIAO ESP32S3",sz=15,fill="#6e8cff",bold=True)
txt(XCX, XB_Y+94,"Sense",sz=12,fill="#6e8cff")
txt(XCX, XB_Y+115,"240 MHz · 8MB PSRAM",sz=9,fill="#555")
txt(XCX, XB_Y+130,"OV2640 Camera · BLE",sz=9,fill="#555")
# JST battery connector stub
rect(XCX-22, XB_Y+XB_H-4, 44, 14, "#2a1a00", stroke="#ff8a65", sw=1.5, rx=2)
txt(XCX, XB_Y+XB_H+7,"JST BAT",sz=8,fill="#ff8a65")

# Left pins
for i,(lbl,col) in enumerate(LEFT_PINS):
    y=lpy(i)
    pin_dot(XL, y, col)
    e(f'<line x1="{XL}" y1="{y}" x2="{XL-8}" y2="{y}" stroke="{col}" stroke-width="2"/>')
    txt(XL+10, y+4, lbl, sz=10, fill=col, anchor="start")

# Right pins
for i,(lbl,col) in enumerate(RIGHT_PINS):
    y=rpy(i)
    pin_dot(XR, y, col)
    e(f'<line x1="{XR}" y1="{y}" x2="{XR+8}" y2="{y}" stroke="{col}" stroke-width="2"/>')
    txt(XR-10, y+4, lbl, sz=10, fill=col, anchor="end")

# ─── LED + Resistor component labels ────────────────────────────────────────
e('<!-- LED labels -->')
LED_LABEL_DATA = [
    (lpy(0), "RED LED",    "#ef5350", "D0 → 220Ω → Red LED → GND"),
    (lpy(1), "YEL LED",    "#ffdd00", "D1 → 220Ω → Yellow LED → GND"),
    (lpy(2), "GRN LED",    "#66bb6a", "D2 → 220Ω → Green LED → GND"),
]
for ly_,lbl,col,desc in LED_LABEL_DATA:
    txt(LED_ANODE_X+LED_RES_W//2, ly_+12, "220Ω", sz=9, fill="#c8a96e")
    txt(GND_RAIL_X+55, ly_+4, desc, sz=10, fill="#8b949e", anchor="start")

# Resistor color code note
txt(GND_RAIL_X+55, lpy(2)+40,
    "Resistor: Red-Red-Brown-Gold  (220Ω 5%)",
    sz=10, fill="#c8a96e", anchor="start")

# ─── Battery Component ───────────────────────────────────────────────────────
e('<!-- Battery -->')
rect(BAT_X, BAT_Y, BAT_W, BAT_H, "#1a0d00", stroke="#b05c00", sw=2)
# Battery cell visual
for i in range(4):
    bx=BAT_X+30+i*72
    rect(bx, BAT_Y+25, 55, 80, "#2a1800", stroke="#b05c00", sw=1.5, rx=2)
    # cell terminals
    rect(bx+12, BAT_Y+17, 30, 10, "#555", stroke="#777", sw=1, rx=1)
txt(BAT_X+BAT_W//2, BAT_Y+60,"3.7V Li-Po Battery",sz=14,fill="#ff8a65",bold=True)
txt(BAT_X+BAT_W//2, BAT_Y+80,"500 mAh — JST 1.25mm",sz=11,fill="#c87040")
txt(BAT_X+BAT_W//2, BAT_Y+98,"XIAO has built-in charger (USB-C)",sz=10,fill="#8b949e")
txt(BAT_X+BAT_W//2, BAT_Y+114,"+ Auto power-path switching",sz=10,fill="#8b949e")
# BAT+ and BAT- labels at top
txt(BAT_X+BAT_W*0.72, BAT_Y-12,"BAT+",sz=10,fill="#ff8a65",bold=True)
txt(BAT_X+BAT_W*0.55, BAT_Y-12,"GND",sz=10,fill=GND_COL,bold=True)
pin_dot(BAT_X+BAT_W*0.72, BAT_Y, "#ff8a65")
pin_dot(BAT_X+BAT_W*0.55, BAT_Y, GND_COL)

# ─── Annotation labels on wires ─────────────────────────────────────────────
label_box(500, lpy(8)-14, "SCL", "#0a3a4a", SCL_COL)
label_box(500, lpy(9)-14, "SDA", "#3a2a00", SDA_COL)
label_box(500, lpy(2)-14, "3V3", "#3a1800", VCC_COL)
label_box(500, lpy(1)-14, "GND", "#333", text_col="#aaa")
label_box(500, lpy(10)-14, "INT", "#2a1a3a", INT_COL)

# ─── I2C Bus callout ─────────────────────────────────────────────────────────
e(f'<rect x="380" y="460" width="120" height="44" fill="#0d1f30" stroke="#4fc3f7" stroke-width="1.5" rx="5" opacity="0.85"/>')
txt(440, 478,"I²C Bus",sz=11,fill="#4fc3f7",bold=True)
txt(440, 495,"Shared: OLED + MPU",sz=9,fill="#8b949e")

# ─── Legend ──────────────────────────────────────────────────────────────────
LG_X = 1450; LG_Y = 55
e(f'<rect x="{LG_X-10}" y="{LG_Y-22}" width="265" height="330" fill="#161b22" stroke="#30363d" stroke-width="1.5" rx="8"/>')
txt(LG_X+115, LG_Y,"Wire Color Legend",sz=12,fill="#e6edf3",bold=True)
legend_items = [
    ("#ff6b35", "3.3V Power"),
    ("#777777", "Ground (GND)"),
    ("#ff4444", "5V USB Power"),
    ("#4fc3f7", "I²C SCL (D5)"),
    ("#f9a825", "I²C SDA (D4)"),
    ("#ce93d8", "IMU Interrupt (D3)"),
    ("#ef5350", "Red LED control (D0)"),
    ("#ffee58", "Yellow LED ctrl (D1)"),
    ("#66bb6a", "Green LED ctrl (D2)"),
    ("#ff8a65", "Battery+ (BAT+)"),
    ("#c8a96e", "Resistor (220Ω)"),
]
for i,(col,label) in enumerate(legend_items):
    ly_=LG_Y+22+i*26
    e(f'<line x1="{LG_X}" y1="{ly_}" x2="{LG_X+30}" y2="{ly_}" stroke="{col}" stroke-width="3" stroke-linecap="round"/>')
    circle(LG_X+30, ly_, 4, col)
    txt(LG_X+40, ly_+5, label, sz=11, fill="#c8b9a0", anchor="start")

# ─── Connection Table ─────────────────────────────────────────────────────────
CT_X = 1450; CT_Y = LG_Y + 22 + len(legend_items)*26 + 18
e(f'<rect x="{CT_X-10}" y="{CT_Y-18}" width="265" height="265" fill="#161b22" stroke="#30363d" stroke-width="1.5" rx="8"/>')
txt(CT_X+115, CT_Y,"Key Connections",sz=12,fill="#e6edf3",bold=True)
conn_items = [
    ("XIAO 3V3","→ OLED VCC, MPU VCC"),
    ("XIAO GND","→ OLED GND, MPU GND"),
    ("XIAO D5","→ SCL (OLED + MPU)"),
    ("XIAO D4","→ SDA (OLED + MPU)"),
    ("XIAO D3","→ MPU INT pin"),
    ("XIAO D0","→ 220Ω → Red LED"),
    ("XIAO D1","→ 220Ω → Yellow LED"),
    ("XIAO D2","→ 220Ω → Green LED"),
    ("XIAO BAT+","→ JST → LiPo +"),
]
for i,(frm,to) in enumerate(conn_items):
    cy_=CT_Y+22+i*26
    txt(CT_X, cy_+4, frm, sz=10, fill="#6e8cff", anchor="start", bold=True)
    txt(CT_X+100, cy_+4, to, sz=10, fill="#8b949e", anchor="start")

# ─── Battery option note ─────────────────────────────────────────────────────
e(f'<rect x="{BAT_X}" y="{BAT_Y+BAT_H+8}" width="{BAT_W}" height="60" fill="#0d0800" stroke="#555" stroke-width="1" rx="6"/>')
txt(BAT_X+BAT_W//2, BAT_Y+BAT_H+24,"Battery Option Notes",sz=11,fill="#ff8a65",bold=True)
txt(BAT_X+BAT_W//2, BAT_Y+BAT_H+42,"Connect 3.7V LiPo to JST 1.25mm on XIAO",sz=10,fill="#8b949e")
txt(BAT_X+BAT_W//2, BAT_Y+BAT_H+58,"Charges via USB-C. Power path auto-switches.",sz=10,fill="#8b949e")

# ─── Footer ──────────────────────────────────────────────────────────────────
rect(0,H-26,W,26,"#161b22",rx=0)
txt(14,H-10,"SignSpeak · Peter Sayegh & Arka Khorchidian · Columbia University 2026",sz=10,fill="#555",anchor="start")
txt(W-14,H-10,"D5=GPIO5/SCL · D4=GPIO4/SDA · D3=GPIO3 · D0=GPIO0 · D1=GPIO1 · D2=GPIO2",sz=10,fill="#444",anchor="end")

e('</svg>')

# ─── Write file ──────────────────────────────────────────────────────────────
out_path = "/Users/arka/Desktop/SignSpeak/pinout_diagram.svg"
with open(out_path,"w") as f:
    f.write("\n".join(out))

print(f"Saved → {out_path}")
