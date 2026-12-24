"""The Inkscape extension, run the way Inkscape runs it. Needs Inkscape's own
extensions folder; set INKSCAPE_EXTENSIONS if it is not found by itself."""

import os
import pathlib
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from masar.geometry import to_d
from masar.glyphs import GLYPHS
from masar.layout import line_strokes
from masar.shaping import shape_line

HOME = pathlib.Path(os.environ.get("INKSCAPE_EXTENSIONS", "/usr/share/inkscape/extensions"))
pytestmark = pytest.mark.skipif(not (HOME / "hershey.py").exists(), reason="Inkscape is not installed")
NS = {"s": "http://www.w3.org/2000/svg"}


def run(body, *args, script=None):
    doc = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd" '
           f'width="200mm" height="100mm" viewBox="0 0 200 100">{body}</svg>')
    script = script or ROOT / "inkscape" / "hershey_arabic.py"
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(HOME), str(ROOT / "src")]))
    out = subprocess.run([sys.executable, str(script), "--tab=render", *args], input=doc.encode(), capture_output=True,
                         cwd=script.parent, env=env)
    assert out.returncode == 0, out.stderr.decode()
    return ET.fromstring(out.stdout), out.stderr.decode()


def numbers(t):
    return re.findall(r"-?\d+\.?\d*(?:e-?\d+)?", t)


def paths(root):
    """(d, x, y, scale) of every path, with the simple transforms added up."""
    found = []

    def walk(node, x, y):
        t = node.get("transform", "")
        k = 1.0
        if t.startswith("translate"):
            v = [float(n) for n in numbers(t)]
            x, y = x + v[0], y + (v[1] if len(v) > 1 else 0)
        elif t.startswith("matrix"):
            v = [float(n) for n in numbers(t)]
            k, x, y = v[0], x + v[4], y + v[5]
        elif t.startswith("scale"):
            k = float(numbers(t)[0])
        if node.tag.endswith("}path"):
            found.append((node.get("d").replace(" ", "").replace(",", ""), x, y, k))
        for child in node:
            walk(child, x, y)

    walk(root, 0.0, 0.0)
    return found


def text(content, style="", x=190, y=30):
    return f'<text x="{x}" y="{y}" style="font-size:10px;{style}">{content}</text>'


def width(line):
    return sum(GLYPHS[i.glyph].adv for i in shape_line(line)) / 100


@pytest.mark.parametrize("face", ["Masar", "HersheySans1", "EMSTech"])
def test_words_are_masars_and_in_visual_order(face):
    line = "بِسْمِ اللَّهِ ٢٠٢٦"
    root, err = run(text(line, "direction:rtl"), f"--fontface={face}")
    got = paths(root)
    norm = lambda d: re.findall(r"[-\d.]+|[MLC]", d)
    raw = root.findall(".//s:path", NS)
    assert not err and len(raw) == 3
    for el, w in zip(raw, reversed(line.split())):
        ours = norm("".join(to_d(s.path) for s in line_strokes(shape_line(w))[0]))
        theirs = norm(el.get("d"))
        assert [t for t in theirs if t in "MLC"] == [t for t in ours if t in "MLC"]
        assert [float(t) for t in theirs if t not in "MLC"] == pytest.approx([float(t) for t in ours if t not in "MLC"], abs=0.02)
    assert not root.findall(".//s:text", NS)
    assert [g[1] for g in got] == sorted(g[1] for g in got)


@pytest.mark.parametrize("direction, anchor, left", [
    ("rtl", "start", -1), ("rtl", "middle", -0.5), ("rtl", "end", 0), ("ltr", "start", 0), ("ltr", "middle", -0.5), ("ltr", "end", -1),
])
@pytest.mark.parametrize("wrap", [False, True])
def test_alignment(direction, anchor, left, wrap):
    line = "نص للتجربة"
    body = f'<tspan sodipodi:role="line" x="100" y="30">{line}</tspan>' if wrap else line
    root, _ = run(text(body, f"direction:{direction};text-anchor:{anchor}", x=100))
    assert paths(root)[0][1] == pytest.approx(100 + left * width(line), abs=0.02)
    assert paths(root)[0][2] == pytest.approx(30)


