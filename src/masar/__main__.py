"""Command line: Arabic text in, plotter-ready SVG out."""

import argparse
import sys

from . import __version__
from .glyphs import ASC
from .geometry import length
from .layout import DOT_STYLES, layout
from .shaping import missing, preshaped
from .svg import write_svg


def main(argv=None):
    p = argparse.ArgumentParser(prog="masar", description="Write Arabic text as single pen strokes (SVG, in mm).")
    p.add_argument("text", nargs="?", help='the text; \\n starts a new line; "-" or nothing reads standard input')
    p.add_argument("-f", "--file", help="read the text from a UTF-8 file")
    p.add_argument("-o", "--output", help="SVG file to write (default: standard output)")
    p.add_argument("-s", "--size", type=float, default=10, help="height of the letter alef in mm (default 10)")
    p.add_argument("-w", "--width", type=float, help="wrap to this width in mm")
    p.add_argument("-a", "--align", choices=["right", "center", "left", "justify"], default="right")
    p.add_argument("-k", "--kashida", action="store_true", help="justify by stretching the letters' joins (needs --width)")
    p.add_argument("--leading", type=float, help="distance between baselines in mm")
    p.add_argument("--dots", choices=DOT_STYLES, default="square", help="draw dots as small squares or short dashes")
    p.add_argument("--layers", action="store_true", help="separate layers for letters, dots and harakat")
    p.add_argument("--no-stitch", action="store_true", help="keep every letter a separate path")
    p.add_argument("--margin", type=float, default=10, help="page margin in mm (default 10)")
    p.add_argument("--pen", type=float, default=0.3, help="pen width in mm, for the preview and the size check")
    p.add_argument("--preshaped", action="store_true", help="print text to paste into Inkscape's Hershey Text instead of drawing")
    p.add_argument("--version", action="version", version=__version__)
    a = p.parse_args(argv)

    if a.size <= 0 or a.pen <= 0 or (a.width is not None and a.width <= 0):
        p.error("size, pen and width must be more than 0")
    if a.file:
        with open(a.file, encoding="utf-8-sig") as fh:
            text = fh.read()
    elif a.text and a.text != "-":
        text = a.text.replace("\\n", "\n")
    else:
        text = sys.stdin.read()
    text = text.strip("\r\n")

    bad = missing(text)
    if bad:
        names = " ".join(f"{c} (U+{ord(c):04X})" for c in bad)
        print(f"masar: the font has no drawing for: {names}. Left out.", file=sys.stderr)
    if a.preshaped:
        result = preshaped(text) + "\n"
    else:
        align = "justify" if a.kashida else a.align
        strokes, w, h = layout(text, a.size, a.width, align, a.leading, a.dots, a.kashida, not a.no_stitch)
        if not strokes:
            p.error("nothing to draw")
        result = write_svg(strokes, w, h, a.margin, a.pen, a.layers, title=text.replace("\n", " / ")[:120])
        if a.size < 13 * a.pen:
            print(f"masar: with a {a.pen} mm pen, letters under {13 * a.pen:.1f} mm start to fill in.", file=sys.stderr)
        down = sum(length([(c[0], *[v * 20 for v in c[1:]]) for c in s.path]) for s in strokes) / 20
        print(f"masar: {w:.1f} x {h:.1f} mm, {len(strokes)} strokes, {down / 1000:.2f} m of ink.", file=sys.stderr)
    if a.output:
        with open(a.output, "w", encoding="utf-8") as fh:
            fh.write(result)
    else:
        sys.stdout.write(result)


if __name__ == "__main__":
    main()
