"""Layer the public redesign onto the existing validated static export, without changing its sources."""
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urljoin
import hashlib, json, os, re, shutil, runpy
import content_api
import translated_editions
import edition_ui
import khanda_downloads
import watercolor
import sacred_theme
import about_pages
import mission_pages
import chapter_search
from khanda_art import image as khanda_image

site = Path(__file__).resolve().parents[1]
out = site / 'out'
templates = site / 'redesign/templates'
assets = '/redesign-assets/'
origin = 'https://mudgalapurana.com'
book = '/kn/mudgala-purana/'
counts = (54, 74, 51, 52, 45, 45, 16, 50, 41)
chapter_search.INDEXES['kn'] = [(k,c) for k,n in enumerate(counts,1) for c in range(1,n+1)]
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
    # Only canonical public pages in a production build made with the private
    # runtime configured show an optional control. No tag exists in previews.
    analytics = not preview and bool(os.getenv('MUDGALA_GA4_API_SECRET')) and '<meta http-equiv="refresh"' not in s
    if analytics:
        kannada = route.startswith('/kn/')
        panel_lang = 'kn' if kannada else 'en'
        if kannada:
            title, settings, accept, reject, more = 'ಕುಕೀಗಳು', 'ಕುಕೀ ಸೆಟ್ಟಿಂಗ್‌ಗಳು', 'ಸ್ವೀಕರಿಸಿ', 'ತಿರಸ್ಕರಿಸಿ', 'ಹೆಚ್ಚಿನ ಮಾಹಿತಿ'
            intro = 'ಐಚ್ಛಿಕ Google Analytics ಪುಟ ಮತ್ತು ಅಧ್ಯಾಯಗಳ ಬಳಕೆ, ಧ್ವನಿ, ಕಡತದ ಕೊಂಡಿಗಳ ಬಳಕೆ, ಪರದೆಯ ಅಗಲದ ವರ್ಗ, ಪುಟ ತೆರೆಯುವ ಸಮಯದ ವರ್ಗ ಮತ್ತು ದೋಷದ ಪ್ರಕಾರವನ್ನು ಅಳೆಯುತ್ತದೆ. ತಿರಸ್ಕರಿಸಿದರೂ ಓದಲು ಯಾವುದೇ ಅಡ್ಡಿಯಿಲ್ಲ.'
            info = 'ನೀವು ಒಪ್ಪಿದರೆ, Google Analytics ಪುಟ ವೀಕ್ಷಣೆ, ಎಲ್ಲ ಭಾಷೆಗಳ ಅಧ್ಯಾಯಗಳ ಬಳಕೆ, ಓದುವಿಕೆ, ಧ್ವನಿ ಬಳಕೆ, ಭಾಷೆಯ ಆಯ್ಕೆ, PDF ವೀಕ್ಷಣೆ ಮತ್ತು ಡೌನ್‌ಲೋಡ್ ಕೊಂಡಿಗಳ ಬಳಕೆಯನ್ನು ಅಳೆಯುತ್ತದೆ. ಪರದೆಯ ಅಗಲದ ವರ್ಗ, ಪುಟ ತೆರೆಯುವ ಸಮಯದ ವರ್ಗ ಮತ್ತು ದೋಷದ ಪ್ರಕಾರವನ್ನೂ ಅಳೆಯುತ್ತದೆ. ಮತ್ತೆ ಬರುವ ಬ್ರೌಸರ್‌ಗಳನ್ನು ಎಣಿಸಲು ಯಾದೃಚ್ಛಿಕ ಗುರುತನ್ನು ಬಳಸುತ್ತೇವೆ. ಅಂದಾಜು ದೇಶ ಮತ್ತು ಭೇಟಿಯ ಮೂಲದ ವರ್ಗವನ್ನು ಮಾತ್ರ ಕಳುಹಿಸುತ್ತೇವೆ. ಹೆಸರು, IP ವಿಳಾಸ, ಹುಡುಕಾಟದ ಪದ ಅಥವಾ ಸಾಧನದ ಬೆರಳಚ್ಚನ್ನು ಕಳುಹಿಸುವುದಿಲ್ಲ. ಜಾಹೀರಾತಿಗಾಗಿ ಬಳಸುವುದಿಲ್ಲ. ಕುಕೀ ಸೆಟ್ಟಿಂಗ್‌ಗಳಲ್ಲಿ ಆಯ್ಕೆಯನ್ನು ಬದಲಾಯಿಸಬಹುದು.'
        else:
            title, settings, accept, reject, more = 'Cookies', 'Cookie settings', 'Accept', 'Reject', 'Cookie details'
            intro = 'Optional Google Analytics measures page and chapter use, audio, file-link clicks, and broad screen-size, page-speed and error categories. Reading works the same if you reject.'
            info = 'If you accept, a random browser ID helps Google Analytics count returning browsers and measure chapter usage across all published languages, reading, audio, language choices, PDF previews and download clicks. Reports also use broad screen-width, page-load and error categories. Reports use approximate country and broad arrival source. No names, raw IP addresses, search terms, fingerprints or advertising. You can change your choice in Cookie settings.'
        s = s.replace('</head>', f'<link rel="stylesheet" href="{assets}reader-analytics.css"><script defer src="{assets}reader-analytics.js"></script></head>', 1)
        panel = (f'<aside class="analytics-preference" data-analytics-preference="{route}" hidden>'
                 f'<section id="cookie-banner" lang="{panel_lang}" dir="ltr" role="region" aria-labelledby="cookie-heading" class="cookie-banner" hidden>'
                 f'<div class="cookie-copy"><h2 id="cookie-heading" tabindex="-1">{title}</h2><p>{intro}</p>'
                 f'<details><summary>{more}</summary><p>{info}</p></details></div>'
                 f'<div class="cookie-actions"><button type="button" data-cookie-choice="1">{accept}</button>'
                 f'<button type="button" data-cookie-choice="0">{reject}</button></div></section>'
                 f'<button type="button" lang="{panel_lang}" dir="ltr" class="cookie-settings" data-cookie-settings aria-controls="cookie-banner" aria-expanded="false">{settings}</button></aside>')
        s = s.replace('</body>', panel+'</body>', 1)
    match = re.fullmatch(r'/([a-z]{2,3})/mudgala-purana/', route)
    if match:
        s = s.replace('class="button download-primary" href=', f'class="button download-primary" data-resume-edition="{match[1]}" href=', 1)
        s = s.replace('</head>', f'<script defer src="{assets}reading-edition.js"></script></head>', 1)
    s = sacred_theme.apply(s, route)
    if re.search(r'<a class="skip" href="#main">', s):
        s = re.sub(r'<main id="main"(?![^>]*\btabindex=)', '<main id="main" tabindex="-1"', s, count=1)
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
    if counterpart and not preview:
        en=route if not route.startswith('/kn/') else counterpart
        kn_route=route if route.startswith('/kn/') else counterpart
        links=''.join(f'<link rel="alternate" hreflang="{code}" href="{origin}{url}">' for code,url in [('en',en),('kn',kn_route),('x-default',en)])
        s=s.replace('</head>',links+'</head>',1)
    write(route,s)

