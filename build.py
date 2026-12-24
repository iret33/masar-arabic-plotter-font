"""Build every file in fonts/ and docs/ from the drawings in src/masar/glyphs.py.

    pip install -r requirements-dev.txt
    python build.py
"""

import json
import pathlib
import sys
import zipfile

ROOT = pathlib.Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))

import pathops
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import newTable

from masar import __version__, shaping
from masar.geometry import num, to_d, transform
from masar.glyphs import ASC, CLEAR, GLYPHS, MARKS
from masar.layout import dot_path, glyph_strokes

PEN = 44          # line thickness of the on-screen outlines, in font units
ASCENT, DESCENT = 1050, -450
MARK_X = 150      # harakat are drawn around x=0, but Inkscape cuts off what lies left of it
FEA_ORDER = ("isol", "init", "medi", "fina")
COPYRIGHT = "Copyright 2026 The Masar Project Authors (https://github.com/iret33/masar-arabic-plotter-font)"
LICENCE = "This Font Software is licensed under the SIL Open Font License, Version 1.1. https://openfontlicense.org"


def one_path(name, dots):
    return [s.path for s in glyph_strokes(name, dots)]


# ------------------------------------------------------------------ SVG 1.1 font
def svg_font(style, dots):
    """For Inkscape's Hershey Text and other readers of SVG fonts. Such readers
    map one character to one glyph, so the contextual forms sit on Unicode's
    presentation forms and plain letters give the isolated form."""
    rows = {}
    for (fam, f), ch in shaping.PRESENTATION.items():
        rows[ch] = shaping.form(fam, f) if not fam.startswith("lamalef") else f"{fam}.{f}"
    for ch, (fam, _) in shaping.LETTERS.items():
        rows[ch] = "hamza" if fam == "hamza" else shaping.form(fam, "isol")
    rows["\ufe80"], rows[shaping.TATWEEL] = "hamza", "tatweel"
    rows["\ufbe8"], rows["\ufbe9"] = "behDotless.init", "behDotless.medi"
    rows.update(shaping.OTHERS)
    out = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" version="1.1">',
        f"<metadata>Masar {style} {__version__}. Single-line Arabic font for pen plotters.\n{COPYRIGHT}\n{LICENCE}\n"
        "Text must be shaped first: see the README, or run: masar --preshaped</metadata>",
        "<defs>",
        f'<font id="Masar{style}" horiz-adv-x="350">',
        f'<font-face font-family="Masar {style}" units-per-em="1000" ascent="{ASCENT}" descent="{DESCENT}" cap-height="{ASC}" x-height="300"/>',
        '<missing-glyph horiz-adv-x="350" d="M60 0L290 0L290 500L60 500L60 0"/>',
    ]
    for ch in sorted(rows):
        g = GLYPHS[rows[ch]]
        d = "".join(to_d(p) for p in one_path(rows[ch], dots))
        out.append(f'<glyph unicode="&#x{ord(ch):04x};" glyph-name="{rows[ch]}" horiz-adv-x="{num(g.adv)}"' + (f' d="{d}"/>' if d else "/>"))
    return "\n".join(out + ["</font>", "</defs>", "</svg>"]) + "\n"


