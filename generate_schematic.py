#!/usr/bin/env python3
"""
TPS82130  12V → 5V / 2A Buck Converter Schematic Generator
Output: tps82130_buck_5v.json  (importable into JLCEDA / EasyEDA Standard)

WARNING: TPS82130 rated VIN = 2.5‒6 V.
For a real 12 V design, use TPS62130 (3‒17 V, 3 A) — same pinout.
Vo = 0.6 × (1 + R1/R2) = 0.6 × (1 + 750k/100k) ≈ 5.1 V
"""

import json
import uuid

SEP = "\t#@$"          # EasyEDA intra-component separator
_n  = [0]

def gid():
    _n[0] += 1
    return f"e{_n[0]:06d}"

# ── primitive shape strings (component-relative coords) ──────────────────────

def pin(px, py, rot, name, num, etype="passive"):
    nx = px + (8 if rot == 180 else -8)
    ny = py - 7
    na = "end" if rot == 180 else "start"
    kx = px + (22 if rot == 180 else -22)
    ky = py - 7
    ka = na
    return (f"P~show~show~{etype}~{px}~{py}~{rot}~"
            f"{name}~{num}~{nx}~{ny}~{na}~0~{kx}~{ky}~{ka}~{gid()}~0")

def line(x1, y1, x2, y2, w=1, color="#880000"):
    return f"L~{x1}~{y1}~{x2}~{y2}~{w}~{color}~none~{gid()}~0"

def rect(x, y, w, h, color="#880000"):
    return f"R~{x}~{y}~0~0~{w}~{h}~1~{color}~none~{gid()}~0"

def text(x, y, s, size=9, bold=False, anchor="middle"):
    weight = "bold" if bold else "normal"
    return f"T~{x}~{y}~0~{s}~{anchor}~yes~{size}~~normal~{weight}~{gid()}~0~"

def arc_circle(cx, cy, r, color="#000088"):
    return f"A~{cx}~{cy}~{r}~0~360~1~{color}~{color}~{gid()}~0"

def polyline(pts, w=1, color="#880000"):
    pts_str = " ".join(f"{x} {y}" for x, y in pts)
    return f"PL~{pts_str}~{w}~{color}~none~{gid()}~0"

# ── component builders ────────────────────────────────────────────────────────

def _lib_wrap(x, y, pkg, body_shapes):
    body = SEP.join(body_shapes)
    return f"LIB~{x}~{y}~{pkg}~~0~{gid()}~0~in~1~~{gid()}~0~{SEP}{body}"


def make_ic(x, y, ref, value, pins_l, pins_r, w=80, pin_step=20):
    """Rectangular IC.  pins_l/r = [(name, num, etype), ...]"""
    nl, nr = len(pins_l), len(pins_r)
    h = (max(nl, nr) + 1) * pin_step
    hx, hy = w // 2, h // 2

    shapes = [
        rect(-hx, -hy, w, h),
        text(0, -hy - 12, ref, size=10, bold=True),
        text(0,  hy + 12, value, size=9),
    ]

    coords = {}
    for i, (pname, pnum, etype) in enumerate(pins_l):
        py = -hy + (i + 1) * h // (nl + 1)
        px = -hx - 20
        shapes.append(pin(px, py, 0, pname, pnum, etype))
        coords[pname] = (x + px, y + py)

    for i, (pname, pnum, etype) in enumerate(pins_r):
        py = -hy + (i + 1) * h // (nr + 1)
        px = hx + 20
        shapes.append(pin(px, py, 180, pname, pnum, etype))
        coords[pname] = (x + px, y + py)

    return _lib_wrap(x, y, value, shapes), coords


def make_resistor(x, y, ref, value, vertical=False):
    """US-style zigzag resistor."""
    zz = [(-20,0),(-16,6),(-12,-6),(-8,6),(-4,-6),(0,6),(4,-6),(8,6),(12,-6),(16,6),(20,0)]
    if not vertical:
        shapes = [
            polyline(zz),
            line(-30, 0, -20, 0), line(20, 0, 30, 0),
            pin(-30, 0, 0,   "1", "1"),
            pin( 30, 0, 180, "2", "2"),
            text(0, -14, ref, bold=True),
            text(0,  14, value),
        ]
        p1, p2 = (x-30, y), (x+30, y)
    else:
        vzz = [(0,-20),(6,-16),(-6,-12),(6,-8),(-6,-4),(6,0),(-6,4),(6,8),(-6,12),(6,16),(0,20)]
        shapes = [
            polyline(vzz),
            line(0, -30, 0, -20), line(0, 20, 0, 30),
            pin(0, -30, 270, "1", "1"),
            pin(0,  30,  90, "2", "2"),
            text(-14, 0, ref, bold=True),
            text( 14, 0, value),
        ]
        p1, p2 = (x, y-30), (x, y+30)
    return _lib_wrap(x, y, "R", shapes), p1, p2


