#!/usr/bin/env python3
"""Synthetic test images for bench/newopts (all labelled synthetic). Written to bench/newopts/images/ (committed, small).

1. Three-column pages (the corpus only has two two-column pages): text from corpus/texts/*.page.txt, 10 pt,
   three columns, 300 DPI. Ground truth = column 1, then column 2, then column 3 (each column read top to bottom).
2. Formatting pages with KNOWN bold / italic / underline: Liberation Serif and Liberation Sans (regular, bold, italic,
   bold-italic TTFs). `mixed`: runs of regular, bold, italic, bold-italic and underlined words in a fixed pattern;
   `allbold`, `allitalic`, `allunderline`: the whole page in one style; `plain`: control with no formatting.
   Each image gets a .words.json: [{"word":..., "style": "regular|bold|italic|bolditalic|underline"}] in reading order
   and a .gt.txt (plain text, words separated by single spaces; line breaks are wrap points and not in the truth).
Usage: python3 bench/newopts/gen_images.py
"""
import json
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "images"
TEXTS = HERE.parents[1] / "corpus" / "texts"
LIB = "/usr/share/fonts/truetype/liberation/"
FONTS = {
    "serif": {s: LIB + f"LiberationSerif-{n}.ttf" for s, n in
              (("regular", "Regular"), ("bold", "Bold"), ("italic", "Italic"), ("bolditalic", "BoldItalic"))},
    "sans": {s: LIB + f"LiberationSans-{n}.ttf" for s, n in
             (("regular", "Regular"), ("bold", "Bold"), ("italic", "Italic"), ("bolditalic", "BoldItalic"))},
}
DPI = 300


def words_of(name, n, skip=0):
    t = (TEXTS / f"{name}.page.txt").read_text(encoding="utf-8")
    w = " ".join(t.split()).split(" ")
    return w[skip:skip + n]


def wrap(words, width_px, measure):
    lines, cur, cw = [], [], 0
    space = measure(" ")
    for w in words:
        ww = measure(w)
        if cur and cw + space + ww > width_px:
            lines.append(cur)
            cur, cw = [], 0
        cur.append(w)
        cw += (space if len(cur) > 1 else 0) + ww
    if cur:
        lines.append(cur)
    return lines


