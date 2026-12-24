"""The drawings.

Arabic is written from the right, so letters are drawn here in the same sense:
u = distance LEFT of the glyph's right edge, y = height above the baseline.
glyph() turns that into ordinary x coordinates. Every letter that joins on the
right starts at u=0, y=0; every letter that joins on the left ends at u=adv,
y=0. That is the whole joining contract, and tests/ checks it.

Order of the strokes is the order the pen draws them: the body that carries the
baseline first, then teeth and stems, then dots. Dots are stored as positions,
so their shape (small square, dash) can be chosen when the font is built.
"""

from .geometry import RADIUS, rounded, transform

R = RADIUS
ASC = 740      # alef, lam, tah
TOOTH = 230    # beh, seen, yeh teeth
LOOP = 300     # waw, feh, qaf
DESC = -190    # noon, seen, lam bowls
DEEP = -300    # ain, hah bowls, meem tail
SB = 65        # side bearing where a letter does not join
DOT = 50       # width of a dot
GAP = 112      # distance between the centres of two dots

GLYPHS = {}


class Glyph:
    def __init__(self, name, adv, strokes, dots, top, bottom):
        self.name, self.adv = name, adv
        self.strokes, self.dots = strokes, dots
        self.top, self.bottom = top, bottom  # anchors for harakat, (x, y)


def glyph(name, adv, strokes, dots=(), top=None, bottom=None):
    """strokes: lists of (u, y[, r]); a trailing True closes the stroke."""
    paths = []
    for s in strokes:
        s = list(s)
        closed = s[-1] is True
        if closed:
            s.pop()
        paths.append(rounded([(adv - p[0], *p[1:]) for p in s], closed))
    ys = [p[1] for s in strokes for p in s if p is not True]
    for _, y in dots:
        ys += [y - DOT, y + DOT]
    mid = adv / 2
    tu, ty = top or (mid, None)
    bu, by = bottom or (mid, None)
    GLYPHS[name] = Glyph(
        name, adv, paths, [(adv - u, y) for u, y in dots],
        (adv - tu, max(ys + [TOOTH]) if ty is None else ty),
        (adv - bu, min(ys + [0]) if by is None else by),
    )


def dots(n, u, y, below=False):
    if n == 0:
        return []
    if n == 1:
        return [(u, y)]
    pair = [(u - GAP / 2, y), (u + GAP / 2, y)]
    if n == 2:
        return pair
    return pair + [(u, y - 105 if below else y + 105)]


ABOVE = 130    # from the top of a body to the centre of a dot
BELOW = 125


# ---------------------------------------------------------------- alef
glyph("alef.isol", 130, [[(65, ASC), (65, 0)]])
glyph("alef.fina", 155, [[(0, 0), (90, 0), (90, ASC)]], top=(90, None))

# ---------------------------------------------------------------- beh group
W = 545


def teeth(name, d):
    """Initial and medial tooth, shared by beh, noon and yeh. d: dots at u=0."""
    wide = len(d) > 1
    i, a = (110, 250) if wide else (85, 215)
    m, b = (135, 270) if wide else (115, 230)
    glyph(f"{name}.init", a, [[(i, TOOTH), (i, 0), (a, 0)]], [(u + i, y) for u, y in d], top=(i, None), bottom=(i, None))
    glyph(f"{name}.medi", b, [[(0, 0), (b, 0)], [(m, TOOTH), (m, 0)]], [(u + m, y) for u, y in d])


def beh(name, above=0, below=0):
    y = TOOTH + ABOVE
    def d(u, base=TOOTH):
        return dots(above, u, base + ABOVE) + dots(below, u, -BELOW, True)
    glyph(f"{name}.isol", W + SB, [[(SB, TOOTH), (SB, 0), (W, 0), (W, TOOTH)]], d((W + SB) / 2, 130 if above else TOOTH))
    glyph(f"{name}.fina", W + SB - 30, [[(0, 0), (W - 30, 0), (W - 30, TOOTH)]], d(290, 130))
    teeth(name, dots(above, 0, TOOTH + ABOVE) + dots(below, 0, -BELOW, True))

beh("behDotless")
beh("beh", below=1)
beh("teh", above=2)
beh("theh", above=3)
beh("peh", below=3)