def section_over(shell, heading, description, main, title=None, *, artwork=''):
    shell=re.sub(r'<title>.*?</title>',f'<title>{escape(title or heading)} | Mudgala Purana</title>',shell,count=1,flags=re.S)
    shell=re.sub(r'<meta name="description"[^>]*>', '', shell)
    shell=shell.replace('</head>',f'<meta name="description" content="{escape(description,quote=True)}"></head>',1)
    headline=f'<h1>{heading}</h1>'
    if artwork:
        headline=f'<header class="khanda-heading">{headline}{artwork}</header>'
    return re.sub(r'<main id="main".*?</main>', lambda _: f'<main id="main" class="wrap editorial-wrap"><article class="editorial-copy">{headline}{main}</article></main>',shell,count=1,flags=re.S)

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

def make_reader(k,c,text,has_audio=False,code='kn',cfg=None,available=None,alternate=None):
    default=code=='kn'
    base=book if default else translated_editions.paths(code)[0]
    path=lambda a,b: base+f'khanda-{a}/{b}/'
    volume=lambda a: base+f'khanda-{a}/'
    route=path(k,c)
    shell=adapt(read('reader.html'),'reader.html')
    shell=shell.replace('reader-scroll.js','chapter.js')
    if not default:
        shell = re.sub(r'<link rel="preload" href="/book/assets/fonts/TiroKannada-Regular\.woff2"[^>]*>\n?', '', shell, count=1)
    shell=re.sub(r'<div class="review">.*?</div>','',shell,count=1,flags=re.S)
    num=kn if default else str
    heading=f'ಖಂಡ {num(k)} · ಅಧ್ಯಾಯ {num(c)}'
    chapter_name=heading if default else f'{cfg["khanda"]} {k} · {cfg["chapter"]} {c}'
    name='ಮುದ್ಗಲ ಪುರಾಣ' if default else cfg['title']
    shell=re.sub(r'<title>.*?</title>',f'<title>{escape(chapter_name)} | {escape(name)}</title>',shell,count=1)
    desc=(f'ಮುದ್ಗಲ ಪುರಾಣದ ಖಂಡ {kn(k)}, ಅಧ್ಯಾಯ {kn(c)}. ಕನ್ನಡ ಲಿಪಿಯ ಸಂಸ್ಕೃತ ಶ್ಲೋಕಗಳು ಮತ್ತು ಕನ್ನಡ ಅರ್ಥವನ್ನು ಉಚಿತವಾಗಿ ಓದಿ.'
          if default else f'{name} · {chapter_name}')
    script='sa-Knda' if default else translated_editions.SCRIPT[code]
    data={'@context':'https://schema.org','@type':'Chapter','name':chapter_name,'position':c,'url':origin+route,'inLanguage':[script,code],'isPartOf':{'@id':origin+base+'#book'}}
    head=f'<meta name="description" content="{escape(desc,quote=True)}"><script type="application/ld+json">{json.dumps(data,ensure_ascii=False)}</script>'
    if has_audio:
        audio_api=content_api.api_path(k,c) if default else translated_editions.paths(code,k,c)[1]
        audio_attrs=''
        if not default:
            label,error=edition_ui.AUDIO_TEXT[code]
            audio_attrs=f' data-audio-label="{escape(label,quote=True)}" data-audio-error="{escape(error,quote=True)}"'
        head += ('<link rel="stylesheet" href="/redesign-assets/verse-audio.css">'
                 '<script defer src="/redesign-assets/verse-audio-cache.js"></script>'
                 f'<script defer src="/redesign-assets/verse-audio.js" data-api="{audio_api}"{audio_attrs}></script>')
    shell=shell.replace('</head>',head+'</head>',1)
    plates = art_manifest.get(f'{k}.{c}', ())
    extra='' if default else f' data-edition="{code}" data-verse-label="{edition_ui.label(code,"ಶ್ಲೋಕ")}" data-size-label="{edition_ui.label(code,"ಅಕ್ಷರದ ಗಾತ್ರ")}"'
    shell=shell.replace('class="reader-page"',f'class="reader-page no-enhancements" data-khanda="{k}" data-chapter="{c}"'+extra)
    shell=shell.replace('<a class="mast-brand" href="/">','<a class="mast-brand" href="'+base+'">')
    shell=shell.replace('<a href="#main">ಖಂಡಗಳು</a>',f'<a href="{base}chapters/">ಖಂಡಗಳು</a>')
    shell=shell.replace('href="https://mudgalapurana.com/sanskrit-kannada/khanda-1/"',f'href="{base}"')
    if not default:
        shell=shell.replace('href="/kn/about-the-purana/"','href="/about-the-purana/"').replace('href="/kn/our-mission/"','href="/our-mission/"')
    if not default or alternate:
        choices=([(code,cfg['name'],route),('kn','ಕನ್ನಡ',chapter(k,c))] if not default else [('kn','ಕನ್ನಡ',route)]) + list(alternate or [])
        options=''.join(f'<option value="{l}" lang="{l}" data-url="{u}"{(" selected" if l==code else "")}>{escape(n)}</option>' for l,n,u in choices)
        shell=shell.replace('<option value="kn" lang="kn">ಕನ್ನಡ</option>',options,1)
    vols={i:list(range(1,n+1)) for i,n in enumerate(counts,1)} if default else available
    for key,values,sel,word in [('khanda-select',vols,k,'ಖಂಡ'),('chapter-select',vols[k],c,'ಅಧ್ಯಾಯ')]:
        def option(i):
            url=path(i,vols[i][0]) if key=='khanda-select' else path(k,i)
            href='' if default else f' data-url="{url}"'
            return f'<option value="{i}"{(" selected" if i==sel else "")}{href}>{word} {num(i)}</option>'
        shell=re.sub(fr'(<select id="{key}"[^>]*>)(</select>)',lambda m:m[1]+''.join(map(option,values))+m[2],shell)
    title=f'<h1 class="chapter-title">{escape(chapter_name)}</h1>'
    # Keep all original Kannada verse and meaning nodes byte-for-byte.
    text,n=re.subn(r'(<section id="ch\d+">)<h2>[^<]*</h2>',lambda m:m[1]+title,text,count=1)
    assert n==1,(code,k,c)
    refs=[(a,b) for a,cs in vols.items() for b in cs]
    pos=refs.index((k,c))
    p=refs[pos-1] if pos else None
    n=refs[pos+1] if pos+1<len(refs) else None
    def neighbor(item,label):
        return f'<a class="chapter-link " href="{path(*item)}">{label}</a>' if item else '<span aria-hidden="true"></span>'
    shell=re.sub(r'<div class="chapter-end">.*?</div>',f'<div class="chapter-end">{neighbor(n,"ಮುಂದಿನ ಅಧ್ಯಾಯ")}</div>',shell,count=1,flags=re.S)
    shell=re.sub(r'<nav class="reader-pagination".*?</nav>',f'<nav class="reader-pagination" aria-label="ಅಧ್ಯಾಯದ ಸಂಚರಣೆ">{neighbor(p,"ಹಿಂದಿನ ಅಧ್ಯಾಯ")}<a class="chapter-index" href="{volume(k)}">{num(c)} / {num(len(vols[k]))}</a>{neighbor(n,"ಮುಂದಿನ ಅಧ್ಯಾಯ")}</nav>',shell,count=1,flags=re.S)
    shell=edition_ui.localize(shell,code,name)
    shell=re.sub(r'(<article class="reader-content"[^>]*>).*?(</article>)',lambda m:m[1]+text+m[2],shell,count=1,flags=re.S)
    if default:
        assert paragraph.findall(shell)==paragraph.findall(text),(k,c,'paragraph mismatch')
    if plates:
        painted = watercolor.illustrate(text, plates, assets, code)
        shell = shell.replace(text, painted, 1)
        assert shell.count('class="story-art"') == len(plates), (code,k,c)
        shell = shell.replace('</head>', f'<link rel="stylesheet" href="{assets}watercolor.css"></head>', 1)
    write(route,shell)
    return route

