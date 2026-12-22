#!/usr/bin/env python3
"""Real screenshots of KoboldCpp on a Windows or macOS desktop: the launcher (macOS), a command window that starts a Kokoro
voice in 1.127 and in 1.126.2, and one chat in KoboldAI Lite in the system's browser. Full-screen PNGs plus info.json.
Usage: os_shots.py <1.127 binary> <1.126.2 binary> <models dir> <outdir>       Needs: playwright; pyautogui pygetwindow (Windows)"""
import json, os, subprocess, sys, time, traceback, urllib.request
NEW, OLD, M, OUT = (os.path.abspath(a) for a in sys.argv[1:5])
WIN = os.name == 'nt'
os.makedirs(OUT, exist_ok=True)
info = {}


def snap(name):
    f = os.path.join(OUT, name + '.png')
    if WIN:
        import pyautogui
        pyautogui.screenshot(f)
    else:
        info[name + '_exit'] = subprocess.run(['screencapture', '-x', f]).returncode
    info[name] = os.path.exists(f)


def kill():
    for b in (NEW, OLD):
        subprocess.run(['taskkill', '/F', '/T', '/IM', os.path.basename(b)] if WIN else ['pkill', '-f', os.path.basename(b)], capture_output=True)
    time.sleep(3)


def up(port, wait):
    t = time.time()
    while time.time() - t < wait:
        try:
            urllib.request.urlopen(f'http://127.0.0.1:{port}/api/extra/version', timeout=2)
            return True
        except Exception:
            time.sleep(0.5)
    return False


def console(name, binary, version, port):
    cmd = f'{os.path.basename(binary)} --quiet --nomodel --ttsmodel Kokoro_no_espeak_Q4.gguf --port {port} --skiplauncher'
    d = os.path.join(os.path.dirname(NEW), '..', 'work-' + version)
    d = os.path.abspath(d)
    os.makedirs(d, exist_ok=True)
    for src in (binary, f'{M}/Kokoro_no_espeak_Q4.gguf'):
        if not os.path.exists(os.path.join(d, os.path.basename(src))):
            os.link(src, os.path.join(d, os.path.basename(src)))
    if WIN:
        bat = os.path.join(OUT, f'run-{version}.bat')
        open(bat, 'w').write(f'@echo off\r\ntitle Kokoro in KoboldCpp {version}\r\nmode con cols=110 lines=34\r\ncd /d "{d}"\r\nprompt $G\r\necho on\r\n{cmd}\r\n@echo.\r\n@echo exit code: %errorlevel%\r\n@cmd /k\r\n')
        subprocess.Popen(['cmd', '/c', 'start', '', 'conhost.exe', 'cmd', '/c', bat])
    else:
        sh = os.path.join(OUT, f'run-{version}.command')
        open(sh, 'w').write(f'#!/bin/bash\ncd "{d}"\nclear\nPS4="$ "; set -x\n./{cmd}\n{{ r=$?; set +x; }} 2>/dev/null; echo "exit code: $r"\n')
        os.chmod(sh, 0o755)
        subprocess.Popen(['open', '-a', 'Terminal', sh])
    info[name + '_server_answers'] = up(port, 45)
    time.sleep(3)
    snap(name)
    kill()
    if WIN:
        subprocess.run(['taskkill', '/F', '/IM', 'conhost.exe', '/FI', f'WINDOWTITLE eq Kokoro in KoboldCpp {version}*'], capture_output=True)


def launcher():
    p = subprocess.Popen([NEW], stdout=open(os.path.join(OUT, 'launcher.log'), 'wb'), stderr=subprocess.STDOUT)
    time.sleep(35)
    info['launcher_running'] = p.poll() is None
    snap('launcher')
    kill()


def lite():
    from playwright.sync_api import sync_playwright
    p = subprocess.Popen([NEW, '--quiet', '--model', f'{M}/qwen2.5-0.5b-instruct-q4_k_m.gguf', '--port', '5001', '--skiplauncher'], stdout=open(os.path.join(OUT, 'lite.log'), 'wb'), stderr=subprocess.STDOUT)
    info['lite_server'] = up(5001, 90)
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel='msedge' if WIN else 'chrome', headless=False, args=['--window-size=1280,860', '--window-position=60,40'], ignore_default_args=['--enable-automation'])
        info['browser'] = b.version
        pg = b.new_context(no_viewport=True).new_page()
        pg.goto('http://localhost:5001/')
        pg.wait_for_timeout(4000)
        pg.evaluate("() => { if (typeof hide_popups === 'function') hide_popups(); document.getElementById('welcomecontainer')?.classList.add('hidden'); }")
        pg.fill('#input_text', 'Write two short sentences about a lighthouse.')
        pg.locator('#btnsend').click()
        pg.wait_for_timeout(20000)
        snap('lite-desktop')
        pg.screenshot(path=os.path.join(OUT, 'lite-page.png'))
        info['lite_text'] = pg.inner_text('body')[-600:]
        b.close()
    kill()


for f, a in ((lite, ()), *(() if WIN else ((launcher, ()),)), (console, ('kokoro-1.127', NEW, '1.127', 5101)), (console, ('kokoro-1.126.2', OLD, '1.126.2', 5102))):
    try:
        f(*a)
    except Exception:
        info[f.__name__ + '_error'] = traceback.format_exc()[-900:]
        kill()
    json.dump(info, open(os.path.join(OUT, 'info.json'), 'w'), indent=1)
print(json.dumps(info, indent=1))
