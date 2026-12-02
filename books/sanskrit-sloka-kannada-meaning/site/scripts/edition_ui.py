"""Shared edition/reader chrome localization; canon book sources remain untouched."""
from html import escape
import re


TEXT = {
    'ಮುಖ್ಯ ವಿಷಯಕ್ಕೆ ಹೋಗಿ': ('Skip to content', 'मुख्य सामग्री पर जाएँ', 'मुख्यपाठं गच्छतु'),
    'ಮುಖ್ಯ ಸಂಚರಣೆ': ('Main navigation', 'मुख्य नेविगेशन', 'मुख्यसञ्चरणम्'),
    'ಎಲ್ಲ ಖಂಡಗಳು ಮತ್ತು ಅಧ್ಯಾಯಗಳು': ('Khandas and chapters', 'खण्ड और अध्याय', 'खण्डाध्यायसूची'),
    'ಅಧ್ಯಾಯಗಳು': ('Chapters', 'अध्याय', 'अध्यायाः'),
    'ಎಲ್ಲ ಭಾಷೆಗಳು': ('All languages', 'सभी भाषाएँ', 'सर्वाः भाषाः'),
    'ಭಾಷೆಗಳು': ('Languages', 'भाषाएँ', 'भाषाः'),
    'ಡೌನ್‌ಲೋಡ್‌ಗಳು': ('Downloads', 'डाउनलोड', 'अवतारणम्'),
    'ಖರೀದಿ': ('Buy', 'खरीदें', 'क्रयः'),
    'ಪುರಾಣದ ಕುರಿತು': ('About the Purana', 'पुराण के बारे में', 'पुराणपरिचयः'),
    'ನಮ್ಮ ಧ್ಯೇಯ': ('Our mission', 'हमारा उद्देश्य', 'अस्माकमुद्देश्यम्'),
    'ಇನ್ನಷ್ಟು': ('More', 'और', 'अधिकम्'),
    'ಉಚಿತವಾಗಿ ಓದಿ': ('Read free', 'निःशुल्क पढ़ें', 'निःशुल्कं पठतु'),
    'ಓದಿ': ('Read', 'पढ़ें', 'पठतु'),
    'ಪೂರ್ಣ ಪಾಠ': ('Read', 'पढ़ें', 'पठतु'),
    'ದೀಪದ ಪಕ್ಕದಲ್ಲಿರುವ ಶ್ರೀ ಗಣೇಶನ ಕಂಚಿನ ಮೂರ್ತಿ': ('A bronze statue of Shri Ganesha beside a lamp', 'दीप के पास श्री गणेश की कांस्य प्रतिमा', 'दीपसमीपे श्रीगणेशस्य कांस्यप्रतिमा'),
    'ಓದುವ ಆಯ್ಕೆಗಳು': ('Reading options', 'पढ़ने के विकल्प', 'पठनविकल्पाः'),
    'ಓದುವ ಭಾಷೆ': ('Reading language', 'पढ़ने की भाषा', 'पठनभाषा'),
    'ಖಂಡಗಳು': ('Khandas', 'खण्ड', 'खण्डाः'),
    'ಖಂಡ': ('Khanda', 'खण्ड', 'खण्डः'),
    'ಅಧ್ಯಾಯ': ('Chapter', 'अध्याय', 'अध्यायः'),
    'ಶ್ಲೋಕದ ವಿನ್ಯಾಸ': ('Verse layout', 'श्लोक विन्यास', 'श्लोकविन्यासः'),
    'ಗುಂಪಾಗಿ': ('Grouped', 'समूह में', 'समूहेन'),
    'ಒಂದೊಂದಾಗಿ': ('One by one', 'एक-एक करके', 'एकैकशः'),
    'ಅಕ್ಷರದ ಗಾತ್ರ': ('Text size', 'अक्षर आकार', 'अक्षरपरिमाणम्'),
    'ಅಕ್ಷರದ ಗಾತ್ರ ಕಡಿಮೆ ಮಾಡಿ': ('Decrease text size', 'अक्षर छोटे करें', 'अक्षरपरिमाणं न्यूनीकरोतु'),
    'ಅಕ್ಷರದ ಗಾತ್ರ ಹೆಚ್ಚಿಸಿ': ('Increase text size', 'अक्षर बड़े करें', 'अक्षरपरिमाणं वर्धयतु'),
    'ಅಧ್ಯಾಯದ ಪಾಠ': ('Chapter text', 'अध्याय का पाठ', 'अध्यायपाठः'),
    'ಅಧ್ಯಾಯದ ಸಂಚರಣೆ': ('Chapter navigation', 'अध्याय नेविगेशन', 'अध्यायसञ्चरणम्'),
    'ಹಿಂದಿನ ಅಧ್ಯಾಯ': ('Previous chapter', 'पिछला अध्याय', 'पूर्वोऽध्यायः'),
    'ಮುಂದಿನ ಅಧ್ಯಾಯ': ('Next chapter', 'अगला अध्याय', 'अग्रिमोऽध्यायः'),
    'ಶ್ಲೋಕ': ('Verse', 'श्लोक', 'श्लोकः'),
    'All languages…': ('All languages…', 'सभी भाषाएँ…', 'सर्वाः भाषाः…'),
    'Buy': ('Buy', 'खरीदें', 'क्रयः'),
    'Downloads': ('Downloads', 'डाउनलोड', 'अवतारणम्'),
}
LANG_ORDER = ('en', 'hi', 'sa')
EDITION = {
    'en': ('English edition', 'Khandas', 'Chapters'),
    'hi': ('हिन्दी संस्करण', 'खण्ड', 'अध्याय'),
    'sa': ('संस्कृतसंस्करणम्', 'खण्डाः', 'अध्यायाः'),
}
AUDIO_TEXT = {
    'en': ('Shloka {verse} audio (play or pause)', 'Audio could not play. Try again.'),
    'hi': ('श्लोक {verse} की ध्वनि (चलाएँ या रोकें)', 'ध्वनि नहीं चल सकी। फिर कोशिश करें।'),
    'sa': ('श्लोकस्य {verse} ध्वनिः (चालयतु वा विरमयतु)', 'ध्वनिः न चालितः। पुनः प्रयतताम्।'),
}

