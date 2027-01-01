"""Checks the final deployable output, not the earlier pilot's fixture data."""
import json
import re
from pathlib import Path
from collections import Counter
from html import unescape
import hashlib
import gzip

site = Path(__file__).resolve().parents[1]
out = site / 'out'
base = '/api/v1'
def get(path):
    assert path.startswith('/')
    return json.loads((out / path[1:]).read_text(encoding='utf-8'))

catalog = get(base + '/catalog.json')
assert catalog['apiVersion'] == 1 and catalog['editions'][0]['code'] == 'kn'
assert re.fullmatch(r'[a-f0-9]{64}', catalog['contentRevision'])
rev = get(catalog['editions'][0]['apiUrl'])['contentRevision']
assert re.fullmatch(r'[a-f0-9]{64}', rev)
edition = get(catalog['editions'][0]['apiUrl'])
assert edition['languages'] == {'sanskrit': ['sa-Knda'], 'translations': ['kn']}
assert edition['contentRevision'] == rev
assert [k['chapterCount'] for k in edition['khandas']] == [54,74,51,52,45,45,16,50,41]
assert edition['khandaCount'] == 9 and edition['chapterCount'] == 428
illustrated = json.loads((site / 'downloads/illustrated-edition.json').read_text())
assert hashlib.sha256((out / edition['downloads']['pdf'][1:]).read_bytes()).hexdigest() == illustrated['sha256']
for n in range(1,10):
    name=f'khanda-{n}.jpg'
    artfile=out / 'redesign-assets/khanda-art' / name
    assert hashlib.sha256(artfile.read_bytes()).hexdigest()==illustrated['illustrations'][name]
    page=(out / f'kn/mudgala-purana/khanda-{n}/index.html').read_text()
    web_art = f'watercolor/khanda-{n}.webp' if n in (1, 2) else f'khanda-art/{name}'
    assert web_art in page and 'class="khanda-art"' in page
    for kind in ('pdf','epub'):
        ref=illustrated['khandaDownloads'][str(n)][kind]
        assert hashlib.sha256((out/'book'/ref['filename']).read_bytes()).hexdigest()==ref['sha256']
        assert '/book/'+ref['filename'] in page
        assert '/book/'+ref['filename'] in (out/'downloads/index.html').read_text()
assert '#khanda-downloads' in (out/'index.html').read_text()
assert get(base + '/openapi.json')['openapi'] == '3.1.0'
extra = catalog['editions'][1:]
assert len(list((out / 'api/v1').rglob('*.json'))) == 440 + sum(1+a['khandaCount']+a['chapterCount'] for a in extra)
locations, seen, statuses, size = [], set(), Counter(), []
audio_seen = set()
for k in edition['khandas']:
    index = get(k['apiUrl'])
    assert index['contentRevision'] == rev and len(index['chapters']) == k['chapterCount']
    for item in index['chapters']:
        locations.append(item)
