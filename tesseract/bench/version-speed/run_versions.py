#!/usr/bin/env python3
"""Is a newer Tesseract faster? Same machine, same compiler, same models, same 10 images: 5.5.4, 5.5.5 and 5.5.6.
usage: python3 run_versions.py IMGDIR OUTDIR [--passes 7]
One process reads all 10 images (`tesseract list.txt out --psm 3`), OMP_THREAD_LIMIT=1. The versions take turns inside every pass
(order rotates), so a slow moment of the machine hits all of them. One warm-up pass is not counted. Text is compared with the ground truth."""
import argparse, glob, hashlib, json, os, resource, statistics, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools'))
from metrics import cer
a = argparse.ArgumentParser(); a.add_argument('img'); a.add_argument('out'); a.add_argument('--passes', type=int, default=7); a = a.parse_args()
V = ['5.5.4', '5.5.5', '5.5.6']; M = ['tessdata_fast', 'tessdata', 'tessdata_best']
imgs = sorted(glob.glob(os.path.join(a.img, 'img-*.png'))); tmp = os.path.join(a.img, 'work'); os.makedirs(tmp, exist_ok=True); os.makedirs(a.out, exist_ok=True)
env = dict(os.environ, OMP_THREAD_LIMIT='1'); env.pop('TESSDATA_PREFIX', None)
exe = lambda v: f"/opt/tess{v.replace('.', '')}/bin/tesseract"
info = {v: subprocess.run([exe(v), '--version'], capture_output=True, text=True).stdout for v in V}
for v in V: assert info[v].startswith('tesseract ' + v), info[v]
info['ldd'] = {v: [l.strip() for l in subprocess.run(['ldd', exe(v)], capture_output=True, text=True).stdout.splitlines() if 'libtesseract' in l or 'lept' in l] for v in V}
rows = []
for m in M:
    t = {v: [] for v in V}; u = {v: [] for v in V}; res = {}
    for p in range(a.passes + 1):
        for k in range(len(V)):
            v = V[(k + p) % len(V)]
            texts, wall, cpu = [], 0, 0
            lst = os.path.join(tmp, 'list.txt'); open(lst, 'w').write('\n'.join(imgs) + '\n'); o = os.path.join(tmp, 'out')
            r0 = resource.getrusage(resource.RUSAGE_CHILDREN); s = time.perf_counter()
            subprocess.run([exe(v), lst, o, '--tessdata-dir', '/opt/tessdata/' + m, '-l', 'eng', '--psm', '3'], env=env, check=True, capture_output=True)
            wall = time.perf_counter() - s; r1 = resource.getrusage(resource.RUSAGE_CHILDREN); cpu = r1.ru_utime + r1.ru_stime - r0.ru_utime - r0.ru_stime
            if p: t[v].append(round(wall, 3)); u[v].append(round(cpu, 3))
            if v not in res:
                pages = open(o + '.txt', encoding='utf-8').read().split('\f')[:len(imgs)]
                c = [cer(open(i[:-4] + '.gt.txt', encoding='utf-8').read(), x) for i, x in zip(imgs, pages)]
                res[v] = dict(cer_mean=round(sum(c) / len(c), 5), sha=[hashlib.sha256(x.encode()).hexdigest()[:12] for x in pages])
    for v in V:
        med = statistics.median(t[v]); rows.append(dict(model=m, version=v, images=len(imgs), passes=a.passes, median_s=round(med, 3), min_s=min(t[v]), max_s=max(t[v]), cpu_median_s=round(statistics.median(u[v]), 3),
            s_per_image=round(med / len(imgs), 4), images_per_s=round(len(imgs) / med, 3), speed_vs_554=round(statistics.median(t['5.5.4']) / med, 3), all_s=t[v], **res[v],
            same_text_as_554=sum(x == y for x, y in zip(res[v]['sha'], res['5.5.4']['sha']))))
        print({k: x for k, x in rows[-1].items() if k not in ('sha', 'all_s')}, flush=True)
    json.dump(rows, open(os.path.join(a.out, 'speed.json'), 'w'), indent=1)
json.dump(info, open(os.path.join(a.out, 'engines.json'), 'w'), indent=1)
