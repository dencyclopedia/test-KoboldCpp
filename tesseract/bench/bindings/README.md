# Same 10 images through 9 Tesseract bindings

- **Run:** GitHub Actions `ubuntu-24.04`, Intel Xeon 6975P-C, 4 vCPU — run
  46119392458, 2026-11-28 (`results/meta.json`). The 5.5.4 results (run 44311512745 on an AMD EPYC 7763 runner)
  are kept in `results-5.5.4/`; the two runs used different CPUs, so timing differences between them are not engine differences.
- **Engine:** Tesseract 5.5.5 built from the tag (`../train/build-tesseract.sh`), system Leptonica 1.82.0,
  `eng` from tessdata_fast (pinned). `OMP_THREAD_LIMIT=1` everywhere.
- **Images (synthetic):** `make_images.py` — 10 × 2481×1170 px, 300 DPI, Liberation Serif 11 pt with seeded scan
  noise (*Pride and Prejudice*, public domain) + `tiny.png` (one word, 420×90 px) for per-call overhead.
- **Protocol** (every harness): init once, 1 warm-up, 20 calls on `tiny.png` (per-call overhead), one pass whose
  text is compared, then 5 timed passes over the 10 images (images/s = 10 / median pass). Peak RSS = GNU
  `time -v` max RSS of the harness process (for CLI/pytesseract: the largest single process). Identity = exact
  bytes vs `tesseract img stdout` with the same model and PSM; "normalised" = after `tools/metrics.normalize`.
- Harnesses: `python/harness.py` (CLI via subprocess, pytesseract, tesserocr), `cpp/harness.cpp` (TessBaseAPI),
  `go/main.go` (gosseract v2.4.1), `java/` (Tess4J, Maven), `dotnet/` (NuGet Tesseract 5.2.0, .NET 8),
  `node/harness.js` (tesseract.js 7.0.0). Driver: `run_bindings.py`; tables: `summarize.py`.

## Results (`results/bindings.json`)

| Binding | PSM | Engine (as reported) | Init s | Per-call ms (tiny img, median) | Images/s (10 imgs) | Peak RSS MB | CER | Identical to CLI (bytes / normalised) |
|---|---|---|---|---|---|---|---|---|
| tesseract-cli | default | tesseract 5.5.5 | – | 64.45 | 2.524 | 52.9 | 0.566 % | (reference) |
| pytesseract | default | 5.5.5 | – | 64.53 | 1.725 | 52.9 | 0.631 % | 7/10 / 7/10 |
| tesserocr-wheel | default | tesseract 5.5.4 / leptonica-1.87.0 | 0.0496 | 4.31 | 3.087 | 59.4 | 0.861 % | 5/10 / 5/10 |
| cpp-tessbaseapi | default | 5.5.5 | 0.0514 | 3.9 | 3.406 | 54.2 | 1.792 % | 0/10 / 0/10 |
| gosseract | default | 5.5.5 | 0.0561 | 3.94 | 3.393 | 55.7 | 1.792 % | 0/10 / 0/10 |
| tess4j | default | system libtesseract via JNA | 0.2201 | 49.15 | 2.82 | 220.6 | 1.792 % | 0/10 / 0/10 |
| dotnet-tesseract | default | 5.5.5 | 0.0989 | 4.52 | 3.016 | 93.9 | 0.566 % | 10/10 / 10/10 |
| tesseractjs-localmodel | default | 7.0.0 | 0.1757 | 8.07 | 2.053 | 224.4 | 1.707 % | 0/10 / 0/10 |
| tesseractjs-cdnmodel | default | 7.0.0 | 0.2843 | 11.74 | 1.403 | 218.6 | 1.893 % | 0/10 / 0/10 |
| tesserocr-source-5.5.5 | default | tesseract 5.5.5 / leptonica-1.82.0 | 0.0507 | 4.46 | 3.06 | 69.2 | 0.566 % | 10/10 / 10/10 |
| tesseract-cli-tjsmodel | default | tesseract 5.5.5 | – | 67.62 | 2.144 | 55.9 | 0.460 % | 0/10 / 0/10 |
| tesseract-cli | 3 | tesseract 5.5.5 | – | 61.59 | 2.555 | 53.0 | 0.566 % | (reference) |
| pytesseract | 3 | 5.5.5 | – | 62.15 | 1.739 | 53.0 | 0.631 % | 7/10 / 7/10 |
| tesserocr-wheel | 3 | tesseract 5.5.4 / leptonica-1.87.0 | 0.0493 | 4.22 | 3.127 | 59.5 | 0.861 % | 5/10 / 5/10 |
| cpp-tessbaseapi | 3 | 5.5.5 | 0.0504 | 4.43 | 3.068 | 54.5 | 0.566 % | 10/10 / 10/10 |
| gosseract | 3 | 5.5.5 | 0.0574 | 3.88 | 3.467 | 70.2 | 1.792 % | 0/10 / 0/10 |
| tess4j | 3 | system libtesseract via JNA | 0.21 | 48.05 | 2.74 | 222.8 | 0.631 % | 7/10 / 7/10 |
| dotnet-tesseract | 3 | 5.5.5 | 0.0958 | 4.47 | 3.053 | 94.1 | 0.566 % | 10/10 / 10/10 |
| tesseractjs-localmodel | 3 | 7.0.0 | 0.1586 | 9.08 | 1.947 | 237.8 | 0.821 % | 6/10 / 6/10 |
| tesseractjs-cdnmodel | 3 | 7.0.0 | 0.2709 | 12.42 | 1.358 | 257.2 | 0.598 % | 2/10 / 2/10 |
| tesserocr-source-5.5.5 | 3 | tesseract 5.5.5 / leptonica-1.82.0 | 0.0507 | 4.45 | 3.046 | 69.2 | 0.566 % | 10/10 / 10/10 |
| tesseract-cli-tjsmodel | 3 | tesseract 5.5.5 | – | 69.62 | 2.128 | 55.9 | 0.460 % | 0/10 / 0/10 |
| gosseract | 3var | 5.5.5 | 0.0571 | 4.47 | 3.032 | 56.2 | 0.566 % | 0/10 / 10/10 |

