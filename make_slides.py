#!/usr/bin/env python3
"""Generate two video slide images for SignSpeak: Design Decisions + Challenges."""
import math, textwrap

W, H = 1600, 900

# ── Palette ──────────────────────────────────────────────────────────────────
BG        = "#0D1117"
PANEL     = "#161B22"
CARD      = "#1A2233"
BORDER    = "#30363D"
WHITE     = "#E6EDF3"
DIM       = "#8B949E"
DIMMER    = "#4A5568"
BLUE      = "#4D94FF"
TEAL      = "#2DD4BF"
ORANGE    = "#F97316"
GREEN     = "#22C55E"
RED       = "#EF4444"
PURPLE    = "#A78BFA"
YELLOW    = "#FBBF24"
PINK      = "#F472B6"

# ── SVG helpers ───────────────────────────────────────────────────────────────
def build(lines):
    return "\n".join(lines)

def svg_open(w,h):
    return [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}">',
        f'<rect width="{w}" height="{h}" fill="{BG}"/>',
    ]

def svg_close():
    return ['</svg>']

def rect(x,y,w,h,fill,stroke="none",sw=1,rx=0,op=1.0):
    op_s = f' opacity="{op}"' if op<1 else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" rx="{rx}"{op_s}/>'

def line(x1,y1,x2,y2,col,w=2,dash=""):
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"{ds}/>'

def poly(pts,col,w=2):
    p=" ".join(f"{x},{y}" for x,y in pts)
    return f'<polyline points="{p}" stroke="{col}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'

def circle(cx,cy,r,fill,stroke="none",sw=1):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'

def txt(x,y,s,sz=16,fill=WHITE,anchor="middle",bold=False,italic=False):
    fw="bold" if bold else "normal"
    fi="italic" if italic else "normal"
    s=s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
    return (f'<text x="{x}" y="{y}" font-size="{sz}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{fw}" font-style="{fi}" '
            f'font-family="system-ui,sans-serif">{s}</text>')

def txt_wrap(x,y,s,sz,fill,anchor,max_w,line_h,bold=False):
    """Wrap text and return list of <text> lines."""
    chars_per_line = max(1, int(max_w / (sz*0.55)))
    lines_wrapped = textwrap.wrap(s, width=chars_per_line)
    out=[]
    for i,ln in enumerate(lines_wrapped):
        out.append(txt(x, y+i*line_h, ln, sz=sz, fill=fill, anchor=anchor, bold=bold))
    return out

def arrow_h(x1,y,x2,col,w=2.5,**_):
    """Horizontal arrow from x1 to x2."""
    d = 1 if x2>x1 else -1
    ax=x2; ay=y
    lines=[f'<line x1="{x1}" y1="{y}" x2="{x2-d*10}" y2="{y}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>']
    lines.append(f'<polygon points="{ax},{ay} {ax-d*12},{ay-6} {ax-d*12},{ay+6}" fill="{col}"/>')
    return "\n".join(lines)

def gradient_rect(x,y,w,h,col1,col2,gid,direction="vertical"):
    x1g,y1g,x2g,y2g=("0","0","0","1") if direction=="vertical" else ("0","0","1","0")
    return [
        f'<defs><linearGradient id="{gid}" x1="{x1g}" y1="{y1g}" x2="{x2g}" y2="{y2g}">',
        f'  <stop offset="0%" stop-color="{col1}" stop-opacity="1"/>',
        f'  <stop offset="100%" stop-color="{col2}" stop-opacity="1"/>',
        f'</linearGradient></defs>',
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#{gid})" rx="0"/>',
    ]

# ── Card drawing ──────────────────────────────────────────────────────────────
def card(lines, x,y,w,h,accent_col,num,title,body_lines,visual_fn=None,title_sz=22):
    lines.append(rect(x,y,w,h,CARD,stroke=BORDER,sw=1.5,rx=10))
    # Accent strip at top
    lines.append(rect(x,y,w,6,accent_col,rx=10))
    lines.append(rect(x,y+6,w,6,accent_col,rx=0))  # fill the rounded bottom of strip
    # Number badge
    lines.append(circle(x+36,y+42,22,accent_col,stroke=BG,sw=3))
    lines.append(txt(x+36,y+48,num,sz=18,fill=BG,bold=True))
    # Title
    lines.append(txt(x+72,y+38,title,sz=title_sz,fill=WHITE,anchor="start",bold=True))
    # Sub-divider
    lines.append(line(x+72,y+58,x+w-20,y+58,BORDER,w=1))
    # Visual area (drawn by caller)
    if visual_fn:
        visual_fn(lines, x, y, w, h, accent_col)
    # Body text
    for i,ln in enumerate(body_lines):
        lines.append(txt(x+22, y+h-len(body_lines)*22+i*22-8, ln, sz=13.5,
                         fill=DIM, anchor="start"))

