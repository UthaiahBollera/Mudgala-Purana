"""Shared presentation adapter; source verses, API, audio and links remain canonical."""
import re
from html import escape
import edition_ui
import about_pages
import mission_pages
import chapter_search
import reader_chrome
from khanda_downloads import NAMES

ASSETS='/redesign-assets/'
ORIGIN='https://mudgalapurana.com'

def label(lang, kn, en):
    return about_pages.label(lang,en) if lang in about_pages.EXTRA_NAV else en if lang=='en' else edition_ui.label(lang,kn)

def theme_header(s, route, lang, reader):
    # Retain existing dynamic data hooks, locale links, and the original Ganesha logo.
    root=route.startswith('/'+lang+'/mudgala-purana/')
    localized_about=about_pages.is_about(route) or mission_pages.is_mission(route)
    has_reader=lang in about_pages.READERS
    base=f'/{lang}/mudgala-purana/' if root or (localized_about and has_reader) else '/kn/mudgala-purana/'
    brand='ಮುದ್ಗಲ ಪುರಾಣ' if lang=='kn' else 'Mudgala Purana'
    old=re.search(r'<a class="mast-brand"[^>]*>.*?</a>',s,re.S)
    if old and root:
        t=re.search(r'</span><span>([^<]+)',old[0])
        if t:brand=t[1]
    caption=edition_ui.EDITION.get(lang,('ಕನ್ನಡ ಆವೃತ್ತಿ',))[0] if root else 'Digital scripture library'
    links=[(('/#languages' if localized_about and not has_reader else ('/#languages' if route=='/' else base+'chapters/')),'ಅಧ್ಯಾಯಗಳು','Chapters',' data-chapters' if route=='/' else ''),
           ('/#languages','ಭಾಷೆಗಳು','Languages',' id="reader-languages"' if reader else ''),
           ('/downloads/','ಡೌನ್‌ಲೋಡ್‌ಗಳು','Downloads',''),('/buy/','ಖರೀದಿ','Buy',''),
           (about_pages.route(lang),'ಪುರಾಣದ ಕುರಿತು','About the Purana',''),
           (mission_pages.link(lang),'ನಮ್ಮ ಧ್ಯೇಯ','Our Mission','')]
    read=about_pages.READERS[lang] if localized_about and has_reader else '/#languages' if route=='/' or not root else ('#main' if reader else base+'khanda-1/1/')
    def nav(mobile=False):
        vals=[]
        for dest,kn,en,hook in links:
            if 'id=' in hook:hook=' data-reader-languages'
            cl='nav-link' if not mobile else ''
            icon={'Chapters':'list','Languages':'globe','Downloads':'download','Buy':'bag','About the Purana':'info','Our Mission':'heart'}[en]
            vals.append(f'<a class="{cl}" href="{dest}" data-ui-icon="{icon}"{hook}{(" aria-current=\"page\"" if dest==route else "")}>{escape(label(lang,kn,en))}</a>')
        rl=f'<a class="primary nav-read mast-read" href="{read}" data-ui-icon="book">{escape(label(lang,"ಓದಿ","Read online"))}</a>'
        return (rl+''.join(vals)) if mobile else ''.join(vals)+rl
    header=(f'<header class="header home-header sacred-masthead"><div class="header-inner">'
            f'<a class="brand mast-brand" href="/"><span class="brand-symbol mast-icon"><img src="{ASSETS}ganesha-mark.svg" alt="" width="44" height="44"></span><span><strong>{brand}</strong><small>{escape(caption)}</small></span></a>'
            f'<nav class="home-nav" aria-label="{escape(label(lang,"ಮುಖ್ಯ ಸಂಚರಣೆ","Main navigation"),quote=True)}">{nav()}</nav>'+ (f'<a id="reader-languages" class="reader-language-shortcut" href="/#languages" aria-label="{escape(label(lang,"ಭಾಷೆಗಳು","Languages"),quote=True)}"><span class="reader-language-text">{escape(label(lang,"ಭಾಷೆಗಳು","Languages"))}</span><span class="reader-language-glyph" aria-hidden="true"></span></a>' if reader else '')+
            '<button class="menu-button" id="menu-button" aria-expanded="false" aria-controls="mobile-menu" aria-label="Menu"><span></span><span></span><span></span></button></div>'
            f'<nav class="mobile-menu" id="mobile-menu" aria-label="{escape(label(lang,"ಮುಖ್ಯ ಸಂಚರಣೆ","Navigation"),quote=True)}" hidden>{nav(True)}</nav></header>')
    # Preserve original reader language-selector link ID and handling on small screens.
    s,n=re.subn(r'<header class="masthead">.*?</header>',lambda _:header,s,count=1,flags=re.S)
    assert n==1,route
    return s

