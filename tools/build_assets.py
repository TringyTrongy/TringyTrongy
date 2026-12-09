"""Builds every image in assets/ for the profile README.

All type is converted to outlines, so the images look the same everywhere
(GitHub serves README images through an <img> tag, where web fonts do not load).

Run:  python tools/build_assets.py
      python tools/build_assets.py --github numbers.json --out DIR   (only the GitHub numbers plate)
Needs: fonttools  (pip install fonttools)
Fonts: Mona Sans and Red Hat Mono, both SIL Open Font License. They are read from tools/fonts/,
       or from the folder named in the KIT_FONTS environment variable.
"""
import argparse
import glob
import json
import math
import os
from xml.sax.saxutils import escape

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "assets"))
FONTS = os.environ.get("KIT_FONTS") or os.path.join(HERE, "fonts")


# ---------------------------------------------------------------- colour
def oklch(L, C, h):
    a, b = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l_ ** 3, m_ ** 3, s_ ** 3
    rgb = (
        4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s,
    )
    out = []
    for v in rgb:
        v = max(0.0, min(1.0, v))
        v = 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055
        out.append(round(max(0.0, min(1.0, v)) * 255))
    return "#%02x%02x%02x" % tuple(out)


# The Kit palette, same OKLCH values as the portfolio.
SHEET = oklch(0.962, 0.004, 262)
SHEET2 = oklch(0.932, 0.007, 262)
WHITE = oklch(0.992, 0.002, 262)
INK = oklch(0.28, 0.065, 272)
INK2 = oklch(0.4, 0.05, 272)
INK3 = oklch(0.455, 0.04, 272)
LINE = oklch(0.86, 0.014, 266)
ROSE = oklch(0.635, 0.155, 5)
ROSE_DEEP = oklch(0.5, 0.16, 5)
ROSE_ON_INK = oklch(0.79, 0.1, 5)
LAPIS = oklch(0.48, 0.2, 266)
LAPIS_ON_INK = oklch(0.72, 0.13, 266)
AMBER = oklch(0.83, 0.15, 86)
STYRENE = oklch(0.825, 0.018, 264)
STYRENE_DEEP = oklch(0.68, 0.03, 266)
MID = oklch(0.6, 0.04, 268)  # readable on both a white and a dark page

LIGHT = dict(
    name="light", bg=SHEET, border=LINE, text=INK, text2=INK2, text3=INK3, frame=ROSE,
    accent=ROSE_DEEP, tab_fill=ROSE_DEEP, tab_text=WHITE, dash=STYRENE_DEEP, numeral=LAPIS, rule=INK,
    tone=dict(A=ROSE_DEEP, B=LAPIS, C=INK, D=STYRENE),
)
DARK = dict(
    name="dark", bg=INK, border=oklch(0.36, 0.06, 272), text=SHEET, text2=oklch(0.86, 0.02, 266),
    text3=oklch(0.74, 0.03, 266), frame=ROSE, accent=ROSE_ON_INK, tab_fill=ROSE_ON_INK, tab_text=INK,
    dash=oklch(0.62, 0.04, 268), numeral=LAPIS_ON_INK, rule=oklch(0.86, 0.02, 266),
    tone=dict(A=ROSE_ON_INK, B=LAPIS_ON_INK, C=SHEET, D=STYRENE_DEEP),
)