# Only visible text and quoted UI attributes are translated. Run once after
# structural slots are filled, so e.g. “text size” cannot match inside a label.
_PATTERN = re.compile('|'.join(re.escape(t) for t in sorted(TEXT, key=len, reverse=True)))


def label(code, kannada):
    return kannada if code == 'kn' else TEXT[kannada][LANG_ORDER.index(code)]


def localize(shell, code, title):
    if code == 'kn':
        return shell
    shell = shell.replace('<html lang="kn">', f'<html lang="{code}">', 1)
    shell = shell.replace('class="library editorial-page locale-kn"', f'class="library editorial-page locale-{code}"')
    shell = shell.replace('lang="kn"><noscript>', f'lang="{code}"><noscript>')
    shell = shell.replace('ಮುದ್ಗಲ ಪುರಾಣ', escape(title))
    shell = shell.replace('<small lang="en">KANNADA EDITION</small>',
                          f'<small lang="{code}">{escape(EDITION[code][0])}</small>')
    return _PATTERN.sub(lambda m: escape(label(code, m[0]), quote=True), shell)


def list_markup(links):
    return '<ol class="crawlable-list">'+''.join(
        f'<li><a href="{escape(href, quote=True)}">{escape(title)}</a></li>' for href,title in links
    )+'</ol>'


def quantity(code, count, kind):
    if code == 'en' and count == 1:
        name = 'Khanda' if kind == 'khanda' else 'Chapter'
    else:
        name = EDITION[code][1 if kind == 'khanda' else 2]
    return f'{count} {name}'


def edition_shell(shell, code, cfg, home, index, first, khanda_count, chapter_count):
    # The source is the Kannada edition template; availability changes which
    # optional download/print blocks are rendered, never the surrounding layout.
    shell = re.sub(r'<section class="edition-options".*?</section>\s*', '', shell, flags=re.S)
    shell = re.sub(r'<meta name="description"[^>]*>', '', shell)
    shell = re.sub(r'<title>.*?</title>', lambda _: f'<title>{escape(cfg["title"])} | {escape(cfg["name"])}</title>', shell)
    shell = shell.replace('</head>',f'<meta name="description" content="{escape(cfg["title"],quote=True)} · {escape(cfg["name"],quote=True)}"></head>',1)
    shell = shell.replace('<a class="mast-brand" href="/">', f'<a class="mast-brand" href="{home}">')
    shell = shell.replace('href="/kn/about-the-purana/"', 'href="/about-the-purana/"')
    shell = shell.replace('href="/kn/our-mission/"', 'href="/our-mission/"')
    shell = re.sub(r'<p class="edition-kicker">[^<]*</p>', lambda _: f'<p class="edition-kicker">{escape(EDITION[code][0])}</p>', shell)
    shell = re.sub(r'(<h1>[^<]*</h1>)\s*<p>[^<]*</p>', r'\1', shell, count=1)
    stats = quantity(code, khanda_count, 'khanda') + ' · ' + quantity(code, chapter_count, 'chapter')
    shell = re.sub(r'<p class="edition-stats">[^<]*</p>', lambda _: f'<p class="edition-stats">{stats}</p>', shell)
    shell = shell.replace('/kn/mudgala-purana/khanda-1/1/', first)
    shell = re.sub(r'(<a href=")[^"]+(">ಅಧ್ಯಾಯಗಳು</a>)',lambda m:m[1]+index+m[2],shell)
    shell = shell.replace('</div>\n</div>\n<img',f'</div><p><a href="{index}">ಎಲ್ಲ ಖಂಡಗಳು ಮತ್ತು ಅಧ್ಯಾಯಗಳು</a></p>\n</div>\n<img',1)
    return localize(shell, code, cfg['title'])
