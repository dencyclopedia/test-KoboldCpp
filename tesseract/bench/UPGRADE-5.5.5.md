# Upgrade to Tesseract 5.5.5: old -> new values for the site

Written 2026-11-28 for mechanical updates of tesseractocr.org. Old = Tesseract 5.5.4 (kept in each `bench/<topic>/results-5.5.4/`), new = Tesseract 5.5.5 (tag `5.5.5`, commit `4292f6890aa86ef64eba32090358f40f69dd6d28`, released **2026-11-26**: annotated tag dated 2026-11-26T18:08+01:00, commit 2026-11-26T18:02+01:00).
Every value comes from a file under `bench/` (the table row names the file). Nothing here is estimated.

## How to read this
- Percentages are mean CER unless stated. Values are rounded half-up from the 5-decimal CSV values (`charts.py` uses Python float formatting, which can differ by 0.01 on exact ties such as 0.145 or 1.525).
- The last column is a plain **string match of the old value in the English page sources** of /home/user/tesseract (index, doc, python, libraries, api, pdf, train, ocr-online, about, install, csharp), as `<page>x<count>`. A short number such as `0.17%` can match an unrelated figure: verify before replacing. `not found` = the value is not quoted on an English page (translations mirror the English pages).
- **Timings come from GitHub Actions runners only.** The 5.5.4 and 5.5.5 runs were on different days and, for some benches, on different runner CPU models (noted per bench). **Do not write "5.5.5 is X% faster" on the site**: there is no same-job 5.5.4 vs 5.5.5 timing in the lab. Quote the 5.5.5 numbers as the current measurement.
- Chart specs in the site repo (`ops/tools/charts/specs/*.json`) select rows with `"run": "554-standard"` from `bench/accuracy/results/summary_dpi.csv` and `bench/psm/results/summary.csv`, `bench/preprocess/results/summary_by_level.csv`, `bench/preprocess/results/confidence_hist.csv`, `bench/bindings/results/bindings.json`, `bench/engines/results/timing/timing-engines.csv`, `bench/train/results/heldout.jsonl` + `learning_curve.csv`, `bench/python-throughput/results/throughput.json`: change `554-standard` to `555-standard`; the other files now hold 5.5.5 values under the same names and columns. Also bump `"version": "5.5.4"`, the "Tesseract 5.5.4" titles/captions, `run_id`s (see below) and dates in those specs and in `tools/images/brand.py`-style captions.
- Version strings: the English pages contain "5.5.4" 58 (home), 27 (doc), 20 (python), 18 (libraries), 6 (api), 14 (pdf), 13 (train), 21 (ocr-online), 11 (about), 32 (install), 1 (csharp) times. Most should become 5.5.5 (the benches ran 5.5.5) except: install/package-manager rows that really installed 5.5.4 (Arch, Fedora, openSUSE, conda: still 5.5.4), the tesserocr wheel (bundles 5.5.4), and the release-history list on /about/ (add `5.5.5 2026-11-26`; "latest" text: 5.5.5 on 2026-11-26).

## Headline: what changed 5.5.4 -> 5.5.5
- Output text differs on 46 of 269 accuracy-corpus images (223 identical); mean CER clean 3.09% -> 3.21% (worse), degraded 2.62% -> 2.55% (better). It is **not a general accuracy upgrade**: neutral from 150 DPI up, worse on very small/low-resolution text (8 pt at 70 DPI 56.51% -> 58.60%), better on heavy noise (sigma 50: 5.14% -> 3.62%) and clearly better on Arabic (2.69% -> 1.21%) and Japanese with tessdata_fast (13.04% -> 3.70%).
- **Worse:** receipts read with the default PSM 3 (price column emitted as a separate block): engines-bench receipts 20.41% -> 22.49%, preprocess raw receipt phone photos 19.71% -> 37.41%, ocr-online native receipt phone photo 20.09% -> 37.18%; Korean +0.2 points, Uzbek 0.80% -> 0.86%; PSM 8 single words 5.24% -> 6.91% (one word); phone-photo level 2 pages 0.82% -> 0.92%.
- **Identical:** training/fine-tuning (every checkpoint), tessdata_best everywhere in bench/models, error messages (all 47 captures but one garbage stdout), output formats (txt, TSV, box, hOCR/ALTO structure), offline/no-network behaviour, Docker image results (they use distro Tesseract).
- New in 5.5.5: parameters `textord_auto_columns`, `lstm_font_attributes`, `chop_max_classifications_pass` (`--print-parameters` 631 -> 634). `bench/newopts`: auto_columns gave no benefit on our pages (one worse), font attributes work for italic/underline/relative bold, bold-only pages not detected.

## Run ids and dates for captions (`run_id`, `date`)
| bench | 5.5.5 run (Actions, ubuntu-24.04) | CPU | 5.5.4 run |
|---|---|---|---|
| accuracy timing | 46110984826 | Intel Xeon 6975P-C | 44258805184 |
| bindings + python-throughput | 46119392458 | Intel Xeon 6975P-C | 44311512745 (AMD EPYC 7763) |
| api | 46116254948 | Intel Xeon 6975P-C | 44309687300 |
| engines | 46115474785 | Intel Xeon 6975P-C | 44257198509 |
| train | 46115476897 | AMD EPYC 7763 | 44264145436 (EPYC 9V74 per meta) |
| pdf-extra (errors, breakdown) | 46116257321 | AMD EPYC 9V45 | 44303395469 (EPYC 7763) |
| pdf (methods, dpi, optimize) | 46111409994 (see pdf section; done) | | 44258321538 |
| deterministic benches | `local-2026-11-28` (development container, accuracy only) | Intel Xeon @ 2.30GHz | `local-2026-11-18` |

## Deterministic benches (re-run in the container, 2026-11-28)
Unchanged cells are omitted except the accuracy DPI table. `results-5.5.4/` has the old files.

#### accuracy

