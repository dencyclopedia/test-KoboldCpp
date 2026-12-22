# Accuracy by DPI, font and degradation; Tesseract 5.5.5 vs 5.5.4 vs 5.3.4

How resolution, font and common scan/photo problems change Tesseract's error rate, and whether upgrading from
Ubuntu 24.04's packaged 5.3.4 to 5.5.4 or 5.5.5 changes the text you get. Reference engine since 2026-11-28:
**Tesseract 5.5.5** (tag `5.5.5`, commit `4292f689`, released 2026-11-26). Numbers measured with 5.5.4 before the
upgrade are kept in `results-5.5.4/` and as the `554-standard` run.

## Method
- Images: `corpus/` sets `clean` (189) and `degraded` (80); all synthetic, see `corpus/README.md`.
  - clean: 3 Project Gutenberg passages (Austen, Doyle, Carroll; ~1,100-1,300 characters each) rendered in
    12 pt in 6 fonts (DejaVu Serif, Caladea, Carlito, Inter, DejaVu Sans Mono, Courier 10 Pitch) and in 8 pt in
    3 fonts (DejaVu Serif, Carlito, DejaVu Sans Mono), each at 70, 100, 150, 200, 300, 400 and 600 DPI.
  - degraded: 4 half pages at 300 DPI (one font each), 19 single degradations + the undegraded original.
- Runs (all `--oem 1 --psm 3 -l eng`, `OMP_THREAD_LIMIT=1`):
  - `555-standard`: **reference.** Tesseract 5.5.5 (built from the upstream tag), tessdata (standard) `ced78752`
  - `554-standard`: Tesseract 5.5.4 (built from the upstream tag), same model files, same flags (kept to show what changed)
  - `534-standard`: Ubuntu 24.04's `tesseract-ocr` 5.3.4-1build5, **same model files**
  - `534-apt`: 5.3.4 with Ubuntu's own `tesseract-ocr-eng` 1:4.1.0-2 model ("what apt gives you")
- CER/WER from `tools/metrics.py`. Tables show the mean of per-image CER.
- Timing (seconds per page) comes only from GitHub Actions (`timing.py`, workflow `bench-accuracy-timing`), never from
  the development container. Accuracy re-run for 5.5.5 in the development container on 2026-11-28.

```sh
python3 bench/accuracy/run.py                     # accuracy, any machine
python3 bench/accuracy/timing.py <outdir> 5        # timing, run by .github/workflows/bench-accuracy-timing.yml
```
```sh
python3 bench/accuracy/compare_555_vs_554.py       # 5.5.5 vs 5.5.4 per group and per changed image
```
Outputs: `results/per_image.csv`, `results/summary_*.csv`, `results/version_identical_output.csv`,
`results/raw/<run>/<image id>.txt` (every OCR output), `results/meta.json`;
timing: `results/timing/timing-dpi.csv`, `results/timing/timing-models.csv`, `results/timing/meta.json`.

## Results: DPI (Tesseract 5.5.5, tessdata standard, mean CER)

| DPI | 12 pt (18 pages) | 8 pt (9 pages) |
|---|---|---|
| 70 | 1.57% | 58.60% |
| 100 | 0.19% | 4.04% |
| 150 | 0.08% | 0.10% |
| 200 | 0.08% | 0.05% |
| 300 | 0.07% | 0.03% |
| 400 | 0.07% | 0.04% |
| 600 | 0.15% | 0.04% |

## Results: degradations (Tesseract 5.5.5, tessdata standard, 4 pages per level, mean CER)

| level | CER | level | CER |
|---|---|---|---|
| none | 0.17% | skew 1 deg | 0.17% |
| blur sigma 1 / 2 / 3 px | 0.13% / 0.09% / 0.09% | skew 3 deg | 0.51% |
| noise sigma 15 / 30 | 0.17% / 0.17% | skew 5 deg | 19.89% |
| noise sigma 50 | 3.62% | lighting gradient 50% | 0.17% |
| JPEG q90 / 70 / 50 / 30 | 0.17% each | lighting gradient 75% | 23.71% |
| low contrast (ink 100 / 150, paper 190) | 0.17% / 0.17% | phone photo level 1 / 2 | 0.09% / 0.92% |

## Results: timing on GitHub Actions (Tesseract 5.5.5, run 46110984826)
Runner: `ubuntu-24.04` (image 20261122.23.1), Intel Xeon 6975P-C, 4 cores. Median of 5 runs after 1 warm-up, whole CLI
call (start + model load + OCR), `OMP_THREAD_LIMIT=1`. Mean of the per-page medians:

| DPI | 70 | 100 | 150 | 200 | 300 | 400 | 600 |
|---|---|---|---|---|---|---|---|
| s/page (3 pages, DejaVu Serif 12 pt, standard) | 0.41 | 0.47 | 0.66 | 0.72 | 0.85 | 1.02 | 1.46 |

| model (300 DPI, 9 pages) | fast | standard | best |
|---|---|---|---|
| s/page | 0.65 | 0.85 | 1.92 |

Before (Tesseract 5.5.4, run 44258805184, 2026-11-18, runner image 20261111.127.1, same CPU model; files in `results-5.5.4/timing/`):
0.47 / 0.55 / 0.77 / 0.84 / 0.98 / 1.15 / 1.59 s per page at 70-600 DPI and 0.74 / 0.99 / 2.13 s for fast / standard / best.
5.5.5 was 8-15% faster in every cell. **Caveat:** the two runs were on different runner images and on different days, not back to back in one job,
so part or all of that difference may be runner variance rather than the engine; the lab has no same-job 5.5.4 vs 5.5.5 timing.

