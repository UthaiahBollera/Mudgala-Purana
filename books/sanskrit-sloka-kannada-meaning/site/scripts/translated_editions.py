"""Export only internally complete translated chapters from immutable Kannada snapshots."""
from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re

import content_api as api
import canonical_sanskrit
import edition_ui

CONFIG = {
    'mr': dict(title='मुद्गल पुराण', name='मराठी', chapter='अध्याय', khanda='खंड', meaning='अर्थ', verses='श्लोक', home='अध्यायसूची', uncertain='मूळ पाठात किंवा कन्नड अर्थात हा भाग अस्पष्ट आहे.', gap='मूळ श्लोक उपलब्ध नाही.'),
    'gu': dict(title='મુદ્ગલ પુરાણ', name='ગુજરાતી', chapter='અધ્યાય', khanda='ખંડ', meaning='અર્થ', verses='શ્લોક', home='અધ્યાયોની યાદી', uncertain='મૂળ પાઠમાં અથવા કન્નડ અર્થમાં આ ભાગ અસ્પષ્ટ છે.', gap='મૂળ શ્લોક ઉપલબ્ધ નથી.'),
    'sa': dict(title='मुद्गलपुराणम्', name='संस्कृतम्', chapter='अध्यायः', khanda='खण्डः',
               meaning='सरलार्थः', verses='श्लोकः', home='अध्यायसूची',
               uncertain='मूलपाठे अथवा कन्नडार्थे अनिश्चितता अस्ति।', gap='अस्य श्लोकस्य पाठो नोपलभ्यते।'),
    'en': dict(title='Mudgala Purana', name='English', chapter='Chapter', khanda='Khanda',
               meaning='Meaning', verses='Verse', home='Chapter list',
               uncertain='The source text or Kannada explanation has an uncertain reading.', gap='The source verse is not available.'),
    'hi': dict(title='मुद्गल पुराण', name='हिन्दी', chapter='अध्याय', khanda='खण्ड',
               meaning='अर्थ', verses='श्लोक', home='अध्याय सूची',
               uncertain='मूल पाठ या कन्नड़ अर्थ में यह अंश अस्पष्ट है।', gap='मूल श्लोक उपलब्ध नहीं है।'),
    'fr': dict(title='Mudgala Purana', name='Français', chapter='Chapitre', khanda='Khanda',
               meaning='Sens', verses='Verset', home='Liste des chapitres',
               uncertain='La lecture du texte source ou de son explication kannada est incertaine.', gap='Le verset source est indisponible.'),
    'ta': dict(title='முத்கல புராணம்', name='தமிழ்', chapter='அத்தியாயம்', khanda='காண்டம்',
               meaning='பொருள்', verses='சுலோகம்', home='அத்தியாயப் பட்டியல்',
               uncertain='மூலப் பாடத்திலோ கன்னட விளக்கத்திலோ ஐயம் உள்ளது.', gap='மூலச் சுலோகம் கிடைக்கவில்லை.'),
    'te': dict(title='ముద్గల పురాణం', name='తెలుగు', chapter='అధ్యాయం', khanda='ఖండం',
               meaning='అర్థం', verses='శ్లోకం', home='అధ్యాయాల జాబితా',
               uncertain='మూలపాఠంలో లేదా కన్నడ వివరణలో ఈ భాగం అనిశ్చితంగా ఉంది.', gap='మూల శ్లోకం అందుబాటులో లేదు.'),
    'ru': dict(title='Мудгала-пурана', name='Русский', chapter='Глава', khanda='Кханда', meaning='Смысл', verses='Стих', home='Список глав', uncertain='Чтение исходного текста или толкования на каннада неясно.', gap='Исходный стих недоступен.'),
    'zh': dict(title='《穆德伽罗往世书》', name='简体中文', chapter='章', khanda='篇', meaning='释义', verses='偈颂', home='章节目录', uncertain='原文或卡纳达语释义在此处有疑义。', gap='未找到此偈颂的原文。'),
    'ar': dict(title='مودغالا بورانا', name='العربية', chapter='الفصل', khanda='القسم', meaning='المعنى', verses='البيت', home='قائمة الفصول', uncertain='في قراءة النص الأصلي أو شرحه بالكنادية موضع غير مؤكد.', gap='النص الأصلي لهذا البيت غير متاح.'),
    'ml': dict(title='മുദ്ഗലപുരാണം', name='മലയാളം', chapter='അധ്യായം', khanda='ഖണ്ഡം', meaning='അർത്ഥം', verses='ശ്ലോകം', home='അധ്യായപ്പട്ടിക', uncertain='മൂലപാഠത്തിലോ കന്നഡ വ്യാഖ്യാനത്തിലോ ഈ ഭാഗം അവ്യക്തമാണ്.', gap='മൂലശ്ലോകം ലഭ്യമല്ല.'),
    'as': dict(title='মুদ্গল পুৰাণ', name='অসমীয়া', chapter='অধ্যায়', khanda='খণ্ড', meaning='অৰ্থ', verses='শ্লোক', home='অধ্যায়ৰ তালিকা', uncertain='মূল পাঠ বা কন্নড় ব্যাখ্যাত এই অংশ অস্পষ্ট।', gap='মূল শ্লোকটো উপলব্ধ নহয়।'),
    'or': dict(title='ମୁଦ୍ଗଲ ପୁରାଣ', name='ଓଡ଼ିଆ', chapter='ଅଧ୍ୟାୟ', khanda='ଖଣ୍ଡ', meaning='ଅର୍ଥ', verses='ଶ୍ଲୋକ', home='ଅଧ୍ୟାୟ ସୂଚୀ', uncertain='ମୂଳ ପାଠ କିମ୍ବା କନ୍ନଡ ବ୍ୟାଖ୍ୟାରେ ଏହି ଅଂଶ ଅସ୍ପଷ୍ଟ।', gap='ମୂଳ ଶ୍ଲୋକ ଉପଲବ୍ଧ ନାହିଁ।'),
    'es': dict(title='Mudgala Purana', name='Español', chapter='Capítulo', khanda='Khanda', meaning='Significado', verses='Verso', home='Lista de capítulos', uncertain='La lectura del texto original o de su explicación en kannada es incierta.', gap='El verso original no está disponible.'),
    'de': dict(title='Mudgala-Purana', name='Deutsch', chapter='Kapitel', khanda='Khanda', meaning='Bedeutung', verses='Vers', home='Kapitelliste', uncertain='Die Lesart des Ausgangstextes oder der Kannada-Erklärung ist unsicher.', gap='Der ursprüngliche Vers ist nicht verfügbar.'),
    'pt': dict(title='Mudgala Purana', name='Português', chapter='Capítulo', khanda='Khanda', meaning='Significado', verses='Verso', home='Lista de capítulos', uncertain='A leitura do texto original ou da explicação em canarês é incerta.', gap='O verso original não está disponível.'),
    'ja': dict(title='ムドガラ・プラーナ', name='日本語', chapter='章', khanda='カンダ', meaning='意味', verses='詩節', home='章一覧', uncertain='原文またはカンナダ語の解説に、解釈が確定していない箇所があります。', gap='原文の詩節が確認できません。'),
}
SCRIPT = {'mr':'sa-Deva', 'gu':'sa-Gujr', 'sa':'sa-Deva', 'hi':'sa-Deva', 'en':'sa-Latn', 'fr':'sa-Latn',
          'ta':'sa-Taml', 'te':'sa-Telu', 'ru':'sa-Latn', 'zh':'sa-Latn', 'ar':'sa-Latn',
          'ml':'sa-Mlym', 'as':'sa-Beng', 'or':'sa-Orya',
          'es':'sa-Latn', 'de':'sa-Latn', 'pt':'sa-Latn', 'ja':'sa-Latn'}
