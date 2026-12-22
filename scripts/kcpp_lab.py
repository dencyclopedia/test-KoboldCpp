#!/usr/bin/env python3
"""koboldcpp.dev test lab harness.

Runs the official KoboldCpp binary through a fixed list of cases and writes one
folder per case: result.json (machine-readable), stdout.txt (server log), plus
any extra files a case produces. Standard library only (psutil is used for
memory sampling when it is installed). Works on Windows, macOS and Linux.

    python3 kcpp_lab.py --bin ./koboldcpp-linux-x64-nocuda --models ./models \
        --run run1 --machine lab-lnx --groups base,bench,threads,ctx,api,conf,fail

Never prints or stores anything secret. Model files are not copied into results.
"""
import argparse, json, os, platform, shutil, signal, socket, subprocess, sys, threading, time
import urllib.error, urllib.request
from pathlib import Path

try:
    import psutil  # optional
except Exception:  # pragma: no cover
    psutil = None

Q4 = 'qwen2.5-0.5b-instruct-q4_k_m.gguf'
QUANTS = ['qwen2.5-0.5b-instruct-q2_k.gguf', Q4, 'qwen2.5-0.5b-instruct-q8_0.gguf', 'qwen2.5-0.5b-instruct-fp16.gguf']
PROMPT = ('Below is a short story about a lighthouse keeper who finds a strange machine on the beach. '
          'Write the next paragraph.\n\nThe storm had passed by morning. Mara walked down to the shore and')
LONG_PROMPT = ' '.join(['The quick brown fox jumps over the lazy dog near the old stone bridge.'] * 110)  # ~1.5k tokens
GEN = {'max_length': 128, 'temperature': 0.01, 'top_k': 1, 'rep_pen': 1.0, 'seed': 42}


def http(method, url, body=None, headers=None, timeout=300, raw=False):
    data = json.dumps(body).encode() if body is not None else None
    h = {'Content-Type': 'application/json'}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            txt = r.read().decode('utf-8', 'replace')
            return r.status, (txt if raw else _json(txt)), time.time() - t0
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')[:500], time.time() - t0
    except Exception as e:
        return -1, f'{type(e).__name__}: {e}'[:300], time.time() - t0


def _json(t):
    try:
        return json.loads(t)
    except Exception:
        return t[:2000]


def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


