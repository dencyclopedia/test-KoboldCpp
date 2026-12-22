#!/usr/bin/env python3
"""What changed 5.5.4 -> 5.5.5 (same models, same flags): reads results/per_image.csv (runs 555-standard and 554-standard)
and writes results/compare_555_vs_554_groups.csv (mean CER per group, both engines) and
results/compare_555_vs_554_images.csv (every image whose output text differs, with both CERs).
Usage: python3 bench/accuracy/compare_555_vs_554.py"""
import csv
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
rows = list(csv.DictReader(open(RES / "per_image.csv", encoding="utf-8")))
by = {(r["run"], r["id"]): r for r in rows}
ids = sorted({r["id"] for r in rows if r["run"] == "555-standard"})
f = lambda x: float(x)  # noqa: E731
changed, groups = [], defaultdict(list)
for i in ids:
    a, b = by[("555-standard", i)], by[("554-standard", i)]
    t5 = (RES / "raw" / "555-standard" / (i + ".txt")).read_text(encoding="utf-8")
    t4 = (RES / "raw" / "554-standard" / (i + ".txt")).read_text(encoding="utf-8")
    same = t5 == t4
    d = f(a["cer"]) - f(b["cer"])
    verdict = "identical" if same else ("better" if d < -1e-9 else "worse" if d > 1e-9 else "different-text-same-CER")
    if not same:
        changed.append(dict(id=i, set=a["set"], dpi=a["dpi"], size_pt=a["size_pt"], font=a["font"], level=a["level"],
                            cer_554=b["cer"], cer_555=a["cer"], delta_cer=round(d, 5), wer_554=b["wer"], wer_555=a["wer"], verdict=verdict))
    keys = {"all": "all", "set:" + a["set"]: 0}
    for g in ("all", f"set={a['set']}", f"set={a['set']} size_pt={a['size_pt']} dpi={a['dpi']}" if a["set"] == "clean" else f"set=degraded level={a['level']}"):
        groups[g].append((a, b, verdict))
out = []
for g, v in groups.items():
    n = len(v)
    out.append(dict(group=g, n=n, cer_mean_554=sum(f(b["cer"]) for _, b, _ in v) / n, cer_mean_555=sum(f(a["cer"]) for a, _, _ in v) / n,
                    wer_mean_554=sum(f(b["wer"]) for _, b, _ in v) / n, wer_mean_555=sum(f(a["wer"]) for a, _, _ in v) / n,
                    identical=sum(x[2] == "identical" for x in v), better=sum(x[2] == "better" for x in v),
                    worse=sum(x[2] == "worse" for x in v), different_same_cer=sum(x[2] == "different-text-same-CER" for x in v)))
for p, rs in (("compare_555_vs_554_groups.csv", out), ("compare_555_vs_554_images.csv", changed)):
    with open(RES / p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rs[0]))
        w.writeheader()
        for r in rs:
            w.writerow({k: (round(v, 5) if isinstance(v, float) else v) for k, v in r.items()})
tot = out[0]
print(tot)
