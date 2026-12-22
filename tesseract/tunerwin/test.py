"""Real-Windows test of the Windows start files: Windows PowerShell 5.1 / 7 against the Python version, start files run the way Explorer runs them."""
import ctypes, glob, json, os, re, shutil, subprocess, sys, time, zipfile
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, r'C:\ocr\scripts')
OUT = os.environ['CAP_OUT']; os.makedirs(OUT, exist_ok=True)
from wincap import log, shot, minimize_all, find_window, bring_front, registry_path, top_windows, user32
from PIL import Image, ImageOps
R = {}; W = r'C:\ocr\work'; os.makedirs(W, exist_ok=True)
KITS = {'plain': r'C:\ocr\OCR Tuner 1.0', 'odd': "C:\\ocr\\it's [new] & 100% (1)\\OCR Tuner 1.0", 'uni': 'C:\\ocr\\文書 é\\OCR Tuner 1.0'}
for k, p in KITS.items():
    with zipfile.ZipFile(r'C:\ocr\kit.zip') as z: z.extractall(os.path.dirname(p))
K = KITS['plain']; PS1 = ['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-STA', '-File']
def run(a, timeout=240, inp='\n\n\n', shell=False, cwd=None, env=None):
    t = time.time()
    try: p = subprocess.run(a, capture_output=True, input=inp.encode(), timeout=timeout, shell=shell, cwd=cwd, env=env); o, rc = p.stdout + p.stderr, p.returncode
    except subprocess.TimeoutExpired as e: o, rc = (e.stdout or b'') + b'TIMEOUT', -9
    try: o = o.decode('utf-8')
    except UnicodeDecodeError: o = o.decode('cp437', 'replace')
    return rc, o.replace('\r', ''), round(time.time() - t, 1)
def rep(d):
    try: return json.loads(open(d + '/report.html', encoding='utf-8').read().split('<script id="d" type="application/json">')[1].split('</script>')[0])
    except Exception as e: return {'err': repr(e)}
def same(a, b):
    try: return all(open(f'{a}/{f}', encoding='utf-8').read() == open(f'{b}/{f}', encoding='utf-8').read() for f in ('recipe.json', 'text.txt'))
    except OSError as e: return repr(e)

# 1. check
rc, o, s = run(PS1 + [K + r'\files\tuner.ps1', 'check']); R['check'] = [rc, s, o]
rc, o, s = run([sys.executable, K + r'\files\tuner.py', 'check']); R['check_py'] = [rc, s, o]

# 2. parity: same image, Python / PowerShell 5.1 / PowerShell 7
imgs = sorted(glob.glob(r'C:\ocr\in\*.*')); base = [i for i in imgs if i.endswith('zz-receipt-photo.jpg')][0]
fm = W + r'\formats'; os.makedirs(fm, exist_ok=True); im = Image.open(imgs[0]).convert('RGB'); ph = Image.open(base)
im.save(fm + r'\a.bmp'); im.convert('P').save(fm + r'\b.gif'); im.save(fm + r'\c.tif', compression='tiff_lzw'); im.convert('1').save(fm + r'\d-g4.tif', compression='group4')
im.save(fm + r'\e.jpg', quality=92); im.convert('CMYK').save(fm + r'\f-cmyk.jpg', quality=95); im.convert('L').save(fm + r'\g-gray.jpg', quality=92)
Image.fromarray(__import__('numpy').asarray(im.convert('L')).astype('uint16') * 257).save(fm + r'\h-16bit.tif'); ex = Image.Exif(); ex[274] = 6
im.rotate(90, expand=True).save(fm + r'\i-exif6.jpg', quality=92, exif=ex); im.save(fm + r'\j.webp'); im.save(fm + r'\k 100% & (1).jpg', quality=92); im.save(fm + '\\l 領収書.jpg', quality=92)
open(fm + r'\m-broken.jpg', 'wb').write(b'not an image')
todo = imgs + sorted(glob.glob(fm + r'\*'))
def par(i):
    f = todo[i]; r = {'file': os.path.basename(f)}
    a, b = W + f'\\py{i}', W + f'\\ps{i}'
    r['py'] = run([sys.executable, K + r'\files\tuner.py', 'tune', f, '-o', a, '--no-open'])
    r['ps'] = run(PS1 + [K + r'\files\tuner.ps1', 'tune', f, '-o', b, '--no-open'])
    r['same'] = same(a, b); x, y = rep(a), rep(b); r['headline'] = [x.get('headline'), y.get('headline')]
    r['made'] = [x.get('made'), y.get('made')]; r['cmds_same'] = x.get('commands') == y.get('commands'); return r
with ThreadPoolExecutor(2) as ex2: R['parity'] = list(ex2.map(par, range(len(todo))))
if shutil.which('pwsh'):
    rc, o, s = run(['pwsh', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', K + r'\files\tuner.ps1', 'tune', imgs[0], '-o', W + r'\ps7', '--no-open']); R['pwsh7'] = [rc, s, same(W + r'\ps7', W + r'\ps0'), o[-600:]]; f = [x for x in todo if '100%' in x][0]; rc, o, s = run(['pwsh', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', K + r'\files\tuner.ps1', 'tune', f, '-o', W + r'\ps7b', '--no-open']); R['pwsh7_odd'] = [rc, s, same(W + r'\ps7b', W + f'\\ps{todo.index(f)}'), o[-600:]]; log('pwsh7', R['pwsh7'][:3], R['pwsh7_odd'][:3])

