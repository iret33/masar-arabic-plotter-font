"""Run with:  python -m pytest -q"""

import itertools
import math
import pathlib
import sys
import xml.etree.ElementTree as ET

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from masar import shaping
from masar.__main__ import main
from masar.geometry import flatten, length
from masar.glyphs import GLYPHS, MARKS
from masar.layout import layout, line_strokes
from masar.shaping import LETTERS, missing, preshaped, shape, shape_line

SAMPLES = [
    "بسم الله الرحمن الرحيم", "الخط العربي بقلم الرسم الآلي",
    "نص حكيم له سر قاطع وذو شأن عظيم مكتوب على ثوب أخضر ومغلف بجلد أزرق",
    "أبجد هوز حطي كلمن سعفص قرشت ثخذ ضظغ", "بِسْمِ اللَّهِ الرَّحْمٰنِ الرَّحِيمِ",
    "وَلَقَدْ يَسَّرْنَا الْقُرْآنَ لِلذِّكْرِ فَهَلْ مِن مُّدَّكِرٍ", "إِلَّا لَأَنَّ لِإِيمَانٍ ٱلْقُرْآن لآلئ فلأ بلا بلإ بلآ",
    "پژواک گچ چای ڤيديو فارسی می‌خواهم", "مـــد بـ ـب ـبـ شيء سوء مؤمن بئر قارئ امرؤ",
    "سؤال؟ نعم، (ربما) «لا»؛ انتهى!",
]


def joins(name):
    """(joins on the right, joins on the left), from the form in the name."""
    f = name.split(".")[-1]
    return f in ("medi", "fina") or name == "tatweel", f in ("init", "medi") or name == "tatweel"


def ends(path):
    return path[0][-2:], path[-1][-2:]


@pytest.mark.parametrize("name", [n for n in GLYPHS if not n.startswith("alef.fa")])
def test_joins_meet_exactly_on_the_baseline(name):
    g = GLYPHS[name]
    right, left = joins(name)
    pts = [p for s in g.strokes for p in ends(s)]
    assert ((g.adv, 0) in pts) == right, "right join"
    assert ((0, 0) in pts) == left or name == "underscore", "left join"
    if right:
        # the first stroke carries on from the letter before, so it can be stitched
        assert g.strokes[0][0][1:] == (g.adv, 0)


def segments(path):
    p = flatten(path, 0.2)
    return [(a, b) for a, b in zip(p, p[1:]) if a != b]


def overlap(s, t):
    """Length two segments share, when they lie on the same line."""
    (ax, ay), (bx, by) = s
    d = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / d, (by - ay) / d
    if any(abs((px - ax) * uy - (py - ay) * ux) > 0.5 for px, py in t):
        return 0
    k = sorted((px - ax) * ux + (py - ay) * uy for px, py in t)
    return max(0, min(d, k[1]) - max(0, k[0]))


@pytest.mark.parametrize("name", list(GLYPHS))
def test_nothing_is_drawn_twice(name):
    segs = [s for p in GLYPHS[name].strokes for s in segments(p)]
    for s, t in itertools.combinations(segs, 2):
        assert overlap(s, t) < 6, (s, t)


@pytest.mark.parametrize("text", SAMPLES)
def test_no_line_is_drawn_twice_in_words(text):
    strokes, _ = line_strokes(shape_line(text))
    longs = [s for k in strokes if k.kind == "letter" for s in segments(k.path) if math.dist(*s) > 15]
    for s, t in itertools.combinations(longs, 2):
        assert overlap(s, t) < 8, (text, s, t)


@pytest.mark.parametrize("text", SAMPLES)
def test_stitching_keeps_the_ink_and_saves_pen_lifts(text):
    items = shape_line(text)
    a, wa = line_strokes(items)
    b, wb = line_strokes(items, stitch=False)
    assert wa == wb
    assert sum(length(s.path) for s in a) == pytest.approx(sum(length(s.path) for s in b), rel=1e-6)
    joined = sum(i.joins_left for i in items)
    assert len(b) - len(a) == joined, "every join is one pen lift saved"


def test_every_letter_has_every_form():
    for fam, jt in LETTERS.values():
        if fam == "hamza":
            continue
        for f in {"D": ("isol", "init", "medi", "fina"), "R": ("isol", "fina")}[jt]:
            assert shaping.form(fam, f) in GLYPHS