# ─────────────────────────────────────────────────────────────────────────────
# IMAGE 1: DESIGN DECISIONS
# ─────────────────────────────────────────────────────────────────────────────
def make_design_decisions():
    L = svg_open(W,H)

    # Subtle grid pattern
    L.append('<defs><pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">'
             '<path d="M 40 0 L 0 0 0 40" fill="none" stroke="#1a2233" stroke-width="0.8"/>'
             '</pattern></defs>')
    L.append(f'<rect width="{W}" height="{H}" fill="url(#grid)"/>')

    # ── Header ────────────────────────────────────────────────────────────────
    # Top accent bar
    for i,col in enumerate([BLUE,TEAL,ORANGE,GREEN,PURPLE]):
        seg_w = W//5
        L.append(rect(i*seg_w,0,seg_w,5,col))

    L.append(rect(0,5,W,115,PANEL,rx=0))
    L.append(txt(W//2,58,"DESIGN DECISIONS",sz=42,fill=WHITE,bold=True))
    L.append(txt(W//2,90,"Key choices that shaped the SignSpeak system",sz=19,fill=DIM))
    L.append(line(0,120,W,120,BORDER,w=1))

    # ── Card layout: 2×2 ──────────────────────────────────────────────────────
    CX=18; CY=134; CW=774; CH=354; GAP=16
    positions=[(CX,CY),(CX+CW+GAP,CY),(CX,CY+CH+GAP),(CX+CW+GAP,CY+CH+GAP)]

    # ── CARD 1: Lightweight CNN ───────────────────────────────────────────────
    def cnn_visual(L,x,y,w,h,col):
        # Mini CNN architecture diagram
        vx=x+16; vy=y+72; vh=100
        blocks=[
            ("Input\n1×96×96","#1a3a5c",36),
            ("Block1\n16ch","#1e4a72",44),
            ("Block2\n32ch","#1e4a72",50),
            ("Block3\n64ch","#1e4a72",58),
            ("Block4\n128ch","#1e4a72",66),
            ("GAP\n128","#1a3a4a",44),
            ("Out\n29cls",col,42),
        ]
        bx=vx
        for bname,bfill,bw in blocks:
            bh=int(vh*0.78)
            by2=vy+(vh-bh)//2
            L.append(rect(bx,by2,bw,bh,bfill,stroke=col,sw=1.5,rx=4))
            for j,ln in enumerate(bname.split("\n")):
                L.append(txt(bx+bw//2,by2+bh//2-6+j*15,ln,sz=9.5,fill=WHITE))
            bx+=bw
            if bname!=blocks[-1][0]:
                L.append(arrow_h(bx,vy+vh//2,bx+10,col,w=1.8))
                bx+=10
        # Labels
        L.append(txt(x+16,vy+vh+20,"Depthwise-Separable Convolutions  →  ~8× fewer FLOPs vs standard Conv",
                     sz=12,fill=DIM,anchor="start"))
        # Size badge
        L.append(rect(x+w-130,vy-8,115,38,col,rx=6,op=0.15))
        L.append(rect(x+w-130,vy-8,115,38,"none",stroke=col,sw=1.5,rx=6))
        L.append(txt(x+w-72,vy+4,"Target:",sz=10,fill=col))
        L.append(txt(x+w-72,vy+22,"< 100 KB INT8",sz=13,fill=WHITE,bold=True))

    x,y=positions[0]
    L.append(rect(x,y,CW,CH,CARD,stroke=BORDER,sw=1.5,rx=10))
    L.append(rect(x,y,CW,7,BLUE,rx=10)); L.append(rect(x,y+7,CW,3,BLUE,rx=0))
    L.append(circle(x+36,y+43,22,BLUE,stroke=BG,sw=3))
    L.append(txt(x+36,y+49,"01",sz=17,fill=BG,bold=True))
    L.append(txt(x+70,y+40,"Lightweight CNN Architecture",sz=21,fill=WHITE,anchor="start",bold=True))
    L.append(line(x+70,y+58,x+CW-16,y+58,BORDER,w=1))
    cnn_visual(L,x,y,CW,CH,BLUE)
    for i,ln in enumerate([
        "▸  Custom CNN — depthwise-separable convolutions (MobileNet-style blocks)",
        "▸  3 conv layers + Global Average Pool + Dropout(0.2) → 29-class head",
        "▸  ReLU6 activations preserve INT8 dynamic range during quantization",
    ]):
        L.append(txt(x+20,y+CH-65+i*22,ln,sz=13,fill=DIM,anchor="start"))

    # ── CARD 2: Compression Strategies ───────────────────────────────────────
    def comp_visual(L,x,y,w,h,col):
        vx=x+22; vy=y+72; vw=w-44
        methods=[
            ("PTQ",   "#88%",  88, 95,  BLUE,  "No retraining"),
            ("QAT",   "#90%",  90, 93,  TEAL,  "★ Deployed"),
            ("Prune", "#85%",  85, 62,  ORANGE,"30% sparsity"),
        ]
        bar_h=42; gap_y=14
        max_acc=100; max_kb=100
        for i,(lbl,acc_s,acc_v,size_kb,bcol,note) in enumerate(methods):
            by=vy+i*(bar_h+gap_y)
            # Label col
            L.append(txt(vx+52,by+bar_h//2+5,lbl,sz=14,fill=WHITE,bold=True,anchor="middle"))
            # Accuracy bar
            acc_w=int((vw-180)*acc_v/100)
            L.append(rect(vx+110,by+4,vw-180,bar_h-8,DIMMER,rx=4))
            L.append(rect(vx+110,by+4,acc_w,bar_h-8,bcol,rx=4,op=0.85))
            L.append(txt(vx+110+acc_w+6,by+bar_h//2+5,f"{acc_v}% acc",sz=12,fill=WHITE,anchor="start"))
            # Size pill
            L.append(rect(vx+vw-85,by+8,82,bar_h-16,DIMMER,rx=4))
            L.append(txt(vx+vw-44,by+bar_h//2+5,f"~{size_kb} KB",sz=12,fill=bcol,bold=True))
            # Note
            if note=="★ Deployed":
                L.append(rect(vx+64,by+bar_h-14,70,14,"none",stroke=TEAL,sw=1,rx=3))
                L.append(txt(vx+100,by+bar_h-3,"★ Selected",sz=10,fill=TEAL,bold=True))
        # Axis labels
        L.append(txt(vx+110,vy+3*(bar_h+gap_y)+10,"Accuracy →",sz=11,fill=DIMMER,anchor="start"))
        L.append(txt(vx+vw-44,vy+3*(bar_h+gap_y)+10,"Size",sz=11,fill=DIMMER))

    x,y=positions[1]
    L.append(rect(x,y,CW,CH,CARD,stroke=BORDER,sw=1.5,rx=10))
    L.append(rect(x,y,CW,7,TEAL,rx=10)); L.append(rect(x,y+7,CW,3,TEAL,rx=0))
    L.append(circle(x+36,y+43,22,TEAL,stroke=BG,sw=3))
    L.append(txt(x+36,y+49,"02",sz=17,fill=BG,bold=True))
    L.append(txt(x+70,y+40,"Compression Strategy Comparison",sz=21,fill=WHITE,anchor="start",bold=True))
    L.append(line(x+70,y+58,x+CW-16,y+58,BORDER,w=1))
    comp_visual(L,x,y,CW,CH,TEAL)
    for i,ln in enumerate([
        "▸  All three strategies run on same base model — same conditions, fair comparison",
        "▸  QAT chosen: model learns to tolerate INT8 rounding during fine-tuning",
        "▸  PTQ: zero retraining.   Pruning: extreme compression at accuracy cost",
    ]):
        L.append(txt(x+20,y+CH-65+i*22,ln,sz=13,fill=DIM,anchor="start"))

    # ── CARD 3: 5-Frame Majority Vote Smoother ────────────────────────────────
    def smooth_visual(L,x,y,w,h,col):
        vx=x+22; vy=y+72; fw_=82; fh=68
        frames=[("A","#ef5350"),("A","#ef5350"),("B",DIMMER),("A","#ef5350"),("A","#ef5350")]
        total_w=len(frames)*fw_+(len(frames)-1)*8
        start_x=vx+(w-44-total_w-120)//2

        for i,(lbl,fcol) in enumerate(frames):
            fx=start_x+i*(fw_+8)
            fy=vy+(90-fh)//2
            is_outlier=(lbl=="B")
            L.append(rect(fx,fy,fw_,fh,DIMMER if is_outlier else "#1a3a5c",
                          stroke=col if not is_outlier else RED,sw=2,rx=6))
            L.append(txt(fx+fw_//2,fy+fh//2+2,lbl,sz=28,fill=RED if is_outlier else col,bold=True))
            L.append(txt(fx+fw_//2,fy+fh+14,f"f{i+1}",sz=11,fill=DIMMER))
            if is_outlier:
                L.append(txt(fx+fw_//2,fy-8,"noise",sz=10,fill=RED,italic=True))

        # Arrow + result
        arr_x=start_x+total_w+16
        L.append(arrow_h(arr_x,vy+45,arr_x+48,col,w=3))
        L.append(txt(arr_x+24,vy+35,"vote",sz=11,fill=DIM))

        res_x=arr_x+60; res_y=vy
        L.append(rect(res_x,res_y,66,68,col,rx=8,op=0.2))
        L.append(rect(res_x,res_y,66,68,"none",stroke=col,sw=2,rx=8))
        L.append(txt(res_x+33,res_y+38,"A",sz=34,fill=col,bold=True))
        L.append(txt(res_x+33,res_y+58,"✓",sz=12,fill=col))

        L.append(txt(vx+(w-44)//2,vy+104,"Circular buffer of last 5 frames  →  mode wins  →  ties go to most recent",
                     sz=12,fill=DIM))

    x,y=positions[2]
    L.append(rect(x,y,CW,CH,CARD,stroke=BORDER,sw=1.5,rx=10))
    L.append(rect(x,y,CW,7,ORANGE,rx=10)); L.append(rect(x,y+7,CW,3,ORANGE,rx=0))
    L.append(circle(x+36,y+43,22,ORANGE,stroke=BG,sw=3))
    L.append(txt(x+36,y+49,"03",sz=17,fill=BG,bold=True))
    L.append(txt(x+70,y+40,"5-Frame Majority Vote Smoother",sz=21,fill=WHITE,anchor="start",bold=True))
    L.append(line(x+70,y+58,x+CW-16,y+58,BORDER,w=1))
    smooth_visual(L,x,y,CW,CH,ORANGE)
    for i,ln in enumerate([
        "▸  Single mis-classified frame can't flip the output — requires majority agreement",
        "▸  Zero-latency: no added delay beyond buffer size (5 frames ≈ 330 ms at 15 fps)",
        "▸  smoother_reset() called on sleep entry to flush stale history",
    ]):
        L.append(txt(x+20,y+CH-65+i*22,ln,sz=13,fill=DIM,anchor="start"))

    # ── CARD 4: NOTHING Class ─────────────────────────────────────────────────
    def nothing_visual(L,x,y,w,h,col):
        vx=x+22; vy=y+70; vw=w-44
        col_w=vw//2-10

        # Without NOTHING (bad)
        bx=vx; bw=col_w
        L.append(rect(bx,vy,bw,100,DIMMER,rx=8,op=0.3))
        L.append(rect(bx,vy,bw,100,"none",stroke=RED,sw=1.5,rx=8))
        L.append(txt(bx+bw//2,vy+18,"Without NOTHING class",sz=12,fill=RED,bold=True))
        # Empty hand icon
        L.append(txt(bx+bw//2,vy+44,"🤚",sz=22))
        L.append(arrow_h(bx+bw//2-20,vy+64,bx+bw//2+14,RED,w=2))
        L.append(rect(bx+bw//2+18,vy+52,36,26,RED,rx=4,op=0.2))
        L.append(rect(bx+bw//2+18,vy+52,36,26,"none",stroke=RED,sw=1.5,rx=4))
        L.append(txt(bx+bw//2+36,vy+70,"E?",sz=18,fill=RED,bold=True))
        L.append(txt(bx+bw//2,vy+92,"hallucinated letter ✗",sz=11,fill=RED))

        # With NOTHING (good)
        gx=vx+col_w+20; gw=col_w
        L.append(rect(gx,vy,gw,100,DIMMER,rx=8,op=0.3))
        L.append(rect(gx,vy,gw,100,"none",stroke=col,sw=1.5,rx=8))
        L.append(txt(gx+gw//2,vy+18,"With NOTHING class",sz=12,fill=col,bold=True))
        L.append(txt(gx+gw//2,vy+44,"🤚",sz=22))
        L.append(arrow_h(gx+gw//2-20,vy+64,gx+gw//2+14,col,w=2))
        L.append(rect(gx+gw//2+18,vy+52,56,26,col,rx=4,op=0.2))
        L.append(rect(gx+gw//2+18,vy+52,56,26,"none",stroke=col,sw=1.5,rx=4))
        L.append(txt(gx+gw//2+46,vy+70,"_ idle",sz=14,fill=col,bold=True))
        L.append(txt(gx+gw//2,vy+92,"silent — correct ✓",sz=11,fill=col))

    x,y=positions[3]
    L.append(rect(x,y,CW,CH,CARD,stroke=BORDER,sw=1.5,rx=10))
    L.append(rect(x,y,CW,7,GREEN,rx=10)); L.append(rect(x,y+7,CW,3,GREEN,rx=0))
    L.append(circle(x+36,y+43,22,GREEN,stroke=BG,sw=3))
    L.append(txt(x+36,y+49,"04",sz=17,fill=BG,bold=True))
    L.append(txt(x+70,y+40,"NOTHING Class — Idle Gate",sz=21,fill=WHITE,anchor="start",bold=True))
    L.append(line(x+70,y+58,x+CW-16,y+58,BORDER,w=1))
    nothing_visual(L,x,y,CW,CH,GREEN)
    for i,ln in enumerate([
        "▸  29th class: no hand present → output nothing — prevents false letter emission",
        "▸  Combined with background subtraction: dual-layer defence against noise",
        "▸  Strong representation in training data — key to clean real-world inference",
    ]):
        L.append(txt(x+20,y+CH-65+i*22,ln,sz=13,fill=DIM,anchor="start"))

    # Footer
    L.append(rect(0,H-32,W,32,PANEL,rx=0))
    L.append(line(0,H-32,W,H-32,BORDER,w=1))
    L.append(txt(W//2,H-12,"SignSpeak  ·  Peter Sayegh & Arka Khorchidian  ·  Columbia University 2026",
                 sz=12,fill=DIMMER))

    L.extend(svg_close())
    return build(L)


# ─────────────────────────────────────────────────────────────────────────────
# IMAGE 2: CHALLENGES
# ─────────────────────────────────────────────────────────────────────────────
def make_challenges():
    L = svg_open(W,H)

    # Grid pattern
    L.append('<defs><pattern id="grid2" width="40" height="40" patternUnits="userSpaceOnUse">'
             '<path d="M 40 0 L 0 0 0 40" fill="none" stroke="#1a2233" stroke-width="0.8"/>'
             '</pattern></defs>')
    L.append(f'<rect width="{W}" height="{H}" fill="url(#grid2)"/>')

    # Header accent
    for i,col in enumerate([ORANGE,RED,PURPLE,YELLOW]):
        seg_w=W//4
        L.append(rect(i*seg_w,0,seg_w,5,col))

    L.append(rect(0,5,W,115,PANEL,rx=0))
    L.append(txt(W//2,56,"CHALLENGES",sz=42,fill=WHITE,bold=True))
    L.append(txt(W//2,88,"What we ran into — and how we fixed it",sz=19,fill=DIM))
    L.append(line(0,120,W,120,BORDER,w=1))

    CX=18; CY=134; CW=774; CH=354; GAP=16
    positions=[(CX,CY),(CX+CW+GAP,CY),(CX,CY+CH+GAP),(CX+CW+GAP,CY+CH+GAP)]

    # ── Helper: problem/solution badge ───────────────────────────────────────
    def prob_sol(L,x,y,prob_text,sol_text,pcol=ORANGE,scol=GREEN):
        # Problem box
        L.append(rect(x,y,CW-40,44,DIMMER,rx=6,op=0.3))
        L.append(rect(x,y,CW-40,44,"none",stroke=pcol,sw=1.5,rx=6))
        L.append(rect(x,y,46,44,pcol,rx=6,op=0.25))
        L.append(txt(x+23,y+28,"⚠",sz=20,fill=pcol))
        L.append(txt(x+58,y+17,"PROBLEM",sz=10,fill=pcol,anchor="start",bold=True))
        # wrap problem text
        for j,ln in enumerate(textwrap.wrap(prob_text, width=70)):
            L.append(txt(x+58,y+30+j*15,ln,sz=12.5,fill=WHITE,anchor="start"))

        # Solution box
        sy=y+54
        L.append(rect(x,sy,CW-40,44,DIMMER,rx=6,op=0.3))
        L.append(rect(x,sy,CW-40,44,"none",stroke=scol,sw=1.5,rx=6))
        L.append(rect(x,sy,46,44,scol,rx=6,op=0.25))
        L.append(txt(x+23,sy+28,"✓",sz=22,fill=scol))
        L.append(txt(x+58,sy+17,"SOLUTION",sz=10,fill=scol,anchor="start",bold=True))
        for j,ln in enumerate(textwrap.wrap(sol_text, width=70)):
            L.append(txt(x+58,sy+30+j*15,ln,sz=12.5,fill=WHITE,anchor="start"))

    # ── CARD 1: Domain Gap ────────────────────────────────────────────────────
    def domain_visual(L,x,y,w,h,col):
        vx=x+22; vy=y+72; bw=130; bh=80
        # Kaggle sample (clean)
        L.append(rect(vx,vy,bw,bh,"#0a1f0a",stroke=GREEN,sw=2,rx=6))
        L.append(txt(vx+bw//2,vy+bh//2-8,"🤚",sz=26))
        L.append(txt(vx+bw//2,vy+bh-10,"Studio / clean",sz=10,fill=GREEN))
        L.append(txt(vx+bw//2,vy-12,"Kaggle dataset",sz=11,fill=DIM))

        # vs arrow
        L.append(txt(vx+bw+22,vy+bh//2+5,"≠",sz=28,fill=RED,bold=True))

        # OV2640 sample (noisy/dark)
        ox=vx+bw+60
        L.append(rect(ox,vy,bw,bh,"#1a0a0a",stroke=ORANGE,sw=2,rx=6))
        L.append(txt(ox+bw//2,vy+bh//2-8,"🤚",sz=20,fill=DIM))
        # Noise overlay  dots
        for nx_,ny_ in [(ox+20,vy+15),(ox+80,vy+30),(ox+50,vy+55),(ox+110,vy+20),(ox+35,vy+65)]:
            L.append(f'<circle cx="{nx_}" cy="{ny_}" r="2" fill="#ffffff" opacity="0.3"/>')
        L.append(txt(ox+bw//2,vy+bh-10,"Dark/noisy/close",sz=10,fill=ORANGE))
        L.append(txt(ox+bw//2,vy-12,"OV2640 reality",sz=11,fill=DIM))

        # Fix arrow
        L.append(arrow_h(ox+bw+16,vy+bh//2,ox+bw+68,GREEN,w=2.5))

        # 3000 images fix box
        fx=ox+bw+76
        L.append(rect(fx,vy,130,bh,"#0a2a1a",stroke=GREEN,sw=2,rx=6))
        L.append(txt(fx+65,vy+28,"~3,000",sz=22,fill=GREEN,bold=True))
        L.append(txt(fx+65,vy+48,"OV2640 images",sz=11,fill=WHITE))
        L.append(txt(fx+65,vy+66,"fine-tuned",sz=11,fill=DIM))

    x,y=positions[0]
    L.append(rect(x,y,CW,CH,CARD,stroke=BORDER,sw=1.5,rx=10))
    L.append(rect(x,y,CW,7,ORANGE,rx=10)); L.append(rect(x,y+7,CW,3,ORANGE,rx=0))
    L.append(circle(x+36,y+43,22,ORANGE,stroke=BG,sw=3))
    L.append(txt(x+36,y+49,"01",sz=17,fill=BG,bold=True))
    L.append(txt(x+70,y+40,"Domain Gap: Training vs. Reality",sz=20,fill=WHITE,anchor="start",bold=True))
    L.append(line(x+70,y+58,x+CW-16,y+58,BORDER,w=1))
    domain_visual(L,x,y,CW,CH,ORANGE)
    prob_sol(L, x+20, y+180,
             "Kaggle studio images look nothing like OV2640 output — different depth, noise, exposure.",
             "Captured ~3,000 device-native images. Fine-tuned Block 4 + head for 20 epochs (lr=1e-4).")

    # ── CARD 2: Background Subtraction ────────────────────────────────────────
    def bg_sub_visual(L,x,y,w,h,col):
        vx=x+22; vy=y+72; bw=100; bh=80

        # Reference frame
        L.append(rect(vx,vy,bw,bh,"#0a1520",stroke=BLUE,sw=1.5,rx=5))
        L.append(txt(vx+bw//2,vy+bh//2+5,"Ref\nframe",sz=11,fill=BLUE))
        L.append(txt(vx+bw//2,vy-12,"Boot capture",sz=10,fill=DIM))

        # Light change
        L.append(txt(vx+bw+14,vy+bh//2+5,"☀",sz=24,fill=YELLOW))
        L.append(txt(vx+bw+12,vy+bh-2,"light\nchanges",sz=9,fill=YELLOW,italic=True))

        # Broken frame
        bx=vx+bw+52
        L.append(rect(bx,vy,bw,bh,"#200a0a",stroke=RED,sw=2,rx=5,op=0.8))
        L.append(txt(bx+bw//2,vy+bh//2+5,"ROI\nLost ✗",sz=12,fill=RED,bold=True))

        # Fix
        L.append(arrow_h(bx+bw+10,vy+bh//2,bx+bw+54,GREEN,w=2.5))

        # Button recapture
        fx=bx+bw+62
        L.append(rect(fx,vy+10,100,60,"#0a2a1a",stroke=GREEN,sw=2,rx=8))
        L.append(txt(fx+50,vy+38,"[ BTN ]",sz=14,fill=GREEN,bold=True))
        L.append(txt(fx+50,vy+58,"Recapture",sz=11,fill=DIM))

        L.append(txt(vx+(w-44)//2,vy+bh+16,
                     "config.h: BG_THRESHOLD = 25  ·  Adaptive threshold available as fallback",
                     sz=11,fill=DIM))

    x,y=positions[1]
    L.append(rect(x,y,CW,CH,CARD,stroke=BORDER,sw=1.5,rx=10))
    L.append(rect(x,y,CW,7,BLUE,rx=10)); L.append(rect(x,y+7,CW,3,BLUE,rx=0))
    L.append(circle(x+36,y+43,22,BLUE,stroke=BG,sw=3))
    L.append(txt(x+36,y+49,"02",sz=17,fill=BG,bold=True))
    L.append(txt(x+70,y+40,"Background Subtraction Fragility",sz=20,fill=WHITE,anchor="start",bold=True))
    L.append(line(x+70,y+58,x+CW-16,y+58,BORDER,w=1))
    bg_sub_visual(L,x,y,CW,CH,BLUE)
    prob_sol(L, x+20, y+180,
             "Fixed threshold breaks when ambient lighting changes — shadow or direct sunlight loses the hand ROI.",
             "Boot-time recapture prompt + hardware button to reset reference frame at any time.",
             pcol=BLUE, scol=GREEN)

    # ── CARD 3: Memory Constraints ────────────────────────────────────────────
    def mem_visual(L,x,y,w,h,col):
        vx=x+22; vy=y+72

        # SRAM bar
        sram_w=240; sram_h=36
        L.append(txt(vx,vy-2,"SRAM  (320 KB)",sz=12,fill=DIM,anchor="start"))
        L.append(rect(vx,vy+10,sram_w,sram_h,DIMMER,rx=5))
        # Camera DMA fill
        cam_w=int(sram_w*0.55)
        L.append(rect(vx,vy+10,cam_w,sram_h,"#1a3a5c",rx=5))
        L.append(txt(vx+cam_w//2,vy+10+sram_h//2+5,"Camera DMA",sz=11,fill=BLUE))
        # Stack
        stk_w=int(sram_w*0.2)
        L.append(rect(vx+cam_w,vy+10,stk_w,sram_h,DIMMER,stroke="#333",sw=1,rx=0))
        L.append(txt(vx+cam_w+stk_w//2,vy+10+sram_h//2+5,"Stack",sz=10,fill=DIM))
        # Tensor WARN
        ten_w=sram_w-cam_w-stk_w
        L.append(rect(vx+cam_w+stk_w,vy+10,ten_w,sram_h,RED,rx=5,op=0.6))
        L.append(txt(vx+cam_w+stk_w+ten_w//2,vy+10+sram_h//2+5,"OOM!",sz=10,fill=WHITE,bold=True))
        L.append(txt(vx,vy+10+sram_h+12,"Allocating 50 KB tensor arena in SRAM → heap OOM → reboot",
                     sz=11.5,fill=RED,anchor="start"))

        # Arrow down / solution
        ay=vy+10+sram_h+30
        L.append(txt(vx+140,ay+8,"→  Moved to PSRAM",sz=14,fill=GREEN,bold=True,anchor="start"))

        # PSRAM bar
        vy2=ay+26
        psram_w=sram_w+120; psram_h=sram_h
        L.append(txt(vx,vy2-2,"PSRAM  (8 MB)",sz=12,fill=DIM,anchor="start"))
        L.append(rect(vx,vy2+10,psram_w,psram_h,DIMMER,rx=5))
        # Tensor arena fill
        ta_w=int(psram_w*0.135)
        L.append(rect(vx,vy2+10,ta_w,psram_h,"#0a3a2a",stroke=GREEN,sw=2,rx=5))
        L.append(txt(vx+ta_w//2,vy2+10+psram_h//2+5,"50 KB\narena",sz=10,fill=GREEN))
        # Preproc buffers
        pp_w=int(psram_w*0.06)
        L.append(rect(vx+ta_w,vy2+10,pp_w,psram_h,DIMMER,stroke="#333",sw=1,rx=0))
        L.append(txt(vx+ta_w+pp_w//2,vy2+psram_h//2+14,"pre-\nproc",sz=8,fill=DIM))
        # Free
        free_x=vx+ta_w+pp_w
        L.append(rect(free_x,vy2+10,psram_w-ta_w-pp_w,psram_h,DIMMER,rx=0))
        L.append(txt(free_x+(psram_w-ta_w-pp_w)//2,vy2+10+psram_h//2+5,"Free",sz=11,fill=DIMMER))

    x,y=positions[2]
    L.append(rect(x,y,CW,CH,CARD,stroke=BORDER,sw=1.5,rx=10))
    L.append(rect(x,y,CW,7,PURPLE,rx=10)); L.append(rect(x,y+7,CW,3,PURPLE,rx=0))
    L.append(circle(x+36,y+43,22,PURPLE,stroke=BG,sw=3))
    L.append(txt(x+36,y+49,"03",sz=17,fill=BG,bold=True))
    L.append(txt(x+70,y+40,"ESP32 Memory Constraints",sz=21,fill=WHITE,anchor="start",bold=True))
    L.append(line(x+70,y+58,x+CW-16,y+58,BORDER,w=1))
    mem_visual(L,x,y,CW,CH,PURPLE)
    prob_sol(L, x+20, y+210,
             "50 KB TFLite tensor arena + camera DMA buffers exceeded 320 KB SRAM → crash on boot.",
             "Tensor arena and preprocessing buffers moved to 8 MB PSRAM via ps_malloc(). SRAM kept for DMA.",
             pcol=PURPLE, scol=GREEN)

    # ── CARD 4: Horizontal Flip Bug ────────────────────────────────────────────
    def flip_visual(L,x,y,w,h,col):
        vx=x+22; vy=y+72

        # Two letter pairs showing chirality
        pairs=[("E","Ǝ",YELLOW),("J","J̣",DIM),("d","b",PINK)]
        lw=120; lh=80
        gap_=24
        total=(len(pairs)*lw+(len(pairs)-1)*(gap_+22))
        sx=vx+(w-44-total)//2

        for i,(orig,flipped,pcol) in enumerate(pairs):
            bx=sx+i*(lw+gap_+22)
            # Original
            ow=52
            L.append(rect(bx,vy,ow,lh,"#1a2a1a",stroke=pcol,sw=2,rx=6))
            L.append(txt(bx+ow//2,vy+lh//2+10,orig,sz=34,fill=pcol,bold=True))

            # Flip icon
            L.append(txt(bx+ow+6,vy+lh//2+8,"⇄",sz=20,fill=RED))

            # Flipped
            fx2=bx+ow+22
            L.append(rect(fx2,vy,ow,lh,"#2a1a1a",stroke=RED,sw=2,rx=6))
            L.append(txt(fx2+ow//2,vy+lh//2+10,flipped,sz=34,fill=RED,bold=True))
            L.append(txt(bx+ow+11,vy+lh+14,"Different!",sz=10,fill=RED))

        # X across the flip icon
        L.append(txt(vx+(w-44)//2,vy+lh+36,"Horizontal flip changes letter identity — ASL is chirally distinct",
                     sz=13,fill=YELLOW,bold=True))
        L.append(txt(vx+(w-44)//2,vy+lh+54,"Augmentation pipeline: ✗ H-Flip  ✓ Rotation  ✓ Brightness  ✓ Noise  ✓ Crop",
                     sz=12,fill=DIM))

    x,y=positions[3]
    L.append(rect(x,y,CW,CH,CARD,stroke=BORDER,sw=1.5,rx=10))
    L.append(rect(x,y,CW,7,RED,rx=10)); L.append(rect(x,y+7,CW,3,RED,rx=0))
    L.append(circle(x+36,y+43,22,RED,stroke=BG,sw=3))
    L.append(txt(x+36,y+49,"04",sz=17,fill=BG,bold=True))
    L.append(txt(x+70,y+40,"Flip Augmentation Bug",sz=21,fill=WHITE,anchor="start",bold=True))
    L.append(line(x+70,y+58,x+CW-16,y+58,BORDER,w=1))
    flip_visual(L,x,y,CW,CH,RED)
    prob_sol(L, x+20, y+210,
             "H-flip augmentation silently hurt accuracy — many ASL letters change identity when mirrored.",
             "Removed all horizontal flips. Documented in config.yaml. Other augmentations retained.",
             pcol=RED, scol=GREEN)

    # Footer
    L.append(rect(0,H-32,W,32,PANEL,rx=0))
    L.append(line(0,H-32,W,H-32,BORDER,w=1))
    L.append(txt(W//2,H-12,"SignSpeak  ·  Peter Sayegh & Arka Khorchidian  ·  Columbia University 2026",
                 sz=12,fill=DIMMER))

    L.extend(svg_close())
    return build(L)


# ── Write + convert ────────────────────────────────────────────────────────────
import os
BASE = "/Users/arka/Desktop/SignSpeak"

svg1 = make_design_decisions()
svg2 = make_challenges()

p1_svg = f"{BASE}/slide_design_decisions.svg"
p2_svg = f"{BASE}/slide_challenges.svg"
p1_png = f"{BASE}/slide_design_decisions.png"
p2_png = f"{BASE}/slide_challenges.png"

with open(p1_svg,"w") as f: f.write(svg1)
with open(p2_svg,"w") as f: f.write(svg2)
print("SVGs written")

import cairosvg
cairosvg.svg2png(url=p1_svg, write_to=p1_png, scale=2.0)
cairosvg.svg2png(url=p2_svg, write_to=p2_png, scale=2.0)
print(f"PNGs written:\n  {p1_png}\n  {p2_png}")