# noon and yeh share beh's teeth
def noon(name, above):
    glyph(f"{name}.isol", 490, [[(SB, TOOTH), (SB, DESC), (425, DESC), (425, 130)]], [(245, 190)] if above else [])
    glyph(f"{name}.fina", 505, [[(0, 0), (90, 0), (90, DESC), (440, DESC), (440, 110)]], [(265, 190)] if above else [])
noon("noon", 1)
noon("noonghunna", 0)
teeth("noon", dots(1, 0, TOOTH + ABOVE))

def yeh(name, below):
    glyph(f"{name}.isol", 545, [[(70, 270), (235, 270), (235, 70), (70, 70), (70, DESC), (480, DESC), (480, 90)]], dots(below, 280, DESC - 120))
    glyph(f"{name}.fina", 565, [[(0, 0), (220, 0), (220, -110), (85, -110), (85, -235), (500, -235), (500, 40)]], dots(below, 300, -235 - 120))
yeh("yeh", 2)
yeh("alefmaksura", 0)
teeth("yeh", dots(2, 0, -BELOW))

# ---------------------------------------------------------------- hah group
def hah(name, above=0, inside=0):
    a = lambda u, y: dots(above, u, y)
    i = lambda u, y: dots(inside, u, y, True)
    glyph(f"{name}.isol", 415, [[(350, 290), (75, 290, 0), (330, 90), (330, DEEP), (75, DEEP)]], a(215, 290 + ABOVE) + i(185, -90))
    glyph(f"{name}.fina", 415, [[(0, 0), (335, 0), (335, DEEP), (90, DEEP)], [(330, 290), (240, 290), (90, 0)]], a(250, 290 + ABOVE) + i(190, -145 if inside == 1 else -100))
    glyph(f"{name}.init", 380, [[(320, 290), (225, 290), (75, 0, 0), (380, 0)]], a(230, 290 + ABOVE) + i(210, -BELOW))
    glyph(f"{name}.medi", 380, [[(0, 0), (380, 0)], [(330, 290), (235, 290), (85, 0)]], a(240, 290 + ABOVE) + i(200, -BELOW))
hah("hah")
hah("jeem", inside=1)
hah("khah", above=1)
hah("tcheh", inside=3)

# ---------------------------------------------------------------- dal, reh, waw
def dal(name, above):
    glyph(f"{name}.isol", 350, [[(190, 350), (75, 270), (75, 0), (285, 0)]], dots(above, 180, 350 + ABOVE))
    glyph(f"{name}.fina", 370, [[(0, 0), (305, 0)], [(210, 350), (95, 270), (95, 0)]], dots(above, 200, 350 + ABOVE))
dal("dal", 0)
dal("thal", 1)

def reh(name, above):
    glyph(f"{name}.isol", 230, [[(85, TOOTH), (85, DESC, 110), (235, DESC)]], dots(above, 100, TOOTH + ABOVE), top=(90, None))
    glyph(f"{name}.fina", 235, [[(0, 0), (90, 0), (90, DESC, 110), (240, DESC)]], dots(above, 110, 185), top=(105, None))
reh("reh", 0)
reh("zain", 1)
reh("jeh", 3)

def waw(name, above):
    glyph(f"{name}.isol", 335, [[(75, 0), (270, 0), (270, LOOP), (75, LOOP), (75, DESC, 110), (260, DESC)]], dots(above, 172, LOOP + ABOVE))
    glyph(f"{name}.fina", 350, [[(0, 0), (285, 0), (285, LOOP), (90, LOOP), (90, DESC, 110), (275, DESC)]], dots(above, 187, LOOP + ABOVE))
waw("waw", 0)

# ---------------------------------------------------------------- seen, sad
def seen(name, above):
    y = TOOTH + ABOVE
    glyph(f"{name}.isol", 700, [[(SB, TOOTH), (SB, 0), (305, 0)], [(185, TOOTH), (185, 0)],
          [(305, TOOTH), (305, DESC), (635, DESC), (635, 130)]], dots(above, 185, y))
    glyph(f"{name}.fina", 715, [[(0, 0), (320, 0)], [(80, TOOTH), (80, 0)], [(200, TOOTH), (200, 0)],
          [(320, TOOTH), (320, DESC), (650, DESC), (650, 130)]], dots(above, 200, y))
    glyph(f"{name}.init", 410, [[(SB, TOOTH), (SB, 0), (410, 0)], [(185, TOOTH), (185, 0)], [(305, TOOTH), (305, 0)]], dots(above, 185, y))
    glyph(f"{name}.medi", 420, [[(0, 0), (420, 0)], [(90, TOOTH), (90, 0)], [(210, TOOTH), (210, 0)], [(330, TOOTH), (330, 0)]], dots(above, 210, y))
