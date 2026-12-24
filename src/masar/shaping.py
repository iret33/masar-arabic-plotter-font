"""Arabic shaping and direction, without any dependency.

shape_line() takes one line of text in reading order and returns glyphs in
VISUAL order, left to right, ready to be placed. It covers what this font
covers: contextual forms, lam-alef, harakat, tatweel, ZWJ/ZWNJ, right-to-left
order with left-to-right numbers, and mirrored brackets. tests/ compares it with
HarfBuzz and with a full bidi implementation.
"""

import unicodedata

# character -> glyph family, joining type (D both sides, R right only, U none)
LETTERS = {
    "\u0621": ("hamza", "U"), "\u0622": ("alefmadda", "R"), "\u0623": ("alefhamza", "R"),
    "\u0624": ("wawhamza", "R"), "\u0625": ("alefhamzabelow", "R"), "\u0626": ("yehhamza", "D"),
    "\u0627": ("alef", "R"), "\u0628": ("beh", "D"), "\u0629": ("tehmarbuta", "R"),
    "\u062a": ("teh", "D"), "\u062b": ("theh", "D"), "\u062c": ("jeem", "D"),
    "\u062d": ("hah", "D"), "\u062e": ("khah", "D"), "\u062f": ("dal", "R"),
    "\u0630": ("thal", "R"), "\u0631": ("reh", "R"), "\u0632": ("zain", "R"),
    "\u0633": ("seen", "D"), "\u0634": ("sheen", "D"), "\u0635": ("sad", "D"),
    "\u0636": ("dad", "D"), "\u0637": ("tah", "D"), "\u0638": ("zah", "D"),
    "\u0639": ("ain", "D"), "\u063a": ("ghain", "D"), "\u0641": ("feh", "D"),
    "\u0642": ("qaf", "D"), "\u0643": ("kaf", "D"), "\u0644": ("lam", "D"),
    "\u0645": ("meem", "D"), "\u0646": ("noon", "D"), "\u0647": ("heh", "D"),
    "\u0648": ("waw", "R"), "\u0649": ("alefmaksura", "D"), "\u064a": ("yeh", "D"),
    "\u066e": ("behDotless", "D"), "\u0671": ("alefwasla", "R"),
    # Persian, and the letters Arabic borrows for foreign names
    "\u067e": ("peh", "D"), "\u0686": ("tcheh", "D"), "\u0698": ("jeh", "R"),
    "\u06a4": ("veh", "D"), "\u06a9": ("keheh", "D"), "\u06af": ("gaf", "D"),
    "\u06ba": ("noonghunna", "D"), "\u06cc": ("farsiyeh", "D"),
}
# families that borrow some of their forms from another family
BORROW = {
    ("alefmaksura", "init"): "behDotless.init", ("alefmaksura", "medi"): "behDotless.medi",
    ("noonghunna", "init"): "behDotless.init", ("noonghunna", "medi"): "behDotless.medi",
    ("keheh", "init"): "kaf.init", ("keheh", "medi"): "kaf.medi",
    ("farsiyeh", "isol"): "alefmaksura.isol", ("farsiyeh", "fina"): "alefmaksura.fina",
    ("farsiyeh", "init"): "yeh.init", ("farsiyeh", "medi"): "yeh.medi",
}
LAMALEF = {"\u0627": "lamalef", "\u0622": "lamalefmadda", "\u0623": "lamalefhamza",
           "\u0625": "lamalefhamzabelow", "\u0671": "lamalefwasla"}
MARKS = {
    "\u064b": "fathatan", "\u064c": "dammatan", "\u064d": "kasratan", "\u064e": "fatha",
    "\u064f": "damma", "\u0650": "kasra", "\u0651": "shadda", "\u0652": "sukun",
    "\u0653": "maddah", "\u0654": "hamzaabove", "\u0655": "hamzabelow", "\u0670": "alefabove",
}
OTHERS = {
    " ": "space", "\u00a0": "space", ".": "period", "\u06d4": "hyphen", "\u060c": "comma.ar", "\u061b": "semicolon.ar",
    "\u061f": "question.ar", "!": "exclam", ":": "colon", "\u2026": "ellipsis", "-": "hyphen", "\u2010": "hyphen",
    "\u2013": "endash", "\u2014": "endash", "_": "underscore", ",": "comma", ";": "semicolon", "?": "question",
    "(": "parenleft", ")": "parenright", "[": "bracketleft", "]": "bracketright",
    "\u00ab": "guillemotleft", "\u00bb": "guillemotright", '"': "quotedbl", "'": "quotesingle",
    "/": "slash", "\\": "backslash", "+": "plus", "\u2212": "minus", "\u00d7": "multiply", "=": "equal",
    "*": "asterisk", "\u066d": "asterisk", "%": "percent", "\u066a": "percent.ar",
    "\u066b": "decimal.ar", "\u066c": "thousands.ar",
}
_NAMES = "zero one two three four five six seven eight nine".split()
for _i, _n in enumerate(_NAMES):
    OTHERS[chr(0x30 + _i)] = _n
    OTHERS[chr(0x660 + _i)] = _n + ".ar"
    OTHERS[chr(0x6F0 + _i)] = _n + (".fa" if _i in (4, 5, 6) else ".ar")