| item | 5.5.4 | 5.5.5 | cited on site pages (string match of the old value in English pages) |
|---|---|---|---|
| summary_dpi.csv 12 pt 70 DPI mean CER (run 554-standard -> 555-standard) | 1.53% | 1.57% | not found |
| summary_dpi.csv 12 pt 100 DPI mean CER (run 554-standard -> 555-standard) | 0.19% | 0.19% |  |
| summary_dpi.csv 12 pt 150 DPI mean CER (run 554-standard -> 555-standard) | 0.09% | 0.08% | homex9, docx3, pythonx6, ocr-onlinex5 |
| summary_dpi.csv 12 pt 200 DPI mean CER (run 554-standard -> 555-standard) | 0.08% | 0.08% |  |
| summary_dpi.csv 12 pt 300 DPI mean CER (run 554-standard -> 555-standard) | 0.07% | 0.07% |  |
| summary_dpi.csv 12 pt 400 DPI mean CER (run 554-standard -> 555-standard) | 0.07% | 0.07% |  |
| summary_dpi.csv 12 pt 600 DPI mean CER (run 554-standard -> 555-standard) | 0.14% | 0.15% | homex6 |
| summary_dpi.csv 8 pt 70 DPI mean CER (run 554-standard -> 555-standard) | 56.51% | 58.60% | homex6 |
| summary_dpi.csv 8 pt 100 DPI mean CER (run 554-standard -> 555-standard) | 3.87% | 4.04% | homex4 |
| summary_dpi.csv 8 pt 150 DPI mean CER (run 554-standard -> 555-standard) | 0.11% | 0.10% | homex4, trainx1 |
| summary_dpi.csv 8 pt 200 DPI mean CER (run 554-standard -> 555-standard) | 0.05% | 0.05% |  |
| summary_dpi.csv 8 pt 300 DPI mean CER (run 554-standard -> 555-standard) | 0.03% | 0.03% |  |
| summary_dpi.csv 8 pt 400 DPI mean CER (run 554-standard -> 555-standard) | 0.04% | 0.04% |  |
| summary_dpi.csv 8 pt 600 DPI mean CER (run 554-standard -> 555-standard) | 0.04% | 0.04% |  |
| summary_degradation.csv level noise50 mean CER | 5.14% | 3.62% | homex1 |
| summary_degradation.csv level phone2 mean CER | 0.82% | 0.92% | homex1 |
| summary_runs.csv clean mean CER (5.5.4 -> 5.5.5; 5.3.4 standard 3.09%, 5.3.4 apt 2.06% unchanged) | 3.09% | 3.21% | homex2 |
| summary_runs.csv degraded mean CER (5.5.4 -> 5.5.5; 5.3.4 standard 2.62%, 5.3.4 apt 2.67% unchanged) | 2.62% | 2.55% | homex2 |
| summary_dpi_font.csv 8 pt 70 DPI Carlito | 83.39% | 83.37% | not found |
| summary_dpi_font.csv 8 pt 70 DPI DejaVu Serif | 49.39% | 51.10% | not found |
| summary_dpi_font.csv 8 pt 70 DPI DejaVu Sans Mono | 36.74% | 41.33% | not found |
| version_identical_output.csv: 5.5.5 vs 5.5.4, tessdata standard eng | (5.5.4 vs 5.3.4: 204 identical, 65 different) | 223 identical, 46 different of 269 |  |
| version_identical_output.csv: 5.5.5 vs 5.3.4, tessdata standard eng | (5.5.4 vs 5.3.4: 204 identical, 65 different) | 207 identical, 62 different of 269 |  |
| version_identical_output.csv: 5.5.4 vs 5.3.4, tessdata standard eng | (5.5.4 vs 5.3.4: 204 identical, 65 different) | 204 identical, 65 different of 269 |  |

#### psm

| item | 5.5.4 | 5.5.5 | cited on site pages (string match of the old value in English pages) |
|---|---|---|---|
| summary.csv PSM 1 / receipt mean CER | 8.83% | 8.87% | homex2, docx8, pythonx6 |
| summary.csv PSM 1 / sparse mean CER | 20.62% | 20.58% | homex1, docx3, pythonx2 |
| summary.csv PSM 3 / receipt mean CER | 8.83% | 8.87% | homex2, docx8, pythonx6 |
| summary.csv PSM 3 / sparse mean CER | 20.62% | 20.58% | homex1, docx3, pythonx2 |
| summary.csv PSM 4 / receipt mean CER | 0.24% | 0.35% | docx6, pythonx1, trainx3 |
| summary.csv PSM 4 / sparse mean CER | 6.05% | 6.01% | docx2, pythonx1 |
| summary.csv PSM 5 / line mean CER | 165.61% | 165.42% | docx1 |
| summary.csv PSM 5 / page mean CER | 81.82% | 81.15% | docx1 |
| summary.csv PSM 5 / receipt mean CER | 126.19% | 127.36% | docx1 |
| summary.csv PSM 5 / sparse mean CER | 91.33% | 92.66% | docx1 |
| summary.csv PSM 5 / word mean CER | 210.47% | 208.25% | docx1 |
| summary.csv PSM 6 / receipt mean CER | 0.19% | 0.24% | homex7, docx7, pythonx6 |
| summary.csv PSM 6 / sparse mean CER | 4.96% | 4.95% | homex1, docx2, pythonx2 |
| summary.csv PSM 7 / sparse mean CER | 95.44% | 95.52% | docx1, pythonx1 |
| summary.csv PSM 8 / page mean CER | 99.94% | 99.97% | docx2, pythonx2 |
| summary.csv PSM 8 / receipt mean CER | 99.63% | 99.66% | docx2, pythonx2 |
| summary.csv PSM 8 / sparse mean CER | 99.62% | 99.30% | docx2, pythonx2 |
| summary.csv PSM 8 / word mean CER | 5.24% | 6.91% | docx2, pythonx2 |
| summary.csv PSM 9 / line mean CER | 23.22% | 23.44% | docx1 |
| summary.csv PSM 9 / receipt mean CER | 98.68% | 98.73% | docx1 |
| summary.csv PSM 10 / page mean CER | 99.92% | 99.95% | docx1 |
| summary.csv PSM 10 / receipt mean CER | 99.81% | 99.89% | docx1 |
| summary.csv PSM 11 / receipt mean CER | 5.33% | 5.38% | docx4, pythonx1 |
| summary.csv PSM 11 / sparse mean CER | 8.53% | 8.49% | docx3, pythonx1 |
| summary.csv PSM 12 / receipt mean CER | 6.53% | 6.58% | docx4 |
| summary.csv PSM 12 / sparse mean CER | 8.53% | 8.49% | docx3, pythonx1 |
| summary.csv PSM 13 / page mean CER | 99.94% | 99.97% | docx2, pythonx2 |
| summary.csv PSM 13 / receipt mean CER | 99.63% | 99.66% | docx2, pythonx2 |
| summary.csv PSM 13 / sparse mean CER | 99.62% | 99.30% | docx2, pythonx2 |
| summary.csv PSM 13 / word mean CER | 5.24% | 6.91% | docx2, pythonx2 |

