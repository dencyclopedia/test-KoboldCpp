# Output formats of the tesseract CLI, with real files and sizes

One synthetic receipt (`corpus/receipt/receipt01_dejavu-mono.png`, 945 x 1222 px, 300 DPI) through every output
format, plus the CLI help texts. Output files only; no timings (development container).

```sh
bash bench/formats/run.sh
```
- Tesseract 5.5.5 (`/opt/tess555/bin/tesseract`; 5.5.4 files kept in `results-5.5.4/`), tessdata (standard) `ced78752`, `-l eng --oem 1 --psm 6`, `OMP_THREAD_LIMIT=1`.
- The format names (`hocr`, `pdf`, ...) are config files in `<tessdata>/configs/`; the script builds a tessdata dir with the
  models plus the `configs/` folder of the 5.5.5 install.
- Results: `results/out/` (every file), `results/sizes.csv`, `results/commands.txt` (commands, stderr, exit codes),
  `results/help-extra.txt`, `help-psm.txt`, `help-oem.txt`, `list-langs.txt`, `print-parameters.txt`, `pdf-inspect.txt`.

## Findings
- Sizes: txt 354 B, tsv 3,471 B, box 5,798 B, PAGE XML 9,036 B, hOCR 10,030 B, ALTO 11,121 B, PDF 47,785 B,
  `-c textonly_pdf=1 pdf` 5,064 B (no image inside: `pdfimages -list` lists none).
- `tesseract in out textonly_pdf` prints `read_params_file: Can't open textonly_pdf`, exits 0 and writes only out.txt.
- With `--tessdata-dir` pointing at a bare tessdata checkout (no `configs/`), `... out hocr` prints
  `read_params_file: Can't open hocr`, exits 0 and writes only out.txt.
- `--print-parameters` lists 634 parameters in 5.5.5 (631 in 5.5.4).

## What changed 5.5.4 -> 5.5.5
- Text, TSV layout, box and hOCR/ALTO structure are the same; word confidences differ slightly (e.g. `Street,` x_wconf 93 -> 92 in hOCR, WC 0.93 -> 0.92 in ALTO),
  and every file carries the new version string. `receipt.txt` is byte-identical (354 B); hOCR 10,030 B, ALTO 11,121 B, TSV 3,471 B and box 5,798 B have the same sizes.
- Bigger: the image PDF 46,422 -> 47,785 B and the text-only PDF 3,701 -> 5,064 B (still no image inside). PAGE XML 9,037 -> 9,036 B.
  The reason for the PDF growth was not investigated.
- Three new parameters in `--print-parameters`: `chop_max_classifications_pass`, `textord_auto_columns`, `lstm_font_attributes` (see `bench/newopts`).
- Error behaviour (`textonly_pdf` as a config file, bare tessdata dir without `configs/`) is identical (`commands.txt` unchanged).