`default` = each binding's own default page-segmentation mode; `3` = PSM 3 set explicitly. `tesseract-cli-tjsmodel` = the
CLI run with tesseract.js's CDN model, the reference for `tesseractjs-cdnmodel`.

## Key findings

- **Per-call overhead:** CLI wrappers pay a process start + model load on every call: **~64 ms** per call on a
  one-word image (CLI 64 ms, pytesseract 65 ms). In-process bindings that keep the engine: **3.9–4.5 ms**
  (tesserocr, C++, gosseract, .NET); tesseract.js 8.1 ms (local model) / 11.7 ms (CDN model).
  **Tess4J 49 ms** — `Tesseract.doOCR(File)` initialises and frees the engine on every call.
- **Throughput (10 images, 1 thread):** tesserocr 3.09 img/s, C++ 3.41, gosseract 3.39, .NET 3.02, Tess4J 2.82,
  CLI 2.52, tesseract.js 2.05 (local fast model) / 1.40 (CDN model), pytesseract **1.73**.
- **Peak RSS:** CLI/pytesseract ~53 MB, C++ 54 MB, gosseract 56 MB, tesserocr 59–69 MB, .NET 94 MB,
  **Tess4J 221 MB, tesseract.js 219–257 MB**.
- **Not every binding gives the CLI's text.**
  - The C++ API's default page-segmentation mode is **PSM 6** (single block), not the CLI's 3. C++ TessBaseAPI,
    gosseract and Tess4J therefore differ from the CLI on 10/10 images by default (CER 1.792 % vs 0.566 %).
    With PSM 3 set, C++ is byte-identical (10/10).
  - **gosseract: `SetPageSegMode()` before the first `Text()` is silently lost** (gosseract initialises lazily and
    `Init` resets it): still 0/10 with PSM 3. Setting it with `SetVariable("tessedit_pageseg_mode", "3")` works:
    identical after normalisation 10/10 (bytes differ only because gosseract trims the trailing newline).
  - **pytesseract** (PIL image in) and **Tess4J** (BufferedImage) lose the PNG's 300-DPI tag, so Tesseract
    estimates the resolution: 7/10 identical, CER 0.631 % vs 0.566 % (same in both PSM settings for pytesseract).
  - tesserocr built from source against 5.5.5 + Leptonica 1.82 and **.NET** (default `Auto` = PSM 3) were byte-identical to the CLI, 10/10.
  - **tesserocr wheel (bundles 5.5.4 + Leptonica 1.87.0): only 5/10 identical to the 5.5.5 CLI** (CER 0.861 % vs 0.566 %). With 5.5.4 as the CLI it was 10/10: the wheel's engine version now differs from the CLI's.
  - **tesseract.js 7.0.0** runs a WebAssembly build reported as `5.1.0-288-g2a9c1` (string in
    `tesseract-core-simd-lstm.wasm`), not 5.5.5: with the same fast model and PSM 3, 6/10 identical; with its
    default CDN model (`@tesseract.js-data/eng/4.0.0_best_int`) vs the CLI with that same file, 2/10 (was 7/10 with the 5.5.4 CLI).
    Its default PSM gives different text again (0/10).
- **.NET on Linux:** the NuGet package (5.2.0, 2022) ships only Windows DLLs (`leptonica-1.82.0.dll`,
  `tesseract50.dll`). Without the fix it throws `System.DllNotFoundException: Failed to find library
  "libleptonica-1.82.0.so" for platform x64.` (`results/build/dotnet-before-symlinks.log`). The symlink fix from the
  /csharp/ page (`libleptonica-1.82.0.so → liblept.so.5`, `libtesseract50.so → libtesseract.so.5`, `libdl.so`)
  worked — here pointing at **libtesseract 5.5.5**, and `engine.Version` reports `5.5.5`.