#### models

| item | 5.5.4 | 5.5.5 | cited on site pages (string match of the old value in English pages) |
|---|---|---|---|
| summary.csv model=fast oem=1 eng-receipt mean CER | 17.78% | 17.76% | homex1 |
| summary.csv model=fast oem=1 lang:ara mean CER | 2.57% | 1.21% | homex2, docx1 |
| summary.csv model=standard oem=1 eng-receipt mean CER | 18.28% | 18.27% | homex1 |
| summary.csv model=standard oem=1 lang:ara mean CER | 2.69% | 1.21% | homex2, docx1 |
| summary.csv model=standard oem=2 eng-degraded mean CER | 3.14% | 3.15% | homex1, docx3 |
| summary.csv model=standard oem=2 eng-receipt mean CER | 18.30% | 18.31% | not found |
| summary.csv model=standard oem=2 lang:fra mean CER | 0.39% | 0.32% | homex3, pythonx1, ocr-onlinex1 |
| summary.csv model=standard oem=3 eng-degraded mean CER | 3.14% | 3.15% | homex1, docx3 |
| summary.csv model=standard oem=3 eng-receipt mean CER | 18.30% | 18.31% | not found |
| summary.csv model=standard oem=3 lang:ara mean CER | 2.69% | 1.21% | homex2, docx1 |
| summary.csv model=standard oem=3 lang:fra mean CER | 0.39% | 0.32% | homex3, pythonx1, ocr-onlinex1 |

#### languages

| item | 5.5.4 | 5.5.5 | cited on site pages (string match of the old value in English pages) |
|---|---|---|---|
| summary.csv ara fast CER | 2.57% | 1.21% | homex2, docx1 |
| summary.csv ara fast CER no-space | 2.75% | 1.30% | not found |
| summary.csv ara standard CER | 2.69% | 1.21% | homex2, docx1 |
| summary.csv ara standard CER no-space | 2.90% | 1.30% | not found |
| summary.csv ara standard+pis1 CER | 4.13% | 2.71% | not found |
| summary.csv ara standard+pis1 CER no-space | 2.90% | 1.30% | not found |
| summary.csv jpn fast CER | 13.04% | 3.70% | homex2, docx1 |
| summary.csv jpn fast CER no-space | 11.99% | 2.16% | not found |
| summary.csv kor fast CER | 13.04% | 13.21% | homex2, docx1 |
| summary.csv kor standard CER | 53.01% | 53.15% | homex1, docx1 |
| summary.csv kor standard CER no-space | 26.80% | 27.03% | not found |
| summary.csv kor standard+pis1 CER | 25.65% | 25.83% | not found |
| summary.csv kor standard+pis1 CER no-space | 26.80% | 27.03% | not found |
| summary.csv uzb fast CER | 0.80% | 0.86% | homex2 |
| summary.csv uzb fast CER no-space | 0.91% | 0.98% | not found |
| summary.csv uzb standard CER | 0.80% | 0.86% | homex2 |
| summary.csv uzb standard CER no-space | 0.91% | 0.98% | not found |
| summary.csv uzb standard+pis1 CER | 0.80% | 0.86% | homex2 |
| summary.csv uzb standard+pis1 CER no-space | 0.91% | 0.98% | not found |

#### preprocess

