"""Record read aloud audio with AI4Bharat Indic-TTS voices (MIT licence) for the
Indian languages that Piper has no voice for.

    python tools/voice_indic.py PAGE.html OUT_DIR [--ids w1,w2] [--langs mr,ta] [--models DIR]

Runs in its own Python environment (pip install torch --index-url
https://download.pytorch.org/whl/cpu, then coqui-tts[codec] six indic-numtowords).
Each language's model (about 1.45 GB) comes from the Indic-TTS GitHub release
and is deleted after use unless --keep is given. A story whose text has an
English word this tool can't spell in the language's script is skipped, so the
phone voice reads it instead of a garbled recording.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, urllib.request, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from voice import story_text, stories

REL = 'https://github.com/AI4Bharat/Indic-TTS/releases/download/v1-checkpoints-release/'
# Voices picked by Aditya on 17 Dec 2026. speed < 1 makes speech faster: the
# models talk at about two thirds of normal pace, which sounded like 0.5x.
VOICES = {
    'mr': dict(spk='female', speed=0.74), 'ta': dict(spk='male', speed=0.82),
    'gu': dict(spk='female', speed=0.64), 'kn': dict(spk='female', speed=0.78),
    'or': dict(spk='female', speed=0.80), 'pa': dict(spk='female', speed=0.84),
    'as': dict(spk='female', speed=0.76),
}
# The models' sound stops at 8 kHz, so anything above it is vocoder hiss.
AF = 'highpass=f=70,lowpass=f=7600,afftdn=nf=-30,loudnorm=I=-16:TP=-1.5:LRA=7'
BITRATE = '64k'
GAP = 0.18

W = {  # words that need the language's own spelling
 'rupee': dict(mr='रुपये', ta='ரூபாய்', gu='રૂપિયા', kn='ರೂಪಾಯಿ', or_='ଟଙ୍କା', pa='ਰੁਪਏ', as_='টকা'),
 'dollar': dict(mr='डॉलर', ta='டாலர்', gu='ડોલર', kn='ಡಾಲರ್', or_='ଡଲାର', pa='ਡਾਲਰ', as_='ডলাৰ'),
 'percent': dict(mr='टक्के', ta='சதவீதம்', gu='ટકા', kn='ಪ್ರತಿಶತ', or_='ପ୍ରତିଶତ', pa='ਪ੍ਰਤੀਸ਼ਤ', as_='শতাংশ'),
 'point': dict(mr='पूर्णांक', ta='புள்ளி', gu='પોઇન્ટ', kn='ಪಾಯಿಂಟ್', or_='ଦଶମିକ', pa='ਦਸ਼ਮਲਵ', as_='দশমিক'),
}
LAT = {  # English words seen in the stories, spelled for each language
 'wifi': dict(mr='वायफाय', ta='வைஃபை', gu='વાઇફાઇ', kn='ವೈಫೈ', or_='ୱାଇଫାଇ', pa='ਵਾਈਫਾਈ', as_='ৱাইফাই'),
 'the': dict(or_='ଦ'), 'god': dict(or_='ଗଡ୍'), 'of': dict(or_='ଅଫ୍'), 'small': dict(or_='ସ୍ମଲ୍'),
 'things': dict(or_='ଥିଙ୍ଗସ୍'), 'animal': dict(or_='ଆନିମଲ୍'), 'farm': dict(or_='ଫାର୍ମ'),
 'sapiens': dict(or_='ସାପିଏନ୍ସ'), 'moonwalk': dict(or_='ମୁନୱାକ୍'), 'air': dict(or_='ଏୟାର'),
 'india': dict(or_='ଇଣ୍ଡିଆ'), 'express': dict(or_='ଏକ୍ସପ୍ରେସ୍'), 'tribune': dict(or_='ଟ୍ରିବ୍ୟୁନ୍'),
}
# Letter names for acronyms like UPI, US, OMC.
LET = dict(
 mr='ए बी सी डी ई एफ जी एच आय जे के एल एम एन ओ पी क्यू आर एस टी यू व्ही डब्ल्यू एक्स वाय झेड',
 ta='ஏ பி சி டி ஈ எஃப் ஜி எச் ஐ ஜே கே எல் எம் என் ஓ பி க்யூ ஆர் எஸ் டி யூ வி டபிள்யூ எக்ஸ் ஒய் இசட்',
 gu='એ બી સી ડી ઈ એફ જી એચ આઈ જે કે એલ એમ એન ઓ પી ક્યુ આર એસ ટી યુ વી ડબલ્યુ એક્સ વાય ઝેડ',
 kn='ಎ ಬಿ ಸಿ ಡಿ ಇ ಎಫ್ ಜಿ ಎಚ್ ಐ ಜೆ ಕೆ ಎಲ್ ಎಂ ಎನ್ ಒ ಪಿ ಕ್ಯೂ ಆರ್ ಎಸ್ ಟಿ ಯು ವಿ ಡಬ್ಲ್ಯು ಎಕ್ಸ್ ವೈ ಜೆಡ್',
 or_='ଏ ବି ସି ଡି ଇ ଏଫ୍ ଜି ଏଚ୍ ଆଇ ଜେ କେ ଏଲ୍ ଏମ୍ ଏନ୍ ଓ ପି କ୍ୟୁ ଆର୍ ଏସ୍ ଟି ୟୁ ଭି ଡବ୍ଲ୍ୟୁ ଏକ୍ସ ୱାଇ ଜେଡ୍',
 pa='ਏ ਬੀ ਸੀ ਡੀ ਈ ਐੱਫ ਜੀ ਐੱਚ ਆਈ ਜੇ ਕੇ ਐੱਲ ਐੱਮ ਐੱਨ ਓ ਪੀ ਕਿਊ ਆਰ ਐੱਸ ਟੀ ਯੂ ਵੀ ਡਬਲਯੂ ਐਕਸ ਵਾਈ ਜ਼ੈੱਡ',
 as_='এ বি চি ডি ই এফ জি এইচ আই জে কে এল এম এন অ' + ' পি কিউ আৰ এছ টি ইউ ভি ডাব্লিউ এক্স ৱাই জেড')
HUNDRED = dict(mr='शे ', gu='સો ', or_=' ଶହ ', pa=' ਸੌ ', as_=' শ ')
def g(table, lang): return table.get(lang + '_' if lang in ('or', 'as') else lang)

NATIVE = '०१२३४५६७८९০১২৩৪৫৬৭৮৯੦੧੨੩੪੫੬੭੮੯૦૧૨૩૪૫૬૭૮૯୦୧୨୩୪୫୬୭୮୯௦௧௨௩௪௫௬௭௮௯೦೧೨೩೪೫೬೭೮೯'
DIG = str.maketrans(NATIVE, '0123456789' * 7)

# English words found in the stories, spelt in each script (made by hand in Devanagari, then
# transliterated; see latin_words.json). Add new words there as they turn up.
WORDS = json.loads((Path(__file__).with_name('latin_words.json')).read_text(encoding='utf-8'))

def normalize(text, lang):
    """Numbers, money, % and English words into words of the language.
    Returns None when an English word is left that the voice can't say."""
    from indic_numtowords import num2words
    n2w = lambda n: num2words(n, lang=lang).replace('\u200c', '').strip()
    units = {n2w(v).split()[-1] for v in (1000, 100000, 10 ** 7)}
    t = text.translate(DIG).replace('\u00a0', ' ').replace('ॲ', 'ए')
    t = re.sub(r'(?<=\d),(?=\d)', '', t)
    def money(m):
        cur = g(W['rupee'] if m.group(1) in ('₹', 'Rs', 'Rs.') else W['dollar'], lang)
        num, unit = m.group(2), (m.group(3) or '')
        return f'{num}{unit} {cur}'
    t = re.sub(r'(₹|Rs\.?|\$)\s*(\d+(?:\.\d+)?)(\s+[^\s\d₹$]\S*)?',
               lambda m: money(m) if (m.group(3) or '').strip() in units else
               f'{m.group(2)} {g(W["rupee"] if m.group(1)!="$" else W["dollar"], lang)}{m.group(3) or ""}', t)
    def num(m):
        a, b = m.group(1), m.group(2)
        v = int(a); h = g(HUNDRED, lang)
        if h is not None and 1100 <= v <= 1999 and v % 100 and not b:   # years: nineteen hundred eighty four
            s = n2w(v // 100) + h + n2w(v % 100)
        else: s = n2w(v) if len(a) <= 9 else ' '.join(n2w(int(c)) for c in a)   # the library fails past 9 digits
        if b: s += ' ' + g(W['point'], lang) + ' ' + ' '.join(n2w(int(c)) for c in b)
        return ' ' + s + ' '
    t = re.sub(r'(\d+)(?:\.(\d+))?', num, t)
    t = re.sub(r'\s*%', ' ' + g(W['percent'], lang), t)
    letters = g(LET, lang).split()
    def eng(m):
        w = m.group(0)
        if w.lower() in LAT and g(LAT[w.lower()], lang): return g(LAT[w.lower()], lang)
        if w.lower() in WORDS.get(lang, {}): return ' ' + WORDS[lang][w.lower()] + ' '
        if w.isupper() and len(w) <= 5: return ' '.join(letters[ord(c) - 65] for c in w)
        return '\x00'
    t = re.sub(r'[A-Za-z]+', eng, t)
    if '\x00' in t: return None
    return re.sub(r'\s+', ' ', t).strip()

class Engine:
    def __init__(self, lang, models, keep):
        from TTS.utils.synthesizer import Synthesizer
        self.lang, self.models, self.keep = lang, Path(models), keep
        d = self.models / lang
        if not (d / 'fastpitch').exists():
            self.models.mkdir(parents=True, exist_ok=True)
            z = self.models / (lang + '.zip')
            print('downloading', lang, file=sys.stderr)
            urllib.request.urlretrieve(REL + lang + '.zip', z)
            with zipfile.ZipFile(z) as f: f.extractall(self.models)
            z.unlink()
        # the model's config names its speaker file by a relative path
        link = self.models / 'models' / 'v1' / lang
        link.parent.mkdir(parents=True, exist_ok=True)
        if not link.exists(): link.symlink_to(d.resolve())
        cwd = os.getcwd(); os.chdir(self.models)
        try:
            self.s = Synthesizer(tts_checkpoint=str(d / 'fastpitch/best_model.pth'), tts_config_path=str(d / 'fastpitch/config.json'),
                                 tts_speakers_file=str(d / 'fastpitch/speakers.pth'), vocoder_checkpoint=str(d / 'hifigan/best_model.pth'),
                                 vocoder_config=str(d / 'hifigan/config.json'), use_cuda=False)
        finally: os.chdir(cwd)
        self.s.tts_model.length_scale = VOICES[lang]['speed']
        self.vocab = set(self.s.tts_config.characters.characters) | set(self.s.tts_config.characters.punctuations)

    def wav(self, text, path):
        import numpy as np, soundfile as sf
        if '।' not in self.vocab: text = text.replace('।', '.')
        text = ''.join(c for c in text if c in self.vocab or c in ' .,?!')
        text = re.sub(r'([.!?।])[\s.!?।]*[.!?।]', r'\1', text)   # "!!!" and the like: one mark
        sents = [x.strip() for x in re.split(r'(?<=[.!?।])\s+', text) if sum(c.isalpha() for c in x) >= 2]   # never punctuation alone
        sr = self.s.output_sample_rate; gap = np.zeros(int(sr * GAP), dtype=np.float32)
        joined = []   # a piece of one or two words (a short quote like "Excuse me.") trips the model: join it to the one before
        for x in sents:
            if joined and len(x.split()) < 3: joined[-1] += ' ' + x
            else: joined.append(x)
        if len(joined) > 1 and len(joined[0].split()) < 3: joined[1] = joined.pop(0) + ' ' + joined[0]
        out = []
        for x in joined:
            a = None
            for y in (x, re.sub(r'\s+', ' ', re.sub(r'[()\[\]"“”‘’\'?!.:;—–]+', ' ', x)).strip() + '.'):   # then once without its quotes and marks
                try: a = self.s.tts(y, speaker_name=VOICES[self.lang]['spk']); break
                except RuntimeError: pass
            if a is None:
                print('  piece skipped: %s' % x[:60], flush=True); continue
            out += [np.array(a, dtype=np.float32), gap]
        if not out: raise RuntimeError('no piece could be voiced')
        sf.write(path, np.concatenate(out[:-1]), sr)

    def mp3(self, text, out):
        with tempfile.TemporaryDirectory() as tmp:
            w = os.path.join(tmp, 'a.wav'); self.wav(text, w)
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', w, '-af', AF, '-ar', '22050', '-ac', '1',
                            '-b:a', BITRATE, str(out)], check=True)

    def close(self):
        if not self.keep:
            shutil.rmtree(self.models / self.lang, ignore_errors=True)
            try: (self.models / 'models' / 'v1' / self.lang).unlink()
            except FileNotFoundError: pass

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('page'); ap.add_argument('out')
    ap.add_argument('--ids', default=''); ap.add_argument('--langs', default=','.join(VOICES))
    ap.add_argument('--models', default=os.environ.get('BKS_INDIC', '/tmp/bks-indic'))
    ap.add_argument('--keep', action='store_true')
    a = ap.parse_args()
    out = Path(a.out) / 'audio'; todo = stories(Path(a.page))
    if a.ids: want = a.ids.split(','); todo = [d for d in todo if d['id'] in want]
    import logging; logging.disable(logging.WARNING)
    for lang in a.langs.split(','):
        (out / lang).mkdir(parents=True, exist_ok=True)
        jobs = []
        for d in todo:
            f = out / lang / (d['id'] + '.mp3')
            if f.exists(): continue
            raw = story_text(d, lang)
            text = normalize(raw, lang) if raw else None
            if text is None:
                if raw: print(lang, d['id'], 'skipped: English word', file=sys.stderr)
                continue
            jobs.append((f, text))
        if not jobs: continue
        eng = Engine(lang, a.models, a.keep)
        for f, text in jobs: eng.mp3(text, f); print(lang, f.stem, file=sys.stderr)
        eng.close()
    idx = {p.name: sorted(x.stem for x in p.glob('*.mp3')) for p in sorted(out.iterdir()) if p.is_dir()}
    (out / 'index.json').write_text(json.dumps(idx, separators=(',', ':')))

if __name__ == '__main__':
    main()