MEANING_SCRIPT = {'mr':r'[\u0900-\u097f]', 'gu':r'[\u0a80-\u0aff]', 'sa':r'[\u0900-\u097f]', 'hi':r'[\u0900-\u097f]',
                  'en':r'[A-Za-z]', 'fr':r'[A-Za-z]', 'ta':r'[\u0b80-\u0bff]',
                  'te':r'[\u0c00-\u0c7f]', 'ru':'[\u0400-\u04ff]', 'zh':'[\u3400-\u9fff]', 'ar':'[\u0620-\u064a]',
                  'ml':r'[\u0d00-\u0d7f]', 'as':r'[\u0980-\u09ff]', 'or':r'[\u0b00-\u0b7f]',
                  'es':r'[A-Za-z]', 'de':r'[A-Za-z]', 'pt':r'[A-Za-z]', 'ja':r'[\u3040-\u30ff\u3400-\u9fff]'}
# Brahmic Unicode aligns the ordinary Kannada letters, signs and digits with
# Devanagari. The two legacy verse delimiters are explicit exceptions, not edits
# to the Kannada source. Fail closed for any unknown Kannada code point.
MAP = {i: chr(i - 0x380) for i in (
    *range(0xC81,0xC84), *range(0xC85,0xC8D), *range(0xC8E,0xC91),
    *range(0xC92,0xCA9), *range(0xCAA,0xCB4), *range(0xCB5,0xCBA),
    *range(0xCBC,0xCC5), *range(0xCC6,0xCC9), *range(0xCCA,0xCCE),
    *range(0xCE0,0xCE4), *range(0xCE6,0xCF0))}