if os.environ.get('MUDGALA_PAGES_PREVIEW')=='1':
    print('GitHub Pages compatibility output unchanged.')
    raise SystemExit(0)
assert (out/'_next').is_dir(), 'Run the tested Next export before the redesign.'
art_manifest = watercolor.load(site)
shutil.copytree(site/'redesign/static',out/'redesign-assets',dirs_exist_ok=True)
source=site/'downloads'/pdf
assert hashlib.sha256(source.read_bytes()).hexdigest()=='c6a9807cef0e58ccd3ca49e4fd72cb074980b92963ac290573b43472b804752a'
# Preserve the immutable production source; serve the separately pinned illustrated PDF.
illustrated = json.loads((site/'downloads'/'illustrated-edition.json').read_text())
assert illustrated['sourceFilename']==pdf and illustrated['sourceSha256']==hashlib.sha256(source.read_bytes()).hexdigest()
assert illustrated['physicalPages']==2871
public_pdf = site/'downloads'/illustrated['filename']
assert hashlib.sha256(public_pdf.read_bytes()).hexdigest()==illustrated['sha256']
assert set(illustrated['illustrations'])=={f'khanda-{n}.jpg' for n in range(1,10)}
for name,digest in illustrated['illustrations'].items():
    assert hashlib.sha256((site/'redesign/static/khanda-art'/name).read_bytes()).hexdigest()==digest
