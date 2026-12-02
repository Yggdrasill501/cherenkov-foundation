#!/usr/bin/env python3
"""Generate the Cherenkov-1 concept drawing set as one multi-page A3 PDF (plus PNG previews).

Cherenkov-1 is a FICTIONAL single-unit light-water SMR in Czechia. Layout, dimensions and ratings are illustrative.
The drawings make no safety determination; every sheet carries a "not for construction" status and empty
check/approve fields for a licensed engineer.

Run from the repo root:
    uv run --with reportlab --with pymupdf python pipeline/scripts/make_drawing_set.py
Writes:
    web/public/drawings/cherenkov-1-drawing-set.pdf
    web/public/drawings/sheets/NN.png   (one preview per sheet)
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

from reportlab.lib.colors import Color, HexColor, white
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.pdfgen.canvas import FILL_EVEN_ODD

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "web" / "public" / "drawings"
PDF_PATH = OUT_DIR / "cherenkov-1-drawing-set.pdf"

W, H = 420.0, 297.0  # A3 landscape, mm
INK = HexColor("#0C0D0A")
GREEN = HexColor("#76B900")
GREEN_DEEP = HexColor("#3D6B00")
GREEN_SOFT = HexColor("#E8F3D1")
WATER = HexColor("#DDEBF6")
G1 = HexColor("#555550")
G2 = HexColor("#9A9A92")
G3 = HexColor("#CDCCC4")
G4 = HexColor("#EEEDE7")
DATE = "2026-12-01"

C: canvas.Canvas  # current canvas, drawn in millimetres


# ---------------------------------------------------------------------------------------------- primitives


def pen(color=INK, w=0.25, dash=None):
    C.setStrokeColor(color)
    C.setLineWidth(w)
    C.setDash(dash or [], 0)


def L(*pts, w=0.25, color=INK, dash=None, close=False, fill=None):
    pen(color, w, dash)
    p = C.beginPath()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if close:
        p.close()
    if fill is not None:
        C.setFillColor(fill)
    C.drawPath(p, stroke=1 if w else 0, fill=1 if fill is not None else 0)


def R(x, y, w, h, lw=0.25, color=INK, fill=None, dash=None):
    pen(color, lw or 0.01, dash)
    if fill is not None:
        C.setFillColor(fill)
    C.rect(x, y, w, h, stroke=1 if lw else 0, fill=1 if fill is not None else 0)


def CIR(x, y, r, lw=0.25, color=INK, fill=None, dash=None):
    pen(color, lw or 0.01, dash)
    if fill is not None:
        C.setFillColor(fill)
    C.circle(x, y, r, stroke=1 if lw else 0, fill=1 if fill is not None else 0)


def ARC(x, y, r, a0, extent, lw=0.25, color=INK, dash=None):
    pen(color, lw, dash)
    C.arc(x - r, y - r, x + r, y + r, a0, extent)


def T(x, y, s, size=2.2, font="Helvetica", anchor="l", color=INK, angle=0):
    C.saveState()
    C.setFillColor(color)
    C.setFont(font, size)
    C.translate(x, y)
    if angle:
        C.rotate(angle)
    {"l": C.drawString, "c": C.drawCentredString, "r": C.drawRightString}[anchor](0, 0, s)
    C.restoreState()


def TB(x, y, s, size=2.2, **kw):
    T(x, y, s, size, font="Helvetica-Bold", **kw)


def hatch(build, bbox, spacing=1.2, angle=45, color=G2, lw=0.12, even_odd=False):
    C.saveState()
    p = C.beginPath()
    build(p)
    C.clipPath(p, stroke=0, fill=0, fillMode=FILL_EVEN_ODD if even_odd else None)
    x0, y0, x1, y1 = bbox
    pen(color, lw)
    d = math.hypot(x1 - x0, y1 - y0)
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)
    nx, ny = -uy, ux
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    n = int(d / spacing) + 1
    for i in range(-n, n + 1):
        ox, oy = cx + nx * i * spacing, cy + ny * i * spacing
        C.line(ox - ux * d, oy - uy * d, ox + ux * d, oy + uy * d)
    C.restoreState()


def hatch_rect(x, y, w, h, **kw):
    hatch(lambda p: p.rect(x, y, w, h), (x, y, x + w, y + h), **kw)


def hatch_poly(pts, **kw):
    def b(p):
        p.moveTo(*pts[0])
        for q in pts[1:]:
            p.lineTo(*q)
        p.close()

    xs, ys = [q[0] for q in pts], [q[1] for q in pts]
    hatch(b, (min(xs), min(ys), max(xs), max(ys)), **kw)


def hatch_ring(x, y, r_in, r_out, **kw):
    def b(p):
        p.circle(x, y, r_out)
        p.circle(x, y, r_in)

    hatch(b, (x - r_out, y - r_out, x + r_out, y + r_out), even_odd=True, **kw)


def concrete_rect(x, y, w, h, lw=0.35):
    R(x, y, w, h, lw=0, fill=white)
    hatch_rect(x, y, w, h, spacing=0.9, color=G2)
    R(x, y, w, h, lw=lw)


def arrow(x1, y1, x2, y2, w=0.35, color=INK, head=2.2, dash=None):
    L((x1, y1), (x2, y2), w=w, color=color, dash=dash)
    a = math.atan2(y2 - y1, x2 - x1)
    hw = head * 0.38
    p1 = (x2 - head * math.cos(a) + hw * math.sin(a), y2 - head * math.sin(a) - hw * math.cos(a))
    p2 = (x2 - head * math.cos(a) - hw * math.sin(a), y2 - head * math.sin(a) + hw * math.cos(a))
    L((x2, y2), p1, p2, w=0.01, color=color, close=True, fill=color)


def flow(pts, w=0.45, color=INK, dash=None, every=None):
    """Polyline with an arrowhead at the end (and optionally mid-segment arrows)."""
    for a, b in zip(pts[:-2], pts[1:-1]):
        L(a, b, w=w, color=color, dash=dash)
    arrow(*pts[-2], *pts[-1], w=w, color=color, dash=dash)


def dim_h(x1, x2, y, label, ref=None, size=1.8):
    if ref is not None:
        s = 1 if y > ref else -1
        for x in (x1, x2):
            L((x, ref + s * 1.0), (x, y + s * 1.2), w=0.13, color=G1)
    L((x1, y), (x2, y), w=0.13, color=G1)
    for x in (x1, x2):
        L((x - 0.7, y - 0.7), (x + 0.7, y + 0.7), w=0.3, color=G1)
    T((x1 + x2) / 2, y + 0.8, label, size, anchor="c", color=G1)


def dim_v(y1, y2, x, label, ref=None, size=1.8):
    if ref is not None:
        s = 1 if x > ref else -1
        for y in (y1, y2):
            L((ref + s * 1.0, y), (x + s * 1.2, y), w=0.13, color=G1)
    L((x, y1), (x, y2), w=0.13, color=G1)
    for y in (y1, y2):
        L((x - 0.7, y - 0.7), (x + 0.7, y + 0.7), w=0.3, color=G1)
    T(x - 0.8, (y1 + y2) / 2, label, size, anchor="c", color=G1, angle=90)


def bubble(x, y, label, r=2.6):
    CIR(x, y, r, lw=0.25, fill=white)
    TB(x, y - 0.85, label, 2.3, anchor="c")


def grid_v(x, y0, y1, label):
    L((x, y0), (x, y1), w=0.13, color=G2, dash=[5, 1, 0.8, 1])
    bubble(x, y1 + 3.0, label)


def grid_h(y, x0, x1, label):
    L((x0, y), (x1, y), w=0.13, color=G2, dash=[5, 1, 0.8, 1])
    bubble(x0 - 3.0, y, label)


def tag(x, y, n, r=2.0):
    CIR(x, y, r, lw=0.25, fill=INK)
    TB(x, y - 0.7, str(n), 1.9, anchor="c", color=white)


def level(x, y, label, note="", left=False):
    L((x - 1.3, y + 1.6), (x + 1.3, y + 1.6), (x, y), w=0.2, close=True, fill=white)
    L((x, y), (x + (-14 if left else 14), y), w=0.13, color=G1)
    if left:
        T(x - 2, y + 0.8, label, 2.0, anchor="r")
        if note:
            T(x - 2, y - 2.4, note, 1.6, anchor="r", color=G1)
    else:
        T(x + 2, y + 0.8, label, 2.0)
        if note:
            T(x + 2, y - 2.4, note, 1.6, color=G1)


def section_mark(x, y, label, up=True):
    CIR(x, y, 3.0, lw=0.3, fill=white)
    TB(x, y - 0.9, label, 2.6, anchor="c")
    s = 1 if up else -1
    L((x - 2.4, y + s * 2.2), (x + 2.4, y + s * 2.2), (x, y + s * 5.2), w=0.01, close=True, fill=INK)


def north_arrow(x, y, r=7):
    CIR(x, y, r, lw=0.3)
    L((x, y + r - 0.5), (x - 2.4, y - r + 1.5), (x, y - r + 3.5), w=0.2, close=True, fill=INK)
    L((x, y + r - 0.5), (x + 2.4, y - r + 1.5), (x, y - r + 3.5), w=0.2, close=True, fill=white)
    TB(x, y + r + 1.5, "N", 3.2, anchor="c")


def scale_bar(x, y, mm_per_m, steps, label_unit="m"):
    """steps: list of metre marks, e.g. [0, 50, 100, 200]."""
    for i in range(len(steps) - 1):
        x0 = x + steps[i] * mm_per_m
        x1 = x + steps[i + 1] * mm_per_m
        R(x0, y, x1 - x0, 1.6, lw=0.2, fill=INK if i % 2 == 0 else white)
    for s in steps:
        T(x + s * mm_per_m, y + 2.4, f"{s}", 1.8, anchor="c")
    T(x + steps[-1] * mm_per_m + 3, y + 0.2, label_unit, 1.8)


def stair(x, y, w, h, n=10, vertical=True):
    R(x, y, w, h, lw=0.2, fill=white)
    if vertical:
        for i in range(1, n):
            L((x, y + h * i / n), (x + w, y + h * i / n), w=0.1, color=G1)
        arrow(x + w / 2, y + 1, x + w / 2, y + h - 1, w=0.15, head=1.4)
    else:
        for i in range(1, n):
            L((x + w * i / n, y), (x + w * i / n, y + h), w=0.1, color=G1)
        arrow(x + 1, y + h / 2, x + w - 1, y + h / 2, w=0.15, head=1.4)


def door(x, y, w, a0):
    """Door leaf of width w hinged at (x, y), swinging through 90° from angle a0."""
    a = math.radians(a0)
    L((x, y), (x + w * math.cos(a), y + w * math.sin(a)), w=0.2)
    ARC(x, y, w, a0, 90, lw=0.1, color=G1)


def table(x, y_top, cols, rows, row_h=3.4, size=1.8, header=True):
    """cols: list of (title, width). Draws a ruled table downward from y_top. Returns bottom y."""
    total = sum(wd for _, wd in cols)
    y = y_top
    if header:
        R(x, y - row_h, total, row_h, lw=0.2, fill=G4)
        cx = x
        for title, wd in cols:
            TB(cx + 1, y - row_h + 1.0, title, size)
            cx += wd
        y -= row_h
    for row in rows:
        R(x, y - row_h, total, row_h, lw=0.15)
        cx = x
        for (_, wd), cell in zip(cols, row):
            T(cx + 1, y - row_h + 1.0, str(cell), size)
            cx += wd
        y -= row_h
    cx = x
    for _, wd in cols[:-1]:
        cx += wd
        L((cx, y_top), (cx, y), w=0.15)
    return y


# ---------------------------------------------------------------------------------------------- frame


SHEETS: list[tuple[str, str, str]] = []  # (number, title, scale), filled by @sheet


def frame(idx: int, notes: list[str]):
    num, title, scale = SHEETS[idx]
    total = len(SHEETS)

    # watermark under everything
    C.saveState()
    C.setFillColor(HexColor("#F3F3EE"))
    C.setFont("Helvetica-Bold", 20)
    C.translate(210, 175)
    C.rotate(18)
    C.drawCentredString(0, 0, "CONCEPT  ·  NOT FOR CONSTRUCTION")
    C.restoreState()

    R(10, 10, 400, 277, lw=0.35)
    R(15, 15, 390, 267, lw=0.7)
    # zone markers
    for i in range(8):
        x0 = 15 + 390 * i / 8
        if i:
            L((x0, 10), (x0, 15), w=0.25)
            L((x0, 282), (x0, 287), w=0.25)
        xm = x0 + 390 / 16
        T(xm, 11.6, str(i + 1), 2.2, anchor="c")
        T(xm, 283.6, str(i + 1), 2.2, anchor="c")
    for j in range(6):
        y0 = 15 + 267 * j / 6
        if j:
            L((10, y0), (15, y0), w=0.25)
            L((405, y0), (410, y0), w=0.25)
        ym = y0 + 267 / 12 - 0.8
        T(12.5, ym, "ABCDEF"[5 - j], 2.2, anchor="c")
        T(407.5, ym, "ABCDEF"[5 - j], 2.2, anchor="c")

    # bottom strip
    L((15, 62), (405, 62), w=0.5)
    L((215, 15), (215, 62), w=0.5)
    L((285, 15), (285, 62), w=0.5)

    TB(18, 57.5, "NOTES", 2.2)
    for i, n in enumerate(notes):
        T(18, 53.2 - i * 3.5, f"{i + 1}.  {n}", 1.85)

    # revisions + sign-off
    TB(218, 57.5, "REVISIONS", 2.2)
    table(218, 55.5, [("REV", 8), ("DATE", 16), ("DESCRIPTION", 34), ("BY", 6)],
          [["0", DATE, "First issue, internal review", "AI"]], row_h=3.4, size=1.7)
    TB(218, 41.5, "SIGN-OFF (licensed engineers)", 1.9)
    for k, who in enumerate(["Checked", "Approved"]):
        yy = 35.5 - k * 9
        T(218, yy, who, 1.8, color=G1)
        L((232, yy - 0.5), (282, yy - 0.5), w=0.15, color=G1)
        T(232, yy - 3.2, "pending · name, licence no., date", 1.5, color=G2)
    T(218, 18.0, "Drawings record design intent only.", 1.5, color=G1)

    # title block
    x0, x1 = 285, 405
    R(x0, 54, x1 - x0, 8, lw=0, fill=GREEN)
    TB(x0 + 3, 56.6, "Cherenkov Foundation", 3.2)
    T(x1 - 3, 56.8, "ENGINEERING · CONCEPT", 1.8, anchor="r")
    L((x0, 47), (x1, 47), w=0.2)
    T(x0 + 2, 51.6, "PROJECT", 1.5, color=G1)
    TB(x0 + 2, 48.5, "CHERENKOV-1  ·  single-unit LWR SMR  ·  CZ (fictional)", 2.0)
    L((x0, 38), (x1, 38), w=0.2)
    T(x0 + 2, 44.6, "TITLE", 1.5, color=G1)
    TB(x0 + 2, 40.2, title, 3.0 if len(title) < 46 else 2.5)
    L((x0, 31), (x1, 31), w=0.2)
    L((x0, 25), (x1, 25), w=0.2)
    L((x0, 20), (x1, 20), w=0.2)
    for xs in (x0 + 50, x0 + 80):
        L((xs, 25), (xs, 38), w=0.2)
    cells = [(x0, "DRAWING NO.", num, 3.2), (x0 + 50, "REV", "0", 3.2), (x0 + 80, "SCALE", scale, 2.6)]
    for cx, lab, val, sz in cells:
        T(cx + 2, 35.6, lab, 1.5, color=G1)
        TB(cx + 2, 32.0, val, sz)
    for cx, lab, val in [(x0, "DATE", DATE), (x0 + 50, "SHEET", f"{idx + 1} / {total}"), (x0 + 80, "SIZE", "A3")]:
        T(cx + 2, 28.8, lab, 1.5, color=G1)
        TB(cx + 2, 26.0, val, 2.2)
    T(x0 + 2, 21.6, "Drawn: AI agent (draft)   ·   Checked: pending   ·   Approved: pending", 1.75)
    R(x0, 15, x1 - x0, 5, lw=0, fill=INK)
    TB(x0 + 2, 16.6, "STATUS: CONCEPT  —  NOT FOR CONSTRUCTION", 2.1, color=white)
    T(x1 - 2, 16.7, "fictional project", 1.6, anchor="r", color=GREEN)


# ---------------------------------------------------------------------------------------------- site model
# Site coordinates in metres (x east, y north). Shared by site plan, GA, foundations and logistics.

BUILDINGS = [
    # tag, name, x, y, w, h
    (2, "Auxiliary building (AB)", 356, 244, 40, 52),
    (3, "Turbine hall (TH)", 396, 236, 100, 44),
    (4, "Control building (CB)", 304, 214, 52, 30),
    (5, "Emergency diesel bldg. A / B", 262, 290, 30, 18),
    (5, None, 262, 232, 30, 18),
    (6, "Main transformer area", 500, 248, 24, 22),
    (9, "Circulating water pump house", 430, 108, 26, 18),
    (10, "Raw water intake & treatment", 40, 60, 50, 30),
    (11, "Radwaste building", 356, 310, 40, 28),
    (12, "Interim fuel & waste store", 440, 318, 60, 30),
    (13, "Administration & access control", 100, 226, 50, 40),
    (14, "Workshop & warehouse", 110, 318, 60, 36),
    (15, "Fire station", 166, 166, 26, 20),
]
RB = (330, 270)  # reactor building centre; enclosure 52 × 52, containment Ø 44.4 outer
CT_CELLS = [(300 + 18 * i, 60 + 20 * j) for i in range(6) for j in range(2)]  # 2 × 6 mechanical-draft cells
SWITCHYARD = (590, 210, 120, 150)
LAYDOWN = (560, 30, 150, 120)
PARKING = (30, 330, 60, 60)
BOUNDARY = [(10, 20), (730, 10), (750, 300), (700, 470), (40, 460), (0, 250)]
FENCE = (225, 150, 330, 225)  # protected area, x y w h
ROADS = [
    [(215, 140), (575, 140), (575, 390), (215, 390), (215, 140)],
    [(0, 250), (215, 250)],
    [(575, 300), (590, 300)],
    [(400, 140), (400, 55)],
    [(215, 200), (120, 120), (90, 75)],
    [(215, 330), (175, 330), (175, 360)],
    [(575, 160), (630, 120), (630, 90)],
]

LEGEND = [
    (1, "Reactor building (RB)"),
    (2, "Auxiliary building (AB)"),
    (3, "Turbine hall (TH)"),
    (4, "Control building (CB)"),
    (5, "Emergency diesel bldgs A / B"),
    (6, "Main transformer area"),
    (7, "400 kV switchyard"),
    (8, "Cooling towers, 2 × 6 cells"),
    (9, "Circulating water pump house"),
    (10, "Raw water intake & treatment"),
    (11, "Radwaste building"),
    (12, "Interim fuel & waste store"),
    (13, "Administration & access"),
    (14, "Workshop & warehouse"),
    (15, "Fire station"),
    (16, "Parking"),
    (17, "Laydown (temporary)"),
]


def site(ox, oy, k, faint=False, tags=True, contours=True):
    X = lambda x: ox + x * k  # noqa: E731
    Y = lambda y: oy + y * k  # noqa: E731
    P = lambda x, y: (X(x), Y(y))  # noqa: E731
    ink = G2 if faint else INK
    thin = 0.15 if k < 0.3 else 0.2

    if contours:
        for i, base in enumerate(range(40, 480, 60)):
            y0 = base
            pts = [(X(0), Y(y0)), (X(250), Y(y0 + 40)), (X(500), Y(y0 - 30)), (X(760), Y(y0 + 25))]
            pen(G3, 0.13)
            C.bezier(*pts[0], *pts[1], *pts[2], *pts[3])
            if not faint and k >= 0.3:
                T(X(14), Y(y0 + 5), f"{446 + 2 * i}", 1.5, color=G2)

    # roads under everything
    for r in ROADS:
        L(*[P(*q) for q in r], w=max(7 * k, 0.6), color=G4 if not faint else HexColor("#F4F3EF"))
        if k >= 0.3:
            L(*[P(*q) for q in r], w=0.1, color=G2, dash=[2, 2])

    # boundary + fence
    L(*[P(*q) for q in BOUNDARY], w=0.35, color=ink, dash=[6, 1.2, 1, 1.2], close=True)
    fx, fy, fw, fh = FENCE
    R(X(fx), Y(fy), fw * k, fh * k, lw=0.25, color=ink, dash=[2, 1])
    R(X(fx) - 1.0, Y(fy) - 1.0, fw * k + 2.0, fh * k + 2.0, lw=0.15, color=ink, dash=[2, 1])

    # parking + laydown
    px, py, pw, ph = PARKING
    R(X(px), Y(py), pw * k, ph * k, lw=thin, color=ink, fill=white)
    for i in range(1, 12):
        L(P(px + 5 * i, py + 2), P(px + 5 * i, py + 24), w=0.08, color=G2)
        L(P(px + 5 * i, py + 36), P(px + 5 * i, py + 58), w=0.08, color=G2)
    lx, ly, lw_, lh = LAYDOWN
    R(X(lx), Y(ly), lw_ * k, lh * k, lw=thin, color=ink, dash=[3, 1.5])
    if not faint:
        hatch_rect(X(lx), Y(ly), lw_ * k, lh * k, spacing=3.0, color=G3)

    # switchyard
    sx, sy, sw, sh = SWITCHYARD
    R(X(sx), Y(sy), sw * k, sh * k, lw=thin, color=ink, dash=[2, 1], fill=white)
    for i in range(1, 6):
        L(P(sx + 8, sy + sh * i / 6), P(sx + sw - 8, sy + sh * i / 6), w=0.1, color=G2)
    for i in range(1, 8):
        L(P(sx + sw * i / 8, sy + 10), P(sx + sw * i / 8, sy + sh - 10), w=0.1, color=G2)

    # cooling towers
    for cx, cy in CT_CELLS:
        R(X(cx), Y(cy), 18 * k, 20 * k, lw=thin, color=ink, fill=white)
        CIR(X(cx + 9), Y(cy + 10), 7 * k, lw=0.1, color=G1)
    # CW pipes CT -> pump house -> TH
    L(P(408, 80), P(443, 80), P(443, 108), w=0.2, color=G1, dash=[1.5, 1])
    L(P(443, 126), P(443, 236), w=0.2, color=G1, dash=[1.5, 1])
    L(P(452, 126), P(452, 236), w=0.2, color=G1, dash=[1.5, 1])

    # buildings
    for _, _, x, y, w, h in BUILDINGS:
        R(X(x), Y(y), w * k, h * k, lw=0.3 if not faint else 0.2, color=ink, fill=white)
    cx, cy = RB
    R(X(cx - 26), Y(cy - 26), 52 * k, 52 * k, lw=0.3, color=ink, fill=white)
    CIR(X(cx), Y(cy), 22.2 * k, lw=0.35 if not faint else 0.2, color=ink, fill=G4 if not faint else white)

    # trees along the west and north boundary
    if k >= 0.3 and not faint:
        for i in range(14):
            CIR(X(22 + (i % 2) * 6), Y(280 + i * 12), 2.6 * k * 1.6, lw=0.1, color=G2)
        for i in range(22):
            CIR(X(70 + i * 28), Y(452 - (i % 3) * 5), 2.6 * k * 1.6, lw=0.1, color=G2)

    if tags:
        tag_pos = {
            1: (cx - 4, cy + 6), 2: (376, 270), 3: (446, 258), 4: (330, 229), 5: (277, 299), 6: (512, 259),
            7: (650, 285), 8: (354, 103), 9: (443, 117), 10: (65, 75), 11: (376, 324), 12: (470, 333),
            13: (125, 246), 14: (140, 336), 15: (179, 176), 16: (60, 360), 17: (635, 90),
        }
        for n, (tx, ty) in tag_pos.items():
            tag(X(tx), Y(ty), n, r=2.0 if k >= 0.3 else 1.4)
        tag(X(277), Y(241), 5, r=2.0 if k >= 0.3 else 1.4)
    return X, Y


# ---------------------------------------------------------------------------------------------- sheets

DRAW_FNS = []


def sheet(num, title, scale):
    def deco(fn):
        SHEETS.append((num, title, scale))
        DRAW_FNS.append(fn)
        return fn

    return deco


@sheet("G-000", "Cover sheet and drawing register", "—")
def cover(i):
    frame(i, [
        "Cherenkov-1 is a fictional project used to demonstrate Cherenkov Foundation's engineering agents.",
        "Site, layout, dimensions and ratings are illustrative. Concept stage: not for construction or procurement.",
        "These drawings make no safety determination. Adequacy is for the regulator and licensed engineers.",
        "Dimensions in metres unless noted. Levels in metres relative to ±0.000 = finished ground floor, power block.",
        "Regulatory requirements are traced in the compliance matrix, not on drawings. No sheet is a submission.",
        "Reactor vendor data (RPV, internals, safety systems) shown schematically only, as envelopes.",
        "Issued as one set; sheets reference each other by drawing number.",
        "Generated from the project facts model. Re-issue the whole set after any change to the facts.",
        "Do not scale from print; use stated dimensions.",
    ])
    TB(25, 252, "CHERENKOV-1", 18)
    R(25, 245, 150, 1.6, lw=0, fill=GREEN)
    T(25, 236, "Concept drawing set  ·  Revision 0", 6)
    T(25, 228, "Single-unit light-water small modular reactor  ·  fictional project, Czechia", 3.4, color=G1)

    TB(25, 214, "DRAWING REGISTER", 2.6)
    rows = [[n, t, s, "0", "concept"] for n, t, s in SHEETS]
    table(25, 210, [("NO.", 18), ("TITLE", 104), ("SCALE", 22), ("REV", 10), ("STATUS", 22)], rows, row_h=4.2, size=2.1)

    TB(215, 214, "ABBREVIATIONS", 2.6)
    abbr = [
        ("AB", "Auxiliary building"), ("CB", "Control building"), ("CT", "Cooling tower"), ("CW", "Circulating water"),
        ("EDG", "Emergency diesel generator"), ("GCB", "Generator circuit breaker"), ("LWR", "Light-water reactor"),
        ("MCR", "Main control room"), ("MSIV", "Main steam isolation valve"), ("MT", "Main transformer"),
        ("RB", "Reactor building"), ("RPV", "Reactor pressure vessel"), ("SFP", "Spent fuel pool"),
        ("SMR", "Small modular reactor"), ("SST", "Standby (start-up) transformer"), ("TH", "Turbine hall"),
        ("UAT", "Unit auxiliary transformer"), ("BH", "Geotechnical borehole"),
    ]
    for j, (a, d) in enumerate(abbr):
        col, row = divmod(j, 9)
        TB(215 + col * 95, 207 - row * 4.2, a, 2.1)
        T(229 + col * 95, 207 - row * 4.2, d, 2.1)

    TB(215, 160, "KEY PLAN", 2.6)
    R(215, 70, 185, 86, lw=0.2, color=G2)
    site(222, 78, 0.22, tags=True, contours=False)
    T(397, 73, "see C-001", 1.8, anchor="r", color=G1)


@sheet("C-001", "Site layout plan", "1:2500")
def site_plan(i):
    frame(i, [
        "Site coordinates: local grid, metres. Origin at survey point SP-0 (south-west corner). Not a geodetic datum.",
        "Contours at 2 m intervals, illustrative. Finished ground floor of the power block ±0.000 = 452.00 (assumed).",
        "Protected area: double fence with 6 m clear zone. Security layout by others; not shown in detail.",
        "Cooling water: mechanical-draft towers, closed loop. Make-up from raw water intake (10).",
        "Heavy-haul route and laydown: see G-201. Building footprints: see A-101.",
        "Exclusion zone and emergency planning boundaries are licensing inputs; not shown on this sheet.",
    ])
    k = 0.4
    ox, oy = 22, 80
    X, Y = site(ox, oy, k)
    # coordinate ticks
    for e in range(0, 761, 100):
        L((X(e), Y(0) - 3), (X(e), Y(0) - 1), w=0.2)
        T(X(e), Y(0) - 6, f"E {e}", 1.7, anchor="c")
    for n in range(0, 481, 100):
        L((X(0) - 3, Y(n)), (X(0) - 1, Y(n)), w=0.2)
        T(X(0) - 4, Y(n) - 0.6, f"N {n}", 1.7, anchor="r")
    scale_bar(X(0), 66.5, k, [0, 50, 100, 200, 300])

    # legend
    lx = 336
    north_arrow(392, 266)
    TB(lx, 272, "LEGEND", 2.6)
    for j, (n, name) in enumerate(LEGEND):
        tag(lx + 2, 266 - j * 4.6, n, r=1.8)
        T(lx + 6, 265.3 - j * 4.6, name, 1.9)
    yy = 266 - len(LEGEND) * 4.6 - 3
    lines = [
        ("Site boundary", dict(w=0.35, dash=[6, 1.2, 1, 1.2])),
        ("Protected area fence", dict(w=0.25, dash=[2, 1])),
        ("Road", dict(w=2.6, color=G4)),
        ("CW pipe (buried)", dict(w=0.2, color=G1, dash=[1.5, 1])),
        ("Contour, 2 m", dict(w=0.13, color=G3)),
    ]
    for j, (name, kw) in enumerate(lines):
        L((lx, yy - j * 4.4), (lx + 10, yy - j * 4.4), **kw)
        T(lx + 13, yy - j * 4.4 - 0.7, name, 1.9)


# GA mapping (shared by A-101 and S-101): 1:750
GA_K = 4 / 3
GA_OX, GA_OY = 25, 72


def GX(x):
    return GA_OX + (x - 255) * GA_K


def GY(y):
    return GA_OY + (y - 205) * GA_K


def ga_grid():
    cols = list(range(260, 521, 20))
    rows = list(range(210, 341, 20))
    for j, x in enumerate(cols):
        grid_v(GX(x), GY(205), GY(345), str(j + 1))
    for j, y in enumerate(rows):
        grid_h(GY(y), GX(255) + 2, GX(525), "ABCDEFG"[j])


def room(x, y, w, h, label, code=None, lw=0.2, size=1.6):
    R(GX(x), GY(y), w * GA_K, h * GA_K, lw=lw, fill=white)
    lines = label.split("\n")
    cy = GY(y + h / 2) + (len(lines) - 1) * 1.1
    for j, ln in enumerate(lines):
        T(GX(x + w / 2), cy - j * 2.2, ln, size, anchor="c")
    if code:
        T(GX(x + w / 2), cy - len(lines) * 2.2 - 0.2, f"{code} · {w * h:.0f} m²", 1.35, anchor="c", color=G1)


@sheet("A-101", "Power block general arrangement, level ±0.000", "1:750")
def ga_plan(i):
    frame(i, [
        "Plan cut at +1.500 above finished floor. Structural grid 20 m, both directions.",
        "Room areas are gross, measured to wall centrelines. Room functions indicative, by system.",
        "Reactor building: circular containment inside a square enclosure. Pool walls shown cut.",
        "Main control room is in the control building at +12.000; see I-101.",
        "Train A and train B rooms are separated by fire barriers; routing of trains by others.",
        "Section A-A: see A-301. Foundations: see S-101.",
    ])
    ga_grid()
    # outer walls
    # reactor building
    cx, cy = RB
    R(GX(cx - 26), GY(cy - 26), 52 * GA_K, 52 * GA_K, lw=0.6, fill=white)
    for (sx, sy) in [(cx - 26, cy - 26), (cx + 19, cy - 26), (cx - 26, cy + 19), (cx + 19, cy + 19)]:
        stair(GX(sx + 1), GY(sy + 1), 6 * GA_K, 6 * GA_K, n=8)
    CIR(GX(cx), GY(cy), 22.2 * GA_K, lw=0.4, fill=white)
    hatch_ring(GX(cx), GY(cy), 21 * GA_K, 22.2 * GA_K, spacing=0.6, color=G1)
    CIR(GX(cx), GY(cy), 21 * GA_K, lw=0.3)
    # pools (cut)
    for (px, py, pw, ph, lab) in [(cx - 12, cy - 5, 16, 10, "Reactor pool"), (cx + 6, cy - 6, 10, 12, "SFP")]:
        R(GX(px - 1.5), GY(py - 1.5), (pw + 3) * GA_K, (ph + 3) * GA_K, lw=0.3, fill=white)
        hatch_rect(GX(px - 1.5), GY(py - 1.5), (pw + 3) * GA_K, (ph + 3) * GA_K, spacing=0.6, color=G1)
        R(GX(px), GY(py), pw * GA_K, ph * GA_K, lw=0.3, fill=WATER)
        T(GX(px + pw / 2), GY(py + ph / 2) - 0.6, lab, 1.6, anchor="c")
    R(GX(cx + 4), GY(cy - 1.5), 2 * GA_K, 3 * GA_K, lw=0.2, fill=WATER)
    TB(GX(cx), GY(cy + 13), "REACTOR BUILDING", 2.0, anchor="c")
    T(GX(cx), GY(cy + 10.5), "containment Ø 42.0 internal", 1.5, anchor="c", color=G1)
    # equipment hatch
    R(GX(cx + 19.5), GY(cy + 8), 3.5 * GA_K, 5 * GA_K, lw=0.3, fill=G4)
    T(GX(cx + 18), GY(cy + 15), "equipment hatch", 1.35, anchor="c", color=G1)

    # auxiliary building rooms
    R(GX(356), GY(244), 40 * GA_K, 52 * GA_K, lw=0.6)
    room(356, 244, 20, 18, "Fuel receipt\n& handling", "AB-0.01")
    room(376, 244, 20, 18, "Liquid waste\ntreatment", "AB-0.02")
    room(356, 262, 40, 6, "Pipe gallery / corridor", None, size=1.4)
    room(356, 268, 20, 28, "HVAC,\ncontrolled area", "AB-0.04")
    room(376, 268, 20, 28, "Chemistry\nlaboratories", "AB-0.05")
    R(GX(356), GY(244), 40 * GA_K, 52 * GA_K, lw=0.6)
    TB(GX(376), GY(298.5), "AUXILIARY BUILDING", 1.9, anchor="c")

    # control building
    room(304, 214, 17, 30, "Electrical\nroom\ntrain A", "CB-0.01")
    room(321, 214, 18, 30, "Access,\nstair & lift\ncore", "CB-0.02")
    room(339, 214, 17, 30, "Electrical\nroom\ntrain B", "CB-0.03")
    R(GX(304), GY(214), 52 * GA_K, 30 * GA_K, lw=0.6)
    stair(GX(323), GY(216), 5 * GA_K, 8 * GA_K, n=8)
    TB(GX(330), GY(210.5), "CONTROL BUILDING  (MCR at +12.000)", 1.8, anchor="c")

    # diesel buildings
    for y0, tr in [(290, "A"), (232, "B")]:
        R(GX(262), GY(y0), 30 * GA_K, 18 * GA_K, lw=0.6, fill=white)
        R(GX(266), GY(y0 + 5), 16 * GA_K, 8 * GA_K, lw=0.25, fill=G4)
        R(GX(284), GY(y0 + 4), 5 * GA_K, 10 * GA_K, lw=0.15, dash=[1, 0.8])
        T(GX(274), GY(y0 + 8.4), f"EDG-{tr}", 1.7, anchor="c")
        T(GX(286.5), GY(y0 + 8.4), "tank", 1.3, anchor="c", color=G1)
        TB(GX(277), GY(y0 + 19.5) if tr == "A" else GY(y0 - 3.5), f"DIESEL BUILDING {tr}", 1.7, anchor="c")

    # radwaste
    room(356, 310, 40, 28, "Radwaste building", "RW-0.01", lw=0.6, size=1.8)

    # turbine hall
    R(GX(396), GY(236), 100 * GA_K, 44 * GA_K, lw=0.6, fill=white)
    for y0 in (239, 277):
        L((GX(398), GY(y0)), (GX(494), GY(y0)), w=0.2, color=G1, dash=[3, 1])
    R(GX(412), GY(250), 58 * GA_K, 16 * GA_K, lw=0.35, fill=G4)
    for x0, x1, lab in [(414, 424, "HP"), (428, 442, "LP 1"), (444, 458, "LP 2"), (460, 469, "GEN")]:
        R(GX(x0), GY(252), (x1 - x0) * GA_K, 12 * GA_K, lw=0.25, fill=white)
        T(GX((x0 + x1) / 2), GY(257.5), lab, 1.5, anchor="c")
    R(GX(428), GY(242), 30 * GA_K, 7 * GA_K, lw=0.2, dash=[1.2, 0.8])
    T(GX(443), GY(244.5), "condenser (below)", 1.3, anchor="c", color=G1)
    for j in range(3):
        R(GX(400 + j * 4), GY(268), 3 * GA_K, 5 * GA_K, lw=0.2, fill=white)
    T(GX(405.5), GY(274.5), "FW pumps", 1.3, anchor="c", color=G1)
    R(GX(476), GY(238), 18 * GA_K, 40 * GA_K, lw=0.15, dash=[2, 1])
    T(GX(485), GY(258), "laydown bay", 1.5, anchor="c", color=G1, angle=90)
    TB(GX(446), GY(282.5), "TURBINE HALL", 1.9, anchor="c")
    T(GX(446), GY(233.5), "crane rails, 2 × 120 t (indicative)", 1.4, anchor="c", color=G1)

    # transformers
    R(GX(500), GY(248), 24 * GA_K, 22 * GA_K, lw=0.3, dash=[2, 1])
    for j, lab in enumerate(["MT", "UAT-1", "UAT-2"]):
        R(GX(502 + j * 7.4), GY(252), 5.6 * GA_K, 8 * GA_K, lw=0.3, fill=G4)
        T(GX(504.8 + j * 7.4), GY(262), lab, 1.3, anchor="c")
        if j:
            L((GX(501.2 + j * 7.4), GY(250)), (GX(501.2 + j * 7.4), GY(268)), w=0.6)

    # doors
    door(GX(330) - 2, GY(214), 3.2, 0)
    door(GX(396), GY(258), 3.2, 90)
    door(GX(376) - 1.6, GY(244), 3.2, 270)

    # section line A-A
    yA = GY(cy)
    L((GX(282), yA), (GX(415), yA), w=0.35, dash=[8, 1.5, 1.5, 1.5])
    section_mark(GX(279), yA, "A")
    section_mark(GX(418), yA, "A")
    T(GX(418), yA - 6.5, "A-301", 1.5, anchor="c", color=G1)

    # overall dims
    yd = GY(205) - 6
    dim_h(GX(262), GX(304), yd, "42.0")
    dim_h(GX(304), GX(356), yd, "52.0")
    dim_h(GX(356), GX(396), yd, "40.0")
    dim_h(GX(396), GX(496), yd, "100.0")
    dim_v(GY(214), GY(244), GX(255) - 9, "30.0")
    dim_v(GY(244), GY(296), GX(255) - 9, "52.0")
    north_arrow(392, 262, r=6)


@sheet("A-102", "Reactor building plan at operating floor +24.000", "1:300")
def rb_plan(i):
    frame(i, [
        "Plan cut at +25.500. Containment wall 1.2 m, reinforced concrete with steel liner (indicative).",
        "Pool envelopes shown to vendor envelope drawings; internals and fuel racks schematic.",
        "Polar crane and refuelling machine shown at parked position. Rails dashed.",
        "Hatches and airlocks are penetrations of the containment boundary; detailing by vendor.",
        "Room schedule areas gross. Room numbering: building · level · room.",
        "Section A-A: see A-301.",
    ])
    k = 10 / 3
    ox, oy = 125, 172  # RB centre on paper
    P = lambda x, y: (ox + x * k, oy + y * k)  # noqa: E731
    # grids
    gx = [-26, -13, 0, 13, 26]
    for j, g in enumerate(gx):
        grid_v(ox + g * k, oy - 30 * k, oy + 30 * k, str(j + 7))
        grid_h(oy + g * k, ox - 30 * k, ox + 30 * k, "ABCDE"[j])
    # enclosure walls (0.8 m)
    s = 26 * k
    t = 0.8 * k
    R(ox - s, oy - s, 2 * s, 2 * s, lw=0.4, fill=white)
    hatch(lambda p: (p.rect(ox - s, oy - s, 2 * s, 2 * s), p.rect(ox - s + t, oy - s + t, 2 * s - 2 * t, 2 * s - 2 * t)),
          (ox - s, oy - s, ox + s, oy + s), even_odd=True, spacing=0.7, color=G1)
    R(ox - s + t, oy - s + t, 2 * s - 2 * t, 2 * s - 2 * t, lw=0.3)
    # corner cores
    for sx, sy in [(-25, -25), (18, -25), (-25, 18), (18, 18)]:
        stair(ox + sx * k, oy + sy * k, 7 * k, 7 * k, n=10)
    R(ox + 13 * k, oy + 20 * k, 4 * k, 4 * k, lw=0.25, fill=G4)
    L(P(13, 20), P(17, 24), w=0.15)
    L(P(17, 20), P(13, 24), w=0.15)
    T(*P(15, 18.6), "lift", 1.6, anchor="c", color=G1)
    # containment ring
    CIR(ox, oy, 22.2 * k, lw=0.45, fill=white)
    hatch_ring(ox, oy, 21 * k, 22.2 * k, spacing=0.7, color=G1)
    CIR(ox, oy, 21 * k, lw=0.35)
    CIR(ox, oy, 20 * k, lw=0.2, dash=[4, 1.5], color=G1)
    T(ox + 14.6 * k, oy + 14.6 * k, "polar crane rail", 1.6, color=G1, angle=-45)
    # reactor pool
    for (px, py, pw, ph) in [(-12, -5, 16, 10), (6, -6, 10, 12)]:
        x0, y0 = P(px - 1.5, py - 1.5)
        R(x0, y0, (pw + 3) * k, (ph + 3) * k, lw=0.35, fill=white)
        hatch_rect(x0, y0, (pw + 3) * k, (ph + 3) * k, spacing=0.7, color=G1)
        R(*P(px, py), pw * k, ph * k, lw=0.35, fill=WATER)
    R(*P(3.9, -1.5), 2.2 * k, 3 * k, lw=0.25, fill=WATER)
    L(P(5, -1.5), P(5, 1.5), w=0.6)
    T(*P(5, 2.6), "gate", 1.5, anchor="c", color=G1)
    CIR(*P(-4, 0), 2.0 * k, lw=0.35, fill=white)
    CIR(*P(-4, 0), 1.4 * k, lw=0.15)
    for a in range(0, 360, 45):
        CIR(*P(-4 + 0.8 * math.cos(math.radians(a)), 0.8 * math.sin(math.radians(a))), 0.18 * k, lw=0.1, fill=G2)
    T(*P(-4, -3.6), "RPV head", 1.7, anchor="c")
    T(*P(-9, 3.4), "REACTOR POOL", 1.8, anchor="c")
    for r in range(8):
        for c in range(6):
            R(*P(7 + c * 1.3, -5 + r * 1.3), 1.1 * k, 1.1 * k, lw=0.08, color=G1)
    T(*P(11, 7.6), "SPENT FUEL POOL", 1.8, anchor="c")
    # refuelling machine rails
    for x0 in (-13.5, 17.5):
        L(P(x0, -8.5), P(x0, 8.5), w=0.25, dash=[3, 1])
    R(*P(-13.5, 6.2), 31 * k, 1.4 * k, lw=0.25, fill=G4)
    T(*P(2, 9.6), "refuelling machine bridge (parked)", 1.6, anchor="c", color=G1)
    # equipment hatch + airlock
    a = math.radians(35)
    hx, hy = P(21.6 * math.cos(a), 21.6 * math.sin(a))
    C.saveState()
    C.translate(hx, hy)
    C.rotate(35)
    R(-2.4 * k, -3 * k, 4.8 * k, 6 * k, lw=0.35, fill=G4)
    C.restoreState()
    T(hx + 6, hy + 8, "Equipment hatch Ø 6.0", 1.7)
    a = math.radians(215)
    hx, hy = P(21.6 * math.cos(a), 21.6 * math.sin(a))
    C.saveState()
    C.translate(hx, hy)
    C.rotate(215)
    R(-2.0 * k, -1.4 * k, 4.0 * k, 2.8 * k, lw=0.35, fill=G4)
    C.restoreState()
    T(hx - 4, hy - 9, "Personnel airlock", 1.7, anchor="r")
    # section line
    L((ox - 30 * k, oy), (ox - 23 * k, oy), w=0.35)
    L((ox + 23 * k, oy), (ox + 30 * k, oy), w=0.35)
    section_mark(ox - 31 * k, oy, "A")
    section_mark(ox + 31 * k, oy, "A")
    # dims
    dim_h(ox - s, ox + s, oy - 34 * k, "52.00", ref=oy - s)
    for a0, a1, lab in [(-26, -13, "13.00"), (-13, 0, "13.00"), (0, 13, "13.00"), (13, 26, "13.00")]:
        dim_h(ox + a0 * k, ox + a1 * k, oy - 31.5 * k, lab)
    dim_h(ox - 21 * k, ox + 21 * k, oy + 0.0 * k - 24 * k, "Ø 42.00 internal")
    TB(ox, oy + 34.8 * k, "LEVEL +24.000  ·  OPERATING FLOOR", 2.4, anchor="c")

    # room schedule
    tx = 250
    TB(tx, 272, "ROOM SCHEDULE  ·  LEVEL +24.000", 2.4)
    rows = [
        ["RB.24.01", "Operating floor (inside containment)", "1 090"],
        ["RB.24.02", "Reactor pool", "160"],
        ["RB.24.03", "Spent fuel pool", "120"],
        ["RB.24.04", "Fuel transfer canal", "7"],
        ["RB.24.05", "Equipment hatch vestibule", "30"],
        ["RB.24.06", "Personnel airlock", "11"],
        ["RB.24.11", "Stair core NW", "49"],
        ["RB.24.12", "Stair core NE + lift", "49"],
        ["RB.24.13", "Stair core SW", "49"],
        ["RB.24.14", "Stair core SE", "49"],
        ["RB.24.20", "Annulus, enclosure building", "1 130"],
    ]
    y = table(tx, 268, [("ROOM", 20), ("NAME", 92), ("m²", 16)], rows, row_h=4.0, size=1.9)
    TB(tx, y - 8, "KEY", 2.2)
    items = [("Concrete, cut", "hatch"), ("Water", WATER), ("Equipment / hatch", G4)]
    for j, (lab, f) in enumerate(items):
        yy = y - 13 - j * 5.5
        if f == "hatch":
            R(tx, yy, 8, 3.6, lw=0.2, fill=white)
            hatch_rect(tx, yy, 8, 3.6, spacing=0.7, color=G1)
            R(tx, yy, 8, 3.6, lw=0.2)
        else:
            R(tx, yy, 8, 3.6, lw=0.2, fill=f)
        T(tx + 11, yy + 1, lab, 1.9)
    north_arrow(392, 120, r=6)


@sheet("A-301", "Reactor building section A-A", "1:400")
def rb_section(i):
    frame(i, [
        "Section looking north, through reactor building, auxiliary building and turbine hall (part).",
        "Reactor module shown as vendor envelope. Internals, core and steam generator schematic only.",
        "Elevations in metres relative to ±0.000 = 452.00 (assumed). Cut concrete hatched.",
        "Foundation design depends on site investigation (BH-01 to BH-08, S-101). Mat depth indicative.",
        "Polar crane capacity and hook approach to vendor requirements. Shown at parked position.",
        "Plan positions: A-101 (level ±0.000) and A-102 (level +24.000).",
    ])
    k = 2.5
    ox, oy = 112, 107  # rel x=0 (RB centre), level 0
    P = lambda x, y: (ox + x * k, oy + y * k)  # noqa: E731

    # ground & earth
    gl = oy
    for x0, x1 in [(-38, -28)]:
        hatch_rect(ox + x0 * k, oy - 18 * k, (x1 - x0) * k, 18 * k, spacing=2.2, angle=60, color=G3)
    hatch_rect(ox + 82 * k, oy - 18 * k, 4 * k, 18 * k, spacing=2.2, angle=60, color=G3)
    L(P(-38, 0), P(-28, 0), w=0.5)
    L(P(82, 0), P(88, 0), w=0.5)
    # RB basemat
    concrete_rect(*P(-28, -14), 56 * k, 4 * k)
    # AB basemat
    concrete_rect(*P(26, -8), 40 * k, 2.5 * k)
    # TH basemat
    concrete_rect(*P(66, -4), 18 * k, 2 * k)
    # earth between
    hatch_rect(ox + 26 * k, oy - 18 * k, 56 * k, 10 * k, spacing=2.2, angle=60, color=G3)
    hatch_rect(ox - 28 * k, oy - 18 * k, 56 * k, 4 * k, spacing=2.2, angle=60, color=G3)

    # enclosure walls ±26, from -10 to +30; roof slab at +30 between enclosure and containment
    for xw in (-26.8, 26):
        concrete_rect(*P(xw, -10), 0.8 * k, 40 * k)
    concrete_rect(*P(-26.8, 30), 4.6 * k, 0.8 * k)
    concrete_rect(*P(22.2, 30), 4.6 * k, 0.8 * k)

    # containment: cylinder r 21..22.2, -10..+38, dome
    for xw in (-22.2, 21):
        concrete_rect(*P(xw, -10), 1.2 * k, 48 * k)
    # dome: elliptical, spring +38, apex +60.2 (outer)
    cxp, cyp = P(0, 38)

    def dome(p):
        p.moveTo(cxp - 22.2 * k, cyp)
        p.curveTo(cxp - 22.2 * k, cyp + 22.2 * k * 0.75, cxp - 12 * k, cyp + 22.2 * k, cxp, cyp + 22.2 * k)
        p.curveTo(cxp + 12 * k, cyp + 22.2 * k, cxp + 22.2 * k, cyp + 22.2 * k * 0.75, cxp + 22.2 * k, cyp)
        p.lineTo(cxp + 21 * k, cyp)
        p.curveTo(cxp + 21 * k, cyp + 21 * k * 0.75, cxp + 11.4 * k, cyp + 21 * k, cxp, cyp + 21 * k)
        p.curveTo(cxp - 11.4 * k, cyp + 21 * k, cxp - 21 * k, cyp + 21 * k * 0.75, cxp - 21 * k, cyp)
        p.close()

    C.setFillColor(white)
    p = C.beginPath()
    dome(p)
    C.drawPath(p, stroke=0, fill=1)
    hatch(dome, (cxp - 23 * k, cyp, cxp + 23 * k, cyp + 23 * k), spacing=0.9, color=G2)
    pen(INK, 0.35)
    p = C.beginPath()
    dome(p)
    C.drawPath(p, stroke=1, fill=0)

    # internal slabs at 0 and +12 (with pool openings), operating floor +24
    def slab(y, segs, th=0.8):
        for a, b in segs:
            concrete_rect(*P(a, y - th), (b - a) * k, th * k)

    slab(0, [(-21, -13.5), (5.5, 21)])
    slab(12, [(-21, -13.5), (17.5, 21)])
    slab(24, [(-21, -13.5), (17.5, 21)])
    # pool walls
    for xw in (-13.5, 4.0, 16.0):
        concrete_rect(*P(xw, -10), 1.5 * k, 34 * k if xw != 16.0 else 34 * k)
    concrete_rect(*P(4.0, -2), 13.5 * k, 1.0 * k)  # SFP floor at -1
    # water
    R(*P(-12, -10), 16 * k, 33.2 * k, lw=0, fill=WATER)
    R(*P(5.5, -1), 10.5 * k, 24.2 * k, lw=0, fill=WATER)
    L(P(-12, 23.2), P(4, 23.2), w=0.15, color=HexColor("#7FA9C9"))
    L(P(5.5, 23.2), P(16, 23.2), w=0.15, color=HexColor("#7FA9C9"))
    for x0 in (-11, -8, 1, 7, 12):
        L(P(x0, 22.4), P(x0 + 1.2, 22.4), w=0.1, color=HexColor("#7FA9C9"))

    # reactor module
    rx0, rx1 = -6.2, -1.8
    ry0, ry1 = -8.0, 17.0
    R(*P(rx0, ry0 + 1.2), (rx1 - rx0) * k, (ry1 - ry0 - 2.4) * k, lw=0.4, fill=white)
    for yy, ext in ((ry0 + 1.2, 180), (ry1 - 1.2, 0)):
        x0, y0 = P(rx0, yy - 1.2)
        x1, y1 = P(rx1, yy + 1.2)
        pen(INK, 0.4)
        C.setFillColor(white)
        p = C.beginPath()
        p.arc(x0, y0, x1, y1, ext, 180)
        C.drawPath(p, stroke=1, fill=1)
    R(*P(rx0, ry0 + 1.2), (rx1 - rx0) * k, 0.01, lw=0)
    # core
    R(*P(-5.4, -5.2), 2.8 * k, 4.0 * k, lw=0.25, fill=G4)
    for j in range(9):
        L(P(-5.2 + j * 0.3, -5.0), P(-5.2 + j * 0.3, -1.4), w=0.1, color=G1)
    # riser + SG zone
    R(*P(-4.5, -1.2), 1.0 * k, 12.6 * k, lw=0.2)
    for j in range(14):
        y0 = 2.0 + j * 0.62
        L(P(-6.0, y0), P(-4.6, y0 + 0.3), w=0.12, color=G1)
        L(P(-3.4, y0 + 0.3), P(-2.0, y0), w=0.12, color=G1)
    # pressuriser zone
    R(*P(-5.6, 12.2), 3.2 * k, 2.4 * k, lw=0.15, dash=[1, 0.6])
    # CRDM stubs
    for j in range(5):
        R(*P(-5.4 + j * 0.65, 17.0), 0.35 * k, 1.8 * k, lw=0.15, fill=white)
    # module support
    L(P(-7.5, -9.0), P(-0.5, -9.0), w=0.6)
    for xs in (-7.0, -1.0):
        L(P(xs, -9.0), P(xs, -10.0), w=0.6)
    # spent fuel racks
    for j in range(6):
        R(*P(6.5 + j * 1.5, -0.5), 1.2 * k, 4.8 * k, lw=0.12, color=G1)
    # labels with leaders
    def callout(x, y, tx, ty, text, anchor="l"):
        L(P(x, y), P(tx, ty), w=0.15, color=G1)
        CIR(*P(x, y), 0.35, lw=0, fill=INK)
        T(P(tx, ty)[0] + (1 if anchor == "l" else -1), P(tx, ty)[1] - 0.6, text, 1.9, anchor=anchor)

    callout(-4.0, -3.0, -18.0, -6.5, "Core (schematic)", anchor="r")
    callout(-5.2, 6.0, -18.0, 4.5, "Integral steam generator zone", anchor="r")
    callout(-4.0, 13.4, -18.0, 15.0, "Pressuriser zone", anchor="r")
    callout(-3.5, 18.3, -18.0, 21.0, "CRDM housings", anchor="r")
    callout(-10.0, 20.0, -18.0, 27.5, "Reactor pool, water", anchor="r")
    callout(11.0, 2.0, 12.0, 7.0, "SFP racks")
    callout(10.0, 18.0, 12.0, 21.0, "Spent fuel pool")

    # polar crane
    L(P(-20.4, 34), P(20.4, 34), w=0.3)
    for xs in (-21, 20.0):
        R(*P(xs, 33.2), 1.0 * k, 0.8 * k, lw=0.2, fill=G4)
    R(*P(-16, 34.0), 32 * k, 1.6 * k, lw=0.35, fill=white)
    L(P(-16, 34.0), P(16, 35.6), w=0.1, color=G2)
    L(P(-16, 35.6), P(16, 34.0), w=0.1, color=G2)
    R(*P(-6, 35.6), 4 * k, 1.4 * k, lw=0.3, fill=G4)
    L(P(-4, 34.0), P(-4, 27.5), w=0.15, dash=[1, 0.7])
    L(P(-4.6, 27.5), P(-3.4, 27.5), P(-4, 26.6), w=0.15, close=True)
    T(*P(0, 37.6), "Polar crane (parked)", 1.9, anchor="c")

    # auxiliary building section (26..66), floors 0, +10, +20, roof +30
    concrete_rect(*P(65.2, -6), 0.8 * k, 36 * k)
    for yy in (10, 20):
        concrete_rect(*P(26.8, yy - 0.6), 38.4 * k, 0.6 * k)
    concrete_rect(*P(26, 29.4), 40 * k, 0.8 * k)
    concrete_rect(*P(26.8, -0.6), 38.4 * k, 0.6 * k)
    for xs in (40, 53):
        L(P(xs, -5.5), P(xs, 29.4), w=0.15, color=G2, dash=[1, 0.8])
    T(*P(46, 4), "Liquid waste treatment", 1.9, anchor="c")
    T(*P(46, 14), "Ventilation, controlled area", 1.9, anchor="c")
    T(*P(46, 24), "Electrical & I&C rooms", 1.9, anchor="c")
    T(*P(46, -4.0), "Tanks & sumps", 1.9, anchor="c")
    TB(*P(46, 32.2), "AUXILIARY BUILDING", 1.9, anchor="c")

    # turbine hall part (66..86) with break line
    concrete_rect(*P(66, -2), 16 * k, 0.6 * k)
    L(P(66, 32), P(82, 32), w=0.4)
    L(P(66, 29), P(82, 29), w=0.15, color=G2)
    R(*P(70, 0.4), 10 * k, 6 * k, lw=0.25, fill=G4)
    T(*P(75, 2.8), "TG pedestal", 1.7, anchor="c")
    L(P(82, -4), P(82, 12), P(83.2, 13), P(80.8, 15), P(82, 16), P(82, 33), w=0.25)
    TB(*P(74, 34.2), "TURBINE HALL", 1.9, anchor="c")
    T(*P(74, 29.8), "crane", 1.5, anchor="c", color=G1)
    for xs in (68, 80):
        L(P(xs, 29), P(xs, 31.2), w=0.2, color=G2)

    TB(*P(0, 63.2), "SECTION A-A", 3.2, anchor="c")
    T(*P(0, 61.2) if False else P(25, 55.6), "", 1.5)

    # levels
    lx = ox + 88 * k + 6
    for y, lab, note in [
        (60.2, "+60.200", "dome apex (outer)"),
        (38.0, "+38.000", "spring line"),
        (34.0, "+34.000", "crane rail"),
        (30.0, "+30.000", "enclosure roof"),
        (24.0, "+24.000", "operating floor"),
        (12.0, "+12.000", ""),
        (0.0, "±0.000", "finished floor = 452.00"),
        (-10.0, "-10.000", "top of basemat"),
        (-14.0, "-14.000", "underside of basemat"),
    ]:
        L(P(28 if y > 30 else 86, y), (lx, oy + y * k), w=0.1, color=G3, dash=[1, 1])
        level(lx, oy + y * k, lab, note)

    # dims
    dim_h(*P(-21, 0)[:1], P(21, 0)[0], oy + 52.5 * k, "Ø 42.0 internal")
    dim_h(P(-26.8, 0)[0], P(26.8, 0)[0], oy - 16.6 * k, "53.6 (enclosure, outside)", ref=oy - 14 * k)
    dim_v(oy - 10 * k, oy + 24 * k, P(-31, 0)[0], "34.0 pool depth", ref=P(-12, 0)[0])

    # grid bubbles
    for x, lab in [(-26, "7"), (-13, "8"), (0, "9"), (13, "10"), (26, "11")]:
        L(P(x, -14.5), P(x, -17.6), w=0.13, color=G2, dash=[2, 0.8])
        bubble(P(x, -18.6)[0], P(x, -18.6)[1] - 1.6, lab)


@sheet("M-001", "Simplified process flow diagram, power conversion", "NTS")
def pfd(i):
    frame(i, [
        "Simplified process flow diagram for orientation only. Not a P&ID. Not to scale.",
        "Reactor coolant system is integral to the reactor module (vendor scope); shown as an envelope.",
        "Safety systems, instrumentation and redundancy not shown; see vendor system diagrams.",
        "Stream data (pressure, temperature, flow) to be taken from the vendor heat balance; not stated here.",
        "Cooling water closed loop via mechanical-draft towers; make-up and blowdown not shown.",
        "Valve symbols indicate function, not type or number of valves.",
    ])
    # containment boundary
    R(24, 92, 84, 176, lw=0.3, dash=[5, 1.5, 1, 1.5])
    T(26, 264, "CONTAINMENT BOUNDARY", 1.8, color=G1)
    # reactor module
    pen(INK, 0.5)
    C.setFillColor(white)
    C.roundRect(40, 110, 36, 138, 16, stroke=1, fill=1)
    R(48, 116, 20, 26, lw=0.3, fill=G4)
    for j in range(11):
        L((49.5 + j * 1.7, 118), (49.5 + j * 1.7, 140), w=0.12, color=G1)
    TB(58, 128, "CORE", 2.0, anchor="c")
    R(54, 142, 8, 70, lw=0.3)
    for j in range(16):
        y0 = 160 + j * 3.2
        L((42.5, y0), (53, y0 + 1.6), w=0.15, color=G1)
        L((63, y0 + 1.6), (73.5, y0), w=0.15, color=G1)
    T(58, 156, "riser", 1.6, anchor="c", color=G1)
    R(48, 222, 20, 14, lw=0.25, dash=[1.2, 0.8])
    T(58, 228, "pressuriser", 1.6, anchor="c", color=G1)
    TB(58, 252, "REACTOR MODULE", 2.2, anchor="c")
    T(58, 106, "integral RCS, natural or forced", 1.6, anchor="c", color=G1)
    T(58, 103, "circulation per vendor", 1.6, anchor="c", color=G1)
    T(75, 200, "SG", 1.8, color=G1)

    def valve(x, y, vertical=False, fill=white):
        if vertical:
            L((x - 1.6, y + 2.2), (x + 1.6, y + 2.2), (x - 1.6, y - 2.2), (x + 1.6, y - 2.2), w=0.25, close=True, fill=fill)
        else:
            L((x - 2.2, y + 1.6), (x - 2.2, y - 1.6), (x + 2.2, y + 1.6), (x + 2.2, y - 1.6), w=0.25, close=True, fill=fill)

    def check_valve(x, y):
        valve(x, y)
        L((x, y - 2.4), (x, y + 2.4), w=0.25)

    def pump(x, y, r=4.0, label=""):
        CIR(x, y, r, lw=0.35, fill=white)
        L((x - r * 0.7, y - r * 0.7), (x + r, y), (x - r * 0.7, y + r * 0.7), w=0.25)
        if label:
            T(x, y - r - 3, label, 1.8, anchor="c")

    def stream(x, y, n):
        L((x, y + 2), (x + 2, y), (x, y - 2), (x - 2, y), w=0.2, close=True, fill=white)
        TB(x, y - 0.65, str(n), 1.6, anchor="c")

    # main steam
    W_MS = 0.9
    flow([(76, 214), (170, 214), (170, 232)], w=W_MS)
    valve(92, 214, fill=INK)
    valve(118, 214, fill=INK)
    T(92, 218, "MSIV", 1.6, anchor="c")
    T(118, 218, "MSIV", 1.6, anchor="c")
    stream(140, 214, 1)
    # HP turbine
    L((166, 232), (166, 248), (186, 256), (186, 224), w=0.45, close=True, fill=white)
    TB(176, 239.4, "HP", 2.2, anchor="c")
    # to MSR
    flow([(186, 244), (198, 244), (198, 262), (214, 262)], w=0.6)
    stream(204, 262, 2)
    R(214, 256, 26, 12, lw=0.4, fill=white)
    TB(227, 261, "MSR", 2.0, anchor="c")
    T(227, 252.6, "moisture separator reheater", 1.5, anchor="c", color=G1)
    flow([(240, 262), (262, 262), (262, 250)], w=0.6)
    # LP turbines double flow
    for x0 in (240, 266):
        L((x0, 224), (x0 + 8, 232), (x0 + 16, 224), (x0 + 16, 252) if False else (x0 + 16, 224), w=0.01)
    L((242, 222), (242, 256), (262, 248), (262, 230), w=0.45, close=True, fill=white)
    L((262, 230), (262, 248), (282, 256), (282, 222), w=0.45, close=True, fill=white)
    TB(262, 238.6, "LP", 2.2, anchor="c")
    T(262, 217, "double-flow LP turbine", 1.6, anchor="c", color=G1)
    # shaft + generator
    L((186, 240), (242, 240), w=0.25, dash=[3, 1, 0.6, 1])
    L((282, 240), (304, 240), w=0.25, dash=[3, 1, 0.6, 1])
    CIR(318, 240, 14, lw=0.5, fill=white)
    TB(318, 238.2, "G", 5.0, anchor="c")
    T(318, 221, "Generator, 3~ 21 kV (indicative)", 1.8, anchor="c")
    flow([(332, 240), (350, 240)], w=0.3)
    T(352, 239.3, "to MT, see E-001", 1.8)
    # exhaust to condenser
    flow([(262, 222), (262, 198)], w=0.9)
    stream(262, 210, 3)
    R(236, 168, 52, 30, lw=0.45, fill=white)
    for j in range(7):
        L((240, 172 + j * 3.6), (284, 172 + j * 3.6), w=0.12, color=G1)
    TB(262, 200.5 if False else 191.5, "CONDENSER", 2.0, anchor="c")
    # hotwell -> condensate pump
    flow([(250, 168), (250, 140), (232, 140)], w=0.5)
    pump(228, 140, label="condensate pump")
    stream(250, 154, 4)
    flow([(224, 140), (206, 140)], w=0.5)
    # LP heater
    R(186, 134, 20, 12, lw=0.4, fill=white)
    L((188, 137), (196, 143), (204, 137), w=0.2, color=G1)
    T(196, 129.6, "LP feedwater heater", 1.6, anchor="c")
    flow([(186, 140), (172, 140), (172, 156), (166, 156)], w=0.5)
    # deaerator
    pen(INK, 0.45)
    C.setFillColor(white)
    C.roundRect(132, 150, 34, 12, 6, stroke=1, fill=1)
    R(140, 162, 10, 7, lw=0.4, fill=white)
    TB(149, 154.6, "DEAERATOR", 1.8, anchor="c")
    flow([(149, 150), (149, 132), (138, 132)], w=0.5)
    pump(134, 132, label="feedwater pumps (n× per vendor)")
    flow([(130, 132), (110, 132), (110, 156), (76, 156)], w=0.7)
    stream(122, 132, 5)
    check_valve(100, 156)
    valve(88, 156, fill=INK)
    T(94, 160, "FW isolation", 1.6, anchor="c")
    # HP heater on feed line
    R(104, 136, 12, 10, lw=0.4, fill=white)
    L((106, 139), (110, 144), (114, 139), w=0.2, color=G1)
    T(118, 146, "HP heater", 1.6)
    # extraction steam (dashed)
    flow([(176, 224), (176, 200), (110, 200), (110, 146)], w=0.3, dash=[2, 1])
    flow([(250, 224), (250, 212), (196, 212), (196, 146)], w=0.3, dash=[2, 1])
    T(140, 202, "extraction steam", 1.6, color=G1)
    # cooling water
    flow([(288, 176), (340, 176), (340, 150)], w=0.55, dash=[4, 1.2])
    R(326, 120, 42, 30, lw=0.45, fill=white)
    for j in range(3):
        CIR(333 + j * 14, 143, 4.6, lw=0.25)
        L((333 + j * 14 - 4.6, 143), (333 + j * 14 + 4.6, 143), w=0.2)
    for j in range(5):
        L((328, 124 + j * 3), (366, 124 + j * 3), w=0.1, color=G2)
    TB(347, 113.6, "COOLING TOWER CELLS", 1.8, anchor="c")
    T(347, 110.6, "mechanical draft, 2 × 6 (C-001)", 1.6, anchor="c", color=G1)
    flow([(326, 128), (306, 128)], w=0.55, dash=[4, 1.2])
    pump(302, 128, label="CW pumps")
    flow([(302, 132), (302, 186), (288, 186)], w=0.55, dash=[4, 1.2])
    stream(318, 176, 6)
    stream(302, 160, 7)

    # stream legend
    lx, ly = 300, 278
    TB(lx, ly - 2, "STREAMS", 2.2)
    rows = [
        ["1", "Main steam to HP turbine"], ["2", "HP exhaust to MSR"], ["3", "LP exhaust to condenser"],
        ["4", "Condensate"], ["5", "Feedwater to steam generator"], ["6", "Cooling water, warm"], ["7", "Cooling water, cold"],
    ]
    table(lx, ly - 4, [("NO.", 10), ("DESCRIPTION", 54), ("DATA", 36)],
          [r + ["vendor heat balance"] for r in rows], row_h=3.2, size=1.6)
    # line legend
    lx2, ly2 = 22, 86
    for j, (lab, kw) in enumerate([
        ("Main steam", dict(w=0.9)), ("Feedwater / condensate", dict(w=0.5)),
        ("Extraction steam", dict(w=0.3, dash=[2, 1])), ("Cooling water", dict(w=0.55, dash=[4, 1.2])),
    ]):
        x = lx2 + j * 48 + 100
        L((x, ly2), (x + 10, ly2), **kw)
        T(x + 12, ly2 - 0.7, lab, 1.8)
    valve(290 - 3 + 40, 86, fill=INK)
    T(333, 85.3, "isolation valve", 1.8)
    check_valve(357, 86)
    T(361, 85.3, "check valve", 1.8)


@sheet("E-001", "Main single-line diagram", "NTS")
def sld(i):
    frame(i, [
        "Single-line representation. Ratings indicative; to be confirmed by grid studies and vendor data.",
        "Protection, metering and earthing not shown. Breakers shown normally closed unless marked NO.",
        "Train A and train B emergency power are independent; physical separation per A-101.",
        "Grid connection 400 kV to the transmission system operator (TSO); point of connection by agreement.",
        "Standby supply from 110 kV distribution network via SST (assumed available on site boundary).",
        "Battery autonomy and diesel start time are design inputs for the safety analysis; not stated here.",
    ])

    def breaker(x, y, no=False):
        R(x - 1.8, y - 1.8, 3.6, 3.6, lw=0.35, fill=white if no else INK)
        if no:
            T(x + 2.6, y - 0.6, "NO", 1.5, color=G1)

    def disc(x, y):
        L((x, y - 3), (x, y - 1.2), w=0.3)
        L((x, y - 1.2), (x + 2.0, y + 2.2), w=0.3)
        L((x - 1, y + 2.4), (x + 1, y + 2.4), w=0.3)
        L((x, y + 2.4), (x, y + 3), w=0.3)

    def xfmr(x, y, top, bot, name):
        CIR(x, y + 2.6, 4, lw=0.35, fill=white)
        CIR(x, y - 2.6, 4, lw=0.35)
        pen(INK, 0.35)
        C.setFillColor(white)
        C.circle(x, y + 2.6, 4, stroke=1, fill=0)
        TB(x + 6, y + 1.2, name, 1.9)
        T(x + 6, y - 1.8, f"{top}/{bot} kV", 1.7, color=G1)

    def gen(x, y, label, sub=""):
        CIR(x, y, 6, lw=0.45, fill=white)
        TB(x, y - 1.0, "G", 3.2, anchor="c")
        TB(x, y - 10, label, 1.9, anchor="c")
        if sub:
            T(x, y - 13, sub, 1.6, anchor="c", color=G1)

    def bus(x0, x1, y, label, sub=""):
        L((x0, y), (x1, y), w=1.1)
        TB(x0 - 2, y + 1.6 if False else y - 0.8, label, 1.9, anchor="r")
        if sub:
            T(x0 - 2, y - 3.6, sub, 1.6, anchor="r", color=G1)

    def wire(*pts, w=0.35):
        L(*pts, w=w)

    # 400 kV double busbar
    bus(70, 300, 266, "400 kV BB1")
    bus(70, 300, 258, "400 kV BB2")
    for x, lab in [(90, "Line 1 to TSO"), (130, "Line 2 to TSO")]:
        wire((x, 278), (x, 258))
        breaker(x, 272)
        arrow(x, 274, x, 281, w=0.3, head=1.8)
        T(x, 283, lab, 1.8, anchor="c")
        CIR(x, 266, 0.7, lw=0, fill=INK)
        CIR(x, 258, 0.7, lw=0, fill=INK)
    # bus coupler
    wire((280, 266), (286, 266), (286, 258), (280, 258))
    breaker(286, 262)
    T(289, 261.4, "bus coupler", 1.6, color=G1)
    # main transformer bay
    xm = 200
    wire((xm, 258), (xm, 236))
    CIR(xm, 258, 0.7, lw=0, fill=INK)
    disc(xm, 252)
    breaker(xm, 244)
    xfmr(xm, 228, "400", "21", "MT")
    wire((xm, 224), (xm, 204))
    # generator bus 21 kV (isolated phase bus)
    L((150, 204), (250, 204), w=0.8)
    T(252, 203.4, "21 kV generator bus (IPB)", 1.7, color=G1)
    breaker(xm, 196)
    T(xm + 3, 195.4, "GCB", 1.7)
    wire((xm, 204), (xm, 182))
    gen(xm, 176, "G1", "~ 300 MWe class (indicative)")
    # UATs
    for x, nm in [(160, "UAT-1"), (240, "UAT-2")]:
        wire((x, 204), (x, 190))
        CIR(x, 204, 0.7, lw=0, fill=INK)
        xfmr(x, 184, "21", "6.3", nm)
        wire((x, 180), (x, 156))
        breaker(x, 166)
    bus(110, 190, 156, "6.3 kV BBA", "normal, unit")
    L((210, 156), (290, 156), w=1.1)
    TB(292, 155.2, "6.3 kV BBB", 1.9)
    T(292, 152.0, "normal, unit", 1.6, color=G1)
    # SST from 110 kV
    xs = 360
    T(xs, 283, "110 kV network", 1.8, anchor="c")
    arrow(xs, 274, xs, 281, w=0.3, head=1.8)
    wire((xs, 274), (xs, 196))
    breaker(xs, 262)
    xfmr(xs, 186, "110", "6.3", "SST")
    wire((xs, 182), (xs, 140))
    L((300, 140), (380, 140), w=0.8)
    T(382, 139.4, "6.3 kV standby", 1.7, color=G1)
    for x, xb in [(305, 186), (320, 266)]:
        pass
    wire((310, 140), (310, 148), (186, 148), (186, 156))
    breaker(250, 148, no=True)
    wire((330, 140), (330, 150), (286, 150), (286, 156))
    breaker(306, 150, no=True)

    # emergency buses
    for x0, x1, tr, xe, xfeed in [(70, 150, "A", 92, 130), (220, 300, "B", 278, 260)]:
        L((x0, 112), (x1, 112), w=1.1)
        TB(x0 - 2, 111.2, f"6.3 kV EM-{tr}", 1.9, anchor="r")
        T(x0 - 2, 108.0, f"emergency, train {tr}", 1.6, anchor="r", color=G1)
        wire((xfeed, 156), (xfeed, 112))
        breaker(xfeed, 134)
        CIR(xfeed, 156, 0.7, lw=0, fill=INK)
        # EDG
        wire((xe, 112), (xe, 100))
        breaker(xe, 106)
        gen(xe, 94, f"EDG-{tr}", "diesel, train " + tr)
        # LV transformer + MCC
        xl = (x0 + x1) / 2 + (8 if tr == "A" else -12)
        wire((xl, 112), (xl, 104))
        CIR(xl, 112, 0.7, lw=0, fill=INK)
        CIR(xl, 101, 2.6, lw=0.3, fill=white)
        CIR(xl, 97.4, 2.6, lw=0.3)
        wire((xl, 94.8), (xl, 84))
        L((xl - 14, 84), (xl + 14, 84), w=0.7)
        T(xl, 79.8, f"0.4 kV MCC-{tr}", 1.7, anchor="c")
        # DC / UPS
        xd = xl + (22 if tr == "A" else -22)
        wire((xl + (10 if tr == "A" else -10), 84), (xl + (10 if tr == "A" else -10), 76), (xd, 76))
        R(xd, 72, 9, 8, lw=0.3, fill=white)
        T(xd + 4.5, 75.2, "=/~", 1.7, anchor="c")
        for j in range(3):
            L((xd + 11 + j * 2, 73), (xd + 11 + j * 2, 79), w=0.35 if j % 2 == 0 else 0.15)
        T(xd + 4.5, 68.4, f"UPS / DC {tr}", 1.6, anchor="c", color=G1)

    # legend
    lx, ly = 330, 120
    TB(lx, ly, "SYMBOLS", 2.2)
    breaker(lx + 3, ly - 6)
    T(lx + 8, ly - 6.6, "circuit breaker, closed", 1.8)
    breaker(lx + 3, ly - 12, no=False)
    R(lx + 1.2, ly - 13.8, 3.6, 3.6, lw=0.35, fill=white)
    T(lx + 8, ly - 12.6, "circuit breaker, normally open", 1.8)
    disc(lx + 3, ly - 20)
    T(lx + 8, ly - 20.6, "disconnector", 1.8)
    CIR(lx + 3, ly - 28 + 1.6, 2.0, lw=0.3)
    CIR(lx + 3, ly - 28 - 1.6, 2.0, lw=0.3)
    T(lx + 8, ly - 28.6, "transformer", 1.8)
    CIR(lx + 3, ly - 36, 2.4, lw=0.3)
    TB(lx + 3, ly - 36.7, "G", 1.8, anchor="c")
    T(lx + 8, ly - 36.6, "generator", 1.8)


@sheet("S-101", "Foundation plan and site investigation", "1:750")
def foundations(i):
    frame(i, [
        "Foundation types and thicknesses indicative, pending site investigation and soil-structure analysis.",
        "Seismic gaps separate structures with different foundations. Width to be confirmed by analysis.",
        "Boreholes BH-01 to BH-08: proposed. Depth to rock and groundwater levels are site data, not assumed.",
        "Nuclear-island mats bear on improved ground or rock per geotechnical report (by others).",
        "Waterproofing: external membrane + waterstops at all joints below groundwater level.",
        "Detail D1 at 1:50.",
    ])
    ga_grid()
    mats = [
        ("RB", 302, 242, 56, 56, "Mat t = 4.0  ·  u/s -14.000", G2),
        ("AB", 358.5, 244, 37.5, 52, "Mat t = 2.5  ·  u/s -8.500", G3),
        ("CB", 304, 212, 52, 27.5, "Mat t = 2.0  ·  u/s -4.000", G3),
        ("TH", 398.5, 236, 97.5, 44, "Mat t = 2.0  ·  u/s -4.000", G3),
        ("DG-A", 262, 290, 30, 18, "t = 1.5", G3),
        ("DG-B", 262, 232, 30, 18, "t = 1.5", G3),
        ("RW", 356, 310, 40, 28, "t = 1.5", G3),
    ]
    for name, x, y, w, h, lab, col in mats:
        R(GX(x), GY(y), w * GA_K, h * GA_K, lw=0.45, fill=white)
        hatch_rect(GX(x), GY(y), w * GA_K, h * GA_K, spacing=1.4 if name == "RB" else 2.2, color=col)
        R(GX(x), GY(y), w * GA_K, h * GA_K, lw=0.45)
        R(GX(x + w / 2) - 14, GY(y + h / 2) - 2.6, 28, 6.4, lw=0.15, fill=white)
        TB(GX(x + w / 2), GY(y + h / 2) + 0.6, name, 2.0, anchor="c")
        T(GX(x + w / 2), GY(y + h / 2) - 1.9, lab, 1.4, anchor="c", color=G1)
    # seismic gaps (double lines)
    for (x0, y0, x1, y1) in [(358.5, 244, 358.5, 296), (398.5, 236, 398.5, 280), (304, 239.5, 356, 239.5)]:
        L((GX(x0) - 0.6, GY(y0)), (GX(x1) - 0.6, GY(y1)), w=0.2)
        L((GX(x0) + 0.6, GY(y0)), (GX(x1) + 0.6, GY(y1)), w=0.2)
    T(GX(358.5) + 2, GY(299), "seismic gap", 1.5, color=G1)
    # sumps
    for (x, y) in [(318, 252), (342, 286), (370, 250), (430, 244)]:
        R(GX(x), GY(y), 3 * GA_K, 3 * GA_K, lw=0.3, fill=INK)
    T(GX(430) + 6, GY(245.4), "sump", 1.5, color=G1)
    # boreholes
    bhs = [(286, 270), (330, 226), (330, 312), (378, 238), (378, 302), (440, 290), (488, 230), (275, 222)]
    for j, (x, y) in enumerate(bhs):
        CIR(GX(x), GY(y), 1.8, lw=0.3, fill=white)
        L((GX(x) - 1.8, GY(y)), (GX(x) + 1.8, GY(y)), w=0.25)
        L((GX(x), GY(y) - 1.8), (GX(x), GY(y) + 1.8), w=0.25)
        TB(GX(x) + 2.6, GY(y) + 1.6, f"BH-{j + 1:02d}", 1.6)
    # detail callout
    CIR(GX(358.5), GY(270), 4, lw=0.25, dash=[1, 0.6])
    L((GX(358.5) + 4, GY(270) + 1), (GX(362) + 10, GY(275)), w=0.15)
    CIR(GX(362) + 13, GY(275), 3, lw=0.3, fill=white)
    TB(GX(362) + 13, GY(275) - 0.8, "D1", 2.0, anchor="c")

    # detail D1 box (at right, below grid)
    bx, by, bw, bh = 300, 70, 100, 50
    R(bx, by, bw, bh, lw=0.3, fill=white)
    TB(bx + 3, by + bh - 4.5, "D1  ·  SEISMIC GAP BELOW GRADE  ·  1:50", 2.0)
    s = 20  # 1:50 -> 20 mm per m
    ox, oy = bx + 18, by + 6
    concrete_rect(ox, oy, 1.6 * s * 0.75, 1.6 * s)  # RB wall 1.2 m-ish
    concrete_rect(ox + 1.2 * s + 0.15 * s, oy, 0.9 * s * 1.0, 1.6 * s)
    gx0 = ox + 1.2 * s
    R(gx0, oy, 0.15 * s, 1.6 * s, lw=0.15, fill=G4)
    for j in range(8):
        L((gx0, oy + j * 4), (gx0 + 0.15 * s, oy + j * 4 + 2), w=0.1, color=G1)
    L((ox - 3, oy - 1.0), (ox + 2.4 * s, oy - 1.0), w=0.5, color=G1)
    T(ox + 2.4 * s + 2, oy - 1.6, "membrane", 1.5, color=G1)
    L((gx0 + 1.5, oy + 10), (gx0 + 1.5, oy + 22), w=0.6)
    L((gx0 + 1.5, oy + 22), (bx + bw - 30, oy + 32), w=0.15, color=G1)
    T(bx + bw - 29, oy + 31.4, "waterstop", 1.6)
    L((gx0 + 1.5, oy + 6), (bx + bw - 30, oy + 26), w=0.15, color=G1)
    T(bx + bw - 29, oy + 25.4, "compressible filler", 1.6)
    T(ox + 0.6 * s, oy + 1.6 * s + 1.6, "RB", 1.8, anchor="c")
    T(ox + 1.35 * s + 0.45 * s, oy + 1.6 * s + 1.6, "AB", 1.8, anchor="c")
    dim_h(gx0, gx0 + 0.15 * s, oy + 1.6 * s + 5.5, "150 mm (TBC)")


@sheet("I-101", "Main control room layout, level +12.000", "1:100")
def mcr(i):
    frame(i, [
        "Layout indicative, for human factors engineering review. Console count to the operating concept.",
        "Large overview display visible from all operator and supervisor positions (sight lines dashed).",
        "Remote shutdown station is in a separate fire area (not on this sheet).",
        "Raised floor 600 mm for cabling. Ceiling and lighting by others.",
        "Access via controlled airlock from the control building core. Emergency exits to stair cores.",
        "Workstation positions to be validated in a full-scale mock-up with licensed operators.",
    ])
    k = 10.0
    ox, oy = 30, 96
    P = lambda x, y: (ox + x * k, oy + y * k)  # noqa: E731
    # walls: MCR 20 x 14, support rooms east 10 x 14
    t = 0.4
    R(*P(-t, -t), (30 + 2 * t) * k, (14 + 2 * t) * k, lw=0.45, fill=white)
    hatch(lambda p: (p.rect(*P(-t, -t), (30 + 2 * t) * k, (14 + 2 * t) * k), p.rect(*P(0, 0), 30 * k, 14 * k)),
          (ox - 5, oy - 5, ox + 31 * k, oy + 15 * k), even_odd=True, spacing=0.8, color=G1)
    R(*P(0, 0), 30 * k, 14 * k, lw=0.3)
    # partition
    R(*P(20, 0), 0.2 * k, 14 * k, lw=0.25, fill=G3)
    R(*P(20.2, 7), 9.8 * k, 0.15 * k, lw=0.2, fill=G3)
    R(*P(25, 0), 0.15 * k, 7 * k, lw=0.2, fill=G3)
    # large display wall
    R(*P(3, 13.1), 14 * k, 0.6 * k, lw=0.35, fill=INK)
    T(*P(10, 12.4), "LARGE OVERVIEW DISPLAY", 2.0, anchor="c")
    # operator console arc
    cx, cy = P(10, 3.5)
    for r0, r1 in [(6.2, 7.2)]:
        pen(INK, 0.35)
        C.setFillColor(G4)
        p = C.beginPath()
        a0, a1 = 35, 145
        p.arc(cx - r1 * k, cy - r1 * k, cx + r1 * k, cy + r1 * k, a0, a1 - a0)
        p.arcTo(cx - r0 * k, cy - r0 * k, cx + r0 * k, cy + r0 * k, a1, -(a1 - a0))
        p.close()
        C.drawPath(p, stroke=1, fill=1)
    # chairs + sight lines
    labels = ["Turbine &\nelectrical", "Reactor\noperator", "Reactor\noperator", "Balance of\nplant"]
    for j, a in enumerate([52, 77, 103, 128]):
        ra = math.radians(a)
        x, y = cx + 5.4 * k * math.cos(ra), cy + 5.4 * k * math.sin(ra)
        pen(INK, 0.25)
        C.setFillColor(white)
        C.roundRect(x - 2.6, y - 2.6, 5.2, 5.2, 1.2, stroke=1, fill=1)
        L((x, y), P(3 + 14 * (j + 0.5) / 4, 13.1), w=0.1, color=G2, dash=[1, 1])
        for n, ln in enumerate(labels[j].split("\n")):
            T(x, y - 6 - n * 2.2, ln, 1.6, anchor="c", color=G1)
    # supervisor desk
    R(*P(7, 0.8), 6 * k, 1.0 * k, lw=0.35, fill=G4)
    pen(INK, 0.25)
    C.setFillColor(white)
    C.roundRect(P(10, 0.9)[0] - 2.6, P(10, 0.9)[1] + 11, 5.2, 5.2, 1.2, stroke=1, fill=1)
    T(*P(10, 1.1), "Shift supervisor", 1.8, anchor="c")
    L(P(10, 2.4), P(10, 13.1), w=0.1, color=G2, dash=[1, 1])
    # STA desk + aux panels
    R(*P(15.4, 1.0), 3.2 * k, 1.0 * k, lw=0.3, fill=G4)
    T(*P(17, 2.4), "Shift tech. advisor", 1.6, anchor="c", color=G1)
    R(*P(0.3, 4), 1.0 * k, 7 * k, lw=0.3, fill=G4)
    T(*P(1.8, 7.5), "aux. panels", 1.6, color=G1, angle=90)
    R(*P(18.7, 4), 1.0 * k, 7 * k, lw=0.3, fill=G4)
    T(*P(18.4, 7.5), "fire & HVAC panels", 1.6, color=G1, angle=90, anchor="c")
    # support rooms
    T(*P(25, 11), "Technical support", 2.0, anchor="c")
    T(*P(25, 10), "centre", 2.0, anchor="c")
    for j in range(3):
        R(*P(21.5 + j * 2.6, 8), 2.0 * k, 1.0 * k, lw=0.25, fill=white)
    R(*P(21, 12.2), 8 * k, 1.2 * k, lw=0.25, fill=G4)
    T(*P(22.5, 4.2), "Supervisor", 1.8, anchor="c")
    T(*P(22.5, 3.2), "office", 1.8, anchor="c")
    T(*P(27.5, 5.2), "Kitchen /", 1.8, anchor="c")
    T(*P(27.5, 4.2), "rest", 1.8, anchor="c")
    R(*P(27.6, 0.3), 2.0 * k, 1.6 * k, lw=0.2, fill=white)
    T(*P(28.6, 0.9), "WC", 1.6, anchor="c")
    # doors
    door(*P(20.1, 3.2), 0.9 * k, 90)
    door(*P(25.1, 9.0), 0.9 * k, 180)
    door(*P(11, 0), 1.0 * k, 90)
    # airlock
    R(*P(10.0, -3.0), 3.4 * k, 2.6 * k, lw=0.35, fill=white)
    T(*P(11.7, -1.8), "airlock", 1.8, anchor="c")
    door(*P(10.2, -3.0), 0.9 * k, 90)
    # dims
    dim_h(*P(0, 0)[:1], P(20, 0)[0], oy - 4.6 * k, "20.00", ref=oy)
    dim_h(P(20, 0)[0], P(30, 0)[0], oy - 4.6 * k, "10.00", ref=oy)
    dim_v(oy, oy + 14 * k, ox - 1.6 * k, "14.00", ref=ox)
    TB(*P(10, 15.2), "MAIN CONTROL ROOM  (CB.12.01, 280 m²)", 2.4, anchor="c")
    # positions table
    tx = 340
    TB(tx, 272, "POSITIONS", 2.2)
    table(tx, 268, [("ROLE", 40), ("NO.", 20)], [
        ["Shift supervisor", "1"], ["Reactor operator", "2"], ["Turbine & electrical", "1"], ["Balance of plant", "1"],
        ["Shift tech. advisor", "1"],
    ], row_h=3.8, size=1.8)
    T(tx, 240, "Staffing per the licensee's", 1.7, color=G1)
    T(tx, 237, "operating concept; indicative.", 1.7, color=G1)


@sheet("G-201", "Construction logistics plan", "1:2500")
def logistics(i):
    frame(i, [
        "Temporary works only. Permanent structures shown faint for reference (C-001).",
        "Crane positions and radii indicative; lift plans by the construction contractor.",
        "Reactor module and large components arrive by heavy-haul route from the west; route survey required.",
        "Module assembly hall and laydown on the eastern platform; returned to grassland after construction.",
        "Phasing: P1 earthworks & nuclear-island basemats, P2 civil & module installation, P3 BOP & commissioning.",
        "Construction quality records are produced per work package; see quality plan (not a drawing).",
    ])
    k = 0.4
    ox, oy = 22, 80
    X, Y = site(ox, oy, k, faint=True, tags=False)
    # heavy-haul route
    route = [(-30, 250), (215, 250), (215, 190), (330, 190), (330, 215)]
    for a, b in zip(route[:-2], route[1:-1]):
        L((X(a[0]), Y(a[1])), (X(b[0]), Y(b[1])), w=1.2, color=GREEN)
    arrow(X(route[-2][0]), Y(route[-2][1]), X(route[-1][0]), Y(route[-1][1]), w=1.2, color=GREEN, head=3.5)
    TB(X(40), Y(256), "HEAVY-HAUL ROUTE", 1.9, color=GREEN_DEEP)
    route2 = [(575, 175), (620, 175), (620, 155)]
    L((X(330), Y(190)), (X(575), Y(190)), (X(575), Y(175)), (X(620), Y(175)), (X(620), Y(155)), w=0.9, color=GREEN, dash=[3, 1.5])

    # main crawler crane at RB, tower cranes
    cranes = [(330, 222, 110, "CC-1  crawler crane", True), (420, 290, 60, "TC-1", False), (290, 300, 55, "TC-2", False),
              (440, 225, 55, "TC-3", False)]
    for x, y, r, name, big in cranes:
        CIR(X(x), Y(y), r * k, lw=0.35 if big else 0.25, color=GREEN_DEEP, dash=[3, 1.2])
        R(X(x) - 1.6, Y(y) - 1.6, 3.2, 3.2, lw=0.3, color=GREEN_DEEP, fill=GREEN)
        TB(X(x) + 2.4, Y(y) - 4.2, name, 1.8, color=GREEN_DEEP)
        T(X(x) + 2.4, Y(y) - 6.6, f"radius {r} m", 1.5, color=GREEN_DEEP)

    # temporary facilities
    temps = [
        ("A", "Module assembly hall", 600, 50, 60, 40),
        ("B", "Laydown, large components", 665, 50, 40, 90),
        ("C", "Laydown, rebar & formwork", 560, 95, 100, 50),
        ("D", "Concrete batching plant", 480, 170, 40, 30),
        ("E", "Site offices & canteen", 30, 140, 70, 40),
        ("F", "Spoil & topsoil storage", 110, 400, 120, 45),
        ("G", "Contractor workshops", 250, 400, 80, 40),
        ("H", "Worker parking", 190, 40, 80, 50),
    ]
    for lab, name, x, y, w, h in temps:
        R(X(x), Y(y), w * k, h * k, lw=0.35, color=GREEN_DEEP, fill=GREEN_SOFT)
        hatch_rect(X(x), Y(y), w * k, h * k, spacing=2.0, color=GREEN, lw=0.12)
        R(X(x), Y(y), w * k, h * k, lw=0.35, color=GREEN_DEEP)
        CIR(X(x + w / 2), Y(y + h / 2), 2.2, lw=0.3, color=GREEN_DEEP, fill=white)
        TB(X(x + w / 2), Y(y + h / 2) - 0.8, lab, 2.0, anchor="c", color=GREEN_DEEP)

    # legend
    lx = 336
    north_arrow(392, 266)
    TB(lx, 272, "TEMPORARY WORKS", 2.4)
    for j, (lab, name, *_r) in enumerate(temps):
        yy = 265 - j * 5
        CIR(lx + 2, yy + 0.7, 2.0, lw=0.3, color=GREEN_DEEP, fill=white)
        TB(lx + 2, yy, lab, 1.8, anchor="c", color=GREEN_DEEP)
        T(lx + 6, yy, name, 1.9)
    yy = 265 - len(temps) * 5 - 4
    L((lx, yy), (lx + 10, yy), w=1.2, color=GREEN)
    T(lx + 13, yy - 0.7, "Heavy-haul route", 1.9)
    L((lx, yy - 5), (lx + 10, yy - 5), w=0.9, color=GREEN, dash=[3, 1.5])
    T(lx + 13, yy - 5.7, "Construction traffic", 1.9)
    CIR(lx + 5, yy - 11, 3, lw=0.3, color=GREEN_DEEP, dash=[2, 1])
    T(lx + 13, yy - 11.7, "Crane radius", 1.9)
    R(lx, yy - 19, 10, 4, lw=0.2, color=G2)
    T(lx + 13, yy - 17.7, "Permanent structure", 1.9)

    TB(lx, yy - 28, "PHASING", 2.2)
    phases = [("P1", "Earthworks, NI basemats", "months 0-14"), ("P2", "Civil works, module set", "months 10-36"),
              ("P3", "BOP, commissioning", "months 30-54")]
    for j, (p_, d, m) in enumerate(phases):
        yp = yy - 34 - j * 5.2
        R(lx, yp - 1.0, 8, 3.6, lw=0, fill=GREEN if j == 0 else (GREEN_SOFT if j == 1 else G4))
        TB(lx + 4, yp, p_, 1.8, anchor="c")
        T(lx + 10, yp, d, 1.8)
        T(lx + 64, yp, m, 1.6, anchor="r", color=G1)
    T(lx, yy - 52, "Durations indicative, not a schedule.", 1.6, color=G1)
    scale_bar(X(0), 66.5, k, [0, 50, 100, 200, 300])


# ---------------------------------------------------------------------------------------------- main


def main() -> int:
    global C
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    C = canvas.Canvas(str(PDF_PATH), pagesize=(W * mm, H * mm), pageCompression=1)
    C.setTitle("Cherenkov-1 concept drawing set, Rev 0 (fictional project)")
    C.setAuthor("Cherenkov Foundation")
    C.setSubject("Concept drawings for a fictional SMR project. Not for construction.")
    for idx, fn in enumerate(DRAW_FNS):
        C.saveState()
        C.scale(mm, mm)
        fn(idx)
        C.restoreState()
        C.showPage()
    C.save()
    print(f"wrote {PDF_PATH.relative_to(ROOT)} ({PDF_PATH.stat().st_size / 1024:.0f} KiB, {len(DRAW_FNS)} sheets)")

    try:
        import pymupdf
    except ImportError:
        print("pymupdf not installed; skipping PNG previews")
        return 0
    sheets_dir = OUT_DIR / "sheets"
    sheets_dir.mkdir(exist_ok=True)
    doc = pymupdf.open(PDF_PATH)
    for n, page in enumerate(doc):
        pix = page.get_pixmap(dpi=110)
        out = sheets_dir / f"{n + 1:02d}.png"
        pix.save(out)
    print(f"wrote {len(doc)} previews to {sheets_dir.relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
