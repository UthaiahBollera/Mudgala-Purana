"""Validate the final reader output rather than the superseded Next export."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import json
import os
import re
import xml.etree.ElementTree as ET

out = Path('out')
origin = 'https://mudgalapurana.com'
preview = os.getenv('VERCEL_ENV') != 'production'
vercel = json.loads(Path('vercel.json').read_text())
base = '/kn/mudgala-purana/'

def page_path(route):
    return out / route.lstrip('/') / 'index.html'

def json_file(url):
    return json.loads((out / url.lstrip('/')).read_text())

class Page(HTMLParser):
    def __init__(self, route):
        super().__init__()
        self.lang = None
        self.heading = 0
        self.alternates = {}
        self.canonicals = []
        self.meta = {}
        self.links = []
        self.scripts = []
        self._json_ld = None
        self.feed(page_path(route).read_text())

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'html':
            self.lang = a.get('lang')
        if tag == 'h1':
            self.heading += 1
        if tag == 'meta' and 'name' in a:
            self.meta.setdefault(a['name'], []).append(a.get('content', ''))
        if tag == 'link' and a.get('rel') == 'canonical':
            self.canonicals.append(a.get('href'))
        if tag == 'link' and a.get('rel') == 'alternate' and 'hreflang' in a:
            assert a['hreflang'] not in self.alternates
            self.alternates[a['hreflang']] = a.get('href')
        if tag == 'a' and 'href' in a:
            self.links.append(a['href'])
        if tag == 'script' and a.get('type') == 'application/ld+json':
            self._json_ld = ''

    def handle_endtag(self, tag):
        if tag == 'script' and self._json_ld is not None:
            self.scripts.append(json.loads(self._json_ld))
            self._json_ld = None

    def handle_data(self, data):
        if self._json_ld is not None:
            self._json_ld += data

edition = json_file('/api/v1/editions/kn.json')
khandas = [json_file(entry['apiUrl']) for entry in edition['khandas']]
chapter_to_khanda = {
    c['webUrl']: khanda['webUrl']
    for khanda in khandas for c in khanda['chapters']
}
editorial = {
    '/about-the-purana/': '/kn/about-the-purana/',
    '/our-mission/': '/kn/our-mission/',
}
general = {'/', '/downloads/', '/buy/', base, base+'chapters/', base+'prarambha/',
           *editorial, *editorial.values(), *(k['webUrl'] for k in khandas)}
expected = general | chapter_to_khanda.keys()

sitemap = ET.parse(out / 'sitemap.xml').getroot()
locations = [n.text for n in sitemap.findall('.//{*}loc')]
assert len(locations) == len(set(locations))
assert {origin + path for path in expected} == set(locations)
assert Counter(chapter_to_khanda.values()) == {k['webUrl']: k['chapterCount'] for k in khandas}
robots = (out / 'robots.txt').read_text()
assert 'Allow: /' in robots and 'Disallow: /' not in robots
assert (f'Sitemap: {origin}/sitemap.xml' in robots) == (not preview)

meta_titles = set()
descriptions = set()
for route in expected:
    doc = Page(route)
    title = re.search(r'<title>(.*?)</title>', page_path(route).read_text()).group(1)
    assert len(title) >= 12 and title not in meta_titles, (route, title)
    meta_titles.add(title)
    assert len(doc.meta.get('description', [])) == 1, route
    desc = doc.meta['description'][0]
    assert len(desc) >= 30 and desc not in descriptions, (route, desc)
    descriptions.add(desc)
    assert doc.canonicals == [origin+route], (route, doc.canonicals)
    assert doc.lang == ('kn' if route.startswith('/kn/') else 'en'), (route, doc.lang)
    assert doc.heading == 1, route
    assert ('noindex' in ','.join(doc.meta.get('robots', []))) == preview, route
    if route in chapter_to_khanda:
        parent = chapter_to_khanda[route]
        assert base in doc.links and parent in doc.links, route
        trail = next(n for n in doc.scripts if n['@type'] == 'BreadcrumbList')
        items = trail['itemListElement']
        assert [a['position'] for a in items] == [1, 2, 3], route
        assert [a['item'] for a in items] == [origin+base, origin+parent, origin+route], route
        data = next(n for n in doc.scripts if n['@type'] == 'Chapter')
        assert data['url'] == origin+route and data['inLanguage'] == ['sa-Knda','kn'], route
    if route in editorial or route in editorial.values():
        en = route if route in editorial else next(k for k,v in editorial.items() if v == route)
        assert doc.alternates == {'en':origin+en,'kn':origin+editorial[en],'x-default':origin+en}, route
    else:
        assert not doc.alternates, (route, 'Only true translated equivalents should declare hreflang.')

for archive in sorted((out/'sanskrit-kannada').glob('**/index.html')):
    old = '/' + str(archive.relative_to(out)).removesuffix('index.html')
    assert old not in expected and Page(old).meta['robots'] == ['noindex,follow'], old

for old, new in {'/kn/':base, '/prarambha/':base+'prarambha/',
                 **{f'/khanda-1/{n}/':f'{base}khanda-1/{n}/' for n in range(1,19)}}.items():
    assert old not in expected and new in expected
    assert Page(old).canonicals == [origin+new], old
    matches = []
    for redirect in vercel['redirects']:
        if redirect.get('has'):
            continue
        expression = redirect['source'].replace(':chapter(', '(?P<chapter>')
        match = re.fullmatch(expression, old)
        if match:
            actual = redirect['destination'].replace(':chapter', match.groupdict().get('chapter',''))
            matches.append((actual, redirect.get('permanent')))
    assert matches == [(new, True)], (old, matches)

print(f'PASS: {len(expected)} final public sitemap URLs and {len(chapter_to_khanda)} chapters; '
      f'canonical, language, breadcrumbs, archive and legacy redirect checks (preview={preview}).')