seen("seen", 0)
seen("sheen", 3)

def sad(name, above):
    y = 250 + ABOVE
    glyph(f"{name}.isol", 775, [[(330, 0), (330, 250), (70, 250), (70, 0), (420, 0)],
          [(420, 200), (420, DESC), (710, DESC), (710, 130)]], dots(above, 200, y))
    glyph(f"{name}.fina", 785, [[(0, 0), (430, 0)], [(80, 0), (80, 250), (340, 250), (340, 0)],
          [(430, 200), (430, DESC), (720, DESC), (720, 130)]], dots(above, 210, y))
    glyph(f"{name}.init", 520, [[(330, 0), (330, 250), (70, 250), (70, 0), (520, 0)], [(420, 200), (420, 0)]], dots(above, 200, y))
    glyph(f"{name}.medi", 530, [[(0, 0), (530, 0)], [(80, 0), (80, 250), (340, 250), (340, 0)], [(430, 200), (430, 0)]], dots(above, 210, y))
sad("sad", 0)
sad("dad", 1)

def tah(name, above):
    d = lambda k: dots(above, 145 + k, 250 + ABOVE)
    glyph(f"{name}.isol", 465, [[(290, 250), (70, 250), (70, 0), (400, 0)], [(290, ASC), (290, 0)]], d(20))
    glyph(f"{name}.fina", 475, [[(0, 0), (410, 0)], [(80, 0), (80, 250), (300, 250)], [(300, ASC), (300, 0)]], d(30))
    glyph(f"{name}.init", 400, [[(290, 250), (70, 250), (70, 0), (400, 0)], [(290, ASC), (290, 0)]], d(20))
    glyph(f"{name}.medi", 410, [[(0, 0), (410, 0)], [(80, 0), (80, 250), (300, 250)], [(300, ASC), (300, 0)]], d(30))
tah("tah", 0)
tah("zah", 1)

# ---------------------------------------------------------------- ain
def ain(name, above):
    glyph(f"{name}.isol", 410, [[(100, 330), (240, 330), (240, 110)],
          [(75, 110), (335, 110), (335, DEEP), (75, DEEP)]], dots(above, 180, 330 + ABOVE))
    glyph(f"{name}.fina", 410, [[(0, 0), (165, 0, 0), (275, 235, 50), (55, 235, 50), (165, 0, 0), (335, -80), (335, DEEP), (75, DEEP)]], dots(above, 160, 230 + ABOVE))
    glyph(f"{name}.init", 360, [[(60, 0), (360, 0)], [(95, 320), (245, 320), (245, 0)]], dots(above, 170, 320 + ABOVE))
    glyph(f"{name}.medi", 340, [[(0, 0), (340, 0)], [(170, 0), (55, 235, 50), (285, 235, 50), (170, 0)]], dots(above, 170, 230 + ABOVE))
ain("ain", 0)
ain("ghain", 1)

# ---------------------------------------------------------------- feh, qaf
def fehqaf(name, n):
    y = LOOP + ABOVE
    glyph(f"{name}.init", 350, [[(70, 130), (270, 130), (270, 340), (70, 340), (70, 0), (350, 0)]], dots(n, 170, 340 + ABOVE))
    glyph(f"{name}.medi", 350, [[(0, 0), (350, 0)], [(75, 0), (75, LOOP), (275, LOOP), (275, 0)]], dots(n, 175, y))
def feh(name, n):
    fehqaf(name, n)
    glyph(f"{name}.isol", 680, [[(70, 130), (270, 130), (270, 340), (70, 340), (70, 0), (615, 0), (615, 210)]], dots(n, 170, 340 + ABOVE))
    glyph(f"{name}.fina", 680, [[(0, 0), (615, 0), (615, 210)], [(80, 0), (80, LOOP), (280, LOOP), (280, 0)]], dots(n, 180, LOOP + ABOVE))