# ------------------------------------------------------------- against HarfBuzz
hb = pytest.importorskip("uharfbuzz")


@pytest.fixture(scope="module", params=["Regular", "Dash"])
def hbfont(request):
    face = hb.Face(hb.Blob.from_file_path(str(ROOT / "fonts" / f"Masar-{request.param}.otf")))
    return hb.Font(face)


def hb_shape(font, text):
    buf = hb.Buffer()
    buf.add_str(shaping.normalise(text))
    buf.direction, buf.script, buf.language = "rtl", "Arab", "ar"
    hb.shape(font, buf)
    x, out = 0, []
    for i, p in zip(buf.glyph_infos, buf.glyph_positions):
        out.append((font.glyph_to_string(i.codepoint), x + p.x_offset, p.y_offset))
        x += p.x_advance
    return out, x


def words():
    for t in SAMPLES:
        yield from t.split()
    # every letter in every position, alone and between two others
    for c, (fam, _) in LETTERS.items():
        yield from (c, c + "ب", "ب" + c, "ب" + c + "ب", c + c + c, "ل" + c, "بل" + c + "ا")


def test_opentype_font_shapes_like_the_tool(hbfont):
    same = {f"{fam}.{f}": src for (fam, f), src in shaping.BORROW.items()}
    n = 0
    for w in words():
        glyphs, width = hb_shape(hbfont, w)
        glyphs = [g for g in glyphs if g[0] not in ("zwnj", "zwj", "space")]
        theirs = [same.get(g, g) for g, _, _ in glyphs if g not in MARKS]
        items = shape_line(w)
        assert theirs == [i.glyph for i in items], w
        assert abs(width - sum(GLYPHS[i.glyph].adv for i in items)) <= len(items), w
        n += 1
    assert n > 300


def test_opentype_marks_land_where_the_tool_puts_them(hbfont):
    from masar.layout import mark_strokes

    for t in SAMPLES:
        for w in t.split():
            glyphs, _ = hb_shape(hbfont, w)
            # in the font files a mark sits 150 units right of its origin, see build.py
            theirs = sorted((g, x + 150, y) for g, x, y in glyphs if g in MARKS)
            ours, x = [], 0
            for it in shape_line(w):
                k = 0
                paths = mark_strokes(it)
                for name, _ in it.marks:
                    m = MARKS[name]
                    a, b = paths[k][0][1:], m.strokes[0][0][1:]
                    ours.append((name, x + a[0] - b[0], a[1] - b[1]))
                    k += len(m.strokes)
                x += GLYPHS[it.glyph].adv
            assert len(theirs) == len(ours), w
            for (n1, x1, y1), (n2, x2, y2) in zip(theirs, sorted(ours)):
                assert n1 == n2 and abs(x1 - x2) <= 3 and abs(y1 - y2) <= 3, (w, n1, x1, x2, y1, y2)


# ------------------------------------------------------------- direction
@pytest.mark.parametrize("text", SAMPLES + [
    "عام 2026 م", "٢٠٢٦/١٢/٢٤", "في ٢٤/١٢/٢٠٢٦ تم", "السعر 12.50 دينار", "(٦١ هـ)", "من 10 إلى 20", "3+4=7", "50% خصم", "خصم 50%",
    "الآية ١٢٣، ص 45-46", "10:30", "الساعة 10:30 صباحا", "[1] «٢»",
])
def test_order_matches_a_full_bidi_implementation(text):
    get_display = pytest.importorskip("bidi").get_display
    text = "".join(c for c in text if c not in shaping.MARKS and c not in shaping.IGNORED)
    # python-bidi orders the characters but leaves the brackets unmirrored
    visual = "".join(shaping.MIRROR.get(c, c) for c in get_display(text, base_dir="R"))
    lam = [i for i in range(len(visual) - 1) if visual[i + 1] == "ل" and visual[i] in shaping.LAMALEF]
    expect = [visual[i] for i in range(len(visual)) if i - 1 not in lam]
    got = shape_line(text)
    assert len(got) == len(expect)
    table = {v: k for k, v in shaping.OTHERS.items()}
    for it, ch in zip(got, expect):
        if ch in shaping.OTHERS:
            assert it.glyph == shaping.OTHERS[ch], (text, it, ch)
        else:
            assert it.glyph not in table, (text, it, ch)