for i, entry in enumerate(locations):
    doc = get(entry['apiUrl'])
    assert doc['contentRevision'] == rev and doc['apiVersion'] == 1 and doc['id'] == entry['id']
    assert doc['apiUrl'] == entry['apiUrl'] and doc['webUrl'] == entry['webUrl']
    assert (doc['previous']['id'] if doc['previous'] else None) == (locations[i-1]['id'] if i else None)
    assert (doc['next']['id'] if doc['next'] else None) == (locations[i+1]['id'] if i+1 < len(locations) else None)
    html = doc['readerHtml']
    assert not re.search(r'<(?:details|script)\b|data-state=|private appendix|saved for review|ಪರಿಶೀಲನಾ ಟಿಪ್ಪಣಿ', html, re.I)
    page = (out / doc['webUrl'].strip('/') / 'index.html').read_text()
    body = re.sub(r'(<section id="ch\d+">)<h2>[^<]*</h2>', r'\1' + re.search(r'<h1 class="chapter-title">.*?</h1>', page)[0], html, count=1)
    normalized_page = re.sub(r'<div class="chapter-banner sacred-chapter-banner">.*?(<h1 class="chapter-title">.*?</h1>).*?</div></div></div>', r'\1', page, count=1, flags=re.S)
    # Compare final web presentation with the source after only its two legacy
    # Kannada danda placeholders are converted within Sanskrit paragraphs.
    # The raw readerHtml, Sanskrit fields and audio hashes below must remain exact.
    display_body = re.sub(r'(<p\b[^>]*\blang="sa-Knda"[^>]*>)(.*?)(</p>)',
                          lambda m: m[1]+m[2].replace('\u0ce4', '।').replace('\u0ce5', '॥')+m[3],
                          body, flags=re.S)
    assert display_body in re.sub(r'<figure class="story-art"[^>]*>.*?</figure>', '', normalized_page, flags=re.S)
    display_verses = re.findall(r'<p\b[^>]*\blang="sa-Knda"[^>]*>(.*?)</p>', page, re.S)
    assert all('\u0ce4' not in v and '\u0ce5' not in v for v in display_verses), doc['id']
    if doc['id'] == '9.1':
        assert entry['verseCount'] == 57
        assert '\u0ce4' in doc['verses'][0]['sanskrit']['sa-Knda']
        assert '\u0ce5' in doc['verses'][1]['sanskrit']['sa-Knda']
        for v in doc['verses'][:2]:
            assert v['sanskrit']['sa-Knda'].replace('\u0ce4','।').replace('\u0ce5','॥') in unescape(page)
    assert entry['verseCount'] == sum(v['status']=='text' for v in doc['verses'])
    assert sum('kn' in v['translations'] for v in doc['verses']) == entry['verseCount']
    for v in doc['verses']:
        assert v['id'] not in seen and f'id="{v["anchor"]}"' in page
        seen.add(v['id'])
        statuses[v['status']] += 1
        if 'audio' in v:
            audio = v['audio']
            assert doc['apiUrl'] == '/api/v1/editions/kn/khandas/1/chapters/1.json' and v['id'] != '1.1.29' and v['status'] == 'text'
            assert re.fullmatch(r'/redesign-assets/audio/1-1-\d+\.[a-f0-9]{12}\.mp3', audio['url'])
            assert audio['mediaType'] == 'audio/mpeg' and audio['language'] == 'sa'
            assert audio['durationSeconds'] > 0 and audio['kind'] == 'synthetic-chant'
            assert hashlib.sha256(v['sanskrit']['sa-Knda'].encode()).hexdigest() == audio['sourceSha256']
            assert hashlib.sha256((out / audio['url'][1:]).read_bytes()).hexdigest() == audio['sha256']
            assert audio['url'] not in audio_seen
            audio_seen.add(audio['url'])
        if v['status'] == 'text':
            assert set(v['sanskrit']) == {'sa-Knda'} and v['sanskrit']['sa-Knda'] in unescape(html)
            assert set(v['translations']) == {'kn'} and v['translations']['kn'] in unescape(html)
        else:
            assert v['id'] == '5.41.35' and v['status'] == 'sourceGap'
            assert not v['sanskrit'] and not v['translations'] and '೩೪ರಿಂದ ನೇರವಾಗಿ ೩೬ಕ್ಕೆ' in v['note']['text']
    size.append(len(gzip.compress((out / doc['apiUrl'][1:]).read_bytes())))
assert len(audio_seen) == 58 and len(list((out / 'redesign-assets/audio').glob('*.mp3'))) == 58
assert dict(statuses) == edition['verseCountsByStatus'] == {'text':23143,'sourceGap':1}
print(f'PASS: 440 Kannada API and shared files, {len(locations)} matching web chapters, {len(seen)} stable references; '
      f'chapter payload {min(size):,}–{max(size):,} bytes gzipped')

