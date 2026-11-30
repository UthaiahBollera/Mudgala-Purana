"""Layer the public redesign onto the existing validated static export, without changing its sources."""
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urljoin
import hashlib, json, os, re, shutil, runpy
import xml.etree.ElementTree as ET
import content_api
from reader_chrome import verse_permalink

site = Path(__file__).resolve().parents[1]
out = site / 'out'
templates = site / 'redesign/templates'
assets = '/redesign-assets/'
origin = 'https://mudgalapurana.com'
book = '/kn/mudgala-purana/'
counts = (54, 74, 51, 52, 45, 45, 16, 50, 41)
pdf = 'mudgala-purana-nine-khandas-kannada.pdf'
preview = os.environ.get('VERCEL_ENV') != 'production'
digits = str.maketrans('0123456789', '೦೧೨೩೪೫೬೭೮೯')
kn = lambda number: str(number).translate(digits)
def khanda(k): return f'{book}khanda-{k}/'
def chapter(k, c): return f'{khanda(k)}{c}/'
def read(name): return (templates / name).read_text(encoding='utf-8')
def file(route): return out / (route.strip('/') + '/index.html' if route != '/' else 'index.html')
def write(route, s):
    target = file(route)
    target.parent.mkdir(parents=True, exist_ok=True)
    # Overwritten legacy Next client navigation data does not describe redesigned documents.
    for old in target.parent.glob('index*.txt'): old.unlink(missing_ok=True)
    s = re.sub(r'<meta name="robots"[^>]*>', '', s)
    robots = '<meta name="robots" content="noindex,nofollow">' if preview else ''
    canonical = f'<link rel="canonical" href="{origin}{route}">'
    is_reader='data-reader-context' in s
    if is_reader or route in ('/',book):
        kannada=route.startswith('/kn/')
        title,action,later,clear,privacy=(
            ('ಓದನ್ನು ಮುಂದುವರಿಸಿ','ಮುಂದುವರಿಸಿ','ನಂತರ','ಉಳಿಸಿದ ಜಾಗವನ್ನು ಅಳಿಸಿ','ಈ ಬ್ರೌಸರ್‌ನಲ್ಲಿ ಮಾತ್ರ ಉಳಿಸಲಾಗಿದೆ.')
            if kannada else
            ('Continue reading','Resume','Not now','Clear saved place','Saved in this browser only.')
        )
        if route==book:
            action='ಓದನ್ನು ಮುಂದುವರಿಸಿ'
        scripts='' if 'reading-edition.js' in s else f'<script defer src="{assets}reading-edition.js"></script>'
        s=s.replace('</head>',scripts+f'<link rel="stylesheet" href="{assets}reader-resume.css">'
                    f'<script defer src="{assets}reader-resume.js"></script></head>',1)
        prompt=(f'<aside class="resume-prompt" aria-labelledby="resume-title" data-resume-prompt hidden>'
                f'<div><p id="resume-title">{title}</p><p data-resume-location></p>'
                f'<p class="resume-note">{privacy} <button type="button" data-resume-clear>{clear}</button></p></div>'
                f'<div class="resume-actions"><a data-resume-link href="{book}">{action}</a>'
                f'<button type="button" data-resume-later>{later}</button></div></aside>')
        if is_reader:
            s=s.replace('<p id="reading-status"',prompt+'<p id="reading-status"',1)
        elif route==book:
            assert '<!-- edition-resume -->' in s
            s=s.replace('<!-- edition-resume -->',prompt,1)
        else:
            s=re.sub(r'(<main\b[^>]*>)',lambda m:m[1]+prompt,s,count=1)
    # Only canonical public pages in a production build made with the private
    # runtime configured show an optional control. No tag exists in previews.
    analytics = not preview and bool(os.getenv('MUDGALA_GA4_API_SECRET')) and '<meta http-equiv="refresh"' not in s
    if analytics:
        kannada = route.startswith('/kn/')
        if kannada:
            title, settings, accept, reject, more = 'ಕುಕೀಗಳು', 'ಕುಕೀ ಸೆಟ್ಟಿಂಗ್‌ಗಳು', 'ಸ್ವೀಕರಿಸಿ', 'ತಿರಸ್ಕರಿಸಿ', 'ಹೆಚ್ಚಿನ ಮಾಹಿತಿ'
            intro = 'ಜಾಲತಾಣದ ಬಳಕೆಯನ್ನು ತಿಳಿಯಲು ಐಚ್ಛಿಕ ವಿಶ್ಲೇಷಣಾ ಕುಕೀಗಳನ್ನು ಬಳಸುತ್ತೇವೆ.'
            info = 'ನೀವು ಸ್ವೀಕರಿಸಿದರೆ, Google Analytics ಮೂಲಕ ಪುಟ ವೀಕ್ಷಣೆಗಳು ಮತ್ತು PDF ಅಥವಾ EPUB ಕೊಂಡಿಗಳ ಕ್ಲಿಕ್‌ಗಳನ್ನು ಎಣಿಸುತ್ತೇವೆ. ಇದನ್ನು ಜಾಹೀರಾತಿಗಾಗಿ ಬಳಸುವುದಿಲ್ಲ. ಕುಕೀ ಸೆಟ್ಟಿಂಗ್‌ಗಳಲ್ಲಿ ನಿಮ್ಮ ಆಯ್ಕೆಯನ್ನು ಬದಲಾಯಿಸಬಹುದು.'
        else:
            title, settings, accept, reject, more = 'Cookies', 'Cookie settings', 'Accept', 'Reject', 'Cookie details'
            intro = 'We use optional analytics cookies to understand how the site is used.'
            info = 'Google Analytics measures page views and PDF or EPUB link clicks if you accept. No advertising. You can change your choice in Cookie settings.'
        s = s.replace('</head>', f'<link rel="stylesheet" href="{assets}reader-analytics.css"><script defer src="{assets}reader-analytics.js"></script></head>', 1)
        panel = (f'<aside class="analytics-preference" data-analytics-preference="{route}" hidden>'
                 f'<section id="cookie-banner" role="region" aria-labelledby="cookie-heading" class="cookie-banner" hidden>'
                 f'<div class="cookie-copy"><h2 id="cookie-heading" tabindex="-1">{title}</h2><p>{intro}</p>'
                 f'<details><summary>{more}</summary><p>{info}</p></details></div>'
                 f'<div class="cookie-actions"><button type="button" data-cookie-choice="1">{accept}</button>'
                 f'<button type="button" data-cookie-choice="0">{reject}</button></div></section>'
                 f'<button type="button" class="cookie-settings" data-cookie-settings aria-controls="cookie-banner" aria-expanded="false">{settings}</button></aside>')
        s = s.replace('</body>', panel+'</body>', 1)
    target.write_text(s.replace('</head>', robots + canonical + '<link rel="icon" type="image/svg+xml" href="/redesign-assets/ganesha-mark.svg"></head>', 1), encoding='utf-8')