- **Tess4J:** the newest release, **5.16.0, fails on Ubuntu 24.04**: `java.lang.UnsatisfiedLinkError: Error looking up
  function 'pixAddMultipleBlackWhiteBorders': /lib/x86_64-linux-gnu/liblept.so.5: undefined symbol: ...`
  (`results/build/tess4j-5.16.0-run.log`); 5.15.0 fails the same way (dev container); **5.14.0 works** and is the
  version measured. The 5.16.0 jars bundle only Windows DLLs (`libtesseract551.dll`, `libleptonica1850.dll`).

## Versions matrix (`results/versions.json`, from the registry APIs)

| Package | Registry | Latest | Released | Licence |
|---|---|---|---|---|
| tesseract (C++ engine, TessBaseAPI) | GitHub releases | 5.5.5 | 2026-11-26 | Apache-2.0 |
| pytesseract | PyPI | 0.3.13 | 2024-08-16 | Apache License 2.0 |
| tesserocr | PyPI | 2.13.0 | 2026-11-12 | MIT |
| tesseract.js | npm | 7.0.0 | 2025-12-15 | Apache-2.0 |
| tesseract.js-core | npm | 6.1.2 | 2025-12-15 | Apache-2.0 |
| tess4j | Maven Central | 5.16.0 | 2025-06-08 | Apache License 2.0 |
| gosseract | Go module proxy | v2.4.1 | 2023-09-06 | MIT |
| Tesseract (.NET NuGet) | NuGet | 5.2.0 | 2022-11-30 | Apache-2.0 |
| ocrmypdf | PyPI | 17.14.2 | 2026-11-16 | MPL-2.0 |

| Binding | Tesseract it uses | Notes |
|---|---|---|
| pytesseract 0.3.13 | the installed CLI (5.5.5 here) | CLI wrapper |
| tesserocr 2.13.0 (PyPI wheel) | **bundled 5.5.4 + Leptonica 1.87.0** | manylinux wheel; source build links the system lib |
| tesseract.js 7.0.0 (+ core 7.0.0) | **WASM `5.1.0-288-g2a9c1`** | npm `latest` tag of tesseract.js-core is 6.1.2, but tesseract.js 7.0.0 installs core 7.0.0; model from jsDelivr |
| Tess4J 5.14.0 (5.16.0 latest) | system libtesseract via JNA (5.5.5 here) | the 5.16.0 jars bundle only Windows DLLs (`libtesseract551.dll`, `libleptonica1850.dll`) |
| gosseract v2.4.1 | system libtesseract via cgo (5.5.5) | |
| Tesseract .NET 5.2.0 | Windows DLLs `tesseract50` / Leptonica 1.82.0; on Linux whatever the symlinks point at | |
| TessBaseAPI | 5.5.5 | |

## Claims on the live /libraries/ page

| Claim | Result |
|---|---|
| Native bindings avoid per-call process startup / are faster | **Confirmed**: ~4 ms vs ~64 ms per call; 3.0–3.4 vs 2.5 img/s (CLI) and 1.73 (pytesseract) |
| Tess4J is an in-process speed option | **Partly refuted**: `doOCR` re-initialises per call (49 ms); 221 MB RSS |
| .NET: "package (5.2.0) only bundles Windows DLLs", `DllNotFoundException ... libleptonica-1.82.0.so`, symlink fix | **Confirmed** verbatim; fix works |
| Only tesseract.js bundles its own engine | **Not quite**: the tesserocr wheel also bundles Tesseract 5.5.4 (+ Leptonica 1.87) |
| The same image gives the same text in every language | **Refuted** with defaults: PSM defaults and lost DPI change the output (above) |

## What changed 5.5.4 -> 5.5.5
- Text (CER of the CLI reference on the 10 images): **0.861 % -> 0.566 %** (better); C++/gosseract/Tess4J default-PSM output 1.594 % -> 1.792 % (worse, same 0/10 mismatch); pytesseract 1.069 % -> 0.631 %.
- Identity: pytesseract 8/10 -> 7/10, **tesserocr wheel 10/10 -> 5/10** (it still bundles 5.5.4), tesseract.js CDN model vs CLI 7/10 -> 2/10; source-built tesserocr and .NET still 10/10.
- Timings changed a lot (per call ~101 -> ~64 ms, images/s 1.72 -> 2.52 for the CLI) but the runner CPU also changed (AMD EPYC 7763 -> Intel Xeon 6975P-C): not attributable to the engine.
- Versions matrix: the C++ engine row now reads 5.5.5, released 2026-11-26.
