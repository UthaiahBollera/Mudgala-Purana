"""Named links for the nine Kannada Khanda downloads."""
from html import escape

NAMES = (
    'Vakratunda', 'Ekadanta', 'Mahodara', 'Gajanana',
    'Lambodara', 'Vikata', 'Vighnaraja', 'Dhumravarna', 'Yoga Charite',
)


def links(khanda, *, kannada=False):
    asset = f'/book/mudgala-purana-khanda-{khanda}-illustrated'
    view, pdf, epub = (
        ('PDF ವೀಕ್ಷಿಸಿ', 'PDF ಡೌನ್‌ಲೋಡ್', 'EPUB ಡೌನ್‌ಲೋಡ್') if kannada
        else ('View PDF', 'Download PDF', 'Download EPUB')
    )
    context = (f'ಖಂಡ {str(khanda).translate(str.maketrans("123456789", "೧೨೩೪೫೬೭೮೯"))}' if kannada
               else f'Khanda {khanda}: {NAMES[khanda-1]}')
    options = ((view, 'pdf', ''), (pdf, 'pdf', ' download'), (epub, 'epub', ' download'))
    anchors = ''.join(f'<a class="download-link" href="{asset}.{ext}" aria-label="{escape(label + " · " + context, quote=True)}"{attr}>{label}</a>'
                      for label,ext,attr in options)
    return f'<div class="download-actions khanda-download-actions">{anchors}</div>'


def home_link(home):
    heading = '<h2>Free downloads</h2>'
    assert home.count(heading) == 1
    return home.replace(heading, heading+'<a class="download-link" href="/downloads/#khanda-downloads">Download by khanda</a>', 1)


def downloads_page(complete_downloads):
    rows = ''.join(f'<li><h3>Khanda {k}: {escape(name)}</h3>{links(k)}</li>'
                   for k,name in enumerate(NAMES,1))
    return (f'<section id="khanda-downloads" aria-labelledby="khanda-downloads-title">'
            f'<h2 id="khanda-downloads-title">Download by khanda</h2><p>These PDFs and EPUBs are in Kannada.</p><ol class="khanda-downloads-list">{rows}</ol></section>'
            f'<section aria-labelledby="complete-downloads-title"><h2 id="complete-downloads-title">Complete edition</h2>'
            f'{complete_downloads}</section>')
