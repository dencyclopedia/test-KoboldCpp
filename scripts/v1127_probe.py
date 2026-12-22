#!/usr/bin/env python3
"""KoboldCpp 1.127 re-check (Linux CPU): behaviours the 1.127 notes and commits change, run on two binaries so every row
has a before (1.126.2) and an after (1.127). Parts run on their own ports, so both binaries and all parts can run together.
 chat      Ollama 'load' requests, /api/generate with format / raw / num_predict -1, long max_tokens, cut-off tool call
 think     reasoning effort (Responses), Anthropic thinking on/off, a rejected effort value (Qwen3-0.6B)
 whisper   response_format srt / verbose_json / include_srt with a native Whisper .bin
 shards    a 3-part GGUF: parts together, parts in different folders, parts passed with --ple
 download  --model <url> killed half way, then started again
 args      --defaultgenamt above 32768, --mcpfile start-up lines
Usage: v1127_probe.py <binary> <models dir> <outdir> <label> <part> <port>"""
import json, os, re, shutil, signal, subprocess, sys, threading, time, urllib.request, urllib.error, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BIN, M, OUT, LABEL, PART, PORT = sys.argv[1:6] + [int(sys.argv[6])]
os.makedirs(OUT, exist_ok=True)
WIN = os.name == 'nt'
M, BIN = os.path.abspath(M), os.path.abspath(BIN)
U = f'http://127.0.0.1:{PORT}'
Q4 = f'{M}/qwen2.5-0.5b-instruct-q4_k_m.gguf'
class Saved(dict):  # every row is written as soon as it exists, so a stopped run still leaves evidence
    def __setitem__(self, k, v):
        super().__setitem__(k, v)
        json.dump(self, open(os.path.join(OUT, f'{LABEL}-{PART}.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


res = Saved()


def launch(name, args, wait=60):
    log = os.path.join(OUT, f'{LABEL}-{name}.log')
    p = subprocess.Popen([BIN, *args, '--threads', '2', '--port', str(PORT), '--skiplauncher'], stdout=open(log, 'wb'),
                         stderr=subprocess.STDOUT, **({} if WIN else {'start_new_session': True}))
    for _ in range(wait * 2):
        if p.poll() is not None:
            return p, log
        try:
            urllib.request.urlopen(U + '/api/extra/version', timeout=2)
            return p, log
        except Exception:
            time.sleep(0.5)
    return p, log


def stop(p, sig=signal.SIGTERM):
    if WIN:
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True)
    else:
        try:
            os.killpg(p.pid, sig)
        except (ProcessLookupError, PermissionError):
            pass
    p.wait(30)
    time.sleep(1)


def call(method, path, body=None, raw=None, ctype='application/json', headers=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    r = urllib.request.Request(U + path, data=data, method=method, headers={**({'Content-Type': ctype} if data else {}), **(headers or {})})
    t = time.time()
    try:
        with urllib.request.urlopen(r, timeout=120) as f:
            return f.status, f.read(), round(time.time() - t, 2), f.headers.get('Content-Type')
    except urllib.error.HTTPError as e:
        return e.code, e.read(), round(time.time() - t, 2), e.headers.get('Content-Type')
    except Exception as e:  # noqa
        return type(e).__name__, b'', round(time.time() - t, 2), None


def js(b):
    try:
        return json.loads(b)
    except Exception:
        return {'raw': b[:300].decode('utf8', 'replace')}


def grep(log, rx, n=6):
    return [l.strip()[:260] for l in open(log, errors='replace').read().splitlines() if re.search(rx, l) and 'Namespace(' not in l][:n]


def chat():
    p, log = launch('chat', ['--model', Q4, '--contextsize', '4096'])
    o = {'num_predict': 12, 'temperature': 0, 'top_k': 1, 'seed': 1}
    s, b, t, _ = call('POST', '/api/generate', {'model': 'm', 'stream': False})
    res['ollama_generate_load'] = {'status': s, 'seconds': t, 'body': js(b)}
    s, b, t, _ = call('POST', '/api/chat', {'model': 'm', 'stream': False})
    res['ollama_chat_load'] = {'status': s, 'seconds': t, 'body': js(b)}
    schema = {'type': 'object', 'properties': {'city': {'type': 'string'}, 'country': {'type': 'string'}}, 'required': ['city', 'country']}
    s, b, t, _ = call('POST', '/api/generate', {'model': 'm', 'stream': False, 'prompt': 'Name a big city and its country.', 'format': schema, 'options': {**o, 'num_predict': 40}})
    txt = js(b).get('response')
    try:
        ok = {'city', 'country'} <= set(json.loads(txt))
    except Exception:
        ok = False
    res['ollama_generate_format'] = {'status': s, 'response': txt, 'valid_json_with_keys': ok}
    for raw in (False, True):
        s, b, t, _ = call('POST', '/api/generate', {'model': 'm', 'stream': False, 'raw': raw, 'prompt': 'One, two, three, four,', 'options': o})
        j = js(b)
        res[f'ollama_generate_raw_{raw}'] = {'status': s, 'response': j.get('response'), 'prompt_eval_count': j.get('prompt_eval_count')}
    s, b, t, _ = call('POST', '/api/chat', {'model': 'm', 'stream': False, 'messages': [{'role': 'user', 'content': 'Write one short sentence about rain.'}], 'options': {**o, 'num_predict': -1}})
    j = js(b)
    res['ollama_num_predict_-1'] = {'status': s, 'eval_count': j.get('eval_count'), 'done_reason': j.get('done_reason'), 'content': (j.get('message') or {}).get('content')}
    tools = [{'type': 'function', 'function': {'name': 'save_note', 'description': 'Save a note', 'parameters': {'type': 'object', 'properties': {'text': {'type': 'string', 'description': 'the full text of the note'}}, 'required': ['text']}}}]
    for mt in (12, 200):
        s, b, t, _ = call('POST', '/v1/chat/completions', {'messages': [{'role': 'user', 'content': 'Save a note with a 100 word story about a lighthouse.'}], 'tools': tools, 'tool_choice': 'required', 'max_tokens': mt, 'temperature': 0, 'top_k': 1})
        c = (js(b).get('choices') or [{}])[0]
        res[f'tool_call_max_tokens_{mt}'] = {'status': s, 'finish_reason': c.get('finish_reason'), 'content': (c.get('message') or {}).get('content'), 'tool_calls': (c.get('message') or {}).get('tool_calls')}
    s, b, t, _ = call('GET', '/')
    res['lite'] = {'bytes': len(b), 'litever': (re.search(rb'LITEVER\s*=\s*(\d+)', b) or [0, b''])[1].decode(), 'branch_turn_button': b'Branch Turn' in b}
    stop(p)


def think():
    p, log = launch('think', ['--model', f'{M}/Qwen3-0.6B-Q4_K_M.gguf', '--contextsize', '4096', '--jinja'])
    q = 'What is 17 + 25? Answer with the number.'
    for name, extra in (('default', {}), ('enabled_budget_30', {'thinking': {'type': 'enabled', 'budget_tokens': 30}}), ('disabled', {'thinking': {'type': 'disabled'}})):
        s, b, t, _ = call('POST', '/v1/messages', {'model': 'm', 'max_tokens': 600, 'temperature': 0, 'messages': [{'role': 'user', 'content': q}], **extra})
        j = js(b)
        res[f'anthropic_{name}'] = {'status': s, 'seconds': t, 'output_tokens': (j.get('usage') or {}).get('output_tokens'), 'stop_reason': j.get('stop_reason'),
                                    'blocks': [{'type': c.get('type'), 'chars': len(c.get('thinking') or c.get('text') or ''), 'end': (c.get('thinking') or c.get('text') or '')[-60:]} for c in j.get('content') or []]}
    for name, extra in (('default', {}), ('effort_none', {'reasoning': {'effort': 'none'}}), ('effort_low', {'reasoning': {'effort': 'low'}})):
        s, b, t, _ = call('POST', '/v1/responses', {'model': 'm', 'max_output_tokens': 600, 'temperature': 0, 'input': q, **extra})
        j = js(b)
        res[f'responses_{name}'] = {'status': s, 'seconds': t, 'output_tokens': (j.get('usage') or {}).get('output_tokens'), 'types': [x.get('type') for x in j.get('output') or []]}
    s, b, t, _ = call('POST', '/v1/chat/completions', {'messages': [{'role': 'user', 'content': q}, {'role': 'assistant', 'content': 'The answer is'}], 'continue_assistant_turn': True, 'max_tokens': 60, 'temperature': 0})
    res['assistant_prefill'] = {'status': s, 'message': (js(b).get('choices') or [{}])[0].get('message')}
    stop(p)


def whisper():
    p, log = launch('whisper', ['--nomodel', '--transcribemodel', f'{M}/ggml-tiny.en.bin'])
    wav = open(f'{M}/jfk.wav', 'rb').read()

    def post(fields):
        b = uuid.uuid4().hex
        body = f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="jfk.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode() + wav + b'\r\n'
        for k, v in fields.items():
            body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        return call('POST', '/v1/audio/transcriptions', raw=body + f'--{b}--\r\n'.encode(), ctype=f'multipart/form-data; boundary={b}')
    for name, f in (('json', {}), ('srt', {'response_format': 'srt'}), ('verbose_json', {'response_format': 'verbose_json'}), ('include_srt', {'include_srt': 'true'})):
        s, b, t, c = post({'model': 'whisper-1', **f})
        res[f'transcribe_{name}'] = {'status': s, 'seconds': t, 'content_type': c, 'body': b[:900].decode('utf8', 'replace')}
        if name == 'srt' and s == 200:
            open(os.path.join(OUT, f'{LABEL}-jfk.srt'), 'wb').write(b)
    stop(p)


def shards():
    parts = [f'{M}/stories15M-q8_0-0000{i}-of-00003.gguf' for i in (1, 2, 3)]
    d = os.path.join(OUT, f'tmp-shards-{LABEL}')
    shutil.rmtree(d, ignore_errors=True)
    for i, src in enumerate(parts):
        os.makedirs(f'{d}/disk{i+1}')
        (shutil.copyfile if WIN else os.symlink)(src, f'{d}/disk{i+1}/{os.path.basename(src)}')
    one, two, three = (f'{d}/disk{i+1}/{os.path.basename(s)}' for i, s in enumerate(parts))
    for name, a in (('together', ['--model', parts[0]]), ('apart_no_flag', ['--model', one]), ('apart_with_ple', ['--model', one, '--ple', f'{two},{three}'])):
        p, log = launch('shards-' + name, a + ['--contextsize', '512'], 25)
        s, b, _, _ = call('POST', '/api/v1/generate', {'prompt': 'Once upon a time', 'max_length': 12, 'temperature': 0.01, 'top_k': 1}) if p.poll() is None else (None, b'', 0, None)
        res['shards_' + name] = {'exit': p.poll(), 'status': s, 'text': js(b).get('results') if b else None, 'log': grep(log, r'(?i)error|shard|split|unrecognized|additional')}
        stop(p)
    shutil.rmtree(d, ignore_errors=True)


def download():
    size = os.path.getsize(Q4)
    served = {'slow': True, 'bytes': 0}

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header('Content-Length', str(size))
            self.end_headers()
            try:
                with open(Q4, 'rb') as f:
                    while (b := f.read(4 << 20)):
                        self.wfile.write(b)
                        served['bytes'] += len(b)
                        if served['slow']:
                            time.sleep(0.1)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(('127.0.0.1', PORT + 500), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    d = os.path.join(OUT, f'tmp-dl-{LABEL}')
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    ls = lambda: {f: os.path.getsize(f'{d}/{f}') for f in sorted(os.listdir(d))}
    a = ['--model', f'http://127.0.0.1:{PORT+500}/model.gguf', '--downloaddir', d, '--contextsize', '512']
    log1 = open(os.path.join(OUT, f'{LABEL}-download-1.log'), 'wb')
    p = subprocess.Popen([BIN, *a, '--threads', '2', '--port', str(PORT), '--skiplauncher'], stdout=log1, stderr=subprocess.STDOUT, **({} if WIN else {'start_new_session': True}))
    t0 = time.time()
    while served['bytes'] < 130e6 and time.time() - t0 < 60:  # cut it by bytes sent, so a slow start cannot let it finish
        time.sleep(0.05)
    sent = served['bytes']
    stop(p, getattr(signal, 'SIGKILL', None))
    res['download_after_kill'] = {'full_size': size, 'sent_when_killed': sent, 'files': ls()}
    served['slow'] = False
    p, log = launch('download-2', a, 40)
    s = call('GET', '/api/extra/version')[0] if p.poll() is None else None
    res['download_second_start'] = {'files': ls(), 'exit': p.poll(), 'ready': s == 200, 'log': grep(log, r'(?i)download|error|not within|corrupt|exist')}
    stop(p)
    shutil.rmtree(d, ignore_errors=True)


def args():
    p, log = launch('defaultgen', ['--model', Q4, '--contextsize', '512', '--defaultgenamt', '100000'], 40)
    res['defaultgenamt_100000'] = {'exit': p.poll(), 'log': grep(log, r'(?i)error|defaultgen')}
    stop(p)
    f = os.path.join(OUT, 'mcp-local.json')
    json.dump({'mcpServers': {'demo': {'command': 'true', 'args': []}}}, open(f, 'w'))
    for name, a in (('no_password', []), ('password', ['--password', 'x'])):
        p, log = launch('mcp-' + name, ['--nomodel', '--mcpfile', f, *a], 40)
        res['mcp_' + name] = {'exit': p.poll(), 'log': grep(log, r'(?i)mcp|password|warning')}
        stop(p)


globals()[PART]()