shutil.copyfile(public_pdf,out/'book'/pdf)
assert set(illustrated['khandaDownloads'])=={str(n) for n in range(1,10)}
for k,part in illustrated['khandaDownloads'].items():
    assert set(part)=={'pdf','epub'}
    for kind,asset in part.items():
        filename=f'mudgala-purana-khanda-{k}-illustrated.{kind}'
        assert asset['filename']==filename
        file_src=site/'downloads'/filename
        assert hashlib.sha256(file_src.read_bytes()).hexdigest()==asset['sha256']
        shutil.copyfile(file_src,out/'book'/filename)

# Private review source and legacy quality gates remain intact; the web export
# for this branch does not serve review artifacts, nor point visitors at them.
private=out/'kn/mudgala-purana/review'
if private.exists():shutil.rmtree(private)
for path in private.parent.glob('review.*'):
    if path.is_file():path.unlink()
home=adapt(read('index.html'),'index.html')
home=home.replace('id="language-list"',f'id="language-list" data-khanda-counts="{" ".join(map(str,counts))}"',1)
en=adapt(read('about.html'),'about.html')
kn_shell=adapt(read('kn/about.html'),'kn/about.html')
edition=adapt(read('kn/index.html'),'kn/index.html')
cover_ld={'@context':'https://schema.org','@type':'Book','@id':origin+book+'#book','name':'ಮುದ್ಗಲ ಪುರಾಣ','alternateName':'Mudgala Purana Kannada','url':origin+book,'inLanguage':['sa-Knda','kn'],'isAccessibleForFree':True,'image':origin+assets+'ganesha.webp','hasPart':[{'@type':'CreativeWork','name':f'ಖಂಡ {kn(k)}','url':origin+khanda(k)} for k in range(1,10)]}
edition=edition.replace('</head>',f'<script type="application/ld+json">{json.dumps(cover_ld,ensure_ascii=False)}</script></head>',1)
edition=edition.replace('</div>\n</div>\n<img', f'</div><p><a href="{book}chapters/">ಎಲ್ಲ ಖಂಡಗಳು ಮತ್ತು ಅಧ್ಯಾಯಗಳು</a></p>\n</div>\n<img',1)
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
    if name=='downloads':
        desc='Choose a Kannada khanda or download the complete edition.'
        inner=khanda_downloads.downloads_page(inner,illustrated,site/'downloads')
    if name=='buy':inner=inner.replace('href="#languages"','href="/#languages"')+'<p><a href="/downloads/">Get the free print-ready PDF</a></p>'
    write('/'+name+'/',section_over(en,title,desc,inner))