| item | 5.5.4 | 5.5.5 | cited on site pages (string match of the old value in English pages) |
|---|---|---|---|
| summary_by_level.csv blur3 / sauvola mean CER | 5.45% | 0.26% | not found |
| summary_by_level.csv contrast2 / sauvola mean CER | 107.99% | 105.98% | pythonx4 |
| summary_by_level.csv light75 / denoise+otsu mean CER | 23.88% | 24.01% | not found |
| summary_by_level.csv light75 / full mean CER | 23.88% | 24.01% | not found |
| summary_by_level.csv light75 / upscale2x mean CER | 60.07% | 59.94% | pythonx1 |
| summary_by_level.csv noise30 / adaptive mean CER | 95.94% | 95.78% | homex1, pythonx5 |
| summary_by_level.csv noise30 / sauvola mean CER | 23.45% | 23.79% | not found |
| summary_by_level.csv noise50 / denoise mean CER | 1.52% | 1.09% | homex4, pythonx1, ocr-onlinex3 |
| summary_by_level.csv noise50 / denoise+otsu mean CER | 0.97% | 0.88% | not found |
| summary_by_level.csv noise50 / deskew mean CER | 5.56% | 3.94% | homex2, pythonx4 |
| summary_by_level.csv noise50 / full mean CER | 0.97% | 0.88% | not found |
| summary_by_level.csv noise50 / gray mean CER | 5.56% | 3.94% | homex2, pythonx4 |
| summary_by_level.csv noise50 / raw mean CER | 5.56% | 3.94% | homex2, pythonx4 |
| summary_by_level.csv noise50 / upscale2x mean CER | 10.50% | 8.54% | not found |
| summary_by_level.csv noise50 / upscale2x+otsu mean CER | 9.33% | 9.97% | pythonx1 |
| summary_by_level.csv phone2 / adaptive mean CER | 14.42% | 15.67% | not found |
| summary_by_level.csv phone2 / deskew mean CER | 0.82% | 0.92% | homex1 |
| summary_by_level.csv phone2 / gray mean CER | 0.82% | 0.92% | homex1 |
| summary_by_level.csv phone2 / raw mean CER | 0.82% | 0.92% | homex1 |
| summary_by_level.csv phone2 / upscale2x mean CER | 2.47% | 2.56% | not found |
| summary_by_level.csv phone2 / upscale2x+otsu mean CER | 2.70% | 2.53% | not found |
| summary_by_level.csv skew3 / denoise+otsu mean CER | 0.51% | 0.43% | homex1 |
| summary_by_level.csv skew3 / upscale2x mean CER | 1.27% | 1.08% | not found |
| summary_by_level.csv skew3 / upscale2x+otsu mean CER | 1.17% | 1.25% | not found |
| summary_by_level.csv skew5 / adaptive mean CER | 1.33% | 1.19% | docx1 |
| summary_by_level.csv skew5 / denoise mean CER | 1.01% | 1.10% | not found |
| summary_by_level.csv skew5 / denoise+otsu mean CER | 1.28% | 1.37% | not found |
| summary.csv blur / sauvola mean CER | 1.89% | 0.16% | not found |
| summary.csv contrast / sauvola mean CER | 54.08% | 53.07% | not found |
| summary.csv light / denoise+otsu mean CER | 12.03% | 12.09% | not found |
| summary.csv light / full mean CER | 12.03% | 12.09% | not found |
| summary.csv light / upscale2x mean CER | 30.10% | 30.03% | not found |
| summary.csv noise / adaptive mean CER | 97.51% | 97.46% | not found |
| summary.csv noise / denoise mean CER | 0.61% | 0.48% | not found |
| summary.csv noise / deskew mean CER | 1.97% | 1.44% | homex1 |
| summary.csv noise / gray mean CER | 1.97% | 1.43% | homex1 |
| summary.csv noise / raw mean CER | 1.97% | 1.43% | homex1 |
| summary.csv noise / sauvola mean CER | 41.20% | 41.29% | not found |
| summary.csv noise / upscale2x mean CER | 3.59% | 2.94% | not found |
| summary.csv noise / upscale2x+otsu mean CER | 3.21% | 3.43% | not found |
| summary.csv phone / adaptive mean CER | 7.23% | 7.86% | not found |
| summary.csv phone / upscale2x+otsu mean CER | 1.40% | 1.31% | not found |
| summary.csv receipt-faded_thermal / adaptive mean CER | 95.39% | 95.19% | pythonx1 |
| summary.csv receipt-faded_thermal / denoise mean CER | 11.49% | 9.35% | not found |
| summary.csv receipt-faded_thermal / denoise+otsu mean CER | 8.49% | 8.44% | pythonx1 |
| summary.csv receipt-faded_thermal / deskew mean CER | 26.66% | 25.55% | not found |
| summary.csv receipt-faded_thermal / deskew+otsu mean CER | 25.48% | 25.64% | not found |
| summary.csv receipt-faded_thermal / full mean CER | 8.49% | 8.44% | pythonx1 |
| summary.csv receipt-faded_thermal / gray mean CER | 26.11% | 25.59% | pythonx1 |
| summary.csv receipt-faded_thermal / median3 mean CER | 11.48% | 8.44% | not found |
| summary.csv receipt-faded_thermal / raw mean CER | 26.11% | 25.59% | pythonx1 |
| summary.csv receipt-faded_thermal / sauvola mean CER | 1.87% | 1.93% | pythonx1 |
| summary.csv receipt-faded_thermal / upscale2x mean CER | 26.81% | 25.90% | not found |
| summary.csv receipt-faded_thermal / upscale2x+otsu mean CER | 25.24% | 25.29% | not found |
| summary.csv receipt-phone_photo / adaptive mean CER | 10.53% | 9.54% | not found |
| summary.csv receipt-phone_photo / denoise mean CER | 19.35% | 37.16% | not found |
| summary.csv receipt-phone_photo / denoise+otsu mean CER | 19.85% | 37.07% | not found |
| summary.csv receipt-phone_photo / deskew mean CER | 19.71% | 37.41% | pythonx1 |
| summary.csv receipt-phone_photo / deskew+otsu mean CER | 19.84% | 37.52% | not found |
| summary.csv receipt-phone_photo / full mean CER | 19.85% | 37.07% | not found |
| summary.csv receipt-phone_photo / gray mean CER | 19.71% | 37.41% | pythonx1 |
| summary.csv receipt-phone_photo / median3 mean CER | 19.60% | 37.29% | not found |
| summary.csv receipt-phone_photo / otsu mean CER | 19.84% | 37.52% | not found |
| summary.csv receipt-phone_photo / raw mean CER | 19.71% | 37.41% | pythonx1 |
| summary.csv receipt-phone_photo / sauvola mean CER | 4.32% | 4.45% | pythonx1 |
| summary.csv receipt-phone_photo / upscale2x mean CER | 19.34% | 36.90% | not found |
| summary.csv receipt-phone_photo / upscale2x+otsu mean CER | 19.71% | 37.52% | pythonx1 |
| summary.csv skew / adaptive mean CER | 0.73% | 0.67% | trainx1 |
| summary.csv skew / upscale2x mean CER | 1.16% | 1.10% | not found |
| confidence_thresholds.csv conf>=0: correct words kept | 100.00% | 100.00% |  |
| confidence_thresholds.csv conf>=0: wrong words removed | 0.00% | 0.00% |  |
| confidence_thresholds.csv conf>=0: kept words that are correct | 95.85% | 95.65% | pythonx1 |
| confidence_thresholds.csv conf>=50: correct words kept | 99.50% | 99.51% | pythonx1 |
| confidence_thresholds.csv conf>=50: wrong words removed | 44.14% | 44.58% | not found |
| confidence_thresholds.csv conf>=50: kept words that are correct | 97.63% | 97.53% | pythonx1 |
| confidence_thresholds.csv conf>=60: correct words kept | 99.11% | 99.17% | pythonx1 |
| confidence_thresholds.csv conf>=60: wrong words removed | 54.42% | 54.41% | not found |
| confidence_thresholds.csv conf>=60: kept words that are correct | 98.05% | 97.95% | pythonx1 |
| confidence_thresholds.csv conf>=70: correct words kept | 98.50% | 98.57% | pythonx1 |
| confidence_thresholds.csv conf>=70: wrong words removed | 63.83% | 64.59% | not found |
| confidence_thresholds.csv conf>=70: kept words that are correct | 98.44% | 98.39% | pythonx1 |
| confidence_thresholds.csv conf>=80: correct words kept | 97.41% | 97.47% | pythonx1 |
| confidence_thresholds.csv conf>=80: wrong words removed | 74.80% | 74.91% | not found |
| confidence_thresholds.csv conf>=80: kept words that are correct | 98.89% | 98.84% | pythonx1 |
| confidence_thresholds.csv conf>=90: correct words kept | 94.24% | 94.38% | pythonx1 |
| confidence_thresholds.csv conf>=90: wrong words removed | 85.32% | 84.88% | not found |
| confidence_thresholds.csv conf>=90: kept words that are correct | 99.33% | 99.28% | pythonx1 |
| confidence_thresholds.csv conf>=95: correct words kept | 83.90% | 84.02% | pythonx1 |
| confidence_thresholds.csv conf>=95: wrong words removed | 92.08% | 91.58% | not found |
| confidence_thresholds.csv conf>=95: kept words that are correct | 99.59% | 99.55% | pythonx1 |
| confidence words total / correct / incorrect | 52,063 / 49,904 / 2,159 | 52,107 / 49,839 / 2,268 | not found |