feh("feh", 1)
feh("veh", 3)
fehqaf("qaf", 2)
glyph("qaf.isol", 530, [[(75, 40), (275, 40), (275, LOOP), (75, LOOP), (75, DESC), (465, DESC), (465, 130)]], dots(2, 175, LOOP + ABOVE))
glyph("qaf.fina", 545, [[(0, 0), (290, 0), (290, LOOP), (90, LOOP), (90, DESC), (480, DESC), (480, 130)]], dots(2, 190, LOOP + ABOVE))

# ---------------------------------------------------------------- kaf, lam
kafmark = lambda u, y: [(u - 50, y + 90, 35), (u + 45, y + 90, 35), (u + 45, y, 35), (u - 45, y, 35), (u - 45, y - 90, 35), (u + 50, y - 90, 35)]
glyph("kaf.isol", 585, [[(SB + 5, ASC), (SB + 5, 0), (520, 0), (520, TOOTH)], kafmark(300, 330)])
glyph("kaf.fina", 600, [[(0, 0), (535, 0), (535, TOOTH)], [(90, ASC), (90, 0)], kafmark(315, 330)])
arm = [(45, 700), (255, 480, 60), (85, 260, 60)]
glyph("kaf.init", 340, [arm + [(85, 0), (340, 0)]])
glyph("kaf.medi", 340, [[(0, 0), (340, 0)], arm + [(85, 0)]])
glyph("keheh.isol", 660, [arm + [(85, 0), (595, 0), (595, TOOTH)]])
glyph("keheh.fina", 660, [[(0, 0), (595, 0), (595, TOOTH)], arm + [(85, 0)]])
bar = [(45, 830), (200, 670)]
glyph("gaf.isol", 660, [arm + [(85, 0), (595, 0), (595, TOOTH)], bar])
glyph("gaf.fina", 660, [[(0, 0), (595, 0), (595, TOOTH)], arm + [(85, 0)], bar])
glyph("gaf.init", 340, [arm + [(85, 0), (340, 0)], bar])
glyph("gaf.medi", 340, [[(0, 0), (340, 0)], arm + [(85, 0)], bar])

glyph("lam.isol", 480, [[(70, ASC), (70, DESC), (415, DESC), (415, 130)]])
glyph("lam.fina", 500, [[(0, 0), (90, 0)], [(90, ASC), (90, DESC), (435, DESC), (435, 130)]])
glyph("lam.init", 190, [[(75, ASC), (75, 0), (190, 0)]])
glyph("lam.medi", 200, [[(0, 0), (200, 0)], [(95, ASC), (95, 0)]])
glyph("lamalef.isol", 430, [[(80, ASC), (80, 390), (350, 0, 50), (80, 0, 50), (350, 390), (350, ASC)]])
glyph("lamalef.fina", 430, [[(0, 0), (350, 0, 50), (85, 390), (85, ASC)], [(350, ASC), (350, 390), (90, 0)]])

# ---------------------------------------------------------------- meem
glyph("meem.isol", 330, [[(260, 0), (70, 0), (70, 220), (260, 220), (260, DEEP)]])
glyph("meem.fina", 340, [[(0, 0), (80, 0, 0), (80, 110), (275, 110), (275, DEEP)], [(80, 0), (80, -110), (275, -110)]])
glyph("meem.init", 330, [[(255, 0), (255, -110), (70, -110), (70, 110), (255, 110), (255, 0, 0), (330, 0)]])
glyph("meem.medi", 340, [[(0, 0), (75, 0, 0), (75, 110), (265, 110), (265, 0, 0), (340, 0)], [(75, 0), (75, -110), (265, -110), (265, 0)]])

# ---------------------------------------------------------------- heh
def heh_end(name, n):
    glyph(f"{name}.isol", 375, [[(190, 0), (310, 0), (310, 200), (190, 320, 40), (70, 200), (70, 0), True]], dots(n, 190, 320 + ABOVE))
    glyph(f"{name}.fina", 370, [[(0, 0), (300, 0), (300, 220), (95, 220)], [(95, 340), (95, 0)]], dots(n, 190, 340 + ABOVE - 20))
