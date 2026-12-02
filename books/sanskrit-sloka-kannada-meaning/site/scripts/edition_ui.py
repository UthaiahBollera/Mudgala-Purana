"""Shared edition/reader chrome localization; canon book sources remain untouched."""
from html import escape
import re


TEXT = {
    'ಮುಖ್ಯ ವಿಷಯಕ್ಕೆ ಹೋಗಿ': ('Skip to content', 'मुख्य सामग्री पर जाएँ', 'मुख्यपाठं गच्छतु', 'Aller au contenu principal', 'முதன்மை உள்ளடக்கத்திற்குச் செல்', 'ప్రధాన విషయానికి వెళ్లండి'),
    'ಮುಖ್ಯ ಸಂಚರಣೆ': ('Main navigation', 'मुख्य नेविगेशन', 'मुख्यसञ्चरणम्', 'Navigation principale', 'முதன்மை வழிசெலுத்தல்', 'ప్రధాన నావిగేషన్'),
    'ಎಲ್ಲ ಖಂಡಗಳು ಮತ್ತು ಅಧ್ಯಾಯಗಳು': ('Khandas and chapters', 'खण्ड और अध्याय', 'खण्डाध्यायसूची', 'Khandas et chapitres', 'காண்டங்களும் அத்தியாயங்களும்', 'ఖండాలు మరియు అధ్యాయాలు'),
    'ಅಧ್ಯಾಯಗಳು': ('Chapters', 'अध्याय', 'अध्यायाः', 'Chapitres', 'அத்தியாயங்கள்', 'అధ్యాయాలు'),
    'ಎಲ್ಲ ಭಾಷೆಗಳು': ('All languages', 'सभी भाषाएँ', 'सर्वाः भाषाः', 'Toutes les langues', 'அனைத்து மொழிகள்', 'అన్ని భాషలు'),
    'ಭಾಷೆಗಳು': ('Languages', 'भाषाएँ', 'भाषाः', 'Langues', 'மொழிகள்', 'భాషలు'),
    'ಡೌನ್\u200cಲೋಡ್\u200cಗಳು': ('Downloads', 'डाउनलोड', 'अवतारणम्', 'Téléchargements', 'பதிவிறக்கங்கள்', 'డౌన్\u200cలోడ్\u200cలు'),
    'ಖರೀದಿ': ('Buy', 'खरीदें', 'क्रयः', 'Acheter', 'வாங்கு', 'కొనండి'),
    'ಪುರಾಣದ ಕುರಿತು': ('About the Purana', 'पुराण के बारे में', 'पुराणपरिचयः', 'À propos du Purana', 'புராணத்தைப் பற்றி', 'పురాణం గురించి'),
    'ನಮ್ಮ ಧ್ಯೇಯ': ('Our mission', 'हमारा उद्देश्य', 'अस्माकमुद्देश्यम्', 'Notre mission', 'எங்கள் நோக்கம்', 'మా లక్ష్యం'),
    'ಇನ್ನಷ್ಟು': ('More', 'और', 'अधिकम्', 'Plus', 'மேலும்', 'మరిన్ని'),
    'ಉಚಿತವಾಗಿ ಓದಿ': ('Read free', 'निःशुल्क पढ़ें', 'निःशुल्कं पठतु', 'Lire gratuitement', 'இலவசமாகப் படி', 'ఉచితంగా చదవండి'),
    'ಓದಿ': ('Read', 'पढ़ें', 'पठतु', 'Lire', 'படி', 'చదవండి'),
    'ಪೂರ್ಣ ಪಾಠ': ('Read', 'पढ़ें', 'पठतु', 'Lire', 'படி', 'చదవండి'),
    'ದೀಪದ ಪಕ್ಕದಲ್ಲಿರುವ ಶ್ರೀ ಗಣೇಶನ ಕಂಚಿನ ಮೂರ್ತಿ': ('A bronze statue of Shri Ganesha beside a lamp', 'दीप के पास श्री गणेश की कांस्य प्रतिमा', 'दीपसमीपे श्रीगणेशस्य कांस्यप्रतिमा', 'Une statue en bronze de Shri Ganesha à côté d’une lampe', 'விளக்கின் அருகில் ஸ்ரீ கணேசரின் வெண்கலச் சிலை', 'దీపం పక్కన శ్రీ గణేశుని కంచు విగ్రహం'),
    'ಓದುವ ಆಯ್ಕೆಗಳು': ('Reading options', 'पढ़ने के विकल्प', 'पठनविकल्पाः', 'Options de lecture', 'வாசிப்பு விருப்பங்கள்', 'పఠన ఎంపికలు'),
    'ಓದುವ ಭಾಷೆ': ('Reading language', 'पढ़ने की भाषा', 'पठनभाषा', 'Langue de lecture', 'வாசிப்பு மொழி', 'పఠన భాష'),
    'ಖಂಡಗಳು': ('Khandas', 'खण्ड', 'खण्डाः', 'Khandas', 'காண்டங்கள்', 'ఖండాలు'),
    'ಖಂಡ': ('Khanda', 'खण्ड', 'खण्डः', 'Khanda', 'காண்டம்', 'ఖండం'),
    'ಅಧ್ಯಾಯ': ('Chapter', 'अध्याय', 'अध्यायः', 'Chapitre', 'அத்தியாயம்', 'అధ్యాయం'),
    'ಶ್ಲೋಕದ ವಿನ್ಯಾಸ': ('Verse layout', 'श्लोक विन्यास', 'श्लोकविन्यासः', 'Affichage des versets', 'சுலோக அமைப்பு', 'శ్లోకాల అమరిక'),
    'ಗುಂಪಾಗಿ': ('Grouped', 'समूह में', 'समूहेन', 'Groupés', 'தொகுப்பாக', 'సమూహంగా'),
    'ಒಂದೊಂದಾಗಿ': ('One by one', 'एक-एक करके', 'एकैकशः', 'Un par un', 'ஒவ்வொன்றாக', 'ఒక్కటొక్కటిగా'),
    'ಅಕ್ಷರದ ಗಾತ್ರ': ('Text size', 'अक्षर आकार', 'अक्षरपरिमाणम्', 'Taille du texte', 'எழுத்தளவு', 'అక్షర పరిమాణం'),
    'ಅಕ್ಷರದ ಗಾತ್ರ ಕಡಿಮೆ ಮಾಡಿ': ('Decrease text size', 'अक्षर छोटे करें', 'अक्षरपरिमाणं न्यूनीकरोतु', 'Réduire la taille du texte', 'எழுத்தளவைக் குறை', 'అక్షర పరిమాణాన్ని తగ్గించండి'),
    'ಅಕ್ಷರದ ಗಾತ್ರ ಹೆಚ್ಚಿಸಿ': ('Increase text size', 'अक्षर बड़े करें', 'अक्षरपरिमाणं वर्धयतु', 'Augmenter la taille du texte', 'எழுத்தளவை அதிகரி', 'అక్షర పరిమాణాన్ని పెంచండి'),
    'ಅಧ್ಯಾಯದ ಪಾಠ': ('Chapter text', 'अध्याय का पाठ', 'अध्यायपाठः', 'Texte du chapitre', 'அத்தியாய உரை', 'అధ్యాయ పాఠం'),
    'ಅಧ್ಯಾಯದ ಸಂಚರಣೆ': ('Chapter navigation', 'अध्याय नेविगेशन', 'अध्यायसञ्चरणम्', 'Navigation entre les chapitres', 'அத்தியாய வழிசெலுத்தல்', 'అధ్యాయ నావిగేషన్'),
    'ಹಿಂದಿನ ಅಧ್ಯಾಯ': ('Previous chapter', 'पिछला अध्याय', 'पूर्वोऽध्यायः', 'Chapitre précédent', 'முந்தைய அத்தியாயம்', 'మునుపటి అధ్యాయం'),
    'ಮುಂದಿನ ಅಧ್ಯಾಯ': ('Next chapter', 'अगला अध्याय', 'अग्रिमोऽध्यायः', 'Chapitre suivant', 'அடுத்த அத்தியாயம்', 'తదుపరి అధ్యాయం'),
    'ಶ್ಲೋಕ': ('Verse', 'श्लोक', 'श्लोकः', 'Verset', 'சுலோகம்', 'శ్లోకం'),
    'All languages…': ('All languages…', 'सभी भाषाएँ…', 'सर्वाः भाषाः…', 'Toutes les langues…', 'அனைத்து மொழிகள்…', 'అన్ని భాషలు…'),
    'Buy': ('Buy', 'खरीदें', 'क्रयः', 'Acheter', 'வாங்கு', 'కొనండి'),
    'Downloads': ('Downloads', 'डाउनलोड', 'अवतारणम्', 'Téléchargements', 'பதிவிறக்கங்கள்', 'డౌన్\u200cలోడ్\u200cలు'),
}
LANG_ORDER = ('en', 'hi', 'sa', 'fr', 'ta', 'te')
EDITION = {
    'en': ('English edition', 'Khandas', 'Chapters'),
    'hi': ('हिन्दी संस्करण', 'खण्ड', 'अध्याय'),
    'sa': ('संस्कृतसंस्करणम्', 'खण्डाः', 'अध्यायाः'),
    'fr': ('Édition française', 'khandas', 'chapitres'),
    'ta': ('தமிழ்ப் பதிப்பு', 'காண்டங்கள்', 'அத்தியாயங்கள்'),
    'te': ('తెలుగు సంచిక', 'ఖండాలు', 'అధ్యాయాలు'),
}
AUDIO_TEXT = {
    'en': ('Shloka {verse} audio (play or pause)', 'Audio could not play. Try again.'),
    'hi': ('श्लोक {verse} की ध्वनि (चलाएँ या रोकें)', 'ध्वनि नहीं चल सकी। फिर कोशिश करें।'),
    'sa': ('श्लोकस्य {verse} ध्वनिः (चालयतु वा विरमयतु)', 'ध्वनिः न चालितः। पुनः प्रयतताम्।'),
    'fr': ('Audio du verset {verse} (lecture ou pause)', 'Impossible de lire l’audio. Réessayez.'),
    'ta': ('சுலோகம் {verse} ஒலி (இயக்கு அல்லது இடைநிறுத்து)', 'ஒலியை இயக்க முடியவில்லை. மீண்டும் முயலவும்.'),
    'te': ('శ్లోకం {verse} ధ్వని (ప్లే లేదా పాజ్ చేయండి)', 'ధ్వని ప్లే కాలేదు. మళ్లీ ప్రయత్నించండి.'),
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
    elif code == 'fr' and count == 1:
        name = 'khanda' if kind == 'khanda' else 'chapitre'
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
