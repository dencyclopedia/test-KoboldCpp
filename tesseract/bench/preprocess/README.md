# Preprocessing before pytesseract, and what word confidence is good for

Two questions: which common OpenCV / scikit-image steps actually help Tesseract on which kind of damage, and is
`image_to_data`'s word confidence a usable signal for "this word is probably wrong"?

## Part 1: preprocessing pipelines (`run.py`)

### Method
- Engine: pytesseract 0.3.13 -> Tesseract 5.5.5 (re-run 2026-11-28; 5.5.4 results in `results-5.5.4/`), tessdata (standard) eng, `--oem 1 --psm 3`, `OMP_THREAD_LIMIT=1`.
- Images (synthetic, `corpus/manifest.json`), 104: the 80 `degraded` pages (4 bases x 20 levels), the 18 clean 12 pt pages
  at 150 DPI (`lowres150`), 4 faded-thermal receipts and 2 simulated phone photos of receipts.
- Each pipeline starts from `cv2.imread(path, cv2.IMREAD_COLOR)` and hands a numpy array to `pytesseract.image_to_string`:
  `raw` (as loaded), `gray`, `upscale2x` (cubic), `otsu`, `adaptive` (Gaussian, block 31, C 15), `sauvola`
  (scikit-image, window 25, k 0.2), `deskew` (angle from `minAreaRect` of the dark pixels), `denoise`
  (`fastNlMeansDenoising`, h 15), `median3`, `denoise+otsu`, `deskew+otsu`, `upscale2x+otsu`, `full` (denoise -> deskew -> otsu).
  Parameters are fixed, not tuned per image.
- CER from `tools/metrics.py`; mean per category / level.

```sh
python3 bench/preprocess/run.py
```
Outputs: `results/summary.csv` (category x pipeline, with `delta_vs_raw`), `results/summary_by_level.csv`,
`results/per_image.csv`, `results/raw/<pipeline>/<image id>.txt`.

### Results: mean CER by degradation level (4 pages per level)

| level | raw | upscale2x | otsu | adaptive | sauvola | deskew | denoise | median3 | full |
|---|---|---|---|---|---|---|---|---|---|
| none | 0.17% | 0.13% | 0.17% | 0.17% | 0.13% | 0.17% | 0.17% | 0.13% | 0.17% |
| lighting gradient 75% | 23.71% | 59.94% | 23.83% | **0.17%** | **0.17%** | 23.71% | 23.71% | 24.00% | 24.01% |
| noise sigma 30 | 0.17% | **0.13%** | **0.13%** | 95.78% | 23.79% | 0.22% | 0.17% | 0.17% | 0.17% |
| noise sigma 50 | 3.94% | 8.54% | 4.64% | 100.00% | 100.00% | 3.94% | 1.09% | **0.13%** | 0.88% |
| skew 3 deg | 0.47% | 1.08% | 0.51% | 0.60% | 0.39% | **0.13%** | 0.47% | 0.52% | **0.13%** |
| skew 5 deg | 1.05% | 2.03% | 1.28% | 1.19% | 1.58% | **0.09%** | 1.10% | 1.01% | **0.09%** |
| low contrast (ink 150 / paper 190) | 0.17% | 0.13% | 0.17% | 0.17% | 105.98% | 0.17% | **0.09%** | 0.13% | 0.63% |
| blur sigma 3 | 0.09% | 0.09% | 0.31% | 0.09% | 0.26% | 0.09% | 0.13% | 0.09% | 0.62% |
| JPEG q30 | 0.17% | **0.13%** | 0.17% | **0.13%** | **0.13%** | 0.17% | 0.17% | 0.17% | 0.17% |
| phone photo level 2 | 0.92% | 2.56% | 1.00% | 15.67% | **0.10%** | 0.92% | 0.14% | 0.18% | 0.27% |

Receipts and low resolution (mean CER):

| category | n | raw | sauvola | denoise+otsu | upscale2x | median3 |
|---|---|---|---|---|---|---|
| faded thermal receipts | 4 | 25.59% | **1.93%** | 8.44% | 25.90% | 8.44% |
| receipt phone photos | 2 | 37.41% | **4.45%** | 37.07% | 36.90% | 37.29% |
| clean pages at 150 DPI | 18 | 0.08% | 0.07% | 0.08% | **0.06%** | 1.08% |

### Which step helps which degradation
| degradation | helped | hurt |
|---|---|---|
| uneven lighting (strong) | adaptive threshold, Sauvola (23.71% -> 0.17%) | 2x upscale (-> 59.94%) |
| heavy noise | median 3x3 (3.94% -> 0.13%), NL-means denoise (1.09%) | adaptive (100%), Sauvola (100%), 2x upscale (8.54%) |
| skew | deskew (1.05% -> 0.09% at 5 deg) | 2x upscale |
| phone photo | Sauvola (0.92% -> 0.10%), denoise (0.14%) | adaptive (15.67%), 2x upscale (2.56%) |
| faded receipts | Sauvola (25.59% -> 1.93%), denoise+Otsu (8.44%) | adaptive (95.19%) |
| low contrast, blur, JPEG | nothing needed (already 0.09-0.17%) | Sauvola on low contrast (105.98%) |
| 150 DPI clean pages | 2x upscale, marginal (0.08% -> 0.06%) | median 3x3 (1.08%) |

### Key findings
- No single pipeline wins: every step that rescued one kind of damage wrecked another. Sauvola took faded receipts
  from 25.59% to 1.93% CER but made low-contrast pages unreadable (105.98%); adaptive thresholding fixed the 75%
  lighting gradient (23.71% -> 0.17%) but destroyed noisy pages (95.94% at noise sigma 30).