def test_restyled_word_stays_in_its_line():
    body = ('<tspan sodipodi:role="line" x="190" y="30">سطر أول</tspan><tspan sodipodi:role="line" x="190" y="50">كلمة '
            '<tspan style="font-size:20px">كبيرة</tspan> هنا</tspan>')
    root, _ = run(text(body, "direction:rtl"))
    got = paths(root)
    assert [round(p[2]) for p in got] == [30, 30, 50, 50, 50]
    assert [round(p[3], 3) for p in got[2:]] == [0.01, 0.02, 0.01]
    assert [g[1] for g in got[2:]] == pytest.approx([190 - v for v in (width("كلمة هنا") + 2 * width("كبيرة") + 2.3, width("كلمة ") + 2.3 + 2 * width("كبيرة"), width("كلمة"))], abs=0.02)


@pytest.mark.parametrize("line", ["رسم 2026 (تجربة).", "[1] خصم 45% على ٣ قطع!"])
def test_order_is_right_even_if_the_text_was_never_set_right_to_left(line):
    a, _ = run(text(line, "direction:rtl", x=100))
    b, _ = run(text(line, "", x=100 - width(line)))
    assert [p[0] for p in paths(a)] == [p[0] for p in paths(b)]
    assert [p[1] for p in paths(a)] == pytest.approx([p[1] for p in paths(b)], abs=0.02)


def test_latin_inside_arabic_uses_the_hershey_font():
    root, err = run(text("نسخة Ink (b) جديدة", "direction:rtl"))
    assert not err and len(paths(root)) == 2 + len("Ink(b)")


def test_text_without_arabic_is_untouched_by_us():
    body = text("Plain text, 12", x=10) + text('<tspan sodipodi:role="line" x="9" y="60">a<tspan style="font-size:8px">b</tspan></tspan>', x=9, y=60)
    ours, _ = run(body, "--fontface=EMSTech")
    theirs, _ = run(body, "--fontface=EMSTech", script=HOME / "hershey.py")
    assert paths(ours) == paths(theirs) and len(paths(ours)) == 14


def test_original_can_be_kept_and_is_unchanged():
    body = text('<tspan sodipodi:role="line" x="190" y="30">سطر <tspan style="font-weight:bold">غامق</tspan></tspan>', "direction:rtl;text-anchor:middle")
    root, _ = run(body, "--preserve=true")
    kept = root.find(".//s:text", NS)
    spans = kept.findall(".//s:tspan", NS)
    assert "".join(kept.itertext()) == "سطر غامق"
    assert spans[0].get("style") is None and spans[1].get("y") is None and spans[1].get("style") == "font-weight:bold"


def test_missing_characters_are_named():
    root, err = run(text("نص ۝ آخر", "direction:rtl"))
    assert "۝" in err and len(paths(root)) == 2


def test_hamza_typed_as_two_characters():
    one, _ = run(text("مؤمن أب", "direction:rtl"))
    two, _ = run(text("مو\u0654من ا\u0654ب", "direction:rtl"))
    assert paths(one) == paths(two)


def test_dash_dots_and_zip():
    a, _ = run(text("بيت", "direction:rtl"), "--fontface=Masar")
    b, _ = run(text("بيت", "direction:rtl"), "--fontface=MasarDash")
    assert paths(a) != paths(b)
    import zipfile
    names = zipfile.ZipFile(ROOT / "inkscape" / "hershey-text-arabic.zip").namelist()
    assert {"hershey-text-arabic/hershey_arabic.inx", "hershey-text-arabic/hershey_arabic.py", "hershey-text-arabic/masar/glyphs.py"} <= set(names)
