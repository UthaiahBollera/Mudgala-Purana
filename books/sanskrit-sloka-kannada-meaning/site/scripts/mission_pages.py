"""Localized mission pages reuse the approved EN/KN wording and shared chrome."""
import json
import re
from html import escape
import about_pages

def route(code):
    return '/our-mission/' if code == 'en' else f'/{code}/our-mission/'

def supported():
    return tuple(about_pages.NAMES)

def link(code):
    return route(code if code in supported() else 'en')

def is_mission(path):
    return path in {route(code) for code in supported()}

def build(site, origin, preview, read, adapt, write, localize_label):
    data = json.loads((site / 'redesign/content/mission.json').read_text(encoding='utf-8'))
    codes = supported()
    assert set(codes) - {'en','kn'} <= set(data), 'Mission localization missing'
    en = adapt(read('mission.html'),'mission.html')
    kn = adapt(read('kn/mission.html'),'kn/mission.html')
    for code in codes:
        shell = kn if code == 'kn' else en
        if code not in {'en','kn'}:
            obj=data[code]
            assert set(obj)=={'title','paragraphs'} and len(obj['paragraphs'])==2 and all(isinstance(p,str) and p.strip() for p in obj['paragraphs']), code
            title, paragraphs=obj['title'],obj['paragraphs']
            assert isinstance(title,str) and title.strip(),code
            article='<article class="editorial-copy"><h1>'+escape(title)+'</h1>'+''.join('<p>'+escape(p)+'</p>' for p in paragraphs)+'</article>'
            shell,n=re.subn(r'<article class="editorial-copy">.*?</article>',lambda _:article,shell,count=1,flags=re.S)
            assert n==1,code
            shell=shell.replace('<html lang="en">',f'<html lang="{code}"'+(' dir="rtl"' if code in {'ar','ur'} else '')+'>',1).replace('locale-en',f'locale-{code}',1)
            shell=re.sub(r'<title>.*?</title>',lambda _:f'<title>{escape(title)} · Mudgala Purana</title>',shell,count=1,flags=re.S)
            shell=re.sub(r'<meta name="description"[^>]*>',lambda _:f'<meta name="description" content="{escape(paragraphs[0],quote=True)}">',shell,count=1)
            shell=shell.replace('>Skip to content</a>','>'+escape({'bn':'মূল বিষয়বস্তুতে যান','pa':'ਮੁੱਖ ਸਮੱਗਰੀ ਤੇ ਜਾਓ','ur':'اصل مواد پر جائیں'}[code] if code in about_pages.EXTRA_NAV else localize_label(code,'ಮುಖ್ಯ ವಿಷಯಕ್ಕೆ ಹೋಗಿ','Skip to content'))+'</a>',1)
        switch_label=escape(localize_label(code,'ಭಾಷೆಗಳು','Languages'),quote=True)
        switch=f'<nav class="page-languages about-language-switcher" aria-label="{switch_label}"><details><summary>{switch_label}: <span lang="{code}" dir="auto">{escape(about_pages.NAMES[code])}</span></summary><div class="about-language-grid">'+''.join(
            f'<a href="{route(other)}" lang="{other}" dir="auto"'+(' aria-current="page"' if other==code else '')+f'>{escape(about_pages.NAMES[other])}</a>' for other in codes)+'</div></details></nav>'
        shell,n=re.subn(r'<nav class="page-languages".*?</nav>',lambda _:switch,shell,count=1,flags=re.S)
        assert n==1,code
        if not preview:
            links=''.join(f'<link rel="alternate" hreflang="{other}" href="{origin}{route(other)}">' for other in codes)
            links+=f'<link rel="alternate" hreflang="x-default" href="{origin}{route("en")}">'
            shell=shell.replace('</head>',links+'</head>',1)
        write(route(code),shell)
    return [route(code) for code in codes]