mapping = {
    '/index.html':'/', '/reader.html':book+'chapters/', '/about.html':'/about-the-purana/',
    '/mission.html':'/our-mission/', '/kn/index.html':book, '/kn/':book,
    '/kn/about.html':'/kn/about-the-purana/', '/kn/mission.html':'/kn/our-mission/',
}
attr = re.compile(r'\b(href|src|data-edition-page)="([^"]+)"')
def adapt(s, template):
    def resolve(m):
        key,v=m.groups()
        if v.startswith(('https://','http://','/','#')): return m[0]
        u=urlsplit(urljoin('https://draft.invalid/'+template,v))
        if u.path == '/reader.html' and u.query == 'lang=kn': dest=chapter(1,1)
        elif u.path in mapping: dest=mapping[u.path]
        elif u.path.startswith('/book/'): dest=u.path
        else: dest=assets+Path(u.path).name
        return f'{key}="{dest}{("#"+u.fragment) if u.fragment else ""}"'
    s=attr.sub(resolve,s)
    # Give the main user intents distinct, linkable destinations.
    s=re.sub(r'href="(?:(?:/)?index\.html)?#downloads"', 'href="/downloads/"',s)
    s=re.sub(r'href="(?:(?:/)?index\.html)?#buy"', 'href="/buy/"',s)
    s=s.replace('href="/#downloads"', 'href="/downloads/"').replace('href="/#buy"', 'href="/buy/"')
    # Point both language pages at the full text-only EPUB exported below.
    s=s.replace('https://mudgalapurana.com/book/mudgala-purana.epub','/book/mudgala-purana.epub')
    return s

