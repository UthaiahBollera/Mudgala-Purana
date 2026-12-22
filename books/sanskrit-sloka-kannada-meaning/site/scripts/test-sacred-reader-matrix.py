from pathlib import Path
from collections import Counter
from html.parser import HTMLParser
import re
out=Path('out')
files=list(out.glob('*/mudgala-purana/khanda-*/*/index.html'))
routes=Counter()
credit=0
for p in files:
    if not p.parent.name.isdecimal():continue
    s=p.read_text()
    m=re.search(r'<html lang="([^"]+)"',s)
    assert m and s.count('href="/redesign-assets/sacred-reader.css"')==1,p
    assert 'class="reader-page' in s and 'id="chapter-content"' in s,p
    assert 'id="reading-language"' in s and 'id="chapter-select"' in s,p
    assert 'name="robots" content="noindex,nofollow"' not in s,p
    assert s.count('rel="canonical"')==1,p
    assert '/redesign-assets/ganesha-mark.svg' in s,p
    assert len(set(re.findall(r'id="kh\d+-ch\d+-v\d+"',s)))>0,p
    assert re.search(r'lang="sa-[A-Za-z]+"',s),p
    if m[1]=='ar': assert re.search('<html[^>]*dir="rtl"',s),p
    routes[m[1]]+=1
    for match in re.findall(r'<figure class="story-art"[^>]*>\s*<img[^>]*src="([^"]+)"',s):
        assert (out/match.lstrip('/')).is_file(),(p,match)
        credit+=1
for named in ['index.html','downloads/index.html','kn/mudgala-purana/index.html','en/mudgala-purana/index.html','kn/mudgala-purana/khanda-1/index.html']:
    s=(out/named).read_text()
    assert 'sacred-reader.css' not in s,named
assert routes['kn']==428 and len(routes)==19 and sum(routes.values())==601,routes
print('All',sum(routes.values()),'live-catalog chapters across',len(routes),'languages; landing, edition, Khanda and downloads templates separate.', 'Art links checked:',credit)