def make_capacitor(x, y, ref, value, vertical=True, polarized=False):
    """Capacitor symbol."""
    if vertical:
        shapes = [
            line(-12, -3, 12, -3, w=3),
            line(-12,  3, 12,  3, w=3),
            line(0, -20, 0, -3), line(0, 3, 0, 20),
            pin(0, -20, 270, "1", "1"),
            pin(0,  20,  90, "2", "2"),
            text(-18, 0, ref, bold=True),
            text( 18, 0, value),
        ]
        if polarized:
            shapes.append(text(-8, -12, "+", size=8, bold=True))
        p1, p2 = (x, y-20), (x, y+20)
    else:
        shapes = [
            line(-3, -12, -3, 12, w=3),
            line( 3, -12,  3, 12, w=3),
            line(-20, 0, -3, 0), line(3, 0, 20, 0),
            pin(-20, 0,   0, "1", "1"),
            pin( 20, 0, 180, "2", "2"),
            text(0, -18, ref, bold=True),
            text(0,  18, value),
        ]
        if polarized:
            shapes.append(text(-12, -14, "+", size=8, bold=True))
        p1, p2 = (x-20, y), (x+20, y)
    return _lib_wrap(x, y, "C", shapes), p1, p2


def make_connector(x, y, ref, value, n=2, step=20):
    """N-pin connector (pins on left side)."""
    tot_h = (n - 1) * step + 20
    shapes = [
        rect(-15, -tot_h//2, 30, tot_h, color="#000088"),
        text(0, -tot_h//2 - 14, ref, bold=True),
        text(0,  tot_h//2 + 14, value),
    ]
    coords = {}
    for i in range(n):
        py = -(n-1)*step//2 + i*step
        shapes += [
            line(-20, py, -15, py, color="#000088"),
            arc_circle(-10, py, 4),
        ]
        shapes.append(pin(-20, py, 0, f"P{i+1}", str(i+1), "passive"))
        coords[str(i+1)] = (x - 20, y + py)
    return _lib_wrap(x, y, "CON", shapes), coords

# ── schematic-level primitives ────────────────────────────────────────────────

def wire(x1, y1, x2, y2):
    return f"WIRE~{x1} {y1} {x2} {y2}~~{gid()}~0"

def label(x, y, angle, net):
    return f"NETLABEL~{x}~{y}~{angle}~{net}~{gid()}~0"

def gnd(x, y):
    return f"POWERSYMBOL~{x}~{y}~0~GND~{gid()}~0~GND"

def pwr(x, y, net):
    return f"POWERSYMBOL~{x}~{y}~180~{net}~{gid()}~0~{net}"

def noconn(x, y):
    return f"NOCONNECT~{x}~{y}~{gid()}~0"

def sch_text(x, y, s, size=11, bold=False):
    w = "bold" if bold else "normal"
    return f"TEXT~{x}~{y}~0~{s}~start~yes~{size}~~normal~{w}~{gid()}~0~"

# ── main schematic assembly ───────────────────────────────────────────────────

def build():
    shapes = []

    # ── U1: TPS82130 ──────────────────────────────────────────────────────────
    U1X, U1Y = 500, 330
    u1, u1p = make_ic(
        U1X, U1Y, "U1", "TPS82130",
        pins_l=[("EN",  "1", "input"),
                ("VIN", "2", "power"),
                ("GND", "3", "power"),
                ("GND", "4", "power")],
        pins_r=[("VOUT","5", "output"),
                ("PG",  "6", "output"),
                ("FB",  "7", "input")],
        w=80, pin_step=20,
    )
    shapes.append(u1)

    # ── J1: 12V input connector ───────────────────────────────────────────────
    j1, j1p = make_connector(160, 310, "J1", "12V_IN", n=2, step=20)
    shapes.append(j1)

    # ── Input caps ────────────────────────────────────────────────────────────
    C1X, C1Y = 300, 280
    c1, c1t, c1b = make_capacitor(C1X, C1Y, "C1", "10µF/25V", polarized=True)
    shapes.append(c1)

    C2X, C2Y = 360, 280
    c2, c2t, c2b = make_capacitor(C2X, C2Y, "C2", "100nF")
    shapes.append(c2)

    # ── Output caps ───────────────────────────────────────────────────────────
    C3X, C3Y = 650, 280
    c3, c3t, c3b = make_capacitor(C3X, C3Y, "C3", "22µF/10V", polarized=True)
    shapes.append(c3)

    C4X, C4Y = 710, 280
    c4, c4t, c4b = make_capacitor(C4X, C4Y, "C4", "100nF")
    shapes.append(c4)

    # ── J2: 5V output connector ───────────────────────────────────────────────
    j2, j2p = make_connector(820, 310, "J2", "5V_OUT", n=2, step=20)
    shapes.append(j2)

    # ── Feedback resistors ────────────────────────────────────────────────────
    # R1 top (VOUT → FB), vertical, between VOUT rail and FB node
    R1X, R1Y = 680, 420
    r1, r1t, r1b = make_resistor(R1X, R1Y, "R1", "750kΩ", vertical=True)
    shapes.append(r1)

    # R2 bottom (FB node → GND), vertical
    R2X, R2Y = 680, 490
    r2, r2t, r2b = make_resistor(R2X, R2Y, "R2", "100kΩ", vertical=True)
    shapes.append(r2)

    # ── R3: EN pull-up to VIN ────────────────────────────────────────────────
    R3X, R3Y = 390, 200
    r3, r3l, r3r = make_resistor(R3X, R3Y, "R3", "100kΩ")
    shapes.append(r3)

    # ── Power net labels (avoids long wire runs) ──────────────────────────────
    VIN_NET  = "VIN_12V"
    VOUT_NET = "VOUT_5V"
    FB_NET   = "FB_NODE"
    EN_NET   = "EN_NET"

    # VIN rail labels
    shapes.append(label(j1p["1"][0],  j1p["1"][1],  0, VIN_NET))
    shapes.append(label(c1t[0], c1t[1], 0, VIN_NET))
    shapes.append(label(c2t[0], c2t[1], 0, VIN_NET))
    shapes.append(label(r3l[0], r3l[1], 0, VIN_NET))
    shapes.append(label(u1p["VIN"][0] - 10, u1p["VIN"][1], 0, VIN_NET))

    # VOUT rail labels
    shapes.append(label(u1p["VOUT"][0] + 10, u1p["VOUT"][1], 0, VOUT_NET))
    shapes.append(label(c3t[0], c3t[1], 0, VOUT_NET))
    shapes.append(label(c4t[0], c4t[1], 0, VOUT_NET))
    shapes.append(label(r1t[0], r1t[1], 0, VOUT_NET))
    shapes.append(label(j2p["1"][0], j2p["1"][1], 0, VOUT_NET))

    # FB node: R1 bottom ↔ R2 top ↔ U1 FB pin
    shapes.append(wire(r1b[0], r1b[1], r2t[0], r2t[1]))
    shapes.append(label(r1b[0] + 5, r1b[1], 0, FB_NET))
    shapes.append(label(u1p["FB"][0] + 10, u1p["FB"][1], 0, FB_NET))

    # EN: R3 right → U1 EN
    shapes.append(label(r3r[0], r3r[1], 0, EN_NET))
    shapes.append(label(u1p["EN"][0] - 10, u1p["EN"][1], 0, EN_NET))

    # GND connections
    for pt in [j1p["2"], c1b, c2b,
               (u1p["GND"][0] - 20, u1p["GND"][1]),
               c3b, c4b, r2b, j2p["2"]]:
        shapes.append(gnd(pt[0], pt[1]))

    # PG pin: leave unconnected
    shapes.append(noconn(u1p["PG"][0] + 10, u1p["PG"][1]))

    # ── Notes ─────────────────────────────────────────────────────────────────
    shapes += [
        sch_text(100, 570, "TPS82130  12V → 5V / 2A  Buck Converter", size=13, bold=True),
        sch_text(100, 592, "⚠ TPS82130 rated VIN max = 6 V. Replace with TPS62130 for true 12 V input.", size=10),
        sch_text(100, 610, "Vout = 0.6 × (1 + R1/R2) = 0.6 × (1 + 750k/100k) ≈ 5.1 V", size=10),
        sch_text(100, 628, "C1/C3: low-ESR electrolytic or ceramic X5R/X7R. C2/C4: 0402 ceramic.", size=10),
    ]

    return shapes


def main():
    shapes = build()
    doc = {
        "head": {
            "type": "SCH",
            "c_para": {},
            "uuid": uuid.uuid4().hex[:8],
            "docType": "1",
            "editorVersion": "6.5.40",
            "newgId": True,
            "c_spiceCmd": None,
            "hasIdFlag": True,
            "importFlag": 0,
            "transformList": "",
        },
        "canvas": (
            "CA~1000~1000~#ffffff~yes~#cccccc~10~1500~1500~line~10~pixel~5"
        ),
        "shape": shapes,
        "BBox": {"x": 100, "y": 100, "width": 900, "height": 650},
        "netFlag": "mark",
    }
    out = "tps82130_buck_5v.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
    print(f"✓  Written: {out}")
    print("  Import: JLCEDA → 文件 → 打开 → 选择此 JSON 文件")


if __name__ == "__main__":
    main()