def foot(s,lang,route):
    if route.startswith('/sanskrit-kannada/'):return s
    footer='<footer class="home-footer"><div><a class="brand-footer" href="/">Mudgala Purana</a><p>A free digital scripture library.</p></div><nav aria-label="Footer navigation">'+''.join(f'<a href="{p}">{escape(label(lang,k,e))}</a>' for p,k,e in [('/#languages','ಭಾಷೆಗಳು','Languages'),('/downloads/','ಡೌನ್‌ಲೋಡ್‌ಗಳು','Downloads'),('/buy/','ಖರೀದಿ','Buy'),(about_pages.route(lang),'ಪುರಾಣದ ಕುರಿತು','About the Purana'),(mission_pages.link(lang),'ನಮ್ಮ ಧ್ಯೇಯ','Our Mission')])+'</nav></footer>'
    if re.search(r'<footer class="wrap bottom"',s):s=re.sub(r'<footer class="wrap bottom".*?</footer>',lambda _:footer,s,flags=re.S,count=1)
    else:s=s.replace('</body>',footer+'</body>',1)
    return s

def home(s):
    s=s.replace('<body class="library">','<body class="library home sacred-home">',1).replace('<main id="main">','<main id="main" class="home-main">',1)
    s=s.replace('<section class="library-hero wrap"','<section class="library-hero home-hero"').replace('<div class="library-copy">','<div class="library-copy hero-copy">')
    s=s.replace('<h1 id="title">Mudgala <br>Purana</h1>','<p class="sanskrit-title" lang="sa">श्री मुद्गलपुराणम्</p><h1 id="title">Mudgala Purana</h1><p class="hero-subtitle">Discover the wisdom of Shri Ganesha.</p><p class="hero-description">Read the ancient Sanskrit shlokas with meanings in the language closest to your heart.</p>')
    s=re.sub(r'<p class="library-strap">.*?</p>','',s,count=1,flags=re.S)
    s=s.replace('class="library-reading-actions"','class="library-reading-actions hero-actions"').replace('class="button gold" data-hero-read','class="primary hero-primary" data-hero-read').replace('class="library-listen"','class="hero-secondary library-listen"')
    s=s.replace('</div>\n</div>\n<div class="library-art">','<a class="hero-secondary" href="/downloads/">Download books</a></div><div class="hero-facts"><span><strong>9</strong> Khandas</span><span><strong>428</strong> chapters</span><span><strong>'+str(len(re.findall(r'data-available="true"',s)))+'</strong> languages</span></div></div><div class="hero-art library-art">',1)
    s=re.sub(r'<img src="/redesign-assets/watercolor/ganesha-960.webp"[^>]*>','<img src="/redesign-assets/sacred-ganesha.webp" srcset="/redesign-assets/sacred-ganesha-480.webp 480w, /redesign-assets/sacred-ganesha-768.webp 768w, /redesign-assets/sacred-ganesha.webp 1200w" sizes="(max-width: 760px) 100vw, 560px" alt="Watercolor of Shri Ganesha and sages" fetchpriority="high">',s,count=1)
    s=s.replace('class="lang-section wrap"','class="lang-section editions"').replace('class="lang-head"','class="editions-header"').replace('class="lang-tools"','class="language-search"')
    s=s.replace('class="lang-list" id="language-list"','class="language-grid" id="language-list"').replace('class="lang-cell available"','class="lang-cell available language-tile"').replace('class="lang-cell"','class="lang-cell language-tile"')
    s=s.replace('class="lang-name"','class="lang-name language-tile-content"').replace('class="native"','class="native-name"').replace('class="language-coverage"','class="language-coverage edition-coverage"')
    return s

