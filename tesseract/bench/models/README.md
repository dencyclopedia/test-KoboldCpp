# tessdata_fast vs tessdata (standard) vs tessdata_best, and OEM 0/1/2/3

Does the bigger model read better, and does the legacy engine still help? Tesseract 5.5.5 (re-run 2026-11-28; 5.5.4 results in `results-5.5.4/`), accuracy only
(speed per model is measured on GitHub Actions: `bench/accuracy/results/timing/timing-models.csv`).

## Method
- Engine: Tesseract 5.5.5 built from source (`/opt/tess555/bin/tesseract`, tag `5.5.5`), Leptonica 1.82.
- Models, pinned: tessdata_fast `87416418`, tessdata `ced78752`, tessdata_best `e12c65a9` (full hashes in `results/meta.json`).
- Images (from `corpus/manifest.json`, all synthetic):
  - `eng-clean`: 18 clean pages, 12 pt, 300 DPI, 6 fonts x 3 passages
  - `eng-degraded`: 32 pages, 4 bases x 8 levels (none, blur sigma 2, noise sigma 30, JPEG q50, skew 3 deg, 75% lighting gradient, low contrast ink 150/paper 190, phone photo level 1)
  - `eng-receipt`: 10 clean receipts
  - other languages: 2 UDHR pages each for deu, fra, rus, chi_sim, ara, hin
- Command: `tesseract <image> stdout --tessdata-dir <model dir> -l <lang> --oem <0|1|2|3> --psm 3`, `OMP_THREAD_LIMIT=1`.
  fast/best with `--oem 0` were tried on the clean pages only, to record the error.
- CER/WER: `tools/metrics.py`. Means are per-image means.

```sh
python3 bench/models/run.py
```
Outputs: `results/summary.csv`, `results/per_image.csv`, `results/raw/<model>-oem<N>/...` (every output text).

## Results (mean CER, OEM 1, PSM 3)

| group | n | fast | standard | best |
|---|---|---|---|---|
| eng clean pages | 18 | 0.07% | 0.07% | 0.07% |
| eng degraded pages | 32 | 3.06% | 3.14% | 3.13% |
| eng receipts | 10 | 17.76% | 18.27% | 18.28% |
| deu | 2 | 0.00% | 0.00% | 0.00% |
| fra | 2 | 0.36% | 0.39% | 0.27% |
| rus | 2 | 0.18% | 0.18% | 0.18% |
| hin | 2 | 0.66% | 0.65% | 0.65% |
| ara | 2 | 1.21% | 1.21% | 1.98% |
| chi_sim | 2 | 3.69% | 91.82% | 72.65% |

OEM with tessdata (standard), mean CER:

| group | OEM 0 legacy | OEM 1 LSTM | OEM 2 legacy+LSTM | OEM 3 default |
|---|---|---|---|---|
| eng clean | 0.41% | 0.07% | 0.09% | 0.09% |
| eng degraded | 3.44% | 3.14% | 3.15% | 3.15% |
| eng receipts | 19.62% | 18.27% | 18.31% | 18.31% |
| rus | 3.45% | 0.18% | 0.87% | 0.87% |
| fra | 0.87% | 0.39% | 0.32% | 0.32% |
| ara, hin | error | 1.21%, 0.65% | error | 1.21%, 0.65% |

## Key findings
- On English, the three model sets were practically tied: clean pages 0.07% CER for fast, standard and best; degraded
  pages 3.06% (fast), 3.14% (standard), 3.13% (best); receipts 17.76%, 18.27%, 18.28% (Tesseract 5.5.5, OEM 1, PSM 3).
  On this corpus, tessdata_best did not buy English accuracy.
- With 5.5.5 tessdata_best no longer helps Arabic: fast and standard now give 1.21% (best 1.98%; 5.5.4 gave 2.57% and 2.69%). tessdata_best still helps French slightly (0.27% vs 0.36% / 0.39%).
- Chinese (chi_sim): 3.69% CER with fast but 91.82% with standard and 72.65% with best. Standard and best put a space
  between most Chinese characters; fast did not. See bench/languages (CER with whitespace removed, and
  `-c preserve_interword_spaces=1`) for how much of this is spacing.
- The legacy engine (OEM 0) was worse than LSTM everywhere it ran: English clean 0.41% vs 0.07%, Russian 3.45% vs 0.18%.
- OEM 3 ("default") with tessdata (standard) gave byte-identical output to OEM 2 (legacy+LSTM) on all 60 English
  images, not to OEM 1: with the standard models, leaving out `--oem` runs the combined engine. Combined mode was
  slightly worse than LSTM-only on English (0.09% vs 0.07% on clean pages) and on Russian (0.87% vs 0.18%); on French it was better than LSTM-only (0.32% vs 0.39%).
- Legacy data is missing from tessdata_fast and tessdata_best entirely, and from tessdata (standard) for ara and hin:
  `--oem 0` / `--oem 2` there fails with "Error: Tesseract (legacy) engine requested, but components are not present in ...".
- Receipts are hard for every model (about 18% CER), mostly because PSM 3 reads the right-aligned price column as a
  separate block, so prices come out away from their item names (see bench/psm for PSM 4/6 on receipts).
- A 75% lighting gradient defeated all models equally (23.7% CER for fast, standard and best).

## What changed 5.5.4 -> 5.5.5 (`results/compare_555_vs_554_summary.csv`)
- Unchanged to two decimals: tessdata_best on every group (ara 1.98%, chi_sim 72.65%, eng 0.07/3.13/18.28%), fast/standard chi_sim, deu, rus, hin, eng clean and eng degraded at OEM 1.
- Better: Arabic with fast 2.57% -> **1.21%** and with standard 2.69% -> **1.21%**; French at OEM 2/3 0.39% -> 0.32%; receipts fast 17.78% -> 17.76%.
- Worse (tiny): standard OEM 2/3 on eng degraded 3.14% -> 3.15% (a few characters). Eng clean at OEM 2/3 0.092% -> 0.087% (displayed 0.09% both).
- OEM 0 (legacy) results, the missing-legacy-data errors and the OEM 2 = OEM 3 identity (60/60 English images) are unchanged in kind.
- Nothing got meaningfully worse in this bench; the one visible change is Arabic with the fast and standard models.

## Limits
Synthetic, rendered pages; 2 pages per non-English language; one run per image (output is deterministic).