# ------------------------------------------------------------------ OpenType
def outline(paths):
    """The same strokes as filled shapes, for screens and for programs that
    ignore the SVG table."""
    total = pathops.Path()
    for p in paths:
        one = pathops.Path()
        pen = one.getPen()
        for c in p:
            if c[0] == "M":
                pen.moveTo(c[1:])
            elif c[0] == "L":
                pen.lineTo(c[1:])
            else:
                pen.curveTo(c[1:3], c[3:5], c[5:7])
        pen.endPath()
        one.stroke(PEN, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
        one.convertConicsToQuads(0.5)
        total.addPath(one)
    total.simplify(fix_winding=True, keep_starting_points=False)
    return total


def features(glyphs):
    out = ["languagesystem DFLT dflt;", "languagesystem arab dflt;"]
    for f in ("init", "medi", "fina"):
        rules = []
        for fam, jt in {v[0]: v for v in shaping.LETTERS.values()}.values():
            if jt == "U" or (jt == "R" and f != "fina"):
                continue
            rules.append(f"  sub {gname(fam, 'isol')} by {gname(fam, f)};")
        out += [f"feature {f} {{"] + sorted(set(rules)) + [f"}} {f};"]
    out += ["lookup lamalef {", "  lookupflag IgnoreMarks;"]
    for ch, lig in shaping.LAMALEF.items():
        fam = shaping.LETTERS[ch][0]
        out.append(f"  sub lam.init {fam}.fina by {lig}.isol;")
        out.append(f"  sub lam.medi {fam}.fina by {lig}.fina;")
    out += ["} lamalef;", "feature rlig { lookup lamalef; } rlig;"]
    for m in MARKS.values():
        out.append(f"markClass {m.name} <anchor {MARK_X} 0> @{'BELOW' if m.below else 'ABOVE'};")
    bases = [n for n in glyphs if n != "space" and glyphs[n].arms is None]
    ligs = [n for n in glyphs if glyphs[n].arms]
    out.append("feature mark {")
    out.append("  lookup base {")
    for n in bases:
        g = glyphs[n]
        out.append(f"    pos base {n} <anchor {r(g.top[0])} {r(g.top[1] + CLEAR)}> mark @ABOVE <anchor {r(g.bottom[0])} {r(g.bottom[1] - CLEAR)}> mark @BELOW;")
    out += ["  } base;", "  lookup liga {"]
    for n in ligs:
        g = glyphs[n]
        a = [f"<anchor {r(x)} {r(y + CLEAR)}> mark @ABOVE <anchor {r(u)} {r(v - CLEAR)}> mark @BELOW" for (x, y), (u, v) in zip(g.arms, g.feet)]
        out.append(f"    pos ligature {n} {a[0]} ligComponent {a[1]};")
    out += ["  } liga;", "} mark;", "feature mkmk {"]
    for below in (False, True):
        cls = "BELOW" if below else "ABOVE"
        out.append(f"  lookup mk{cls} {{")
        for m in MARKS.values():
            if m.below == below:
                y = -(m.height + CLEAR * 0.7) if below else m.height + CLEAR * 0.7
                out.append(f"    pos mark {m.name} <anchor {MARK_X} {r(y)}> mark @{cls};")
        out.append(f"  }} mk{cls};")
    out.append("} mkmk;")
    return "\n".join(out)


def r(v):
    return int(round(v))


def gname(fam, f):
    return "hamza" if fam == "hamza" else f"{fam}.{f}"


# OpenType needs a glyph of its own wherever two letters share a drawing
COPIES = {f"{fam}.{f}": src for (fam, f), src in shaping.BORROW.items()}


def opentype(style, dots, path):
    drawings = {n: [s.path for s in glyph_strokes(n, dots)] for n in GLYPHS}
    adv = {n: r(g.adv) for n, g in GLYPHS.items()}
    glyphs = dict(GLYPHS)
    for n, src in COPIES.items():
        drawings[n], adv[n], glyphs[n] = drawings[src], adv[src], GLYPHS[src]
    for n, m in MARKS.items():
        drawings[n], adv[n] = [transform(p, e=MARK_X) for p in m.strokes], 0
    drawings[".notdef"], adv[".notdef"] = [[("M", 60, 0), ("L", 290, 0), ("L", 290, 500), ("L", 60, 500), ("L", 60, 0)]], 350
    for n in ("zwnj", "zwj"):
        drawings[n], adv[n] = [], 0
    order = [".notdef"] + sorted(n for n in drawings if n != ".notdef")
    cmap = {0x200C: "zwnj", 0x200D: "zwj", 0x640: "tatweel"}
    for ch, (fam, _) in shaping.LETTERS.items():
        cmap[ord(ch)] = gname(fam, "isol")
    for ch, n in list(shaping.OTHERS.items()) + list(shaping.MARKS.items()):
        cmap[ord(ch)] = n

    fb = FontBuilder(1000, isTTF=False)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap)
    chars, metrics = {}, {}
    for n in order:
        pen, shape = T2CharStringPen(adv[n], None), outline(drawings[n])
        shape.draw(Cubic(pen))
        chars[n] = pen.getCharString()
        metrics[n] = (adv[n], r(shape.bounds[0]) if drawings[n] else 0)
    family = "Masar" if style == "Regular" else f"Masar {style}"
    ps = f"Masar-{style}"
    fb.setupCFF(ps, {"FullName": family, "FamilyName": family, "Notice": COPYRIGHT}, chars, {})
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=ASCENT, descent=DESCENT)
    fb.setupNameTable({
        "copyright": COPYRIGHT, "familyName": family, "styleName": "Regular",
        "uniqueFontIdentifier": f"{__version__};{ps}", "fullName": family, "psName": ps,
        "version": f"Version {__version__}", "licenseDescription": LICENCE, "licenseInfoURL": "https://openfontlicense.org",
        "description": "Arabic single-line font for pen plotters. The SVG table holds open centreline strokes.",
    })
    fb.setupOS2(version=4, sTypoAscender=ASCENT, sTypoDescender=DESCENT, sTypoLineGap=0, usWinAscent=ASCENT, usWinDescent=-DESCENT,
                sxHeight=300, sCapHeight=ASC, fsType=0, achVendID="MASR", fsSelection=0x40 | 0x80,
                ulUnicodeRange1=(1 << 13) | 1, ulUnicodeRange2=0)
    fb.setupPost(isFixedPitch=0, underlinePosition=-120, underlineThickness=PEN)
    addOpenTypeFeaturesFromString(fb.font, features(glyphs))
    svg = newTable("SVG ")
    svg.docList = []
    for gid, n in enumerate(order):
        if drawings[n]:
            d = "".join(to_d(transform(p, d=-1)) for p in drawings[n])
            svg.docList.append((
                f'<svg xmlns="http://www.w3.org/2000/svg" id="glyph{gid}"><path d="{d}" fill="none" stroke="currentColor" '
                f'stroke-width="{PEN}" stroke-linecap="round" stroke-linejoin="round"/></svg>', gid, gid))
    fb.font["SVG "] = svg
    fb.font["head"].created = fb.font["head"].modified = 3881260800  # fixed, so that builds repeat exactly
    fb.font.recalcTimestamp = False
    fb.save(path)