def editorial(template, route, counterpart=None):
    s=adapt(read(template),template)
    if counterpart:
        en=route if not route.startswith('/kn/') else counterpart
        kn_route=route if route.startswith('/kn/') else counterpart
        links=''.join(f'<link rel="alternate" hreflang="{code}" href="{origin}{url}">' for code,url in [('en',en),('kn',kn_route),('x-default',en)])
        s=s.replace('</head>',links+'</head>',1)
    write(route,s)

def section_over(shell, heading, description, main, title=None):
    shell=re.sub(r'<title>.*?</title>',f'<title>{escape(title or heading)} | Mudgala Purana</title>',shell,count=1,flags=re.S)
    shell=re.sub(r'<meta name="description"[^>]*>', '', shell)
    shell=shell.replace('</head>',f'<meta name="description" content="{escape(description,quote=True)}"></head>',1)
    return re.sub(r'<main id="main".*?</main>', lambda _: f'<main id="main" class="wrap editorial-wrap"><article class="editorial-copy"><h1>{heading}</h1>{main}</article></main>',shell,count=1,flags=re.S)

class Markup(HTMLParser):
    """Disallow executable/unsupported markup and enforce local verse identifiers."""
    def __init__(self,text):
        super().__init__(convert_charrefs=False);self.ids=[];self.links=[];self.feed(text)
    def handle_starttag(self,tag,attrs):
        assert tag in ('section','h2','h3','p','a','div','span','hr','br','em','strong','small','article','abbr','footer'),tag
        for key,val in attrs:
            assert key in ('class','id','aria-label','tabindex','lang','style','data-meaning-for','href','data-state','data-vishvasa-restoration','data-reading-uncertain','target','rel','title'),key
            if key=='id': self.ids.append(val)
            if key=='href':
                assert re.fullmatch(r'#[\w.-]+',val) or re.fullmatch(r'https://vishvasa\.github\.io/purANam/mudgala-purANam/[\w/-]+/',val),val
                if val.startswith('#'):self.links.append(val[1:])
            if key=='style':assert val=='white-space:pre-wrap',val
paragraph=re.compile(r'<p\b[^>]*(?:lang="sa-Knda"|lang="kn"|class="(?:verse|meaning)")[^>]*>.*?</p>',re.S)
def get_chapters(k,n):
    source = (out / f'sanskrit-kannada/khanda-{k}/index.html').read_text()
    marks = list(re.finditer(r'<section id="ch(\d+)">',source))
    assert [int(m[1]) for m in marks]==list(range(1,n+1))
    for j,start in enumerate(marks):
        end=marks[j+1].start() if j+1<n else source.index('</body>',start.start())
        body=source[start.start():end].strip().removesuffix('</main>').strip()
        assert body.endswith('</section>') and not any(t in body.lower() for t in ('private appendix','ಪರಿಶೀಲನಾ ಟಿಪ್ಪಣಿ','review draft','saved for review')), (k,j+1)
        markup=Markup(body);assert len(markup.ids)==len(set(markup.ids)), (k,j+1)
        assert all(x in markup.ids for x in markup.links),(k,j+1,set(markup.links)-set(markup.ids))
        assert paragraph.search(body),(k,j+1)
        yield j+1,body

def label_options(k,total,selected,kind):
    return ''.join(f'<option value="{i}"{(" selected" if i==selected else "")}>{kind} {kn(i)}</option>' for i in range(1,total+1))
