#!/usr/bin/env python3
"""Paired prompt-reading test: both binaries stay loaded, requests alternate A B, B A, ... so machine drift hits both. One changing first
word per request (nothing is cached). Usage: ab_pairs.py <model.gguf> <out.json> <label=binary> <label=binary> [pairs]"""
import json, os, re, signal, statistics, subprocess, sys, tempfile, time, urllib.request
MODEL, OUT = sys.argv[1:3]
bins = [(l, os.path.abspath(b)) for l, b in (a.split('=', 1) for a in sys.argv[3:5])]
N = int(sys.argv[5]) if len(sys.argv) > 5 else 12
TXT = ' '.join(['The quick brown fox jumps over the lazy dog near the old stone bridge.'] * 55)
srv = {}
RE = r'Processed:\d+ in [\d.]+s \(([\d.]+)T/s\)'
try:
    for i, (label, b) in enumerate(bins):
        log = tempfile.NamedTemporaryFile('w+', suffix='.log', delete=False).name
        p = subprocess.Popen([b, '--model', MODEL, '--contextsize', '4096', '--threads', '4', '--port', str(5081 + i), '--skiplauncher', '--nofastforward'],
                             stdout=open(log, 'wb'), stderr=subprocess.STDOUT, **({} if os.name == 'nt' else {'start_new_session': True}))
        srv[label] = (p, 5081 + i, log)
    for p, port, _ in srv.values():
        for _ in range(120):
            try:
                urllib.request.urlopen(f'http://127.0.0.1:{port}/api/v1/model', timeout=2); break
            except Exception:
                time.sleep(0.5)

    def ask(label, k):
        d = json.dumps({'prompt': f'Item {k}. {TXT}', 'max_length': 1, 'temperature': 0.01, 'top_k': 1}).encode()
        urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{srv[label][1]}/api/v1/generate', d, {'Content-Type': 'application/json'}), timeout=120).read()
    names = [l for l, _ in bins]
    for k in range(N + 1):  # pair 0 is a warm-up
        for l in (names if k % 2 == 0 else names[::-1]):
            ask(l, k)
    time.sleep(1)
    v = {l: [float(x) for x in re.findall(RE, open(srv[l][2], errors='replace').read())][-N:] for l in names}
finally:
    for p, _, _ in srv.values():
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True) if os.name == 'nt' else os.killpg(p.pid, signal.SIGTERM)
a, b = names
r = [y / x for x, y in zip(v[a], v[b])]
res = {'model': os.path.basename(MODEL), 'threads': 4, 'pairs': N, 'prompt_tok_s': v, 'median': {l: statistics.median(v[l]) for l in names},
       'ratio': f'{b} / {a}', 'ratios': [round(x, 3) for x in r], 'ratio_median': round(statistics.median(r), 3), 'pairs_slower': sum(x < 1 for x in r)}
json.dump(res, open(OUT, 'w'), indent=1)
print(json.dumps(res))
