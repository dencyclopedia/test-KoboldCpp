#!/usr/bin/env python3
"""Text to speech on a CPU: tiny-voca against Kokoro, same sentences, same threads, one at a time (KoboldCpp 1.127).
Each sentence is spoken three times; the median counts. Saves the audio, its sha256 and result.json.
Then Whisper tiny.en transcribes each voice's long sentence back, a crude check that the speech is intelligible.
Usage: tts_race.py <binary> <models dir> <outdir>"""
import hashlib, io, json, os, re, signal, statistics, subprocess, sys, time, urllib.request, urllib.error, uuid, wave
BIN, M, OUT = (os.path.abspath(a) for a in sys.argv[1:4])
ONLY = sys.argv[4:]  # optional model names
os.makedirs(OUT, exist_ok=True)
WIN = os.name == 'nt'
PORT = 5711
U = f'http://127.0.0.1:{PORT}'
TEXT = {'short': 'Hello there.', 'medium': 'The quick brown fox jumps over the lazy dog near the quiet river bank.',
        'long': 'KoboldCpp runs language models on your own computer. It can also make pictures, write down speech and read text aloud, and none of it needs an internet connection once the files are on your disk.'}


def req(path, data, ctype='application/json'):
    t = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(U + path, data=data, headers={'Content-Type': ctype}), timeout=400) as f:
            return f.status, f.read(), time.time() - t
    except urllib.error.HTTPError as e:
        return e.code, e.read(), time.time() - t
    except Exception as e:  # noqa  (a timeout must not leave the server running for the next case)
        return type(e).__name__, b'', time.time() - t


res = {}
for name, model in (('tiny-voca', 'tiny-voca-f32.gguf'), ('kokoro', 'Kokoro_no_espeak_Q4.gguf')):
    if ONLY and name not in ONLY:
        continue
    log = f'{OUT}/{name}.log'
    t0 = time.time()
    p = subprocess.Popen([BIN, '--nomodel', '--ttsmodel', f'{M}/{model}', '--transcribemodel', f'{M}/ggml-tiny.en.bin', '--threads', '4', '--ttsthreads', '4',
                          '--port', str(PORT), '--skiplauncher'], stdout=open(log, 'wb'), stderr=subprocess.STDOUT, **({} if WIN else {'start_new_session': True}))
    ok = False
    while time.time() - t0 < 40 and p.poll() is None:
        try:
            urllib.request.urlopen(U + '/api/extra/version', timeout=2)
            ok = True
            break
        except Exception:
            time.sleep(0.2)
    r = {'file_mb': round(os.path.getsize(f'{M}/{model}') / 1048576, 1), 'ready_s': round(time.time() - t0, 1), 'started': ok, 'exit': p.poll(), 'speech': {}}
    if ok:
        r['voices'] = json.loads(urllib.request.urlopen(U + '/v1/audio/voices').read())
        for k, text in TEXT.items():
            times, b = [], b''
            for _ in range(3):
                s, b, t = req('/v1/audio/speech', json.dumps({'input': text, 'voice': 'kobo', 'response_format': 'wav'}).encode())
                times.append(t)
            row = {'status': s, 'chars': len(text), 'seconds': [round(x, 2) for x in times]}
            try:
                w = wave.open(io.BytesIO(b))
                a = w.getnframes() / w.getframerate()
                row.update(audio_s=round(a, 2), rate=w.getframerate(), real_time_factor=round(statistics.median(times) / a, 3), sha256=hashlib.sha256(b).hexdigest())
                open(f'{OUT}/{name}-{k}.wav', 'wb').write(b)
            except Exception as e:  # noqa
                row['error'] = b[:200].decode('utf8', 'replace') or str(e)
            if k == 'long' and 'audio_s' in row:
                x = uuid.uuid4().hex
                body = f'--{x}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode() + b + f'\r\n--{x}--\r\n'.encode()
                s, b2, t = req('/v1/audio/transcriptions', body, f'multipart/form-data; boundary={x}')
                row['transcribed_back'] = json.loads(b2).get('text') if s == 200 else s
            r['speech'][k] = row
        r['peak_rss_mb'] = max([int(m) // 1024 for pid in ([] if not os.path.isdir('/proc') else subprocess.run(['pgrep', '-g', str(p.pid)], capture_output=True, text=True).stdout.split())
                                for m in re.findall(r'VmHWM:\s+(\d+)', open(f'/proc/{pid}/status').read())] or [0])
    else:
        r['log'] = open(log, errors='replace').read()[-600:]
    res[name] = r
    if WIN:
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True)
    else:
        try:
            os.killpg(p.pid, signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            pass
    p.wait()
    try:
        urllib.request.urlopen(U + '/api/extra/version', timeout=2)
        sys.exit('port still answers after stopping the server: results would mix')
    except OSError:
        pass
    time.sleep(1)
    json.dump(res, open(f'{OUT}/result.json', 'w'), indent=1)
print(json.dumps(res, indent=1))
