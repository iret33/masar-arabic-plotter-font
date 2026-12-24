"""Turn corner points into pen paths with small rounded corners.

A path is a list of commands in font units, y up:
    ("M", x, y), ("L", x, y), ("C", x1, y1, x2, y2, x, y)
Paths are open unless they end where they start. Nothing here ever outlines a
stroke: every path is the line the pen tip follows.
"""

import math

RADIUS = 70  # default corner radius, in units of 1/1000 em


def _unit(ax, ay, bx, by):
    d = math.hypot(bx - ax, by - ay)
    return ((bx - ax) / d, (by - ay) / d, d) if d else (0.0, 0.0, 0.0)


def rounded(points, closed=False, radius=RADIUS):
    """Polyline -> path. Each point is (x, y) or (x, y, r); r=0 keeps it sharp."""
    pts = [(p[0], p[1], p[2] if len(p) > 2 else radius) for p in points]
    n = len(pts)
    if closed:
        # start half way along the first side, where the seam does not show
        (ax, ay, _), (bx, by, _) = pts[0], pts[1]
        mid = ((ax + bx) / 2, (ay + by) / 2, 0)
        pts = [mid] + pts[1:] + [pts[0], mid]
        n = len(pts)
    out = [("M", pts[0][0], pts[0][1])]
    for i in range(1, n - 1):
        (ax, ay, _), (bx, by, r), (cx, cy, _) = pts[i - 1], pts[i], pts[i + 1]
        ux, uy, du = _unit(bx, by, ax, ay)
        vx, vy, dv = _unit(bx, by, cx, cy)
        turn = math.pi - math.acos(max(-1.0, min(1.0, ux * vx + uy * vy)))
        if r <= 0 or turn < 1e-6:
            out.append(("L", bx, by))
            continue
        # a neighbour that is also a corner shares its side, an end point does not
        room_a = du if i == 1 else du / 2
        room_b = dv if i == n - 2 else dv / 2
        t = min(r * math.tan(turn / 2), room_a, room_b)
        rr = t / math.tan(turn / 2)
        h = 4 / 3 * math.tan(turn / 4) * rr
        sx, sy, ex, ey = bx + ux * t, by + uy * t, bx + vx * t, by + vy * t
        if math.hypot(sx - out[-1][-2], sy - out[-1][-1]) > 1e-6:
            out.append(("L", sx, sy))
        out.append(("C", sx - ux * h, sy - uy * h, ex - vx * h, ey - vy * h, ex, ey))
    if math.hypot(pts[-1][0] - out[-1][-2], pts[-1][1] - out[-1][-1]) > 1e-6:
        out.append(("L", pts[-1][0], pts[-1][1]))
    return out


def transform(path, a=1.0, b=0.0, c=0.0, d=1.0, e=0.0, f=0.0):
    out = []
    for cmd in path:
        xy = cmd[1:]
        new = []
        for i in range(0, len(xy), 2):
            x, y = xy[i], xy[i + 1]
            new += [a * x + c * y + e, b * x + d * y + f]
        out.append((cmd[0], *new))
    return out


def reverse(path):
    pts = [path[0][1:]]
    segs = []
    for cmd in path[1:]:
        segs.append((pts[-1], cmd))
        pts.append(cmd[-2:])
    out = [("M", *pts[-1])]
    for start, cmd in reversed(segs):
        if cmd[0] == "L":
            out.append(("L", *start))
        else:
            out.append(("C", cmd[3], cmd[4], cmd[1], cmd[2], *start))
    return out


def flatten(path, tolerance=1.0):
    """Path -> list of (x, y) points."""
    pts = [(path[0][1], path[0][2])]
    for cmd in path[1:]:
        if cmd[0] == "L":
            pts.append((cmd[1], cmd[2]))
            continue
        x0, y0 = pts[-1]
        x1, y1, x2, y2, x3, y3 = cmd[1:]
        size = math.hypot(x1 - x0, y1 - y0) + math.hypot(x2 - x1, y2 - y1) + math.hypot(x3 - x2, y3 - y2)
        steps = max(2, int(math.ceil(math.sqrt(size / (4 * tolerance)))))
        for k in range(1, steps + 1):
            t = k / steps
            s = 1 - t
            pts.append((
                s**3 * x0 + 3 * s * s * t * x1 + 3 * s * t * t * x2 + t**3 * x3,
                s**3 * y0 + 3 * s * s * t * y1 + 3 * s * t * t * y2 + t**3 * y3,
            ))
    return pts


def length(path):
    p = flatten(path)
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(p, p[1:]))


def num(v, places=2):
    s = f"{v:.{places}f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def to_d(path, places=2):
    return "".join(c[0] + " ".join(num(v, places) for v in c[1:]) for c in path)