heh_end("heh", 0)
heh_end("tehmarbuta", 2)
glyph("heh.init", 430, [[(340, 0), (340, 200), (205, 335, 40), (70, 200), (70, 0), (430, 0)], [(70, 170), (210, 170), (210, 0)]])
glyph("heh.medi", 360, [[(0, 0), (360, 0)], [(80, 0), (80, 180), (280, 180), (280, -180), (80, -180), (80, 0)]])

# ---------------------------------------------------------------- hamza, tatweel
glyph("hamza", 310, [[(95, 300), (225, 300), (225, 110)], [(60, 110), (250, 110)]])
glyph("tatweel", 200, [[(0, 0), (200, 0)]])

# ---------------------------------------------------------------- figures
FIG = 500


def fig(name, strokes, d=(), adv=350):
    glyph(name, adv, strokes, d)


fig("zero.ar", [[(175, 185, 35), (225, 185, 35), (225, 285, 35), (125, 285, 35), (125, 185, 35), True]], adv=350)
fig("one.ar", [[(175, FIG), (175, 0)]])
fig("two.ar", [[(75, FIG), (75, 350), (270, 350)], [(270, FIG), (270, 0)]])
fig("three.ar", [[(65, FIG), (65, 350), (285, 350)], [(175, FIG), (175, 350)], [(285, FIG), (285, 0)]])
fig("four.ar", [[(80, FIG), (265, FIG), (265, 0), (70, 0)], [(115, 260), (265, 260)]])
fig("five.ar", [[(175, 60, 90), (280, 60, 90), (280, 420, 90), (70, 420, 90), (70, 60, 90), True]])
fig("six.ar", [[(275, FIG), (90, FIG), (90, 0)]])
fig("seven.ar", [[(290, FIG), (175, 0, 40), (60, FIG)]])
fig("eight.ar", [[(290, 0), (175, FIG, 40), (60, 0)]])
fig("nine.ar", [[(85, 260), (270, 260), (270, FIG), (85, FIG), (85, 0)]])
fig("four.fa", [[(80, FIG), (265, FIG), (265, 0)], [(80, 320), (265, 320)]])
fig("five.fa", [[(240, 435), (300, 300), (300, 0), (175, 80, 30), (50, 0), (50, 300), (175, FIG, 60), True]])
fig("six.fa", [[(95, FIG), (265, FIG), (265, 290), (85, 290, 20), (250, 0)]])


def ltr(name, adv, strokes, d=()):
    """Same, but drawn left to right: x measured from the left edge."""
    glyph(name, adv, [[p if p is True else (adv - p[0], *p[1:]) for p in s] for s in strokes], [(adv - x, y) for x, y in d])


ltr("zero", 360, [[(180, 0), (290, 0), (290, FIG), (70, FIG), (70, 0), True]])
ltr("one", 360, [[(110, 420), (200, FIG, 30), (200, 0)]])
ltr("two", 360, [[(70, FIG), (290, FIG), (290, 260), (70, 260), (70, 0, 0), (290, 0)]])
ltr("three", 360, [[(70, FIG), (290, FIG), (290, 0), (70, 0)], [(110, 260), (290, 260)]])
ltr("four", 360, [[(80, FIG), (80, 160), (310, 160)], [(240, 330), (240, 0)]])
ltr("five", 360, [[(290, FIG), (70, FIG, 0), (70, 280, 0), (290, 280), (290, 0), (70, 0)]])
ltr("six", 360, [[(280, FIG), (70, FIG), (70, 0), (290, 0), (290, 270), (70, 270)]])
ltr("seven", 360, [[(70, FIG), (290, FIG), (150, 0)]])
ltr("eight", 360, [[(180, 0), (290, 0), (290, FIG), (70, FIG), (70, 0), True], [(70, 260), (290, 260)]])
ltr("nine", 360, [[(290, 230), (70, 230), (70, FIG), (290, FIG), (290, 0), (80, 0)]])