assert {n for n,_ in sections}=={'buy','downloads'}
home=khanda_downloads.home_link(home)
nav=edition_ui.list_markup((khanda(k),f'ಖಂಡ {kn(k)} · {kn(n)} ಅಧ್ಯಾಯಗಳು') for k,n in enumerate(counts,1))
write(book+'chapters/',section_over(kn_shell,'ಖಂಡಗಳು ಮತ್ತು ಅಧ್ಯಾಯಗಳು','ಮುದ್ಗಲ ಪುರಾಣದ ಒಂಬತ್ತು ಖಂಡಗಳು ಮತ್ತು ೪೨೮ ಅಧ್ಯಾಯಗಳ ಪರಿವಿಡಿ.',nav))
# The Next.js postbuild publishes the JSON contract first, then renders the
# indexable web reader and EPUB from those exact same versioned chapter files.
content_api.build(out, counts, get_chapters, json.loads((site / 'redesign/verse-audio.json').read_text()))
shutil.copyfile(site / 'docs/content-api.openapi.json', out / 'api/v1/openapi.json')
# Only source-pinned, complete translations receive discovery links.
localized_editions=translated_editions.load(out,site/'redesign'/'content'/'editions')
about_pages.READERS = {'kn': chapter(1,1), **{code:translated_editions.paths(code,*min(items))[0] for code,items in localized_editions.items() if items}}
chapter_search.INDEXES.update({code:sorted(items) for code,items in localized_editions.items()})
mission_routes = mission_pages.build(site,origin,preview,read,adapt,write,sacred_theme.label)
about_routes = about_pages.build(site,origin,preview,read,adapt,write,sacred_theme.label)
# Offer listening in the selected edition only if that chapter and its shared audio are published.
audio_editions=translated_editions.audio_allowlist(site/'redesign/translated-audio.json')
listen_codes=' '.join(code for code,items in localized_editions.items()
                      if (1,1) in items and '1.1' in audio_editions.get(code,()))
home=home.replace('data-hero-listen href=', f'data-hero-listen data-audio-editions="{listen_codes}" href=', 1)
home=home.replace('data-complete-coverage>Complete',f'data-complete-coverage>Complete · {sum(counts)} chapters',1)
write('/', translated_editions.home_cards(home,localized_editions,sum(counts)))

