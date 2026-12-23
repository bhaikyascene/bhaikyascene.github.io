#!/usr/bin/env python3
"""Turn the Bhai Kya Scene page (the single index.html from claude.ai) into
the installable web app (index.html and sw.js in the project folder).

Usage:  python3 tools/make_pwa.py PAGE.html [OUT_DIR]   (OUT_DIR defaults to the project folder)

It only adds what an installed app needs (manifest, icons, iPhone tags,
offline support, an install tip), adds the reading add-on (tools/engage.*), and switches off the one feature that only
works inside claude.ai (live translation through Claude). The stories and the
built-in translations are left exactly as they are, so the daily run can use
this on every new edition.
"""
import re, sys, hashlib, datetime, pathlib

HEAD = '''<meta name="description" content="India, but stranger: weird but true stories from Indian cities, towns and villages, plus Tea.">
<meta name="theme-color" content="#f8f7f4" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0e0f12" media="(prefers-color-scheme: dark)">
<meta name="application-name" content="Bhai Kya Scene">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Bhai Kya Scene">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="format-detection" content="telephone=no">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png">
<link rel="icon" type="image/png" sizes="16x16" href="favicon-16.png">
<style id="pwa-css">
html{-webkit-text-size-adjust:100%;-webkit-tap-highlight-color:transparent}
@media (display-mode:standalone){body{overscroll-behavior-y:none}}
#pwa-tip{position:fixed;left:max(12px,env(safe-area-inset-left));right:max(12px,env(safe-area-inset-right));bottom:calc(12px + env(safe-area-inset-bottom) + var(--pwa-tip-lift,0px));z-index:9999;
 max-width:520px;margin:0 auto;display:flex;gap:10px;align-items:center;padding:12px 12px 12px 14px;border:1px solid #ebe8e3;border-radius:16px;
 background:#fff;color:#141217;box-shadow:0 6px 24px rgba(0,0,0,.18);font:600 15px/1.35 system-ui,-apple-system,sans-serif}
#pwa-tip p{margin:0;flex:1}
#pwa-tip b{font-weight:800}
#pwa-tip button{min-height:44px;border:2px solid #ea580c;border-radius:99px;background:#ea580c;color:#fff;font:800 14px system-ui,sans-serif;padding:0 14px;cursor:pointer}
#pwa-tip button.x{background:transparent;min-width:44px;padding:0}
#pwa-tip svg{flex:none}
</style>
'''

TAIL = '''<script id="pwa-js">
(function(){
  if ('serviceWorker' in navigator) {
    addEventListener('load', function(){ navigator.serviceWorker.register('sw.js').catch(function(){}); });
  }
  var KEY = 'bks-pwa-tip';
  var standalone = (window.matchMedia && matchMedia('(display-mode: standalone)').matches) || navigator.standalone === true;
  if (standalone) return;
  var seen = 0; try { seen = +localStorage.getItem(KEY) || 0; } catch (e) {}
  if (seen && Date.now() - seen < 14 * 864e5) return;
  var ua = navigator.userAgent, ios = /iPhone|iPad|iPod/.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  var deferred = null;
  function lift(){ var bar = document.querySelector('nav.tabs,.tabbar,[role="tablist"]'); if (bar) { var r = bar.getBoundingClientRect(); if (r.top > innerHeight / 2) document.documentElement.style.setProperty('--pwa-tip-lift', Math.round(innerHeight - r.top) + 'px'); } }
  function close(){ var el = document.getElementById('pwa-tip'); if (el) el.remove(); try { localStorage.setItem(KEY, String(Date.now())); } catch (e) {} }
  function show(html, btn){
    if (document.getElementById('pwa-tip')) return;
    var el = document.createElement('div'); el.id = 'pwa-tip'; el.setAttribute('role', 'status');
    el.innerHTML = '<svg width="36" height="36" viewBox="0 0 36 36" aria-hidden="true"><path d="M5 9c0-3 3-5 6-5h14c3 0 6 2 6 5v9c0 3-3 5-6 5h-9l-7 7 1-7c-3 0-5-2-5-5z" fill="#ea580c" stroke="#ea580c" stroke-width="2.5" stroke-linejoin="round"/><text x="18" y="18" text-anchor="middle" font-family="system-ui" font-weight="900" font-size="11" fill="#fff">?!</text></svg><p>' + html + '</p>' +
      (btn ? '<button type="button" class="go">' + btn + '</button>' : '') + '<button type="button" class="x" aria-label="Close">&#x2715;</button>';
    document.body.appendChild(el); lift();
    el.querySelector('.x').onclick = close;
    var go = el.querySelector('.go');
    if (go) go.onclick = function(){ if (deferred) { deferred.prompt(); deferred.userChoice.finally(close); deferred = null; } else close(); };
  }
  addEventListener('beforeinstallprompt', function(e){ e.preventDefault(); deferred = e; show('<b>Get the app.</b> Add Bhai Kya Scene to your home screen.', 'Install'); });
  addEventListener('appinstalled', close);
  if (ios && /Safari/.test(ua) && !/CriOS|FxiOS|EdgiOS/.test(ua)) {
    setTimeout(function(){ show('<b>Get the app:</b> tap Share <span aria-hidden="true">&#x2191;</span>, then <b>Add to Home Screen</b>.'); }, 2500);
  }
})();
</script>
'''