MAP.update({0xCD5:'\u0955', 0xCD6:'\u0948', 0xCE4:'।', 0xCE5:'॥'})

def deva(s):
    for x in s:
        if 0xC80 <= ord(x) <= 0xCFF and ord(x) not in MAP:
            raise ValueError(f'Unsupported Kannada Sanskrit source character U+{ord(x):04X}')
    return s.translate(MAP)

CONSONANTS = dict(zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरऱलळवशषसह", "k kh g gh ṅ c ch j jh ñ ṭ ṭh ḍ ḍh ṇ t th d dh n p ph b bh m y r ṟ l ḷ v ś ṣ s h".split(), strict=True))
INDEPENDENT = dict(zip("अआइईउऊऋॠऌॡऎएऐऒओऔ", "a ā i ī u ū ṛ ṝ ḷ ḹ ĕ e ai ŏ o au".split(), strict=True))
MATRAS = dict(zip("ािीुूृॄॢॣॆेैॊोौ", "ā i ī u ū ṛ ṝ ḷ ḹ ĕ e ai ŏ o au".split(), strict=True))
SIGNS = dict(zip("ंँःऽॐ।॥", ["ṁ","m̐","ḥ","’","oṁ","|","||"], strict=True))
SIGNS.update({char:str(i) for i,char in enumerate("०१२३४५६७८९")})

def roman(s):
    parts = []
    pending = False
    for char in s:
        if char == '्' and pending:
            pending = False
            continue
        if char in MATRAS and pending:
            parts.append(MATRAS[char])
            pending = False
            continue
        if pending:
            parts.append('a')
        pending = char in CONSONANTS
        if pending:
            parts.append(CONSONANTS[char])
        elif char in INDEPENDENT:
            parts.append(INDEPENDENT[char])
        elif char in SIGNS:
            parts.append(SIGNS[char])
        elif char not in "\u200c\u200d":
            assert not '\u0900' <= char <= '\u097f', f'Unsupported transliteration character U+{ord(char):04X}'
            parts.append(char)
    if pending:
        parts.append('a')
    result = ''.join(parts)
    result = re.sub(r'(^|[|]+\s*)([a-zṛṅñṭḍṇśṣḷāīū])', lambda m:m[1]+m[2].upper(), result)
    return re.sub(r'\bgaṇeś', 'Gaṇeś',result)

# Independent mappings for the supported Sanskrit letters only. Fail closed on
# an unrecognized Sanskrit character, rather than silently mixing scripts.
# Tamil uses conventional superscripts to preserve Sanskrit consonant contrasts.
# Dependent vowel marks or the pulli must attach before a superscript.
# References: Unicode Core Specification 17 ch. 12; Lipi Lekhika Script Guide.
TELUGU = {v: chr(k - 0x80) for k,v in MAP.items()
          if isinstance(v,str) and v not in ('।','॥') and k not in (0xCD5,0xCD6)}
TELUGU.update({'ँ':'ఁ', 'ं':'ం', 'ः':'ః', 'ऽ':'ఽ', 'ॐ':'ఓం', '।':'।', '॥':'॥'})
TAMIL_CONSONANTS = dict(zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरऱलळवशषसह",
    "க க² க³ க⁴ ங ச ச² ஜ ஜ² ஞ ட ட² ட³ ட⁴ ண த த² த³ த⁴ ந ப ப² ப³ ப⁴ ம ய ர ற ல ள வ ஶ ஷ ஸ ஹ".split(), strict=True))
