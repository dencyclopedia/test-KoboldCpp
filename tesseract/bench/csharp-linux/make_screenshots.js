// Renders the captured text files in results/ as raw, unbranded PNG "terminal" screenshots (screenshots/).
// The text is never edited here: files are read and drawn as they are. Usage: node make_screenshots.js
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const R = path.join(__dirname, 'results'), S = path.join(__dirname, 'screenshots');
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const css = `body{margin:0;background:#1e1f24}
.win{margin:0;width:1180px;background:#1e1f24;font:15px/1.45 "DejaVu Sans Mono","Liberation Mono",monospace;color:#d8dae0}
.bar{background:#2b2d34;padding:9px 14px;color:#9aa0ad;font-size:13px;border-bottom:1px solid #3a3d46}
.bar i{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:7px;background:#555}
pre{margin:0;padding:14px 18px;white-space:pre-wrap;word-break:break-all}
.p{color:#7fd18b}.d{color:#8a90a0}.w{color:#e5c07b}`;
const color = t => esc(t).split('\n').map(l => l.startsWith('$ ') ? `<span class="p">${l}</span>` : /Warning|warning/.test(l) ? `<span class="w">${l}</span>` : l).join('\n');
const shell = (title, body) => `<html><head><style>${css}</style></head><body><div class="win"><div class="bar"><i></i><i></i><i></i>${esc(title)}</div><pre>${body}</pre></div></body></html>`;
async function shot(page, html, out) {
  await page.setContent(html);
  const el = await page.$('.win');
  await el.screenshot({ path: path.join(S, out) });
  console.log('wrote', out);
}
(async () => {
  const b = await chromium.launch(); const page = await b.newPage({ deviceScaleFactor: 2, viewport: { width: 1200, height: 800 } });
  // 1. the recorded terminal session
  const session = fs.readFileSync(path.join(R, 'session.txt'), 'utf8').trimEnd();
  await shot(page, shell('Ubuntu 24.04 x64 - TesseractOCR 5.5.10 on .NET 8 (results/session.txt)', color(session)), 'csharp-linux-5510-01-terminal-session.png');
  // 2. native files inside the package: 5.5.2 vs 5.5.10, straight from the unpacked .nupkg listings
  const lst = v => fs.readFileSync(path.join(R, 'raw', `package-native-files-${v}.txt`), 'utf8').trimEnd().split('\n');
  const fmt = v => lst(v).map(l => l.startsWith('#') ? `<span class="d">${esc(l.replace(/(sha256 [0-9a-f]{12})[0-9a-f]+/, '$1...'))}</span>` : esc(l.split('\t')[0].padStart(9) + '  ' + l.split('\t')[1])).join('\n');
  const html2 = `<html><head><style>${css}.cols{display:flex;gap:0}.cols pre{width:50%;box-sizing:border-box;font-size:13px;white-space:pre}.cols pre+pre{border-left:1px solid #3a3d46}</style></head><body><div class="win"><div class="bar"><i></i><i></i><i></i>unzip -l of the .nupkg files: bytes and path of every DLL / .so / .dylib / .exe (results/raw/package-native-files-*.txt)</div><div class="cols"><pre>${fmt('5.5.2')}</pre><pre>${fmt('5.5.10')}</pre></div></div></body></html>`;
  await shot(page, html2, 'csharp-linux-5510-02-package-files-5.5.2-vs-5.5.10.png');
  // 3. the input image and what the engine returned for it
  const img = fs.readFileSync(path.join(__dirname, 'work', 'clean.png')).toString('base64');
  const out = fs.readFileSync(path.join(R, 'run-output.txt'), 'utf8').split('=== ')[1].split('\n').slice(1).join('\n').trimEnd();
  const html3 = `<html><head><style>${css}img{display:block;width:1140px;margin:14px 20px;background:#fff}h6{margin:10px 20px 0;color:#8a90a0;font:13px monospace}</style></head><body><div class="win"><div class="bar"><i></i><i></i><i></i>input: work/clean.png (1400x300 px, synthetic) and output of linuxtest.dll</div><h6>INPUT IMAGE (as given to the engine)</h6><img src="data:image/png;base64,${img}"><h6>OUTPUT (results/run-output.txt)</h6><pre>${esc(out)}</pre></div></body></html>`;
  await shot(page, html3, 'csharp-linux-5510-03-input-and-output.png');
  await b.close();
})();
