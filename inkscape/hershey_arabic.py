#!/usr/bin/env python3
#
# Arabic for Inkscape's Hershey Text, with the Masar single-line font.
# Copyright (C) 2026 The Masar Project Authors
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version. It is distributed WITHOUT ANY WARRANTY.
"""
Hershey Text draws one glyph per character, from left to right. Arabic needs
its letters joined and set from right to left first, and no font file can do
that for a program that works this way.

So this file extends the Hershey Text that comes with Inkscape. It imports that
extension unchanged and steps in at two points:

* after Hershey Text has read a text object, each Arabic word is shaped and
  handed back as if it were one character, with the line in visual order
* when Hershey Text asks for that character's strokes, Masar's are returned

Everything else is Hershey Text's own work: finding the text, its size,
position, alignment and transforms, all Latin fonts, and the drawing. Text
without Arabic comes out exactly as before.
"""

import os
import re
import unicodedata

import hershey  # Inkscape's own extension
import inkex

from masar.geometry import to_d
from masar.glyphs import GLYPHS
from masar.layout import line_strokes
from masar.shaping import LETTERS, MARKS, MIRROR, OTHERS, levels, missing, normalise, shape, visual_order

FACES = {"Masar": "square", "MasarDash": "dash"}
SPACE = "\ue000"  # a space that survives trimming
LATIN = "HersheySans1"  # beside Masar, for the letters it does not have


def is_arabic(ch):
    return ch in LETTERS or ch in MARKS or "\u0600" <= ch <= "\u06ff" or "\ufb50" <= ch <= "\ufdff" or "\ufe70" <= ch <= "\ufefc"


