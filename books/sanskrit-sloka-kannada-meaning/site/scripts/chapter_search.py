"""Client-side discovery of only published chapters, using real crawlable URLs."""
from html import escape
import re
import edition_ui

INDEXES = {}
# Per-edition translations for the three search UI strings.
LABELS = {
    'en': ('Find a chapter','Chapter number or Khanda name','No matching chapters','Matching chapters'),
    'kn': ('ಅಧ್ಯಾಯ ಹುಡುಕಿ','ಅಧ್ಯಾಯದ ಸಂಖ್ಯೆ ಅಥವಾ ಖಂಡದ ಹೆಸರು','ಹೊಂದುವ ಅಧ್ಯಾಯಗಳಿಲ್ಲ','ಹೊಂದುವ ಅಧ್ಯಾಯಗಳು'),
    'sa': ('अध्यायं अन्वेषयतु','अध्यायसङ्ख्या वा खण्डनाम','अध्यायाः न लब्धाः','लब्धाः अध्यायाः'),
    'hi': ('अध्याय खोजें','अध्याय संख्या या खंड का नाम','कोई अध्याय नहीं मिला','मिले हुए अध्याय'),
    'fr': ('Rechercher un chapitre','Numéro de chapitre ou nom du khanda','Aucun chapitre trouvé','Chapitres trouvés'),
    'ta': ('அத்தியாயத்தைத் தேடுங்கள்','அத்தியாய எண் அல்லது காண்டத்தின் பெயர்','அத்தியாயம் கிடைக்கவில்லை','பொருந்தும் அத்தியாயங்கள்'),
    'te': ('అధ్యాయం వెతకండి','అధ్యాయం సంఖ్య లేదా ఖండం పేరు','అధ్యాయాలు కనబడలేదు','సరిపోలిన అధ్యాయాలు'),
    'ru': ('Найти главу','Номер главы или название книги','Главы не найдены','Найденные главы'),
    'zh': ('查找章节','章节编号或篇名','未找到匹配章节','匹配章节'),
    'ar': ('ابحث عن فصل','رقم الفصل أو اسم الجزء','لم يتم العثور على فصول','الفصول المطابقة'),
    'ml': ('അധ്യായം തിരയുക','അധ്യായ നമ്പർ അല്ലെങ്കിൽ ഖണ്ഡത്തിന്റെ പേര്','അധ്യായങ്ങൾ കണ്ടെത്തിയില്ല','പൊരുത്തപ്പെടുന്ന അധ്യായങ്ങൾ'),
    'as': ('অধ্যায় বিচাৰক','অধ্যায়ৰ সংখ্যা বা খণ্ডৰ নাম','কোনো অধ্যায় পোৱা নগ’ল','পোৱা অধ্যায়সমূহ'),
    'or': ('ଅଧ୍ୟାୟ ଖୋଜନ୍ତୁ','ଅଧ୍ୟାୟ ସଂଖ୍ୟା ବା ଖଣ୍ଡର ନାମ','କୌଣସି ଅଧ୍ୟାୟ ମିଳିଲା ନାହିଁ','ମିଳିଥିବା ଅଧ୍ୟାୟ'),
    'es': ('Buscar un capítulo','Número de capítulo o nombre del khanda','No se encontraron capítulos','Capítulos encontrados'),
    'de': ('Kapitel suchen','Kapitelnummer oder Khanda-Name','Keine Kapitel gefunden','Gefundene Kapitel'),
    'pt': ('Buscar um capítulo','Número do capítulo ou nome do khanda','Nenhum capítulo encontrado','Capítulos encontrados'),
    'ja': ('章を検索','章番号または巻名','一致する章がありません','一致する章'),
    'mr': ('अध्याय शोधा','अध्याय क्रमांक किंवा खंडाचे नाव','अध्याय सापडले नाहीत','जुळणारे अध्याय'),
    'gu': ('અધ્યાય શોધો','અધ્યાયનો નંબર અથવા ખંડનું નામ','કોઈ અધ્યાય મળ્યો નથી','મેળ ખાતા અધ્યાયો')
}
FOCUS = dict(zip(LABELS,('Focus mode','ಕೇಂದ್ರಿತ ಓದು','एकाग्रपठनम्','एकाग्र पठन','Mode concentration','கவன வாசிப்பு','ఏకాగ్ర పఠనం','Режим чтения','专注模式','وضع التركيز','ഏകാഗ്ര വായന','একাগ্ৰ পঠন','ଏକାଗ୍ର ପଠନ','Modo concentración','Fokusmodus','Modo de foco','集中モード','एकाग्र वाचन','એકાગ્ર વાંચન')))

def attach(s,route,code,names):
    if code not in INDEXES or '<ol class="crawlable-list">' not in s:
        return s
    scope=re.search(r'khanda-([1-9])/$',route)
    label,hint,empty,results=map(escape,LABELS[code])
    number=lambda n: str(n).translate(str.maketrans('0123456789','೦೧೨೩೪೫೬೭೮೯')) if code=='kn' else str(n)
    khanda = 'Khanda' if code=='en' else edition_ui.label(code,'ಖಂಡ')
    chapter = 'Chapter' if code=='en' else edition_ui.label(code,'ಅಧ್ಯಾಯ')
    items=[]
    for k,c in INDEXES[code]:
        if scope and k!=int(scope[1]):continue
        caption=f'{khanda} {number(k)} · {names[k-1]} · {chapter} {number(c)}'
        path=f'/{code}/mudgala-purana/khanda-{k}/{c}/'
        items.append(f'<li data-khanda="{k}" data-chapter="{c}"><a href="{path}">{escape(caption)}</a></li>')
    if not items:return s
    block=(f'<section class="chapter-search" data-khanda-label="{escape(khanda,quote=True)}" data-chapter-label="{escape(chapter,quote=True)}" hidden><label for="chapter-search-input">{label}</label>'
           f'<div class="chapter-search-field"><input id="chapter-search-input" type="search" autocomplete="off" placeholder="{hint} (1.12)"></div>'
           f'<p class="chapter-search-status" role="status" data-empty="{empty}" data-results="{results}"></p>'
           '<ul class="chapter-search-results" hidden></ul><template id="chapter-search-index">'
           +''.join(items)+'</template></section>')
    return s.replace('<ol class="crawlable-list">',block+'<ol class="crawlable-list">',1).replace('</head>','<script defer src="/redesign-assets/chapter-search.js"></script></head>',1)