class Cubic:
    """Pathops hands back quadratic segments; CFF wants cubic ones."""

    def __init__(self, pen):
        self.pen, self.at = pen, None

    def moveTo(self, p):
        self.at = p
        self.pen.moveTo(p)

    def lineTo(self, p):
        self.at = p
        self.pen.lineTo(p)

    def curveTo(self, *p):
        self.at = p[-1]
        self.pen.curveTo(*p)

    def qCurveTo(self, *p):
        from fontTools.pens.basePen import decomposeQuadraticSegment
        for c, e in decomposeQuadraticSegment(p):
            (x0, y0), (x1, y1), (x2, y2) = self.at, c, e
            self.curveTo((x0 + 2 / 3 * (x1 - x0), y0 + 2 / 3 * (y1 - y0)), (x2 + 2 / 3 * (x1 - x2), y2 + 2 / 3 * (y1 - y2)), e)

    def closePath(self):
        self.pen.closePath()

    def endPath(self):
        self.pen.endPath()


# ------------------------------------------------------------------ JSON, web page
def data():
    """The drawings and the tables a renderer needs, for JavaScript and others."""
    cmds = lambda p: [[c[0], *[round(v, 2) for v in c[1:]]] for c in p]
    glyphs = {}
    for n, g in GLYPHS.items():
        glyphs[n] = {"adv": g.adv, "strokes": [cmds(p) for p in g.strokes], "dots": g.dots, "top": g.top, "bottom": g.bottom}
        if g.arms:
            glyphs[n]["arms"], glyphs[n]["feet"] = g.arms, g.feet
    return {
        "name": "Masar", "version": __version__, "licence": "OFL-1.1", "unitsPerEm": 1000, "alefHeight": ASC, "clear": CLEAR, "dot": 50,
        "glyphs": glyphs,
        "marks": {n: {"strokes": [cmds(p) for p in m.strokes], "below": m.below, "height": round(m.height, 2)} for n, m in MARKS.items()},
        "letters": shaping.LETTERS, "borrow": {f"{a}.{b}": v for (a, b), v in shaping.BORROW.items()},
        "lamalef": shaping.LAMALEF, "harakat": shaping.MARKS, "others": shaping.OTHERS, "mirror": shaping.MIRROR,
    }


# ------------------------------------------------------------------ Inkscape
def inkscape_zip():
    """The folder that goes into Inkscape's user extensions, as one download."""
    top = "hershey-text-arabic/"
    files = {top + p.name: p for p in sorted((ROOT / "inkscape").iterdir()) if p.suffix in (".inx", ".py", ".txt")}
    files.update({top + "masar/" + p.name: p for p in sorted((ROOT / "src" / "masar").glob("*.py")) if p.name != "__main__.py"})
    files[top + "masar/OFL.txt"] = ROOT / "OFL.txt"
    files[top + "masar/LICENSE-CODE.txt"] = ROOT / "LICENSE-CODE.txt"
    with zipfile.ZipFile(ROOT / "inkscape" / "hershey-text-arabic.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for name, path in files.items():
            info = zipfile.ZipInfo(name, (2026, 12, 24, 0, 0, 0))  # fixed, so that builds repeat exactly
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(info, path.read_bytes())


def main():
    fonts = ROOT / "fonts"
    fonts.mkdir(exist_ok=True)
    blob = json.dumps(data(), ensure_ascii=False, separators=(",", ":"))
    (fonts / "masar.json").write_text(blob + "\n", encoding="utf-8")
    for style, dots in (("Regular", "square"), ("Dash", "dash")):
        (fonts / f"Masar-{style}.svg").write_text(svg_font(style, dots), encoding="utf-8")
        opentype(style, dots, fonts / f"Masar-{style}.otf")
    page = ROOT / "web" / "index.template.html"
    if page.exists():
        docs = ROOT / "docs"
        docs.mkdir(exist_ok=True)
        js = (ROOT / "web" / "masar.js").read_text(encoding="utf-8")
        html = page.read_text(encoding="utf-8").replace("/*MASAR_JS*/", js).replace("/*MASAR_DATA*/null", blob)
        (docs / "index.html").write_text(html, encoding="utf-8")
    inkscape_zip()
    print("built", ", ".join(sorted(p.name for p in fonts.iterdir())))


if __name__ == "__main__":
    main()
