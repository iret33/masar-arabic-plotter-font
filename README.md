# Masar مسار

**An Arabic single-line font for pen plotters.** Semi-square letters with small curves, drawn as the line the pen follows, not as an outline.

[اقرأ هذا الدليل بالعربية](README.ar.md)

![Masar specimen](docs/specimen.png)

- **Real Arabic.** Letters take their isolated, initial, medial and final forms, join exactly on the baseline, and run right to left. Lam-alef, hamza forms, harakat, Arabic-Indic and European digits and Arabic punctuation are included, with the Persian letters پ چ ژ گ ک ی and ڤ.
- **Drawn for a pen.** The body of a word is one stroke wherever its shape allows. The pen then goes back for teeth, stems, dots and harakat, from right to left, the way a hand does. No line is drawn twice.
- **Dots a pen can draw.** They are small squares that fill in at small sizes and stay open at large ones. There is also a version with short dashes.
- **Kashida.** Lines can be justified by stretching the joins between letters.

"Single-line" does not mean one unbroken path per letter. Here is where the pen lands in مشق القلم: one colour per stroke, with a circle where each letter stroke starts.

![Pen path](docs/pen-path.png)

## Use it

### 1. In your browser

Download [`docs/index.html`](docs/index.html) and open it. Type, set the size, download the SVG. It is one file and works offline.

### 2. On the command line

Python 3.9 or later, nothing else to install:

```sh
git clone https://github.com/iret33/masar-arabic-plotter-font
cd masar-arabic-plotter-font
pip install .
masar "الخط العربي" -o out.svg --size 15
```

| Option | What it does |
| --- | --- |
| `--size 15` | height of the letter alef, in mm |
| `--width 160` | wrap to this width, in mm |
| `--align center` | `right` (default), `center`, `left`, `justify` |
| `--kashida` | justify by stretching the joins (with `--width`) |
| `--layers` | letters, dots and harakat on separate layers, for separate pens |
| `--dots dash` | short dashes in place of small squares |
| `--file text.txt` | read the text from a file |