import translated_editions as translated
original='ಧ್ಯಾಯೇ ಸ್ಥಿರೇಣ ಚಿತ್ತೇನ ಗಣೇಶಂ ಸರ್ವಸಿದ್ಧಿದಮ್ । ಬುದ್ಧಿಪ್ರಕಾಶಕಂ ಪೂರ್ಣಂ ಯೋಗಿನಾಂ ಹೃದಿ ಸಂಸ್ಥಿತಮ್ ॥೧॥'
assert translated.roman(translated.deva(original)) == 'Dhyāye sthireṇa cittena Gaṇeśaṁ sarvasiddhidam | Buddhiprakāśakaṁ pūrṇaṁ yogināṁ hṛdi saṁsthitam ||1||'
assert translated.deva('ಶ್ರೀಗಣೇಶಃ ೤ ಶ್ಲೋಕಃ ೥೧೥') == 'श्रीगणेशः । श्लोकः ॥१॥'
for roman_edition in ('fr', 'ru', 'zh', 'ar'):
    assert translated.shloka(roman_edition, original) == translated.shloka('en', original)
assert translated.to_telugu('भगवद्गीता । शिवः ॥१२॥')=='భగవద్గీతా । శివః ॥౧౨॥'
assert translated.to_tamil('भगवद्गीता दुःख कृष्ण सिंह ॥१२॥')=='ப⁴க³வத்³கீ³தா து³ஃக² க்ரு²ஷ்ண ஸிஂஹ ॥௧௨॥'
assert translated.shloka('ml', original) == 'ധ്യായേ സ്ഥിരേണ ചിത്തേന ഗണേശം സര്വസിദ്ധിദമ് । ബുദ്ധിപ്രകാശകം പൂര്ണം യോഗിനാം ഹൃദി സംസ്ഥിതമ് ॥൧॥'
assert translated.shloka('as', original) == 'ধ্যাযে স্থিৰেণ চিত্তেন গণেশং সৰ্ৱসিদ্ধিদম্ । বুদ্ধিপ্ৰকাশকং পূৰ্ণং যোগিনাং হৃদি সংস্থিতম্ ॥১॥'
assert translated.shloka('or', original) == 'ଧ୍ୟାୟେ ସ୍ଥିରେଣ ଚିତ୍ତେନ ଗଣେଶଂ ସର୍ଵସିଦ୍ଧିଦମ୍ । ବୁଦ୍ଧିପ୍ରକାଶକଂ ପୂର୍ଣଂ ୟୋଗିନାଂ ହୃଦି ସଂସ୍ଥିତମ୍ ॥୧॥'
assert translated.shloka('mr',original) == translated.shloka('sa',original)
assert translated.shloka('gu',original) == 'ધ્યાયે સ્થિરેણ ચિત્તેન ગણેશં સર્વસિદ્ધિદમ્ । બુદ્ધિપ્રકાશકં પૂર્ણં યોગિનાં હૃદિ સંસ્થિતમ્ ॥૧॥'
for code in ('ml', 'as', 'or', 'gu'):
    try:
        translated.to_local_script(code, 'ॳ')
    except ValueError:
        pass
    else:
        raise AssertionError(f'{code} did not fail closed for an unsupported letter')
