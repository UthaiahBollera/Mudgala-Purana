"""Create a text-only EPUB 3 from the audited HTML chapters, with no scan assets."""
from pathlib import Path
from xml.etree import ElementTree as XML
from html import escape
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED
import re

TITLE='ಮುದ್ಗಲ ಪುರಾಣ'
URI='https://mudgalapurana.com/kn/mudgala-purana/'
IDENTIFIER=URI+'#epub-kannada'
XHTML='http://www.w3.org/1999/xhtml'
CSS='''@font-face{font-family:Tiro;src:url(TiroKannada.woff2)}body{font-family:Tiro,serif;line-height:1.7;margin:5%;}h1,h2,h3{break-after:avoid}p{margin:.35em 0 1em}a{color:inherit}hr{border:0;border-top:1px solid #aaa}.review-sloka{margin-top:.75em}.review-meaning{margin-top:.8em}'''

def xhtml(title, body):
    return f'<?xml version="1.0" encoding="UTF-8"?><html xmlns="{XHTML}" xmlns:epub="http://www.idpf.org/2007/ops" lang="kn" xml:lang="kn"><head><title>{escape(title)}</title><link rel="stylesheet" href="reading.css"/></head><body>{body}</body></html>'

def build_epub(path:Path, chapters, font:Path, license_path:Path):
    paths={}; items=[]; spine=[]
    def item(id,name,kind,extra='',reading=False):
        items.append(f'<item id="{id}" href="{name}" media-type="{kind}"{extra}/>')
        if reading:spine.append(f'<itemref idref="{id}"/>')
    def doc(id,name,content,reading=False,extra=''):
        XML.fromstring(content)
        paths['EPUB/'+name]=content
        item(id,name,'application/xhtml+xml',extra,reading)
    grouped={}
    for k,c,heading,source in chapters:
        # The source's text, order and stable identifiers are carried unchanged.
        text=re.sub(r'<(br|hr)(\s[^<>]*?)?>',lambda m:m[0][:-1]+'/>',source)
        text=re.sub(r'<(br|hr)([^<>]*?)//>',r'<\1\2/>',text)
        text=re.sub(r'\bdata-[a-z-]+="[^"]*"\s*','',text)
        assert '<img' not in text and '<script' not in text
        name=f'khanda-{k}-chapter-{c}.xhtml'
        doc(f'k{k}c{c}',name,xhtml(heading,text),True)
        grouped.setdefault(k,[]).append((heading,name))
    assert len(grouped)==9 and sum(map(len,grouped.values()))==428
    links=''.join(f'<li><span>ಖಂಡ {k}</span><ol>'+''.join(f'<li><a href="{f}">{escape(h)}</a></li>' for h,f in group)+'</ol></li>' for k,group in grouped.items())
    doc('nav','nav.xhtml',xhtml('ಪರಿವಿಡಿ',f'<nav epub:type="toc" id="toc"><h1>ಪರಿವಿಡಿ</h1><ol>{links}</ol></nav>'),extra=' properties="nav"')
    intro=xhtml(TITLE,f'<h1>{TITLE}</h1><p>ಒಂಬತ್ತು ಖಂಡಗಳು · ೪೨೮ ಅಧ್ಯಾಯಗಳು</p><p>ಕನ್ನಡ ಲಿಪಿಯಲ್ಲಿ ಸಂಸ್ಕೃತ ಶ್ಲೋಕಗಳು ಮತ್ತು ಕನ್ನಡ ಅರ್ಥ.</p><p><a href="nav.xhtml">ಪರಿವಿಡಿ</a> · <a href="{URI}">ಆನ್‌ಲೈನ್ ಆವೃತ್ತಿ</a></p><h2>ಸಂಸ್ಕೃತ ಪಾಠದ ಉಲ್ಲೇಖಗಳು</h2><ul><li><a href="https://archive.org/details/mudgala-puranam-mv-mahasabde-1976-nsp">೧೯೭೬ರ ಮುದ್ರಿತ ಆವೃತ್ತಿ</a></li><li><a href="https://vishvasa.github.io/purANam/mudgala-purANam/">ವಿಶ್ವಾಸ ಸಂಸ್ಕೃತ ಪಾಠ</a></li></ul>')
    doc('start','start.xhtml',intro)
    spine.insert(0,'<itemref idref="start"/>')
    spine.insert(1,'<itemref idref="nav" linear="no"/>')
    paths['EPUB/reading.css']=CSS;item('css','reading.css','text/css')
    paths['EPUB/TiroKannada.woff2']=font.read_bytes();item('font','TiroKannada.woff2','font/woff2')
    paths['META-INF/TiroKannada-license.txt']=license_path.read_bytes()
    paths['META-INF/container.xml']='<?xml version="1.0"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'
    package=f'''<?xml version="1.0" encoding="UTF-8"?><package xmlns="http://www.idpf.org/2007/opf" unique-identifier="bookid" version="3.0" xml:lang="kn"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="bookid">{IDENTIFIER}</dc:identifier><dc:title>{TITLE}</dc:title><dc:language>kn</dc:language><dc:language>sa-Knda</dc:language><meta property="dcterms:modified">2026-11-28T00:00:00Z</meta></metadata><manifest>{''.join(items)}</manifest><spine>{''.join(spine)}</spine></package>'''
    XML.fromstring(package);paths['EPUB/package.opf']=package
    with ZipFile(path,'w') as z:
        z.writestr(ZipInfo('mimetype'),'application/epub+zip',compress_type=ZIP_STORED)
        for f,data in paths.items():z.writestr(ZipInfo(f),data,compress_type=ZIP_DEFLATED)
    with ZipFile(path) as z:
        assert z.testzip() is None
        names=z.namelist()
        assert names[0]=='mimetype' and z.getinfo('mimetype').compress_type==ZIP_STORED
        assert not any(re.search(r'\.(?:jpe?g|png|webp|gif|svg|pdf)$',n,re.I) for n in names)
        assert sum(n.startswith('EPUB/khanda-') for n in names)==428
        ns='{'+XHTML+'}'
        toc=XML.fromstring(z.read('EPUB/nav.xhtml')).find(f'.//{ns}nav/{ns}ol')
        assert toc is not None and len(toc)==9
        for group in toc:
            assert [node.tag for node in group]==[ns+'span',ns+'ol']
            assert (group[0].text or '').strip() and not (group.text or '').strip()
            for leaf in group[1]:
                assert len(leaf)==1 and leaf[0].tag==ns+'a'
                assert 'EPUB/'+leaf[0].attrib['href'] in names

    print(f'PASS: text-only EPUB, 428 chapters, {path.stat().st_size:,} bytes, no scans or images.')