Every path in the SVG is one pen-down, in mm. It goes straight into [vpype](https://github.com/abey79/vpype), Inkscape or your plotter's own software:

```sh
vpype read out.svg linesort write --page-size a4 --center ready.svg
```

### 3. In Inkscape, with Hershey Text

Type normal Arabic with the text tool, then turn it into pen strokes from the menu.

![Typed Arabic before and after Hershey Text Arabic in Inkscape 1.4](docs/inkscape.png)

**Install it once**, on macOS, Windows or Linux:

1. Download [`inkscape/hershey-text-arabic.zip`](inkscape/hershey-text-arabic.zip) and unzip it. On a Mac, Safari may unzip it for you.
2. In Inkscape, open **Preferences** (or **Settings**), then **System**, and press **Open** beside **User extensions**. On a Mac this folder is usually `~/Library/Application Support/org.inkscape.Inkscape/config/inkscape/extensions`.
3. Move the whole `hershey-text-arabic` folder in there, then quit Inkscape and open it again.

**Use it:**

1. Type your Arabic in any font. The right-to-left button in the text toolbar makes the canvas easier to read, but the result is in the right order either way.
2. Select the text, or select nothing to convert all the text in the drawing.
3. Choose **Extensions > Text > Hershey Text Arabic** and press **Apply**.

It keeps harakat, several lines, text size, position, alignment and transforms. Latin words inside the Arabic use Hershey Sans, or whichever font face you choose.

**How it relates to Hershey Text.** Hershey Text draws one glyph per character from left to right, so no font file alone can make it join Arabic. Hershey Text Arabic is a menu entry of its own, right beside it. It runs the Hershey Text that comes with your Inkscape and adds one step of ours: each Arabic word is joined and put in order before Hershey Text places it. The original Hershey Text is not changed.

Text on a path and old flowed text are not supported. For the original Hershey Text there is still a font file, `fonts/Masar-Regular.svg`, which needs text prepared with `masar --preshaped "الخط العربي"` and has no harakat.

### 4. In design software

`fonts/Masar-Regular.otf` installs like any font and shapes Arabic by itself. It holds two versions of each letter: open strokes in its SVG table, and an ordinary outline for the screen.

- **Inkscape** shows it well on the canvas, but *Object to Path* gives outlines (tried in 1.2 and 1.4). Use it to see your layout, then Hershey Text Arabic for the strokes.
- **Adobe Illustrator and InDesign** are reported by [Relief SingleLine](https://github.com/isdat-type/Relief-SingleLine), a Latin font built the same way, to give open paths on *Create Outlines*. We have not tested Masar there.

### 5. In your own code

`fonts/masar.json` has every drawing as M, L and C commands, and [`web/masar.js`](web/masar.js) does the shaping and layout without dependencies:

```js
const masar = createMasar(await (await fetch("masar.json")).json());
const { strokes, width, height } = masar.layout("سلام", { size: 10 });
```

## Size and pen

Keep the alef at least 13 times as tall as your pen is wide, and about 20 times for text with harakat.

| Pen | Smallest alef | With harakat |
| --- | --- | --- |
| 0.2 mm | 2.6 mm | 4 mm |
| 0.3 mm | 4 mm | 6 mm |
| 0.5 mm | 6.5 mm | 10 mm |

## What was tested, and what was not

Tested (`python -m pytest`):

- every join of every letter meets on the baseline, and no segment is drawn twice
- the OpenType font, shaped by HarfBuzz, picks the same letters and puts harakat in the same places as the tool
- line order matches a separate bidi implementation, for text with numbers, dates and brackets
- the JavaScript version gives the same strokes as the Python one
- the Inkscape extension gives those same strokes, at the right place for every alignment, and leaves Latin text exactly as Hershey Text draws it

Also tried in the programs themselves: Hershey Text Arabic in Inkscape 1.2.2 and 1.4.3 on Linux, where the strokes fall inside the same text drawn on the canvas, and the SVG output through vpype 1.15 to SVG and HPGL.

**Not tested yet:** a physical plotter, Inkscape on macOS and Windows, Adobe software, LightBurn, Cricut and Silhouette software. Reports and photos are welcome in the issues.

Known limits:

- There are no Latin letters. The tool names any character it leaves out, and in Inkscape a Hershey font fills in.
- Urdu's extra letters (ٹ ڈ ڑ ے and others) are not drawn yet.
- There is no TrueType "single-line" file. That format closes every contour, so a plotter would draw each stroke twice.

## Earlier work

Masar is not the first Arabic single-line font. In December 2026 we found:

- [Muntadher Font](https://muntadhersaleh.com/en/muntadher-font/) by Muntadher Saleh, a commercial Arabic single-line font dated 2020, which describes itself as the first
- Arabic Tools for AutoCAD by Khalid M. Khalid, whose [manual](https://arabictype.wordpress.com/wp-content/uploads/2010/01/arbtoolsmanual.pdf) lists a single-line Arabic SHX font for the AutoCAD 2000 era
- [qalam](https://github.com/amaanjbutt/qalam), which traces centrelines from outline Arabic fonts for plotting

We did not find another Arabic single-line font under an open licence. If you know one, please open an issue and we will list it. No drawing in Masar was traced or derived from another font.

## Build

The drawings are plain coordinates in [`src/masar/glyphs.py`](src/masar/glyphs.py). Change one, then:

```sh
pip install -r requirements-dev.txt
python build.py
python -m pytest
```

## Licence

The font files and drawings are under the [SIL Open Font License 1.1](OFL.txt), so you can use them freely, also in work you sell. The code is under the [MIT licence](LICENSE-CODE.txt), except the Inkscape extension, which builds on Hershey Text and is under the [GPL, version 2 or later](inkscape/COPYING.txt).