## Key findings
- Below 150 DPI accuracy collapses for small text: 8 pt text had 58.60% CER at 70 DPI and 4.04% at 100 DPI, but 0.10%
  at 150 DPI and 0.03% at 300 DPI (Tesseract 5.5.5, tessdata standard, 9 pages per DPI). 12 pt text held up better:
  1.57% at 70 DPI, 0.19% at 100 DPI, 0.07% at 300 DPI (18 pages per DPI).
- More DPI is not always better: 12 pt pages at 600 DPI had 0.15% CER, twice the 0.07% at 300 and 400 DPI.
- At 70 DPI the 8 pt sans-serif pages (Carlito) were nearly unreadable: 83.4% CER, against 51.1% for DejaVu Serif and
  41.3% for DejaVu Sans Mono.
- Sans-serif fonts were the only clean 12 pt pages at 150-400 DPI that kept errors (0.19-0.23% CER vs 0.00% for the
  serif and monospace pages at 200-400 DPI). The main error: capital `I` read as `|` (e.g. "and I have" -> "and | have").
- Curly quotes are a recurring error: `”` came out as `"` in several pages; LAB rules count that as an error.
- Blur (sigma up to 3 px at 300 DPI), JPEG down to quality 30, Gaussian noise up to sigma 30 and low contrast did not
  change the CER of these pages (0.09-0.17% vs 0.17% for the originals).
- Heavy noise (sigma 50) raised CER to 3.62%; a 5 degree skew to 19.89% (one page, Carlito, 76.2%: Tesseract's layout
  analysis cut the lines into fragments; the other three pages stayed at 0.8-1.7%); a 3 degree skew cost only 0.51%.
- A strong lighting gradient (75% darker in the bottom-right corner) was the worst single degradation: 23.71% CER.
  Tesseract dropped the ends of lines in the dark corner. A 50% gradient did no harm (0.17%).
- The simulated phone photos (perspective, vignette, blur, noise, JPEG) were read well: 0.09% (level 1) and 0.92% (level 2).
- Upgrading 5.3.4 -> 5.5.5 with the same tessdata (standard) model changed the output text of 62 of 269 images (5.3.4 -> 5.5.4: 65),
  but not the error rate in a meaningful way: mean CER 3.09% (5.3.4) vs 3.21% (5.5.5) on the clean set and 2.62% vs 2.55% on the
  degraded set.
- The apt combination (5.3.4 + Ubuntu's 4.1.0 eng model) had a mean CER of 2.06% on the clean set vs 3.21% for 5.5.5 +
  tessdata standard, driven by the 70 DPI / 8 pt pages (36.8% vs 58.6%); from 150 DPI up all runs were within
  0.12 percentage points of each other.
- Speed (Actions, ubuntu-24.04, 5.5.5): 0.85 s per 300 DPI page with the standard model; 1.46 s at 600 DPI; tessdata_best took
  1.92 s per page vs 0.65 s for tessdata_fast, with no English accuracy gain on these pages (see bench/models).

## What changed 5.5.4 -> 5.5.5 (same tessdata standard model, same flags; `results/compare_555_vs_554_*.csv`)
- Output text is **byte-identical for 223 of 269 images** and differs for 46 (`results/version_identical_output.csv`).
  The 5.5.4 run was repeated in this container and reproduced the earlier 5.5.4 files exactly (`results-5.5.4/`), so the 46 are real engine differences.
- Of the 46: 19 images have a lower CER with 5.5.5 (better), 20 a higher CER (worse), 7 changed text at the same CER.
- Mean CER, clean set (189): 3.09% -> **3.21%** (worse, +0.11 points). Degraded set (80): 2.62% -> **2.55%** (better, -0.07 points).
  All 269: 2.95% -> 3.01%. Mean WER: 5.46% -> 5.57%.
- The clean-set difference is almost entirely the 70 DPI / 8 pt pages: 56.51% -> **58.60%** (worse; DejaVu Sans Mono 36.73% -> 41.33%,
  DejaVu Serif 49.39% -> 51.10%, Carlito 83.39% -> 83.36%). The five largest single regressions are all 8 pt 70 DPI pages
  (DejaVu Sans Mono austen 28.56% -> 35.14%, doyle 37.90% -> 42.18%). 12 pt at 70 DPI: 1.53% -> 1.57%; 8 pt at 100 DPI: 3.87% -> 4.04%.
- From 150 DPI up nothing meaningful changed (all cells within 0.02 points; 12 pt 600 DPI 0.14% -> 0.15%).
- Degradations: noise sigma 50 improved 5.14% -> **3.62%** (three of four pages: Inter 6.25% -> 3.21%, DejaVu Serif 9.23% -> 6.35%, Carlito 3.90% -> 3.72%; Courier 10 Pitch text changed at the same 1.19%);
  phone photo level 2 got slightly worse 0.82% -> 0.92% (DejaVu Serif page 0.38% -> 0.77%); skew 5 degrees 19.89% -> 19.89% (Inter page 0.85% -> 1.01%).
  All other degradation levels are unchanged to two decimals.
- Verdict: 5.5.5 is not a general accuracy upgrade on this corpus; it is neutral at 150 DPI and above, helps with heavy noise,
  and is slightly worse on very low-resolution small text.

## Limits
- Rendered pages are idealised; real scans add paper texture, bleed-through and mixed degradations.
- 3 passages per DPI cell; the CER differences between 0.0x% values are a handful of characters.