def make_reader(k,c,text):
    route=chapter(k,c)
    shell=adapt(read('reader.html'),'reader.html')
    shell=shell.replace('reader-scroll.js','chapter.js')
    shell=re.sub(r'<div class="review">.*?</div>','',shell,count=1,flags=re.S)
    shell=re.sub(r'<title>.*?</title>',f'<title>ಖಂಡ {kn(k)} · ಅಧ್ಯಾಯ {kn(c)} | ಮುದ್ಗಲ ಪುರಾಣ</title>',shell,count=1)
    desc=f'ಮುದ್ಗಲ ಪುರಾಣದ ಖಂಡ {kn(k)}, ಅಧ್ಯಾಯ {kn(c)}. ಕನ್ನಡ ಲಿಪಿಯ ಸಂಸ್ಕೃತ ಶ್ಲೋಕಗಳು ಮತ್ತು ಕನ್ನಡ ಅರ್ಥವನ್ನು ಉಚಿತವಾಗಿ ಓದಿ.'
    data={'@context':'https://schema.org','@type':'Chapter','name':f'ಖಂಡ {kn(k)} · ಅಧ್ಯಾಯ {kn(c)}','position':c,'url':origin+route,'inLanguage':['sa-Knda','kn'],'isPartOf':{'@id':origin+book+'#book'}}
    # Short, explicit hierarchy matching the navigable HTML links.
    trail=[('ಮುದ್ಗಲ ಪುರಾಣ',book),('ಖಂಡ '+kn(k),khanda(k)),('ಅಧ್ಯಾಯ '+kn(c),route)]
    breadcrumbs={'@context':'https://schema.org','@type':'BreadcrumbList','itemListElement':[
        {'@type':'ListItem','position':i,'name':name,'item':origin+url}
        for i,(name,url) in enumerate(trail,1)
    ]}
    head=(f'<meta name="description" content="{desc}">'
          + ''.join(f'<script type="application/ld+json">{json.dumps(item,ensure_ascii=False)}</script>'
                    for item in (data,breadcrumbs)))
    shell=shell.replace('</head>',head+'</head>',1)
    shell=shell.replace('class="reader-page"','class="reader-page no-enhancements" data-khanda="'+str(k)+'" data-chapter="'+str(c)+'"')
    shell=shell.replace('<a class="mast-brand" href="/">','<a class="mast-brand" href="'+book+'">')
    shell=shell.replace('<a href="#main">ಖಂಡಗಳು</a>',f'<a href="{book}chapters/">ಖಂಡಗಳು</a>')
    shell=shell.replace('href="https://mudgalapurana.com/sanskrit-kannada/khanda-1/"',f'href="{book}"')
    for id,n,sel,word in [('khanda-select',9,k,'ಖಂಡ'),('chapter-select',counts[k-1],c,'ಅಧ್ಯಾಯ')]:
        shell=re.sub(fr'(<select id="{id}"[^>]*>)(</select>)',lambda m:m[1]+label_options(k,n,sel,word)+m[2],shell)
    title=f'<h1 class="chapter-title">ಖಂಡ {kn(k)} · ಅಧ್ಯಾಯ {kn(c)}</h1>'
    # The first existing heading is a redundant generic chapter number. No verse or
    # meaning node is altered, deleted or rebuilt from PDF extraction.
    text,n=re.subn(r'(<section id="ch\d+">)<h2>[^<]*</h2>',lambda m:m[1]+title,text,count=1)
    assert n==1,(k,c)
    reading_html=verse_permalink(text)
    shell=re.sub(r'(<article class="reader-content"[^>]*>).*?(</article>)',lambda m:m[1]+reading_html+m[2],shell,count=1,flags=re.S)
    p=(k,c-1) if c>1 else (k-1,counts[k-2]) if k>1 else None
    n=(k,c+1) if c<counts[k-1] else (k+1,1) if k<9 else None
    def neighbor(item,label,cls=''):
        return f'<a class="chapter-link {cls}" href="{chapter(*item)}">{label}</a>' if item else '<span aria-hidden="true"></span>'
    shell=re.sub(r'<div class="chapter-end">.*?</div>',f'<div class="chapter-end">{neighbor(n,"ಮುಂದಿನ ಅಧ್ಯಾಯ")}</div>',shell,count=1,flags=re.S)
    visible_trail=' · '.join(f'<a href="{url}">{name}</a>' if url != route
                             else f'<span aria-current="page">{name}</span>' for name,url in trail)
    shell=shell.replace('<article class="reader-content"',f'<nav class="chapter-breadcrumb" aria-label="ಓದುವ ಸ್ಥಳ">{visible_trail}</nav><article class="reader-content"',1)
    shell=re.sub(r'<nav class="reader-pagination".*?</nav>',f'<nav class="reader-pagination" aria-label="ಅಧ್ಯಾಯದ ಸಂಚರಣೆ">{neighbor(p,"ಹಿಂದಿನ ಅಧ್ಯಾಯ")}<a class="chapter-index" href="{khanda(k)}">{kn(c)} / {kn(counts[k-1])}</a>{neighbor(n,"ಮುಂದಿನ ಅಧ್ಯಾಯ")}</nav>',shell,count=1,flags=re.S)
    assert paragraph.findall(shell)==paragraph.findall(reading_html),(k,c,'reader paragraph mismatch')
    # Only number links in meaning paragraphs may differ; every Sanskrit line stays byte-identical.
    assert re.findall(r'<p[^>]*lang="sa-Knda"[^>]*>.*?</p>',shell,re.S)==re.findall(r'<p[^>]*lang="sa-Knda"[^>]*>.*?</p>',text,re.S),(k,c)
    shell=shell.replace('data-reader-context',f'data-reader-context data-khanda="{k}" data-chapter="{c}"')
    shell=shell.replace('[[KHANDA]]',str(k)).replace('[[CHAPTER]]',str(c))
    write(route,shell)
    return route