MIRROR = {"(": ")", ")": "(", "[": "]", "]": "[", "\u00ab": "\u00bb", "\u00bb": "\u00ab"}

TATWEEL, ZWNJ, ZWJ = "\u0640", "\u200c", "\u200d"
IGNORED = {ZWNJ, ZWJ, "\u200e", "\u200f", "\ufeff", "\u061c"}


class Item:
    """One placed glyph: name, the marks it carries, whether it joins its neighbours."""

    def __init__(self, glyph, marks=(), index=0):
        self.glyph, self.index = glyph, index
        self.marks = list(marks)  # (mark name, component) component 0 or 1 (alef of lam-alef)
        self.joins_right = self.joins_left = False

    def __repr__(self):
        return self.glyph + "".join("+" + m for m, _ in self.marks)


def normalise(text):
    """Compose letter + hamza/madda, and unfold presentation forms."""
    out = []
    for ch in text:
        if 0xFB50 <= ord(ch) <= 0xFDFF or 0xFE70 <= ord(ch) <= 0xFEFE:
            ch = unicodedata.normalize("NFKC", ch)
        out.append(ch)
    return unicodedata.normalize("NFC", "".join(out))


def missing(text):
    """Characters of the text that the font cannot draw."""
    known = LETTERS.keys() | MARKS.keys() | OTHERS.keys() | IGNORED | {TATWEEL, "\n", "\t", "\r"}
    return sorted({c for c in normalise(text) if c not in known})


def form(family, name):
    return BORROW.get((family, name), f"{family}.{name}")


def _joining(ch):
    if ch in LETTERS:
        return LETTERS[ch][1]
    return "C" if ch in (TATWEEL, ZWJ) else "U"


def shape(text):
    """Text in reading order -> Items in reading order."""
    text = normalise(text)
    base = [i for i, c in enumerate(text) if c not in MARKS]
    marks = {i: [] for i in base}
    last = None
    for i, c in enumerate(text):
        if c in MARKS:
            if last is not None:
                marks[last].append(MARKS[c])
        else:
            last = i
    items = []
    k = 0
    while k < len(base):
        i = base[k]
        c = text[i]
        jt = _joining(c)
        before = _joining(text[base[k - 1]]) if k else "U"
        after = _joining(text[base[k + 1]]) if k + 1 < len(base) else "U"
        right = jt in "DRC" and before in "DC"
        left = jt in "DC" and after in "DRC"
        if c in LETTERS:
            nxt = text[base[k + 1]] if k + 1 < len(base) else ""
            if c == "\u0644" and nxt in LAMALEF:
                it = Item(LAMALEF[nxt] + (".fina" if right else ".isol"), index=i)
                it.marks = [(m, 0) for m in _order(marks[i])] + [(m, 1) for m in _order(marks[base[k + 1]])]
                it.joins_right = right
                items.append(it)
                k += 2
                continue
            fam = LETTERS[c][0]
            if fam == "hamza":
                name = "hamza"
            else:
                name = form(fam, {(0, 0): "isol", (0, 1): "init", (1, 1): "medi", (1, 0): "fina"}[(int(right), int(left))])
            it = Item(name, [(m, 0) for m in _order(marks[i])], i)
            it.joins_right, it.joins_left = right, left
            items.append(it)
        elif c == TATWEEL:
            it = Item("tatweel", [(m, 0) for m in _order(marks[i])], i)
            it.joins_right, it.joins_left = right, left
            items.append(it)
        elif c in OTHERS:
            items.append(Item(OTHERS[c], [(m, 0) for m in _order(marks[i])], i))
        k += 1
    return items


def _order(marks):
    """Shadda and hamza sit next to the letter, vowels go outside them."""
    first = {"hamzaabove": 0, "hamzabelow": 0, "maddah": 0, "shadda": 1}
    return sorted(marks, key=lambda m: first.get(m, 2))


# ---------------------------------------------------------------- direction
PAIRS = {"(": ")", "[": "]"}


