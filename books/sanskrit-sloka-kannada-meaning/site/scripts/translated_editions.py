"""Export only internally complete translated chapters from immutable Kannada snapshots."""
from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re

import content_api as api
import edition_ui

CONFIG = {
    'sa': dict(title='मुद्गलपुराणम्', name='संस्कृतम्', chapter='अध्यायः', khanda='खण्डः',
               meaning='अर्थः', verses='श्लोकः', home='अध्यायसूची',
               uncertain='मूलपाठे अथवा कन्नडार्थे अनिश्चितता अस्ति।', gap='अस्य श्लोकस्य पाठो नोपलभ्यते।'),
    'en': dict(title='Mudgala Purana', name='English', chapter='Chapter', khanda='Khanda',
               meaning='Meaning', verses='Verse', home='Chapter list',
               uncertain='The source text or Kannada explanation has an uncertain reading.', gap='The source verse is not available.'),
    'hi': dict(title='मुद्गल पुराण', name='हिन्दी', chapter='अध्याय', khanda='खण्ड',
               meaning='अर्थ', verses='श्लोक', home='अध्याय सूची',
               uncertain='मूल पाठ या कन्नड़ अर्थ में यह अंश अस्पष्ट है।', gap='मूल श्लोक उपलब्ध नहीं है।'),
}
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
            expected={v['id'] for v in source['verses'] if v['status']=='text'}
            assert set(doc['meanings'])==expected, (code,k,c,'incomplete or extra verse IDs')
            for v in source['verses']:
                if v['status']!='text':
                    continue
                m=doc['meanings'][v['id']]
                assert isinstance(m,str) and m.strip() and not re.search(r'[\u0c80-\u0cff]',m), v['id']
                assert code=='en' or re.search(r'[\u0900-\u097f]',m), v['id']
                original=deva(v['sanskrit']['sa-Knda'])
                if code=='en': roman(original)
            chapters[k,c]=(source,doc)
        if chapters:
            editions[code]=chapters
    return editions

def home_cards(page, editions):
    for code in editions:
        pat=rf'(<li data-lang="[^"]+" data-available=")false("><div class="lang-cell">)(<span class="lang-name"><span class="native" lang="{code}"[^>]*>[^<]+</span>.*?</span>)<span class="lang-state">Not yet available</span></div></li>'
        page,n = re.subn(pat,lambda m:m[1]+f'true"><a class="lang-cell available" data-edition="{code}" data-edition-page="{paths(code)[0]}" href="{paths(code)[0]}">'+m[3]+'<span class="lang-state">View edition<span class="cell-cue" aria-hidden="true">›</span></span></a></li>',page)
        assert n==1,(code,'missing language card')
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
        assert f'<html lang="{code}">' in localized
        script='sa-Latn' if code=='en' else 'sa-Deva'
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
                verses=[]
                blocks=[]
                for v0 in source['verses']:
                    v={key:v0[key] for key in ('id','anchor','number','status','sanskritReadingUncertain','translationReadingUncertain') if key in v0}
                    v['webUrl']=ch['webUrl']+'#'+v['anchor']
                    blocks.append(dict(type='verse',verseId=v['id']))
                    body+=f'<article id="{v["anchor"]}" tabindex="-1">'
                    if v['status']=='text':
                        sloka=deva(v0['sanskrit']['sa-Knda'])
                        meaning=doc['meanings'][v['id']]
                        sloka=roman(sloka) if code=='en' else sloka
                        v.update(sanskrit={script:sloka},translations={code:meaning})
                        if share_audio and 'audio' in v0:
                            v['audio']=v0['audio']
                        body+=f'<p class="verse" lang="{script}"><a class="num" href="#{v["anchor"]}">{v["number"]}</a> {escape(sloka)}</p><p class="meaning" lang="{code}"><strong>{cfg["meaning"]}:</strong> {escape(meaning)}</p>'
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
                         languages=lang,readerHtml=body,previous=prev,next=following))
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