if os.environ.get('MUDGALA_PAGES_PREVIEW')=='1':
    print('GitHub Pages compatibility output unchanged.')
    raise SystemExit(0)
assert (out/'_next').is_dir(), 'Run the tested Next export before the redesign.'
shutil.copytree(site/'redesign/static',out/'redesign-assets',dirs_exist_ok=True)
source=site/'downloads'/pdf
assert hashlib.sha256(source.read_bytes()).hexdigest()=='c6a9807cef0e58ccd3ca49e4fd72cb074980b92963ac290573b43472b804752a'
shutil.copyfile(source,out/'book'/pdf)

# Private review source and legacy quality gates remain intact; the web export
# for this branch does not serve review artifacts, nor point visitors at them.
private=out/'kn/mudgala-purana/review'
if private.exists():shutil.rmtree(private)
for path in private.parent.glob('review.*'):
    if path.is_file():path.unlink()
home=adapt(read('index.html'),'index.html')
write('/',home)
editorial('about.html','/about-the-purana/','/kn/about-the-purana/')
editorial('mission.html','/our-mission/','/kn/our-mission/')
editorial('kn/about.html','/kn/about-the-purana/','/about-the-purana/')
editorial('kn/mission.html','/kn/our-mission/','/our-mission/')
en=adapt(read('about.html'),'about.html')
kn_shell=adapt(read('kn/about.html'),'kn/about.html')
edition=adapt(read('kn/index.html'),'kn/index.html')
cover_ld={'@context':'https://schema.org','@type':'Book','@id':origin+book+'#book','name':'ಮುದ್ಗಲ ಪುರಾಣ','alternateName':'Mudgala Purana Kannada','url':origin+book,'inLanguage':['sa-Knda','kn'],'isAccessibleForFree':True,'image':origin+assets+'ganesha.webp','hasPart':[{'@type':'CreativeWork','name':f'ಖಂಡ {kn(k)}','url':origin+khanda(k)} for k in range(1,10)]}
edition=edition.replace('</head>',f'<script type="application/ld+json">{json.dumps(cover_ld,ensure_ascii=False)}</script></head>',1)
write(book,edition)
alias=edition.replace('<head>','<head><meta http-equiv="refresh" content="0;url='+book+'">',1)
# /kn/ remains an existing entry point. Its visible links are usable without JS
# and canonical metadata points to the single full edition URL.
write('/kn/',alias)
aliasfile=file('/kn/')
aliasfile.write_text(aliasfile.read_text().replace(f'href="{origin}/kn/"',f'href="{origin}{book}"',1))
sections=re.findall(r'<div class="book-panel" id="(buy|downloads)">(.*?)</div>\s*(?=</section>|<div class="book-panel")',home,re.S)
for name,inner in sections:
    inner=re.sub(r'<h2>.*?</h2>','',inner,count=1,flags=re.S)
    title,desc=('Free Downloads','Read or download all nine khandas of the Kannada edition as a PDF or EPUB.') if name=='downloads' else ('Buy a Printed Copy','Check print availability for the Mudgala Purana or print a copy using the free PDF.')
    if name=='buy':inner=inner.replace('href="#languages"','href="/#languages"')+'<p><a href="/downloads/">Get the free print-ready PDF</a></p>'
    write('/'+name+'/',section_over(en,title,desc,inner))