TAMIL_VOWELS = dict(zip("अआइईउऊऋॠऌॡऎएऐऒओऔ",
    "அ ஆ இ ஈ உ ஊ ரு² ரூ² லு² லூ² எ ஏ ஐ ஒ ஓ ஔ".split(), strict=True))
TAMIL_MARKS = dict(zip("ािीुूृॄॢॣॆेैॊोौ्",
    "ா ி ீ ு ூ ்ரு² ்ரூ² ்லு² ்லூ² ெ ே ை ொ ோ ௌ ்".split(), strict=True))
TAMIL_OTHER = {'ं':'ஂ','ँ':'ம்³','ः':'ஃ','ऽ':'(அ)','ॐ':'ௐ','।':'।','॥':'॥'}
TAMIL_OTHER.update(dict(zip("०१२३४५६७८९", "௦௧௨௩௪௫௬௭௮௯", strict=True)))

def to_telugu(text):
    if any('\u0900' <= c <= '\u097f' and c not in TELUGU for c in text):
        raise ValueError('Unsupported Telugu transliteration source character')
    return ''.join(TELUGU.get(c,c) for c in text)

def to_tamil(text):
    parts = []
    i = 0
    while i < len(text):
        char=text[i]
        i+=1
        if char in TAMIL_CONSONANTS:
            cons=TAMIL_CONSONANTS[char]
            mark=''
            if i < len(text) and text[i] in TAMIL_MARKS:
                mark=TAMIL_MARKS[text[i]]
                i+=1
            # Vocalic r/l uses a compound mark that ends in its own digit.
            if mark.startswith('்') and len(mark)>1:
                parts.append(cons[0]+mark[0]+cons[1:]+mark[1:])
            else:
                parts.append(cons[0]+mark+cons[1:])
        elif char in TAMIL_VOWELS or char in TAMIL_OTHER:
            parts.append(TAMIL_VOWELS.get(char) or TAMIL_OTHER[char])
        elif '\u0900' <= char <= '\u097f':
            raise ValueError(f'Unsupported Tamil transliteration source character U+{ord(char):04X}')
        else:
            parts.append(char)
    return ''.join(parts)

