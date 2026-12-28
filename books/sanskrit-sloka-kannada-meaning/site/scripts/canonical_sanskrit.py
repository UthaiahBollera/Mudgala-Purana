"""Sanskrit-only source override bound to the owner's verified PDF.
No mutation of Kannada or other edition inputs; a chapter has one meaning per
actual printed verse occurrence, never a guessed replacement for a gap.
"""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import re
import unicodedata

PDF_SHA256 = '4b2b5d15e4a7faf6e9e3ebb3ca13a20e449ddaa822d2816cd6fc5b22f8d53714'
PDF_NAME = 'Mudgala-Purana-Sanskrit-IAST-Khandas-1-9.pdf'
COUNTS=(54,74,51,52,45,45,16,50,41)
DEVA_END = re.compile(r'॥\s*([०-९]+)\s*॥\s*$')
DEVANAGARI = re.compile(r'[\u0900-\u097f]')
MEANING_UNCERTAIN = re.compile(r'⟦.+?⟧')

def _exact_audio_text(s):
    # Ignore whitespace/danda typography only, not Sanskrit letter or word content.
    return re.sub(r'[\s।॥]', '', unicodedata.normalize('NFC', s))

def source(root, k, c, old, meaning_doc, old_to_deva):
    path = root / str(k) / f'{c}.json'
    raw = path.read_bytes()
    digest = sha256(raw).hexdigest()
    assert meaning_doc['canonicalSourceSha256'] == digest, ('canonical source changed', k, c)
    d = json.loads(raw)
    assert d['sourcePdfSha256'] == PDF_SHA256 and d['sourceFilename'] == PDF_NAME
    assert d['khanda'] == k and d['chapter'] == c and 1 <= k <= 9 and 1 <= c <= COUNTS[k-1]
    rows=d['verses']; assert rows, ('empty canonical chapter',k,c)
    old_by_id={v['id']:v for v in old['verses']}
    seen=Counter(); ids=set(); verses=[]
    for ordinal, v in enumerate(rows, 1):
        n=v['printedNumber']; assert isinstance(n,int) and n>0
        seen[n]+=1
        occurrence=seen[n]
        ref=f'{k}.{c}.{n}'+(f'.r{occurrence}' if occurrence>1 else '')
        anchor=f'kh{k:02d}-ch{c:03d}-v{n:03d}'+(f'-r{occurrence}' if occurrence>1 else '')
        assert ordinal == v['ordinal'] and occurrence == v['occurrence'] and v['id'] == ref and ref not in ids
        ids.add(ref)
        text=v['devanagari']
        assert 1<=v['page']<=3818 and DEVANAGARI.search(text)
        assert DEVA_END.search(text) and int(DEVA_END.search(text)[1])==n
        assert 'iast' not in v, ('IAST remains unverified/private',ref)
        assert not any(x in text for x in ('\ufffd', '<', '>'))
        x={'id':ref,'number':n,'anchor':anchor,'status':'text',
           'sanskrit':{'sa-Deva':text},'canonicalPdfPage':v['page'],
           'printedOccurrence':occurrence,'canonicalOrdinal':ordinal}
        # Do not falsely assert that a changed source reading is unambiguous.
        if ref in meaning_doc.get('uncertainVerseIds', []):
            x['translationReadingUncertain']=True
        # A previously verified audio clip is reusable only if the spoken text
        # (including any speaker attribution) still matches exactly.
        prior=old_by_id.get(ref)
        if prior and prior.get('status')=='text' and 'audio' in prior:
            try:
                if _exact_audio_text(old_to_deva(prior['sanskrit']['sa-Knda'])) == _exact_audio_text(text):
                    x['audio']=deepcopy(prior['audio'])
            except ValueError:
                pass
        verses.append(x)
    assert set(meaning_doc['meanings'])==ids, ('canonical meaning IDs differ',k,c)
    assert set(meaning_doc.get('uncertainVerseIds',[]))<=ids
    for ref, m in meaning_doc['meanings'].items():
        assert isinstance(m,str) and m.strip() and DEVANAGARI.search(m) and not re.search('[\u0c80-\u0cff]',m)
        if ref in meaning_doc.get('uncertainVerseIds',[]):
            assert MEANING_UNCERTAIN.search(m), ('missing uncertainty note',ref)
    missing=sorted(set(range(1,max(seen)+1))-set(seen))
    duplicates={str(n):v for n,v in sorted(seen.items()) if v>1}
    order=[x['printedNumber'] for x in rows]
    metadata={'filename':PDF_NAME,'pdfSha256':PDF_SHA256,'chapterSha256':digest,
              'numberedVerseCount':len(rows),'missingPrintedNumbers':missing,
              'duplicatePrintedNumbers':duplicates,'outOfOrder':order!=sorted(order)}
    return {**old,'verses':verses,'canonicalSanskritSource':metadata}