audio_policy=translated.audio_allowlist(Path(__file__).resolve().parents[1]/'redesign/translated-audio.json')
for ed in extra:
    code=ed['code']
    script=translated.SCRIPT[code]
    detail=get(ed['apiUrl'])
    cover=(out / ed['webUrl'].strip('/') / 'index.html').read_text(encoding='utf-8')
    assert 'class="edition-hero"' in cover and 'class="edition-kicker"' in cover
    assert f'href="{ed["webUrl"]}chapters/"' in cover and 'class="edition-stats"' in cover
    assert 'class="download-link"' not in cover and 'Only the chapters available' not in cover
    assert 'explanations translated from the Kannada edition' not in cover
    assert 'class="crawlable-list"' in (out / ed['webUrl'].strip('/') / 'chapters/index.html').read_text()
    chapters=0
    for v in detail['khandas']:
        for ix in get(v['apiUrl'])['chapters']:
            chapters+=1
            doc=get(ix['apiUrl'])
            src=translated.api.load(out,v['number'],doc['number'])
            assert doc['languages']=={'sanskrit':[script],'translations':[code]}
            canonical=doc.get('canonicalSanskritSource')
            if canonical:
                assert code=='sa'
                canonical_path=site/'redesign/content/sanskrit-canonical'/str(v['number'])/f"{doc['number']}.json"
                raw=canonical_path.read_bytes()
                assert hashlib.sha256(raw).hexdigest()==canonical['chapterSha256']
                canonical_doc=json.loads(raw)
                assert canonical_doc['sourcePdfSha256']==canonical['pdfSha256']==translated.canonical_sanskrit.PDF_SHA256
                pinned=canonical_doc['verses']
                assert [x['id'] for x in doc['verses']]==[x['id'] for x in pinned]
                assert len(pinned)==canonical['numberedVerseCount']
                assert len({x['anchor'] for x in doc['verses']})==len(pinned)
                mdoc=json.loads((site/'redesign/content/editions/sa'/str(v['number'])/f"{doc['number']}.json").read_text())
                assert mdoc['canonicalSourceSha256']==canonical['chapterSha256']
                assert set(mdoc['meanings'])=={x['id'] for x in pinned}
            else:
                assert [x['id'] for x in doc['verses']]==[x['id'] for x in src['verses']]
            page=(out / doc['webUrl'].strip('/') / 'index.html').read_text(encoding='utf-8')
            page_unescaped=unescape(page)
            if code=='sa': assert canonical
            direction = translated.edition_ui.direction_attribute(code)
            assert f'<html lang="{code}"{direction}>' in page and 'class="reader-toolbar"' in page
            assert 'id="chapter-select"' in page and 'id="reader-scroll"' in page
            assert 'data-mode="grouped"' in page and 'data-mode="individual"' in page
            assert '/redesign-assets/chapter.js' in page and 'class="reader-pagination"' in page
            assert '<strong>'+translated.CONFIG[code]['meaning']+':</strong>' in page
            assert 'हिन्दी अर्थ' not in page
            assert [x for x in re.findall(r'<option[^>]+data-url="([^"]+)"',page)
                    if not (out / x.strip('/') / 'index.html').is_file()]==[]
            share_audio=doc['id'] in audio_policy.get(code,())
            clips=[x for x in doc['verses'] if 'audio' in x]
            assert bool(clips)==('verse-audio.js' in page and 'verse-audio-cache.js' in page)
            assert not clips or f'data-api="{doc["apiUrl"]}"' in page
            if canonical:
                assert code=='sa' and not share_audio and not clips
                for pair, verse in zip(doc['verses'],pinned,strict=True):
                    assert (pair['id'],pair['number'],pair['canonicalPdfPage'],pair['canonicalOrdinal'],pair['printedOccurrence']) == (verse['id'],verse['printedNumber'],verse['page'],verse['ordinal'],verse['occurrence'])
                    assert pair['sanskrit']=={'sa-Deva':verse['devanagari']}
                    assert pair['translations']=={'sa':mdoc['meanings'][verse['id']]}
                    assert pair.get('translationReadingUncertain',False)==(verse['id'] in mdoc.get('uncertainVerseIds',[]))
                    assert f'id="{pair["anchor"]}"' in page
                    assert pair['sanskrit'][script] in page_unescaped
                    assert pair['translations'][code] in page_unescaped
                    assert 'audio' not in pair
                    assert pair['translationDetails']=={'sa':mdoc['details'][verse['id']]}
                    verse_detail=pair['translationDetails']['sa']
                    assert 2<=len(verse_detail['bhavartha'])<=3
                    assert all(escaped in page_unescaped for row in verse_detail['padartha'] for escaped in (row['padam'],row['artha']))
                    assert all(p in page_unescaped for p in verse_detail['bhavartha']+verse_detail['uncertainty'])
                assert page.count('class="sa-padartha"')==len(pinned)
                assert page.count('<h3>विस्तृतभावार्थः</h3>')==len(pinned)
                assert page.count('<h3>पदार्थः</h3>')==len(pinned)
            else:
                for pair, original_pair in zip(doc['verses'],src['verses'],strict=True):
                    assert pair.get('audio')==(original_pair.get('audio') if share_audio else None)
                    assert 'translationDetails' not in pair
                    if pair['id']=='1.1.29':
                        assert 'audio' not in pair
                    assert f'id="{pair["anchor"]}"' in page
                    if pair['status']=='text':
                        assert pair['sanskrit'][script] == translated.shloka(code,original_pair['sanskrit']['sa-Knda'])
                        for key in ('sanskritReadingUncertain', 'translationReadingUncertain'):
                            assert pair.get(key) == original_pair.get(key), (code, pair['id'], key)
                        assert pair['sanskrit'][script] in page_unescaped
                        assert pair['translations'][code] in page_unescaped
    assert ed['chapterCount']==chapters
    if code=='sa':
        assert chapters==428 and detail['khandaCount']==9 and ed['verseCountsByStatus']=={'text':23143}
        assert not audio_policy.get('sa')
    assert not detail['downloads']
    print(f'PASS: {code} has {chapters} matching, linkable translated chapters.')

