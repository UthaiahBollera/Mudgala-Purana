"""Shared edition/reader chrome localization; canon book sources remain untouched."""
from html import escape
import re


TEXT = {
    'ಮುಖ್ಯ ವಿಷಯಕ್ಕೆ ಹೋಗಿ': ('Skip to content', 'मुख्य सामग्री पर जाएँ', 'मुख्यपाठं गच्छतु', 'Aller au contenu principal', 'முதன்மை உள்ளடக்கத்திற்குச் செல்', 'ప్రధాన విషయానికి వెళ్లండి', 'К содержанию', '跳转至正文', 'انتقل إلى المحتوى', 'പ്രധാന ഉള്ളടക്കത്തിലേക്ക്', 'মূল বিষয়লৈ যাওক', 'ମୁଖ୍ୟ ବିଷୟକୁ ଯାଆନ୍ତୁ', 'Saltar al contenido', 'Zum Inhalt springen', 'Ir para o conteúdo', '本文へ移動', 'मुख्य मजकुराकडे जा', 'મુખ્ય લખાણ પર જાઓ'),
    'ಮುಖ್ಯ ಸಂಚರಣೆ': ('Main navigation', 'मुख्य नेविगेशन', 'मुख्यसञ्चरणम्', 'Navigation principale', 'முதன்மை வழிசெலுத்தல்', 'ప్రధాన నావిగేషన్', 'Главная навигация', '主导航', 'التنقل الرئيسي', 'പ്രധാന നാവിഗേഷൻ', 'মুখ্য নেভিগেশ্যন', 'ମୁଖ୍ୟ ନାଭିଗେସନ୍', 'Navegación principal', 'Hauptnavigation', 'Navegação principal', 'メインナビゲーション', 'मुख्य नेव्हिगेशन', 'મુખ્ય નેવિગેશન'),
    'ಎಲ್ಲ ಖಂಡಗಳು ಮತ್ತು ಅಧ್ಯಾಯಗಳು': ('Khandas and chapters', 'खण्ड और अध्याय', 'खण्डाध्यायसूची', 'Khandas et chapitres', 'காண்டங்களும் அத்தியாயங்களும்', 'ఖండాలు మరియు అధ్యాయాలు', 'Кханды и главы', '篇章目录', 'الأقسام والفصول', 'ഖണ്ഡങ്ങളും അധ്യായങ്ങളും', 'খণ্ড আৰু অধ্যায়', 'ଖଣ୍ଡ ଓ ଅଧ୍ୟାୟ', 'Khandas y capítulos', 'Khandas und Kapitel', 'Khandas e capítulos', 'カンダと章', 'सर्व खंड आणि अध्याय', 'બધા ખંડ અને અધ્યાય'),
    'ಅಧ್ಯಾಯಗಳು': ('Chapters', 'अध्याय', 'अध्यायाः', 'Chapitres', 'அத்தியாயங்கள்', 'అధ్యాయాలు', 'Главы', '章节', 'الفصول', 'അധ്യായങ്ങൾ', 'অধ্যায়', 'ଅଧ୍ୟାୟ', 'Capítulos', 'Kapitel', 'Capítulos', '章一覧', 'अध्याय', 'અધ્યાય'),
    'ಎಲ್ಲ ಭಾಷೆಗಳು': ('All languages', 'सभी भाषाएँ', 'सर्वाः भाषाः', 'Toutes les langues', 'அனைத்து மொழிகள்', 'అన్ని భాషలు', 'Все языки', '所有语言', 'جميع اللغات', 'എല്ലാ ഭാഷകളും', 'সকলো ভাষা', 'ସମସ୍ତ ଭାଷା', 'Todos los idiomas', 'Alle Sprachen', 'Todos os idiomas', 'すべての言語', 'सर्व भाषा', 'બધી ભાષાઓ'),
    'ಭಾಷೆಗಳು': ('Languages', 'भाषाएँ', 'भाषाः', 'Langues', 'மொழிகள்', 'భాషలు', 'Языки', '语言', 'اللغات', 'ഭാഷകൾ', 'ভাষা', 'ଭାଷା', 'Idiomas', 'Sprachen', 'Idiomas', '言語', 'भाषा', 'ભાષાઓ'),
    'ಡೌನ್\u200cಲೋಡ್\u200cಗಳು': ('Downloads', 'डाउनलोड', 'अवतारणम्', 'Téléchargements', 'பதிவிறக்கங்கள்', 'డౌన్\u200cలోడ్\u200cలు', 'Загрузки', '下载', 'التنزيلات', 'ഡൗൺലോഡുകൾ', 'ডাউনল’ড', 'ଡାଉନଲୋଡ୍', 'Descargas', 'Downloads', 'Downloads', 'ダウンロード', 'डाउनलोड', 'ડાઉનલોડ'),
    'ಖರೀದಿ': ('Buy', 'खरीदें', 'क्रयः', 'Acheter', 'வாங்கு', 'కొనండి', 'Купить', '购买', 'شراء', 'വാങ്ങുക', 'কিনক', 'କିଣନ୍ତୁ', 'Comprar', 'Kaufen', 'Comprar', '購入', 'खरेदी', 'ખરીદો'),
    'ಪುರಾಣದ ಕುರಿತು': ('About the Purana', 'पुराण के बारे में', 'पुराणपरिचयः', 'À propos du Purana', 'புராணத்தைப் பற்றி', 'పురాణం గురించి', 'О Пуране', '关于本书', 'عن البورانا', 'പുരാണത്തെക്കുറിച്ച്', 'পুৰাণৰ বিষয়ে', 'ପୁରାଣ ବିଷୟରେ', 'Sobre el Purana', 'Über das Purana', 'Sobre o Purana', 'プラーナについて', 'पुराणाविषयी', 'પુરાણ વિશે'),
    'ನಮ್ಮ ಧ್ಯೇಯ': ('Our mission', 'हमारा उद्देश्य', 'अस्माकमुद्देश्यम्', 'Notre mission', 'எங்கள் நோக்கம்', 'మా లక్ష్యం', 'Наша цель', '我们的使命', 'رسالتنا', 'ഞങ്ങളുടെ ലക്ഷ്യം', 'আমাৰ লক্ষ্য', 'ଆମର ଲକ୍ଷ୍ୟ', 'Nuestra misión', 'Unsere Mission', 'Nossa missão', '私たちの使命', 'आमचे ध्येय', 'અમારો ઉદ્દેશ'),
    'ಇನ್ನಷ್ಟು': ('More', 'और', 'अधिकम्', 'Plus', 'மேலும்', 'మరిన్ని', 'Ещё', '更多', 'المزيد', 'കൂടുതൽ', 'আৰু', 'ଅଧିକ', 'Más', 'Mehr', 'Mais', 'その他', 'आणखी', 'વધુ'),
    'ಉಚಿತವಾಗಿ ಓದಿ': ('Read free', 'निःशुल्क पढ़ें', 'निःशुल्कं पठतु', 'Lire gratuitement', 'இலவசமாகப் படி', 'ఉచితంగా చదవండి', 'Читать бесплатно', '免费阅读', 'اقرأ مجانًا', 'സൗജന്യമായി വായിക്കുക', 'বিনামূলীয়াকৈ পঢ়ক', 'ମାଗଣାରେ ପଢ଼ନ୍ତୁ', 'Leer gratis', 'Kostenlos lesen', 'Ler gratuitamente', '無料で読む', 'विनामूल्य वाचा', 'નિઃશુલ્ક વાંચો'),
    'ಓದಿ': ('Read', 'पढ़ें', 'पठतु', 'Lire', 'படி', 'చదవండి', 'Читать', '阅读', 'اقرأ', 'വായിക്കുക', 'পঢ়ক', 'ପଢ଼ନ୍ତୁ', 'Leer', 'Lesen', 'Ler', '読む', 'वाचा', 'વાંચો'),
    'ಪೂರ್ಣ ಪಾಠ': ('Read', 'पढ़ें', 'पठतु', 'Lire', 'படி', 'చదవండి', 'Читать', '阅读', 'اقرأ', 'വായിക്കുക', 'পঢ়ক', 'ପଢ଼ନ୍ତୁ', 'Leer', 'Lesen', 'Ler', '読む', 'संपूर्ण पाठ', 'સંપૂર્ણ પાઠ'),
    'ದೀಪದ ಪಕ್ಕದಲ್ಲಿರುವ ಶ್ರೀ ಗಣೇಶನ ಕಂಚಿನ ಮೂರ್ತಿ': ('A bronze statue of Shri Ganesha beside a lamp', 'दीप के पास श्री गणेश की कांस्य प्रतिमा', 'दीपसमीपे श्रीगणेशस्य कांस्यप्रतिमा', 'Une statue en bronze de Shri Ganesha à côté d’une lampe', 'விளக்கின் அருகில் ஸ்ரீ கணேசரின் வெண்கலச் சிலை', 'దీపం పక్కన శ్రీ గణేశుని కంచు విగ్రహం', 'Бронзовая статуэтка Шри Ганеши рядом со светильником', '油灯旁的象头神甘尼许青铜像', 'تمثال برونزي لشري غانيشا إلى جانب مصباح', 'ദീപത്തിനരികിൽ ശ്രീഗണേശന്റെ വെങ്കലമൂർത്തി', 'চাকিৰ কাষত শ্ৰীগণেশৰ ব্ৰঞ্জৰ মূৰ্তি', 'ଦୀପ ପାଖରେ ଶ୍ରୀଗଣେଶଙ୍କ କାଂସ୍ୟ ମୂର୍ତ୍ତି', 'Estatua de bronce de Shri Ganesha junto a una lámpara', 'Bronzestatue von Shri Ganesha neben einer Öllampe', 'Estátua de bronze de Shri Ganesha junto a uma lamparina', '灯明のそばにあるシュリー・ガネーシャの青銅像', 'दिव्याशेजारील श्री गणेशाची कांस्य मूर्ती', 'દીવાની બાજુમાં શ્રી ગણેશની કાંસાની મૂર્તિ'),
    'ಓದುವ ಆಯ್ಕೆಗಳು': ('Reading options', 'पढ़ने के विकल्प', 'पठनविकल्पाः', 'Options de lecture', 'வாசிப்பு விருப்பங்கள்', 'పఠన ఎంపికలు', 'Настройки чтения', '阅读选项', 'خيارات القراءة', 'വായനാ ക്രമീകരണങ്ങൾ', 'পঢ়াৰ বিকল্প', 'ପଢ଼ିବା ବିକଳ୍ପ', 'Opciones de lectura', 'Leseoptionen', 'Opções de leitura', '読書設定', 'वाचनाचे पर्याय', 'વાંચનના વિકલ્પો'),
    'ಓದುವ ಭಾಷೆ': ('Reading language', 'पढ़ने की भाषा', 'पठनभाषा', 'Langue de lecture', 'வாசிப்பு மொழி', 'పఠన భాష', 'Язык чтения', '阅读语言', 'لغة القراءة', 'വായനാഭാഷ', 'পঢ়াৰ ভাষা', 'ପଢ଼ିବା ଭାଷା', 'Idioma de lectura', 'Lesesprache', 'Idioma de leitura', '表示言語', 'वाचनाची भाषा', 'વાંચનની ભાષા'),
    'ಖಂಡಗಳು': ('Khandas', 'खण्ड', 'खण्डाः', 'Khandas', 'காண்டங்கள்', 'ఖండాలు', 'Кханды', '篇目', 'الأقسام', 'ഖണ്ഡങ്ങൾ', 'খণ্ড', 'ଖଣ୍ଡ', 'Khandas', 'Khandas', 'Khandas', 'カンダ一覧', 'खंड', 'ખંડ'),
    'ಖಂಡ': ('Khanda', 'खण्ड', 'खण्डः', 'Khanda', 'காண்டம்', 'ఖండం', 'Кханда', '篇', 'القسم', 'ഖണ്ഡം', 'খণ্ড', 'ଖଣ୍ଡ', 'Khanda', 'Khanda', 'Khanda', 'カンダ', 'खंड', 'ખંડ'),
    'ಅಧ್ಯಾಯ': ('Chapter', 'अध्याय', 'अध्यायः', 'Chapitre', 'அத்தியாயம்', 'అధ్యాయం', 'Глава', '章', 'الفصل', 'അധ്യായം', 'অধ্যায়', 'ଅଧ୍ୟାୟ', 'Capítulo', 'Kapitel', 'Capítulo', '章', 'अध्याय', 'અધ્યાય'),
    'ಶ್ಲೋಕದ ವಿನ್ಯಾಸ': ('Verse layout', 'श्लोक विन्यास', 'श्लोकविन्यासः', 'Affichage des versets', 'சுலோக அமைப்பு', 'శ్లోకాల అమరిక', 'Вид стихов', '偈颂排版', 'عرض الأبيات', 'ശ്ലോകവിന്യാസം', 'শ্লোকৰ বিন্যাস', 'ଶ୍ଲୋକ ବିନ୍ୟାସ', 'Vista de los versos', 'Versanzeige', 'Exibição dos versos', '詩節の表示', 'श्लोकांची मांडणी', 'શ્લોકોની ગોઠવણી'),
    'ಗುಂಪಾಗಿ': ('Grouped', 'समूह में', 'समूहेन', 'Groupés', 'தொகுப்பாக', 'సమూహంగా', 'Группами', '分组', 'مجمّعة', 'ഒരുമിച്ച്', 'গোটত', 'ଗୋଷ୍ଠୀରେ', 'En grupos', 'In Gruppen', 'Em grupos', 'まとめて表示', 'गटाने', 'સમૂહમાં'),
    'ಒಂದೊಂದಾಗಿ': ('One by one', 'एक-एक करके', 'एकैकशः', 'Un par un', 'ஒவ்வொன்றாக', 'ఒక్కటొక్కటిగా', 'По одному', '逐首', 'بيتًا بيتًا', 'ഒന്നൊന്നായി', 'এটাকৈ', 'ଗୋଟିଏ ଗୋଟିଏ କରି', 'Uno por uno', 'Einzeln', 'Um de cada vez', '一節ずつ表示', 'एकेक करून', 'એક પછી એક'),
    'ಅಕ್ಷರದ ಗಾತ್ರ': ('Text size', 'अक्षर आकार', 'अक्षरपरिमाणम्', 'Taille du texte', 'எழுத்தளவு', 'అక్షర పరిమాణం', 'Размер текста', '字号', 'حجم النص', 'അക്ഷരവലുപ്പം', 'আখৰৰ আকাৰ', 'ଅକ୍ଷର ଆକାର', 'Tamaño del texto', 'Schriftgröße', 'Tamanho do texto', '文字サイズ', 'अक्षरांचा आकार', 'અક્ષરનું કદ'),
    'ಅಕ್ಷರದ ಗಾತ್ರ ಕಡಿಮೆ ಮಾಡಿ': ('Decrease text size', 'अक्षर छोटे करें', 'अक्षरपरिमाणं न्यूनीकरोतु', 'Réduire la taille du texte', 'எழுத்தளவைக் குறை', 'అక్షర పరిమాణాన్ని తగ్గించండి', 'Уменьшить размер текста', '缩小字号', 'صغّر حجم النص', 'അക്ഷരവലുപ്പം കുറയ്ക്കുക', 'আখৰ সৰু কৰক', 'ଅକ୍ଷର ଛୋଟ କରନ୍ତୁ', 'Reducir el tamaño del texto', 'Schrift verkleinern', 'Diminuir o texto', '文字を小さくする', 'अक्षरांचा आकार कमी करा', 'અક્ષરનું કદ ઘટાડો'),
    'ಅಕ್ಷರದ ಗಾತ್ರ ಹೆಚ್ಚಿಸಿ': ('Increase text size', 'अक्षर बड़े करें', 'अक्षरपरिमाणं वर्धयतु', 'Augmenter la taille du texte', 'எழுத்தளவை அதிகரி', 'అక్షర పరిమాణాన్ని పెంచండి', 'Увеличить размер текста', '放大字号', 'كبّر حجم النص', 'അക്ഷരവലുപ്പം കൂട്ടുക', 'আখৰ ডাঙৰ কৰক', 'ଅକ୍ଷର ବଡ଼ କରନ୍ତୁ', 'Aumentar el tamaño del texto', 'Schrift vergrößern', 'Aumentar o texto', '文字を大きくする', 'अक्षरांचा आकार वाढवा', 'અક્ષરનું કદ વધારો'),
    'ಅಧ್ಯಾಯದ ಪಾಠ': ('Chapter text', 'अध्याय का पाठ', 'अध्यायपाठः', 'Texte du chapitre', 'அத்தியாய உரை', 'అధ్యాయ పాఠం', 'Текст главы', '章节正文', 'نص الفصل', 'അധ്യായപാഠം', 'অধ্যায়ৰ পাঠ', 'ଅଧ୍ୟାୟର ପାଠ', 'Texto del capítulo', 'Kapiteltext', 'Texto do capítulo', '章の本文', 'अध्यायाचा पाठ', 'અધ્યાયનો પાઠ'),
    'ಅಧ್ಯಾಯದ ಸಂಚರಣೆ': ('Chapter navigation', 'अध्याय नेविगेशन', 'अध्यायसञ्चरणम्', 'Navigation entre les chapitres', 'அத்தியாய வழிசெலுத்தல்', 'అధ్యాయ నావిగేషన్', 'Навигация по главам', '章节导航', 'التنقل بين الفصول', 'അധ്യായ നാവിഗേഷൻ', 'অধ্যায় নেভিগেশ্যন', 'ଅଧ୍ୟାୟ ନାଭିଗେସନ୍', 'Navegación entre capítulos', 'Kapitelnavigation', 'Navegação do capítulo', '章のナビゲーション', 'अध्यायांमधील नेव्हिगेशन', 'અધ્યાયોમાં નેવિગેશન'),
    'ಹಿಂದಿನ ಅಧ್ಯಾಯ': ('Previous chapter', 'पिछला अध्याय', 'पूर्वोऽध्यायः', 'Chapitre précédent', 'முந்தைய அத்தியாயம்', 'మునుపటి అధ్యాయం', 'Предыдущая глава', '上一章', 'الفصل السابق', 'മുമ്പത്തെ അധ്യായം', 'আগৰ অধ্যায়', 'ପୂର୍ବ ଅଧ୍ୟାୟ', 'Capítulo anterior', 'Vorheriges Kapitel', 'Capítulo anterior', '前の章', 'मागील अध्याय', 'પાછલો અધ્યાય'),
    'ಮುಂದಿನ ಅಧ್ಯಾಯ': ('Next chapter', 'अगला अध्याय', 'अग्रिमोऽध्यायः', 'Chapitre suivant', 'அடுத்த அத்தியாயம்', 'తదుపరి అధ్యాయం', 'Следующая глава', '下一章', 'الفصل التالي', 'അടുത്ത അധ്യായം', 'পৰৱৰ্তী অধ্যায়', 'ପରବର୍ତ୍ତୀ ଅଧ୍ୟାୟ', 'Capítulo siguiente', 'Nächstes Kapitel', 'Próximo capítulo', '次の章', 'पुढील अध्याय', 'આગલો અધ્યાય'),
    'ಶ್ಲೋಕ': ('Verse', 'श्लोक', 'श्लोकः', 'Verset', 'சுலோகம்', 'శ్లోకం', 'Стих', '偈颂', 'البيت', 'ശ്ലോകം', 'শ্লোক', 'ଶ୍ଲୋକ', 'Verso', 'Vers', 'Verso', '詩節', 'श्लोक', 'શ્લોક'),
    'All languages…': ('All languages…', 'सभी भाषाएँ…', 'सर्वाः भाषाः…', 'Toutes les langues…', 'அனைத்து மொழிகள்…', 'అన్ని భాషలు…', 'Все языки…', '所有语言…', 'جميع اللغات…', 'എല്ലാ ഭാഷകളും…', 'সকলো ভাষা…', 'ସମସ୍ତ ଭାଷା…', 'Todos los idiomas…', 'Alle Sprachen…', 'Todos os idiomas…', 'すべての言語…', 'सर्व भाषा…', 'બધી ભાષાઓ…'),
    'Buy': ('Buy', 'खरीदें', 'क्रयः', 'Acheter', 'வாங்கு', 'కొనండి', 'Купить', '购买', 'شراء', 'വാങ്ങുക', 'কিনক', 'କିଣନ୍ତୁ', 'Comprar', 'Kaufen', 'Comprar', '購入', 'खरेदी करा', 'ખરીદો'),
    'Downloads': ('Downloads', 'डाउनलोड', 'अवतारणम्', 'Téléchargements', 'பதிவிறக்கங்கள்', 'డౌన్\u200cలోడ్\u200cలు', 'Загрузки', '下载', 'التنزيلات', 'ഡൗൺലോഡുകൾ', 'ডাউনল’ড', 'ଡାଉନଲୋଡ୍', 'Descargas', 'Downloads', 'Downloads', 'ダウンロード', 'डाउनलोड', 'ડાઉનલોડ'),
}
LANG_ORDER = ('en', 'hi', 'sa', 'fr', 'ta', 'te', 'ru', 'zh', 'ar', 'ml', 'as', 'or', 'es', 'de', 'pt', 'ja', 'mr', 'gu')
EDITION = {
    'mr': ('मराठी आवृत्ती', 'खंड', 'अध्याय'),
    'gu': ('ગુજરાતી આવૃત્તિ', 'ખંડ', 'અધ્યાય'),
    'en': ('English edition', 'Khandas', 'Chapters'),
    'hi': ('हिन्दी संस्करण', 'खण्ड', 'अध्याय'),
    'sa': ('संस्कृतसंस्करणम्', 'खण्डाः', 'अध्यायाः'),
    'fr': ('Édition française', 'khandas', 'chapitres'),
    'ta': ('தமிழ்ப் பதிப்பு', 'காண்டங்கள்', 'அத்தியாயங்கள்'),
    'te': ('తెలుగు సంచిక', 'ఖండాలు', 'అధ్యాయాలు'),
    'ru': ('Русское издание', 'кханд', 'глав'),
    'zh': ('简体中文版', '篇', '章'),
    'ar': ('الطبعة العربية', 'أقسام', 'فصول'),
    'ml': ('മലയാള പതിപ്പ്', 'ഖണ്ഡങ്ങൾ', 'അധ്യായങ്ങൾ'),
    'as': ('অসমীয়া সংস্কৰণ', 'খণ্ড', 'অধ্যায়'),
    'or': ('ଓଡ଼ିଆ ସଂସ୍କରଣ', 'ଖଣ୍ଡ', 'ଅଧ୍ୟାୟ'),
    'es': ('Edición en español', 'khandas', 'capítulos'),
    'de': ('Deutsche Ausgabe', 'Khandas', 'Kapitel'),
    'pt': ('Edição em português', 'khandas', 'capítulos'),
    'ja': ('日本語版', 'カンダ', '章'),
}
AUDIO_TEXT = {
    'mr': ('श्लोक {verse} ऐका (सुरू करा किंवा थांबवा)', 'ध्वनी वाजला नाही. पुन्हा प्रयत्न करा.'),
    'gu': ('શ્લોક {verse} સાંભળો (ચલાવો અથવા થોભાવો)', 'ઑડિયો ચાલી શક્યો નહીં. ફરી પ્રયાસ કરો.'),
    'en': ('Shloka {verse} audio (play or pause)', 'Audio could not play. Try again.'),
    'hi': ('श्लोक {verse} की ध्वनि (चलाएँ या रोकें)', 'ध्वनि नहीं चल सकी। फिर कोशिश करें।'),
    'sa': ('श्लोकस्य {verse} ध्वनिः (चालयतु वा विरमयतु)', 'ध्वनिः न चालितः। पुनः प्रयतताम्।'),
    'fr': ('Audio du verset {verse} (lecture ou pause)', 'Impossible de lire l’audio. Réessayez.'),
    'ta': ('சுலோகம் {verse} ஒலி (இயக்கு அல்லது இடைநிறுத்து)', 'ஒலியை இயக்க முடியவில்லை. மீண்டும் முயலவும்.'),
    'te': ('శ్లోకం {verse} ధ్వని (ప్లే లేదా పాజ్ చేయండి)', 'ధ్వని ప్లే కాలేదు. మళ్లీ ప్రయత్నించండి.'),
    'ru': ('Аудио стиха {verse} (воспроизвести или приостановить)', 'Не удалось воспроизвести аудио. Попробуйте снова.'),
    'zh': ('播放或暂停第 {verse} 首偈颂', '无法播放音频，请重试。'),
    'ar': ('صوت البيت {verse} (تشغيل أو إيقاف مؤقت)', 'تعذر تشغيل الصوت. حاول مجددًا.'),
    'ml': ('ശ്ലോകം {verse} കേൾക്കുക (ഇടവേള നൽകാം)', 'ശബ്ദം പ്ലേ ചെയ്യാനായില്ല. വീണ്ടും ശ്രമിക്കുക.'),
    'as': ('শ্লোক {verse} বজাওক বা থমকাওক', 'অডিঅ’ বজাব পৰা নগ’ল। পুনৰ চেষ্টা কৰক।'),
    'or': ('ଶ୍ଲୋକ {verse} ର ଅଡିଓ ଚଲାନ୍ତୁ ବା ବିରାମ ଦିଅନ୍ତୁ', 'ଅଡିଓ ଚଲାଇ ହେଲା ନାହିଁ। ପୁଣି ଚେଷ୍ଟା କରନ୍ତୁ।'),
    'es': ('Audio del verso {verse} (reproducir o pausar)', 'No se pudo reproducir el audio. Vuelve a intentarlo.'),
    'de': ('Audio zu Vers {verse} (abspielen oder pausieren)', 'Das Audio konnte nicht abgespielt werden. Versuche es erneut.'),
    'pt': ('Áudio do verso {verse} (reproduzir ou pausar)', 'Não foi possível reproduzir o áudio. Tente novamente.'),
    'ja': ('詩節 {verse} の音声（再生・一時停止）', '音声を再生できませんでした。もう一度お試しください。'),
}