assert {n for n,_ in sections}=={'buy','downloads'}
nav=''.join(f'<li><a href="{khanda(k)}">ಖಂಡ {kn(k)} · {kn(n)} ಅಧ್ಯಾಯಗಳು</a></li>' for k,n in enumerate(counts,1))
write(book+'chapters/',section_over(kn_shell,'ಖಂಡಗಳು ಮತ್ತು ಅಧ್ಯಾಯಗಳು','ಮುದ್ಗಲ ಪುರಾಣದ ಒಂಬತ್ತು ಖಂಡಗಳು ಮತ್ತು ೪೨೮ ಅಧ್ಯಾಯಗಳ ಪರಿವಿಡಿ.',f'<ol class="crawlable-list">{nav}</ol>'))
# The Next.js postbuild publishes the JSON contract first, then renders the
# indexable web reader and EPUB from those exact same versioned chapter files.
content_api.build(out, counts, get_chapters)
shutil.copyfile(site / 'docs/content-api.openapi.json', out / 'api/v1/openapi.json')
epub_chapters=[]
routes=['/','/about-the-purana/','/our-mission/','/kn/about-the-purana/','/kn/our-mission/','/downloads/','/buy/',book,book+'chapters/',book+'prarambha/']
for k,n in enumerate(counts,1):
    entries=''.join(f'<li><a href="{chapter(k,c)}">ಅಧ್ಯಾಯ {kn(c)}</a></li>' for c in range(1,n+1))
    write(khanda(k),section_over(kn_shell,f'ಖಂಡ {kn(k)}',f'ಮುದ್ಗಲ ಪುರಾಣದ ಖಂಡ {kn(k)}ರ ಎಲ್ಲಾ {kn(n)} ಅಧ್ಯಾಯಗಳನ್ನು ಆಯ್ಕೆಮಾಡಿ.',f'<ol class="crawlable-list">{entries}</ol>'))
    routes.append(khanda(k))
    for c in range(1,n+1):
        text = content_api.load(out,k,c)['readerHtml']
        routes.append(make_reader(k,c,text))
        epub_chapters.append((k,c,f'ಖಂಡ {kn(k)} · ಅಧ್ಯಾಯ {kn(c)}',text))
    print(f'Redesign Khanda {k}: {n} initial-HTML chapters')
assert len(routes)==len(set(routes))
assert sum(counts)==sum(bool(re.fullmatch(re.escape(book)+r'khanda-\d+/\d+/',r)) for r in routes)
assert all(file(r).is_file() for r in routes)
sitemap=ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
for route in routes:
    ET.SubElement(ET.SubElement(sitemap,'url'),'loc').text=origin+route
# No build-time lastmod: only add meaningful content-change dates if known.
ET.ElementTree(sitemap).write(out/'sitemap.xml',encoding='UTF-8',xml_declaration=True)

# Safe public front matter and redirects preserve entry points without serving
# the older facsimiles, artwork, or partial files. Tracked originals are untouched.
credits='<p>ಕನ್ನಡ ಲಿಪಿಯಲ್ಲಿ ಸಂಸ್ಕೃತ ಶ್ಲೋಕಗಳು ಮತ್ತು ಕನ್ನಡ ಅರ್ಥವನ್ನು ಒಳಗೊಂಡ ಉಚಿತ ಆವೃತ್ತಿ.</p><p><a href="https://archive.org/details/mudgala-puranam-mv-mahasabde-1976-nsp">೧೯೭೬ರ ಮುದ್ರಿತ ಸಂಸ್ಕೃತ ಆವೃತ್ತಿ</a> · <a href="https://vishvasa.github.io/purANam/mudgala-purANam/">ವಿಶ್ವಾಸ ಸಂಸ್ಕೃತ ಪಾಠ</a></p><p><a href="/kn/mudgala-purana/chapters/">ಖಂಡಗಳು ಮತ್ತು ಅಧ್ಯಾಯಗಳು</a></p>'
front=section_over(kn_shell,'ಆರಂಭಿಕ ಪುಟಗಳು','ಮುದ್ಗಲ ಪುರಾಣದ ಕನ್ನಡ ಆವೃತ್ತಿಯ ಪರಿಚಯ ಮತ್ತು ಸಂಸ್ಕೃತ ಪಾಠದ ಉಲ್ಲೇಖಗಳು.',credits)
write(book+'prarambha/',front)
def legacy(old,new):
    shell=section_over(kn_shell,'ಮುದ್ಗಲ ಪುರಾಣ','ಮುದ್ಗಲ ಪುರಾಣದ ಕನ್ನಡ ಆವೃತ್ತಿಗೆ ನೇರ ಕೊಂಡಿ.',f'<p><a href="{new}">ಓದನ್ನು ತೆರೆಯಿರಿ</a></p>')
    shell=shell.replace('<head>',f'<head><meta http-equiv="refresh" content="0;url={new}">',1)
    write(old,shell)
    target=file(old)
    target.write_text(target.read_text().replace(f'href="{origin}{old}"',f'href="{origin}{new}"',1))
