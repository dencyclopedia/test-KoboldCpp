#!/usr/bin/env python3
"""How often does a Kokoro voice model start? Each binary alone and with Whisper, several times.
Usage: kokoro_matrix.py <models dir> <out dir> <label=binary> [<label=binary> ...]   (label starting with '1' = expected to be compared by version)"""
import json, os, signal, subprocess, sys, time, urllib.request
M, OUT = (os.path.abspath(a) for a in sys.argv[1:3])
WIN = os.name == 'nt'
os.makedirs(OUT, exist_ok=True)
rows = []
K = ['--nomodel', '--ttsmodel', f'{M}/Kokoro_no_espeak_Q4.gguf']
for label, b in (a.split('=', 1) for a in sys.argv[3:]):
    b = os.path.abspath(b)
    for case, args in (('alone-1', K), ('alone-2', K), ('alone-3', K), ('with-whisper', K + ['--transcribemodel', f'{M}/ggml-tiny.en.bin'])):
        log = os.path.join(OUT, f'kokoro-{label}-{case}.log')
        t = time.time()
        p = subprocess.Popen([b, *args, '--port', '5741', '--threads', '2', '--skiplauncher'], stdout=open(log, 'wb'), stderr=subprocess.STDOUT, **({} if WIN else {'start_new_session': True}))
        ready, speech = False, None
        while time.time() - t < 90 and p.poll() is None:
            try:
                urllib.request.urlopen('http://127.0.0.1:5741/api/extra/version', timeout=2)
                ready = True
                break
            except Exception:
                time.sleep(0.3)
        ready_s = round(time.time() - t, 1)
        if ready:
            try:
                r = urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:5741/v1/audio/speech', b'{"input": "Hello there.", "voice": "kobo"}', {'Content-Type': 'application/json'}), timeout=100)
                speech = [r.status, len(r.read())]
            except Exception as e:  # noqa
                speech = repr(e)[:120]
        code = p.poll()
        if code is None:
            subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True) if WIN else os.killpg(p.pid, signal.SIGTERM)
        p.wait()
        time.sleep(1)
        rows.append({'binary': label, 'case': case, 'ready': ready, 'seconds': ready_s, 'speech': speech, 'exit': code,
                     'assert': 'GGML_ASSERT' in open(log, errors='replace').read()})
        print(rows[-1], flush=True)
        json.dump(rows, open(os.path.join(OUT, 'kokoro-matrix.json'), 'w'), indent=1)
