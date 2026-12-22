# Upgrade to Tesseract 5.5.6: what was re-run and what was not

Run on 2026-12-21 in the development container (Intel Xeon, 4 cores, Ubuntu 24.04.5, Leptonica 1.82.0, libarchive 3.7.2, libcurl 8.5.0).
Engine: upstream tag `5.5.6` (commit `fd17c671c51d6f752f5497345b8cd789297042a6`, tag dated 2026-12-19), built with `bench/accuracy/build-tesseract.sh`.
Models and corpus unchanged (pinned commits in `LAB.md`; the 340 stored images match `corpus/manifest.json`; two Korean pages
were not re-rendered because Pillow 13.0 renders them slightly differently from the Pillow 12.3 that made the stored files, so the
stored files were used).

## Reproducibility check
`bench/accuracy/run.py` re-ran 5.5.5, 5.5.4 and 5.3.4 next to 5.5.6: **every 5.5.5, 5.5.4 and 5.3.4 row matches the values published
on 2026-11-28** (summary_dpi, summary_degradation, summary_runs: 0 differences). So 5.5.6 changes are engine changes, not environment noise.

## Re-run with 5.5.6 (accuracy only, deterministic)
accuracy (run `556-standard` added; old files in `results-5.5.5/`), psm, models, languages, preprocess (+ confidence), newopts, formats, about, engines (Tesseract scoring; EasyOCR and PaddleOCR outputs are the 2026-11-28 ones).
Old values for every re-run bench are kept in `bench/<topic>/results-5.5.5/`. All changed numbers: `UPGRADE-5.5.6-values.md` (made by `compare_556.py`);
per-image list for the accuracy corpus: `accuracy/results/compare_556_vs_555_images.csv`.

## NOT re-run (still Tesseract 5.5.5 / 2026-11-28, run ids in `UPGRADE-5.5.5.md`)
Everything that is a timing or needs a GitHub Actions runner or a long toolchain: accuracy timing, bindings overhead, python throughput, API load test,
PDF methods, install captures on Windows/macOS/Linux, the C# NuGet test, tesstrain fine-tuning, ocr-online (browser, tesseract.js), privacy capture.
`errors` was run once and not kept: its captures depend on the container (Node modules, venv paths), not on the Tesseract version.

## Headline (Tesseract 5.5.6 vs 5.5.5, same models and flags)
- Output text differs on **9 of 269** images (260 identical): 8 pt text in DejaVu fonts at 70 and 100 DPI (5 images: 3 better, 1 worse, 1 with the same CER) and the four noise sigma 50 pages (all better).
- Mean CER, 189 clean pages 3.205% -> 3.213% (3.21% both); 80 degraded pages 2.55% -> 2.45%; noise sigma 50 3.62% -> 1.60%; 8 pt at 70 DPI 58.60% -> 58.77%. From 150 DPI up nothing changed.
- Legacy engine (`--oem 0`) on Simplified Chinese: 73.72% -> 11.82% CER (upstream: "the legacy engine no longer limits the seam search of a page by default").
- tessdata_best Arabic 1.98% -> 1.72%; tessdata_fast Japanese 3.70% -> 2.94% (WER 88.33% -> 65.00%); Korean standard 53.15% -> 53.35%.
- PSM on label/UI screenshots (`sparse` group): PSM 3 20.58% -> 19.18%, PSM 4 6.01% -> 4.70%, PSM 11 8.49% -> 7.95%. Receipts: no change.
- Preprocessing: pages with noise improve with every pipeline (raw noise sigma 50 3.94% -> 1.50%); adaptive threshold on noise sigma 30 95.78% -> 84.20%.
- Engine comparison: Tesseract on UI screenshots 23.36% -> 20.88%; every other group unchanged.
- newopts: `textord_auto_columns` unchanged; one synthetic underline page gained one extra word (CER 0.00% -> 0.84%), which is why 70 of its 152 underlined words no longer align in `font_attributes_confusion.csv`.
- Output formats (txt, TSV, box), parameter list and offline behaviour: identical (`--print-parameters` lists 637 in this build for 5.5.5 and 5.5.6 alike; the two curl_* parameters appear because this build has libcurl).