#### formats

| item | 5.5.4 | 5.5.5 | cited on site pages (string match of the old value in English pages) |
|---|---|---|---|
| sizes.csv receipt-all.pdf (bytes) | 46422 | 47785 | not found |
| sizes.csv receipt-page.page.xml (bytes) | 9037 | 9036 | not found |
| sizes.csv receipt-pdf.pdf (bytes) | 46422 | 47785 | not found |
| sizes.csv receipt-textonly.pdf (bytes) | 3701 | 5064 | not found |
| print-parameters.txt parameter count | 631 | 634 | docx1 |

#### ocr-online

| item | 5.5.4 | 5.5.5 | cited on site pages (string match of the old value in English pages) |
|---|---|---|---|
| comparison.csv receipt-faded native_standard_cer | 1.63% | 0.27% | ocr-onlinex1 |
| comparison.csv receipt-phone native_standard_cer | 20.09% | 37.18% | ocr-onlinex5 |
| comparison.csv receipt-phone native_best_cer | 19.86% | 37.18% | not found |
| comparison.csv phone-sim-strong native_standard_cer | 0.39% | 0.77% | homex3, pythonx1, ocr-onlinex1 |
| comparison.csv skew-5deg native_standard_cer | 0.85% | 1.01% | not found |
| comparison.csv sideways-90 native_standard_cer | 84.93% | 84.40% | ocr-onlinex5 |
| comparison.csv non-latin-ara native_standard_cer | 2.13% | 1.88% | not found |

#### about

| item | 5.5.4 | 5.5.5 | cited on site pages (string match of the old value in English pages) |
|---|---|---|---|
| tags.tsv latest tag | 5.5.4 = 2026-10-28 | 5.5.5 = 2026-11-26 (annotated tag, commit 4292f689) | not found |

#### errors

| item | 5.5.4 | 5.5.5 | cited on site pages (string match of the old value in English pages) |
|---|---|---|---|
| errors.json / captures | engine-version.txt `tesseract 5.5.4`; empty-page-psm7 stdout `Oe` | `tesseract 5.5.5`; `Oo` (all other captures identical) | not found |

## Timing / throughput benches (GitHub Actions)

#### accuracy timing (Actions)

| item | 5.5.4 | 5.5.5 | cited on site pages (string match of the old value) |
|---|---|---|---|
| timing-dpi.csv 70 DPI s/page (mean of 3 per-page medians) | 0.47 | 0.41 | homex7, docx1, apix1 |
| timing-dpi.csv 100 DPI s/page (mean of 3 per-page medians) | 0.55 | 0.47 | homex1, apix1 |
| timing-dpi.csv 150 DPI s/page (mean of 3 per-page medians) | 0.77 | 0.66 | homex1 |
| timing-dpi.csv 200 DPI s/page (mean of 3 per-page medians) | 0.84 | 0.72 | homex1, pdfx1, ocr-onlinex1 |
| timing-dpi.csv 300 DPI s/page (mean of 3 per-page medians) | 0.98 | 0.85 | homex7, docx1, apix1, installx6 |
| timing-dpi.csv 400 DPI s/page (mean of 3 per-page medians) | 1.15 | 1.02 | homex1, docx6, installx1 |
| timing-dpi.csv 600 DPI s/page (mean of 3 per-page medians) | 1.59 | 1.46 | homex1, librariesx1 |
| timing-models.csv fast s/page at 300 DPI | 0.74 | 0.65 | homex1, pdfx1 |
| timing-models.csv standard s/page at 300 DPI | 0.99 | 0.85 | homex1, pdfx4 |
| timing-models.csv best s/page at 300 DPI | 2.13 | 1.92 | homex1, pythonx2, librariesx4, trainx1 |

#### bindings