# 3. start files, the way Explorer starts them: cmd.exe /c ""script" args", a path without spaces is NOT quoted
def cmdfile(kit, name, arg='', inp='\n\n\n', extra=''):
    q = f'"{arg}"' if ' ' in arg else arg
    return run(f'C:\\Windows\\System32\\cmd.exe /c ""{kit}\\{name}" {q}{extra}"', inp=inp)
R['start'] = []
for kn in KITS:
    d = W + f'\\img {kn}'; os.makedirs(d, exist_ok=True)
    for nm in (['photo.jpg'] if kn != 'plain' else ['photo.jpg', 'a&b.jpg', 'a&(1).jpg', "it's 100% [x] ^!.jpg", 'percent%PATH%.jpg', '写真 1.jpg']):
        dd = d if kn != 'plain' else f'{W}\\n{len(R["start"])}'; os.makedirs(dd, exist_ok=True); shutil.copy(base, dd + '\\' + nm)
        rc, o, s = cmdfile(KITS[kn], '2 Tune an image.cmd', dd + '\\' + nm)
        made = [x for x in glob.glob(glob.escape(dd) + r'\*') if os.path.isdir(x)]
        R['start'].append({'kit': kn, 'img': nm, 'rc': rc, 's': s, 'made': [os.path.basename(m) for m in made], 'files': sorted(os.listdir(made[0])) if made else [], 'same_as_direct': bool(made) and same(made[0], W + f'\\ps{todo.index(base)}'), 'tail': o[-500:]})
R['many'] = cmdfile(K, '2 Tune an image.cmd', '', extra=f'"{imgs[0]}" "{imgs[1]}"')
# 4. folder job: text, searchable PDF by answering P, one bad file in it
fd = W + r'\my scans'; os.makedirs(fd, exist_ok=True)
for i, x in enumerate([base, imgs[0], fm + r'\m-broken.jpg']): shutil.copy(x, f'{fd}\\{i} page{os.path.splitext(x)[1]}')
R['read_T'] = cmdfile(K, '3 Read a folder.cmd', fd, inp='\n\n\n'); R['read_T_files'] = [os.path.relpath(x, fd) for x in glob.glob(fd + r'\**\*', recursive=True)]
R['read_P'] = cmdfile(K, '3 Read a folder.cmd', fd, inp='P\n\n\n'); R['read_P_files'] = [os.path.relpath(x, fd) for x in glob.glob(fd + r'\**\*', recursive=True)]
# 5. started from inside the ZIP (only the .cmd was unpacked to a temp folder)
z = W + r'\inzip'; os.makedirs(z, exist_ok=True); shutil.copy(K + r'\2 Tune an image.cmd', z); R['inzip'] = cmdfile(z, '2 Tune an image.cmd', base)
json.dump(R, open(OUT + r'\result.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# summary first, so that a failing screenshot step cannot hide it
log('parity same', sum(r['same'] is True for r in R['parity']), 'of', len(R['parity']), [(r['file'], r['same']) for r in R['parity'] if r['same'] is not True])
for r in R['start']: log(r['kit'], r['img'], r['rc'], r['made'], r['same_as_direct'])

# 6. screenshots of real windows: double-click via Explorer
def windows(): return {w[0]: w[1] for w in top_windows() if w[1]}
def show(name, cmdline, wait, keep=False):
    minimize_all(); b = windows(); subprocess.Popen(cmdline, creationflags=subprocess.CREATE_NEW_CONSOLE); time.sleep(wait)
    new = [(h, t) for h, t in windows().items() if h not in b]; log(name, 'new windows', new)
    con = [h for h, t in new if 'edge' not in t.lower()]
    if con: bring_front(con[0]); time.sleep(1.5); shot(name, con[0])
    else: shot(name)
    return new
try:
    show('tuner-1-check', ['explorer.exe', K + r'\1 Check my Tesseract.cmd'], 12)
    demo = r'C:\ocr\demo'; os.makedirs(demo, exist_ok=True); shutil.copy(base, demo + r'\receipt-photo.jpg')
    new = show('tuner-2-tune', f'cmd.exe /c ""{K}\\2 Tune an image.cmd" {demo}\\receipt-photo.jpg"', 45)
    edge = [h for h, t in windows().items() if 'edge' in t.lower() or 'tuner' in t.lower()]
    log('browser windows', [(h, t) for h, t in windows().items()])
    for h in edge[:2]: bring_front(h); user32.ShowWindow(h, 3); time.sleep(3); shot(f'tuner-3-report-{h}', h)
    show('tuner-4-picker', ['explorer.exe', K + r'\2 Tune an image.cmd'], 10)
    show('tuner-5-folder', f'cmd.exe /c ""{K}\\3 Read a folder.cmd" "{fd}""', 8)
except Exception as e: log('screenshots:', repr(e))
# 7. PATH offer: a real console is needed because it does not ask when input is redirected
try:
    from pywinauto.keyboard import send_keys
    b = registry_path(); new = show('tuner-6-path-offer', ['explorer.exe', K + r'\1 Check my Tesseract.cmd'], 10)
    send_keys('y{ENTER}'); time.sleep(5); shot('tuner-7-path-answered'); a = registry_path(); send_keys('{ENTER}')
    R['path'] = {'user_before': b['user'], 'user_after': a['user'], 'machine_same': b['machine'] == a['machine']}; log(R['path'])
    minimize_all(); subprocess.Popen(['explorer.exe', r'C:\ocr\scripts\ver.bat']); time.sleep(5); h = find_window('path check', timeout=5); shot('tuner-8-new-window', h)
except Exception as e: log('path:', repr(e))
json.dump(R, open(OUT + r'\result.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