def three_column(name, text_a, text_b, text_c, font_name, font_file, gutter_in=0.4):
    pt = 10
    f = ImageFont.truetype(font_file, round(pt * DPI / 72))
    W, margin, gutter = round(8.5 * DPI), DPI, round(gutter_in * DPI)
    colw = (W - 2 * margin - 2 * gutter) // 3
    cols = []
    for t in (text_a, text_b, text_c):
        cols.append(wrap(t, colw, lambda s: f.getlength(s)))
    lh = round(f.size * 1.3)
    H = 2 * margin // 2 + max(len(c) for c in cols) * lh + margin // 2
    im = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(im)
    for i, lines in enumerate(cols):
        x = margin + i * (colw + gutter)
        for j, ln in enumerate(lines):
            d.text((x, margin // 2 + j * lh), " ".join(ln), font=f, fill=0)
    gt = "\n".join(" ".join(" ".join(l) for l in c) for c in cols) + "\n"
    p = OUT / f"threecolumn_{name}"
    im.save(str(p) + ".png", dpi=(DPI, DPI))
    Path(str(p) + ".gt.txt").write_text(gt, encoding="utf-8")
    return dict(id=p.name, kind="three-column", font=font_name, pt=pt, dpi=DPI, gutter_in=gutter_in, synthetic=True)


def formatted(name, fam, style_for, words):
    """style_for(i) -> 'regular'|'bold'|'italic'|'bolditalic'|'underline'"""
    fnt = {s: ImageFont.truetype(p, round(12 * DPI / 72)) for s, p in FONTS[fam].items()}
    base = fnt["regular"]
    W, margin = round(8.5 * DPI), DPI
    spec = [(w, style_for(i)) for i, w in enumerate(words)]

    def fo(s):
        return fnt["regular" if s == "underline" else s]

    # greedy wrap with per-word font widths
    lines, cur, cw = [], [], 0
    sp = base.getlength(" ")
    for w, s in spec:
        ww = fo(s).getlength(w)
        if cur and cw + sp + ww > W - 2 * margin:
            lines.append(cur)
            cur, cw = [], 0
        cur.append((w, s))
        cw += (sp if len(cur) > 1 else 0) + ww
    lines.append(cur)
    lh = round(base.size * 1.4)
    H = margin // 2 * 2 + len(lines) * lh
    im = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(im)
    for j, ln in enumerate(lines):
        x, y = margin, margin // 2 + j * lh
        for k, (w, s) in enumerate(ln):
            f = fo(s)
            d.text((x, y), w, font=f, fill=0)
            if s == "underline":
                uy = y + round(base.size * 1.02)
                d.line([(x, uy), (x + f.getlength(w), uy)], fill=0, width=max(2, base.size // 14))
            x += f.getlength(w) + sp
    p = OUT / name
    im.save(str(p) + ".png", dpi=(DPI, DPI))
    Path(str(p) + ".gt.txt").write_text(" ".join(w for w, _ in spec) + "\n", encoding="utf-8")
    (OUT / f"{name}.words.json").write_text(json.dumps([{"word": w, "style": s} for w, s in spec], ensure_ascii=False) + "\n", encoding="utf-8")
    return dict(id=name, kind="formatting", font=("Liberation Serif" if fam == "serif" else "Liberation Sans"), pt=12, dpi=DPI,
                synthetic=True, words=len(spec), styles={s: sum(1 for _, x in spec if x == s) for s in
                                                        ("regular", "bold", "italic", "bolditalic", "underline")})


def mixed_pattern(i):
    # period 34: 6 regular, 3 bold, 4 regular, 3 italic, 4 regular, 3 bold-italic, 4 regular, 3 underlined, 4 regular
    seq = ["regular"] * 6 + ["bold"] * 3 + ["regular"] * 4 + ["italic"] * 3 + ["regular"] * 4 + ["bolditalic"] * 3 + \
          ["regular"] * 4 + ["underline"] * 3 + ["regular"] * 4
    return seq[i % len(seq)]


def main():
    OUT.mkdir(exist_ok=True)
    manifest = []
    for nm, (a, b, c), ff, fnm in (
            ("serif", ("austen", "doyle", "carroll"), FONTS["serif"]["regular"], "Liberation Serif"),
            ("sans", ("shelley", "carroll", "austen"), FONTS["sans"]["regular"], "Liberation Sans")):
        manifest.append(three_column(nm, words_of(a, 150), words_of(b, 150, 20), words_of(c, 150, 40), fnm, ff))
    # narrow gutter (0.12 in = 8.6 pt) variants: the hard case for column detection
    manifest.append(three_column("narrow_serif", words_of("doyle", 150), words_of("shelley", 150, 10), words_of("carroll", 150, 30),
                                 "Liberation Serif", FONTS["serif"]["regular"], gutter_in=0.12))
    for fam in ("serif", "sans"):
        manifest.append(formatted(f"fmt_mixed_{fam}", fam, mixed_pattern, words_of("austen", 136, 10)))
        manifest.append(formatted(f"fmt_allbold_{fam}", fam, lambda i: "bold", words_of("doyle", 90, 5)))
        manifest.append(formatted(f"fmt_allitalic_{fam}", fam, lambda i: "italic", words_of("shelley", 90, 5)))
        manifest.append(formatted(f"fmt_allunderline_{fam}", fam, lambda i: "underline", words_of("carroll", 70, 5)))
        manifest.append(formatted(f"fmt_plain_{fam}", fam, lambda i: "regular", words_of("austen", 90, 120)))
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(len(manifest), "images")


if __name__ == "__main__":
    main()