def page(s,route,lang):
    # Existing source-generated page body remains intact; style all details through one shell.
    s=s.replace('class="library editorial-page ', 'class="library home library-page editorial-page ',1)
    s=s.replace('class="wrap edition-wrap"','class="wrap edition-wrap home-main library-main"',1)
    s=s.replace('class="wrap editorial-wrap"','class="wrap editorial-wrap home-main library-main"',1)
    s=s.replace('class="edition-intro"','class="edition-intro hero-copy"',1)
    # Give every published Khanda index a recognizable name, without inventing chapter titles.
    if re.fullmatch(r'/[a-z]{2,3}/mudgala-purana/(?:chapters/|khanda-[1-9]/)',route):
        names = ('ವಕ್ರತುಂಡ','ಏಕದಂತ','ಮಹೋದರ','ಗಜಾನನ','ಲಂಬೋದರ','ವಿಕಟ','ವಿಘ್ನರಾಜ','ಧೂಮ್ರವರ್ಣ','ಯೋಗಚರಿತ') if lang=='kn' else (*NAMES[:8], 'Yogacharitam')
        def named(m):
            k=int(m[2])
            return m[1]+m[3]+' · <bdi>'+escape(names[k-1])+'</bdi>'+m[4]
        s=re.sub(r'(<a href="/[a-z]{2,3}/mudgala-purana/khanda-([1-9])/">)([^<·]+)([^<]*</a>)',named,s)
        volume=re.search(r'khanda-([1-9])/$',route)
        if volume:
            s=re.sub(r'(<h1>[^<]+)(</h1>)',lambda m:m[1]+' · <bdi>'+escape(names[int(volume[1])-1])+'</bdi>'+m[2],s,count=1)
        s=chapter_search.attach(s,route,lang,names)
    s=re.sub(r'(<section class="edition-hero">.*?)(<img [^>]+>)(\s*</section>)',
             lambda m:m[1]+'<figure class="hero-art"><img src="/redesign-assets/sacred-ganesha.webp" srcset="/redesign-assets/sacred-ganesha-480.webp 480w, /redesign-assets/sacred-ganesha-768.webp 768w, /redesign-assets/sacred-ganesha.webp 1200w" sizes="(max-width: 760px) 100vw, 560px" alt="Shri Ganesha watercolor"></figure>'+m[3],s,count=1,flags=re.S)
    if re.fullmatch(r'/([a-z]{2,3})/mudgala-purana/',route):
        # Preserve the existing exact data-resume-edition hook in write().
        s=s.replace(f'>{escape(label(lang,"ಉಚಿತವಾಗಿ ಓದಿ","Read free"))}</a>',f'>{escape("Start reading" if lang=="en" else label(lang,"ಉಚಿತವಾಗಿ ಓದಿ","Read free"))}</a>',1)
    return s

