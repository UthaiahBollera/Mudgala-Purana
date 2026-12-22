"""Localized About article: one renderer, language data only, existing EN/KN URLs."""
import json
import re
from html import escape

NAMES = {'en':'English','kn':'ಕನ್ನಡ','sa':'संस्कृतम्','hi':'हिन्दी','fr':'Français','ta':'தமிழ்','te':'తెలుగు','ru':'Русский','zh':'简体中文','ar':'العربية','ml':'മലയാളം','as':'অসমীয়া','or':'ଓଡ଼ିଆ','es':'Español','de':'Deutsch','pt':'Português','ja':'日本語','mr':'मराठी','gu':'ગુજરાતી','bn':'বাংলা','pa':'ਪੰਜਾਬੀ','ur':'اردو'}
EXTRA_NAV = {
 'bn': ('অধ্যায়','ভাষাসমূহ','ডাউনলোড','কিনুন','পুরাণ সম্পর্কে','আমাদের লক্ষ্য','অনলাইনে পড়ুন','মূল নেভিগেশন','নেভিগেশন'),
 'pa': ('ਅਧਿਆਇ','ਭਾਸ਼ਾਵਾਂ','ਡਾਊਨਲੋਡ','ਖਰੀਦੋ','ਪੁਰਾਣ ਬਾਰੇ','ਸਾਡਾ ਉਦੇਸ਼','ਆਨਲਾਈਨ ਪੜ੍ਹੋ','ਮੁੱਖ ਨੈਵੀਗੇਸ਼ਨ','ਨੈਵੀਗੇਸ਼ਨ'),
 'ur': ('ابواب','زبانیں','ڈاؤن لوڈز','خریدیں','پران کے بارے میں','ہمارا مقصد','آن لائن پڑھیں','مرکزی نیویگیشن','نیویگیشن'),
}
NAV_KEYS = ('Chapters','Languages','Downloads','Buy','About the Purana','Our Mission','Read online','Main navigation','Navigation')
# Empty until the build has validated available translated scripture editions.
READERS = {'kn':'/kn/mudgala-purana/khanda-1/1/'}

def route(code):
    assert code in NAMES, code
    return '/about-the-purana/' if code == 'en' else f'/{code}/about-the-purana/'

def is_about(path):
    return path in {route(code) for code in NAMES}

def label(code, english):
    return EXTRA_NAV[code][NAV_KEYS.index(english)]

def build(site, origin, preview, read, adapt, write, localize_label):
    data_dir = site / 'redesign/content/about'
    expected = set(NAMES) - {'kn','en'}
    assert {p.stem for p in data_dir.glob('*.json')} == expected, 'About translations missing or extra'
    en = adapt(read('about.html'),'about.html')
    kn = adapt(read('kn/about.html'),'kn/about.html')
    for code, name in NAMES.items():
        shell = kn if code == 'kn' else en
        if code not in {'en','kn'}:
            obj = json.loads((data_dir/f'{code}.json').read_text(encoding='utf-8'))
            assert set(obj) == {'title','paragraphs'}, code
            title, paragraphs = obj['title'], obj['paragraphs']
            assert isinstance(title,str) and title.strip() and isinstance(paragraphs,list) and len(paragraphs)==4, code
            assert all(isinstance(p,str) and p.strip() for p in paragraphs), code
            article = '<article class="editorial-copy"><h1>'+escape(title)+'</h1>'+''.join('<p>'+escape(p)+'</p>' for p in paragraphs)+'</article>'
            shell,n = re.subn(r'<article class="editorial-copy">.*?</article>',lambda _:article,shell,count=1,flags=re.S)
            assert n==1, code
            shell = shell.replace('<html lang="en">',f'<html lang="{code}"'+(' dir="rtl"' if code in {'ar','ur'} else '')+'>',1)
            shell = shell.replace('locale-en',f'locale-{code}',1)
            shell = re.sub(r'<title>.*?</title>',lambda _:f'<title>{escape(title)} · Mudgala Purana</title>',shell,count=1,flags=re.S)
            shell = re.sub(r'<meta name="description"[^>]*>',lambda _:f'<meta name="description" content="{escape(paragraphs[0],quote=True)}">',shell,count=1)
        switch_label=localize_label(code,'ಭಾಷೆಗಳು','Languages')
        # Real links work without JS. Native details keeps 22 links compact.
        switch = f'<nav class="page-languages about-language-switcher" aria-label="{escape(switch_label,quote=True)}"><details><summary>{escape(switch_label)}: <span lang="{code}" dir="auto">{escape(name)}</span></summary><div class="about-language-grid">'+''.join(
            f'<a href="{route(other)}" lang="{other}" dir="auto"'+(' aria-current="page"' if code==other else '')+f'>{escape(native)}</a>' for other,native in NAMES.items())+'</div></details></nav>'
        shell,n = re.subn(r'<nav class="page-languages".*?</nav>',lambda _:switch,shell,count=1,flags=re.S)
        assert n==1,code
        if code not in {'en','kn'}:
            skip = localize_label(code,'ಮುಖ್ಯ ವಿಷಯಕ್ಕೆ ಹೋಗಿ','Skip to content') if code not in EXTRA_NAV else {'bn':'মূল বিষয়বস্তুতে যান','pa':'ਮੁੱਖ ਸਮੱਗਰੀ ਤੇ ਜਾਓ','ur':'اصل مواد پر جائیں'}[code]
            shell = shell.replace('>Skip to content</a>',f'>{escape(skip)}</a>',1)
        if not preview:
            links=''.join(f'<link rel="alternate" hreflang="{other}" href="{origin}{route(other)}">' for other in NAMES)
            links+=f'<link rel="alternate" hreflang="x-default" href="{origin}{route("en")}">'
            shell=shell.replace('</head>',links+'</head>',1)
        write(route(code),shell)
    return [route(code) for code in NAMES]
