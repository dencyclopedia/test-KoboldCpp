# Python OCR throughput: per call vs multiprocessing vs tesserocr vs one multi-page call

- **Run:** GitHub Actions `ubuntu-24.04`, Intel Xeon 6975P-C, 4 vCPU — run
  46119392458, 2026-11-28 (5.5.4 results from run 44311512745 on an AMD EPYC 7763 runner are in `results-5.5.4/`; different CPUs, so not an engine comparison) (`results/meta.json`, `results/throughput.json`).
- Tesseract 5.5.5 (built from tag; the tesserocr 2.13.0 wheel bundles its own 5.5.4), `eng` tessdata_fast, pytesseract 0.3.13, tesserocr 2.13.0 (PyPI wheel).
- **Input (synthetic):** the 10 images of `bench/bindings/make_images.py` (2481×1170 px, 300 DPI) repeated 3× = **30 images**
  per run. Median of 5 runs after 1 warm-up; min/max in the JSON. Pool start-up is inside the timing.
- `python3 run_throughput.py IMGDIR results/throughput.json --runs 5` (`OMP_THREAD_LIMIT=1` unless the row says unset;
  every strategy gets a 600 s budget).

## Results

| Strategy (30 images) | images/s | median s | CER (first 10) |
|---|---|---|---|
| pytesseract per call (loop) | 1.734 | 17.3 | 0.631 % |
| pytesseract + `multiprocessing.Pool(1)` | 1.741 | 17.2 | 0.631 % |
| pytesseract + `Pool(2)` | 3.278 | 9.2 | 0.631 % |
| pytesseract + `Pool(4)` | 4.804 | 6.2 | 0.631 % |
| tesserocr, one `PyTessBaseAPI` reused | 3.057 | 9.8 | 0.861 % |
| **tesserocr, `Pool(4)`, one API per worker** | **7.640** | 3.9 | 0.861 % |
| pytesseract on one multi-page TIFF (one call) | 3.196 | 9.4 | 0.566 % |
| tesseract CLI on one multi-page TIFF | 3.223 | 9.3 | 0.566 % |
| tesseract CLI on an image list | 3.037 | 9.9 | 0.566 % |
| pytesseract per call, `OMP_THREAD_LIMIT` unset | 1.664 | 18.0 | 0.631 % |
| pytesseract + `Pool(4)`, `OMP_THREAD_LIMIT` unset | **did not finish** | stopped at the 600 s budget, no timed run completed | – |

## Key findings

- A per-call pytesseract loop managed **1.73 images/s**; reusing one tesserocr API **3.06** (1.8×); a Pool(4) of
  pytesseract **4.80** (2.8×); **tesserocr with one API per worker in a Pool(4): 7.64 images/s (4.4×)**.
- One multi-page TIFF in a single call (3.20/s) beat the per-call loop by 1.8× — the saving is the per-call process
  start and model load (~64 ms per call, see `../bindings`).
- **Pool(4) with `OMP_THREAD_LIMIT` unset did not finish 30 images in 600 s**, while the same pool with
  `OMP_THREAD_LIMIT=1` did 30 images in 6.2 s: four tesseract processes each starting one OpenMP thread per core
  oversubscribe the 4 vCPUs badly. A single sequential process was unaffected (1.664 vs 1.734 img/s).
- pytesseract's per-call path (PIL image → temporary file) loses the 300-DPI tag, which changed the text on 2 of 10
  images (CER 0.631 % vs 0.566 % with 5.5.5); passing the TIFF path directly did not.
- Forking a `multiprocessing` pool *after* the parent process had used tesserocr hung the first Actions run
  (fork after OpenMP initialisation); the tesserocr pool uses the `spawn` start method.

## Claims on the live /python/ page

| Claim | Result |
|---|---|
| pytesseract spawns a process per call — slow in loops | **Confirmed**: 1.73 img/s; ~64 ms overhead per call |
| Batch into a multi-page TIFF: one process for many pages | **Confirmed**: 3.20 img/s (1.8×) |
| multiprocessing uses all cores | **Confirmed** with `OMP_THREAD_LIMIT=1` (4.80 img/s with 4 workers); **without it, Pool(4) did not finish** |
| tesserocr for high-volume in-process | **Confirmed**: 3.06 img/s single process, 7.64 img/s with Pool(4) |

## What changed 5.5.4 -> 5.5.5
Every strategy was faster in images/s (e.g. per-call loop 1.255 -> 1.734, tesserocr Pool(4) 6.039 -> 7.640) but the runner CPU changed (AMD EPYC 7763 -> Intel Xeon 6975P-C), so this is not attributable to the engine. CER on the first 10 images: CLI/TIFF paths 0.861 % -> 0.566 %, pytesseract per call 1.069 % -> 0.631 %; tesserocr (wheel, still 5.5.4) 0.861 % unchanged. `Pool(4)` with `OMP_THREAD_LIMIT` unset again did not finish in 600 s.
