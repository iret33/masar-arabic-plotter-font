"""Place shaped text and turn it into pen paths, in the order a pen should draw them."""

from .geometry import rounded, transform
from .glyphs import ASC, CLEAR, DOT, GLYPHS, MARKS
from .shaping import shape_line

DOT_STYLES = ("square", "dash")
LINE = 1500    # default distance between baselines, in font units


def dot_path(x, y, style="square"):
    h = DOT / 2
    if style == "dash":
        return [("M", x + h, y), ("L", x - h, y)]
    return rounded([(x + h, y + h), (x - h, y + h), (x - h, y - h), (x + h, y - h), (x + h, y + h)], radius=0)


class Stroke:
    def __init__(self, path, kind, line=0):
        self.path, self.kind, self.line = path, kind, line  # kind: letter, dot, haraka


def glyph_strokes(name, dots="square"):
    g = GLYPHS[name]
    return [Stroke(p, "letter") for p in g.strokes] + [Stroke(dot_path(x, y, dots), "dot") for x, y in g.dots]


def mark_strokes(item):
    """Paths of the harakat of one item, relative to the item's origin."""
    g = GLYPHS[item.glyph]
    up, down = {}, {}
    out = []
    for name, comp in item.marks:
        m = MARKS[name]
        if m.below:
            ax, ay = g.feet[comp] if g.feet else g.bottom
            x, y = ax, down.get(comp, ay - CLEAR)
            down[comp] = y - m.height - CLEAR * 0.7
        else:
            ax, ay = g.arms[comp] if g.arms else g.top
            x, y = ax, up.get(comp, ay + CLEAR)
            up[comp] = y + m.height + CLEAR * 0.7
        out += [transform(p, e=x, f=y) for p in m.strokes]
    return out


def advance(items):
    return sum(GLYPHS[i.glyph].adv for i in items)


def _near(a, b):
    return abs(a[0] - b[0]) < 0.01 and abs(a[1] - b[1]) < 0.01


def _append(path, more):
    """Continue a path with another that starts where it ends, without a needless stop."""
    more = list(more[1:])
    if path[-1][0] == "L" and more and more[0][0] == "L" and len(path) > 1:
        (x0, y0), (x1, y1), (x2, y2) = path[-2][-2:], path[-1][-2:], more[0][-2:]
        cross = (x1 - x0) * (y2 - y1) - (y1 - y0) * (x2 - x1)
        if abs(cross) < 1e-6 and (x1 - x0) * (x2 - x1) + (y1 - y0) * (y2 - y1) > 0:
            path.pop()
    path.extend(more)


def line_strokes(items, dots="square", stretch=None, spaces=0.0, stitch=True):
    """Items in visual order -> strokes in font units, x=0 at the left of the line.

    stretch maps an item to the length of kashida added after it (on its left).
    Letters of one word whose lines meet are stitched into one path, so the pen
    writes the body of the word first and then goes back for teeth, stems, dots
    and harakat, right to left, the way a hand does.
    """
    stretch = stretch or {}
    x = 0.0
    placed = []
    for it in items:
        x += stretch.get(it, 0.0)
        placed.append((it, x))
        x += GLYPHS[it.glyph].adv + (spaces if it.glyph == "space" else 0)
    width = x
    out = []
    word = {"letter": [], "dot": [], "haraka": []}

    def flush():
        out.extend(word["letter"] + word["dot"] + word["haraka"])
        for k in word:
            word[k] = []

    open_end = None  # the stroke that stopped at the join on the left of the last glyph
    for it, gx in reversed(placed):
        if it.glyph == "space":
            flush()
            open_end = None
            continue
        g = GLYPHS[it.glyph]
        first = True
        tail = None
        for p in g.strokes:
            p = transform(p, e=gx)
            if first and open_end is not None and it.joins_right and _near(p[0][1:], open_end.path[-1][-2:]):
                _append(open_end.path, p)
                s = open_end
            else:
                s = Stroke(p, "letter")
                word["letter"].append(s)
            first = False
            if it.joins_left and _near(p[-1][-2:], (gx, 0)):
                tail = s
        k = stretch.get(it, 0.0)
        if k and tail is not None:
            _append(tail.path, [("M", gx, 0), ("L", gx - k, 0)])
        open_end = tail if stitch else None
        word["dot"] += [Stroke(dot_path(gx + dx, dy, dots), "dot") for dx, dy in g.dots]
        word["haraka"] += [Stroke(transform(p, e=gx), "haraka") for p in mark_strokes(it)]
    flush()
    return out, width


def kashida_slots(items):
    """One join per word that may be stretched: the last one that looks natural."""
    slots, word = [], []

    def pick():
        best = None
        for it in word:
            if it.joins_left:
                score = 2 if it.glyph.split(".")[0] in ("seen", "sheen", "sad", "dad") else 1
                if best is None or score >= best[0]:
                    best = (score, it)
        if best and len(word) > 1:
            slots.append(best[1])

    for it in reversed(items):  # reading order
        if it.glyph == "space":
            pick()
            word = []
        else:
            word.append(it)
    pick()
    return slots


def wrap(text, width):
    """Break paragraphs into lines no wider than width (font units)."""
    lines = []
    for para in text.split("\n"):
        words = para.split()
        if not words:
            lines.append(("", True))
            continue
        cur, wrapped = words[0], False
        for w in words[1:]:
            if width and advance(shape_line(cur + " " + w)) > width:
                lines.append((cur, False))
                cur, wrapped = w, True
            else:
                cur += " " + w
        # a paragraph that never wrapped (a verse, a title) may be justified too
        lines.append((cur, wrapped))
    return lines


def layout(text, size=10.0, width=None, align="right", leading=None, dots="square", kashida=False, stitch=True):
    """Text -> (strokes, page width, page height) in millimetres, y down.

    size      height of the letter alef, in mm
    width     wrap to this width, in mm
    align     right, center, left or justify
    leading   distance between baselines, in mm (default: about twice the size)
    kashida   justify by stretching the joins between letters, not the spaces
    """
    k = size / ASC
    step = (leading / k) if leading else LINE
    limit = width / k if width else None
    rows = [(shape_line(t), last) for t, last in wrap(text, limit)]
    full = limit or max([advance(r) for r, _ in rows] + [1])
    placed = []
    for n, (items, last) in enumerate(rows):
        stretch, spaces = {}, 0.0
        room = full - advance(items)
        if align == "justify" and room > 0 and not last:
            slots = kashida_slots(items) if kashida else []
            gaps = sum(i.glyph == "space" for i in items)
            if slots:
                stretch = {it: room / len(slots) for it in slots}
            elif gaps:
                spaces = room / gaps
        strokes, w = line_strokes(items, dots, stretch, spaces, stitch)
        dx = {"right": full - w, "justify": full - w, "center": (full - w) / 2, "left": 0}[align]
        for s in strokes:
            placed.append(Stroke(transform(s.path, e=dx, f=-n * step), s.kind, n))
    if not placed:
        return [], 0.0, 0.0
    ys = [v for s in placed for c in s.path for v in c[2::2]]
    xs = [v for s in placed for c in s.path for v in c[1::2]]
    top, bottom, left, right = max(ys), min(ys), min(xs + [0]), max(xs + [full])
    for s in placed:
        s.path = transform(s.path, a=k, d=-k, e=-left * k, f=top * k)
    return placed, (right - left) * k, (top - bottom) * k
