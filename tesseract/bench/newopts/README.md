# New in Tesseract 5.5.5: `textord_auto_columns` and `lstm_font_attributes`

Both are new parameters in 5.5.5 (they do not exist in 5.5.4: `Warning: The parameter 'textord_auto_columns' was not found.`;
`--print-parameters` shows them with default `0`: "Automatically detect and split multi-column (newspaper) layouts, recognising each column independently
and merging the results in column-major reading order" and "Estimate bold, italic and underlined for the words recognized by LSTM").
Accuracy only, run in the development container (deterministic). Engine: Tesseract 5.5.5, tessdata (standard) eng `ced78752`, `--oem 1`,
`OMP_THREAD_LIMIT=1`; CER/WER from `tools/metrics.py`.

```sh
python3 bench/newopts/gen_images.py   # synthetic images -> bench/newopts/images/ (needs Pillow and fonts-liberation)
python3 bench/newopts/run.py          # -> results/
```
Output formats without config files: `-c tessedit_create_hocr=1 -c tessedit_create_txt=0` (and `tessedit_create_alto=1`) write hOCR / ALTO to stdout.

## Images
- Corpus: `layout/twocolumn01_dejavu-serif`, `layout/twocolumn02_carlito` (two-column pages, ground truth = left column then right column), and 3 clean 300 DPI
  12 pt single-column pages (control).
- **Synthetic** (made for this bench, `gen_images.py`, all `synthetic: true` in `images/manifest.json`): three-column pages (`threecolumn_serif`, `threecolumn_sans`, 0.4 in gutter;
  `threecolumn_narrow_serif`, 0.12 in gutter), Liberation Serif/Sans 10 pt, 300 DPI, text from `corpus/texts/*.page.txt`. Ground truth = column 1, 2, 3.
- **Synthetic formatting pages** with known styles (Liberation Serif and Sans regular/bold/italic/bold-italic TTFs, 12 pt, 300 DPI; underline drawn as a line under the word):
  `fmt_mixed_*` (136 words: 88 regular, 12 bold, 12 italic, 12 bold-italic, 12 underlined, in a fixed pattern), `fmt_allbold_*` (90 words), `fmt_allitalic_*` (90), `fmt_allunderline_*` (70),
  `fmt_plain_*` (90, no formatting). Known style per word: `images/*.words.json`. These are rendered text, not real documents.

## Results

### (a) `-c textord_auto_columns=1` vs default (`results/auto_columns_summary.csv`, `auto_columns_per_image.csv`)
CER at PSM 3 (default page segmentation):

| image | default | auto_columns=1 |
|---|---|---|
| corpus twocolumn01 (DejaVu Serif) | 0.00% | 0.00% |
| corpus twocolumn02 (Carlito) | 0.00% | **0.54%** (WER 1.42%) |
| synthetic 3-column serif | 0.00% | 0.00% |
| synthetic 3-column sans | 0.45% | 0.45% (identical text) |
| synthetic 3-column serif, narrow gutter | 0.04% | 0.04% (identical text) |
| single-column control (3 pages) | 0.00% | 0.00% |

- **Default PSM 3 already reads these two- and three-column pages in column order**, so the option had nothing to fix: identical text on 9 of 10 multi-column images.
- On `twocolumn02_carlito` the option made the result **worse**: two lines were cut short at the column edge (`... fixed in the` -> `... fixed in tt`, `... to him one` -> `... to him or`) and a stray line `e` was added.
- With `--psm 4` and `--psm 6` (single column / single block assumed) the option had **no effect**: CER stays at 63.4% / 70.5% (corpus two-column) and 74.6% (three-column) either way, i.e. it does not rescue
  the modes that merge columns.
- Limit: only 2 corpus two-column pages, 3 synthetic three-column pages, all with clean text and a visible gutter; newspaper pages with irregular blocks, headlines or images were not tested.

### (b) `-c lstm_font_attributes=1` with hOCR / ALTO (`results/font_attributes_*.csv`, raw files in `results/raw/font_attributes/`)
- **The attributes do appear.** hOCR wraps the word text in `<strong>` (bold), `<em>` (italic), `<u>` (underline), nested for bold-italic (`<strong><em>`); ALTO adds `STYLE="bold"`,
  `STYLE="italics"`, `STYLE="underline"` or `STYLE="bold italics"` to the `String` element. With the option off (default), neither format contains any of them (0 styled words on every image).
- Detection on the pages where the OCR text equalled the truth word for word (`results/font_attributes_confusion.csv`, same numbers for hOCR and ALTO; 6 of the 10 pages; the other 4 have a few misread words so positions do not line up):

| known style | words | detected correctly | missed | 
|---|---|---|---|
| regular | 178 | 177 | 1 (reported bold) |
| bold | 102 | 12 | **90** |
| italic | 102 | 102 | 0 |
| bold-italic | 12 | 10 (as bold + italic) | 2 |
| underline | 152 | 144 | 8 |

- **Bold is only detected relative to its surroundings.** In the mixed pages all 12 bold words were found, but on the pages set entirely in bold (90 words, both fonts) **no word** was marked bold: 0 of 90.
  Italic and underline did not have this problem (all-italic pages: 90 of 90 in both fonts; all-underlined: 64 of 70 sans, 68 of 70 serif).
- Mixed pages (sans and serif): 47 of the 48 formatted words per page carry an attribute in the full-page counts (`font_attributes_per_image.csv`).
- Plain control pages: 0 styled words in both fonts (no false positives).
- **Text is unchanged:** the plain-text output with the option on is byte-identical to the output with it off on all 10 formatting pages, so CER/WER are identical (e.g. 0.00% / 0.00% serif mixed; sans pages 0.14-0.74% with and without).
- Underline detection might respond to the drawn line itself (our underlines are crisp lines); real underlines (rules in scanned documents, hyperlinks) were not tested.

### (c) Defaults unchanged (`results/defaults_unchanged.csv`)
Output with no `-c` option vs `-c textord_auto_columns=0 -c lstm_font_attributes=0`: byte-identical for 129 of 129 runs (43 corpus images - 5 layout, 18 clean 300 DPI 12 pt, 16 receipts, 4 sparse - each as txt, hOCR and TSV),
and for txt, hOCR and ALTO on all 10 formatting pages. So adding the parameters did not change default behaviour here (the difference between 5.5.4 and 5.5.5 defaults is a separate result, see `../accuracy/README.md`).

## Limits
- Synthetic pages with Liberation fonts only; the bold/italic/underline estimate was not tested on other fonts, handwriting, scans or non-Latin text.
- One run per image; output is deterministic.
