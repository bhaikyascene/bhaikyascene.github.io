#!/usr/bin/env python3
"""One-time (and safe to re-run) change to the claude.ai source page of Bhai Kya Scene: move every
story's translations (its t field) out of index.html into one file per language, lang/<code>.json,
published as files of the same artifact. A week of 30 stories a category a day would make the page
about 23 MB with translations inline, which is too big to read back in one go; without them it stays
a few MB. The page gets a small loader that fetches lang/<code>.json when that language is picked, so
the language switch keeps working on the claude.ai page. The public site's build (make_pwa.py) reads
the same files back in.

    python3 -I tools/split_source.py PAGE.html OUT_DIR    (writes OUT_DIR/index.html and OUT_DIR/lang/*.json)

lang/<code>.json is one JSON object, one story per line: {"w107":{"w":..,"h":..,"k":..,"y":"","m":..},...}
"""
import json, pathlib, sys

START, END = 'const S=[', '/*@@NEW-STORIES-ABOVE@@*/\n];'
ANCHOR = '\nfunction start(d){'
LOADER = r"""
/* @@SRC-LANG-FILES@@ Each story's translations live in this page's lang/<code>.json files, not here.
   This fetches a language's file the first time that language is picked; until it arrives stories
   show in English. The public site's build has its own loader (it sets LANGV), so this stays off there. */
(function(){
 if(typeof LANGV==='object'||typeof fetch!=='function')return;
 const got={},busy={};
 function want(){const l=st.lang;if(!l||l==='en'||got[l]||busy[l])return;busy[l]=1;
  fetch('lang/'+l+'.json',{cache:'no-cache'}).then(r=>{if(!r.ok)throw new Error('HTTP '+r.status);return r.json()})
   .then(j=>{got[l]=1;busy[l]=0;for(const s of S){const x=j[s.id];if(x)(s.t||(s.t={}))[l]=x}if(st.lang===l)all()})
   .catch(()=>{busy[l]=0})}
 const _all=all;all=function(){const r=_all.apply(this,arguments);want();return r};
})();
"""
NOTE_OLD = "t:{hi:{w,h,k,y,m},bn:{...},mr,ta,gu,kn,ml,or,pa,as} (all 10 translations, same five keys)}"
NOTE_NEW = "no t field: the 10 translations go in this page's lang/<code>.json files, see 1b)}"
NOTE_1B = """ 1b) TRANSLATIONS: for every new story, add one line to each of the 10 files lang/hi.json, lang/bn.json,
    lang/mr.json, lang/ta.json, lang/gu.json, lang/kn.json, lang/ml.json, lang/or.json, lang/pa.json and
    lang/as.json, inside the one JSON object, keyed by the story's id: "w115":{"w":..,"h":..,"k":..,"y":"","m":..},
    the same five keys as English, translated. Keep each file valid JSON. On the Monday fresh start, remove the
    same ids from these files too. Publish the changed lang files together with index.html.
"""

def split(s):
    if '@@SRC-LANG-FILES@@' in s: sys.exit('split_source: page already split')
    a = s.index(START); b = s.index(END, a)
    S = json.loads('[' + s[a + len(START):b].strip().rstrip(',') + ']')
    per = {}
    for st in S:
        for l, x in (st.pop('t', None) or {}).items(): per.setdefault(l, {})[st['id']] = x
    rows = ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in S)
    s = s[:a] + START + '\n' + rows + ',\n' + END + s[b + len(END):]
    if s.count(ANCHOR) != 1: sys.exit('split_source: start() not found once')
    s = s.replace(ANCHOR, LOADER + ANCHOR, 1)
    if NOTE_OLD in s: s = s.replace(NOTE_OLD, NOTE_NEW, 1)
    s = s.replace('same shape and rules (real quirky finance stories from anywhere in the world, with sources, all 10 translations)',
                  'same shape and rules (real quirky finance stories from anywhere in the world, with sources, translations in the lang files)', 1)
    i = s.find(' 2) EDITION:')
    if i > 0: s = s[:i] + NOTE_1B + s[i:]
    return s, per, len(S)

def lang_json(m):
    return '{\n' + ',\n'.join(json.dumps(k) + ':' + json.dumps(v, ensure_ascii=False, separators=(',', ':')) for k, v in m.items()) + '\n}\n'

if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    s, per, n = split(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))
    out = pathlib.Path(sys.argv[2]); (out / 'lang').mkdir(parents=True, exist_ok=True)
    (out / 'index.html').write_text(s, encoding='utf-8')
    for l, m in per.items(): (out / 'lang' / (l + '.json')).write_text(lang_json(m), encoding='utf-8')
    print('split %d stories; %d language files; page %d bytes' % (n, len(per), len(s.encode())))