- Global Otsu changed little (within 0.9 percentage points of raw on every level): Tesseract already
  binarises internally with Otsu by default.
- Deskewing fixed skew: 5 degree pages went from 1.05% to 0.09% CER.
- A 3x3 median filter was the best fix for heavy Gaussian noise (3.94% -> 0.13%), better than NL-means denoising (1.09%).
- 2x upscaling of 300 DPI images hurt more often than it helped (lighting gradient 59.94%, noise sigma 50 8.54%);
  on 150 DPI pages it gave a marginal gain (0.08% -> 0.06%).
- The "full" chain (denoise -> deskew -> Otsu) was never the best and was worse than raw on low-contrast and
  blurred pages (e.g. blur 0.09% -> 0.62%).
- Surprise: the DPI header matters. pytesseract hands Tesseract a temporary PNG without a resolution, so Tesseract
  estimates one. On the 5 degree skew pages the CLI with the file's correct 300 DPI header gave 19.89% CER
  (bench/accuracy) but pytesseract `raw` gave 1.05%. On the Carlito page alone: 76.2% CER with the 300 DPI header;
  removing the header (Tesseract then printed "Estimating resolution as 412") gave a clean read. Checked with
  `tesseract <png with / without dpi> stdout --oem 1 --psm 3` on `corpus/degraded/doyle_carlito_skew5.png`.

### What changed 5.5.4 -> 5.5.5 (`results/compare_555_vs_554_summary*.csv`; 5.5.4 files in `results-5.5.4/`)
- The ranking of pipelines and every "helps / hurts" row is unchanged. Most cells are identical to two decimals.
- **Better:** raw heavy noise (sigma 50) 5.56% -> 3.94% (median 3x3 stays 0.13%, NL-means 1.52% -> 1.09%); Sauvola on blur sigma 3 5.45% -> 0.26%;
  Sauvola on low-contrast pages 107.99% -> 105.98% (still unusable); faded receipts raw 26.11% -> 25.59%.
- **Worse:** raw receipt phone photos 19.71% -> **37.41%** (2 images; Sauvola 4.32% -> 4.45%, adaptive 10.53% -> 9.54%). The words are found better
  (unordered word recall 69.1% -> 86.8%) but 5.5.5 now emits the right-aligned price column as a separate block after the item names, so reading order and CER
  get worse (the same PSM 3 receipt behaviour as in bench/psm). Raw phone photo level 2 pages 0.82% -> 0.92%; adaptive on those 14.42% -> 15.67%; `full` on the 75% gradient 23.88% -> 24.01%;
  raw noise sigma 30 with deskew 0.17% -> 0.22%.
- Word confidence (Part 2): 52,107 words (52,063 before); incorrect words 2,159 -> **2,268** (more, partly the same receipt reading-order effect), correct 49,904 -> 49,839.
  Median confidence of incorrect words 55.7 -> 54.9. Best threshold stays 90: flags 84.9% of wrong words (85.3%) for 5.6% of correct ones (5.8%).

## Part 2: word confidence (`confidence.py`)

### Method
- `pytesseract.image_to_data` (Tesseract 5.5.5, standard eng, OEM 1, PSM 3, no preprocessing) on 285 images: the
  clean (189), degraded (80) and receipt (16) sets. 52,107 words with `conf >= 0`.
- Alignment: ground truth and OCR text are normalised as in `tools/metrics.py` and split on spaces; OCR words keep the
  `image_to_data` order. `difflib.SequenceMatcher(autojunk=False)` aligns the two word sequences; an OCR word is
  **correct** if it falls inside a matching block (exactly equal to the aligned ground-truth word, case and
  punctuation included), otherwise **incorrect**. Words that were read correctly but output in a different order (receipt
  prices) can count as incorrect, so the error share is an upper bound.
- For each threshold t: keep words with conf >= t, then report the share of kept words that are correct (precision),
  the share of all correct words kept, and the share of all incorrect words removed.

Outputs: `results/confidence_words.csv` (every word), `results/confidence_hist.csv` (5-point bins),
`results/confidence_thresholds.csv`, `results/raw/tsv/<image id>.tsv`, `results/meta_confidence.json`.

### Results
49,839 words correct, 2,268 incorrect. Median confidence: 96.3 for correct words, 54.9 for incorrect ones.

| keep words with conf >= | correct words kept | wrong words removed | kept words that are correct |
|---|---|---|---|
| 0 (keep all) | 100.00% | 0.0% | 95.65% |
| 50 | 99.51% | 44.6% | 97.53% |
| 60 | 99.17% | 54.4% | 97.95% |
| 70 | 98.56% | 64.6% | 98.39% |
| 80 | 97.47% | 74.9% | 98.84% |
| 90 | 94.38% | 84.9% | 99.28% |
| 95 | 84.02% | 91.6% | 99.55% |

### Key findings
- Confidence separates right from wrong words reasonably well: 41,876 of 49,839 correct words (84.0%) scored 95 or
  more, while the incorrect words were spread over the whole range (191 of 2,268 below 5).
- The threshold with the best balance (maximum of mean of "correct kept" and "wrong removed") was **90**: it flags
  84.9% of the wrong words while flagging 5.6% of the correct ones.
- If losing correct words is costly (e.g. you only want to highlight words for review), 60-70 is the practical range:
  it keeps 98.6-99.2% of correct words and still catches 54-65% of the wrong ones.
- Even at conf >= 95, 191 wrong words remained (8% of all wrong words): high confidence is not a guarantee.

## Limits
Synthetic pages, one degradation at a time; fixed preprocessing parameters (tuned parameters may change the ranking).
