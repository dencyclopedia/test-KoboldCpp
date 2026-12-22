#!/usr/bin/env python3
"""New Tesseract 5.5.6 options on the lab corpus (accuracy only; deterministic, may run in the dev container).

(a) -c textord_auto_columns=1 vs default on two-column pages (corpus/layout), synthetic three-column pages
    (bench/newopts/images/threecolumn_*, from gen_images.py) and single-column control pages. CER/WER from tools/metrics.py
    against ground truth = columns in order (left to right, each top to bottom).
(b) -c lstm_font_attributes=1 with hOCR and ALTO output on synthetic pages with known bold / italic / underline
    (gen_images.py): which words get <strong>/<em>/<u> (hOCR) or STYLE= (ALTO), compared with the known styles,
    and whether the plain text / CER changes.
(c) Default output unchanged with the options off: byte comparison of output with no -c vs the explicit -c <opt>=0.
Usage: python3 bench/newopts/run.py   (needs bench/newopts/images/ from gen_images.py)
"""
import json
import re
import sys
from html import unescape
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "accuracy"))
import benchlib as B  # noqa: E402

RES = HERE / "results"
IMG = HERE / "images"
COL, FA = "textord_auto_columns", "lstm_font_attributes"


def cmd(image, *c, psm=3, model="standard"):
    extra = []
    for x in c:
        extra += ["-c", x]
    return B.tess_cmd(image, model=model, psm=psm, extra=extra)


def read_gt(p):
    return Path(p).read_text(encoding="utf-8")


def part_a():
    imgs = []  # (group, id, path, gt)
    for e in B.manifest(set="layout", subset="two-column"):
        imgs.append(("two-column (corpus)", e["id"], B.CORPUS / e["image"], B.gt(e)))
    for p in sorted(IMG.glob("threecolumn_*.png")):
        imgs.append(("three-column (synthetic)", p.stem, p, read_gt(p.with_suffix(".gt.txt"))))
    for e in B.manifest(set="clean", dpi=300, size_pt=12, font="DejaVu Serif"):
        imgs.append(("single-column control (corpus clean 300 DPI)", e["id"], B.CORPUS / e["image"], B.gt(e)))
    cfgs = {"default": [], "auto_columns=1": [f"{COL}=1"]}
    rows = []
    for g, id_, p, gt in imgs:
        for psm in (3, 4, 6):
            for name, c in cfgs.items():
                out, err, rc = B.run(cmd(p, *c, psm=psm))
                raw = RES / "raw" / "auto_columns" / f"psm{psm}" / name.replace("=", "") / (id_.replace("/", "_") + ".txt")
                raw.parent.mkdir(parents=True, exist_ok=True)
                raw.write_text(out, encoding="utf-8")
                s = B.score(gt, out)
                rows.append(dict(group=g, id=id_, psm=psm, option=name, cer=s["cer"], wer=s["wer"], out_chars=s["out_chars"],
                                 gt_chars=s["gt_chars"], rc=rc, stderr=err.strip().replace("\n", " | ")[:200]))
    B.write_csv(RES / "auto_columns_per_image.csv", rows)
    # summary per group/psm/option
    summ = []
    keys = sorted({(r["group"], r["psm"], r["option"]) for r in rows})
    for g, psm, o in keys:
        rs = [r for r in rows if (r["group"], r["psm"], r["option"]) == (g, psm, o)]
        summ.append(dict(group=g, psm=psm, option=o, n=len(rs), cer_mean=B.mean(r["cer"] for r in rs), wer_mean=B.mean(r["wer"] for r in rs)))
    B.write_csv(RES / "auto_columns_summary.csv", summ)
    return " ".join(cmd("<image>", f"{COL}=1"))


def hocr_styles(hocr):
    """-> list of (word, set(styles)) from hOCR ocrx_word spans."""
    out = []
    for m in re.finditer(r"<span class='ocrx_word'[^>]*>(.*?)</span>(?=\s*(?:<span|</span))", hocr, re.S):
        inner = m.group(1)
        st = set()
        for tag, name in (("strong", "bold"), ("em", "italic"), ("u", "underline")):
            if f"<{tag}>" in inner:
                st.add(name)
        word = unescape(re.sub(r"<[^>]+>", "", inner))
        out.append((word, st))
    return out


def alto_styles(alto):
    out = []
    for m in re.finditer(r'<String [^>]*?CONTENT="([^"]*)"([^>]*?)/>', alto):
        st = re.search(r'STYLE="([^"]*)"', m.group(0))
        out.append((unescape(m.group(1)), set(st.group(1).split()) if st else set()))
    return out


def truth_set(style):
    return {"regular": set(), "bold": {"bold"}, "italic": {"italic"}, "bolditalic": {"bold", "italic"}, "underline": {"underline"}}[style]


ALTO_MAP = {"bold": "bold", "italics": "italic", "underline": "underline", "bold_italics": "bold-italic"}