# ---------------------------------------------------------------- type
def n(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


class Face:
    def __init__(self, family, **axes):
        # Any upright variable font of the family will do: a latin subset or the full file.
        files = sorted(
            f for f in glob.glob(os.path.join(glob.escape(FONTS), family + "*.ttf"))
            if "italic" not in os.path.basename(f).lower()
        )
        if not files:
            raise SystemExit(f"No {family}*.ttf in {FONTS}. Put the fonts there or set KIT_FONTS.")
        font = TTFont(files[0])
        self.font = instancer.instantiateVariableFont(font, axes)
        self.glyphs = self.font.getGlyphSet()
        self.cmap = self.font.getBestCmap()
        self.upm = self.font["head"].unitsPerEm
        self.hmtx = self.font["hmtx"]
        self.cap = self.font["OS/2"].sCapHeight / self.upm
        self.pairs = self._kerning()

    def _kerning(self):
        subs = []
        if "GPOS" not in self.font:
            return subs
        table = self.font["GPOS"].table
        idx = []
        for rec in table.FeatureList.FeatureRecord:
            if rec.FeatureTag == "kern":
                idx += [i for i in rec.Feature.LookupListIndex if i not in idx]
        for i in sorted(idx):
            lookup = table.LookupList.Lookup[i]
            for st in lookup.SubTable:
                st = getattr(st, "ExtSubTable", st)
                if hasattr(st, "PairSet") or hasattr(st, "Class1Record"):
                    subs.append((st, {g: k for k, g in enumerate(st.Coverage.glyphs)}))
        return subs

    def kern(self, left, right):
        for st, cov in self.pairs:
            if left not in cov:
                continue
            if hasattr(st, "PairSet"):
                for rec in st.PairSet[cov[left]].PairValueRecord:
                    if rec.SecondGlyph == right:
                        return (rec.Value1.XAdvance or 0) if rec.Value1 else 0
                continue
            c1 = st.ClassDef1.classDefs.get(left, 0)
            c2 = st.ClassDef2.classDefs.get(right, 0)
            v = st.Class1Record[c1].Class2Record[c2].Value1
            return (getattr(v, "XAdvance", 0) or 0) if v else 0
        return 0

    def layout(self, text, size, track=0.0):
        s = size / self.upm
        x, prev, out = 0.0, None, []
        for ch in text:
            g = self.cmap.get(ord(ch))
            if g is None:
                raise KeyError(f"no glyph for {ch!r}")
            if prev:
                x += self.kern(prev, g) * s
            out.append((g, x))
            x += self.hmtx[g][0] * s + track * size
            prev = g
        return out, (x - track * size if text else 0.0)

    def width(self, text, size, track=0.0):
        return self.layout(text, size, track)[1]

    def fit(self, text, max_width, size, track=0.0):
        w = self.width(text, size, track)
        return size if w <= max_width else size * max_width / w

    def path(self, text, x, y, size, fill, track=0.0, anchor="start", opacity=None):
        glyphs, w = self.layout(text, size, track)
        if anchor == "middle":
            x -= w / 2
        elif anchor == "end":
            x -= w
        s = size / self.upm
        pen = SVGPathPen(self.glyphs, ntos=n)
        for g, gx in glyphs:
            self.glyphs[g].draw(TransformPen(pen, (s, 0, 0, -s, x + gx, y)))
        op = f' fill-opacity="{opacity}"' if opacity is not None else ""
        return f'<path fill="{fill}"{op} d="{pen.getCommands()}"/>'


MONA = "MonaSans"
RHM = "RedHatMono"
DISP = Face(MONA, wdth=118, wght=800)   # thesis headline
WIDE = Face(MONA, wdth=125, wght=800)   # runner letters, numerals
TITLE = Face(MONA, wdth=112, wght=700)  # runner titles
BODY = Face(MONA, wdth=100, wght=600)
MONO = Face(RHM, wght=500)
MONOB = Face(RHM, wght=700)


# ---------------------------------------------------------------- svg helpers
def svg(w, h, body, label, style=""):
    st = f"<style>{style}</style>" if style else ""
    label = escape(str(label), {'"': "&quot;"})
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{label}"><title>{label}</title>{st}{"".join(body)}</svg>\n'
    )


def rect(x, y, w, h, fill, rx=0, extra=""):
    return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{n(rx)}" fill="{fill}"{extra}/>'


def circle(cx, cy, r, fill, extra=""):
    return f'<circle cx="{n(cx)}" cy="{n(cy)}" r="{n(r)}" fill="{fill}"{extra}/>'


def write(name, text):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return len(text.encode("utf-8"))


# ---------------------------------------------------------------- moulded parts
def dashed(colour):
    return f' stroke="{colour}" stroke-width="2.5" stroke-dasharray="7 6" stroke-linecap="round"'