@pytest.mark.parametrize("base", ["rtl", "ltr"])
@pytest.mark.parametrize("text", [
    "كلمة ABC (DEF) كلمة", "العربية (Arabic) نص", "Arabic العربية text", "نسخة Inkscape 1.4 الجديدة.", "a (ب) c", "[x] نص (y ز) 5% w",
    "3 kg من 12.5 كغ", "مرحبا!", "Hello, عالم!", "(ABC) (د) 10-20 XY", "ABC 123 نص 456", "", "...",
])
def test_mixed_text_matches_a_full_bidi_implementation(text, base):
    get_display = pytest.importorskip("bidi").get_display
    order = shaping.visual_order(shaping.levels(text, base))
    assert "".join(text[i] for i in order) == get_display(text, base_dir=base[0].upper())


# ------------------------------------------------------------- output
def test_page_contains_all_ink():
    for t in SAMPLES:
        for kw in ({}, {"width": 60}, {"width": 70, "align": "justify", "kashida": True}, {"align": "center"}):
            strokes, w, h = layout(t, 8, **kw)
            for s in strokes:
                for x, y in flatten(s.path, 0.05):
                    assert -0.01 <= x <= w + 0.01 and -0.01 <= y <= h + 0.01


def test_kashida_fills_the_line():
    strokes, w, _ = layout("وكل الذي فوق التراب تراب", 8, width=140, align="justify", kashida=True)
    xs = [x for s in strokes for x, _ in flatten(s.path, 0.05)]
    assert w == pytest.approx(140) and max(xs) - min(xs) > 138


def test_size_is_the_height_of_alef():
    _, _, h = layout("ا", 12)
    assert h == pytest.approx(12)


def test_cli(tmp_path, capsys):
    out = tmp_path / "a.svg"
    main(["بِسْمِ اللَّهِ", "-o", str(out), "--layers", "--size", "20"])
    root = ET.parse(out).getroot()
    ns = "{http://www.w3.org/2000/svg}"
    assert root.get("width").endswith("mm")
    assert len(root.findall(ns + "g")) == 3
    assert all(g.get("fill") == "none" for g in root.findall(ns + "g"))
    main(["abc سلام", "-o", str(out)])
    assert "U+0061" in capsys.readouterr().err
    assert missing("سلام") == []


def test_svg_font_covers_preshaped_text():
    font = ET.parse(ROOT / "fonts" / "Masar-Regular.svg").getroot()
    have = [g.get("unicode") for g in font.iter("{http://www.w3.org/2000/svg}glyph")]
    assert len(have) == len(set(have))
    for w in words():
        for ch in preshaped(w):
            assert ch in have, (w, hex(ord(ch)))


def test_javascript_matches_python():
    import json
    import shutil
    import subprocess

    if not shutil.which("node"):
        pytest.skip("node is not installed")
    opts = [{}, {"size": 8, "width": 60}, {"width": 90, "align": "justify", "kashida": True, "dots": "dash"},
            {"align": "center", "stitch": False}, {"width": 75, "align": "justify"}]
    texts = SAMPLES + ["عام 2026 م (٢٤/١٢)", "خصم 50% [1] «٢»", "سطر\n\nثانٍ وثالث", "5+3=8", "", "كلمة ABC (DEF) 12 كلمة «x y» (z) نص"] + sorted(set(words()))
    cases = [(t, o) for t in texts for o in (opts if len(t) > 12 else opts[:1])]
    run = subprocess.run(["node", str(ROOT / "tests" / "dump.js")], input=json.dumps(cases), capture_output=True, text=True, check=True)
    for (t, o), js in zip(cases, json.loads(run.stdout)):
        strokes, w, h = layout(t, **o)
        assert js["width"] == pytest.approx(w, abs=0.01) and js["height"] == pytest.approx(h, abs=0.01), (t, o)
        assert len(js["strokes"]) == len(strokes), (t, o)
        for a, b in zip(js["strokes"], strokes):
            assert a["kind"] == b.kind and [c[0] for c in a["path"]] == [c[0] for c in b.path], (t, o)
            for c, d in zip(a["path"], b.path):
                assert c[1:] == pytest.approx(list(d[1:]), abs=0.01), (t, o)