class ArabicHershey(hershey.Hershey):
    def effect(self):
        self.words = {}       # stand-in character -> (path, advance)
        self.lacking = set()  # Arabic characters that Masar cannot draw
        self.flowed = False
        face = self.options.fontface.strip('"')
        self.masar_chosen = face in FACES
        self.dots = FACES.get(face, "square")
        if self.masar_chosen:
            self.options.fontface = LATIN
        super().effect()
        if self.lacking:
            inkex.errormsg("Masar has no drawing for: " + " ".join(sorted(self.lacking)) + "\nThe rest of the text was converted without it.")
        if self.flowed:
            inkex.errormsg("Arabic in old flowed text was left as it was. Choose Text > Convert to Text for it, then try again.")

    def find_font_files(self):
        """Hershey Text looks for its fonts beside the running script, which is
        this one, so point it at its own folder for a moment."""
        here = os.getcwd()
        os.chdir(os.path.dirname(os.path.abspath(hershey.__file__)))
        try:
            super().find_font_files()
        finally:
            os.chdir(here)

    # ------------------------------------------------ between reading and drawing
    def recursively_parse_text(self, node, parent_info):
        whole = isinstance(node, inkex.TextElement)
        if whole:
            self.ours = self.masar_chosen or any(map(is_arabic, "".join(node.itertext())))
        if not self.ours:
            return super().recursively_parse_text(node, parent_info)
        saved, tail = dict(node.attrib), node.tail
        if not whole:
            # Hershey Text reads a span's alignment from the span alone, and takes
            # a restyled word in a later line for a new line: fill in what it needs
            node.style["text-anchor"] = node.specified_style().get("text-anchor", "start")
            if node.get("sodipodi:role") != "line":
                if node.get("y") is None and parent_info["y_pos"] is not None:
                    node.set("y", str(parent_info["y_pos"]))
                # and it trims the text after a span, which would eat the space there
                node.tail = re.sub(r"^\s+|\s+$", SPACE, tail or "")
        super().recursively_parse_text(node, parent_info)
        node.attrib.clear()
        node.attrib.update(saved)
        node.tail = tail
        if whole:
            self.set_arabic("rtl" if node.specified_style().get("direction") == "rtl" else "ltr")

    def recursively_parse_flowroot(self, node_list, parent_info):
        super().recursively_parse_flowroot(node_list, parent_info)
        if any(map(is_arabic, self.text_string)):
            self.flowed = True
            self.text_string = ""

    def set_arabic(self, base):
        """Rewrite the character lists Hershey Text has just filled, line by line."""
        chars = list(self.text_string.replace(SPACE, " "))
        x = [v if v is not None else 0 for v in self.text_x]
        y = [v if v is not None else 0 for v in self.text_y]
        new = {k: [] for k in ("char", "family", "height", "align", "x", "y")}
        i = 0
        while i < len(chars):
            j = i
            while j < len(chars) and (x[j], y[j]) == (x[i], y[i]):
                j += 1
            align = self.text_aligns[j - 1]
            line = [(chars[k], self.text_families[k], self.text_heights[k]) for k in range(i, j)]
            if self.masar_chosen or any(is_arabic(c) for c, _, _ in line):
                line = self.set_line(line, base)
                if base == "rtl":  # start means right there; Hershey Text reads it as left
                    align = {"middle": "middle", "end": "start"}.get(align, "end")
            for ch, family, height in line:
                for key, value in (("char", ch), ("family", family), ("height", height), ("align", align), ("x", x[i]), ("y", y[i])):
                    new[key].append(value)
            i = j
        self.text_string = "".join(new["char"])
        self.text_families, self.text_heights = new["family"], new["height"]
        self.text_aligns, self.text_x, self.text_y = new["align"], new["x"], new["y"]

    def set_line(self, line, base):
        """One line in reading order -> the same line in visual order, with every
        run that Masar draws replaced by stand-in characters, one per word."""
        text, info = "", []
        for ch, family, height in line:
            more = normalise(ch)
            text += more
            info += [(family, height)] * len(more)
        composed = normalise(text)
        if len(composed) != len(text):  # letter + hamza typed as two characters
            k, kept = 0, []
            for ch in composed:
                kept.append(info[k])
                k += 2 if text[k] != ch else 1
            text, info = composed, kept
        self.lacking.update(c for c in missing(text) if is_arabic(c))
        # a line that starts in Arabic reads from the right, also where the text
        # object was never switched to right-to-left; its alignment stays as set
        letter = next((c for c in text if unicodedata.bidirectional(c) in ("L", "R", "AL")), "")
        lv = levels(text, "rtl" if is_arabic(letter or " ") else base)
        shown = [MIRROR.get(c, c) if lv[i] % 2 else c for i, c in enumerate(text)]
        latin = self.latin(text, lv)
        items = shape("".join("\ufffc" if latin[i] else c for i, c in enumerate(shown)))
        parts = [(it.index, it) for it in items]
        parts += [(i, None) for i in range(len(text)) if latin[i]]
        parts.sort(key=lambda p: p[0])
        out, word = [], []

        def flush():
            if word:
                out.append((self.stand_in(word), *info[word[0].index]))
                word.clear()

        for k in visual_order([lv[i] for i, _ in parts]):
            i, item = parts[k]
            if item is None:
                flush()
                out.append((shown[i], *info[i]))
                continue
            if word:
                at_space = "space" in (item.glyph, word[-1].glyph)
                restyled = info[item.index] != info[word[-1].index] and not item.joins_left
                if at_space or restyled:
                    flush()
            word.append(item)
        flush()
        return out

    @staticmethod
    def latin(text, lv):
        """Which characters stay with the Latin font: all that Masar lacks, and
        the numbers, spaces and signs inside Latin text."""
        own = [c not in OTHERS and not is_arabic(c) and c not in "\u200c\u200d\u200e\u200f\u061c" for c in text]
        out = list(own)
        i = 0
        while i < len(text):
            j = i
            while j < len(text) and lv[j] == lv[i]:
                j += 1
            if lv[i] % 2 == 0 and any(own[i:j]):
                out[i:j] = [not is_arabic(c) for c in text[i:j]]
            i = j
        return out

    def stand_in(self, items):
        """A private-use character that stands for these glyphs, side by side."""
        strokes, width = line_strokes(items, self.dots)
        entry = ("".join(to_d(s.path) for s in strokes) or None, width)
        for ch, known in self.words.items():
            if known == entry:
                return ch
        ch = chr(0xF0000 + len(self.words))
        self.words[ch] = entry
        return ch

    def get_font_char(self, fontname, char):
        if char in self.words:
            return (*self.words[char], 0.001)
        return super().get_font_char(fontname, char)


if __name__ == "__main__":
    ArabicHershey().run()