def part(kind, cx, top, w, fill, hole, built=True, dash=None, h=58):
    """One part on the runner. Solid when built, a dashed outline when not."""
    x = cx - w / 2
    mid = top + h / 2
    out = []
    solid = fill if built else "none"
    ex = "" if built else dashed(dash)

    def holes(points, r=4.5):
        if built:
            out.extend(circle(px, py, r, hole) for px, py in points)

    if kind == "plate":
        out.append(rect(x, top, w, h, solid, 9, ex))
        holes([(x + 14, mid), (x + w - 14, mid)])
    elif kind == "slots":  # the homelab: four drive bays
        out.append(rect(x, top, w, h, solid, 9, ex))
        if built:
            for i in range(4):
                out.append(rect(x + 15 + i * (w - 36) / 3, top + 13, 6, h - 26, hole, 3))
    elif kind == "pins":  # a dev board: two rows of pin holes
        out.append(rect(x, top, w, h, solid, 7, ex))
        k = max(3, int((w - 16) // 11))
        holes([(x + 11 + i * (w - 22) / (k - 1), top + 9) for i in range(k)], 2.6)
        holes([(x + 11 + i * (w - 22) / (k - 1), top + h - 9) for i in range(k)], 2.6)
    elif kind == "disc":
        out.append(circle(cx, mid, h / 2, solid, ex))
        holes([(cx, mid)], 8)
    elif kind == "ring":
        out.append(circle(cx, mid, h / 2, solid, ex))
        holes([(cx, mid)], 16)
    elif kind == "gear":
        teeth, ro, ri = 10, h / 2, h / 2 - 7
        pts = []
        for i in range(teeth * 4):
            ang = math.tau * (i - 0.5) / (teeth * 4)
            r = ro if i % 4 in (0, 1) else ri
            pts.append(f"{n(cx + r * math.cos(ang))},{n(mid + r * math.sin(ang))}")
        join = f' stroke="{fill}" stroke-width="3" stroke-linejoin="round"' if built else ex + ' stroke-linejoin="round"'
        out.append(f'<polygon points="{" ".join(pts)}" fill="{solid}"{join}/>')
        holes([(cx, mid)], 8)
    elif kind == "beam":
        out.append(rect(x, mid - 13, w, 26, solid, 13, ex))
        holes([(x + 14, mid), (cx, mid), (x + w - 14, mid)], 4)
    elif kind == "bracket":
        t = 22
        pts = [(x + 3, top + 3), (x + t, top + 3), (x + t, top + h - t), (x + w - 3, top + h - t),
               (x + w - 3, top + h - 3), (x + 3, top + h - 3)]
        p = " ".join(f"{n(a)},{n(b)}" for a, b in pts)
        join = f' stroke="{fill}" stroke-width="6" stroke-linejoin="round"' if built else ex + ' stroke-linejoin="round"'
        out.append(f'<polygon points="{p}" fill="{solid}"{join}/>')
        holes([(x + t / 2 + 1, top + 15), (x + w - 15, top + h - t / 2 - 1)], 4)
    return "".join(out)


# rows of the hero runner: code, shape, relative width, state
RUNNER = {
    "A": [("A1", "slots", 1.35, "built"), ("A2", "beam", 1.0, "built"), ("A3", "plate", 0.85, "built"), ("A4", "disc", 0.8, "built")],
    "B": [("B1", "disc", 1.0, "built"), ("B2", "gear", 1.0, "built"), ("B3", "ring", 1.0, "built")],
    "C": [("C1", "plate", 1.0, "built"), ("C2", "disc", 0.9, "built"), ("C3", "bracket", 1.0, "built"), ("C4", "pins", 1.1, "built"), ("C5", "beam", 1.0, "built")],
    "D": [("D1", "gear", 1.0, "research"), ("D4", "plate", 1.0, "built"), ("D6", "bracket", 1.1, "idea"), ("D3", "disc", 0.9, "idea")],
}


def hero(t):
    W, H = 1200, 640
    b = [rect(1, 1, W - 2, H - 2, t["bg"], 22, f' stroke="{t["border"]}" stroke-width="2"')]

    # left column: label, thesis, name, legend
    x0 = 64
    kw = MONOB.width("KIT 01", 15, 0.08) + 24
    b.append(rect(x0, 62, kw, 30, t["tab_fill"], 7))
    b.append(MONOB.path("KIT 01", x0 + 12, 82.5, 15, t["tab_text"], 0.08))
    b.append(MONO.path("INSTRUCTION SHEET", x0 + kw + 16, 82.5, 15, t["text3"], 0.1))

    lines = ["I find out", "how things work", "by taking them", "apart."]
    size = min(DISP.fit(s, 548, 66, -0.03) for s in lines)
    lead = size * 1.02
    y = 96 + 64 + size * DISP.cap
    for i, s in enumerate(lines):
        colour = t["accent"] if i == len(lines) - 1 else t["text"]
        b.append(DISP.path(s, x0 - 2, y + i * lead, size, colour, -0.03))
    y_end = y + (len(lines) - 1) * lead

    b.append(rect(x0, y_end + 44, 44, 4, t["rule"]))
    b.append(BODY.path("Viswes Vijayaragavan Sivakumar", x0, y_end + 88, 24, t["text"], -0.005))

    ly = H - 58
    lx = x0
    b.append(rect(lx, ly - 13, 16, 16, t["text"], 4))
    b.append(MONO.path("BUILT", lx + 26, ly, 14, t["text2"], 0.08))
    lx += 26 + MONO.width("BUILT", 14, 0.08) + 30
    b.append(rect(lx + 1, ly - 12, 14, 14, "none", 4, f' stroke="{t["dash"]}" stroke-width="2" stroke-dasharray="4 3"'))
    b.append(MONO.path("NOT BUILT YET", lx + 26, ly, 14, t["text2"], 0.08))
    lx += 26 + MONO.width("NOT BUILT YET", 14, 0.08) + 30
    b.append(circle(lx + 8, ly - 5, 7, AMBER))
    b.append(MONO.path("IN RESEARCH", lx + 26, ly, 14, t["text2"], 0.08))

    # right column: the runner
    fx, fy, fw, fh = 676, 62, 460, 516
    rh = fh / 4
    frame = t["frame"]
    for k in range(1, 4):
        b.append(rect(fx, fy + rh * k - 5, fw, 10, frame))
    delay = 0
    for k, row in enumerate("ABCD"):
        top = fy + rh * k
        tone = t["tone"][row]
        b.append(WIDE.path(row, fx + 50, top + rh / 2 + 6 + 46 * WIDE.cap / 2, 46, tone, anchor="middle"))
        items = RUNNER[row]
        px0, px1 = fx + 98, fx + fw - 24
        total = sum(i[2] for i in items)
        gap = 12
        unit = (px1 - px0 - gap * (len(items) - 1)) / total
        cx = px0
        ptop = top + 27
        for code, kind, rel, state in items:
            cw = unit * rel
            mid = cx + cw / 2
            built = state != "idea"
            w = cw if kind in ("plate", "slots", "pins", "beam", "bracket") else 58
            gates = [mid] if w < 70 else [mid - w / 4, mid + w / 4]
            if kind == "bracket":
                gates = [mid - w / 2 + 12]  # the upright leg of the L
            gate_end = ptop + (16 if kind == "beam" else 1)
            for gx in gates:
                if built:
                    b.append(rect(gx - 3, top + 4, 6, gate_end - top - 3, frame))
                else:
                    b.append(f'<path d="M{n(gx)} {n(top + 6)}V{n(gate_end)}" stroke="{t["dash"]}" stroke-width="2.5" stroke-dasharray="4 4" fill="none"/>')
            shape = part(kind, mid, ptop, w, tone, t["bg"], built, t["dash"])
            label = MONOB.path(code, mid, ptop + 58 + 22, 14, t["text2"] if built else t["text3"], 0.04, "middle")
            mark = circle(mid + MONOB.width(code, 14, 0.04) / 2 + 10, ptop + 58 + 17, 5, AMBER) if state == "research" else ""
            b.append(f'<g class="p" style="animation-delay:{delay}ms">{shape}{label}{mark}</g>')
            delay += 45
            cx += cw + gap
    b.append(rect(fx, fy, fw, fh, "none", 34, f' stroke="{frame}" stroke-width="14"'))

    style = (
        "@keyframes snap{0%{opacity:0;transform:translateY(-16px)}60%{opacity:1;transform:translateY(3px)}"
        "100%{opacity:1;transform:none}}"
        ".p{animation:snap .55s cubic-bezier(.2,.8,.3,1) both}"
        "@media (prefers-reduced-motion:reduce){.p{animation:none}}"
    )
    return svg(W, H, b, "I find out how things work by taking them apart. Viswes Vijayaragavan Sivakumar. "
               "A model-kit runner holds his projects as numbered parts: "
               "solid parts are built, dashed outlines are not built yet.", style)


# ---------------------------------------------------------------- runner header bars
BARS = {
    "a": ("A", "Things I run", "4 PARTS", ROSE_DEEP, WHITE, ""),
    "b": ("B", "Things you can open right now", "3 PARTS", LAPIS, WHITE, ""),
    "c": ("C", "Things that sense", "5 PARTS", INK, WHITE, f' stroke="{INK3}" stroke-width="2"'),
    "d": ("D", "Research and making", "2 PARTS", STYRENE, INK, ""),
    "x": ("", "Not built yet", "DASHED ON PURPOSE", "none", MID, f' stroke="{MID}" stroke-width="3" stroke-dasharray="10 8"'),
}


def bar(key):
    letter, title, note, fill, ink, extra = BARS[key]
    W, H = 1200, 126
    b = []
    gate_fill = fill if fill != "none" else None
    for gx in (64, 340, 616):
        if gate_fill:
            b.append(rect(gx, 90, 14, 32, gate_fill, 3, extra if key == "c" else ""))
        else:
            b.append(f'<path d="M{gx + 7} 98V122" stroke="{MID}" stroke-width="3" stroke-dasharray="6 6" fill="none"/>')
    b.append(rect(2, 4, W - 4, 92, fill, 18, extra))
    mid = 50
    tx = 40
    if letter:
        b.append(WIDE.path(letter, tx, mid + 58 * WIDE.cap / 2, 58, ink))
        tx += WIDE.width(letter, 58) + 26
    b.append(TITLE.path(title, tx, mid + 40 * TITLE.cap / 2, 40, ink, -0.012))
    b.append(MONO.path(note, W - 40, mid + 20 * MONO.cap / 2, 20, ink, 0.1, "end", 0.9))
    label = f"Runner {letter}: {title}" if letter else title
    return svg(W, H, b, label)


# ---------------------------------------------------------------- part tabs
STATES = {
    "service": ("In service", ROSE_DEEP, "dot"),
    "works": ("Works", LAPIS, "dot"),
    "progress": ("In progress", LAPIS, "ring"),
    "research": ("In research", AMBER, "dot"),
    "designed": ("Designed in CAD", INK, "dash"),
    "idea": ("Idea, not launched", INK3, "dash"),
    "missing": ("Not built yet", INK3, "dash"),
}
TABS = [
    ("a1", "A1", "A", "service"), ("a2", "A2", "A", "works"), ("a3", "A3", "A", "works"), ("a4", "A4", "A", "works"),
    ("b1", "B1", "B", "works"), ("b2", "B2", "B", "works"), ("b3", "B3", "B", "works"),
    ("c1", "C1", "C", "progress"), ("c2", "C2", "C", "works"), ("c3", "C3", "C", "progress"),
    ("c4", "C4", "C", "works"), ("c5", "C5", "C", "works"),
    ("d1", "D1", "D", "research"), ("d4", "D4", "D", "works"), ("d3", "D3", "D", "idea"), ("d6", "D6", "D", "designed"),
    ("a1x", "A1", "A", "missing"),
]
TONES = {"A": (ROSE_DEEP, WHITE), "B": (LAPIS, WHITE), "C": (INK, WHITE), "D": (STYRENE, INK)}


def tab(code, runner, state):
    text, colour, mark = STATES[state]
    H = 52
    built = mark != "dash"
    fill, ink = TONES[runner]
    wl = MONOB.width(code, 25, 0.04) + 34
    wr = 22 + 16 + 12 + MONO.width(text, 22, 0.01) + 22
    W = wl + 8 + wr
    b = []
    base = H / 2 + 25 * MONOB.cap / 2
    if built:
        ex = f' stroke="{INK3}" stroke-width="2"' if runner == "C" else ""
        b.append(rect(1, 1, wl - 2, H - 2, fill, 11, ex))
        b.append(MONOB.path(code, wl / 2, base, 25, ink, 0.04, "middle"))
    else:
        b.append(rect(2, 2, wl - 4, H - 4, "none", 11, f' stroke="{MID}" stroke-width="3" stroke-dasharray="7 6"'))
        b.append(MONOB.path(code, wl / 2, base, 25, MID, 0.04, "middle"))
    x = wl + 8
    b.append(rect(x, 1, wr - 1, H - 2, SHEET2, 11))
    cx = x + 22 + 8
    if mark == "dot":
        b.append(circle(cx, H / 2, 8, colour))
    elif mark == "ring":
        b.append(circle(cx, H / 2, 6.5, "none", f' stroke="{colour}" stroke-width="3.5"'))
    else:
        b.append(circle(cx, H / 2, 6.5, "none", f' stroke="{colour}" stroke-width="2.5" stroke-dasharray="3.4 3.4"'))
    b.append(MONO.path(text, cx + 8 + 12, H / 2 + 22 * MONO.cap / 2, 22, INK, 0.01))
    return svg(n(math.ceil(W)), H, b, f"{code}, {text.lower()}")


# ---------------------------------------------------------------- measured plate
MEASURED = [
    ("16", "containers", ["on one second-hand", "office PC, in service"]),
    ("2.31", "Gbit/s", ["iperf3 across the direct", "2.5GbE link to the desk"]),
    ("40–70", "MB/s", ["rusp over a direct Wi-Fi", "link, typical on 5 GHz"]),
    ("13.5", "ms", ["median ONNX inference,", "PC CPU, two threads"]),
]


def plate(t, title, items, numeral, label, footer=None):
    """A spec plate: a title, a rule and four numbers.

    Each item is (number, unit, heading, caption lines). A unit sits beside the number,
    a heading sits under it in bold. `footer` is (left text, right text) for a last mono line.
    """
    W = 1200
    headed = any(head for _, _, head, _ in items)
    H = 270 + (28 if headed else 0) + (50 if footer else 0)
    b = [rect(1, 1, W - 2, H - 2, t["bg"], 22, f' stroke="{t["border"]}" stroke-width="2"')]
    x0 = 56
    b.append(MONOB.path(title, x0, 62, 16, t["text2"], 0.1))
    b.append(rect(x0, 80, W - 2 * x0, 2, t["rule"]))
    col = (W - 2 * x0) / 4

    def room(unit):
        return col - 46 - (MONOB.width(unit, 18, 0.02) + 10 if unit else 0)

    size = min(WIDE.fit(num, room(unit), 62, -0.02) for num, unit, _, _ in items)
    for i, (num, unit, head, cap) in enumerate(items):
        x = x0 + i * col
        b.append(WIDE.path(num, x, 162, size, numeral, -0.02))
        if unit:
            b.append(MONOB.path(unit, x + WIDE.width(num, size, -0.02) + 10, 162, 18, t["text"], 0.02))
        y = 198
        if head:
            b.append(MONOB.path(head, x, y, 15, t["text"], 0.08))
            y += 28
        for j, line in enumerate(cap):
            b.append(MONO.path(line, x, y + j * 24, 15.5, t["text2"]))
    if footer:
        left, right = footer
        b.append(rect(x0, H - 68, W - 2 * x0, 1, t["border"]))
        if left:
            b.append(MONO.path(left, x0, H - 36, 14, t["text3"], 0.08))
        if right:
            b.append(MONO.path(right, W - x0, H - 36, 14, t["text3"], 0.08, "end"))
    return svg(W, H, b, label)


def measured(t):
    items = [(num, unit, None, cap) for num, unit, cap in MEASURED]
    label = "Measured, not estimated: " + "; ".join(f"{a} {u} {' '.join(c)}" for a, u, c in MEASURED)
    return plate(t, "MEASURED, NOT ESTIMATED", items, t["numeral"], label)


# ---------------------------------------------------------------- GitHub numbers plate
def github_plate(t, d):
    """The numbers GitHub reports, redrawn by a scheduled workflow. `d` is written by github_numbers.py."""
    items = [
        (f"{d['contributions']:,}", None, "CONTRIBUTIONS", ["in the last year, the", "calendar's own total"]),
        (f"{d['repos']:,}", None, "PUBLIC REPOS", ["my own work,", "forks left out"]),
        (f"{d['releases']:,}", None, "RELEASES", ["published across", "those repos"]),
        (f"{d['merged_elsewhere']:,}", None, "MERGED UPSTREAM", ["pull requests in other", "people's projects"]),
    ]
    langs = ", ".join(d.get("languages", [])[:3])
    label = (
        f"On GitHub, counted {d['date']}: {items[0][0]} contributions in the last year; "
        f"{items[1][0]} public repositories of my own, forks left out; {items[2][0]} releases; "
        f"{items[3][0]} pull requests merged into other people's projects."
        + (f" Most code by bytes: {langs}." if langs else "")
    )
    footer = (f"MOST CODE BY BYTES: {langs.upper()}" if langs else "", f"COUNTED {d['date'].upper()}")
    return plate(t, "ON GITHUB, COUNTED DAILY", items, t["accent"], label, footer)


# ---------------------------------------------------------------- contact field
def contact():
    W, H = 1200, 220
    b = [rect(0, 0, W, H, LAPIS, 22)]
    x0 = 64
    b.append(MONOB.path("THE REST OF THE KIT", x0, 70, 16, WHITE, 0.1, opacity=0.85))
    b.append(DISP.path("tringytrongy.tech", x0 - 2, 138, 62, WHITE, -0.03))
    b.append(MONO.path("PORTFOLIO AND PROJECT WRITE-UPS", x0, 178, 16, WHITE, 0.08, opacity=0.85))
    cx, cy = W - 118, H / 2
    b.append(circle(cx, cy, 44, WHITE))
    b.append(f'<path d="M{cx - 14} {cy + 14}L{cx + 14} {cy - 14}M{cx - 8} {cy - 14}H{cx + 14}V{cy + 8}" fill="none" '
             f'stroke="{LAPIS}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>')
    return svg(W, H, b, "The rest of the kit is at tringytrongy.tech: portfolio and project write-ups.")


def main():
    global OUT
    ap = argparse.ArgumentParser(description="Build the README images.")
    ap.add_argument("--github", metavar="JSON", help="build only the GitHub numbers plate from this file")
    ap.add_argument("--out", metavar="DIR", help="write here instead of assets/")
    args = ap.parse_args()
    if args.out:
        OUT = os.path.abspath(args.out)
    if args.github:
        with open(args.github, encoding="utf-8") as f:
            data = json.load(f)
        for t in (LIGHT, DARK):
            name = f"github-{t['name']}.svg"
            print(f"{write(name, github_plate(t, data)) / 1024:7.1f} KB  {name}")
        return
    sizes = {}
    for t in (LIGHT, DARK):
        sizes[f"hero-{t['name']}.svg"] = write(f"hero-{t['name']}.svg", hero(t))
        sizes[f"measured-{t['name']}.svg"] = write(f"measured-{t['name']}.svg", measured(t))
    for key in BARS:
        sizes[f"runner-{key}.svg"] = write(f"runner-{key}.svg", bar(key))
    for name, code, runner, state in TABS:
        sizes[f"tab-{name}.svg"] = write(f"tab-{name}.svg", tab(code, runner, state))
    sizes["contact.svg"] = write("contact.svg", contact())
    for k, v in sizes.items():
        print(f"{v / 1024:7.1f} KB  {k}")
    print(f"{sum(sizes.values()) / 1024:7.1f} KB  total, {len(sizes)} files")


if __name__ == "__main__":
    main()