# Only visible text and quoted UI attributes are translated. Run once after
# structural slots are filled, so e.g. “text size” cannot match inside a label.
_PATTERN = re.compile('|'.join(re.escape(t) for t in sorted(TEXT, key=len, reverse=True)))


RTL_EDITION_CODES = frozenset({'ar', 'ur'})


def direction_attribute(code):
    """Only override direction for RTL editions; preserve existing LTR markup."""
    return ' dir="rtl"' if code in RTL_EDITION_CODES else ''


def shloka_direction_attribute(code, script):
    """Sanskrit in an RTL shell must retain the direction of its own script."""
    if code not in RTL_EDITION_CODES:
        return ''
    return ' dir="rtl"' if script.endswith('-Arab') else ' dir="ltr"'


def label(code, kannada):
    return kannada if code == 'kn' else TEXT[kannada][LANG_ORDER.index(code)]


def localize(shell, code, title):
    if code == 'kn':
        return shell
    shell = shell.replace('<html lang="kn">', f'<html lang="{code}"{direction_attribute(code)}>', 1)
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
    if code == 'ja':
        return str(count) + EDITION[code][1 if kind == 'khanda' else 2]
    if code == 'zh':
        return str(count) + ' ' + EDITION[code][1 if kind == 'khanda' else 2]
    if code == 'ru':
        forms = ('кханда', 'кханды', 'кханд') if kind == 'khanda' else ('глава', 'главы', 'глав')
        form = 2 if 11 <= count % 100 <= 14 else 0 if count % 10 == 1 else 1 if 2 <= count % 10 <= 4 else 2
        return f'{count} {forms[form]}'
    if code == 'ar' and count == 1:
        return 'قسم واحد' if kind == 'khanda' else 'فصل واحد'
    if code == 'en' and count == 1:
        name = 'Khanda' if kind == 'khanda' else 'Chapter'
    elif code in {'fr', 'es', 'pt', 'de'} and count == 1:
        one = {'fr': ('khanda','chapitre'), 'es': ('khanda','capítulo'),
               'pt': ('khanda','capítulo'), 'de': ('Khanda','Kapitel')}
        name = one[code][kind != 'khanda']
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
