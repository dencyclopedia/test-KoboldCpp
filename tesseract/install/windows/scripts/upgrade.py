"""What an upgrade from 5.5.3 to 5.5.6 keeps. Installs 5.5.3 with winget, adds German language data and a user Path entry,
upgrades with winget, then compares. Also records signature and SHA-256 of both installers. Output: result.json, log.txt, screenshots."""
import hashlib, json, os, subprocess, time, urllib.request
os.makedirs(os.environ['CAP_OUT'], exist_ok=True)
from wincap import log, console, ps_console, registry_path, broadcast_env_change, dir_size
OUT, TD = os.environ['CAP_OUT'], r'C:\Program Files\Tesseract-OCR'
res = {}

def run(name, cmd, shell='powershell.exe'):
    t = time.time()
    p = subprocess.run([shell, '-NoProfile', '-Command', cmd], capture_output=True, text=True, encoding='utf-8', errors='replace')
    with open(os.path.join(OUT, 'log.txt'), 'a', encoding='utf-8') as f:
        f.write(f'\n### {name}\nPS> {cmd}\n{p.stdout}{p.stderr}[exit {p.returncode}, {time.time() - t:.1f} s]\n')
    return p.stdout.strip(), p.returncode, round(time.time() - t, 1)

def state():
    v = run('version', f"& '{TD}\\tesseract.exe' --version 2>&1 | Select-Object -First 2")[0].splitlines()
    td = sorted(os.listdir(TD + r'\tessdata'))
    reg = registry_path()
    return {'version': v, 'traineddata': [x for x in td if x.endswith('.traineddata')], 'bytes': dir_size(TD),
            'path_has_tesseract': {k: 'tesseract' in x.lower() for k, x in reg.items()}, 'marker_kept': os.path.exists(TD + r'\tessdata\my-own-file.txt')}

W = '-e --silent --accept-package-agreements --accept-source-agreements --disable-interactivity'
_, res['install_553_exit'], res['install_553_seconds'] = run('install 5.5.3', f'winget install --id tesseract-ocr.tesseract --version 5.5.3 {W}', 'pwsh.exe')
urllib.request.urlretrieve('https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/87416418657359cb625c412a48b6e1d6d41c29bd/deu.traineddata', TD + r'\tessdata\deu.traineddata')
open(TD + r'\tessdata\my-own-file.txt', 'w').write('test')
run('add to user Path', f"[Environment]::SetEnvironmentVariable('Path', [Environment]::GetEnvironmentVariable('Path','User') + ';{TD}', 'User')")
broadcast_env_change()
res['before'] = state()
run('winget upgrade list', 'winget upgrade --accept-source-agreements --disable-interactivity | Select-String -Pattern "Name|esseract"', 'pwsh.exe')
console('winget upgrade tesseract', ['echo %CD%^> winget upgrade --id tesseract-ocr.tesseract -e', f'winget upgrade --id tesseract-ocr.tesseract {W}', 'echo.',
        'echo %CD%^> tesseract --version', f'"{TD}\\tesseract.exe" --version', 'echo.', 'echo %CD%^> tesseract --list-langs', f'"{TD}\\tesseract.exe" --list-langs'],
        'windows-upgrade-winget-553-to-556', launcher='explorer', timeout=300)
res['after'] = state()
if '5.5.6' not in ' '.join(res['after']['version']):  # keep the reason in the log
    _, res['retry_exit'], _ = run('winget upgrade (retry, to log the message)', f'winget upgrade --id tesseract-ocr.tesseract {W}', 'pwsh.exe')
    res['after_retry'] = state()
for v, f in (('5.5.3', 'tesseract-ocr-w64-setup-5.5.3.20260724.exe'), ('5.5.6', 'tesseract-ocr-w64-setup-5.5.6.20261219.exe')):
    urllib.request.urlretrieve(f'https://github.com/tesseract-ocr/tesseract/releases/download/{v}/{f}', f)
    res[f] = {'sha256': hashlib.sha256(open(f, 'rb').read()).hexdigest(), 'bytes': os.path.getsize(f), 'signature': run('signature ' + v, f'Get-AuthenticodeSignature .\\{f} | Format-List Status,StatusMessage,SignerCertificate')[0]}
cmds = ['(Get-FileHash .\\tesseract-ocr-w64-setup-5.5.6.20261219.exe).Hash', 'Get-ChildItem *.exe | Get-AuthenticodeSignature | Format-List @{n="File";e={Split-Path $_.Path -Leaf}}, Status, @{n="Signer";e={$_.SignerCertificate.Subject}}']
ps_console('Check the Tesseract installer', [x for c in cmds for x in (f"Write-Host 'PS C:\\ocr> {c}'", c)], 'windows-installer-hash-and-signature', launcher='explorer')
json.dump(res, open(os.path.join(OUT, 'result.json'), 'w'), indent=1)
log(json.dumps(res, indent=1))