| item | 5.5.4 | 5.5.5 | cited on site pages (string match of the old value) |
|---|---|---|---|
| bindings.json tesseract-cli (PSM default) per-call ms | 101.37 | 64.45 | librariesx1 |
| bindings.json tesseract-cli (PSM default) images/s | 1.719 | 2.524 | not found |
| bindings.json tesseract-cli (PSM default) peak RSS MB | 49.9 | 52.9 | librariesx2 |
| bindings.json tesseract-cli (PSM default) CER | 0.861 | 0.566 | pythonx1, librariesx2 |
| bindings.json pytesseract (PSM default) per-call ms | 102.50 | 64.53 | not found |
| bindings.json pytesseract (PSM default) images/s | 1.251 | 1.725 | not found |
| bindings.json pytesseract (PSM default) peak RSS MB | 49.9 | 52.9 | librariesx2 |
| bindings.json pytesseract (PSM default) CER | 1.069 | 0.631 | pythonx1, librariesx1 |
| bindings.json tesserocr-wheel (PSM default) per-call ms | 5.59 | 4.31 | librariesx1 |
| bindings.json tesserocr-wheel (PSM default) images/s | 2.419 | 3.087 | not found |
| bindings.json tesserocr-wheel (PSM default) peak RSS MB | 59.3 | 59.4 | librariesx1 |
| bindings.json tesserocr-wheel (PSM default) CER | 0.861 | 0.861 |  |
| bindings.json cpp-tessbaseapi (PSM default) per-call ms | 6.15 | 3.90 | librariesx1 |
| bindings.json cpp-tessbaseapi (PSM default) images/s | 2.286 | 3.406 | not found |
| bindings.json cpp-tessbaseapi (PSM default) peak RSS MB | 50.7 | 54.2 | librariesx1, trainx2 |
| bindings.json cpp-tessbaseapi (PSM default) CER | 1.594 | 1.792 | librariesx1 |
| bindings.json gosseract (PSM default) per-call ms | 6.34 | 3.94 | librariesx1 |
| bindings.json gosseract (PSM default) images/s | 2.277 | 3.393 | not found |
| bindings.json gosseract (PSM default) peak RSS MB | 52.8 | 55.7 | librariesx1 |
| bindings.json gosseract (PSM default) CER | 1.594 | 1.792 | librariesx1 |
| bindings.json tess4j (PSM default) per-call ms | 74.80 | 49.15 | not found |
| bindings.json tess4j (PSM default) images/s | 1.890 | 2.820 | not found |
| bindings.json tess4j (PSM default) peak RSS MB | 219.0 | 220.6 | librariesx1 |
| bindings.json tess4j (PSM default) CER | 1.594 | 1.792 | librariesx1 |
| bindings.json dotnet-tesseract (PSM default) per-call ms | 7.00 | 4.52 | not found |
| bindings.json dotnet-tesseract (PSM default) images/s | 2.082 | 3.016 | not found |
| bindings.json dotnet-tesseract (PSM default) peak RSS MB | 91.2 | 93.9 | librariesx1 |
| bindings.json dotnet-tesseract (PSM default) CER | 0.861 | 0.566 | pythonx1, librariesx2 |
| bindings.json tesseractjs-localmodel (PSM default) per-call ms | 9.55 | 8.07 | librariesx1 |
| bindings.json tesseractjs-localmodel (PSM default) images/s | 1.728 | 2.053 | not found |
| bindings.json tesseractjs-localmodel (PSM default) peak RSS MB | 210.8 | 224.4 | librariesx1 |
| bindings.json tesseractjs-localmodel (PSM default) CER | 1.707 | 1.707 |  |
| bindings.json tesseractjs-cdnmodel (PSM default) per-call ms | 13.60 | 11.74 | not found |
| bindings.json tesseractjs-cdnmodel (PSM default) images/s | 1.210 | 1.403 | not found |
| bindings.json tesseractjs-cdnmodel (PSM default) peak RSS MB | 217.7 | 218.6 | librariesx1 |
| bindings.json tesseractjs-cdnmodel (PSM default) CER | 1.893 | 1.893 |  |
| bindings.json tesserocr-source-5.5.5 (PSM default) per-call ms | 6.74 | 4.46 | not found |
| bindings.json tesserocr-source-5.5.5 (PSM default) images/s | 2.110 | 3.060 | not found |
| bindings.json tesserocr-source-5.5.5 (PSM default) peak RSS MB | 66.6 | 69.2 | pdfx1 |
| bindings.json tesserocr-source-5.5.5 (PSM default) CER | 0.861 | 0.566 | pythonx1, librariesx2 |
| bindings.json tesseract-cli-tjsmodel (PSM default) per-call ms | 106.13 | 67.62 | not found |
| bindings.json tesseract-cli-tjsmodel (PSM default) images/s | 1.413 | 2.144 | not found |
| bindings.json tesseract-cli-tjsmodel (PSM default) peak RSS MB | 52.8 | 55.9 | librariesx1 |
| bindings.json tesseract-cli-tjsmodel (PSM default) CER | 0.622 | 0.460 | not found |
| bindings.json tesseract-cli (PSM 3) per-call ms | 97.70 | 61.59 | not found |
| bindings.json tesseract-cli (PSM 3) images/s | 1.744 | 2.555 | not found |
| bindings.json tesseract-cli (PSM 3) peak RSS MB | 50.0 | 53.0 | homex6, docx3, pythonx6, librariesx3, apix3, pdfx6, trainx3, ocr-onlinex3, installx3 |
| bindings.json tesseract-cli (PSM 3) CER | 0.861 | 0.566 | pythonx1, librariesx2 |

#### python-throughput

| item | 5.5.4 | 5.5.5 | cited on site pages (string match of the old value) |
|---|---|---|---|
| throughput.json "pytesseract per call (loop)" images/s | 1.255 | 1.734 | pythonx3 |
| throughput.json "pytesseract per call (loop)" CER first 10 | 1.069 | 0.631 | pythonx1, librariesx1 |
| throughput.json "pytesseract + multiprocessing.Pool(1)" images/s | 1.255 | 1.741 | pythonx3 |
| throughput.json "pytesseract + multiprocessing.Pool(1)" CER first 10 | 1.069 | 0.631 | pythonx1, librariesx1 |
| throughput.json "pytesseract + multiprocessing.Pool(2)" images/s | 2.362 | 3.278 | pythonx1 |
| throughput.json "pytesseract + multiprocessing.Pool(2)" CER first 10 | 1.069 | 0.631 | pythonx1, librariesx1 |
| throughput.json "pytesseract + multiprocessing.Pool(4)" images/s | 3.338 | 4.804 | pythonx2 |
| throughput.json "pytesseract + multiprocessing.Pool(4)" CER first 10 | 1.069 | 0.631 | pythonx1, librariesx1 |
| throughput.json "tesserocr, one PyTessBaseAPI reused" images/s | 2.411 | 3.057 | pythonx2 |
| throughput.json "tesserocr, one PyTessBaseAPI reused" CER first 10 | 0.861 | 0.861 |  |
| throughput.json "tesserocr, Pool(4), one API per worker" images/s | 6.039 | 7.640 | pythonx2 |
| throughput.json "tesserocr, Pool(4), one API per worker" CER first 10 | 0.861 | 0.861 |  |
| throughput.json "pytesseract on one multi-page TIFF (single call)" images/s | 2.167 | 3.196 | pythonx2 |
| throughput.json "pytesseract on one multi-page TIFF (single call)" CER first 10 | 0.861 | 0.566 | pythonx1, librariesx2 |
| throughput.json "tesseract CLI on one multi-page TIFF (single call)" images/s | 2.165 | 3.223 | not found |
| throughput.json "tesseract CLI on one multi-page TIFF (single call)" CER first 10 | 0.861 | 0.566 | pythonx1, librariesx2 |
| throughput.json "tesseract CLI on an image list (single call)" images/s | 2.088 | 3.037 | not found |
| throughput.json "tesseract CLI on an image list (single call)" CER first 10 | 0.861 | 0.566 | pythonx1, librariesx2 |
| throughput.json "pytesseract per call (loop), OMP_THREAD_LIMIT unset" images/s | 1.235 | 1.664 | pythonx1 |
| throughput.json "pytesseract per call (loop), OMP_THREAD_LIMIT unset" CER first 10 | 1.069 | 0.631 | pythonx1, librariesx1 |

#### api

