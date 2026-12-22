# TesseractOCR 5.5.10 on Linux x64: does the quickstart run without symlinks?

Backs the box in the Linux section of <https://tesseractocr.org/csharp/> and the NuGet figures in its package table.

## Question
Our 17 Nov 2026 tests (`Tesseract` 5.2.0, `TesseractOCR` 5.5.2) needed three symlinks on Linux because those packages ship Windows DLLs only. `TesseractOCR` 5.5.4+ ships Linux libraries. Does the plain quickstart work now, on a machine with no system Tesseract or Leptonica?

## Result (one run, 2026-12-19)
- Yes. A fresh project with `TesseractOCR` 5.5.10 + `TesseractOCR.Languages.English` 1.0.0 built (0 errors, 3 warnings) and ran. **No symlinks** in the build output (`results/raw/symlinks-in-output.txt` is empty), **no tesseract / libtesseract / liblept packages** on the machine (`results/session.txt`).
- `clean.png` (synthetic, 1400×300): both lines read exactly; `MeanConfidence` 0.95.
- `receipt.jpg` (the receipt used elsewhere on the page, a noisy photo-style image): `MeanConfidence` 0.73, text with errors (see `results/run-output.txt`). This is a check that the engine runs, **not an accuracy test**: one run, two images, no ground truth.
- The 3 build warnings are all the same message: `Microsoft.Extensions.*` / `System.Diagnostics.DiagnosticSource` 11.0.1, which `TesseractOCR` 5.5.10 depends on, "doesn't support net8.0 and has not been tested with it" (`results/raw/dotnet-build.log`). It still built and ran.
- `libtesseract.so.5` links 56 shared libraries, all resolved on this machine, 0 "not found" (`results/raw/ldd-libtesseract.txt`, packages in `ldd-packages.txt` and versions in `ldd-package-versions.txt`). They include libarchive, libcurl, libpng, libjpeg, libtiff, libwebp, libgif, OpenJPEG, libgomp and ICU. None of them were installed by the .NET SDK install (`results/raw/apt-history-commands.txt`): they were already in this container image. **We did not test a minimal image**, where some may be missing.

## Not tested
`TesseractOCR` 5.5.11 (released 2026-12-20, the day after this run, adds Alpine/musl x64 and ARM64 runtimes), Windows, macOS, Linux ARM64, Alpine/musl, .NET 9/10, a minimal container, accuracy, speed. **No timings are published from this run**: it ran in a development container, and the lab rule is that speed figures come only from GitHub Actions runners.

## Machine
Development container, Ubuntu 24.04.5 LTS, kernel 6.18.44, x86_64, Intel Xeon @ 2.10 GHz (4 logical CPUs, 15 GiB), .NET SDK 8.0.134 from Ubuntu's `dotnet-sdk-8.0`. See `results/machine.txt`.

## Files
| Path | What |
|---|---|
| `run.sh` | the whole test: machine facts, image creation, nupkg download + file lists, build, run, `ldd`. |
| `session.sh` | re-runs the visible part as one terminal session into `results/session.txt` (needs `run.sh` first). |
| `fetch_nuget.sh` | saves the raw NuGet API answers behind the package-table numbers. |
| `inputs/` | the two images exactly as given to the engine (`clean.png`, `receipt.jpg`; SHA-256 in `results/input-sha256.txt`). |
| `make_clean_image.py` | creates the synthetic test image (Liberation Sans 40 px, black on white). |
| `project/` | the test program (`Program.cs`, `linuxtest.csproj`): the README quickstart, one engine per image. |
| `make_screenshots.js` | draws `results/*.txt` as the PNGs in `screenshots/` (text is read and drawn, never edited). |
| `results/` | `machine.txt`, `input-sha256.txt`, `input-info.txt`, `run-output.txt`, `session.txt`, `raw/` (nuspec, build log, `ldd`, file lists and SHA-256 of the native files and `eng.traineddata`, apt history), `nuget/` (API answers). |
| `screenshots/` | raw, unbranded PNGs. **They are renders of the captured text files, not captures of a live terminal window.** |

## NuGet data (`results/nuget/`, fetched 2026-12-20T09:35Z)
Version list and publish dates: `versions-published.tsv`; downloads and authors: `search-tesseractocr.json`, `search-tesseract.json` (at that time `TesseractOCR` 916,696, `Tesseract` 11,865,970). Download counts change daily. The `authors` field read "Charles Weld & Kees van Spelde" up to 5.5.4 and "Kees van Spelde" from 5.5.5.
Which package version first contains which native files (from the `.nupkg` itself): Linux x64/ARM64 from 5.5.4, macOS x64/ARM64 from 5.5.6, Windows ARM64 from 5.5.4, Alpine/musl x64 and ARM64 from 5.5.11 (`results/raw/package-native-files-*.txt`; 5.5.11 was added on 2026-12-20).

## Not committed
`work/` (downloaded `.nupkg` files, 9–24 MB each), `project/bin`, `project/obj`. `run.sh` recreates them.
