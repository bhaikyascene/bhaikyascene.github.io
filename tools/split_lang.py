#!/usr/bin/env python3
"""Keep the page small: move each story's translations out of index.html into one file per
language (lang/hi.json, lang/mr.json and so on), which the app loads only when someone picks
that language. The page keeps the English text of every story. make_pwa.py calls this on every
build, so the daily edition is split the same way. The source page keeps everything; only the
built site is split.

    python3 -I tools/split_lang.py SITE_DIR      (splits SITE_DIR/index.html in place)

A story's file entry is {id: {w,h,k,y,m}}. The page gets LANGV, a short hash of each file, so a
changed file is fetched fresh and an unchanged one comes from the phone's saved copy.
"""
import json, hashlib, pathlib, sys

START, END = 'const S=[', '/*@@NEW-STORIES-ABOVE@@*/\n];'

def split(s, site):
    if 'const LANGV=' in s:
        return s, 'languages already split'
    a = s.find(START)
    if a < 0: sys.exit('split_lang: no story list in the page')
    b = s.find(END, a)
    if b < 0: sys.exit('split_lang: no end marker after the story list')
    body = s[a + len(START):b].strip().rstrip(',')
    S = json.loads('[' + body + ']')
    per = {}
    for st in S:
        for l, x in (st.pop('t', None) or {}).items():
            per.setdefault(l, {})[st['id']] = x
    d = pathlib.Path(site) / 'lang'; d.mkdir(parents=True, exist_ok=True)
    for old in d.glob('*.json'):
        if old.stem not in per: old.unlink()
    ver = {}
    for l, m in sorted(per.items()):
        raw = json.dumps(m, ensure_ascii=False, separators=(',', ':'))
        (d / (l + '.json')).write_text(raw, encoding='utf-8')
        ver[l] = hashlib.sha256(raw.encode()).hexdigest()[:10]
    rows = ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in S)
    s = s[:a] + START + '\n' + rows + ',\n' + END + '\nconst LANGV=' + json.dumps(ver) + ';' + s[b + len(END):]
    return s, 'split %d stories into %d language files' % (len(S), len(per))

def merge(s, langdir):
    """Put translations kept beside the source page (lang/<code>.json, see split_source.py) back
    into each story's t field, so the rest of the build works as before."""
    files = sorted(pathlib.Path(langdir).glob('*.json'))
    if not files: return s, 'no language files beside the source page'
    a = s.find(START); b = s.find(END, a)
    S = json.loads('[' + s[a + len(START):b].strip().rstrip(',') + ']')
    n = 0
    for f in files:
        tr = json.loads(f.read_text(encoding='utf-8'))
        for st in S:
            if st['id'] in tr: st.setdefault('t', {})[f.stem] = tr[st['id']]; n += 1
    rows = ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in S)
    s = s[:a] + START + '\n' + rows + ',\n' + END + s[b + len(END):]
    return s, 'read %d translations from %d language files' % (n, len(files))

if __name__ == '__main__':
    if len(sys.argv) != 2: sys.exit(__doc__)
    p = pathlib.Path(sys.argv[1]) / 'index.html'
    s, note = split(p.read_text(encoding='utf-8'), sys.argv[1]); p.write_text(s, encoding='utf-8'); print(note)
