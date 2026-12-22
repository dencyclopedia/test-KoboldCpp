"""Opens the KoboldCpp launcher on a Windows runner and captures every tab (T-GUI-01 automated).

    python win_launcher_tabs.py <path-to-exe> <outdir>

Needs: pip install pyautogui pygetwindow pillow. Run after the screen is set to 1920x1080.
Tabs are clicked by position: the tab list is a column on the left of the window; positions were
calibrated from the ci-1 screenshot (first tab centre ~50 px right / ~45 px below the window's
top-left corner, then one tab every 28 px at 100% scaling). A full-window shot is saved per tab,
plus tabs.json with the window rectangle and what was clicked.
"""
import json, os, subprocess, sys, time
import pyautogui, pygetwindow as gw

TABS = ['quick', 'hardware', 'context', 'files', 'network', 'horde', 'imagegen', 'audio', 'agent', 'admin', 'extra']
exe, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
proc = subprocess.Popen([exe])
win = None
for _ in range(90):
    ws = [w for w in gw.getAllWindows() if w.title.startswith('KoboldCpp') and w.width > 300]
    if ws:
        win = ws[0]; break
    time.sleep(1)
info = {'found': bool(win)}
if win:
    time.sleep(4)
    try:
        win.activate()
    except Exception:
        pass
    time.sleep(1)
    info.update(title=win.title, left=win.left, top=win.top, width=win.width, height=win.height, shots=[])
    for i, name in enumerate(TABS):
        x, y = win.left + 50, win.top + 45 + 28 * i
        pyautogui.click(x, y)
        time.sleep(1.5)
        f = os.path.join(out, f'gha-w25-launcher-{name}-01.png')
        pyautogui.screenshot(f, region=(win.left, win.top, win.width, win.height))
        info['shots'].append({'tab': name, 'click': [x, y], 'file': os.path.basename(f)})
    pyautogui.screenshot(os.path.join(out, 'gha-w25-desktop-01.png'))
json.dump(info, open(os.path.join(out, 'tabs.json'), 'w'), indent=1)
proc.kill()
subprocess.run(['taskkill', '/F', '/IM', os.path.basename(exe)], capture_output=True)
print(json.dumps(info, indent=1))
