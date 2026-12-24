"""Write strokes as an SVG a plotter program can use as it is."""

from xml.sax.saxutils import escape

from .geometry import num, to_d

LAYERS = {"letter": ("1 letters", "#000000"), "dot": ("2 dots", "#c8102e"), "haraka": ("3 harakat", "#0057b8")}


def write_svg(strokes, width, height, margin=10.0, pen=0.3, layers=False, title=""):
    """One <path> per pen-down. With layers=True, dots and harakat go on their own
    Inkscape layers so that they can have their own pens."""
    w, h = width + 2 * margin, height + 2 * margin
    out = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
        f'width="{num(w)}mm" height="{num(h)}mm" viewBox="0 0 {num(w)} {num(h)}">',
    ]
    if title:
        out.append(f"<title>{escape(title)}</title>")
    kinds = ["letter", "dot", "haraka"] if layers else [None]
    for kind in kinds:
        chosen = [s for s in strokes if kind is None or s.kind == kind]
        if not chosen:
            continue
        label, colour = LAYERS[kind] if kind else ("1 text", "#000000")
        out.append(
            f'<g inkscape:groupmode="layer" inkscape:label="{label}" fill="none" stroke="{colour}" '
            f'stroke-width="{num(pen)}" stroke-linecap="round" stroke-linejoin="round" '
            f'transform="translate({num(margin)} {num(margin)})">'
        )
        out += [f'<path d="{to_d3(s.path)}"/>' for s in chosen]
        out.append("</g>")
    out.append("</svg>")
    return "\n".join(out) + "\n"


def to_d3(path):
    return "".join(c[0] + " ".join(f"{v:.3f}".rstrip("0").rstrip(".") or "0" for v in c[1:]) for c in path).replace("-0 ", "0 ")