| item | 5.5.4 | 5.5.5 | cited on site pages (string match of the old value) |
|---|---|---|---|
| host_matrix.jsonl pool 1, OMP unset, a4: closed-loop RPS | 0.60 | 0.63 | pythonx3, apix2, pdfx4 |
| host_matrix.jsonl pool 1, OMP unset, receipt: closed-loop RPS | 4.59 | 4.78 | apix4 |
| host_matrix.jsonl pool 1, OMP 1, a4: closed-loop RPS | 0.61 | 0.65 | homex6 |
| host_matrix.jsonl pool 1, OMP 1, receipt: closed-loop RPS | 4.71 | 5.07 | apix7 |
| host_matrix.jsonl pool 2, OMP unset, a4: closed-loop RPS | 0.00 | 0.00 |  |
| host_matrix.jsonl pool 2, OMP unset, receipt: closed-loop RPS | 0.00 | 0.00 |  |
| host_matrix.jsonl pool 2, OMP 1, a4: closed-loop RPS | 1.20 | 1.29 | apix2, csharpx1 |
| host_matrix.jsonl pool 2, OMP 1, receipt: closed-loop RPS | 9.25 | 10.03 | apix7 |
| host_matrix.jsonl pool 4, OMP unset, a4: closed-loop RPS | 0.00 | 0.00 |  |
| host_matrix.jsonl pool 4, OMP unset, receipt: closed-loop RPS | 0.00 | 0.00 |  |
| host_matrix.jsonl pool 4, OMP 1, a4: closed-loop RPS | 0.82 | 1.67 | homex1, apix2 |
| host_matrix.jsonl pool 4, OMP 1, receipt: closed-loop RPS | 12.67 | 13.78 | apix9 |

#### engines timing

| item | 5.5.4 | 5.5.5 | cited on site pages (string match of the old value) |
|---|---|---|---|
| timing-engines.csv Tesseract clean median s range | 0.83-1.10 | 0.70-0.94 | not found |
| timing-engines.csv Tesseract receipt median s range | 0.36-0.37 | 0.30-0.32 | not found |
| timing-engines.csv Tesseract screenshot median s range | 0.25-0.37 | 0.22-0.32 | not found |
| install-size.csv Tesseract install bytes | 265.6 MB | 278.3 MB | pythonx1 |

#### engines accuracy (Tesseract column)

| item | 5.5.4 | 5.5.5 | cited on site pages (string match of the old value) |
|---|---|---|---|
| summary.csv degraded mean CER | 3.26% | 3.28% | homex1, pythonx1 |
| summary.csv lang:ara mean CER | 2.69% | 1.21% | homex2, docx1 |
| summary.csv receipt mean CER | 20.41% | 22.49% | homex1, pythonx1 |
| summary.csv screenshot mean CER | 23.43% | 23.36% | homex1, pythonx1 |

#### train

| item | 5.5.4 | 5.5.5 | cited on site pages (string match of the old value) |
|---|---|---|---|
| heldout.jsonl stock eng tessdata_fast CER / WER | 2.120% / 10.73% | 1.929% / 9.93% | not found |
| heldout.jsonl stock eng tessdata_best CER / WER | 1.874% / 10.11% | 1.874% / 10.11% (unchanged) | not found |
| fine-tuned 100 / 300 / 1000 lines CER | 0.071% / 0.040% / 0.064% | 0.071% / 0.040% / 0.064% (identical, every checkpoint identical) | trainx1 |
| training_time.jsonl wall s (100/300/1000 lines) | 119 / 188 / 355 (runner CPU differs: not comparable) | 115 / 182 / 362 | not found |

#### pdf (Actions; 5.5.4 ran on Intel Xeon 6975P-C, 5.5.5 on AMD EPYC 9V45: times NOT comparable; CER/size comparable)

| item | 5.5.4 | 5.5.5 |
|---|---|---|
| methods.json ocrmypdf_default: time s | 22.2 | 17.6 |
| methods.json ocrmypdf_default: output MB / x input | 20.5 / 0.995 | 20.5 / 0.995 |
| methods.json ocrmypdf_default: text-layer CER / WER % | 0.135 / 0.81 | 0.148 / 0.84 |
| methods.json ocrmypdf_j1: time s | 60.0 | 48.3 |
| methods.json ocrmypdf_j1: output MB / x input | 20.5 / 0.995 | 20.5 / 0.995 |
| methods.json ocrmypdf_j1: text-layer CER / WER % | 0.135 / 0.81 | 0.148 / 0.84 |
| methods.json tesseract_cli_png: time s | 286.5 | 225.1 |
| methods.json tesseract_cli_png: output MB / x input | 109.3 / 5.315 | 109.3 / 5.315 |
| methods.json tesseract_cli_png: text-layer CER / WER % | 0.140 / 0.69 | 0.130 / 0.71 |
| methods.json tesseract_cli_jpeg: time s | 42.8 | 29.7 |
| methods.json tesseract_cli_jpeg: output MB / x input | 19.7 / 0.956 | 19.7 / 0.956 |
| methods.json tesseract_cli_jpeg: text-layer CER / WER % | 0.143 / 0.72 | 0.142 / 0.75 |
| methods.json tesseract_textonly_overlay: time s | 285.4 | 222.7 |
| methods.json tesseract_textonly_overlay: output MB / x input | 20.7 / 1.006 | 20.7 / 1.006 |
| methods.json tesseract_textonly_overlay: text-layer CER / WER % | 0.140 / 0.69 | 0.130 / 0.71 |
| methods.json pdf2image_pytesseract: time s | 47.6 | 34.2 |
| methods.json pdf2image_pytesseract: output MB / x input | 25.5 / 1.242 | 25.6 / 1.244 |
| methods.json pdf2image_pytesseract: text-layer CER / WER % | 0.605 / 5.04 | 0.588 / 5.05 |
| methods.json pdf2image_pytesseract_dpi300: time s | 48.7 | 35.7 |
| methods.json pdf2image_pytesseract_dpi300: output MB / x input | 25.5 / 1.241 | 25.6 / 1.243 |
| methods.json pdf2image_pytesseract_dpi300: text-layer CER / WER % | 0.140 / 0.69 | 0.130 / 0.71 |
| methods.json pdfsandwich: time s | 44.5 | 34.9 |
| methods.json pdfsandwich: output MB / x input | 1.2 / 0.060 | 1.3 / 0.062 |
| methods.json pdfsandwich: text-layer CER / WER % | 0.079 / 0.54 | 0.079 / 0.53 |
| dpi_rasterize.json re-rasterised -r 150: CER % / s per page / PDF MB | 0.092 / 1.16 / 8.8 | 0.085 / 0.79 / 8.8 |
| dpi_rasterize.json re-rasterised -r 200: CER % / s per page / PDF MB | 0.156 / 1.41 / 15.0 | 0.163 / 0.97 / 15.0 |
| dpi_rasterize.json re-rasterised -r 300: CER % / s per page / PDF MB | 0.156 / 1.99 / 26.9 | 0.141 / 1.45 / 26.9 |
| dpi_rasterize.json re-rasterised -r 400: CER % / s per page / PDF MB | 0.191 / 2.72 / 40.5 | 0.191 / 1.98 / 40.5 |
| dpi_rasterize.json re-rasterised -r 600: CER % / s per page / PDF MB | 0.219 / 4.63 / 66.4 | 0.226 / 3.43 / 66.4 |
| dpi_native.json scan 150 DPI, 11 pt: CER % / s per page | 0.236 / 0.84 | 0.227 / 0.55 |
| dpi_native.json scan 150 DPI, 7 pt: CER % / s per page | 1.179 / 1.57 | 1.187 / 0.98 |
| dpi_native.json scan 200 DPI, 11 pt: CER % / s per page | 0.148 / 0.95 | 0.148 / 0.65 |
| dpi_native.json scan 200 DPI, 7 pt: CER % / s per page | 0.148 / 1.91 | 0.132 / 1.20 |
| dpi_native.json scan 300 DPI, 11 pt: CER % / s per page | 0.128 / 1.28 | 0.168 / 0.87 |
| dpi_native.json scan 300 DPI, 7 pt: CER % / s per page | 0.136 / 2.46 | 0.105 / 1.51 |
| dpi_native.json scan 400 DPI, 11 pt: CER % / s per page | 0.256 / 1.73 | 0.217 / 1.23 |
| dpi_native.json scan 400 DPI, 7 pt: CER % / s per page | 0.163 / 3.00 | 0.109 / 1.97 |
| dpi_native.json scan 600 DPI, 11 pt: CER % / s per page | 0.591 / 2.90 | 0.473 / 2.17 |
| dpi_native.json scan 600 DPI, 7 pt: CER % / s per page | 0.241 / 4.32 | 0.202 / 3.08 |
| optimize.json -O 0: MB / x input / s / CER % | 20.7 / 1.006 / 21.8 / 0.135 | 20.7 / 1.006 / 16.9 / 0.148 |
| optimize.json -O 1: MB / x input / s / CER % | 20.5 / 0.995 / 22.2 / 0.135 | 20.5 / 0.995 / 16.5 / 0.148 |
| optimize.json -O 2: MB / x input / s / CER % | 19.6 / 0.951 / 22.5 / 0.135 | 19.6 / 0.951 / 17.8 / 0.148 |
| optimize.json -O 3: MB / x input / s / CER % | 7.8 / 0.381 / 22.1 / 0.135 | 7.8 / 0.381 / 17.3 / 0.148 |
| breakdown.json png -> tesseract txt: pdftoppm s / tesseract s | 288.0 / 53.0 | 190.1 / 28.3 |
| breakdown.json png -> tesseract pdf: pdftoppm s / tesseract s | 288.0 / 53.8 | 190.1 / 28.8 |
| breakdown.json png -> tesseract -c textonly_pdf=1 pdf: pdftoppm s / tesseract s | 288.0 / 53.7 | 190.1 / 28.4 |
| breakdown.json jpeg -> tesseract txt: pdftoppm s / tesseract s | 4.9 / 51.0 | 2.6 / 26.5 |
| breakdown.json jpeg -> tesseract pdf: pdftoppm s / tesseract s | 4.9 / 51.6 | 2.6 / 26.7 |
| breakdown.json jpeg -> tesseract -c textonly_pdf=1 pdf: pdftoppm s / tesseract s | 4.9 / 51.6 | 2.6 / 26.7 |