# ---------------------------------------------------------------- punctuation
LOW = DOT / 2
glyph("space", 230, [])
glyph("period", 170, [], [(85, LOW)])
glyph("comma.ar", 200, [[(65, 170), (130, 110, 40), (130, 5, 30), (70, 5)]])
glyph("semicolon.ar", 200, [[(65, 330), (130, 270, 40), (130, 165, 30), (70, 165)]], [(105, LOW)])
glyph("question.ar", 340, [[(70, 390), (70, FIG), (270, FIG), (270, 270), (170, 270), (170, 140)]], [(170, LOW)])
glyph("exclam", 170, [[(85, ASC - 100), (85, 140)]], [(85, LOW)])
glyph("colon", 170, [], [(85, LOW), (85, 250)])
glyph("ellipsis", 410, [], [(85, LOW), (205, LOW), (325, LOW)])
glyph("hyphen", 320, [[(60, 200), (260, 200)]])
glyph("endash", 480, [[(60, 200), (420, 200)]])
glyph("underscore", 400, [[(0, -120), (400, -120)]])
ltr("comma", 170, [[(100, 40, 20), (100, -30, 20), (55, -90)]])
ltr("semicolon", 170, [[(100, 40, 20), (100, -30, 20), (55, -90)]], [(90, 250)])
ltr("question", 340, [[(70, 390), (70, FIG), (270, FIG), (270, 270), (170, 270), (170, 140)]], [(170, LOW)])
ltr("parenleft", 220, [[(165, 700), (70, 600), (70, -20), (165, -120)]])
ltr("parenright", 220, [[(55, 700), (150, 600), (150, -20), (55, -120)]])
ltr("bracketleft", 220, [[(165, 700), (70, 700), (70, -120), (165, -120)]])
ltr("bracketright", 220, [[(55, 700), (150, 700), (150, -120), (55, -120)]])
ltr("guillemotleft", 360, [[(170, 360), (60, 200, 20), (170, 40)], [(300, 360), (190, 200, 20), (300, 40)]])
ltr("guillemotright", 360, [[(60, 360), (170, 200, 20), (60, 40)], [(190, 360), (300, 200, 20), (190, 40)]])
ltr("quotedbl", 230, [[(70, ASC), (70, 580)], [(160, ASC), (160, 580)]])
ltr("quotesingle", 140, [[(70, ASC), (70, 580)]])
ltr("slash", 340, [[(50, -80), (290, ASC)]])
ltr("backslash", 340, [[(50, ASC), (290, -80)]])
ltr("plus", 380, [[(70, 230), (310, 230)], [(190, 350), (190, 110)]])
ltr("minus", 380, [[(70, 230), (310, 230)]])
ltr("multiply", 380, [[(95, 325), (285, 135)], [(285, 325), (95, 135)]])
ltr("equal", 380, [[(70, 290), (310, 290)], [(70, 170), (310, 170)]])
ltr("asterisk", 320, [[(160, 660), (160, 440)], [(65, 605), (255, 495)], [(255, 605), (65, 495)]])
ltr("percent", 480, [[(90, 0), (390, FIG)], [(120, 400, 40), (170, 400, 40), (170, FIG, 40), (70, FIG, 40), (70, 400, 40), True],
                     [(360, 0, 40), (410, 0, 40), (410, 100, 40), (310, 100, 40), (310, 0, 40), True]])
glyph("percent.ar", 480, [[(390, 0), (90, FIG)]], [(355, 420), (125, 80)])
glyph("decimal.ar", 200, [[(60, 130), (130, -60)]])
glyph("thousands.ar", 170, [[(65, 620), (110, 560, 30), (75, 490)]])

# ---------------------------------------------------------------- harakat
# Marks are drawn around x=0. Marks above sit on y=0, marks below hang from it.
CLEAR = 65     # from the letter to its mark, and between stacked marks
MARKS = {}


class Mark:
    def __init__(self, name, strokes, below):
        self.name, self.strokes, self.below = name, strokes, below
        ys = [v for p in strokes for c in p for v in c[2::2]]
        xs = [v for p in strokes for c in p for v in c[1::2]]
        self.height = max(ys) - min(ys)
        self.width = max(xs) - min(xs)


def mark(name, *strokes, below=False):
    out = []
    for s in strokes:
        s = list(s)
        closed = s[-1] is True
        if closed:
            s.pop()
        out.append(rounded(s, closed, 28))
    MARKS[name] = Mark(name, out, below)