# Sanskrit spellings checked against Lipi Lekhika v1.1.0 and round-tripped
# for every published verse. Unknown letters fail closed on later chapters.
LOCAL_SOURCE_ALPHABET = 'ंःअआइउऊएकखगघङचछजञटठडणतथदधनपबभमयरलवशषसहऽािीुूृेैोौ्।॥०१२३४५६७८९'
LOCAL_SCRIPT_MAP = {
    'gu': dict(zip(LOCAL_SOURCE_ALPHABET, 'ંઃઅઆઇઉઊએકખગઘઙચછજઞટઠડણતથદધનપબભમયરલવશષસહઽાિીુૂૃેૈોૌ્।॥૦૧૨૩૪૫૬૭૮૯', strict=True)) | {'ॄ': 'ૄ', 'ई': 'ઈ', 'ऐ': 'ઐ', 'ढ': 'ઢ', 'फ': 'ફ', 'ऋ': 'ઋ'},
    'ml': dict(zip(LOCAL_SOURCE_ALPHABET, 'ംഃഅആഇഉഊഏകഖഗഘങചഛജഞടഠഡണതഥദധനപബഭമയരലവശഷസഹഽാിീുൂൃേൈോൗ്।॥൦൧൨൩൪൫൬൭൮൯', strict=True)) | {'ॄ': 'ൄ', 'ई': 'ഈ', 'ऐ': 'ഐ', 'ढ': 'ഢ', 'फ': 'ഫ', 'ऋ': 'ഋ'},
    'as': dict(zip(LOCAL_SOURCE_ALPHABET, 'ংঃঅআইউঊএকখগঘঙচছজঞটঠডণতথদধনপবভমযৰলৱশষসহঽািীুূৃেৈোৌ্।॥০১২৩৪৫৬৭৮৯', strict=True)) | {'ॄ': 'ৄ', 'ई': 'ঈ', 'ऐ': 'ঐ', 'ढ': 'ঢ', 'फ': 'ফ', 'ऋ': 'ঋ'},
    'or': dict(zip(LOCAL_SOURCE_ALPHABET, 'ଂଃଅଆଇଉଊଏକଖଗଘଙଚଛଜଞଟଠଡଣତଥଦଧନପବଭମୟରଲଵଶଷସହଽାିୀୁୂୃେୈୋୌ୍।॥୦୧୨୩୪୫୬୭୮୯', strict=True)) | {'ॄ': 'ୄ', 'ई': 'ଈ', 'ऐ': 'ଐ', 'ढ': 'ଢ', 'फ': 'ଫ', 'ऋ': 'ଋ'},
}


def to_local_script(code, text):
    table = LOCAL_SCRIPT_MAP[code]
    missing = {c for c in text if '\u0900' <= c <= '\u097f' and c not in table}
    if missing:
        raise ValueError(f'Unsupported {code} Sanskrit source characters: '+', '.join(f'U+{ord(c):04X}' for c in sorted(missing)))
    return ''.join(table.get(c, c) for c in text)


def shloka(code, original):
    d=deva(original)
    if code in LOCAL_SCRIPT_MAP:
        return to_local_script(code, d)
    return {'sa-Latn':roman, 'sa-Taml':to_tamil, 'sa-Telu':to_telugu}.get(SCRIPT[code],lambda s:s)(d)


def verse_shloka(code, v):
    if code == 'sa' and 'sa-Deva' in v['sanskrit']:
        return v['sanskrit']['sa-Deva']
    return shloka(code, v['sanskrit']['sa-Knda'])


def source_sha(verses):
    keys = ('id','status','sanskrit','translations','sanskritReadingUncertain','translationReadingUncertain')
    return sha256(api.serialized([{k:v[k] for k in keys if k in v} for v in verses])).hexdigest()

def paths(code,k=None,c=None):
    web=f'/{code}/mudgala-purana/'
    endpoint=f'/api/v1/editions/{code}'
    if k is None:
        return web,endpoint+'.json'
    web+=f'khanda-{k}/'
    endpoint+=f'/khandas/{k}'
    return (web,endpoint+'.json') if c is None else (web+f'{c}/',endpoint+f'/chapters/{c}.json')

def nav(code,k,c):
    web,endpoint=paths(code,k,c)
    return dict(id=f'{k}.{c}',number=c,webUrl=web,apiUrl=endpoint)