def build(src, out):
    s = pathlib.Path(src).read_text(encoding='utf-8')
    # the source page may keep its translations beside it, in lang/<code>.json (split_source.py)
    import importlib.util as _iu
    _sp = _iu.spec_from_file_location('split_lang', pathlib.Path(__file__).resolve().parent / 'split_lang.py')
    _sl = _iu.module_from_spec(_sp); _sp.loader.exec_module(_sl)
    s, _note = _sl.merge(s, pathlib.Path(src).resolve().parent / 'lang')
    notes = []
    def sub(pattern, repl, label, count=1, flags=0, required=True):
        nonlocal s
        s2, n = re.subn(pattern, repl, s, count=count, flags=flags)
        if n == 0:
            (notes.append('skipped: ' + label) if not required else sys.exit('could not ' + label))
        s = s2
    # claude.ai only: search hint for the Claude app
    sub(r'\s*<meta name="claude:[^"]*" content="[^"]*">', '', 'remove claude meta', count=0, required=False)
    # viewport that reaches the screen edges (safe areas handled with env())
    sub(r'<meta name="viewport" content="[^"]*">',
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">', 'set viewport')
    # Google Fonts as a CORS request, so the offline copy is a normal file
    sub(r'<link href="(https://fonts\.googleapis\.com/[^"]+)" rel="stylesheet">',
        r'<link href="\1" rel="stylesheet" crossorigin="anonymous">', 'mark fonts crossorigin', count=0, required=False)
    sub(r'<link rel="preconnect" href="https://fonts\.googleapis\.com">',
        '<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
        'add gstatic preconnect', required=False)
    # live translation through Claude only works inside claude.ai; built-in languages stay
    sub(r"window\.claude\s*&&\s*typeof window\.claude\.use\s*===\s*'function'", 'false',
        'turn off claude.use translation', count=0, required=False)
    sub(r'window\.claude\?\.hot', 'undefined', 'turn off claude hot reload', count=0, required=False)
    left = re.findall(r'(?<!\?)window\.claude[\w.?]*', s)
    if left:
        notes.append('still mentions: ' + ', '.join(sorted(set(left))))
    if 'id="pwa-css"' in s:
        sys.exit('page already converted')
    import importlib.util
    spec = importlib.util.spec_from_file_location('engage', pathlib.Path(__file__).resolve().parent / 'engage.py')
    eng = importlib.util.module_from_spec(spec); spec.loader.exec_module(eng)
    s, note = eng.add_engage(s); notes.append(note)
    spec2 = importlib.util.spec_from_file_location('auth', pathlib.Path(__file__).resolve().parent / 'auth.py')
    auth = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(auth)
    s, note = auth.add_auth(s, live=True); notes.append(note)
    spec3 = importlib.util.spec_from_file_location('reel', pathlib.Path(__file__).resolve().parent / 'reel.py')
    reel = importlib.util.module_from_spec(spec3); spec3.loader.exec_module(reel)
    s, note = reel.add_reel(s); notes.append(note)
    i = s.index('</head>'); s = s[:i] + HEAD + s[i:]
    i = s.rindex('</body>'); s = s[:i] + TAIL + s[i:]
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    # translations go to lang/<code>.json, loaded only when someone picks that language
    spec4 = importlib.util.spec_from_file_location('split_lang', pathlib.Path(__file__).resolve().parent / 'split_lang.py')
    spl = importlib.util.module_from_spec(spec4); spec4.loader.exec_module(spl)
    s, note = spl.split(s, out); notes.append(note)
    (out / 'index.html').write_text(s, encoding='utf-8')
    # new cache name for every edition, so phones drop the old copy
    tag = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d') + '-' + hashlib.sha256(s.encode()).hexdigest()[:8]
    sw = out / 'sw.js'
    sw.write_text(re.sub(r"const VERSION = 'bks-[^']*';", "const VERSION = 'bks-%s';" % tag, sw.read_text()))
    return tag, notes

if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    tag, notes = build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else pathlib.Path(__file__).resolve().parent.parent)
    print('built', tag); [print(n) for n in notes]