legacy('/prarambha/',book+'prarambha/')
for c in range(1,19):legacy(f'/khanda-1/{c}/',chapter(1,c))
for n in ('source-pages','frontmatter','library'):
    path=out/'book/assets'/n
    if path.exists():shutil.rmtree(path)
for p in (out/'book/assets').glob('*.png'):p.unlink()
for p in (out/'book').glob('*-partial.*'):p.unlink()
font=out/'book/assets/fonts/TiroKannada-Regular.woff2'
license_path=out/'book/assets/fonts/TiroKannada-OFL.txt'
runpy.run_path(str(site/'scripts'/'reading-epub.py'))['build_epub'](out/'book/mudgala-purana.epub',epub_chapters,font,license_path)
assert not any((out/'book/assets').glob('source-pages/*'))

# Old whole-khanda reader URLs stay readable (including bookmarked fragments).
# The canonical chapter edition is the search entry point. Do not block crawling
# of the old reader in robots.txt: crawlers need to see the noindex directive.
for archive in (out/'sanskrit-kannada').glob('**/index.html'):
    legacy_html=archive.read_text(encoding='utf-8')
    assert '</head>' in legacy_html, archive
    legacy_html=re.sub(r'<meta name="robots"[^>]*>', '', legacy_html)
    marker_style = '<style>:is(.review-meaning,p.meaning) abbr.reading-uncertain{display:none}</style>'
    archive.write_text(legacy_html.replace('</head>',marker_style+'<meta name="robots" content="noindex,follow"></head>',1),encoding='utf-8')

(out/'robots.txt').write_text('User-agent: *\nAllow: /\n'+('' if preview else f'Sitemap: {origin}/sitemap.xml\n'))
assert 'ಕ್ರಮವು ೩೪ರಿಂದ ನೇರವಾಗಿ ೩೬ಕ್ಕೆ ಸಾಗುತ್ತದೆ' in file(chapter(5,41)).read_text()
assert not private.exists()
print(f'PASS: all {sum(counts)} chapter routes, nine khanda routes, PDF and no private review export.')

class Audit(HTMLParser):
    def __init__(self,s):
        super().__init__();self.refs=[];self.ids=set();self.h1=0;self.page_lang=None;self.noindex=False;self.feed(s)
    def handle_starttag(self,t,attrs):
        a=dict(attrs)
        if t=='h1':self.h1+=1
        if t=='html':self.page_lang=a.get('lang')
        if 'id' in a:self.ids.add(a['id'])
        if t=='meta' and a.get('name')=='robots':self.noindex='noindex' in a.get('content','')
        for k in ('href','src'):
            if k in a:self.refs.append(a[k])
aliases={r:Audit(file(r).read_text()) for r in routes}
for route,audit in aliases.items():
    assert audit.h1==1 and audit.page_lang in ('kn','en') and audit.noindex==preview, route
    for link in audit.refs:
        url=urlsplit(urljoin(origin+route,link))
        if url.netloc!=urlsplit(origin).netloc:continue
        target=file(url.path) if url.path.endswith('/') else out/url.path.lstrip('/')
        assert target.is_file(),(route,link)
        if url.fragment and url.path in aliases:assert url.fragment in aliases[url.path].ids,(route,link)
print(f'PASS: {len(aliases)} semantic pages, local assets, links and verse fragments validated.')