def load(out, root):
    editions = {}
    for code in CONFIG:
        chapters = {}
        for p in sorted((root/code).glob('*/*.json')):
            k,c=int(p.parent.name),int(p.stem)
            doc=json.loads(p.read_text(encoding='utf-8'))
            source=api.load(out,k,c)
            assert doc['sourceSha256']==source_sha(source['verses']), (code,k,c,'source changed')
            if 'canonicalSourceSha256' in doc:
                assert code == 'sa', ('canonical override restricted to Sanskrit',code,k,c)
                source=canonical_sanskrit.source(root.parent/'sanskrit-canonical',k,c,source,doc,deva)
            expected={v['id'] for v in source['verses'] if v['status']=='text'}
            assert set(doc['meanings'])==expected, (code,k,c,'incomplete or extra verse IDs')
            for v in source['verses']:
                if v['status']!='text':
                    continue
                m=doc['meanings'][v['id']]
                assert isinstance(m,str) and m.strip() and not re.search(r'[\u0c80-\u0cff]',m), v['id']
                assert re.search(MEANING_SCRIPT[code],m), (code,v['id'])
                assert verse_shloka(code, v), (code,v['id'])
            chapters[k,c]=(source,doc)
        if chapters:
            editions[code]=chapters
    return editions

def home_cards(page, editions, total_chapters):
    for code, chapters in editions.items():
        available = ' '.join(f'{k}.{c}' for k,c in sorted(chapters))
        coverage = f'{len(chapters)} of {total_chapters} chapters'
        first = paths(code,*min(chapters))[0]
        pat=rf'(<li data-lang="[^"]+" data-available=")false("><div class="lang-cell">)(<span class="lang-name"><span class="native" lang="{code}"[^>]*>[^<]+</span>.*?</span>)<span class="lang-state">Not yet available</span></div></li>'
        page,n = re.subn(pat,lambda m:m[1]+f'true"><a class="lang-cell available" data-edition="{code}" data-edition-page="{paths(code)[0]}" data-published-chapters="{available}" href="{first}">'+m[3]+f'<span class="lang-state"><span data-language-action>Read online</span><small class="language-coverage">{coverage}</small></span></a></li>',page)
        assert n==1,(code,'missing language card')
    # Keep published editions discoverable with or without JavaScript.
    pattern=r'(<ul class="lang-list" id="language-list"[^>]*>)(.*?)</ul>'
    def separate(match):
        listed=re.findall(r'<li data-lang=.*?</li>',match[2],re.S)
        published=[row for row in listed if 'data-available="true"' in row]
        unlisted=[row for row in listed if 'data-available="false"' in row]
        assert len(published)==len(editions)+1 and len(listed)==len(published)+len(unlisted)
        # Planned language entries remain private build-time inventory only.
        return match[1]+'\n'.join(published)+'</ul>'
    page,n=re.subn(pattern,separate,page,count=1,flags=re.S)
    assert n==1
    return page

def audio_allowlist(path):
    """Opt translated editions into the existing verified Kannada API tracks.

    A missing edition or chapter grants no access. No locales generate or store
    their own copy of the Sanskrit recordings.
    """
    data=json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data,dict):
        raise ValueError('Translated audio policy must map edition to chapter IDs')
    result={}
    for code, chapters in data.items():
        if (code not in CONFIG or not isinstance(chapters,list)
                or any(not isinstance(ch,str) or not re.fullmatch(r'[1-9]\.[1-9][0-9]*',ch) for ch in chapters)
                or len(chapters)!=len(set(chapters))):
            raise ValueError(f'Invalid translated audio policy for {code}')
        result[code]=frozenset(chapters)
    return result