class Server:
    """Starts the binary, waits for readiness, samples memory, stops it."""

    def __init__(self, binary, args, outdir, timeout=240):
        self.port = free_port()
        self.base = f'http://127.0.0.1:{self.port}'
        self.cmd = [binary] + args + ['--port', str(self.port), '--skiplauncher']
        self.outdir = outdir; self.timeout = timeout
        self.peak_rss = 0; self._stop = False

    def start(self):
        self.log = open(self.outdir / 'stdout.txt', 'w', encoding='utf-8', errors='replace')
        self.t0 = time.time()
        kw = {'creationflags': subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == 'nt' else {'start_new_session': True}
        self.p = subprocess.Popen(self.cmd, stdout=self.log, stderr=subprocess.STDOUT, **kw)
        threading.Thread(target=self._sample, daemon=True).start()
        while time.time() - self.t0 < self.timeout:
            if self.p.poll() is not None:
                return {'ready': False, 'exit_code': self.p.returncode, 'seconds': round(time.time() - self.t0, 2)}
            st, body, _ = http('GET', self.base + '/api/v1/model', timeout=3)
            if st == 200:
                return {'ready': True, 'seconds': round(time.time() - self.t0, 2), 'model': body}
            time.sleep(0.5)
        return {'ready': False, 'exit_code': None, 'seconds': self.timeout, 'timeout': True}

    def _sample(self):
        while not self._stop and self.p.poll() is None:
            rss = 0
            try:
                if psutil:
                    pr = psutil.Process(self.p.pid)
                    rss = sum(x.memory_info().rss for x in [pr] + pr.children(recursive=True))
                elif Path(f'/proc/{self.p.pid}/status').exists():
                    for pid in [self.p.pid] + _children(self.p.pid):
                        for line in open(f'/proc/{pid}/status'):
                            if line.startswith('VmRSS:'):
                                rss += int(line.split()[1]) * 1024
            except Exception:
                pass
            self.peak_rss = max(self.peak_rss, rss)
            time.sleep(0.25)

    def stop(self):
        self._stop = True
        try:
            if os.name == 'nt':
                subprocess.run(['taskkill', '/F', '/T', '/PID', str(self.p.pid)], capture_output=True)
            else:
                os.killpg(self.p.pid, signal.SIGTERM)
            self.p.wait(timeout=20)
        except Exception:
            try: self.p.kill()
            except Exception: pass
        self.log.close()
        return round(self.peak_rss / 1048576, 1)


def _children(pid):
    out = []
    try:
        for p in os.listdir('/proc'):
            if p.isdigit():
                try:
                    if open(f'/proc/{p}/stat').read().split(')')[1].split()[1] == str(pid): out.append(int(p))
                except Exception: pass
    except Exception: pass
    return out


def gen_probe(base, n=3, prompt=PROMPT, extra=None):
    runs = []
    for i in range(n):
        body = dict(GEN, prompt=prompt); body.update(extra or {})
        st, res, secs = http('POST', base + '/api/v1/generate', body)
        _, perf, _ = http('GET', base + '/api/extra/perf')
        text = res['results'][0]['text'] if st == 200 and isinstance(res, dict) else str(res)[:200]
        runs.append({'status': st, 'wall_s': round(secs, 3), 'text_head': text[:160],
                     'prompt_tokens': perf.get('last_input_count') if isinstance(perf, dict) else None,
                     'gen_tokens': perf.get('last_token_count') if isinstance(perf, dict) else None,
                     'pp_tps': round(perf.get('last_process_speed', 0), 2) if isinstance(perf, dict) else None,
                     'tg_tps': round(perf.get('last_eval_speed', 0), 2) if isinstance(perf, dict) else None})
    return runs


def api_probe(base, outdir, key=None):
    """Every main endpoint family once: status, latency and a short note."""
    H = {'Authorization': f'Bearer {key}'} if key else {}
    calls = [
        ('GET', '/api/v1/model', None), ('GET', '/api/v1/info/version', None), ('GET', '/api/extra/version', None),
        ('GET', '/api/v1/config/max_context_length', None), ('GET', '/api/v1/config/max_length', None),
        ('POST', '/api/v1/generate', dict(GEN, prompt='Name three colours:', max_length=24)),
        ('POST', '/api/extra/tokencount', {'prompt': PROMPT}),
        ('POST', '/api/extra/tokenize', {'prompt': 'Hello world'}),
        ('GET', '/api/extra/perf', None),
        ('GET', '/v1/models', None),
        ('POST', '/v1/completions', {'prompt': 'Name three colours:', 'max_tokens': 24, 'temperature': 0}),
        ('POST', '/v1/chat/completions', {'messages': [{'role': 'user', 'content': 'Reply with the word OK.'}], 'max_tokens': 16}),
        ('POST', '/v1/chat/completions', {'model': 'anything', 'messages': [{'role': 'system', 'content': 'You are terse.'},
                                          {'role': 'user', 'content': 'What is 2+2? Answer with a number.'}], 'max_tokens': 8, 'temperature': 0}),
        ('POST', '/v1/embeddings', {'input': 'hello'}),
        ('GET', '/api/tags', None),  # Ollama emulation
        ('POST', '/api/generate', {'model': 'x', 'prompt': 'Say OK.', 'stream': False, 'options': {'num_predict': 8}}),
        ('POST', '/api/chat', {'model': 'x', 'messages': [{'role': 'user', 'content': 'Say OK.'}], 'stream': False, 'options': {'num_predict': 8}}),
        ('GET', '/sdapi/v1/sd-models', None),  # A1111 emulation (no image model loaded)
        ('GET', '/api/extra/true_max_context_length', None),
        ('GET', '/api/', None), ('GET', '/swagger.json', None), ('GET', '/', None),
        ('GET', '/does-not-exist', None),
    ]
    rows = []
    for m, path, body in calls:
        st, res, secs = http(m, base + path, body, headers=H, raw=(path in ('/', '/api/')))
        note = res if isinstance(res, (dict, list)) else str(res)[:300]
        if path in ('/', '/api/', '/swagger.json'):
            note = f'{len(str(res))} chars'
        rows.append({'method': m, 'path': path, 'status': st, 'ms': round(secs * 1000), 'response': note})
    # streaming: Kobold SSE and OpenAI SSE
    for path, body in [('/api/extra/generate/stream', dict(GEN, prompt='Count: one, two,', max_length=16)),
                       ('/v1/chat/completions', {'messages': [{'role': 'user', 'content': 'Count to five.'}], 'max_tokens': 24, 'stream': True})]:
        st, res, secs = http('POST', base + path, body, headers=H, raw=True)
        events = [l for l in str(res).splitlines() if l.startswith('data:')]
        rows.append({'method': 'POST', 'path': path + ' (stream)', 'status': st, 'ms': round(secs * 1000),
                     'response': {'sse_events': len(events), 'first': events[0][:160] if events else None,
                                  'last': events[-1][:160] if events else None}})
    (outdir / 'api.json').write_text(json.dumps(rows, indent=1))
    return [{k: r[k] for k in ('method', 'path', 'status', 'ms')} for r in rows]


def multipart(url, fields, files, timeout=300):
    bnd = 'kcpplab' + str(int(time.time() * 1000))
    body = b''
    for k, v in fields.items():
        body += f'--{bnd}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    for k, path in files.items():
        body += (f'--{bnd}\r\nContent-Disposition: form-data; name="{k}"; filename="{Path(path).name}"\r\n'
                 'Content-Type: application/octet-stream\r\n\r\n').encode() + Path(path).read_bytes() + b'\r\n'
    body += f'--{bnd}--\r\n'.encode()
    req = urllib.request.Request(url, data=body, headers={'Content-Type': f'multipart/form-data; boundary={bnd}'})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, _json(r.read().decode('utf-8', 'replace')), time.time() - t0
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')[:300], time.time() - t0
    except Exception as e:
        return -1, str(e)[:300], time.time() - t0


def mm_probe(base, models, outdir):
    """Vision (mmproj), Whisper transcription and embeddings, one request each."""
    import base64, math
    res = {'version': http('GET', base + '/api/extra/version')[1]}
    img = Path(models) / 'test-image.png'
    if img.exists():
        b64 = base64.b64encode(img.read_bytes()).decode()
        st, body, secs = http('POST', base + '/v1/chat/completions', {'messages': [{'role': 'user', 'content': [
            {'type': 'text', 'text': 'Describe this image: list the shapes, their colours and any text.'},
            {'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + b64}}]}], 'max_tokens': 80, 'temperature': 0})
        txt = body['choices'][0]['message']['content'] if st == 200 and isinstance(body, dict) else str(body)[:200]
        res['vision'] = {'status': st, 's': round(secs, 2), 'text': txt,
                         'prompt_tokens': body.get('usage', {}).get('prompt_tokens') if isinstance(body, dict) else None}
    wav = Path(models) / 'jfk.wav'
    if wav.exists():
        st, body, secs = multipart(base + '/v1/audio/transcriptions', {'model': 'whisper'}, {'file': wav})
        res['whisper'] = {'status': st, 's': round(secs, 2), 'text': body.get('text') if isinstance(body, dict) else str(body)[:200]}
    st, body, secs = http('POST', base + '/v1/embeddings', {'input': ['a cat sits on the mat', 'a kitten rests on the rug', 'stock market crash']})
    if st == 200 and isinstance(body, dict):
        v = [x['embedding'] for x in body['data']]
        cos = lambda a, b: sum(x * y for x, y in zip(a, b)) / math.sqrt(sum(x * x for x in a) * sum(y * y for y in b))
        res['embeddings'] = {'status': st, 's': round(secs, 3), 'dim': len(v[0]), 'cos_cat_kitten': round(cos(v[0], v[1]), 3),
                             'cos_cat_stock': round(cos(v[0], v[2]), 3)}
    else:
        res['embeddings'] = {'status': st, 'body': str(body)[:200]}
    return res


def parallel_probe(base, n=2):
    res = [None] * n
    def one(i):
        res[i] = http('POST', base + '/api/v1/generate', dict(GEN, prompt=PROMPT, max_length=64))[2]
    t0 = time.time()
    th = [threading.Thread(target=one, args=(i,)) for i in range(n)]
    [t.start() for t in th]; [t.join() for t in th]
    return {'n': n, 'total_s': round(time.time() - t0, 2), 'each_s': [round(x, 2) for x in res]}


def tail(p, n=25):
    try:
        lines = Path(p).read_text(encoding='utf-8', errors='replace').splitlines()
        return [l for l in lines if l.strip()][-n:]
    except Exception:
        return []


def grep(p, words):
    try:
        return [l.strip() for l in Path(p).read_text(encoding='utf-8', errors='replace').splitlines()
                if any(w.lower() in l.lower() for w in words)][:40]
    except Exception:
        return []


LOAD_LINES = ['buffer size', 'ggml_vulkan', 'using device', 'offloaded', 'Auto Selected', 'Detected Available', 'Initializing dynamic library', 'file size', 'CPU_REPACK', 'CPU model buffer',
              'KV self size', 'KV buffer size', 'compute buffer size', 'Starting Kobold API', 'Please connect to',
              'Load Text Model OK', 'n_ctx', 'flash_attn', 'threads', 'Error', 'error', 'Failed', 'Warning', 'Unable']


def run_case(a, name, args, probes, models):
    out = Path(a.out) / a.run / a.machine / name
    out.mkdir(parents=True, exist_ok=True)
    rec = {'case': name, 'machine': a.machine, 'run': a.run, 'args': args, 'started': time.strftime('%Y-%m-%dT%H:%M:%S%z')}
    print(f'== {name}: {" ".join(args)}', flush=True)
    if 'bench' in probes:
        csvp = out / 'bench.csv'
        t0 = time.time()
        r = subprocess.run([a.bin] + args + ['--skiplauncher', '--benchmark', str(csvp)], capture_output=True, text=True,
                           errors='replace', timeout=1200)
        (out / 'stdout.txt').write_text(r.stdout + r.stderr)
        rec.update({'exit_code': r.returncode, 'seconds': round(time.time() - t0, 1),
                    'bench_csv': csvp.read_text() if csvp.exists() else None, 'log_lines': grep(out / 'stdout.txt', LOAD_LINES + ['Benchmark', 'Processing', 'Generation', 'Output'])})
    elif 'export' in probes:
        r = subprocess.run([a.bin] + args, capture_output=True, text=True, errors='replace', timeout=120)
        (out / 'stdout.txt').write_text(r.stdout + r.stderr)
        files = {p.name: p.read_text()[:4000] for p in list(out.glob('*.kcpps')) + list((out.parent / '_files').glob('*.kcpps'))}
        rec.update({'exit_code': r.returncode, 'files': files})
    else:
        s = Server(a.bin, args, out, timeout=a.timeout)
        st = s.start(); rec['start'] = st
        try:
            if st.get('ready'):
                if 'gen' in probes: rec['gen'] = gen_probe(s.base)
                if 'gen1' in probes: rec['gen'] = gen_probe(s.base, n=1)
                if 'tiny' in probes: rec['gen'] = gen_probe(s.base, n=1, extra={'max_length': 16})
                if 'long' in probes: rec['long'] = gen_probe(s.base, n=2, prompt=LONG_PROMPT, extra={'max_length': 32})
                if 'api' in probes: rec['api'] = api_probe(s.base, out)
                if 'parallel' in probes: rec['parallel'] = parallel_probe(s.base)
                if 'auth' in probes:
                    rec['auth'] = {
                        'no_key_generate': http('POST', s.base + '/api/v1/generate', dict(GEN, prompt='hi', max_length=4))[0],
                        'wrong_key_generate': http('POST', s.base + '/api/v1/generate', dict(GEN, prompt='hi', max_length=4), headers={'Authorization': 'Bearer wrong'})[0],
                        'right_key_generate': http('POST', s.base + '/api/v1/generate', dict(GEN, prompt='hi', max_length=4), headers={'Authorization': 'Bearer labkey123'})[0],
                        'no_key_model': http('GET', s.base + '/api/v1/model')[0],
                        'no_key_openai_chat': http('POST', s.base + '/v1/chat/completions', {'messages': [{'role': 'user', 'content': 'hi'}], 'max_tokens': 4})[0],
                        'no_key_ui': http('GET', s.base + '/', raw=True)[0],
                    }
                if 'mm' in probes: rec['mm'] = mm_probe(s.base, models, out)
                if 'version' in probes: rec['version'] = http('GET', s.base + '/api/extra/version')[1]
                time.sleep(0.5)
        finally:
            rec['peak_rss_mb'] = s.stop()
        rec['log_lines'] = grep(out / 'stdout.txt', LOAD_LINES)
        if not st.get('ready'): rec['log_tail'] = tail(out / 'stdout.txt')
    rec['finished'] = time.strftime('%Y-%m-%dT%H:%M:%S%z')
    (out / 'result.json').write_text(json.dumps(rec, indent=1))
    return rec


def cases(a):
    M = lambda f: str(Path(a.models) / f)
    tmp = Path(a.out) / a.run / a.machine / '_files'; tmp.mkdir(parents=True, exist_ok=True)
    C = []
    g = set(a.groups.split(','))
    if 'base' in g:
        for q in QUANTS:
            C.append((f'base-{q.split("-instruct-")[1][:-5]}', ['--model', M(q), '--contextsize', '4096'], ['gen', 'long', 'version']))
        C.append(('base-default-args', ['--model', M(Q4)], ['gen1']))  # defaults: ctx 16384, auto threads
    if 'bench' in g:
        for q in (Q4, QUANTS[2]):
            C.append((f'bench-{q.split("-instruct-")[1][:-5]}', ['--model', M(q), '--contextsize', '4096'], ['bench']))
    if 'threads' in g:
        n = os.cpu_count() or 4
        for t in sorted({1, 2, max(1, n // 2), n}):
            C.append((f'threads-{t}', ['--model', M(Q4), '--contextsize', '4096', '--threads', str(t)], ['gen', 'long']))
    if 'ctx' in g:
        for c in (2048, 8192, 32768):
            C.append((f'ctx-{c}', ['--model', M(Q4), '--contextsize', str(c)], ['gen1']))
        C.append(('ctx-32768-fa', ['--model', M(Q4), '--contextsize', '32768', '--flashattention'], ['gen1']))
        C.append(('ctx-32768-fa-q8kv', ['--model', M(Q4), '--contextsize', '32768', '--flashattention', '--quantkv', 'q8_0'], ['gen1']))
        C.append(('ctx-32768-fa-q4kv', ['--model', M(Q4), '--contextsize', '32768', '--flashattention', '--quantkv', 'q4_0'], ['gen1']))
        C.append(('ctx-131072-q4', ['--model', M(Q4), '--contextsize', '131072'], ['gen1']))
        C.append(('mmap-on', ['--model', M(Q4), '--contextsize', '4096', '--usemmap'], ['gen1']))
    if 'api' in g:
        C.append(('api-all', ['--model', M(Q4), '--contextsize', '4096'], ['api']))
        C.append(('api-password', ['--model', M(Q4), '--contextsize', '4096', '--password', 'labkey123'], ['auth']))
        C.append(('api-multiuser-1', ['--model', M(Q4), '--contextsize', '4096', '--multiuser', '1'], ['parallel']))
        C.append(('api-parallel-2', ['--model', M(Q4), '--contextsize', '4096', '--parallelrequests', '2'], ['parallel']))
    if 'conf' in g:
        kc = tmp / 'lab.kcpps'
        C.append(('conf-export', ['--model', M(Q4), '--contextsize', '6144', '--threads', '2', '--exportconfig', str(kc)], ['export']))
        C.append(('conf-load', ['--config', str(kc)], ['gen1', 'version']))
    if 'alloc' in g:  # memory/placement only: start, one 16-token generation, record buffer lines (software GPU friendly)
        for c in (4096, 8192, 32768):
            C.append((f'alloc-q4-ctx{c}', ['--model', M(Q4), '--contextsize', str(c)], ['tiny']))
        C.append(('alloc-q4-ctx32768-q4kv', ['--model', M(Q4), '--contextsize', '32768', '--quantkv', 'q4_0'], ['tiny']))
        C.append(('alloc-q4-lowvram', ['--model', M(Q4), '--contextsize', '8192', '--lowvram'], ['tiny']))
        C.append(('alloc-q8-ctx8192', ['--model', M(QUANTS[2]), '--contextsize', '8192'], ['tiny']))
    if 'feat' in g and (Path(a.models) / 'SmolVLM-256M-Instruct-Q8_0.gguf').exists():
        C.append(('feat-multimodal', ['--model', M('SmolVLM-256M-Instruct-Q8_0.gguf'), '--mmproj', M('mmproj-SmolVLM-256M-Instruct-Q8_0.gguf'),
                  '--whispermodel', M('ggml-tiny.en.bin'), '--embeddingsmodel', M('all-MiniLM-L6-v2-Q8_0.gguf'), '--contextsize', '4096'], ['mm']))
    if 'fail' in g:
        bad = tmp / 'not-a-model.gguf'; bad.write_text('this is not a gguf file\n' * 50)
        trunc = tmp / 'truncated.gguf'
        with open(M(Q4), 'rb') as f: trunc.write_bytes(f.read(30 * 1024 * 1024))
        C += [
            ('fail-missing-model', ['--model', M('does-not-exist.gguf')], []),
            ('fail-not-gguf', ['--model', str(bad)], []),
            ('fail-truncated', ['--model', str(trunc)], []),
            ('fail-ctx-too-big', ['--model', M(Q4), '--contextsize', '9999999'], []),
            ('fail-usecuda-on-nocuda', ['--model', M(Q4), '--contextsize', '4096', '--usecuda'], ['gen1']),
            ('fail-usevulkan-no-gpu', ['--model', M(Q4), '--contextsize', '4096', '--usevulkan'], ['gen1']),
            ('fail-gpulayers-no-gpu', ['--model', M(Q4), '--contextsize', '4096', '--gpulayers', '99'], ['gen1']),
            ('fail-failsafe', ['--model', M(Q4), '--contextsize', '4096', '--failsafe'], ['gen1']),
            ('fail-noavx2', ['--model', M(Q4), '--contextsize', '4096', '--noavx2'], ['gen1']),
        ]
    return C


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bin', required=True); ap.add_argument('--models', required=True)
    ap.add_argument('--run', required=True); ap.add_argument('--machine', required=True)
    ap.add_argument('--out', default='results'); ap.add_argument('--groups', default='base,bench,threads,ctx,api,conf,feat,fail')
    ap.add_argument('--only', default=''); ap.add_argument('--extra', default='', help='extra args appended to every case'); ap.add_argument('--timeout', type=int, default=240)
    a = ap.parse_args()
    a.bin = str(Path(a.bin).resolve())
    mdir = Path(a.out) / a.run / a.machine; mdir.mkdir(parents=True, exist_ok=True)
    machine = {'machine': a.machine, 'os': platform.platform(), 'python': platform.python_version(), 'cpu_count': os.cpu_count(),
               'processor': platform.processor(), 'machine_arch': platform.machine(), 'binary': Path(a.bin).name,
               'binary_bytes': Path(a.bin).stat().st_size}
    if psutil: machine['ram_mb'] = round(psutil.virtual_memory().total / 1048576)
    elif Path('/proc/meminfo').exists(): machine['ram_mb'] = round(int(open('/proc/meminfo').readline().split()[1]) / 1024)
    (mdir / 'machine.json').write_text(json.dumps(machine, indent=1))
    for name, args, probes in cases(a):
        if a.only and not any(name.startswith(o) for o in a.only.split(',')):
            continue
        if a.extra: args = args + a.extra.split()
        try:
            run_case(a, name, args, probes, a.models)
        except Exception as e:
            print('case error', name, e, flush=True)
            (Path(a.out) / a.run / a.machine / name).mkdir(parents=True, exist_ok=True)
            (Path(a.out) / a.run / a.machine / name / 'result.json').write_text(json.dumps({'case': name, 'harness_error': str(e)}))
    shutil.rmtree(mdir / '_files', ignore_errors=True)


if __name__ == '__main__':
    main()