The `errors/` captures are identical except version strings (5.5.4 -> 5.5.5) and the text-only PDF size (7258 -> 8621 bytes). File names (e.g. `errors/tesseract-reads-pdf-554.txt`) are unchanged.

## Install routes (Actions runs 46111318072 Linux, 46111322857 Windows, 46111320475 macOS + macos-15-intel, 46111325148 MacPorts; not re-run by this work)
`install/SUMMARY.md` was regenerated by `install/make_summary.py`. Versions installed now vs the 2026-11-18 table:
- Homebrew `brew install tesseract` on `macos-latest`: **5.5.4 -> 5.5.5** (time 28.3 s -> 37.3 s; `tesseract-lang` 15.4 s -> 13.3 s).
- Unchanged versions: UB Mannheim installer and winget `tesseract-ocr.tesseract`, Chocolatey, Scoop 5.5.3.20260724; winget `UB-Mannheim.TesseractOCR` 5.4.0.20240606; WSL2 Ubuntu 24.04 5.3.4; MacPorts 5.5.3; alpine 5.5.2; arch, conda, fedora, openSUSE 5.5.4; debian-12 5.3.0, debian-13 5.5.0; Ubuntu 24.04 5.3.4, Ubuntu 24.04 PPA 5.5.1, Ubuntu 22.04 4.1.1. So **no distribution except Homebrew shipped 5.5.5 yet**; the site's "install" claims about latest versions need only the Homebrew change.
- Timing cells that changed (single runs, different days): UB Mannheim all-components GUI install 20.7 s -> 79.4 s; Scoop language pack 10.4 s -> 52.8 s; winget UB-Mannheim 8.9 -> 10.4 s; winget tesseract-ocr 10.0 -> 9.8 s; Chocolatey 17.2 -> 15.8 s; Scoop 7.8 -> 8.1 s; WSL2 apt 8.6 + 5.9 -> 10.1 + 6.8 s (WSL 3.0.3.0 -> 3.0.5.0); MacPorts 35 + 7 -> 22 + 7 s (425 MB -> 420 MB).
- The macos-15-intel "run to completion" row (5.5.4 built from source, ~5,019 s) comes from `install-macos-intel` and was not re-run; the Terminal-capture row (still compiling after 1,801 s) is unchanged.
- The retired `macos-13` leg was removed from `.github/workflows/install-macos.yml` (push was not blocked).

## Not re-measured / limits
- `bench/ocr-online` browser column and its timing (tesseract.js 5.1.1 in the browser): not affected, not re-run. Only the native comparison columns were re-scored (above).
- The `tesserocr` PyPI wheel bundles Tesseract 5.5.4: the libraries/python pages must not say it runs 5.5.5.
- Docker image results in bench/api use the distribution's Tesseract (5.5.0 / 5.3.0) and are not engine results.
- A same-job 5.5.4 vs 5.5.5 timing does not exist; see "How to read this".
- During this work the Actions push triggers (workflow files and `bench/<topic>/**` README edits match their path filters) started extra runs and cancelled runs committed junk results; those commits were reverted (`Revert "bench/..."` in git log) and the runs re-dispatched. Results folders hold only the runs named above.