epub_chapters=[]
routes=['/','/our-mission/','/kn/our-mission/','/downloads/','/buy/',book,book+'chapters/',book+'prarambha/']
for k,n in enumerate(counts,1):
    entries=edition_ui.list_markup((chapter(k,c),f'ಅಧ್ಯಾಯ {kn(c)}') for c in range(1,n+1))
    entries=khanda_downloads.links(k, kannada=True)+entries
    write(khanda(k),section_over(kn_shell,f'ಖಂಡ {kn(k)}',f'ಮುದ್ಗಲ ಪುರಾಣದ ಖಂಡ {kn(k)}ರ ಎಲ್ಲಾ {kn(n)} ಅಧ್ಯಾಯಗಳನ್ನು ಆಯ್ಕೆಮಾಡಿ.',entries,artwork=watercolor.opener(k,assets,khanda_image(site,assets,k))))
    routes.append(khanda(k))
    for c in range(1,n+1):
        chapter_data = content_api.load(out,k,c)
        text = chapter_data['readerHtml']
        alternates=[(l,translated_editions.CONFIG[l]['name'],translated_editions.paths(l,k,c)[0])
                    for l,items in localized_editions.items() if (k,c) in items]
        routes.append(make_reader(k,c,text,any('audio' in verse for verse in chapter_data['verses']),alternate=alternates))
        epub_chapters.append((k,c,f'ಖಂಡ {kn(k)} · ಅಧ್ಯಾಯ {kn(c)}',text))
    print(f'Redesign Khanda {k}: {n} initial-HTML chapters')
assert len(routes)==len(set(routes))==445
routes.extend(about_routes)
assert len(routes)==len(set(routes))==467
routes.extend(r for r in mission_routes if r not in routes)
assert len(routes)==len(set(routes))==487
routes.extend(translated_editions.render(out,localized_editions,adapt(read("kn/index.html"),"kn/index.html"),kn_shell,section_over,write,make_reader))
assert all(file(r).is_file() for r in routes)
# Declare only real, reciprocal variants of an edition or exact chapter.
if not preview and localized_editions:
    groups = [{ 'kn': book, **{l: translated_editions.paths(l)[0] for l in localized_editions}}]
    by_chapter = {}
    for l, chapters in localized_editions.items():
        for k,c in chapters:
            by_chapter.setdefault((k,c), {'kn':chapter(k,c)})[l] = translated_editions.paths(l,k,c)[0]
    groups.extend(by_chapter.values())
    valid_routes = set(routes)
    for group in groups:
        assert all(route in valid_routes for route in group.values())
        tags = ''.join(f'<link rel="alternate" hreflang="{l}" href="{origin}{route}">' for l,route in sorted(group.items()))
        for route in group.values():
            target = file(route)
            page = target.read_text(encoding='utf-8')
            assert 'hreflang=' not in page and page.count('</head>') == 1, route
            target.write_text(page.replace('</head>',tags+'</head>',1),encoding='utf-8')


(out/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<url><loc>{origin}{p}</loc></url>' for p in routes)+'</urlset>')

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

# Keep uncertainty flags in the source and metadata, but hide their visual glyphs.
for archive in (out/'sanskrit-kannada').glob('**/index.html'):
    html = archive.read_text(encoding='utf-8')
    if 'reading-uncertain' in html:
        assert '</head>' in html, archive
        style = '<style>:is(.review-meaning,p.meaning) abbr.reading-uncertain{display:none}</style>'
        archive.write_text(html.replace('</head>', style+'</head>', 1), encoding='utf-8')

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
    assert audit.h1==1 and audit.page_lang in ({'kn',*translated_editions.CONFIG} | (set(about_pages.NAMES) if about_pages.is_about(route) or mission_pages.is_mission(route) else set())) and audit.noindex==preview, route
    for link in audit.refs:
        url=urlsplit(urljoin(origin+route,link))
        if url.netloc!=urlsplit(origin).netloc:continue
        target=file(url.path) if url.path.endswith('/') else out/url.path.lstrip('/')
        assert target.is_file(),(route,link)
        if url.fragment and url.path in aliases:assert url.fragment in aliases[url.path].ids,(route,link)
print(f'PASS: {len(aliases)} semantic pages, local assets, links and verse fragments validated.')

# Let GitHub Actions confirm the exact Git revision presently live.
commit = os.environ.get('VERCEL_GIT_COMMIT_SHA', '')
if os.environ.get('VERCEL_ENV') == 'production' and re.fullmatch(r'[0-9a-f]{40}', commit):
    (out/'build-info.json').write_text(json.dumps({'commit':commit})+'\n', encoding='utf-8')
else:
    (out/'build-info.json').unlink(missing_ok=True)