def _damma(dx):
    return [(50 + dx, 55), (-30 + dx, 55), (-30 + dx, 145), (50 + dx, 145), (50 + dx, 0, 40), (-45 + dx, 0)]


mark("fatha", [(-75, 0), (75, 45)])
mark("fathatan", [(-75, 0), (75, 45)], [(-75, 75), (75, 120)])
mark("damma", _damma(0))
mark("dammatan", _damma(75), _damma(-75))
mark("sukun", [(0, 0), (45, 0), (45, 90), (-45, 90), (-45, 0), True])
mark("shadda", [(-74, 105), (-74, 0), (74, 0), (74, 105)], [(0, 90), (0, 0)])
mark("alefabove", [(0, 0), (0, 160)])
mark("maddah", [(-120, 5), (-85, 60, 40), (75, 5, 40), (120, 60)])
mark("hamzaabove", [(45, 120), (-40, 120), (-40, 0)], [(70, 0), (-75, 0)])
mark("wasla", [(-25, 0), (75, 0), (75, 90), (-25, 90), (-25, 0, 0), (-95, 0), (-95, 60)])
mark("kasra", [(-75, -45), (75, 0)], below=True)
mark("kasratan", [(-75, -45), (75, 0)], [(-75, -120), (75, -75)], below=True)
mark("hamzabelow", [(45, 0), (-40, 0), (-40, -120)], [(70, -120), (-75, -120)], below=True)


def composite(name, base, mk, height=None):
    """Bake a mark into a letter: alef with hamza, waw with hamza..."""
    g, m = GLYPHS[base], MARKS[mk]
    x, y = g.bottom if m.below else g.top
    if name.startswith("lamalef"):
        x = g.adv - 350
    y += -CLEAR if m.below else CLEAR
    n = Glyph(name, g.adv, g.strokes + [transform(p, e=x, f=y) for p in m.strokes], list(g.dots), g.top, g.bottom)
    if m.below:
        n.bottom = (g.bottom[0], y - m.height)
    else:
        n.top = (g.top[0], y + m.height)
    GLYPHS[name] = n


SHORT = 600    # alef under a hamza or a madda
glyph("aleftall.isol", 215, [[(100, ASC), (100, 0)]])
glyph("aleftall.fina", 210, [[(0, 0), (95, 0), (95, ASC)]], top=(95, None), bottom=(95, None))
glyph("alefshort.isol", 200, [[(100, SHORT), (100, 0)]])
glyph("alefshort.fina", 195, [[(0, 0), (95, 0), (95, SHORT)]], top=(95, None))
for f, src in (("isol", "alefmaksura"), ("fina", "alefmaksura"), ("init", "behDotless"), ("medi", "behDotless")):
    composite(f"yehhamza.{f}", f"{src}.{f}", "hamzaabove")
for f in ("isol", "fina"):
    composite(f"alefhamza.{f}", f"alefshort.{f}", "hamzaabove")
    composite(f"alefmadda.{f}", f"alefshort.{f}", "maddah")
    composite(f"alefwasla.{f}", f"alefshort.{f}", "wasla")
    composite(f"alefhamzabelow.{f}", f"aleftall.{f}", "hamzabelow")
    composite(f"wawhamza.{f}", f"waw.{f}", "hamzaabove")
    composite(f"lamalefhamza.{f}", f"lamalef.{f}", "hamzaabove")
    composite(f"lamalefmadda.{f}", f"lamalef.{f}", "maddah")
    composite(f"lamalefwasla.{f}", f"lamalef.{f}", "wasla")
    composite(f"lamalefhamzabelow.{f}", f"lamalef.{f}", "hamzabelow")

for g in GLYPHS.values():
    # (lam, alef) positions for marks above and below the ligature; None elsewhere
    g.arms = g.feet = None
for n in [n for n in GLYPHS if n.startswith("lamalef")]:
    g = GLYPHS[n]
    lam = (g.adv - (85 if n.endswith("fina") else 80), ASC)
    g.arms = (lam, (g.adv - 350, g.top[1]))
    g.feet = ((g.adv - 80, 0), (g.adv - 350, g.bottom[1]))
del GLYPHS["alefshort.isol"], GLYPHS["alefshort.fina"], GLYPHS["aleftall.isol"], GLYPHS["aleftall.fina"]