def part_b():
    rows, detail = [], []
    for p in sorted(IMG.glob("fmt_*.png")):
        id_ = p.stem
        words = json.loads((IMG / f"{id_}.words.json").read_text(encoding="utf-8"))
        gt = read_gt(p.with_suffix(".gt.txt"))
        res = {}
        for fa in ("0", "1", "none"):
            c = [] if fa == "none" else [f"{FA}={fa}"]
            txt, _, _ = B.run(cmd(p, *c))
            hocr, _, _ = B.run(cmd(p, *c, "tessedit_create_hocr=1", "tessedit_create_txt=0"))
            alto, _, _ = B.run(cmd(p, *c, "tessedit_create_alto=1", "tessedit_create_txt=0"))
            res[fa] = (txt, hocr, alto)
            d = RES / "raw" / "font_attributes" / id_
            d.mkdir(parents=True, exist_ok=True)
            (d / f"fa{fa}.txt").write_text(txt, encoding="utf-8")
            (d / f"fa{fa}.hocr").write_text(hocr, encoding="utf-8")
            (d / f"fa{fa}.alto.xml").write_text(alto, encoding="utf-8")
        # text effect
        s0, s1 = B.score(gt, res["0"][0]), B.score(gt, res["1"][0])
        h1 = hocr_styles(res["1"][1])
        a1 = alto_styles(res["1"][2])
        h0 = hocr_styles(res["0"][1])
        a0 = alto_styles(res["0"][2])
        row = dict(id=id_, words_truth=len(words), cer_off=s0["cer"], cer_on=s1["cer"], wer_off=s0["wer"], wer_on=s1["wer"],
                   txt_identical_on_off=res["0"][0] == res["1"][0],
                   off_equals_no_option_txt=res["0"][0] == res["none"][0], off_equals_no_option_hocr=res["0"][1] == res["none"][1],
                   off_equals_no_option_alto=res["0"][2] == res["none"][2],
                   hocr_words_on=len(h1), alto_words_on=len(a1),
                   hocr_styled_words_off=sum(1 for _, s in h0 if s), alto_styled_words_off=sum(1 for _, s in a0 if s),
                   hocr_styled_words_on=sum(1 for _, s in h1 if s), alto_styled_words_on=sum(1 for _, s in a1 if s))
        # per-style detection if the word counts line up with the truth (compare by position, only when words equal)
        if len(h1) == len(words) and all(w["word"] == hw for w, (hw, _) in zip(words, h1)):
            row["hocr_aligned"] = True
            for style in ("regular", "bold", "italic", "bolditalic", "underline"):
                idx = [i for i, w in enumerate(words) if w["style"] == style]
                row[f"hocr_{style}_n"] = len(idx)
                row[f"hocr_{style}_exact"] = sum(1 for i in idx if h1[i][1] == truth_set(style))
                row[f"hocr_{style}_any_style"] = sum(1 for i in idx if h1[i][1])
        else:
            row["hocr_aligned"] = False
        rows.append(row)
        for w, s in h1:
            detail.append(dict(id=id_, source="hocr", word=w, styles="+".join(sorted(s))))
        for w, s in a1:
            detail.append(dict(id=id_, source="alto", word=w, styles="+".join(sorted(s))))
    # confusion: known style of each word (by position, only on images where the OCR words equal the truth words) vs detected
    conf = {}
    for src in ("hocr", "alto"):
        for p in sorted(IMG.glob("fmt_*.png")):
            words = json.loads((IMG / f"{p.stem}.words.json").read_text(encoding="utf-8"))
            det = [(d["word"], d["styles"]) for d in detail if d["id"] == p.stem and d["source"] == src]
            if len(det) != len(words) or any(w["word"] != dw for w, (dw, _) in zip(words, det)):
                continue
            for w, (_, st) in zip(words, det):
                k = (src, w["style"], st or "none")
                conf[k] = conf.get(k, 0) + 1
    B.write_csv(RES / "font_attributes_confusion.csv", [dict(source=a, known_style=b, detected=c, words=n) for (a, b, c), n in sorted(conf.items())])
    B.write_csv(RES / "font_attributes_per_image.csv", rows, fields=sorted({k for r in rows for k in r}, key=lambda k: (k != "id", k)))
    B.write_csv(RES / "font_attributes_words.csv", detail)
    return rows


def part_c():
    """Default output unchanged: no -c vs explicit =0 for both options, txt/hocr/tsv, on corpus images."""
    imgs = [B.CORPUS / e["image"] for e in B.manifest(set="layout")]
    imgs += [B.CORPUS / e["image"] for e in B.manifest(set="clean", dpi=300, size_pt=12)]
    imgs += [B.CORPUS / e["image"] for e in B.manifest(set="receipt")]
    imgs += [B.CORPUS / e["image"] for e in B.manifest(set="sparse")]
    rows = []
    for p in imgs:
        for fmt, extra in (("txt", []), ("hocr", ["tessedit_create_hocr=1", "tessedit_create_txt=0"]),
                           ("tsv", ["tessedit_create_tsv=1", "tessedit_create_txt=0"])):
            base, _, _ = B.run(cmd(p, *extra))
            off, _, _ = B.run(cmd(p, f"{COL}=0", f"{FA}=0", *extra))
            rows.append(dict(image=str(p.relative_to(B.CORPUS)), format=fmt, identical=base == off))
    B.write_csv(RES / "defaults_unchanged.csv", rows)
    return rows


def main():
    cmds = {"auto_columns": part_a()}
    cmds["font_attributes"] = " ".join(cmd("<image>", f"{FA}=1", "tessedit_create_hocr=1", "tessedit_create_txt=0"))
    rows = part_b()
    c = part_c()
    B.write_meta(RES / "meta.json", cmds, {"note": "synthetic images in bench/newopts/images (gen_images.py); fonts Liberation Serif/Sans (fonts-liberation)"})
    print("defaults identical:", sum(r["identical"] for r in c), "/", len(c))
    for r in rows:
        print(r["id"], "hocr styled", r["hocr_styled_words_on"], "alto styled", r["alto_styled_words_on"], "cer", r["cer_off"], r["cer_on"])


if __name__ == "__main__":
    main()
