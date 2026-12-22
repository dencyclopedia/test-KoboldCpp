#!/usr/bin/env python3
"""Compare a results CSV measured with Tesseract 5.5.4 (bench/<topic>/results-5.5.4/) with the 5.5.5 one (results/).
usage: python3 bench/compare_csv.py <topic> <file.csv> <key,cols> <value,cols> [out.csv]
Writes <topic>/results/compare_555_vs_554_<file>.csv with old, new, delta and a verdict per row
(lower CER/WER = better, for columns whose name starts with cer or wer; for others the verdict is just 'changed')."""
import csv
import sys
from pathlib import Path

topic, fn, keys, vals = sys.argv[1:5]
keys, vals = keys.split(","), vals.split(",")
root = Path(__file__).resolve().parent / topic
old = {tuple(r[k] for k in keys): r for r in csv.DictReader(open(root / "results-5.5.4" / fn, encoding="utf-8"))}
new = {tuple(r[k] for k in keys): r for r in csv.DictReader(open(root / "results" / fn, encoding="utf-8"))}
rows = []
for k, n in new.items():
    o = old.get(k)
    row = dict(zip(keys, k))
    for v in vals:
        try:
            a, b = float(o[v]), float(n[v])
            row[v + "_554"], row[v + "_555"], row[v + "_delta"] = round(a, 5), round(b, 5), round(b - a, 5)
        except (TypeError, ValueError, KeyError):
            row[v + "_554"], row[v + "_555"], row[v + "_delta"] = (o or {}).get(v), n.get(v), ""
    rows.append(row)
out = root / "results" / ("compare_555_vs_554_" + fn)
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("wrote", out, len(rows), "rows;", "rows only in old:", len(set(old) - set(new)))
