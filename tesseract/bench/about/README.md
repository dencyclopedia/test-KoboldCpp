# Checks for tesseractocr.org/about/: release dates and "does Tesseract phone home?"

```sh
sudo bash bench/about/run.sh   # unshare -n needs root
```
1. **Release history**: `results/tags.tsv` = every tag of github.com/tesseract-ocr/tesseract with its date
   (annotated tags: tagger date; lightweight tags: commit date), from a `--filter=tree:0` clone. No API.
2. **Offline OCR** (development container, Tesseract 5.5.5 (re-run 2026-11-28; 5.5.4 results in `results-5.5.4/`), Ubuntu 24.04.5, strace 6.8):
   - `results/offline-run.txt`: `unshare -n` (no network: loopback only, DNS fails) then OCR of a receipt: exit 0, full text.
   - `results/strace-network.txt`: `strace -f -e trace=network` of a normal run: **empty** (0 network syscalls).
   - `results/strace-files-opened.txt`: the 26 files the run opened (libraries, eng.traineddata, image, output).
   - `results/strace-summary.txt`: syscall counts.

## Tesseract 5.5.5 release date (verified from git)
Tag `5.5.5` is an annotated tag (object `9a4ea512...`) pointing at commit `4292f6890aa86ef64eba32090358f40f69dd6d28`
("Create new release 5.5.5"). Tagger date 2026-11-26T18:08:01+01:00, commit date 2026-11-26T18:02:30+01:00, author date 2026-11-26T17:51:38+01:00:
the release is **26 November 2026** (the GitHub release page shows "26 Nov" without a year). `results/tags.tsv` now has the line `5.5.5 tag 2026-11-26`.
For comparison 5.5.4 is 2026-10-28, 5.5.3 2026-07-24, 5.5.2 2025-12-26.

## What changed 5.5.4 -> 5.5.5
- Offline OCR: still exit 0 with the full receipt text; `strace -e trace=network` still **0** network syscalls; the run still opens **26** files, the same list
  (paths apart). Nothing about the "does not phone home" claim changed. `results/tags.tsv` gained the 5.5.5 line; everything else in `results/` differs only in
  version string, date and syscall counts.

Limits: Linux CLI build only; Windows/macOS builds and wrappers were not traced.