def reader_page(s,route,lang):
    # Keep one h1 within #chapter-content (chapter.js uses it for position).
    match=re.search(r'<h1 class="chapter-title">.*?</h1>',s,re.S)
    if not match:return s
    first=re.search(r'id="(kh\d{2}-ch\d{3}-[a-z]?v\d+)"',s[match.end():])
    if not first:return s
    count=len(set(re.findall(r'id="(kh\d{2}-ch\d{3}-[a-z]?v\d+)"',s)))
    bkh=re.search(r'data-khanda="(\d+)"',s);bch=re.search(r'data-chapter="(\d+)"',s)
    assert bkh and bch
    k,c=int(bkh[1]),int(bch[1])
    name = ('ವಕ್ರತುಂಡ','ಏಕದಂತ','ಮಹೋದರ','ಗಜಾನನ','ಲಂಬೋದರ','ವಿಕಟ','ವಿಘ್ನರಾಜ','ಧೂಮ್ರವರ್ಣ','ಯೋಗಚರಿತ')[k-1] if lang=='kn' else (*NAMES[:8], 'Yogacharitam')[k-1]
    # A chapter opens directly into the scripture. Art remains in the narrative,
    # and the approved Khanda artwork remains on volume pages.
    banner=f'<div class="chapter-banner sacred-chapter-banner"><div class="chapter-intro"><div class="chapter-kicker"><bdi>{escape(name)}</bdi></div>{match[0]}<div class="chapter-intro-bottom"><span class="chapter-count">{count} {escape(label(lang,"ಶ್ಲೋಕ","shlokas"))}</span></div></div></div>'
    s=s[:match.start()]+banner+s[match.end():]
    # Show localized labels above native pickers; existing IDs and accessible names remain.
    for ident,key,english in (('reading-language','ಓದುವ ಭಾಷೆ','Reading language'),('khanda-select','ಖಂಡ','Khanda'),('chapter-select','ಅಧ್ಯಾಯ','Chapter')):
        pattern=rf'(<select id="{ident}"[^>]*>.*?</select>)'
        name=escape(label(lang,key,english))
        s,n=re.subn(pattern,lambda m:f'<div class="sacred-picker"><label for="{ident}">{name}</label>{m[1]}</div>',s,count=1,flags=re.S)
        assert n==1,(route,ident)
    s=s.replace('<div class="reader-pickers">',f'<div class="sacred-guide"><h2>{escape(label(lang,"ಅಧ್ಯಾಯದ ಸಂಚರಣೆ","Chapter guide"))}</h2><p class="sacred-progress" aria-live="polite"></p><div class="progress-track"><div class="sacred-progress-fill"></div></div></div><div class="reader-pickers">',1)
    js=f'<div class="sacred-jump"><label for="sacred-jump">{escape(label(lang,"ಶ್ಲೋಕ","Jump to shloka"))}</label><select id="sacred-jump"></select></div><div class="verse-grid sacred-grid" aria-label="{escape(label(lang,"ಶ್ಲೋಕ","Shlokas"),quote=True)}"></div>'
    s=s.replace('</div>\n<p id="reading-status"',js+'</div>\n<p id="reading-status"',1)
    contents,close,options=(escape(v,quote=True) for v in reader_chrome.LABELS.get(lang,reader_chrome.LABELS['en']))
    focus=escape(chapter_search.FOCUS.get(lang,chapter_search.FOCUS['en']),quote=True)
    directory=f'/{lang}/mudgala-purana/chapters/'
    s=s.replace('<div class="reader-toolbar"', '<div id="reader-options" class="reader-toolbar"', 1)
    s=s.replace('<div class="reader-pickers">',f'<div class="reader-sheet-heading"><h2 id="reader-sheet-title">{options}</h2><button type="button" class="reader-options-close" aria-label="{close}">×</button></div><div class="reader-pickers">',1)
    bar=(f'<div class="reader-position" hidden>'
        f'<a class="reader-contents-link" href="{directory}" aria-label="{contents}" title="{contents}"><span class="reader-contents-icon" aria-hidden="true"></span><span class="reader-contents-label">{contents}</span></a>'
        '<div class="reader-position-copy"><span class="reader-position-chapter"></span><span class="reader-position-count"><span class="reader-position-verse"></span><span class="reader-position-total"></span></span></div>'
        f'<button type="button" class="reader-options-toggle" aria-label="{options}" title="{options}" aria-expanded="false" aria-controls="reader-options"><span class="reader-aa" aria-hidden="true">Aa</span><span class="reader-options-label">{options}</span></button>'
        f'<button type="button" class="reader-focus-toggle" aria-pressed="false" aria-label="{focus}" title="{focus}"><span class="reader-focus-icon" aria-hidden="true"></span></button>'
        '<div class="reader-position-track" aria-hidden="true"><div class="reader-position-fill"></div></div></div>')
    s,n=re.subn(r'<div class="reader-position" aria-hidden="true" hidden>.*?</div>', '',s,count=1,flags=re.S)
    assert n==1,route
    s=s.replace('<div id="reader-options"',bar+'<div class="reader-options-scrim" hidden></div><div id="reader-options"',1)
    # Label the chapter index distinctly from the verse progress.
    s=re.sub(r'(<a class="chapter-index"[^>]*>)([^<]+)',lambda m:m[1]+escape(label(lang,"ಅಧ್ಯಾಯ","Chapter"))+' '+m[2],s,count=1)
    # Allow the same Sanskrit verse to be read in Devanagari or IAST.
    if 'data-devanagari=' in s:
        script_labels={'en':'Shloka script','fr':'Écriture des versets','ru':'Письмо стихов','zh':'偈颂文字','ar':'خط الأبيات','es':'Escritura de los versos','de':'Schrift der Verse','pt':'Escrita dos versos','ja':'詩節の文字'}
        script_name=escape(script_labels.get(lang,'Script'))
        selector=f'<div class="script-picker"><label for="shloka-script">{script_name}</label><select id="shloka-script" aria-label="{script_name}"><option value="latin">IAST</option><option value="deva" lang="sa-Deva">देवनागरी</option></select></div>'
        s=s.replace('<div class="reader-actions">',selector+'<div class="reader-actions">',1)
    # Existing group mode, text size controls, project scripts, and native anchor semantics stay.
    return s

def apply(s,route):
    if '<meta http-equiv="refresh"' in s:return s
    m=re.search(r'<html lang="([^"]+)"',s)
    if not m:return s
    lang=m[1];reader='class="reader-page' in s
    if route=='/':s=home(s)
    elif reader:s=reader_page(s,route,lang)
    else:s=page(s,route,lang)
    s=theme_header(s,route,lang,reader)
    if not reader:s=foot(s,lang,route)
    links=''.join(f'<link rel="stylesheet" href="{ASSETS}{f}">' for f in ('sacred-reference.css','sacred-home.css','sacred-library.css','sacred-integration.css','ui-icons.css'))
    return s.replace('</head>',links+f'<script defer src="{ASSETS}sacred-theme.js"></script></head>',1)