def levels(text, base="rtl"):
    """Embedding level of each character of one line: even levels read left to
    right, odd ones right to left. This is Unicode's bidi algorithm without the
    explicit embedding characters, which plain labels and verses do not use."""
    home = "R" if base == "rtl" else "L"
    cls = []
    strong = home
    for c in text:
        t = unicodedata.bidirectional(c)
        if t == "NSM":
            t = cls[-1] if cls else home
        elif t in ("AL", "R", "L"):
            strong = t
            t = "L" if t == "L" else "R"
        elif t == "EN" and strong == "AL":
            t = "AN"
        cls.append(t)
    n = len(cls)
    # separators and signs that belong to a number
    for i in range(1, n - 1):
        a, b = cls[i - 1], cls[i + 1]
        if a == b and ((cls[i] == "ES" and a == "EN") or (cls[i] == "CS" and a in ("EN", "AN"))):
            cls[i] = a
    i = 0
    while i < n:
        if cls[i] == "ET":
            j = i
            while j < n and cls[j] == "ET":
                j += 1
            if (i and cls[i - 1] == "EN") or (j < n and cls[j] == "EN"):
                cls[i:j] = ["EN"] * (j - i)
            i = j
        else:
            i += 1
    # numbers inside left-to-right text belong to it
    strong = home
    for i, t in enumerate(cls):
        if t in ("L", "R"):
            strong = t
        elif t == "EN" and strong == "L":
            cls[i] = "L"
    side = {"L": "L", "R": "R", "EN": "R", "AN": "R"}
    # brackets go as a pair
    stack, pairs = [], []
    for i, c in enumerate(text):
        if cls[i] in side:
            continue
        if c in PAIRS:
            stack.append((PAIRS[c], i))
        elif c in PAIRS.values():
            for k in range(len(stack) - 1, -1, -1):
                if stack[k][0] == c:
                    pairs.append((stack[k][1], i))
                    del stack[k:]
                    break
    for a, b in sorted(pairs):
        inside = {side[t] for t in cls[a + 1:b] if t in side}
        if home in inside:
            cls[a] = cls[b] = home
        elif inside:
            before = next((side[t] for t in reversed(cls[:a]) if t in side), home)
            cls[a] = cls[b] = before
    # everything else follows its neighbours when they agree, else the line
    i = 0
    while i < n:
        if cls[i] in side:
            i += 1
            continue
        j = i
        while j < n and cls[j] not in side:
            j += 1
        a = side[cls[i - 1]] if i else home
        b = side[cls[j]] if j < n else home
        cls[i:j] = [a if a == b else home] * (j - i)
        i = j
    table = {"R": 1, "EN": 2, "AN": 2, "L": 2 if home == "R" else 0}
    return [table[t] for t in cls]


def visual_order(lv):
    """Positions 0..n-1 in the order they stand on the page, left to right."""
    order = list(range(len(lv)))
    for level in range(max(lv, default=0), 0, -1):
        i = 0
        while i < len(order):
            j = i
            while j < len(order) and lv[order[j]] >= level:
                j += 1
            order[i:j] = order[i:j][::-1]
            i = max(j, i + 1)
    return order


def shape_line(text):
    """One line in reading order -> Items in visual order, left to right."""
    text = normalise(text).strip(" \t\r\n").replace("\t", " ")
    lv = levels(text)
    items = shape("".join(MIRROR.get(c, c) if lv[i] == 1 else c for i, c in enumerate(text)))
    return [items[i] for i in visual_order([lv[it.index] for it in items])]


# ---------------------------------------------------------------- pre-shaped text
def _presentation():
    """glyph name -> presentation-form character, from Unicode's own tables."""
    table = {}
    kinds = {"<isolated>": "isol", "<initial>": "init", "<medial>": "medi", "<final>": "fina"}
    for cp in list(range(0xFB50, 0xFC00)) + list(range(0xFE70, 0xFEFD)):
        d = unicodedata.decomposition(chr(cp)).split()
        if not d or d[0] not in kinds:
            continue
        s = "".join(chr(int(h, 16)) for h in d[1:])
        if len(s) == 1 and s in LETTERS and s != "\u0621":
            fam = LETTERS[s][0]
            table.setdefault((fam, kinds[d[0]]), chr(cp))
        elif len(s) == 2 and s[0] == "\u0644" and s[1] in LAMALEF:
            table.setdefault((LAMALEF[s[1]], kinds[d[0]]), chr(cp))
    return table


PRESENTATION = _presentation()


def preshaped(text):
    """Text for programs that only place characters left to right, such as
    Inkscape's Hershey Text: presentation forms, already in visual order.
    Harakat are left out, because those programs cannot position them."""
    back = {v: k for k, v in OTHERS.items() if k not in "\u00a0\u2010\u2014\u06d4\u066d" and not "\u06f0" <= k <= "\u06f3" and not "\u06f7" <= k <= "\u06f9"}
    forms = {}
    for (fam, f), ch in PRESENTATION.items():
        forms.setdefault(form(fam, f) if not fam.startswith("lamalef") else f"{fam}.{f}", ch)
    out = []
    for line in text.split("\n"):
        row = ""
        for it in shape_line(line):
            g = it.glyph
            if g in forms:
                row += forms[g]
            elif g in back:
                row += back[g]
            elif g == "hamza":
                row += "\ufe80"
            elif g == "tatweel":
                row += TATWEEL
            elif g.startswith("lamalefwasla"):
                row += "\ufb51" + ("\ufee0" if g.endswith("fina") else "\ufedf")
            elif g.startswith("behDotless"):
                # no presentation form: alef maksura's own code points draw the tooth
                row += {"init": "\ufbe8", "medi": "\ufbe9"}.get(g.split(".")[1], "\u066e")
        out.append(row)
    return "\n".join(out)