def render(out, editions, edition_template, list_template, section_over, write, make_reader):
    summaries=[]
    routes=[]
    audio_chapters=audio_allowlist(Path(__file__).resolve().parents[1]/'redesign'/'translated-audio.json')
    for code,chapters in editions.items():
        cfg=CONFIG[code]
        web,endpoint=paths(code)
        localized=edition_ui.localize(list_template,code,cfg['title']).replace(
            'href="/kn/about-the-purana/"','href="/about-the-purana/"').replace(
            'href="/kn/our-mission/"','href="/our-mission/"').replace(
            'href="/kn/mudgala-purana/khanda-1/1/"',f'href="{paths(code,*min(chapters))[0]}"')
        localized=localized.replace('href="/kn/mudgala-purana/"',f'href="{web}"').replace(' aria-current="page"','')
        localized=localized.replace('<a class="mast-brand" href="/">',f'<a class="mast-brand" href="{web}">')
        assert f'<html lang="{code}"{edition_ui.direction_attribute(code)}>' in localized
        script=SCRIPT[code]
        lang={'sanskrit':[script],'translations':[code]}
        rev=sha256(api.serialized([(f'{k}.{c}',doc) for (k,c),(_,doc) in sorted(chapters.items())])).hexdigest()
        meta=dict(apiVersion=1,contentRevision=rev,edition=code)
        volumes=defaultdict(list)
        totals=Counter()
        for (k,c),(source,doc) in sorted(chapters.items()):
            volumes[k].append(c)
            totals.update(v['status'] for v in source['verses'])
        sequence=sorted(chapters)
        kh_summaries=[]
        def pub(route,title,body):
            write(route,section_over(localized,escape(title),f'{cfg["title"]} · {title}',body))
            routes.append(route)
        for k,cs in sorted(volumes.items()):
            kw,ka=paths(code,k)
            kl=f'{cfg["khanda"]} {k}'
            items=[dict(**nav(code,k,c),verseCount=sum(v['status']=='text' for v in chapters[k,c][0]['verses'])) for c in cs]
            ks=dict(number=k,chapterCount=len(items),webUrl=kw,apiUrl=ka)
            kh_summaries.append(ks)
            api.emit(out,ka,dict(**meta,**ks,chapters=items))
            pub(kw,kl,edition_ui.list_markup((i['webUrl'], f'{cfg["chapter"]} {i["number"]}') for i in items))
            for c in cs:
                source, doc = chapters[k,c]
                ch=nav(code,k,c)
                share_audio=ch['id'] in audio_chapters.get(code,())
                j=sequence.index((k,c))
                prev=nav(code,*sequence[j-1]) if j else None
                following=nav(code,*sequence[j+1]) if j+1<len(sequence) else None
                body=f'<section id="ch{c}"><h2>{escape(cfg["chapter"])} {c}</h2>'
                canonical_source=source.get('canonicalSanskritSource')
                if canonical_source and (canonical_source['missingPrintedNumbers'] or canonical_source['duplicatePrintedNumbers'] or canonical_source['outOfOrder']):
                    note='मूलप्रतेः श्लोकसङ्ख्याक्रमः यथाप्राप्तः रक्षितः।'
                    missing=canonical_source['missingPrintedNumbers']
                    duplicates=canonical_source['duplicatePrintedNumbers']
                    if missing: note += ' अनुपलब्धाः सङ्ख्याः: '+', '.join(map(str,missing))+'।'
                    if duplicates: note += ' पुनरुक्ताः सङ्ख्याः: '+', '.join(duplicates)+'।'
                    body+=f'<p class="source-note" lang="sa">{escape(note)}</p>'
                verses=[]
                blocks=[]
                for v0 in source['verses']:
                    v={key:v0[key] for key in ('id','anchor','number','status','sanskritReadingUncertain','translationReadingUncertain','canonicalPdfPage','printedOccurrence','canonicalOrdinal') if key in v0}
                    v['webUrl']=ch['webUrl']+'#'+v['anchor']
                    blocks.append(dict(type='verse',verseId=v['id']))
                    body+=f'<article id="{v["anchor"]}" tabindex="-1">'
                    if v['status']=='text':
                        sloka=verse_shloka(code,v0)
                        meaning=doc['meanings'][v['id']]
                        v.update(sanskrit={script:sloka},translations={code:meaning})
                        if share_audio and 'audio' in v0:
                            v['audio']=v0['audio']
                        alternate_script=f' data-devanagari="{escape(deva(v0["sanskrit"]["sa-Knda"]),quote=True)}"' if script=='sa-Latn' else ''
                        verse_html=f'<p class="verse" lang="{script}"{edition_ui.shloka_direction_attribute(code, script)}{alternate_script}><a class="num" href="#{v["anchor"]}">{v["number"]}</a> {escape(sloka)}</p>'
                        body+=verse_html
                        if canonical_source and code=='sa':
                            detail=doc['details'][v['id']]
                            v['translationDetails']={'sa':detail}
                            body+='<div class="meaning sa-meaning-details" lang="sa">'
                            body+=f'<p class="sa-simple"><strong>{cfg["meaning"]}:</strong> {escape(meaning)}</p>'
                            body+='<h3>पदार्थः</h3><table class="sa-padartha"><thead><tr><th scope="col">पदम्</th><th scope="col">अर्थः</th></tr></thead><tbody>'
                            body+=''.join(f'<tr><td>{escape(row["padam"])}</td><td>{escape(row["artha"])}</td></tr>' for row in detail['padartha'])
                            body+='</tbody></table><h3>विस्तृतभावार्थः</h3>'
                            body+=''.join(f'<p class="sa-bhavartha">{escape(p)}</p>' for p in detail['bhavartha'])
                            if detail['uncertainty']:
                                body+='<h3>पाठसम्बद्धा अनिश्चितता</h3>'+''.join(f'<p class="sa-uncertainty">{escape(note)}</p>' for note in detail['uncertainty'])
                            body+='</div>'
                        else:
                            body+=f'<p class="meaning" lang="{code}"><strong>{cfg["meaning"]}:</strong> {escape(meaning)}</p>'
                            if v.get('sanskritReadingUncertain') or v.get('translationReadingUncertain'):
                                body+=f'<p><small>{cfg["uncertain"]}</small></p>'
                    else:
                        v.update(sanskrit={},translations={},note={'language': code,'text':cfg['gap']})
                        body+=f'<p>{cfg["gap"]}</p>'
                    body+='</article>'
                    verses.append(v)
                body+='</section>'
                others=[(l,CONFIG[l]['name'],paths(l,k,c)[0]) for l,records in editions.items()
                        if l!=code and (k,c) in records]
                routes.append(make_reader(k,c,body,has_audio=any('audio' in v for v in verses),
                                          code=code,cfg=cfg,available=volumes,alternate=others))
                api.emit(out,ch['apiUrl'],dict(**meta,**ch,khanda=k,verses=verses,blocks=blocks,
                         languages=lang,readerHtml=body,previous=prev,next=following,**({'canonicalSanskritSource':canonical_source} if canonical_source else {})))
        write(web,edition_ui.edition_shell(edition_template,code,cfg,web,web+'chapters/',
              paths(code,*min(chapters))[0],len(volumes),len(chapters)))
        routes.append(web)
        pub(web+'chapters/',edition_ui.label(code,'ಎಲ್ಲ ಖಂಡಗಳು ಮತ್ತು ಅಧ್ಯಾಯಗಳು'),
            edition_ui.list_markup((paths(code,k)[0],f'{cfg["khanda"]} {k} · {edition_ui.quantity(code,len(cs),"chapter")}')
                                  for k,cs in sorted(volumes.items())))
        summary=dict(code=code,title=cfg['title'],webUrl=web,apiUrl=endpoint,languages=lang,
                     khandaCount=len(volumes),chapterCount=len(chapters),verseCountsByStatus=dict(totals))
        api.emit(out,endpoint,dict(**meta,**summary,khandas=kh_summaries,downloads={}))
        summaries.append((summary,rev))
    if summaries:
        path=out/'api/v1/catalog.json'
        catalog=json.loads(path.read_text(encoding='utf-8'))
        catalog['contentRevision']=sha256(api.serialized([catalog['contentRevision'],*[r for _,r in summaries]])).hexdigest()
        catalog['editions'].extend(s for s,_ in summaries)
        api.emit(out,'/api/v1/catalog.json',catalog)
    return routes
