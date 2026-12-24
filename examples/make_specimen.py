"""Draw docs/specimen.svg and docs/pen-path.svg with the font itself.

    python examples/make_specimen.py
"""

import colorsys
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from masar.geometry import num
from masar.layout import layout
from masar.svg import to_d3

INK, RED, BLUE = "#1c1b19", "#c8102e", "#0057b8"
PAGE = 200
INNER = 164


def group(strokes, x, y, pen, colours):
    out = [f'<g transform="translate({num(x)} {num(y)})" stroke-width="{num(pen)}">']
    out += [f'<path d="{to_d3(s.path)}" stroke="{colours[s.kind]}"/>' for s in strokes]
    return out + ["</g>"]


def specimen():
    plain = dict.fromkeys(("letter", "dot", "haraka"), INK)
    colour = {"letter": INK, "dot": RED, "haraka": BLUE}
    rows = [  # text, layout options, pen, colours, space after
        ("مسار", dict(size=38, width=INNER, align="justify", kashida=True), 0.9, {**plain, "dot": RED}, 14),
        ("خط عربي بضربة قلم واحدة للرسم الآلي", dict(size=9.5, width=INNER, align="justify", kashida=True), 0.45, plain, 15),
        ("ا ب ت ث ج ح خ د ذ ر ز س ش\nص ض ط ظ ع غ ف ق ك ل م ن ه و ي", dict(size=11, width=INNER + 60, align="center", leading=23), 0.45, plain, 15),
        ("الخيل والليل والبيداء تعرفني\nوالسيف والرمح والقرطاس والقلم", dict(size=13, width=INNER, align="justify", kashida=True, leading=27), 0.5, colour, 15),
        ("اقْرَأْ وَرَبُّكَ الْأَكْرَمُ الَّذِي عَلَّمَ بِالْقَلَمِ", dict(size=11, width=INNER, align="center"), 0.45, colour, 15),
        ("٠١٢٣٤٥٦٧٨٩   0123456789", dict(size=10, width=INNER, align="center"), 0.45, plain, 0),
    ]
    y, body = 20.0, []
    for text, opts, pen, colours, after in rows:
        strokes, w, h = layout(text, **opts)
        body += group(strokes, (PAGE - w) / 2, y, pen, colours)
        y += h + after
    save("specimen.svg", PAGE, y + 20, body)


def pen_path():
    """One word, one colour per pen-down, numbered by where the pen lands."""
    strokes, w, h = layout("مشق القلم", 26)
    out = ['<g transform="translate(12 12)" stroke-width="0.9">']
    for i, s in enumerate(strokes):
        c = "#%02x%02x%02x" % tuple(int(255 * v) for v in colorsys.hsv_to_rgb(i * 0.618 % 1, 0.85, 0.72))
        out.append(f'<path d="{to_d3(s.path)}" stroke="{c}"/>')
        if s.kind == "letter":
            x, y = s.path[0][1:]
            out.append(f'<circle cx="{num(x)}" cy="{num(y)}" r="1.1" fill="#fff" stroke="{c}" stroke-width="0.6"/>')
    save("pen-path.svg", w + 24, h + 24, out + ["</g>"])


def save(name, w, h, body):
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{num(w)}mm" height="{num(h)}mm" viewBox="0 0 {num(w)} {num(h)}" '
            'fill="none" stroke-linecap="round" stroke-linejoin="round">')
    text = "\n".join([head, f'<rect width="{num(w)}" height="{num(h)}" fill="#fbf9f4"/>'] + body + ["</svg>"]) + "\n"
    (ROOT / "docs" / name).write_text(text, encoding="utf-8")


if __name__ == "__main__":
    specimen()
    pen_path()