# Each declared language alternate must be a self-canonical, reciprocal counterpart.
import os
if os.environ.get('VERCEL_ENV') == 'production' and extra:
    def web(path): return (out/path.strip('/')/'index.html').read_text(encoding='utf-8')
    groups = [{'kn':edition['webUrl'], **{x['code']:x['webUrl'] for x in extra}}]
    translated_chapters = {}
    for lang in extra:
        for vol in get(lang['apiUrl'])['khandas']:
            for ch in get(vol['apiUrl'])['chapters']:
                k,c=vol['number'],ch['number']
                group=translated_chapters.setdefault((k,c),{'kn':translated.paths('kn',k,c)[0]})
                group[lang['code']]=ch['webUrl']
    groups.extend(translated_chapters.values())
    for group in groups:
        for page in group.values():
            html=web(page)
            assert dict(re.findall(r'<link rel="alternate" hreflang="([a-z]+)" href="https://mudgalapurana.com([^"]+)">',html)) == group
            assert f'<link rel="canonical" href="https://mudgalapurana.com{page}">' in html
    print(f'PASS: {len(groups)} reciprocal language variant groups.')

# Web-only paintings are attached to the right passage, not added to the API.
art = json.loads((site/'redesign/content/watercolor.json').read_text())
for k in edition['khandas']:
    khanda_doc = json.loads((out/k['apiUrl'].lstrip('/')).read_text())
    for ch in khanda_doc['chapters']:
        doc = json.loads((out/ch['apiUrl'].lstrip('/')).read_text())
        page = (out/ch['webUrl'].lstrip('/')/'index.html').read_text()
        rows = art.get(ch['id'], [])
        assert page.count('class="story-art"') == len(rows), ch['id']
        assert 'class="story-art"' not in doc['readerHtml']
        for row in rows:
            src = f"/redesign-assets/watercolor/{row['file']}"
            assert src in page and (out/src.lstrip('/')).stat().st_size < 110_000
            assert f'data-after-verse="{row["end"]}"' in page
            assert 'loading="lazy" decoding="async"' in page
home = (out/'index.html').read_text()
assert 'sacred-ganesha.webp' in home
assert 'sacred-ganesha-480.webp 480w' in home
